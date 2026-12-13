"""Generalized Crisp AI3D-to-OSRS Boss & Sculpted Asset Pipeline (Forge v4.0).

Replaces Forge v3.0's destructive Voxel+QuadriFlow (1,600-quad) + pastel-washout remesher
with the proven `Kairos Unchained` / `Malakor v2.1-HD` / `Vespera v3-HD+` pipeline, driven
entirely by an agent-written declarative `BossAuthoringRecipe` JSON (zero hardcoded single-boss
hacks!) with `.npz` stage caching for fast iteration on 6-core CPUs:

  Stage 1 (`dense.npz`):
    Load TRELLIS.2 `.glb`, sample PBR baseColor + metallicRoughness (7 barycentric taps in
    linear light), weld vertices, preserve/filter shells, optional Blender `esc`/`esc2`
    inner-wall stripping + harmonic membrane fill (`crisp_mesh_ops.membrane_repair`),
    optional Blender EXACT self-union, and optional declarative LBS hero pose transforms.
  Stage 2 (`baked.npz`):
    Headless Blender 128-ray Fibonacci hemisphere Micro-AO + multi-scale signed convexity,
    plus optional declarative contour imprinting (`crisp_mesh_ops.imprint`) so eyes, masks,
    emblems, and chest cavities sit on exact mesh edges.
  Stage 3 (`segmented.npz`):
    Declarative CIE-Lab + metallic/roughness + spatial-zone Potts mean-field MRF (`mrf_segment`)
    + ICM polish + area island cleanup + multi-step AO/convexity tonal sub-labels (`MAT*8+TONE`)
    with configurable rear bounce lift (`rear_lift`) preventing dark-rear crush below L14.
  Stage 4 (`faired.npz`):
    Surface-constrained tangential boundary fairing (`fair_boundaries`) projected back onto the
    dense master via `SurfaceProjector`.
  Stage 5 (`reduced.npz`):
    Feature-weighted hard seam-locked HD QEM (`crisp_qem.decimate`) with automatic upper-body
    + declarative landmark `hero_weights` -> `relax_interior` -> Delaunay quality flips ->
    needle collapses -> strict local sliver split + tangential sliver fairing -> tone/speck polish.
  Stage 6 (`assemble_and_encode`):
    Scale to game units (`gu_height`, optional `hover_bind_u`), optionally attach standalone
    Blender 5.2 CAD rigid accessories (`attach_blender_cad_accessories`), quantize cleanly with
    zero-degenerate snap/nudge repair, spatial-sort, encode rev-239 `.bin` via `osrs_codec`,
    and run `verify_roundtrip`, `measure_tsps_budget`, and `audit_jagex_crispness`.
"""
from __future__ import annotations

import json
import math
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot

from . import crisp_mesh_ops as OPS
from . import crisp_qem as QEM
from . import crispness_audit, osrs_codec, paths


# ------------------------------------------------------------------ color & texture sampling
def _bilinear_sample(img: np.ndarray, uv: np.ndarray) -> np.ndarray:
    H, W = img.shape[:2]
    u = np.mod(uv[:, 0], 1.0) * (W - 1)
    v = np.mod(1.0 - uv[:, 1], 1.0) * (H - 1)
    x0 = np.floor(u).astype(np.int64)
    y0 = np.floor(v).astype(np.int64)
    x1 = np.minimum(x0 + 1, W - 1)
    y1 = np.minimum(y0 + 1, H - 1)
    dx = (u - x0)[:, None]
    dy = (v - y0)[:, None]
    c00 = img[y0, x0]
    c10 = img[y0, x1]
    c01 = img[y1, x0]
    c11 = img[y1, x1]
    return (c00 * (1 - dx) + c10 * dx) * (1 - dy) + (c01 * (1 - dx) + c11 * dx) * dy


def srgb_to_lab(rgb01: np.ndarray) -> np.ndarray:
    c = np.clip(np.asarray(rgb01, dtype=np.float64), 0.0, 1.0)
    lin = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array(
        [[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]],
        dtype=np.float64,
    )
    xyz = (lin @ M.T) / np.array([0.95047, 1.0, 1.08883], dtype=np.float64)
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16.0 / 116.0)
    return np.stack([116.0 * f[:, 1] - 16.0, 500.0 * (f[:, 0] - f[:, 1]), 200.0 * (f[:, 1] - f[:, 2])], axis=1)


def hex_to_lab(hex_str: str) -> np.ndarray:
    h = hex_str.lstrip("#")
    rgb = np.array([[int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)]], dtype=np.float64) / 255.0
    return srgb_to_lab(rgb)[0]


def pack_hsl(h: int, s: int, l: int) -> int:
    return ((int(h) & 63) << 10) | ((int(s) & 7) << 7) | int(np.clip(int(l), 0, 127))


def vertex_normals(V: np.ndarray, F: np.ndarray) -> np.ndarray:
    _, n, a = OPS.face_geom(V, F)
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], n * a[:, None])
    return vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]


def vertex_adjacency(F: np.ndarray, n: int):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=0), axis=1)
    e = np.unique(e, axis=0)
    return coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()


def dihedral(V: np.ndarray, F: np.ndarray):
    fa, fb, ea, eb = OPS.face_adjacency(F)
    _, n, _ = OPS.face_geom(V, F)
    ang = np.degrees(np.arccos(np.clip((n[fa] * n[fb]).sum(axis=1), -1.0, 1.0)))
    return fa, fb, ea, eb, ang


# ------------------------------------------------------------------ SurfaceProjector & boundary fairing
def _closest_on_tri(P: np.ndarray, A: np.ndarray, Bv: np.ndarray, Cv: np.ndarray) -> np.ndarray:
    ab = Bv - A
    ac = Cv - A
    ap = P - A
    d1 = (ab * ap).sum(-1)
    d2 = (ac * ap).sum(-1)
    bp = P - Bv
    d3 = (ab * bp).sum(-1)
    d4 = (ac * bp).sum(-1)
    cp = P - Cv
    d5 = (ab * cp).sum(-1)
    d6 = (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    denom = np.where(va + vb + vc == 0, 1e-30, va + vb + vc)
    v = vb / denom
    w = vc / denom
    res = A + ab * v[..., None] + ac * w[..., None]
    m = (d1 <= 0) & (d2 <= 0)
    res[m] = A[m]
    m2 = (d3 >= 0) & (d4 <= d3)
    res[m2 & ~m] = Bv[m2 & ~m]
    m |= m2
    m3 = (d6 >= 0) & (d5 <= d6)
    res[m3 & ~m] = Cv[m3 & ~m]
    m |= m3
    t = d1 / np.where(d1 - d3 == 0, 1e-30, d1 - d3)
    m4 = (vc <= 0) & (d1 >= 0) & (d3 <= 0) & ~m
    res[m4] = (A + ab * t[..., None])[m4]
    m |= m4
    t = d2 / np.where(d2 - d6 == 0, 1e-30, d2 - d6)
    m5 = (vb <= 0) & (d2 >= 0) & (d6 <= 0) & ~m
    res[m5] = (A + ac * t[..., None])[m5]
    m |= m5
    t = (d4 - d3) / np.where((d4 - d3) + (d5 - d6) == 0, 1e-30, (d4 - d3) + (d5 - d6))
    m6 = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0) & ~m
    res[m6] = (Bv + (Cv - Bv) * t[..., None])[m6]
    return res


class SurfaceProjector:
    def __init__(self, V: np.ndarray, F: np.ndarray, k: int = 24):
        self.V = V
        self.F = F
        self.k = min(k, len(F))
        self.tree = cKDTree(V[F].mean(axis=1))

    def __call__(self, P: np.ndarray) -> np.ndarray:
        P = np.asarray(P, dtype=np.float64)
        _, idx = self.tree.query(P, k=self.k)
        if self.k == 1:
            idx = idx[:, None]
        T = self.V[self.F[idx]]
        Q = _closest_on_tri(np.repeat(P[:, None], self.k, axis=1), T[..., 0, :], T[..., 1, :], T[..., 2, :])
        d = np.linalg.norm(Q - P[:, None], axis=-1)
        j = d.argmin(axis=1)
        return Q[np.arange(len(P)), j]


def boundary_structure(F: np.ndarray, lab: np.ndarray):
    fa, fb, ea, eb = OPS.face_adjacency(F)
    d = lab[fa] != lab[fb]
    be = np.stack([ea[d], eb[d]], axis=1)
    nV = int(F.max()) + 1
    deg = np.bincount(be.ravel(), minlength=nV) if len(be) else np.zeros(nV, dtype=np.int64)
    vl: dict[int, set[int]] = {}
    for k in range(3):
        for v, l in zip(F[:, k], lab):
            vl.setdefault(int(v), set()).add(int(l))
    nlab = np.zeros(nV, dtype=np.int64)
    for v, s in vl.items():
        nlab[v] = len(s)
    return be, deg, nlab


def fair_boundaries(V: np.ndarray, F: np.ndarray, lab: np.ndarray, *, iters: int = 8, step: float = 0.45, project: bool = True):
    V = V.copy()
    V0 = V.copy()
    be, _, nlab = boundary_structure(F, lab)
    nb: dict[int, list[int]] = {}
    for a, b in be:
        nb.setdefault(int(a), []).append(int(b))
        nb.setdefault(int(b), []).append(int(a))
    movable = np.array([v for v, n in nb.items() if len(n) == 2 and nlab[v] == 2], dtype=np.int64)
    if len(movable) == 0:
        return V, {"moved": 0}
    P = np.array([nb[int(v)] for v in movable], dtype=np.int64)
    surf = SurfaceProjector(V0, F) if project else None
    _, n0, _ = OPS.face_geom(V, F)
    vf: list[list[int]] = [[] for _ in range(len(V))]
    for i, f in enumerate(F):
        for x in f:
            vf[int(x)].append(i)
    for _ in range(iters):
        target = V[P].mean(axis=1)
        newp = V[movable] + step * (target - V[movable])
        if surf is not None:
            newp = surf(newp)
        old = V[movable].copy()
        V[movable] = newp
        fl = np.unique(np.concatenate([vf[int(v)] for v in movable]))
        _, nn, aa = OPS.face_geom(V, F[fl])
        bad = ((nn * n0[fl]).sum(axis=1) < 0.2) | (aa < 1e-12)
        if bad.any():
            badv = np.isin(movable, F[fl[bad]].ravel())
            V[movable[badv]] = old[badv]
    return V, {"moved": int(len(movable))}


