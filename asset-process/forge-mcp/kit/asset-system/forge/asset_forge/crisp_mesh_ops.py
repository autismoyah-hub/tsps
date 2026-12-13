"""Generalized crisp mesh repair, membrane fill, contour imprinting & anti-sliver polish (Forge v4.0).

Cleanly ported from the proven flagship boss algorithms:
  - `research-npc-n5-ai3d-to-osrs/repair.py` & `bl_union.py` (non-voxel 2-manifold repair + Blender EXACT union)
  - `research-p2-charybdon-crisp-paint/membrane.py` (harmonic soap-film hole filling)
  - `research-p1-v2-valkyrion-polish/v2_rules.py` (exact iso-contour `imprint()`, 3D closing, FrontDepth)
  - `raid-senntisten/boss-malakor-p1-v2/{v2_flip.py, v2_sliver.py}` (seam-preserving Delaunay flips & needle collapse)
  - `creativity-dial-a038/boss-kairos-c10/k10_polish_slivers.py` (strict local sliver split, tangential sliver fairing, tone/speck cleanup)
"""
from __future__ import annotations

import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from . import paths


# ------------------------------------------------------------------ geometry & topology helpers
def face_geom(V: np.ndarray, F: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (centroids, unit_normals, areas) for triangle mesh (V, F)."""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a)
    ln = np.linalg.norm(n, axis=1)
    unit = n / np.maximum(ln, 1e-12)[:, None]
    return (a + b + c) / 3.0, unit, ln / 2.0


def face_adjacency(F: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return manifold edge pairs (fa, fb, ea, eb)."""
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=0)
    E_sorted = np.sort(E, axis=1)
    fid = np.tile(np.arange(len(F), dtype=np.int64), 3)
    order = np.lexsort((E_sorted[:, 1], E_sorted[:, 0]))
    Es, fs = E_sorted[order], fid[order]
    same = (Es[1:] == Es[:-1]).all(axis=1)
    start = np.concatenate([[True], ~same])
    grp = np.cumsum(start) - 1
    cnt = np.bincount(grp)
    i0 = np.nonzero(start)[0][cnt == 2]
    return fs[i0], fs[i0 + 1], Es[i0, 0], Es[i0, 1]


def aspect(P: np.ndarray, F: np.ndarray) -> np.ndarray:
    """Q1 sliver aspect ratio: longest_edge / height_on_longest (= L_max^2 / (2*area))."""
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    Ls = np.stack([np.linalg.norm(a - b, axis=1), np.linalg.norm(b - c, axis=1), np.linalg.norm(c - a, axis=1)], axis=1)
    ar2 = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    return (Ls.max(axis=1) ** 2) / np.maximum(ar2, 1e-30)


def sliver_share(P: np.ndarray, F: np.ndarray, thr: float = 6.0) -> float:
    return float((aspect(P, F) > thr).mean()) if len(F) else 0.0


def _shell_labels(F: np.ndarray, n: int) -> np.ndarray:
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]], axis=0)
    g = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n))
    return connected_components(g, directed=False)[1][F[:, 0]]


def _edge_counts(F: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=0), axis=1)
    u, inv, cnt = np.unique(E, axis=0, return_inverse=True, return_counts=True)
    return u, inv.reshape(3, -1).T, cnt


def _boundary_loops(F: np.ndarray) -> list[list[int]]:
    half: dict[tuple[int, int], int] = defaultdict(int)
    for a, b, c in F:
        ia, ib, ic = int(a), int(b), int(c)
        half[(ia, ib)] += 1
        half[(ib, ic)] += 1
        half[(ic, ia)] += 1
    nxt: dict[int, list[int]] = defaultdict(list)
    for u, v in half:
        if (v, u) not in half:
            nxt[u].append(v)
    loops: list[list[int]] = []
    used: set[tuple[int, int]] = set()
    for start in list(nxt):
        for first in nxt[start]:
            if (start, first) in used:
                continue
            loop = [start]
            u, v = start, first
            while (u, v) not in used:
                used.add((u, v))
                loop.append(v)
                cands = [w for w in nxt[v] if (v, w) not in used]
                if not cands:
                    break
                u, v = v, cands[0]
            if loop[-1] == loop[0]:
                loop = loop[:-1]
            stack: list[int] = []
            seen: dict[int, int] = {}
            for x in loop:
                if x in seen:
                    i = seen[x]
                    sub = stack[i:]
                    if len(sub) >= 3:
                        loops.append(sub)
                    for y in sub[1:]:
                        seen.pop(y, None)
                    stack = stack[: i + 1]
                else:
                    seen[x] = len(stack)
                    stack.append(x)
            if len(stack) >= 3:
                loops.append(stack)
    return loops


