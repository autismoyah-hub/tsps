"""Forge v4.0 reusable watertight CAD kit for Blender 5.2 weapon scripts (numpy only, no scipy).

Every proof-suite weapon script used to copy-paste the same ~250 lines (indexed loft accumulator,
integer quantizer, verified rev-239 two-handed hand-clasp transform, bmesh winding repair + `.bin`
export). This module is the single shared implementation so a concept-matched weapon script only
contains the weapon's own geometry:

    from forge_cad_kit import PartBuilder, pack_hsl, star_ring, export_2h_weapon_forms

  * `PartBuilder`            closed-shell loft / tube-sweep / pyramid-stud accumulator in local weapon
                             units (x = head width, h = along the haft, z = thickness).
  * `star_ring`, `ngon_ring` ring generators (fluted haft rings, n-gon rings in any principal plane).
  * `quantize_safe_pure`     zero-degenerate integer lattice snap that also runs inside Blender's Python.
  * `transform_2h_to_hand`   local (x, h, z) -> rev-239 worn male / female / ground coordinates using the
                             verified two-handed hand frame (grip centre at `grip_h`).
  * `export_2h_weapon_forms` bmesh `recalc_face_normals` winding repair + SAFE `.bin` export of the
                             male / female / ground forms, returning a manifest dict.

The module imports `bpy` / `bmesh` lazily so the pure geometry helpers stay unit-testable outside Blender.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np


def pack_hsl(h: int, s: int, l: int) -> int:
    return ((int(h) & 63) << 10) | ((int(s) & 7) << 7) | (int(l) & 127)


class PartBuilder:
    """Watertight indexed mesh accumulator (each add_* call appends one closed shell)."""

    def __init__(self) -> None:
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, int, int]] = []
        self.colors: list[int] = []
        self.flat: list[int] = []
        self.shells: list[tuple[str, int, int]] = []  # (name, first_face, end_face)

    def add_v(self, p) -> int:
        self.verts.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.verts) - 1

    def add_tri(self, a: int, b: int, c: int, col: int, is_flat: int = 0) -> None:
        if a == b or b == c or c == a:
            return
        self.faces.append((a, b, c))
        self.colors.append(int(col))
        self.flat.append(int(is_flat))

    def add_quad(self, a: int, b: int, c: int, d: int, col: int, is_flat: int = 0) -> None:
        self.add_tri(a, b, c, col, is_flat)
        self.add_tri(a, c, d, col, is_flat)

    def add_loft(self, rings, seg_colors, *, cap_start=None, cap_end=None, cap_start_pt=None,
                 cap_end_pt=None, flat: int = 0, name: str = "loft") -> None:
        """Closed loft across equal-length rings. `seg_colors[k]` is an int or a per-edge list."""
        f0 = len(self.faces)
        n = len(rings[0])
        idx = []
        for r in rings:
            if len(r) != n:
                raise ValueError(f"{name}: ring length mismatch ({len(r)} != {n})")
            idx.append([self.add_v(p) for p in r])
        for k in range(len(rings) - 1):
            row = seg_colors[k]
            for i in range(n):
                j = (i + 1) % n
                col = row[i % len(row)] if isinstance(row, (list, tuple)) else int(row)
                self.add_quad(idx[k][i], idx[k][j], idx[k + 1][j], idx[k + 1][i], col, flat)
        for ring, ir, cap, pt, rev in ((rings[0], idx[0], cap_start, cap_start_pt, True),
                                       (rings[-1], idx[-1], cap_end, cap_end_pt, False)):
            if cap is None:
                continue
            ctr = pt if pt is not None else tuple(sum(p[d] for p in ring) / n for d in range(3))
            ci = self.add_v(ctr)
            for i in range(n):
                j = (i + 1) % n
                if rev:
                    self.add_tri(ir[j], ir[i], ci, cap, flat)
                else:
                    self.add_tri(ir[i], ir[j], ci, cap, flat)
        self.shells.append((name, f0, len(self.faces)))

    def add_tube(self, path, sides: int, seg_colors, *, cap_start, cap_end, tip_pt=None, flat: int = 0,
                 name: str = "tube", twist: float = 0.0) -> None:
        """Sweep an elliptical n-gon along `path` = [(x, h, z, radius_a, radius_b), ...].

        The section frame is built from the path tangent so curved horns / wing ribs stay round.
        """
        pts = np.array([p[:3] for p in path], dtype=np.float64)
        rings = []
        prev_n = None
        for i, p in enumerate(path):
            t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
            t = t / max(np.linalg.norm(t), 1e-9)
            ref = np.array([0.0, 0.0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
            nrm = np.cross(t, ref)
            nrm /= max(np.linalg.norm(nrm), 1e-9)
            if prev_n is not None and float(nrm @ prev_n) < 0.0:
                nrm = -nrm
            prev_n = nrm
            bn = np.cross(t, nrm)
            ra, rb = float(p[3]), float(p[4])
            ring = []
            for s in range(sides):
                a = twist + 2.0 * math.pi * s / sides
                q = pts[i] + nrm * (ra * math.cos(a)) + bn * (rb * math.sin(a))
                ring.append((q[0], q[1], q[2]))
            rings.append(ring)
        self.add_loft(rings, seg_colors, cap_start=cap_start, cap_end=cap_end, cap_end_pt=tip_pt, flat=flat, name=name)

    def add_stud(self, base_center, normal, radius: float, height: float, sides: int, col_side, col_tip, *,
                 name: str = "stud") -> None:
        """Faceted pyramid rivet / stud (closed: base fan + side fan)."""
        c = np.asarray(base_center, dtype=np.float64)
        nv = np.asarray(normal, dtype=np.float64)
        nv = nv / max(np.linalg.norm(nv), 1e-9)
        ref = np.array([0.0, 1.0, 0.0]) if abs(nv[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(nv, ref)
        u /= max(np.linalg.norm(u), 1e-9)
        w = np.cross(nv, u)
        ring = [tuple(c + u * radius * math.cos(2 * math.pi * i / sides) + w * radius * math.sin(2 * math.pi * i / sides)) for i in range(sides)]
        mid = [tuple(c + nv * height * 0.55 + (u * math.cos(2 * math.pi * i / sides) + w * math.sin(2 * math.pi * i / sides)) * radius * 0.62) for i in range(sides)]
        self.add_loft([ring, mid], [col_side], cap_start=col_side, cap_end=col_tip,
                      cap_start_pt=tuple(c - nv * 0.6), cap_end_pt=tuple(c + nv * height), name=name)

    def arrays(self):
        return (np.array(self.verts, dtype=np.float64), np.array(self.faces, dtype=np.int64),
                np.array(self.colors, dtype=np.int32), np.array(self.flat, dtype=np.int32))


def star_ring(h: float, r_outer: float, r_inner: float, n_flutes: int = 4, z_scale: float = 1.0, phase: float = 0.0):
    """2*n_flutes-vertex fluted ring around the haft axis (h)."""
    n = n_flutes * 2
    return [((r_outer if i % 2 == 0 else r_inner) * math.cos(phase + 2 * math.pi * i / n), h,
             (r_outer if i % 2 == 0 else r_inner) * math.sin(phase + 2 * math.pi * i / n) * z_scale) for i in range(n)]


def ngon_ring(axis: str, pos: float, ra: float, rb: float, n: int, *, center=(0.0, 0.0), phase: float = 0.0):
    """n-gon ring perpendicular to `axis` ('x', 'h' or 'z') at coordinate `pos`; (ra, rb) are the two radii."""
    out = []
    for i in range(n):
        a = phase + 2 * math.pi * i / n
        u, v = center[0] + ra * math.cos(a), center[1] + rb * math.sin(a)
        if axis == "x":
            out.append((pos, u, v))       # u = h, v = z
        elif axis == "h":
            out.append((u, pos, v))       # u = x, v = z
        else:
            out.append((u, v, pos))       # u = x, v = h
    return out


def quantize_safe_pure(verts_osrs, faces):
    """Round to the integer lattice, nudging single vertices until no triangle has zero area."""
    Vo = np.rint(verts_osrs).astype(np.int32)
    F = np.asarray(faces, dtype=np.int64)

    def area2(Fs):
        a, b, c = (Vo[Fs[:, k]].astype(np.float64) for k in range(3))
        return np.linalg.norm(np.cross(b - a, c - a), axis=1)

    nudges = 0
    moves = sorted(((dx, dy, dz) for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2) for dz in (-2, -1, 0, 1, 2)
                    if (dx, dy, dz) != (0, 0, 0)), key=lambda m: m[0] ** 2 + m[1] ** 2 + m[2] ** 2)
    for _ in range(80):
        bad = np.flatnonzero(area2(F) == 0)
        if len(bad) == 0:
            break
        progressed = False
        for fi in bad:
            if area2(F[fi:fi + 1])[0] > 0:
                continue
            best = None  # (zero_faces_left, move_len2, vertex, new_pos)
            for vi in F[fi]:
                orig = Vo[vi].copy()
                inc = F[(F == vi).any(axis=1)]
                before = int((area2(inc) == 0).sum())
                for mv in moves:
                    Vo[vi] = orig + np.array(mv, dtype=np.int32)
                    left = int((area2(inc) == 0).sum())
                    if left < before:
                        rank = (left, mv[0] ** 2 + mv[1] ** 2 + mv[2] ** 2)
                        if best is None or rank < best[0]:
                            best = (rank, int(vi), Vo[vi].copy())
                        if left == 0:
                            break
                Vo[vi] = orig
            if best is not None:
                Vo[best[1]] = best[2]
                nudges += 1
                progressed = True
        if not progressed:
            break
    return Vo, {"nudges": nudges, "degenerate_left": int((area2(F) == 0).sum())}


def _euler_xyz(rx: float, ry: float, rz: float) -> np.ndarray:
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def transform_2h_to_hand(verts_local, form: str, *, grip_h: float = 42.0) -> np.ndarray:
    """Local (x, h, z) -> rev-239 (x, y_down, z_back) for `form` in {'male', 'female', 'ground'}.

    Uses the verified rev-239 male right-hand 2H anchor with a female re-anchor; `grip_h` is the
    haft coordinate that sits in the leading hand. The ground form lies on its broad face.
    """
    V = np.asarray(verts_local, dtype=np.float64)
    hand = np.array([-30.84, 97.48, 0.04])
    fit_rot = _euler_xyz(0.0, 0.0, math.radians(-11.0))
    fit_shift = np.array([-1.0, 2.0, -2.0])
    if form == "male":
        pl_rot, pl_anchor, pl_shift = _euler_xyz(*np.radians([4.0, 1.0, 5.0])), np.array([-31.03846153846154, 97.5, 0.23076923076923078]), np.array([1.0, 0.0, 1.0])
    elif form == "female":
        pl_rot, pl_anchor, pl_shift = _euler_xyz(*np.radians([1.0, 2.0, 8.0])), np.array([-26.76923076923077, 94.46153846153847, 0.07692307692307693]), np.array([2.0, 0.0, -3.0])
    elif form == "ground":
        pl_rot, pl_anchor, pl_shift = np.eye(3), np.zeros(3), np.zeros(3)
    else:
        raise ValueError(f"unknown form: {form}")
    ca, sa = math.cos(math.radians(-12.0)), math.sin(math.radians(-12.0))
    along, up = V[:, 1] - grip_h, V[:, 0] - 1.5
    pos = np.stack([hand[0] + V[:, 2] - 3.0, hand[2] - along * ca + up * sa, hand[1] + along * sa + up * ca], axis=1)
    canonical = (pos[:, [0, 2, 1]] - hand) @ fit_rot.T + fit_shift
    if form == "ground":
        q = canonical @ fit_rot
        out = np.stack([q[:, 1] * ca + q[:, 2] * sa, -q[:, 0], -q[:, 2] * ca + q[:, 1] * sa], axis=1)
        out[:, 0] -= 0.5 * (out[:, 0].min() + out[:, 0].max())
        out[:, 2] -= 0.5 * (out[:, 2].min() + out[:, 2].max())
        out[:, 1] -= out[:, 1].max()
        return out
    world = canonical @ pl_rot.T + pl_anchor + pl_shift
    return np.stack([world[:, 0], -world[:, 1], world[:, 2]], axis=1)


def recalc_and_export(name: str, verts_osrs, faces, colors, flat, out_dir, *, worn: bool, priority: int = 10) -> dict:
    """bmesh winding repair per shell + integer quantize + lexicographic sort + `.bin` export."""
    import bmesh
    import bpy
    from asset_forge import osrs_codec

    me = bpy.data.meshes.new(name)
    me.from_pydata([(float(v[0]) / 128.0, float(v[2]) / 128.0, float(-v[1]) / 128.0) for v in verts_osrs], [],
                   [tuple(int(i) for i in f) for f in faces])
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    bpy.context.collection.objects.link(bpy.data.objects.new(name, me))
    F_or = np.array([[int(v) for v in p.vertices] for p in me.polygons], dtype=np.int64)
    V_int, qrep = quantize_safe_pure(verts_osrs, F_or)
    order = np.lexsort((V_int[:, 2], V_int[:, 0], V_int[:, 1]))
    inv = np.empty_like(order)
    inv[order] = np.arange(len(order))
    V_s, F_s = V_int[order], inv[F_or]
    model = {
        "vertices": V_s.tolist(), "faces": F_s.tolist(), "colors": [int(c) for c in colors],
        "render_types": [int(x) for x in flat], "priorities": [int(priority)] * len(F_s), "alphas": [0] * len(F_s),
    }
    if worn:
        model["vertex_skins"] = [50] * len(V_s)
        model["face_skins"] = [29] * len(F_s)
    raw = osrs_codec.encode_model(model)
    out = Path(out_dir) / f"{name}.bin"
    out.write_bytes(raw)
    return {"bin": str(out), "verts": int(len(V_s)), "faces": int(len(F_s)), "bytes": len(raw), "quantize": qrep}


def export_2h_weapon_forms(pb: PartBuilder, out_dir, base_name: str, *, grip_h: float = 42.0) -> dict:
    """Export `male-<base>.bin`, `female-<base>.bin`, `ground-<base>.bin` from one PartBuilder."""
    V, F, C, FL = pb.arrays()
    out = {}
    for form in ("male", "female", "ground"):
        out[form] = recalc_and_export(f"{form}-{base_name}", transform_2h_to_hand(V, form, grip_h=grip_h), F, C, FL,
                                      out_dir, worn=(form != "ground"))
    out["shells"] = [{"name": n, "faces": e - s} for n, s, e in pb.shells]
    return out