def relax_interior(V: np.ndarray, F: np.ndarray, lab: np.ndarray, dense_V: np.ndarray, dense_F: np.ndarray, *, iters: int = 6, step: float = 0.35, keep: np.ndarray | None = None):
    V = V.copy()
    surf = SurfaceProjector(dense_V, dense_F)
    be, _, _ = boundary_structure(F, lab)
    _, _, ea, eb, ang = dihedral(V, F)
    fixed = np.zeros(len(V), dtype=bool)
    if len(be):
        fixed[be.ravel()] = True
    fixed[ea[ang >= 40.0]] = True
    fixed[eb[ang >= 40.0]] = True
    if keep is not None:
        fixed |= keep
    A = vertex_adjacency(F, len(V))
    deg_ = np.maximum(np.asarray(A.sum(axis=1)).ravel(), 1.0)
    mov = np.flatnonzero(~fixed)
    if len(mov) == 0:
        return V
    _, n0, _ = OPS.face_geom(V, F)
    for _ in range(iters):
        VN = vertex_normals(V, F)
        cen = (A @ V) / deg_[:, None]
        d = cen - V
        d -= (d * VN).sum(axis=1, keepdims=True) * VN
        newp = surf(V[mov] + step * d[mov])
        old = V[mov].copy()
        V[mov] = newp
        _, nn, aa = OPS.face_geom(V, F)
        bad = ((nn * n0).sum(axis=1) < 0.5) | (aa < 1e-12)
        if bad.any():
            bv = np.isin(mov, F[bad].ravel())
            V[mov[bv]] = old[bv]
    return V


# ------------------------------------------------------------------ Blender Micro-AO & escape baking
_BAKE_SCRIPT = r"""
import bpy, sys, numpy as np, math
from mathutils.bvhtree import BVHTree
from mathutils import Vector
mode, src, dst, maxd, nray = sys.argv[sys.argv.index('--')+1:]
maxd = float(maxd); nray = int(nray)
d = np.load(src); V = d['V']; F = d['F']; VN = d['VN']; FN = d['FN']; FC = d['FC']
tree = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
rng = np.random.default_rng(7)
u = rng.random((nray, 2)); r = np.sqrt(u[:, 0]); t = 2 * math.pi * u[:, 1]
H = np.stack([r * np.cos(t), r * np.sin(t), np.sqrt(1 - u[:, 0])], 1)
def frame(n):
    a = np.array([1., 0, 0]) if abs(n[0]) < .9 else np.array([0, 1., 0])
    t1 = np.cross(n, a); t1 /= np.linalg.norm(t1); return t1, np.cross(n, t1)
if mode in ('esc', 'esc2'):
    scale = float(np.linalg.norm(V.max(0) - V.min(0)))
    esc = np.zeros(len(F), np.int32)
    for i, (p, n) in enumerate(zip(FC, FN)):
        t1, t2 = frame(n); dirs = H[:, :1] * t1 + H[:, 1:2] * t2 + H[:, 2:] * n
        if mode == 'esc2':
            dirs = np.concatenate([dirs, -dirs]).reshape(2, -1, 3).transpose(1, 0, 2).reshape(-1, 3)
        for dd in dirs:
            o = Vector(p + dd * maxd)
            loc, _, _, _ = tree.ray_cast(o, Vector(dd), scale * 4)
            if loc is None:
                esc[i] += 1
                if esc[i] >= 3:
                    break
    np.savez(dst, ESC=esc)
else:
    ao = np.zeros(len(V))
    for i, (p, n) in enumerate(zip(V, VN)):
        t1, t2 = frame(n); dirs = H[:, :1] * t1 + H[:, 1:2] * t2 + H[:, 2:] * n
        o = Vector(p + n * maxd * .004); hit = 0
        for dd in dirs:
            loc, _, _, _ = tree.ray_cast(o, Vector(dd), maxd)
            if loc is not None:
                hit += 1
        ao[i] = hit / nray
    np.savez(dst, AO=ao)
"""


def blender_bake(mode: str, V: np.ndarray, F: np.ndarray, *, maxd: float = 0.05, nray: int = 128) -> dict[str, np.ndarray]:
    bl = paths.get_blender_exe()
    if not bl:
        raise RuntimeError("needs_blender: Blender executable not found for BVH ray baking")
    c, n, _ = OPS.face_geom(V, F)
    with tempfile.TemporaryDirectory(prefix="forge_bake_") as tmp:
        t = Path(tmp)
        inp = t / "in.npz"
        outp = t / "out.npz"
        sc = t / "bake.py"
        np.savez(inp, V=V, F=F, VN=vertex_normals(V, F), FN=n, FC=c)
        sc.write_text(_BAKE_SCRIPT, encoding="utf-8")
        r = subprocess.run(
            [str(bl), "-b", "--factory-startup", "--python-use-system-env", "--python-exit-code", "1", "-P", str(sc), "--", mode, str(inp), str(outp), str(maxd), str(nray)],
            capture_output=True,
            text=True,
            env=paths.get_blender_env(),
        )
        if r.returncode != 0 or not outp.is_file():
            raise RuntimeError(f"Blender bake ({mode}) failed:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
        return {k: v.copy() for k, v in np.load(outp).items()}


def orient_outward(V: np.ndarray, F: np.ndarray) -> tuple[np.ndarray, int]:
    from collections import deque

    F = F.copy()
    nF = len(F)
    em: dict[tuple[int, int], list[int]] = {}
    for i, f in enumerate(F):
        for k in range(3):
            a, b = int(f[k]), int(f[(k + 1) % 3])
            em.setdefault((min(a, b), max(a, b)), []).append(i)
    nbr: list[list[tuple[int, int, int]]] = [[] for _ in range(nF)]
    for (a, b), fs in em.items():
        if len(fs) == 2:
            nbr[fs[0]].append((fs[1], a, b))
            nbr[fs[1]].append((fs[0], a, b))

    def has_dir(f: np.ndarray, a: int, b: int) -> bool:
        return any(int(f[k]) == a and int(f[(k + 1) % 3]) == b for k in range(3))

    seen = np.zeros(nF, dtype=bool)
    comp = -np.ones(nF, dtype=np.int64)
    flipped = 0
    cid = 0
    for s0 in range(nF):
        if seen[s0]:
            continue
        seen[s0] = True
        comp[s0] = cid
        q = deque([s0])
        while q:
            i = q.popleft()
            for j, a, b in nbr[i]:
                if seen[j]:
                    continue
                if has_dir(F[i], a, b) == has_dir(F[j], a, b):
                    F[j] = F[j][::-1]
                    flipped += 1
                seen[j] = True
                comp[j] = cid
                q.append(j)
        cid += 1
    c, n, a = OPS.face_geom(V, F)
    for k in range(cid):
        idx = comp == k
        cen = (c[idx] * a[idx, None]).sum(axis=0) / max(float(a[idx].sum()), 1e-12)
        if float(((n[idx] * (c[idx] - cen)).sum(axis=1) * a[idx]).sum()) < 0.0:
            F[idx] = F[idx][:, ::-1]
            flipped += int(idx.sum())
    return F, flipped


def strip_inner_walls(
    V: np.ndarray,
    F: np.ndarray,
    attrs: list[np.ndarray],
    esc: np.ndarray,
    *,
    min_island_faces: int = 60,
    min_esc: int = 1,
    use_membrane: bool = True,
) -> tuple[np.ndarray, np.ndarray, list[np.ndarray], dict[str, Any]]:
    ext = esc >= min_esc
    fa, fb, _, _ = OPS.face_adjacency(F)
    for flip_to, cls in ((True, ~ext), (False, ext)):
        same = cls[fa] & cls[fb]
        g = coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F)))
        nc, comp = connected_components(g, directed=False)
        size = np.bincount(comp, minlength=nc)
        ext[cls & (size[comp] < min_island_faces)] = flip_to
    F2 = F[ext]
    A2 = [a[ext] for a in attrs]
    c0 = V[F2].mean(axis=1)
    if use_membrane:
        V3, F3, src, rlog = OPS.membrane_repair(V, F2, min_faces=20, rounds=6)
    else:
        V3, F3, src, rlog = OPS.repair_manifold(V, F2, min_faces=20, rounds=6)
    out = []
    for a in A2:
        b = np.zeros((len(F3),) + a.shape[1:], dtype=a.dtype)
        ok = src >= 0
        b[ok] = a[src[ok]]
        if (~ok).any():
            b[~ok] = a[cKDTree(c0).query(V3[F3[~ok]].mean(axis=1))[1]]
        out.append(b)
    F3, flipped = orient_outward(V3, F3)
    rlog.update(inner_removed=int((~ext).sum()), kept=int(ext.sum()), cap_faces=int((src < 0).sum()), rewound=flipped)
    return V3, F3, out, rlog


def convexity(V: np.ndarray, F: np.ndarray, radius: float) -> np.ndarray:
    VN = vertex_normals(V, F)
    tree = cKDTree(V)
    out = np.zeros(len(V), dtype=np.float64)
    for i, idx in enumerate(tree.query_ball_point(V, radius)):
        if len(idx) >= 4:
            out[i] = float(VN[i] @ (V[i] - V[idx].mean(axis=0)) / radius)
    return out


# ------------------------------------------------------------------ MRF segmentation & island cleanup
def mrf_segment(V: np.ndarray, F: np.ndarray, unary: np.ndarray, *, lam: float = 2.0, crease_deg: float = 28.0, crease_w: float = 0.25, iters: int = 30, init: np.ndarray | None = None) -> np.ndarray:
    fa, fb, ea, eb, ang = dihedral(V, F)
    L = np.linalg.norm(V[ea] - V[eb], axis=1)
    L = L / max(float(L.mean()), 1e-12)
    w = lam * L * np.where(ang >= crease_deg, crease_w, 1.0)
    nF, K = unary.shape
    W = coo_matrix((np.r_[w, w], (np.r_[fa, fb], np.r_[fb, fa])), shape=(nF, nF)).tocsr()
    Q = np.exp(-np.clip(unary - unary.min(axis=1, keepdims=True), 0.0, 50.0))
    Q /= np.maximum(Q.sum(axis=1, keepdims=True), 1e-30)
    if init is not None:
        Q = 0.5 * Q + 0.5 * np.eye(K)[init]
    for _ in range(iters):
        E = unary - (W @ Q)
        E -= E.min(axis=1, keepdims=True)
        Q = np.exp(-np.clip(E, 0.0, 50.0))
        Q /= np.maximum(Q.sum(axis=1, keepdims=True), 1e-30)
    lab = Q.argmax(axis=1)
    for _ in range(8):
        onehot = np.eye(K)[lab]
        new = (unary - (W @ onehot)).argmin(axis=1)
        if (new == lab).all():
            break
        lab = new
    return lab.astype(np.int64)