# ------------------------------------------------------------------ non-voxel 2-manifold & membrane repair
def repair_manifold(V: np.ndarray, F: np.ndarray, *, min_faces: int = 300, rounds: int = 4) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    """Close boundary loops with centroid fans and remove non-manifold edges without voxels."""
    V = np.asarray(V, dtype=np.float64)
    F = np.asarray(F, dtype=np.int64)
    src = np.arange(len(F), dtype=np.int64)
    log: dict[str, Any] = {}
    lab = _shell_labels(F, len(V))
    cnt = np.bincount(lab)
    keep = cnt[lab] >= min_faces
    log["floaters_removed_faces"] = int((~keep).sum())
    log["floaters_removed_shells"] = int((cnt[np.unique(lab)] < min_faces).sum())
    F, src = F[keep], src[keep]
    removed = filled = 0
    r = 0
    for r in range(rounds):
        _, fe, c = _edge_counts(F)
        bad = (c[fe] > 2).any(axis=1)
        F, src = F[~bad], src[~bad]
        removed += int(bad.sum())
        loops = _boundary_loops(F)
        newV, newF, newS = [V], [F], [src]
        nv = len(V)
        for loop in loops:
            c0 = V[loop].mean(axis=0)
            newV.append(c0[None])
            ci = nv
            nv += 1
            tri = np.array([[loop[(i + 1) % len(loop)], loop[i], ci] for i in range(len(loop))], dtype=np.int64)
            newF.append(tri)
            newS.append(-np.ones(len(tri), dtype=np.int64))
            filled += len(tri)
        V = np.concatenate(newV)
        F = np.concatenate(newF)
        src = np.concatenate(newS)
        if not loops and not bad.any():
            break
    _, _, c = _edge_counts(F)
    log.update(
        nonmanifold_faces_removed=removed,
        fill_faces=filled,
        rounds=r + 1,
        open_edges=int((c == 1).sum()),
        nonmanifold_edges=int((c > 2).sum()),
    )
    used = np.unique(F)
    remap = -np.ones(len(V), dtype=np.int64)
    remap[used] = np.arange(len(used))
    return V[used], remap[F], src, log


def _membrane_disk(V: np.ndarray, loop: list[int], nv0: int) -> tuple[np.ndarray, np.ndarray, int]:
    m = len(loop)
    P = V[loop]
    c0 = P.mean(axis=0)
    R = int(np.clip(round(m / 8), 1, 8))
    ids = [list(loop)]
    newV: list[np.ndarray] = []
    nv = nv0
    for r in range(1, R + 1):
        t = r / (R + 1)
        newV.append((1.0 - t) * P + t * c0)
        ids.append(list(range(nv, nv + m)))
        nv += m
    newV.append(c0[None])
    ci = nv
    nv += 1
    tri: list[list[int]] = []
    for r in range(R):
        a, b = ids[r], ids[r + 1]
        for i in range(m):
            j = (i + 1) % m
            tri += [[a[j], a[i], b[i]], [a[j], b[i], b[j]]]
    last = ids[R]
    tri += [[last[(i + 1) % m], last[i], ci] for i in range(m)]
    return np.concatenate(newV), np.array(tri, dtype=np.int64), nv


def _membrane_relax(V: np.ndarray, F: np.ndarray, movable: np.ndarray, iters: int = 300) -> np.ndarray:
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=0)
    A = coo_matrix(
        (np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])),
        shape=(len(V), len(V)),
    ).tocsr()
    A.data[:] = 1.0
    deg = np.maximum(np.asarray(A.sum(axis=1)).ravel(), 1.0)
    for _ in range(iters):
        cen = (A @ V) / deg[:, None]
        V[movable] = cen[movable]
    return V


def membrane_repair(V: np.ndarray, F: np.ndarray, *, min_faces: int = 20, rounds: int = 6) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    """Fill stripped-inner-wall hole loops with discrete harmonic (soap-film) membranes."""
    V = np.asarray(V, dtype=np.float64)
    F = np.asarray(F, dtype=np.int64)
    src = np.arange(len(F), dtype=np.int64)
    log: dict[str, Any] = {}
    lab = _shell_labels(F, len(V))
    cnt = np.bincount(lab)
    keep = cnt[lab] >= min_faces
    log["floaters_removed_faces"] = int((~keep).sum())
    F, src = F[keep], src[keep]
    removed = filled = 0
    loops_n: list[int] = []
    r = 0
    for r in range(rounds):
        _, fe, c = _edge_counts(F)
        bad = (c[fe] > 2).any(axis=1)
        F, src = F[~bad], src[~bad]
        removed += int(bad.sum())
        loops = _boundary_loops(F)
        newV, newF, newS = [V], [F], [src]
        nv = len(V)
        mov: list[np.ndarray] = []
        for loop in loops:
            v, t, nv2 = _membrane_disk(V, loop, nv)
            mov.append(np.arange(nv, nv2))
            nv = nv2
            newV.append(v)
            newF.append(t)
            newS.append(-np.ones(len(t), dtype=np.int64))
            filled += len(t)
            loops_n.append(len(loop))
        V = np.concatenate(newV)
        F = np.concatenate(newF)
        src = np.concatenate(newS)
        if mov:
            mv = np.concatenate(mov)
            sub = np.isin(F, mv).any(axis=1)
            V = _membrane_relax(V, F[sub], mv)
        if not loops and not bad.any():
            break
    _, _, c = _edge_counts(F)
    log.update(
        nonmanifold_faces_removed=removed,
        fill_faces=filled,
        rounds=r + 1,
        hole_loops=len(loops_n),
        hole_loop_sizes_top=sorted(loops_n, reverse=True)[:10],
        open_edges=int((c == 1).sum()),
        nonmanifold_edges=int((c > 2).sum()),
    )
    used = np.unique(F)
    remap = -np.ones(len(V), dtype=np.int64)
    remap[used] = np.arange(len(used))
    return V[used], remap[F], src, log


# ------------------------------------------------------------------ Blender EXACT manifold union
_BL_UNION_SCRIPT = r"""
import bpy, sys, numpy as np
args = sys.argv[sys.argv.index('--') + 1:]
inp, outp = args[0], args[1]
d = np.load(inp)
m = bpy.data.meshes.new('b')
m.from_pydata(d['V'].tolist(), [], d['F'].tolist())
o = bpy.data.objects.new('b', m)
bpy.context.collection.objects.link(o)
bpy.context.view_layer.objects.active = o
o.select_set(True)
ng = bpy.data.node_groups.new('u', 'GeometryNodeTree')
ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
gi = ng.nodes.new('NodeGroupInput')
go = ng.nodes.new('NodeGroupOutput')
mb = ng.nodes.new('GeometryNodeMeshBoolean')
mb.operation = 'UNION'
if hasattr(mb, 'solver'):
    mb.solver = 'EXACT'
for s in mb.inputs:
    if s.name in ('Self Intersection', 'Hole Tolerant'):
        s.default_value = True
ng.links.new(gi.outputs[0], mb.inputs['Mesh 2'] if 'Mesh 2' in mb.inputs else mb.inputs[1])
ng.links.new(mb.outputs[0], go.inputs[0])
md = o.modifiers.new('u', 'NODES')
md.node_group = ng
bpy.ops.object.modifier_apply(modifier='u')
md = o.modifiers.new('t', 'TRIANGULATE')
bpy.ops.object.modifier_apply(modifier='t')
np.savez(outp, V=np.array([v.co[:] for v in m.vertices], dtype=np.float64), F=np.array([p.vertices[:] for p in m.polygons], dtype=np.int64))
"""