def island_cleanup(V: np.ndarray, F: np.ndarray, lab: np.ndarray, K: int, *, min_area: float = 1e-4, keep_small: tuple[int, ...] = (), small_frac: float = 0.25) -> np.ndarray:
    lab = lab.copy()
    fa, fb, _, _ = OPS.face_adjacency(F)
    _, _, area = OPS.face_geom(V, F)
    for _ in range(4):
        same = lab[fa] == lab[fb]
        g = coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F)))
        nc, comp = connected_components(g, directed=False)
        c_area = np.bincount(comp, weights=area, minlength=nc)
        changed = False
        for cid in range(nc):
            fs = np.flatnonzero(comp == cid)
            if len(fs) == 0:
                continue
            l0 = int(lab[fs[0]])
            thr = min_area * small_frac if l0 in keep_small else min_area
            if c_area[cid] >= thr:
                continue
            inc = (comp[fa] == cid) ^ (comp[fb] == cid)
            if not inc.any():
                continue
            nbr_f = np.where(comp[fa[inc]] == cid, fb[inc], fa[inc])
            best_l = int(np.bincount(lab[nbr_f], weights=area[nbr_f], minlength=K).argmax())
            if best_l != l0:
                lab[fs] = best_l
                changed = True
        if not changed:
            break
    return lab


def smooth_tones_in_material(
    V: np.ndarray,
    F: np.ndarray,
    mat: np.ndarray,
    tone: np.ndarray,
    locked_mask: np.ndarray,
    n_tones_by_mat: dict[int, int],
    *,
    min_faces: int = 20,
) -> np.ndarray:
    """Smooth noisy per-face AO/convexity tonal sub-labels within each material (ported from k10_body_hd.py).
    Prevents fragmented tone checkerboards from locking thousands of triple-junction seam vertices in QEM."""
    fa, fb, eva, evb = OPS.face_adjacency(F)
    elen = np.linalg.norm(V[evb] - V[eva], axis=1)
    same_m = (mat[fa] == mat[fb]) & ~locked_mask[fa] & ~locked_mask[fb]
    ea, eb, w = fa[same_m], fb[same_m], elen[same_m]
    t = tone.copy()
    mean_w = float(np.mean(w)) if len(w) else 1.0
    for _ in range(4):
        nt = t.copy()
        for m_id, n_lv in n_tones_by_mat.items():
            if n_lv <= 1:
                continue
            sel = (mat == m_id) & ~locked_mask
            if not sel.any():
                continue
            votes = np.zeros((len(F), n_lv), dtype=np.float64)
            for lv in range(n_lv):
                votes[sel & (t == lv), lv] += 0.28 * mean_w
            m_e = mat[ea] == m_id
            e1, e2, ew = ea[m_e], eb[m_e], w[m_e]
            np.add.at(votes, (e1, t[e2]), ew)
            np.add.at(votes, (e2, t[e1]), ew)
            nt[sel] = votes[sel].argmax(axis=1)
        t = nt
    for _ in range(3):
        ok = (mat[fa] == mat[fb]) & (t[fa] == t[fb])
        g = coo_matrix((np.ones(ok.sum()), (fa[ok], fb[ok])), shape=(len(F), len(F)))
        cp = connected_components(g, directed=False)[1]
        sz = np.bincount(cp)
        small = (sz[cp] < min_faces) & ~locked_mask
        if not small.any():
            break
        for cid in np.unique(cp[small]):
            fs = np.flatnonzero(cp == cid)
            if locked_mask[fs].any():
                continue
            m0 = mat[fs[0]]
            inc = (mat[fa] == m0) & (mat[fb] == m0) & ((cp[fa] == cid) ^ (cp[fb] == cid))
            if not inc.any():
                continue
            nbr_f = np.where(cp[fa[inc]] == cid, fb[inc], fa[inc])
            t[fs] = int(np.bincount(t[nbr_f], weights=elen[inc]).argmax())
    return t


# ------------------------------------------------------------------ Declarative Spatial Zone Evaluator
def _eval_zone_mask(spec: dict[str, Any], P: np.ndarray, N: np.ndarray | None = None, conv: np.ndarray | None = None, ao: np.ndarray | None = None) -> np.ndarray:
    """Evaluate a declarative spatial zone dict on points P (N,3) [x right, y back, z up]."""
    m = np.ones(len(P), dtype=bool)
    if "x_min" in spec:
        m &= P[:, 0] >= float(spec["x_min"])
    if "x_max" in spec:
        m &= P[:, 0] <= float(spec["x_max"])
    if "abs_x_min" in spec:
        m &= np.abs(P[:, 0]) >= float(spec["abs_x_min"])
    if "abs_x_max" in spec:
        m &= np.abs(P[:, 0]) <= float(spec["abs_x_max"])
    if "y_min" in spec:
        m &= P[:, 1] >= float(spec["y_min"])
    if "y_max" in spec:
        m &= P[:, 1] <= float(spec["y_max"])
    if "z_min" in spec:
        m &= P[:, 2] >= float(spec["z_min"])
    if "z_max" in spec:
        m &= P[:, 2] <= float(spec["z_max"])
    if "sphere" in spec:
        cx, cy, cz, rad = [float(x) for x in spec["sphere"]]
        m &= np.linalg.norm(P - np.array([cx, cy, cz]), axis=1) <= rad
    if "ellipsoid" in spec:
        cx, cy, cz, rx, ry, rz = [float(x) for x in spec["ellipsoid"]]
        d = (P - np.array([cx, cy, cz])) / np.array([max(rx, 1e-6), max(ry, 1e-6), max(rz, 1e-6)])
        m &= (d * d).sum(axis=1) <= 1.0
    if N is not None:
        if "ny_max" in spec:
            m &= N[:, 1] <= float(spec["ny_max"])
        if "ny_min" in spec:
            m &= N[:, 1] >= float(spec["ny_min"])
        if "nz_min" in spec:
            m &= N[:, 2] >= float(spec["nz_min"])
    if conv is not None and "convexity_min" in spec:
        m &= conv >= float(spec["convexity_min"])
    if ao is not None and "ao_min" in spec:
        m &= ao >= float(spec["ao_min"])
    return m


def _apply_pose_transforms(V: np.ndarray, transforms: list[dict[str, Any]]) -> np.ndarray:
    """Apply smooth LBS-style declarative pose edits (rotation, translation, optional `scale_xyz`) to dense mesh V."""
    V = V.copy()
    for tf in transforms:
        pivot = np.array(tf["pivot"], dtype=np.float64)
        rot_deg = tf.get("rot_euler_deg", [0.0, 0.0, 0.0])
        R = Rot.from_euler("xyz", rot_deg, degrees=True).as_matrix()
        trans = np.array(tf.get("translate", [0.0, 0.0, 0.0]), dtype=np.float64)
        # Smooth sigmoid weight over box bounds
        w = np.ones(len(V), dtype=np.float64)
        sigma = float(tf.get("falloff", 0.02))
        sig = lambda t: 1.0 / (1.0 + np.exp(-np.clip(t / max(sigma, 1e-4), -50.0, 50.0)))
        box = tf.get("zone", {})
        if "x_min" in box:
            w *= sig(V[:, 0] - float(box["x_min"]))
        if "x_max" in box:
            w *= sig(float(box["x_max"]) - V[:, 0])
        if "y_min" in box:
            w *= sig(V[:, 1] - float(box["y_min"]))
        if "y_max" in box:
            w *= sig(float(box["y_max"]) - V[:, 1])
        if "z_min" in box:
            w *= sig(V[:, 2] - float(box["z_min"]))
        if "z_max" in box:
            w *= sig(float(box["z_max"]) - V[:, 2])
        if "mask_exclude" in tf:
            w *= (~_eval_zone_mask(tf["mask_exclude"], V)).astype(np.float64)
        # Optional anisotropic `scale_xyz` about the pivot (applied before the rotation): lets a recipe shrink or
        # flatten a sculpt region (e.g. melted plumes that a crisp CAD crest replaces) without touching topology.
        sc = np.array(tf.get("scale_xyz", [1.0, 1.0, 1.0]), dtype=np.float64)
        Vr = pivot + ((V - pivot) * sc) @ R.T + trans
        V = (1.0 - w[:, None]) * V + w[:, None] * Vr
    return V