def blender_manifold_union(V: np.ndarray, F: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Run headless Blender Geometry Nodes EXACT self-union + triangulate on (V, F)."""
    bl = paths.get_blender_exe()
    if not bl:
        raise RuntimeError("needs_blender: Blender executable not found for manifold union")
    with tempfile.TemporaryDirectory(prefix="forge_bl_union_") as tmp:
        t = Path(tmp)
        inp = t / "in.npz"
        outp = t / "out.npz"
        sc = t / "union.py"
        np.savez(inp, V=np.asarray(V, dtype=np.float64), F=np.asarray(F, dtype=np.int64))
        sc.write_text(_BL_UNION_SCRIPT, encoding="utf-8")
        r = subprocess.run(
            [str(bl), "-b", "--factory-startup", "--python-use-system-env", "-P", str(sc), "--", str(inp), str(outp)],
            capture_output=True,
            text=True,
            env=paths.get_blender_env(),
        )
        if r.returncode != 0 or not outp.is_file():
            raise RuntimeError(f"Blender manifold union failed:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
        # Close the NpzFile BEFORE the TemporaryDirectory is removed: on Windows an open handle makes the
        # cleanup raise PermissionError (WinError 32) even though the union itself succeeded.
        with np.load(outp) as d:
            Vu, Fu = d["V"].copy(), d["F"].copy()
    return Vu, Fu


# ------------------------------------------------------------------ exact iso-contour imprint & spatial rules
def seg_dist(P: np.ndarray, poly: np.ndarray) -> np.ndarray:
    poly = np.asarray(poly, dtype=np.float64)
    best = np.full(len(P), np.inf)
    for a, b in zip(poly[:-1], poly[1:]):
        ab = b - a
        t = np.clip(((P - a) @ ab) / max(float(ab @ ab), 1e-12), 0.0, 1.0)
        best = np.minimum(best, np.linalg.norm(P - (a + t[:, None] * ab), axis=1))
    return best


def closing3d(c: np.ndarray, member: np.ndarray, allowed: np.ndarray, r: float) -> np.ndarray:
    if not member.any():
        return np.zeros(len(c), dtype=bool)
    d_in, _ = cKDTree(c[member]).query(c, distance_upper_bound=r)
    dil = member | ((d_in <= r) & allowed)
    out = ~dil
    if out.any():
        to, _ = cKDTree(c[out]).query(c, distance_upper_bound=r)
        ero = dil & ~(to <= r * 0.999)
    else:
        ero = dil
    return ero & ~member & allowed


def imprint(V: np.ndarray, F: np.ndarray, s: np.ndarray, zone: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Cut the dense mesh along s == 0 inside `zone`, keeping mesh conforming so rule seams are exact edge loops."""
    s = np.asarray(s, dtype=np.float64).copy()
    s[np.abs(s) < 1e-4] = 1e-4
    nV = len(V)
    key = lambda a, b: np.minimum(a, b) * nV + np.maximum(a, b)
    E = np.stack([key(F[:, 0], F[:, 1]), key(F[:, 1], F[:, 2]), key(F[:, 2], F[:, 0])], axis=1)
    ea = np.stack([F[:, 0], F[:, 1], F[:, 2]], axis=1)
    eb = np.stack([F[:, 1], F[:, 2], F[:, 0]], axis=1)
    cross = s[ea] * s[eb] < 0
    cut = np.unique(E[zone[:, None] & cross])
    isC = np.isin(E, cut)
    a = cut // nV
    b = cut % nV
    t = s[a] / (s[a] - s[b])
    Vn = V[a] + t[:, None] * (V[b] - V[a])
    mid = dict(zip(cut.tolist(), range(nV, nV + len(cut))))
    out: list[tuple[int, int, int]] = []
    par: list[int] = []
    for i in np.flatnonzero(isC.any(axis=1)):
        f = F[i]
        c3 = isC[i]
        k = int(c3.sum())
        if k == 1:
            j = int(np.flatnonzero(c3)[0])
            m = mid[int(E[i, j])]
            p, q, r = int(f[j]), int(f[(j + 1) % 3]), int(f[(j + 2) % 3])
            out += [(p, m, r), (m, q, r)]
            par += [int(i), int(i)]
        elif k == 2:
            j = int(np.flatnonzero(~c3)[0])
            A, Bv, L = int(f[j]), int(f[(j + 1) % 3]), int(f[(j + 2) % 3])
            mB = mid[int(E[i, (j + 1) % 3])]
            mA = mid[int(E[i, (j + 2) % 3])]
            out += [(L, mA, mB)]
            P_fn = lambda v: V[v] if v < nV else Vn[v - nV]
            if np.linalg.norm(P_fn(mA) - P_fn(Bv)) <= np.linalg.norm(P_fn(A) - P_fn(mB)):
                out += [(mA, A, Bv), (mA, Bv, mB)]
            else:
                out += [(mA, A, mB), (A, Bv, mB)]
            par += [int(i)] * 3
        else:
            m0, m1, m2 = (mid[int(E[i, j])] for j in range(3))
            out += [(int(f[0]), m0, m2), (m0, int(f[1]), m1), (m2, m1, int(f[2])), (m0, m1, m2)]
            par += [int(i)] * 4
    keep = np.flatnonzero(~isC.any(axis=1))
    F2 = np.vstack([F[keep], np.array(out, dtype=np.int64).reshape(-1, 3)]) if out else F.copy()
    parent = np.r_[keep, np.array(par, dtype=np.int64)]
    V2 = np.vstack([V, Vn])
    vsrc = (np.r_[np.arange(nV), a], np.r_[np.arange(nV), b], np.r_[np.zeros(nV), t])
    return V2, F2, parent, vsrc


# ------------------------------------------------------------------ post-QEM anti-sliver & speck cleanup
def flip_quality_edges(V: np.ndarray, F: np.ndarray, L: np.ndarray, *, max_dih: float = 8.0, passes: int = 30, gain: float = 0.9) -> tuple[np.ndarray, int]:
    """Greedy seam-locked Delaunay quality edge flips (v2_flip.py port)."""
    F = F.copy()
    cmax = np.cos(np.radians(max_dih))
    total = 0
    for _ in range(passes):
        a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        N = np.cross(b - a, c - a)
        Nu = N / np.maximum(np.linalg.norm(N, axis=1), 1e-30)[:, None]
        asp = aspect(V, F)
        edges: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for fi, f in enumerate(F):
            for k in range(3):
                u, v = int(f[k]), int(f[(k + 1) % 3])
                edges.setdefault((min(u, v), max(u, v)), []).append((fi, k))
        order = sorted(edges.items(), key=lambda kv: -max(asp[x[0]] for x in kv[1]))
        touched = np.zeros(len(F), dtype=bool)
        nflip = 0
        for (u, v), lst in order:
            if len(lst) != 2:
                continue
            (f1, k1), (f2, k2) = lst
            if touched[f1] or touched[f2] or L[f1] != L[f2]:
                continue
            if max(asp[f1], asp[f2]) < 4.0 or (Nu[f1] @ Nu[f2]) < cmax:
                continue
            A, B, Cc = F[f1][k1], F[f1][(k1 + 1) % 3], F[f1][(k1 + 2) % 3]
            if F[f2][k2] != B:
                continue
            D = F[f2][(k2 + 2) % 3]
            if (min(int(Cc), int(D)), max(int(Cc), int(D))) in edges:
                continue
            n1 = np.array([A, D, Cc])
            n2 = np.array([D, B, Cc])
            P = V[np.stack([n1, n2])]
            Nn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            if (np.linalg.norm(Nn, axis=1) < 1e-14).any():
                continue
            ref = Nu[f1] + Nu[f2]
            if ((Nn @ ref) <= 0).any():
                continue
            if aspect(V, np.stack([n1, n2])).max() >= gain * max(asp[f1], asp[f2]):
                continue
            F[f1] = n1
            F[f2] = n2
            touched[f1] = touched[f2] = True
            nflip += 1
            edges[(min(int(Cc), int(D)), max(int(Cc), int(D)))] = [(f1, 1), (f2, 2)]
            edges.pop((u, v), None)
        total += nflip
        if nflip == 0:
            break
    return F, total


def flip_same_mat_near_planar(
    V: np.ndarray,
    F: np.ndarray,
    L: np.ndarray,
    *,
    protected_mats: tuple[int, ...] = (),
    max_dih: float = 18.0,
    thr: float = 5.8,
    passes: int = 15,
) -> tuple[np.ndarray, np.ndarray, int]:
    """Flip near-planar edges between faces of the same material (even across tone bands) to kill slivers."""
    F = F.copy()
    L = L.copy()
    MAT = L // 8
    cmax = np.cos(np.radians(max_dih))
    total = 0
    for _ in range(passes):
        a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        N = np.cross(b - a, c - a)
        Nu = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-30)
        asp = aspect(V, F)
        edges: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for fi, f in enumerate(F):
            for k in range(3):
                u, v = int(f[k]), int(f[(k + 1) % 3])
                edges.setdefault((min(u, v), max(u, v)), []).append((fi, k))
        order = sorted(edges.items(), key=lambda kv: -max(asp[x[0]] for x in kv[1]))
        touched = np.zeros(len(F), dtype=bool)
        nflip = 0
        for (u, v), lst in order:
            if len(lst) != 2:
                continue
            (f1, k1), (f2, k2) = lst
            if touched[f1] or touched[f2] or MAT[f1] != MAT[f2]:
                continue
            if int(MAT[f1]) in protected_mats:
                continue
            if max(asp[f1], asp[f2]) < thr or (Nu[f1] @ Nu[f2]) < cmax:
                continue
            A, B, Cc = F[f1][k1], F[f1][(k1 + 1) % 3], F[f1][(k1 + 2) % 3]
            if F[f2][k2] != B:
                continue
            D = F[f2][(k2 + 2) % 3]
            if (min(int(Cc), int(D)), max(int(Cc), int(D))) in edges:
                continue
            n1 = np.array([A, D, Cc])
            n2 = np.array([D, B, Cc])
            P = V[np.stack([n1, n2])]
            Nn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            if (np.linalg.norm(Nn, axis=1) < 1e-14).any():
                continue
            ref = Nu[f1] + Nu[f2]
            if ((Nn @ ref) <= 0).any():
                continue
            if aspect(V, np.stack([n1, n2])).max() >= 0.80 * max(asp[f1], asp[f2]):
                continue
            F[f1] = n1
            F[f2] = n2
            touched[f1] = touched[f2] = True
            nflip += 1
            edges[(min(int(Cc), int(D)), max(int(Cc), int(D)))] = [(f1, 1), (f2, 2)]
            edges.pop((u, v), None)
        total += nflip
        if nflip == 0:
            break
    return F, L, total


def smooth_interior_normals(
    V: np.ndarray,
    F: np.ndarray,
    MAT: np.ndarray,
    *,
    protected_mats: tuple[int, ...] = (),
    extra_locked_mask: np.ndarray | None = None,
    iters: int = 18,
    crease_deg: float = 38.0,
    step: float = 0.34,
) -> np.ndarray:
    """Laplacian smoothing of smooth interior vertices while locking material seams & sharp creases."""
    nv = len(V)
    fa, fb, ea, eb = face_adjacency(F)
    _, n, _ = face_geom(V, F)
    ang = np.degrees(np.arccos(np.clip((n[fa] * n[fb]).sum(axis=1), -1.0, 1.0)))
    lock_edge = (MAT[fa] != MAT[fb]) | (ang > crease_deg)
    locked_v = np.zeros(nv, dtype=bool)
    locked_v[ea[lock_edge]] = True
    locked_v[eb[lock_edge]] = True
    if protected_mats:
        locked_v[F[np.isin(MAT, list(protected_mats))].ravel()] = True
    if extra_locked_mask is not None:
        locked_v |= extra_locked_mask
    wv = (~locked_v).astype(np.float64)
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    E = np.concatenate([E, E[:, ::-1]])
    Adj = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(nv, nv)).tocsr()
    Adj.data[:] = 1.0
    deg = np.maximum(np.asarray(Adj.sum(axis=1)).ravel(), 1.0)
    P = V.copy()
    for _ in range(iters):
        lap = (Adj @ P) / deg[:, None] - P
        P = P + (step * wv)[:, None] * lap
    return P