def _apply_limb_poses(V: np.ndarray, cfg: dict[str, Any]) -> tuple[np.ndarray, dict[str, Any]]:
    """Generalized declarative smooth-LBS hero posing for A-pose/T-pose humanoid bosses.
    Takes joint coordinates (shoulder S0, elbow E0, wrist W0 on +X side; mirrored for -X),
    target arm/forearm/hand vectors, hand scale, finger curl, leg spread, and torso tilt."""
    V = V.copy()
    x, y, z = V.T
    pose_out: dict[str, Any] = {}

    def _nz(v: Any) -> np.ndarray:
        arr = np.asarray(v, dtype=np.float64)
        return arr / max(float(np.linalg.norm(arr)), 1e-12)

    def _ss(val: np.ndarray, a: float, b: float) -> np.ndarray:
        t = np.clip((val - a) / max(b - a, 1e-9), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    def _align(a: np.ndarray, b: np.ndarray) -> Rot:
        r, _ = Rot.align_vectors([_nz(b)], [_nz(a)])
        return r

    S0 = np.array(cfg.get("S0", [0.140, -0.042, 0.162]), dtype=np.float64)
    E0 = np.array(cfg.get("E0", [0.214, -0.048, 0.084]), dtype=np.float64)
    W0 = np.array(cfg.get("W0", [0.280, -0.078, -0.002]), dtype=np.float64)
    wing_y_lo, wing_y_hi = [float(v) for v in cfg.get("arm_y_exclude", [-0.006, 0.014])]
    wing_z_base = float(cfg.get("arm_wing_z_base", 0.172))
    wing_z_slope = float(cfg.get("arm_wing_z_slope", 0.62))

    for s, key in ((-1, "R"), (1, "L")):
        T = cfg.get(key)
        if not T:
            continue
        M = np.array([float(s), 1.0, 1.0])
        S, E, Wr = S0 * M, E0 * M, W0 * M
        rel = V - S
        u0 = _nz(E - S)
        f0 = _nz(Wr - E)
        Lu = float(np.linalg.norm(E - S))
        ax_se = rel @ u0
        wing_z_sep = wing_z_base - wing_z_slope * np.maximum(0.0, s * x - float(S0[0]))
        a = (
            _ss(s * x, float(S0[0]) - 0.008, float(S0[0]) + 0.022)
            * (1.0 - _ss(z, float(S0[2]) - 0.004, float(S0[2]) + 0.022))
            * (1.0 - _ss(y, wing_y_lo, wing_y_hi))
            * _ss(wing_z_sep - z, -0.014, 0.016)
            * _ss(z, float(W0[2]) - 0.103, float(W0[2]) - 0.083)
        )
        a = np.maximum(
            a,
            _ss(s * x, float(E0[0]) + 0.001, float(E0[0]) + 0.024)
            * (1.0 - _ss(z, float(E0[2]) + 0.001, float(E0[2]) + 0.031))
            * (1.0 - _ss(y, wing_y_lo - 0.012, wing_y_hi - 0.012)),
        )
        a[s * x <= float(S0[0]) - 0.02] = 0.0

        b = _ss(ax_se, Lu - 0.016, Lu + 0.016)
        c = _ss((V - Wr) @ f0, -0.006, 0.018)

        sc = float(T.get("scale", 1.0))
        if sc != 1.0:
            hw = a * b * c
            V = V + (hw * (sc - 1.0))[:, None] * (V - Wr)

        Rs = _align(u0, T["u"])
        E1 = S + Rs.apply(E - S)
        f1 = Rs.apply(f0)
        Re = _align(f1, T["f"])
        W1 = E1 + Re.apply(Rs.apply(Wr - E))
        f2 = Re.apply(f1)
        Rw = _align(f2, T["h"]) if T.get("h") is not None else Rot.identity()

        ps = S + Rs.apply(V - S)
        pe = E1 + Re.apply(ps - E1)
        pw = W1 + Rw.apply(pe - W1)

        if T.get("palm") is not None:
            hh = Rw.apply(f2)
            hm = (a * b * c > 0.45) & ((pw - W1) @ hh > 0.0)
            P_h = pw[hm]
            if len(P_h) > 6:
                npm = np.linalg.eigh(np.cov((P_h - P_h.mean(0)).T))[1][:, 0]
                if npm @ np.array([-s, 0.0, 0.0]) < 0:
                    npm = -npm
                tp = _nz(np.array(T["palm"]) - (np.array(T["palm"]) @ hh) * hh)
                cp = _nz(npm - (npm @ hh) * hh)
                th = np.arctan2(np.cross(cp, tp) @ hh, cp @ tp)
                Rw = Rot.from_rotvec(hh * th) * Rw
                pw = W1 + Rw.apply(pe - W1)

        new = (1.0 - b)[:, None] * ps + (b * (1.0 - c))[:, None] * pe + (b * c)[:, None] * pw
        V = (1.0 - a)[:, None] * V + a[:, None] * new

        h = Rw.apply(f2)
        hand = (a * b * c > 0.45) & ((V - W1) @ h > 0.0)
        P_h = V[hand]
        if len(P_h) > 6:
            mu = P_h.mean(0)
            _, evec = np.linalg.eigh(np.cov((P_h - mu).T))
            npalm = evec[:, 0]
            if npalm @ np.array([-s, 0.0, 0.0]) < 0:
                npalm = -npalm
        else:
            npalm = _nz(np.array([-s, 0.0, 0.15]))
        k_ax = _nz(np.cross(h, npalm))
        K_kn = W1 + 0.036 * sc * h
        extra: dict[str, Any] = {}
        curl = float(T.get("curl", 0.0))
        if curl:
            t_along = (V - W1) @ h
            wcurl = (a * b * c) * _ss(t_along, 0.028 * sc, 0.044 * sc)
            Rc = Rot.from_rotvec(k_ax * np.radians(curl))
            if (Rc.apply(K_kn + 0.05 * h - K_kn)) @ npalm < 0:
                Rc = Rot.from_rotvec(-k_ax * np.radians(curl))
            V = V + wcurl[:, None] * (K_kn + Rc.apply(V - K_kn) - V)
            if k_ax[2] < 0:
                k_ax = -k_ax
            extra = {
                "grip_point": (K_kn + 0.015 * sc * npalm - 0.002 * h).tolist(),
                "grip_axis": k_ax.tolist(),
            }
        pose_out[key] = {"S": S.tolist(), "E": E1.tolist(), "W": W1.tolist(), "h": h.tolist(), "palm": npalm.tolist(), **extra}
        x, y, z = V.T

    leg_deg = float(cfg.get("LEG_DEG", 0.0))
    if leg_deg != 0.0:
        hip = np.array(cfg.get("HIP", [0.068, -0.045, -0.055]), dtype=np.float64)
        for s in (-1, 1):
            H = hip * np.array([float(s), 1.0, 1.0])
            wl = _ss(s * V[:, 0], 0.008, 0.040) * (1.0 - _ss(V[:, 2], float(hip[2]) - 0.03, float(hip[2]) + 0.03))
            Rl = Rot.from_rotvec([0.0, s * np.radians(leg_deg), 0.0])
            V = V + wl[:, None] * (H + Rl.apply(V - H) - V)

    tilt_deg = float(cfg.get("TILT_DEG", 0.0))
    if tilt_deg != 0.0:
        wt = _ss(V[:, 2], 0.00, 0.08)
        Rt = Rot.from_rotvec([np.radians(tilt_deg), 0.0, 0.0])
        piv = np.array([0.0, 0.0, 0.04], dtype=np.float64)
        V = V + wt[:, None] * (piv + Rt.apply(V - piv) - V)

    return V, pose_out


def taubin_smooth_zones(V: np.ndarray, F: np.ndarray, zones: list[dict[str, Any]]) -> np.ndarray:
    """Zone-masked Taubin (lambda/mu) smoothing of the DENSE sculpt before baking and QEM.

    Image-to-3D sculpts carry sub-facet relief (feather barbs, quilting, scale texture, pitted trim) that a
    5-9k triangle budget cannot represent; decimating it produces the crumpled, pinched facets fresh visual
    judges reject as `melted_geometry`. Each zone dict is a normal `_eval_zone_mask` spec plus
    `iters` (default 12), `lam` (0.5), `mu` (-0.53) and `feather` (0.35: blend weight falloff, in zone-mask
    neighbour-averaging passes, so the smoothed patch has no visible border). Taubin's alternating
    shrink/inflate steps keep the silhouette volume, unlike the v3 dense Laplacian crush. Topology, face
    colours and vertex count are unchanged.
    """
    from scipy.sparse import coo_matrix, diags

    n = len(V)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=0)
    e = np.concatenate([e, e[:, ::-1]], axis=0)
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    A.data[:] = 1.0
    deg = np.asarray(A.sum(axis=1)).ravel()
    W = diags(1.0 / np.maximum(deg, 1.0)) @ A          # row-normalised umbrella operator
    V = np.asarray(V, dtype=np.float64).copy()
    for z in zones:
        w = _eval_zone_mask(z, V).astype(np.float64)
        for _ in range(int(round(float(z.get("feather", 0.35)) * 10))):
            w = np.maximum(w, 0.0) * 0.5 + (W @ w) * 0.5   # soft falloff across the zone border
        if float(w.max()) <= 0.0:
            continue
        lam, mu = float(z.get("lam", 0.5)), float(z.get("mu", -0.53))
        for _ in range(int(z.get("iters", 12))):
            V = V + (lam * w)[:, None] * (W @ V - V)
            V = V + (mu * w)[:, None] * (W @ V - V)
    return V


def _apply_imprints(V: np.ndarray, F: np.ndarray, C: np.ndarray, M: np.ndarray, imprints: list[dict[str, Any]]):
    """Apply declarative iso-contour imprints (ellipsoids, boxes, spheres) before segmentation."""
    for imp in imprints:
        kind = imp.get("kind", "ellipsoid")
        if kind == "ellipsoid":
            cx, cy, cz, rx, ry, rz = [float(x) for x in imp["params"]]
            d = (V - np.array([cx, cy, cz])) / np.array([max(rx, 1e-6), max(ry, 1e-6), max(rz, 1e-6)])
            s = (d * d).sum(axis=1) - 1.0
        elif kind == "sphere":
            cx, cy, cz, rad = [float(x) for x in imp["params"]]
            s = np.linalg.norm(V - np.array([cx, cy, cz]), axis=1) - rad
        else:
            continue
        fc = V[F].mean(axis=1)
        zone = _eval_zone_mask(imp.get("zone", {}), fc)
        V, F, parent, _ = OPS.imprint(V, F, s, zone)
        C = C[parent]
        M = M[parent]
    return V, F, C, M


# ------------------------------------------------------------------ Zero-degenerate integer quantize & sort
def osrs_coords(g: np.ndarray) -> np.ndarray:
    """Native boss frame (+x right, +y back, +z up) -> rev-239 cache (+x, -z_up, +y_back)."""
    return g[:, [0, 2, 1]] * np.array([1.0, -1.0, 1.0], dtype=np.float64)