def _tri_normals(P: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ln = np.linalg.norm(n, axis=1)
    return n / np.maximum(ln, 1e-30)[:, None], ln


def collapse_needles(
    V: np.ndarray,
    F: np.ndarray,
    L: np.ndarray,
    *,
    ratio: float = 0.35,
    max_ndev: float = 12.0,
    passes: int = 6,
    thr: float = 6.0,
    protect: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, int]:
    """Collapse needle-sliver short edges while protecting seams, corners & hero masks (v2_sliver.py port)."""
    Fl = [list(map(int, f)) for f in F]
    Ll = list(map(int, L))
    alive = [True] * len(Fl)
    total = 0
    cdev = np.cos(np.radians(max_ndev))
    for _ in range(passes):
        vf: dict[int, set[int]] = defaultdict(set)
        E: dict[tuple[int, int], list[int]] = defaultdict(list)
        for i, f in enumerate(Fl):
            if not alive[i]:
                continue
            for k in range(3):
                vf[f[k]].add(i)
                E[(min(f[k], f[(k + 1) % 3]), max(f[k], f[(k + 1) % 3]))].append(i)
        vlabs = {v: {Ll[i] for i in fs} for v, fs in vf.items()}

        def seam_edge(a: int, b: int) -> bool:
            lst = E.get((min(a, b), max(a, b)), [])
            return len(lst) == 2 and Ll[lst[0]] != Ll[lst[1]]

        def seam_nbrs(v: int) -> set[int]:
            return {w for i in vf[v] for w in Fl[i] if w != v and seam_edge(v, w)}

        idx = [i for i in range(len(Fl)) if alive[i]]
        Fa = np.array([Fl[i] for i in idx], dtype=np.int64)
        asp = aspect(V, Fa)
        cand = [idx[j] for j in np.argsort(-asp) if asp[j] > thr]
        dirty: set[int] = set()
        n = 0
        for fi in cand:
            if not alive[fi] or fi in dirty:
                continue
            f = Fl[fi]
            P = V[f]
            el = [float(np.linalg.norm(P[(k + 1) % 3] - P[k])) for k in range(3)]
            k = int(np.argmin(el))
            if el[k] > ratio * max(el):
                continue
            a, b = f[k], f[(k + 1) % 3]
            ef = E.get((min(a, b), max(a, b)), [])
            if len(ef) != 2 or any(x in dirty for x in ef):
                continue
            ca, cb = len(vlabs[a]), len(vlabs[b])
            opts: list[tuple[int, int]] = []
            if ca == 1 and cb == 1:
                opts = [(a, b), (b, a)]
            elif ca == 1 and cb == 2:
                opts = [(a, b)]
            elif cb == 1 and ca == 2:
                opts = [(b, a)]
            elif ca == 2 and cb == 2 and seam_edge(a, b):
                for r, kpt in ((a, b), (b, a)):
                    sn = seam_nbrs(r)
                    if len(sn) != 2:
                        continue
                    p, q = list(sn)
                    d1, d2 = V[p] - V[r], V[q] - V[r]
                    if (d1 @ d2) / (np.linalg.norm(d1) * np.linalg.norm(d2) + 1e-30) < -np.cos(np.radians(20)):
                        opts.append((r, kpt))
            if protect is not None:
                opts = [o for o in opts if not protect[o[0]]]
            best = None
            for r, kpt in opts:
                nr = {w for i in vf[r] for w in Fl[i]} - {r}
                nk = {w for i in vf[kpt] for w in Fl[i]} - {kpt}
                if len(nr & nk) != 2:
                    continue
                keep_f = [i for i in vf[r] if i not in ef]
                # A two-face fan has no remaining triangles to evaluate.
                # Preserve it instead of removing a whole detached detail.
                if not keep_f or any(i in dirty for i in keep_f):
                    continue
                old = np.array([Fl[i] for i in keep_f], dtype=np.int64)
                new = np.where(old == r, kpt, old)
                n0, _ = _tri_normals(V[old])
                n1, l1 = _tri_normals(V[new])
                if (l1 < 1e-14).any() or (np.einsum("ij,ij->i", n0, n1) < cdev).any():
                    continue
                worst_old = max(float(aspect(V, np.array([Fl[i] for i in vf[r]], dtype=np.int64)).max()), 1.0)
                wn = float(aspect(V, new).max())
                if wn > worst_old:
                    continue
                if best is None or wn < best[0]:
                    best = (wn, r, kpt, keep_f, new)
            if best is None:
                continue
            _, r, kpt, keep_f, new = best
            # Mark full 2-ring around (r, kpt) dirty so stale vf/E entries never produce non-manifold edges!
            ring_v = {w for i in (vf[r] | vf[kpt]) for w in Fl[i]}
            for i, nf_row in zip(keep_f, new):
                Fl[i] = list(map(int, nf_row))
            for i in ef:
                alive[i] = False
            for w in ring_v:
                dirty.update(vf[w])
            dirty.update(ef)
            n += 1
        total += n
        if n == 0:
            break
    keep = [i for i in range(len(Fl)) if alive[i]]
    return np.array([Fl[i] for i in keep], dtype=np.int64), np.array([Ll[i] for i in keep], dtype=np.int64), total


def split_slivers_local_strict(V_: np.ndarray, F_: np.ndarray, L_: np.ndarray, *, max_splits: int = 140, thr: float = 6.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Midpoint-split the longest edges of worst slivers strictly when total sliver count decreases (k10_polish_slivers port)."""
    V_ = np.asarray(V_, dtype=np.float64).copy()
    F_ = np.asarray(F_, dtype=np.int64).copy()
    L_ = np.asarray(L_, dtype=np.int64).copy()
    splits_done = 0
    for _ in range(3):
        asp = aspect(V_, F_)
        ef: dict[tuple[int, int], list[int]] = defaultdict(list)
        for fi, (a, b, c) in enumerate(F_):
            for u, v in ((a, b), (b, c), (c, a)):
                ef[(min(int(u), int(v)), max(int(u), int(v)))].append(fi)
        order = [int(i) for i in np.argsort(-asp) if asp[i] > thr]
        touched: set[int] = set()
        new_V = list(V_)
        new_F = [list(map(int, f)) for f in F_]
        new_L = list(map(int, L_))
        n_r = 0
        for fi in order:
            if splits_done >= max_splits or fi in touched:
                continue
            f = new_F[fi]
            P = V_[f]
            el = [float(np.linalg.norm(P[(k + 1) % 3] - P[k])) for k in range(3)]
            k = int(np.argmax(el))
            a, b = f[k], f[(k + 1) % 3]
            fl = ef.get((min(a, b), max(a, b)), [])
            if len(fl) != 2 or fl[0] in touched or fl[1] in touched:
                continue
            f1, f2 = fl
            mid = 0.5 * (V_[a] + V_[b])

            def sp_pts(face: list[int], u: int, v: int) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
                i = face.index(u)
                if face[(i + 1) % 3] != v:
                    u, v = v, u
                    i = face.index(u)
                w = face[(i + 2) % 3]
                return (u, -1, w), (-1, v, w)

            def tri_asp(pa: np.ndarray, pb: np.ndarray, pc: np.ndarray) -> float:
                e0 = float(np.linalg.norm(pb - pa))
                e1 = float(np.linalg.norm(pc - pb))
                e2 = float(np.linalg.norm(pa - pc))
                ar2 = float(np.linalg.norm(np.cross(pb - pa, pc - pa)))
                return (max(e0, e1, e2) ** 2) / max(ar2, 1e-30)

            t1a, t1b = sp_pts(new_F[f1], a, b)
            t2a, t2b = sp_pts(new_F[f2], a, b)
            old_sl = int(asp[f1] > thr) + int(asp[f2] > thr)
            pts_of = lambda tri: [mid if idx == -1 else V_[idx] for idx in tri]
            new_asps = [tri_asp(*pts_of(t)) for t in (t1a, t1b, t2a, t2b)]
            new_sl = sum(1 for x in new_asps if x > thr)
            old_max = max(float(asp[f1]), float(asp[f2]))
            new_max = max(new_asps)
            if not (new_sl < old_sl or (old_max > 6.0 and new_max < 0.80 * old_max and new_sl <= old_sl + 1)):
                continue
            mi = len(new_V)
            new_V.append(mid)
            rep_m = lambda tri: [mi if idx == -1 else idx for idx in tri]
            new_F[f1] = rep_m(t1a)
            new_F[f2] = rep_m(t2a)
            new_F.append(rep_m(t1b))
            new_L.append(new_L[f1])
            new_F.append(rep_m(t2b))
            new_L.append(new_L[f2])
            touched.add(f1)
            touched.add(f2)
            splits_done += 1
            n_r += 1
        V_ = np.array(new_V, dtype=np.float64)
        F_ = np.array(new_F, dtype=np.int64)
        L_ = np.array(new_L, dtype=np.int64)
        if n_r == 0:
            break
    return V_, F_, L_, splits_done


def fair_sliver_vertices(
    V_: np.ndarray,
    F_: np.ndarray,
    L_: np.ndarray,
    *,
    protected_mats: tuple[int, ...] = (),
    extra_locked_mask: np.ndarray | None = None,
    iters: int = 18,
    step: float = 0.42,
) -> np.ndarray:
    """Tangential Laplacian fairing strictly on non-seam, non-crease sliver vertices (k10_polish_slivers port)."""
    P = np.asarray(V_, dtype=np.float64).copy()
    nv = len(P)
    M_ = L_ // 8
    fa, fb, ea, eb = face_adjacency(F_)
    _, fn, _ = face_geom(P, F_)
    ang = np.degrees(np.arccos(np.clip((fn[fa] * fn[fb]).sum(axis=1), -1.0, 1.0)))
    lock_e = (M_[fa] != M_[fb]) | (ang > 35.0)
    locked = np.zeros(nv, dtype=bool)
    locked[ea[lock_e]] = True
    locked[eb[lock_e]] = True
    if protected_mats:
        locked[F_[np.isin(M_, list(protected_mats))].ravel()] = True
    if extra_locked_mask is not None:
        locked |= extra_locked_mask
    E = np.concatenate([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]], axis=0)
    E = np.concatenate([E, E[:, ::-1]], axis=0)
    Adj = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(nv, nv)).tocsr()
    Adj.data[:] = 1.0
    deg = np.maximum(np.asarray(Adj.sum(axis=1)).ravel(), 1.0)
    for _ in range(iters):
        asp = aspect(P, F_)
        sliv_v = np.zeros(nv, dtype=bool)
        sliv_v[F_[asp > 5.5].ravel()] = True
        mov = sliv_v & ~locked
        if not mov.any():
            break
        p0, p1, p2 = P[F_[:, 0]], P[F_[:, 1]], P[F_[:, 2]]
        fn_a = np.cross(p1 - p0, p2 - p0)
        vn = np.zeros_like(P)
        np.add.at(vn, F_[:, 0], fn_a)
        np.add.at(vn, F_[:, 1], fn_a)
        np.add.at(vn, F_[:, 2], fn_a)
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
        lap = (Adj @ P) / deg[:, None] - P
        lap_tan = lap - np.einsum("ij,ij->i", lap, vn)[:, None] * vn
        P[mov] += step * lap_tan[mov]
    return P


def strip_duplicate_fin_pairs(F: np.ndarray, *attrs: np.ndarray) -> tuple[np.ndarray, list[np.ndarray], int]:
    """Remove zero-volume pinched fin pairs (two triangles sharing the exact same 3 vertex indices)."""
    keys = np.sort(F, axis=1)
    _, inv, cnt = np.unique(keys, axis=0, return_inverse=True, return_counts=True)
    keep = cnt[inv] == 1
    removed = int((~keep).sum())
    if removed == 0:
        return F, [a for a in attrs], 0
    return F[keep], [a[keep] for a in attrs], removed


def clean_tone_islands(F: np.ndarray, MAT: np.ndarray, TONE: np.ndarray, *, protected_mats: tuple[int, ...] = (), max_island_faces: int = 14) -> np.ndarray:
    """Merge tiny single-material tone-step specks into their largest neighboring tone step."""
    TONE = TONE.copy()
    protected = np.isin(MAT, list(protected_mats)) if protected_mats else np.zeros(len(F), dtype=bool)
    fa, fb, _, _ = face_adjacency(F)
    for _ in range(5):
        same = (MAT[fa] == MAT[fb]) & (TONE[fa] == TONE[fb])
        g = coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F)))
        cp = connected_components(g, directed=False)[1]
        sz = np.bincount(cp)
        small = (sz[cp] <= max_island_faces) & ~protected
        if not small.any():
            break
        changed = False
        for cid in np.unique(cp[small]):
            fs = np.flatnonzero(cp == cid)
            if protected[fs].any():
                continue
            m0 = MAT[fs[0]]
            inc = (MAT[fa] == m0) & (MAT[fb] == m0) & ((cp[fa] == cid) ^ (cp[fb] == cid))
            if not inc.any():
                continue
            nbr_f = np.where(cp[fa[inc]] == cid, fb[inc], fa[inc])
            best_t = int(np.bincount(TONE[nbr_f], weights=sz[cp[nbr_f]]).argmax())
            if best_t != TONE[fs[0]]:
                TONE[fs] = best_t
                changed = True
        if not changed:
            break
    return TONE


def clean_isolated_mat_specks(F: np.ndarray, MAT: np.ndarray, TONE: np.ndarray, *, protected_mats: tuple[int, ...] = (), max_faces: int = 6) -> tuple[np.ndarray, np.ndarray]:
    """Absorb tiny isolated material specks completely surrounded by a single neighbor material."""
    MAT = MAT.copy()
    TONE = TONE.copy()
    protected = np.isin(MAT, list(protected_mats)) if protected_mats else np.zeros(len(F), dtype=bool)
    fa, fb, _, _ = face_adjacency(F)
    for _ in range(3):
        same = MAT[fa] == MAT[fb]
        g = coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F)))
        cp = connected_components(g, directed=False)[1]
        sz = np.bincount(cp)
        cand = (sz[cp] <= max_faces) & ~protected
        if not cand.any():
            break
        for cid in np.unique(cp[cand]):
            fs = np.flatnonzero(cp == cid)
            inc = (cp[fa] == cid) ^ (cp[fb] == cid)
            if not inc.any():
                continue
            nbr_f = np.where(cp[fa[inc]] == cid, fb[inc], fa[inc])
            nbr_mats = MAT[nbr_f]
            if len(np.unique(nbr_mats)) == 1 and int(nbr_mats[0]) not in protected_mats:
                MAT[fs] = int(nbr_mats[0])
                TONE[fs] = int(np.bincount(TONE[nbr_f]).argmax())
    return MAT, TONE