def snap_vertices_normal(V_game: np.ndarray, F: np.ndarray) -> tuple[np.ndarray, int]:
    """Round game coordinates to whole OSRS units without merging distinct vertices or collapsing faces:
    offenders step 1 u cleanly along their vertex normal (ported from trellis_to_osrs.snap -> 0 random axis nudges!)."""
    Vr = np.rint(V_game).astype(np.int64)
    n = len(V_game)
    vn = np.zeros((n, 3), dtype=np.float64)
    _, fn, ar = OPS.face_geom(V_game, F)
    for k in range(3):
        np.add.at(vn, F[:, k], fn * ar[:, None])
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]
    steps = [np.sign(np.rint(vn * s)).astype(np.int64) for s in (1.0, 1.5)]
    moved = 0
    for it in range(6):
        key: dict[tuple[int, int, int], int] = {}
        clash: set[int] = set()
        for i, p in enumerate(map(tuple, Vr.tolist())):
            if p in key:
                clash.add(i)
            else:
                key[p] = i
        a, b, cc = Vr[F[:, 0]], Vr[F[:, 1]], Vr[F[:, 2]]
        zero = np.linalg.norm(np.cross(b - a, cc - a), axis=1) == 0
        bad = clash | set(F[zero][:, 0].tolist())
        if not bad:
            break
        for i in bad:
            for st in (steps[0][i], steps[1][i], -steps[0][i], np.array([0, 0, 1], dtype=np.int64), np.array([1, 0, 0], dtype=np.int64)):
                cand = tuple((Vr[i] + st * (1 + it // 2)).tolist())
                if cand not in key:
                    key.pop(tuple(Vr[i].tolist()), None)
                    Vr[i] = cand
                    key[cand] = i
                    moved += 1
                    break
    return Vr.astype(np.float64), moved


def quantize_no_degenerates(V_game: np.ndarray, F: np.ndarray, attrs: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray, list[np.ndarray], dict[str, int]]:
    """Snap to whole OSRS units along vertex normals first (zero-distortion thin-rim preservation),
    then eliminate any remaining zero-area triangles WITHOUT opening a closed manifold."""
    V_snapped, snap_moved = snap_vertices_normal(V_game, F)
    Vo = np.rint(osrs_coords(V_snapped)).astype(np.int32)
    F = np.asarray(F, dtype=np.int64).copy()
    attrs = [a.copy() for a in attrs]

    def area2(V_: np.ndarray, Fs: np.ndarray) -> np.ndarray:
        a, b, c = V_[Fs[:, 0]].astype(np.float64), V_[Fs[:, 1]].astype(np.float64), V_[Fs[:, 2]].astype(np.float64)
        return np.linalg.norm(np.cross(b - a, c - a), axis=1)

    # Pre-index occupied integer coordinates once (updated incrementally!)
    occ: set[tuple[int, int, int]] = set(map(tuple, Vo.tolist()))
    flips = 0
    collapses = 0
    nudges = 0
    for _ in range(320):
        ar = area2(Vo, F)
        bad = np.flatnonzero(ar == 0)
        if len(bad) == 0:
            break
        progressed = False
        # Build vertex -> faces adjacency once per outer round (O(F))
        v2f: dict[int, list[int]] = {}
        for idx_f, (v0, v1, v2) in enumerate(F.tolist()):
            v2f.setdefault(v0, []).append(idx_f)
            v2f.setdefault(v1, []).append(idx_f)
            v2f.setdefault(v2, []).append(idx_f)
        touched_f: set[int] = set()
        for fi in bad.tolist():
            if fi in touched_f:
                continue
            f = F[fi]
            # Fast local integer nudge (radius 1 first, then radius 2 fallback -> guaranteed manifold-preserving!)
            done = False
            for rad in (1, 2):
                for vi in f.tolist():
                    orig = (int(Vo[vi, 0]), int(Vo[vi, 1]), int(Vo[vi, 2]))
                    inc = v2f.get(vi, [])
                    if any(x in touched_f for x in inc):
                        continue
                    inc_arr = np.asarray(inc, dtype=np.int64)
                    bad_before = int((area2(Vo, F[inc_arr]) == 0).sum())
                    found = None
                    rng = (-1, 0, 1) if rad == 1 else (-2, -1, 0, 1, 2)
                    for dx in rng:
                        for dy in rng:
                            for dz in rng:
                                if dx == 0 and dy == 0 and dz == 0:
                                    continue
                                if rad == 2 and max(abs(dx), abs(dy), abs(dz)) < 2:
                                    continue
                                cand = (orig[0] + dx, orig[1] + dy, orig[2] + dz)
                                if cand in occ:
                                    continue
                                Vo[vi] = cand
                                if int((area2(Vo, F[inc_arr]) == 0).sum()) < bad_before:
                                    found = cand
                                    break
                            if found is not None:
                                break
                        if found is not None:
                            break
                    if found is not None:
                        occ.discard(orig)
                        occ.add(found)
                        Vo[vi] = found
                        touched_f.update(inc)
                        nudges += 1
                        done = True
                        progressed = True
                        break
                    Vo[vi] = orig
                if done:
                    break
            if not done:
                # Try local edge flip (non-zero edge) OR manifold-safe zero-length vertex collapse!
                P = Vo[f].astype(np.float64)
                el = [float(np.linalg.norm(P[(k + 1) % 3] - P[k])) for k in range(3)]
                if min(el) > 0.0:
                    k = int(np.argmax(el))
                    a, b, c = int(f[k]), int(f[(k + 1) % 3]), int(f[(k + 2) % 3])
                    nb = [j for j in (set(v2f.get(a, [])) & set(v2f.get(b, []))) if j != fi and j not in touched_f]
                    if len(nb) == 1:
                        j = nb[0]
                        d_list = [int(v) for v in F[j] if v not in (a, b)]
                        if len(d_list) == 1:
                            d = d_list[0]
                            if not (set(v2f.get(c, [])) & set(v2f.get(d, []))):
                                cand_pair = np.array([[c, a, d], [c, d, b]], dtype=np.int64)
                                if (area2(Vo, cand_pair) > 0).all():
                                    F[fi] = cand_pair[0]
                                    F[j] = cand_pair[1]
                                    touched_f.add(fi)
                                    touched_f.add(j)
                                    flips += 1
                                    progressed = True
                else:
                    # Two distinct vertices rounded to the exact same integer coordinate: collapse u<-v if Euler link holds!
                    k = int(np.argmin(el))
                    u, v = int(f[k]), int(f[(k + 1) % 3])
                    fu = set(v2f.get(u, []))
                    fv = set(v2f.get(v, []))
                    if not any(x in touched_f for x in (fu | fv)):
                        shared_uv = fu & fv
                        nu = {int(w) for i_f in fu for w in F[i_f]} - {u}
                        nv = {int(w) for i_f in fv for w in F[i_f]} - {v}
                        if len(shared_uv) == 2 and len(nu & nv) == 2:
                            # Mark collapse and rebuild cleanly at end of outer pass
                            F = np.where(F == v, u, F)
                            keep_m = ~((F[:, 0] == F[:, 1]) | (F[:, 1] == F[:, 2]) | (F[:, 0] == F[:, 2]))
                            F = F[keep_m]
                            attrs = [a_[keep_m] for a_ in attrs]
                            collapses += 1
                            progressed = True
                            break  # Break inner loop to refresh v2f indices cleanly after face removal!
        if not progressed:
            break
    used = np.unique(F)
    rm = -np.ones(len(Vo), dtype=np.int64)
    rm[used] = np.arange(len(used))
    Vo, F = Vo[used], rm[F]
    return Vo, F, attrs, {
        "flips": flips,
        "collapses": collapses,
        "nudges": nudges,
        "dropped": 0,
        "degenerate_left": int((area2(Vo, F) == 0).sum()),
    }


def spatial_sort_mesh(Vo: np.ndarray, F: np.ndarray, attrs: list[np.ndarray]):
    """Sort vertices along Y/X/Z and faces by index locality to minimize signed-smart delta byte size."""
    order = np.lexsort((Vo[:, 2], Vo[:, 0], Vo[:, 1]))
    inv = np.empty_like(order)
    inv[order] = np.arange(len(order))
    Vo2 = Vo[order]
    F2 = inv[F]
    f_ord = np.lexsort((F2.max(axis=1), F2.min(axis=1)))
    return Vo2, F2[f_ord], [a[f_ord] for a in attrs]


# ------------------------------------------------------------------ Public Pipeline Entrypoint
def convert_trellis_crisp_osrs(
    glb_path: str | Path,
    recipe: dict[str, Any],
    out_dir: str | Path,
    *,
    from_stage: str = "dense",
    cad_accessories: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run the full 6-stage Crisp AI3D-to-OSRS pipeline with `.npz` stage caching.

    `from_stage`: `"dense"` | `"baked"` | `"segmented"` | `"faired"` | `"reduced"` | `"assemble"`
    """
    t_start = time.time()
    glb = Path(glb_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)

    stages = ["dense", "baked", "segmented", "faired", "reduced", "polish", "assemble"]
    start_idx = stages.index(from_stage) if from_stage in stages else 0

    materials = recipe["materials"]
    K = len(materials)
    mat_by_name = {m["name"]: i for i, m in enumerate(materials)}
    protected_mats = tuple(mat_by_name[n] for n in recipe.get("protected_materials", []) if n in mat_by_name)

    # ---- STAGE 1: DENSE EXTRACTION ----
    dense_npz = work / "dense.npz"
    if start_idx <= 0 or not dense_npz.is_file():
        import trimesh

        m = trimesh.load(str(glb), force="mesh", process=False)
        v = np.asarray(m.vertices, dtype=np.float64)[:, [0, 2, 1]] * np.array([1.0, -1.0, 1.0])
        # Normalize height to 1.0 and ground z_min at 0 (unless recipe requests raw coords)
        if recipe.get("normalize_unit_height", True):
            zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
            h = max(zmax - zmin, 1e-6)
            cx = 0.5 * (float(v[:, 0].min()) + float(v[:, 0].max()))
            cy = 0.5 * (float(v[:, 1].min()) + float(v[:, 1].max()))
            v = (v - np.array([cx, cy, zmin])) / h
        f = np.asarray(m.faces, dtype=np.int64)
        mat = m.visual.material
        if hasattr(mat, "baseColorTexture") and mat.baseColorTexture is not None and m.visual.uv is not None:
            base = np.asarray(mat.baseColorTexture.convert("RGB"), dtype=np.float32) / 255.0
            mr = (
                np.asarray(mat.metallicRoughnessTexture.convert("RGB"), dtype=np.float32) / 255.0
                if getattr(mat, "metallicRoughnessTexture", None) is not None
                else None
            )
            uv = np.asarray(m.visual.uv, dtype=np.float64)
            bary = np.array(
                [[1 / 3, 1 / 3, 1 / 3], [0.6, 0.2, 0.2], [0.2, 0.6, 0.2], [0.2, 0.2, 0.6], [0.45, 0.45, 0.1], [0.1, 0.45, 0.45], [0.45, 0.1, 0.45]]
            )
            taps = np.einsum("kj,fjd->fkd", bary, uv[f])
            col = _bilinear_sample(base, taps.reshape(-1, 2)).reshape(len(f), 7, 3)
            col_lin = (np.clip(col, 0.0, 1.0) ** 2.2).mean(axis=1) ** (1.0 / 2.2)
            met = _bilinear_sample(mr, taps.reshape(-1, 2)).reshape(len(f), 7, 3).mean(axis=1) if mr is not None else np.zeros((len(f), 3))
        else:
            col_lin = np.full((len(f), 3), 0.5, dtype=np.float64)
            met = np.zeros((len(f), 3), dtype=np.float64)

        vu, ids = np.unique(v.round(5), axis=0, return_inverse=True)
        f = ids.reshape(-1)[f]
        tm = trimesh.Trimesh(vu, f, process=False)
        good = tm.nondegenerate_faces() & tm.unique_faces()
        f, col_lin, met = f[good], col_lin[good], met[good]

        # Shell filtering
        min_sh = int(recipe.get("shells_min_faces", 300))
        keep_mode = recipe.get("keep_shells", "all")
        sh_lab = OPS._shell_labels(f, len(vu))
        sh_cnt = np.bincount(sh_lab)
        if keep_mode == "largest":
            km = sh_lab == sh_cnt.argmax()
        else:
            km = sh_cnt[sh_lab] >= min_sh
        f, col_lin, met = f[km], col_lin[km], met[km]
        used = np.unique(f)
        rm = -np.ones(len(vu), dtype=np.int64)
        rm[used] = np.arange(len(used))
        V, F = vu[used], rm[f]

        # Optional inner-wall stripping via Blender escape rays + harmonic membrane repair
        if recipe.get("strip_inner_walls", True):
            esc = blender_bake("esc2", V, F, maxd=float(recipe.get("esc_offset", 0.002)), nray=int(recipe.get("esc_rays", 48)))["ESC"]
            V, F, [col_lin, met], _ = strip_inner_walls(
                V, F, [col_lin, met], esc,
                min_island_faces=int(recipe.get("min_island_faces", 60)),
                use_membrane=bool(recipe.get("use_membrane", True)),
            )
            # Re-filter shells AFTER strip_inner_walls so membrane repair never leaves tiny detached lumps!
            sh_lab2 = OPS._shell_labels(F, len(V))
            sh_cnt2 = np.bincount(sh_lab2)
            km2 = (sh_lab2 == sh_cnt2.argmax()) if keep_mode == "largest" else (sh_cnt2[sh_lab2] >= min_sh)
            if not km2.all():
                F, col_lin, met = F[km2], col_lin[km2], met[km2]
                used2 = np.unique(F)
                rm2 = -np.ones(len(V), dtype=np.int64)
                rm2[used2] = np.arange(len(used2))
                V, F = V[used2], rm2[F]
        else:
            V, F, src, _ = OPS.repair_manifold(V, F, min_faces=20, rounds=6)
            ok = src >= 0
            c0 = V[F[ok]].mean(axis=1) if ok.any() else np.zeros((1, 3))
            C_new = np.zeros((len(F), 3))
            M_new = np.zeros((len(F), 3))
            C_new[ok] = col_lin[src[ok]]
            M_new[ok] = met[src[ok]]
            if (~ok).any():
                q = cKDTree(c0).query(V[F[~ok]].mean(axis=1))[1]
                C_new[~ok] = C_new[ok][q]
                M_new[~ok] = M_new[ok][q]
            col_lin, met = C_new, M_new

        if recipe.get("blender_union", False):
            c_old = V[F].mean(axis=1)
            Vu, Fu = OPS.blender_manifold_union(V, F)
            q = cKDTree(c_old).query(Vu[Fu].mean(axis=1))[1]
            V, F, col_lin, met = Vu, Fu, col_lin[q], met[q]

        if recipe.get("limb_poses"):
            V, pose_info = _apply_limb_poses(V, recipe["limb_poses"])
            (work / "pose_auto.json").write_text(json.dumps(pose_info, indent=2), encoding="utf-8")

        if recipe.get("pose_transforms"):
            V = _apply_pose_transforms(V, recipe["pose_transforms"])

        if recipe.get("dense_smooth_zones"):
            V = taubin_smooth_zones(V, F, recipe["dense_smooth_zones"])

        if recipe.get("imprints"):
            V, F, col_lin, met = _apply_imprints(V, F, col_lin, met, recipe["imprints"])

        np.savez(dense_npz, V=V, F=F, C=col_lin, M=met)
    else:
        d = np.load(dense_npz)
        V, F, col_lin, met = d["V"], d["F"], d["C"], d["M"]

    # ---- STAGE 2: MICRO-AO & CONVEXITY BAKE ----
    baked_npz = work / "baked.npz"
    if start_idx <= 1 or not baked_npz.is_file():
        ao_v = blender_bake("ao", V, F, maxd=float(recipe.get("ao_radius", 0.09)), nray=int(recipe.get("ao_rays", 128)))["AO"]
        ao_f = ao_v[F].mean(axis=1)
        conv_r = float(recipe.get("convexity_radius", 0.025))
        conv_v = convexity(V, F, conv_r)
        conv_f = conv_v[F].mean(axis=1)
        np.savez(baked_npz, AO_V=ao_v, AO_F=ao_f, CONV_V=conv_v, CONV_F=conv_f)
    else:
        b = np.load(baked_npz)
        ao_v, ao_f, conv_v, conv_f = b["AO_V"], b["AO_F"], b["CONV_V"], b["CONV_F"]

    # ---- STAGE 3: SEMANTIC LAB/MRF SEGMENTATION & TONAL SUB-LABELS ----
    seg_npz = work / "segmented.npz"
    if start_idx <= 2 or not seg_npz.is_file():
        fc, fn, _ = OPS.face_geom(V, F)
        lab_c = srgb_to_lab(col_lin)
        unary = np.full((len(F), K), 20.0, dtype=np.float64)
        force_mat = -np.ones(len(F), dtype=np.int64)

        for mi, mdef in enumerate(materials):
            if "lab_channel_ranges" in mdef:
                # Soft sigmoid channel score matching k10_body_hd / mk2_body_hd Lab rules
                p = np.ones(len(F), dtype=np.float64)
                L_, A_, B_ = lab_c[:, 0], lab_c[:, 1], lab_c[:, 2]
                ch_map = {"L": L_, "a": A_, "b": B_}
                sig = lambda x: 1.0 / (1.0 + np.exp(-np.clip(x, -40.0, 40.0)))
                for ch_name, rng in mdef["lab_channel_ranges"].items():
                    vals = ch_map[ch_name]
                    soft = float(rng.get("soft", 3.0))
                    if "min" in rng:
                        p *= sig((vals - float(rng["min"])) / soft)
                    if "max" in rng:
                        p *= sig((float(rng["max"]) - vals) / soft)
                unary[:, mi] = float(mdef.get("channel_weight", 2.8)) * (1.0 - p) + float(mdef.get("prior_cost", 0.15))
            else:
                protos = []
                for p_item in mdef.get("lab_prototypes", []):
                    if isinstance(p_item, str):
                        protos.append(hex_to_lab(p_item))
                    else:
                        protos.append(np.array(p_item, dtype=np.float64))
                if protos:
                    P_arr = np.stack(protos, axis=0)
                    w_lab = np.array(mdef.get("lab_weights", [0.65, 1.25, 1.25]), dtype=np.float64)
                    diff = (lab_c[:, None, :] - P_arr[None, :, :]) * w_lab[None, None, :]
                    dist = np.linalg.norm(diff, axis=2).min(axis=1)
                    unary[:, mi] = dist / float(mdef.get("lab_scale", 14.0)) + float(mdef.get("prior_cost", 0.0))
                else:
                    unary[:, mi] = float(mdef.get("prior_cost", 8.0))
            if "metallic_bonus" in mdef:
                unary[:, mi] -= float(mdef["metallic_bonus"]) * met[:, 2]
            if "allow_zones" in mdef:
                allow = np.zeros(len(F), dtype=bool)
                for az in mdef["allow_zones"]:
                    allow |= _eval_zone_mask(az, fc, fn, conv_f, ao_f)
                unary[~allow, mi] = 50.0
            for zb in mdef.get("zone_bonuses", []):
                zm = _eval_zone_mask(zb, fc, fn, conv_f, ao_f)
                unary[zm, mi] += float(zb.get("cost_delta", -4.0))
            for zf in mdef.get("zone_forces", []):
                zm = _eval_zone_mask(zf, fc, fn, conv_f, ao_f)
                force_mat[zm] = mi

        mat_lab = mrf_segment(
            V, F, unary,
            lam=float(recipe.get("mrf_lambda", 2.2)),
            crease_deg=float(recipe.get("mrf_crease_deg", 28.0)),
            crease_w=float(recipe.get("mrf_crease_w", 0.25)),
            iters=int(recipe.get("mrf_iters", 30)),
        )
        mat_lab = island_cleanup(
            V, F, mat_lab, K,
            min_area=float(recipe.get("island_min_area", 0.00018)),
            keep_small=protected_mats,
            small_frac=0.15,
        )
        # Apply hard force zones AFTER MRF & island cleanup so thin eyes/rifts/crowns stay razor sharp
        forced = force_mat >= 0
        mat_lab[forced] = force_mat[forced]

        # Compute 4-step AO + convexity + rear-lift tonal sub-labels per material (0 = brightest, N-1 = deepest)
        tone = np.zeros(len(F), dtype=np.int64)
        rear_lift = float(recipe.get("rear_lift", 0.22))
        for mi, mdef in enumerate(materials):
            sel = mat_lab == mi
            if not sel.any():
                continue
            n_steps = len(mdef["palette"])
            if n_steps <= 1:
                tone[sel] = 0
                continue
            # Higher score = darker (more AO, concave, low facing)
            score = (
                1.0 * ao_f[sel]
                - float(mdef.get("conv_weight", 0.55)) * np.clip(conv_f[sel], -0.4, 0.4)
                - float(mdef.get("up_weight", 0.12)) * fn[sel, 2]
            )
            # Lift rear-facing darks (+y back) so rear34 never crushes below L14!
            rear_mask = fn[sel, 1] > 0.15
            score = np.where(rear_mask, score - rear_lift, score)
            qs = np.linspace(0.0, 1.0, n_steps + 1)[1:-1]
            bins = np.quantile(score, qs)
            t_idx = np.digitize(score, bins)
            # Clamp rear-facing faces away from darkest tone step if material is dark
            if mdef.get("clamp_rear_darkest", True) and n_steps >= 3:
                t_idx = np.where(rear_mask & (t_idx == n_steps - 1), n_steps - 2, t_idx)
            tone[sel] = t_idx

        # Apply explicit tone overrides for emissive/glowing zones
        tone_locked = forced.copy()
        if protected_mats:
            tone_locked |= np.isin(mat_lab, list(protected_mats))
        for tov in recipe.get("tone_overrides", []):
            zm = _eval_zone_mask(tov, fc, fn, conv_f, ao_f)
            if "material" in tov and tov["material"] in mat_by_name:
                zm &= mat_lab == mat_by_name[tov["material"]]
            tone[zm] = int(tov["tone"])
            tone_locked |= zm

        # Smooth noisy intra-material tone checkerboards BEFORE QEM so seam chains stay crisp and never stall QEM!
        n_tones_by_mat = {
            mi: len(mdef["palette"])
            for mi, mdef in enumerate(materials)
            if mi not in protected_mats and len(mdef["palette"]) > 1
        }
        tone = smooth_tones_in_material(
            V, F, mat_lab, tone, tone_locked, n_tones_by_mat,
            min_faces=int(recipe.get("tone_min_faces", 20)),
        )

        # Re-enforce rear-facing floor on dark materials after tone smoothing
        for mi, mdef in enumerate(materials):
            if mdef.get("clamp_rear_darkest", True) and len(mdef["palette"]) >= 3:
                rear_sel = (mat_lab == mi) & (fn[:, 1] > 0.15) & ~tone_locked
                tone[rear_sel] = np.minimum(tone[rear_sel], len(mdef["palette"]) - 2)

        L_dense = mat_lab * 8 + tone
        np.savez(seg_npz, MAT=mat_lab, TONE=tone, L=L_dense)
    else:
        s = np.load(seg_npz)
        mat_lab, tone, L_dense = s["MAT"], s["TONE"], s["L"]

    # ---- STAGE 4: SURFACE-CONSTRAINED BOUNDARY FAIRING ----
    faired_npz = work / "faired.npz"
    if start_idx <= 3 or not faired_npz.is_file():
        Vf, fair_info = fair_boundaries(V, F, L_dense, iters=int(recipe.get("fair_iters", 8)), step=float(recipe.get("fair_step", 0.45)))
        np.savez(faired_npz, V=Vf)
    else:
        Vf = np.load(faired_npz)["V"]

    # ---- STAGE 5: FEATURE-WEIGHTED SEAM-LOCKED HD QEM + ANTI-SLIVER POLISH ----
    red_npz = work / "reduced.npz"
    if start_idx <= 4 or not red_npz.is_file():
        target_tris = int(recipe.get("target_body_tris", 7600))
        # Build automatic upper-body + declarative landmark hero_weights
        vw = np.ones(len(V), dtype=np.float64)
        # Default upper-body / head protection (top 30% of height)
        z_hi = float(V[:, 2].max())
        z_lo = float(V[:, 2].min())
        z_norm = (V[:, 2] - z_lo) / max(z_hi - z_lo, 1e-6)
        vw += float(recipe.get("default_head_weight", 2.0)) * (1.0 / (1.0 + np.exp(-np.clip((z_norm - 0.72) / 0.04, -40, 40))))
        for hw in recipe.get("hero_weights", []):
            zm = _eval_zone_mask(hw, V)
            vw[zm] += float(hw.get("weight", 4.0))

        Vo, Fo, Lo, qinfo = QEM.decimate(
            Vf, F, L_dense, target_tris,
            seam_share=float(recipe.get("seam_share", 0.42)),
            vw=vw,
            qmin=float(recipe.get("qem_qmin", 0.08)),
            qpen=float(recipe.get("qem_qpen", 0.7)),
        )
        Fo, [Lo], _ = OPS.strip_duplicate_fin_pairs(Fo, Lo)
        Vr = relax_interior(Vo, Fo, Lo, V, F, iters=int(recipe.get("relax_iters", 6)), step=float(recipe.get("relax_step", 0.35)))
        Fo, _ = OPS.flip_quality_edges(Vr, Fo, Lo, max_dih=float(recipe.get("flip_max_dih", 15.0)), passes=35)

        def _prot_mask(V_: np.ndarray, F_: np.ndarray, L_: np.ndarray) -> np.ndarray:
            pm = np.zeros(len(V_), dtype=bool)
            for hw in recipe.get("hero_weights", []):
                if hw.get("protect", True):
                    pm |= _eval_zone_mask(hw, V_)
            if protected_mats:
                pm[F_[np.isin(L_ // 8, list(protected_mats))].ravel()] = True
            return pm

        # Gentle needle collapse preserving Lo (MAT*8 + 128-ray Micro-AO TONE!) & hero details (fingers/boots/crests)!
        needle_ratio = float(recipe.get("needle_ratio", 0.45))
        needle_ndev = float(recipe.get("needle_max_ndev", 14.0))
        for _ in range(3):
            Fo, Lo, nc = OPS.collapse_needles(
                Vr, Fo, Lo, ratio=needle_ratio, max_ndev=needle_ndev, passes=2,
                protect=_prot_mask(Vr, Fo, Lo),
            )
            Fo, [Lo], _ = OPS.strip_duplicate_fin_pairs(Fo, Lo)
            Fo, _ = OPS.flip_quality_edges(Vr, Fo, Lo, max_dih=float(recipe.get("flip_max_dih", 15.0)), passes=25)
            if nc == 0:
                break

        # Targeted strict local sliver bisection ONLY if sliver_share exceeds cap (preserves Lo = MAT*8 + TONE!)
        sliver_cap = float(recipe.get("sliver_target_cap", 0.19))
        ms = int(recipe.get("max_sliver_splits", 300))
        if OPS.sliver_share(Vr, Fo) > sliver_cap and ms > 0:
            Vr, Fo, Lo, _ = OPS.split_slivers_local_strict(Vr, Fo, Lo, max_splits=ms, thr=5.8)
            Vr = OPS.fair_sliver_vertices(Vr, Fo, Lo, protected_mats=protected_mats, extra_locked_mask=_prot_mask(Vr, Fo, Lo), iters=12)
            Fo, _ = OPS.flip_quality_edges(Vr, Fo, Lo, max_dih=24.0, passes=20)
            Fo, [Lo], _ = OPS.strip_duplicate_fin_pairs(Fo, Lo)

        # Compact unused vertices & preserve 128-ray Micro-AO TONE_o = Lo % 8!
        used = np.unique(Fo)
        rm = -np.ones(len(Vr), dtype=np.int64)
        rm[used] = np.arange(len(used))
        Vr, Fo = Vr[used], rm[Fo]

        MAT_o = (Lo // 8).astype(np.int64)
        TONE_o = (Lo % 8).astype(np.int64)
        MAT_o, TONE_o = OPS.clean_isolated_mat_specks(Fo, MAT_o, TONE_o, protected_mats=protected_mats, max_faces=4)
        TONE_o = OPS.clean_tone_islands(
            Fo, MAT_o, TONE_o, protected_mats=protected_mats,
            max_island_faces=int(recipe.get("post_qem_tone_island_max", 8)),
        )
        Lo = MAT_o * 8 + TONE_o
        np.savez(red_npz, V=Vr, F=Fo, L=Lo, MAT=MAT_o, TONE=TONE_o)
    else:
        r = np.load(red_npz)
        Vr, Fo, Lo, MAT_o, TONE_o = r["V"], r["F"], r["L"], r["MAT"], r["TONE"]

    # ---- STAGE 5B: CRISP ANTI-SLIVER POLISH, FORGED BEVEL ALIGNMENT & FINAL TONE OVERRIDES ----
    pol_npz = work / "polished.npz"
    if start_idx <= 5 or not pol_npz.is_file():
        sliver_cap = float(recipe.get("sliver_target_cap", 0.185))
        ms_pol = int(recipe.get("polish_extra_splits", 220))
        extra_lock = np.zeros(len(Vr), dtype=bool)
        for hw in recipe.get("hero_weights", []):
            if hw.get("protect", True):
                extra_lock |= _eval_zone_mask(hw, Vr)
        if protected_mats:
            extra_lock[Fo[np.isin(Lo // 8, list(protected_mats))].ravel()] = True

        # Exact k10_polish_slivers sequence when slivers exceed cap: protected needle collapse + near-planar flips + splits + fair!
        if OPS.sliver_share(Vr, Fo) > sliver_cap:
            for _ in range(6):
                cur_prot = np.zeros(len(Vr), dtype=bool)
                for hw in recipe.get("hero_weights", []):
                    if hw.get("protect", True):
                        cur_prot |= _eval_zone_mask(hw, Vr)
                if protected_mats:
                    cur_prot[Fo[np.isin(Lo // 8, list(protected_mats))].ravel()] = True
                Fo, Lo, nc = OPS.collapse_needles(Vr, Fo, Lo, ratio=0.76, max_ndev=22.0, passes=2, protect=cur_prot)
                Fo, [Lo], _ = OPS.strip_duplicate_fin_pairs(Fo, Lo)
                Fo, _ = OPS.flip_quality_edges(Vr, Fo, Lo, max_dih=32.0, passes=16)
                Fo, Lo, _ = OPS.flip_same_mat_near_planar(Vr, Fo, Lo, protected_mats=protected_mats, max_dih=22.0, thr=5.4, passes=12)
                if nc == 0 or OPS.sliver_share(Vr, Fo) <= sliver_cap:
                    break
            used_p = np.unique(Fo)
            rm_p = -np.ones(len(Vr), dtype=np.int64)
            rm_p[used_p] = np.arange(len(used_p))
            Vr, Fo = Vr[used_p], rm_p[Fo]
            if OPS.sliver_share(Vr, Fo) > sliver_cap and ms_pol > 0:
                Vr, Fo, Lo, _ = OPS.split_slivers_local_strict(Vr, Fo, Lo, max_splits=ms_pol // 2, thr=5.8)
                Fo, [Lo], _ = OPS.strip_duplicate_fin_pairs(Fo, Lo)
                Vr = OPS.fair_sliver_vertices(Vr, Fo, Lo, protected_mats=protected_mats, extra_locked_mask=None, iters=18)
                Fo, _ = OPS.flip_quality_edges(Vr, Fo, Lo, max_dih=32.0, passes=20)
                Fo, Lo, _ = OPS.flip_same_mat_near_planar(Vr, Fo, Lo, protected_mats=protected_mats, max_dih=24.0, thr=5.4, passes=12)
                if OPS.sliver_share(Vr, Fo) > sliver_cap:
                    Vr, Fo, Lo, _ = OPS.split_slivers_local_strict(Vr, Fo, Lo, max_splits=ms_pol // 2, thr=5.4)
                    Fo, [Lo], _ = OPS.strip_duplicate_fin_pairs(Fo, Lo)
                    Vr = OPS.fair_sliver_vertices(Vr, Fo, Lo, protected_mats=protected_mats, extra_locked_mask=None, iters=14)
                    Fo, _ = OPS.flip_quality_edges(Vr, Fo, Lo, max_dih=32.0, passes=16)
                if OPS.sliver_share(Vr, Fo) > sliver_cap:
                    # Intra-material needle fallback (MAT seams & hero_weights stay 100% locked; tones restored by align/clean)
                    cur_prot2 = np.zeros(len(Vr), dtype=bool)
                    for hw in recipe.get("hero_weights", []):
                        if hw.get("protect", True):
                            cur_prot2 |= _eval_zone_mask(hw, Vr)
                    if protected_mats:
                        cur_prot2[Fo[np.isin(Lo // 8, list(protected_mats))].ravel()] = True
                    Fo, Mo_tmp, _ = OPS.collapse_needles(Vr, Fo, (Lo // 8) * 8, ratio=0.76, max_ndev=20.0, passes=4, protect=cur_prot2)
                    Lo = Mo_tmp
                    Fo, [Lo], _ = OPS.strip_duplicate_fin_pairs(Fo, Lo)
                    Vr = OPS.fair_sliver_vertices(Vr, Fo, Lo, protected_mats=protected_mats, extra_locked_mask=cur_prot2, iters=20)
                    Fo, _ = OPS.flip_quality_edges(Vr, Fo, Lo, max_dih=36.0, passes=20)
                    used_p2 = np.unique(Fo)
                    rm_p2 = -np.ones(len(Vr), dtype=np.int64)
                    rm_p2[used_p2] = np.arange(len(used_p2))
                    Vr, Fo = Vr[used_p2], rm_p2[Fo]
            MAT_o = (Lo // 8).astype(np.int64)
            TONE_o = (Lo % 8).astype(np.int64)

        # Forged OSRS bevel alignment (blends directional sun/rear-rim with 128-ray Micro-AO so cleancheck splotch <= 0.15 AND bevels stay razor sharp!)
        if recipe.get("align_directional_bevels", True):
            _, nn_f, _ = OPS.face_geom(Vr, Fo)
            ld_fr = np.array([-50.0, -50.0, 50.0], dtype=np.float64)
            ld_fr /= np.linalg.norm(ld_fr)
            lit_fr = -(nn_f @ ld_fr)
            ld_rr = np.array([40.0, 55.0, 50.0], dtype=np.float64)
            ld_rr /= np.linalg.norm(ld_rr)
            lit_rr = -(nn_f @ ld_rr)
            is_rear = nn_f[:, 1] > 0.08
            ao_blend = float(recipe.get("bevel_ao_blend", 0.12))
            for mi, mdef in enumerate(materials):
                if mi in protected_mats or len(mdef["palette"]) < 3:
                    continue
                n_lv = len(mdef["palette"])
                sel_all = MAT_o == mi
                sel_fr = sel_all & (~is_rear)
                sel_rr = sel_all & is_rear
                if sel_fr.sum() >= 12:
                    lo, hi = np.percentile(lit_fr[sel_fr], [5, 95])
                    s_dir = np.clip((lit_fr[sel_fr] - lo) / max(float(hi - lo), 1e-6), 0.0, 1.0)
                    s_ao = TONE_o[sel_fr].astype(np.float64) / max(float(n_lv - 1), 1.0)
                    comb = (1.0 - ao_blend) * s_dir + ao_blend * s_ao
                    pcts = [22, 50, 78] if n_lv == 4 else np.linspace(0.0, 100.0, n_lv + 1)[1:-1]
                    TONE_o[sel_fr] = np.digitize(comb, np.percentile(comb, pcts))
                if sel_rr.sum() >= 12:
                    lo, hi = np.percentile(lit_rr[sel_rr], [5, 95])
                    s_dir = np.clip((lit_rr[sel_rr] - lo) / max(float(hi - lo), 1e-6), 0.0, 1.0)
                    s_ao = TONE_o[sel_rr].astype(np.float64) / max(float(n_lv - 1), 1.0)
                    comb_r = (1.0 - ao_blend) * s_dir + ao_blend * s_ao
                    if mdef.get("clamp_rear_darkest", True):
                        n_rr = n_lv - 1
                        pcts_r = [45, 86] if n_rr == 3 else np.linspace(0.0, 100.0, n_rr + 1)[1:-1]
                        TONE_o[sel_rr] = np.digitize(comb_r, np.percentile(comb_r, pcts_r))
                    else:
                        pcts_r = [30, 64, 92] if n_lv == 4 else np.linspace(0.0, 100.0, n_lv + 1)[1:-1]
                        TONE_o[sel_rr] = np.digitize(comb_r, np.percentile(comb_r, pcts_r))
            TONE_o = OPS.clean_tone_islands(Fo, MAT_o, TONE_o, protected_mats=protected_mats, max_island_faces=1)

        # Gentle crisp interior normal smoothing (12 iters @ 44 deg crease locking ONLY seams, creases & protected mats!)
        sm_iters = int(recipe.get("smooth_interior_iters", 12))
        if sm_iters > 0:
            Vr = OPS.smooth_interior_normals(
                Vr, Fo, MAT_o,
                protected_mats=protected_mats,
                extra_locked_mask=None,
                iters=sm_iters,
                crease_deg=float(recipe.get("smooth_crease_deg", 44.0)),
                step=float(recipe.get("smooth_step", 0.32)),
            )

        # ALWAYS apply explicit tone_overrides LAST so dark void masks, glowing eyes & rims are NEVER overwritten!
        fc_o, nn_o, _ = OPS.face_geom(Vr, Fo)
        for tov in recipe.get("tone_overrides", []):
            zm = _eval_zone_mask(tov, fc_o, nn_o)
            if "material" in tov and tov["material"] in mat_by_name:
                zm &= MAT_o == mat_by_name[tov["material"]]
            TONE_o[zm] = int(tov["tone"])

        Lo = MAT_o * 8 + TONE_o
        np.savez(pol_npz, V=Vr, F=Fo, L=Lo, MAT=MAT_o, TONE=TONE_o)
    else:
        p_d = np.load(pol_npz)
        Vr, Fo, Lo, MAT_o, TONE_o = p_d["V"], p_d["F"], p_d["L"], p_d["MAT"], p_d["TONE"]

    # ---- STAGE 6: ASSEMBLE (BODY + OPTIONAL BLENDER CAD ACCESSORIES) & ENCODE ----
    gu = float(recipe.get("gu_height", 780.0))
    hover = float(recipe.get("hover_bind_u", 0.0))
    org_shift = np.asarray(recipe.get("origin_shift", [0.0, 0.0, 0.0]), dtype=np.float64)
    V_game = (Vr - org_shift) * gu
    V_game[:, 2] += hover

    # Paint body faces using recipe palettes
    COL_body = np.zeros(len(Fo), dtype=np.int32)
    for i in range(len(Fo)):
        pal = materials[int(MAT_o[i])]["palette"]
        h, s, l = pal[min(int(TONE_o[i]), len(pal) - 1)]
        COL_body[i] = pack_hsl(h, s, l)
    FLAT_body = np.zeros(len(Fo), dtype=np.int32)
    for mi, mdef in enumerate(materials):
        if mdef.get("flat_shading", False):
            FLAT_body[MAT_o == mi] = 1

    parts_v = [V_game]
    parts_f = [Fo]
    parts_col = [COL_body]
    parts_flat = [FLAT_body]
    v_off = len(V_game)
    acc_summary = []
    for acc in cad_accessories or []:
        # Each accessory provides V_game (N,3), F (M,3), colors (M,) [packed RS2 HSL], optional flat (M,)
        va = np.asarray(acc["V_game"], dtype=np.float64)
        fa = np.asarray(acc["F"], dtype=np.int64)
        ca = np.asarray(acc["colors"], dtype=np.int32)
        fla = np.asarray(acc.get("flat", np.zeros(len(fa), dtype=np.int32)), dtype=np.int32)
        parts_v.append(va)
        parts_f.append(fa + v_off)
        parts_col.append(ca)
        parts_flat.append(fla)
        v_off += len(va)
        acc_summary.append({"name": acc.get("name", "accessory"), "verts": len(va), "faces": len(fa)})

    V_all = np.vstack(parts_v)
    F_all = np.vstack(parts_f)
    COL_all = np.concatenate(parts_col)
    FLAT_all = np.concatenate(parts_flat)

    Vo, Fo_q, [COL_q, FLAT_q], deg_rep = quantize_no_degenerates(V_all, F_all, [COL_all, FLAT_all])
    Vo, Fo_q, [COL_q, FLAT_q] = spatial_sort_mesh(Vo, Fo_q, [COL_q, FLAT_q])

    model_dict: dict[str, Any] = {
        "vertices": Vo.tolist(),
        "faces": Fo_q.tolist(),
        "colors": [int(c) for c in COL_q],
        "render_types": FLAT_q.astype(int).tolist() if FLAT_q.any() else [0] * len(Fo_q),
        "priorities": [0] * len(Fo_q),
        "alphas": [0] * len(Fo_q),
    }
    raw_bytes = osrs_codec.encode_model(model_dict)
    bin_path = out / f"{recipe.get('name', 'boss')}.bin"
    bin_path.write_bytes(raw_bytes)

    rt = osrs_codec.verify_roundtrip([bin_path])
    budget = osrs_codec.measure_tsps_budget([bin_path])
    crisp = crispness_audit.audit_jagex_crispness([bin_path])
    _, _, ec = OPS._edge_counts(Fo_q)

    summary = {
        "ok": bool(rt["ok"] and budget["ok"] and deg_rep["degenerate_left"] == 0 and int((ec == 1).sum()) == 0 and int((ec > 2).sum()) == 0),
        "model_bin": str(bin_path),
        "verts": int(len(Vo)),
        "faces": int(len(Fo_q)),
        "raw_bytes": len(raw_bytes),
        "tsps_budget": budget,
        "roundtrip": rt,
        "topology": {
            "open_edges": int((ec == 1).sum()),
            "nonmanifold_edges": int((ec > 2).sum()),
            "degenerate_faces": deg_rep["degenerate_left"],
            "nudges": deg_rep["nudges"],
        },
        "sliver_share": OPS.sliver_share(Vo.astype(np.float64), Fo_q),
        "crispness_audit": crisp,
        "accessories": acc_summary,
        "elapsed_s": round(time.time() - t_start, 1),
    }
    (out / "crisp_build_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
