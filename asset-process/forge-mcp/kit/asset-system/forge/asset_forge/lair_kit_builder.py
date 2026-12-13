"""Monumental OSRS Lair / Scenery Kit Builder (Forge v4.0 — Phase 2.2).

Replaces v3's primitive plane-slicer (`room_lair_hd`) with a generalized closed-shell manifold
chunk builder supporting:
  1. Multi-chunk closed watertight (`0/0/0`) architecture pieces (tiered boss dais, fluted temple
     pillars, relief frieze rings, braziers, obelisks, arches, outer perimeter walls) sized safely
     under TSPS packet budgets (`<= 58 KB` SAFE per chunk).
  2. Unified **world-space Micro-AO** baked across ALL chunks simultaneously so adjacent tile chunks
     share seamless crevice shading with zero chunk-boundary lighting jumps.
  3. Authentic rev-239 `face_textures` (`texture_types`, `texture_triangles`, `texture_coords`) via
     `osrs_codec.py` for scrolling magma/abyssal/water friezes (`tex 59`, `tex 17`, `tex 24`, etc.),
     while strictly allowing `max_face_textures=0` for untextured domains (e.g., `07a` prop furniture).
  4. Portable structural audit (`open=0, nm=0, deg=0`, `osrs_codec.verify_roundtrip`, `measure_tsps_budget`).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from . import crisp_mesh_ops as OPS
from . import crisp_osrs_pipeline as CP
from . import osrs_codec


def pack_hsl(h: int, s: int, l: int) -> int:
    return ((int(h) & 63) << 10) | ((int(s) & 7) << 7) | (int(l) & 127)


class ClosedChunkBuilder:
    """Watertight closed-shell geometry builder in world game units (+x right, +y back, +z up)."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.V: list[tuple[float, float, float]] = []
        self.F: list[tuple[int, int, int]] = []
        self.MAT: list[int] = []       # Material index into palette table
        self.TEX: list[int] = []       # -1 for untextured, else OSRS texture ID (e.g. 59, 17, 24)
        self.FLAT: list[int] = []      # 0 smooth Gouraud, 1 flat
        self.PRIO: list[int] = []      # 0..10
        self.ALPHA: list[int] = []     # 0..255

    def add_v(self, p: tuple[float, float, float]) -> int:
        i = len(self.V)
        self.V.append((float(p[0]), float(p[1]), float(p[2])))
        return i

    def add_tri(self, a: int, b: int, c: int, mat: int, *, tex: int = -1, flat: int = 0, prio: int = 0, alpha: int = 0) -> None:
        if a == b or b == c or c == a:
            return
        self.F.append((a, b, c))
        self.MAT.append(int(mat))
        self.TEX.append(int(tex))
        self.FLAT.append(int(flat))
        self.PRIO.append(int(prio))
        self.ALPHA.append(int(alpha))

    def add_loft(
        self,
        rings: list[list[tuple[float, float, float]]],
        seg_mats: list[list[int]] | list[int],
        *,
        seg_tex: list[int] | int = -1,
        cap_start: int | None = None,
        cap_end: int | None = None,
        cap_start_pt: tuple[float, float, float] | None = None,
        cap_end_pt: tuple[float, float, float] | None = None,
        flat: int = 0,
        prio: int = 0,
    ) -> None:
        """Add a closed watertight loft across equal-length rings."""
        n = len(rings[0])
        ir = [[self.add_v(p) for p in r] for r in rings]
        for k in range(len(rings) - 1):
            r0, r1 = ir[k], ir[k + 1]
            mrow = seg_mats[k]
            tx = seg_tex[k] if isinstance(seg_tex, list) else int(seg_tex)
            for i in range(n):
                j = (i + 1) % n
                m = mrow[i % len(mrow)] if isinstance(mrow, list) else int(mrow)
                self.add_tri(r0[i], r0[j], r1[j], m, tex=tx, flat=flat, prio=prio)
                self.add_tri(r0[i], r1[j], r1[i], m, tex=tx, flat=flat, prio=prio)
        if cap_start is not None:
            r0 = rings[0]
            pt = cap_start_pt if cap_start_pt is not None else tuple(sum(p[d] for p in r0) / n for d in range(3))
            ci = self.add_v(pt)
            for i in range(n):
                j = (i + 1) % n
                self.add_tri(ir[0][j], ir[0][i], ci, cap_start, tex=-1, flat=flat, prio=prio)
        if cap_end is not None:
            r1 = rings[-1]
            pt = cap_end_pt if cap_end_pt is not None else tuple(sum(p[d] for p in r1) / n for d in range(3))
            ci = self.add_v(pt)
            for i in range(n):
                j = (i + 1) % n
                self.add_tri(ir[-1][i], ir[-1][j], ci, cap_end, tex=-1, flat=flat, prio=prio)

    def add_beveled_box(
        self,
        cx: float,
        cy: float,
        z0: float,
        z1: float,
        hx: float,
        hy: float,
        *,
        bevel: float = 8.0,
        mat: int = 0,
        top_mat: int | None = None,
        tex: int = -1,
        flat: int = 0,
    ) -> None:
        """Add a crisp chamfered-corner architectural block (never a raw 12-tri cube!)."""
        b = min(bevel, hx * 0.35, hy * 0.35, (z1 - z0) * 0.25)

        def oct_rect(z: float, dx: float, dy: float, c: float) -> list[tuple[float, float, float]]:
            return [
                (cx - dx + c, cy - dy, z),
                (cx + dx - c, cy - dy, z),
                (cx + dx, cy - dy + c, z),
                (cx + dx, cy + dy - c, z),
                (cx + dx - c, cy + dy, z),
                (cx - dx + c, cy + dy, z),
                (cx - dx, cy + dy - c, z),
                (cx - dx, cy - dy + c, z),
            ]

        rings = [
            oct_rect(z0, hx - b * 0.5, hy - b * 0.5, b),
            oct_rect(z0 + b, hx, hy, b),
            oct_rect(z1 - b, hx, hy, b),
            oct_rect(z1, hx - b * 0.5, hy - b * 0.5, b),
        ]
        tm = top_mat if top_mat is not None else mat
        self.add_loft(rings, [mat, mat, tm], seg_tex=[-1, tex, -1], cap_start=mat, cap_end=tm, flat=flat)

    def add_fluted_pillar(
        self,
        cx: float,
        cy: float,
        z0: float,
        height: float,
        radius: float,
        *,
        n_flutes: int = 8,
        stone_mat: int = 0,
        trim_mat: int = 1,
        accent_mat: int = 2,
        frieze_tex: int = -1,
    ) -> None:
        """Add a monumental fluted temple pillar with stepped plinth, shaft flutes, frieze ring & flared capital."""
        n = n_flutes * 2

        def f_ring(z: float, ro: float, ri: float) -> list[tuple[float, float, float]]:
            pts = []
            for i in range(n):
                a = 2.0 * math.pi * i / n
                r = ro if i % 2 == 0 else ri
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
            return pts

        r = float(radius)
        h = float(height)
        spec = [
            # Stepped plinth base
            (0.00, r * 1.48, r * 1.38, stone_mat, -1),
            (0.06, r * 1.48, r * 1.38, stone_mat, -1),
            (0.09, r * 1.28, r * 1.18, trim_mat, -1),
            (0.13, r * 1.22, r * 1.12, trim_mat, -1),
            (0.16, r * 0.96, r * 0.80, stone_mat, -1),
            # Fluted shaft with carved recessed bands
            (0.32, r * 1.00, r * 0.80, stone_mat, -1),
            (0.46, r * 0.96, r * 0.78, stone_mat, -1),
            # Mid frieze band (supports scrolling texture!)
            (0.49, r * 1.12, r * 1.04, trim_mat, -1),
            (0.55, r * 1.06, r * 0.98, accent_mat, frieze_tex),
            (0.58, r * 1.12, r * 1.04, trim_mat, -1),
            # Upper fluted shaft
            (0.61, r * 0.94, r * 0.76, stone_mat, -1),
            (0.82, r * 0.92, r * 0.74, stone_mat, -1),
            # Flared stepped temple capital
            (0.86, r * 1.16, r * 1.06, trim_mat, -1),
            (0.91, r * 1.38, r * 1.26, stone_mat, -1),
            (0.97, r * 1.50, r * 1.38, trim_mat, -1),
            (1.00, r * 1.42, r * 1.32, stone_mat, -1),
        ]
        rings = [f_ring(z0 + frac * h, ro, ri) for (frac, ro, ri, _, _) in spec]
        mats = [spec[i + 1][3] for i in range(len(spec) - 1)]
        texs = [spec[i + 1][4] for i in range(len(spec) - 1)]
        self.add_loft(rings, mats, seg_tex=texs, cap_start=stone_mat, cap_end=trim_mat)

    def add_ring_frieze(
        self,
        cx: float,
        cy: float,
        z0: float,
        z1: float,
        r_inner: float,
        r_outer: float,
        *,
        n_seg: int = 24,
        mat: int = 2,
        tex: int = -1,
        flat: int = 0,
    ) -> None:
        """Add a closed watertight ring/toroidal frieze band (e.g. scrolling magma/water channel)."""
        # Closed 4-point cross-section swept around a full circle (watertight torus!)
        sec = [
            (r_inner, z0),
            (r_outer, z0),
            (r_outer, z1),
            (r_inner, z1),
        ]
        rings: list[list[tuple[float, float, float]]] = []
        for s_i in range(n_seg):
            a = 2.0 * math.pi * s_i / n_seg
            ca, sa = math.cos(a), math.sin(a)
            rings.append([(cx + rad * ca, cy + rad * sa, z) for (rad, z) in sec])
        # Close loop cleanly back to ring 0!
        n = 4
        ir = [[self.add_v(p) for p in r] for r in rings]
        for s_i in range(n_seg):
            r0 = ir[s_i]
            r1 = ir[(s_i + 1) % n_seg]
            for i in range(n):
                j = (i + 1) % n
                # Apply scrolling texture to top & inner-facing channel strips (i in (1, 2))
                tx = tex if (tex >= 0 and i in (1, 2)) else -1
                self.add_tri(r0[i], r0[j], r1[j], mat, tex=tx, flat=flat)
                self.add_tri(r0[i], r1[j], r1[i], mat, tex=tx, flat=flat)

    # ------------------------------------------------------------------------------------------
    # Forge v4.0 architecture kit (added for the Pale Lantern Cloister full-goal run): local-frame
    # placement, auto-oriented closed shells, flagstone fields, pointed arches, lancet windows,
    # tube sweeps and hanging lantern cages. Every helper appends closed (0/0/0) shells only.
    # ------------------------------------------------------------------------------------------
    def mark(self) -> tuple[int, int]:
        """Return a (vertex, face) cursor; pass it to `place()` / `orient_shell()` after adding geometry."""
        return len(self.V), len(self.F)

    def place(self, cursor: tuple[int, int], *, rot_z_deg: float = 0.0, translate: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
        """Rotate every vertex added since `cursor` about the world Z axis, then translate it."""
        c, s = math.cos(math.radians(rot_z_deg)), math.sin(math.radians(rot_z_deg))
        tx, ty, tz = translate
        for i in range(cursor[0], len(self.V)):
            x, y, z = self.V[i]
            self.V[i] = (x * c - y * s + tx, x * s + y * c + ty, z + tz)

    def orient_shell(self, cursor: tuple[int, int]) -> float:
        """Flip the faces added since `cursor` if the closed shell they form has negative signed volume."""
        f0 = cursor[1]
        if f0 >= len(self.F):
            return 0.0
        vol = 0.0
        for a, b, c in self.F[f0:]:
            pa, pb, pc = self.V[a], self.V[b], self.V[c]
            vol += (pa[0] * (pb[1] * pc[2] - pb[2] * pc[1]) - pa[1] * (pb[0] * pc[2] - pb[2] * pc[0]) + pa[2] * (pb[0] * pc[1] - pb[1] * pc[0]))
        if vol < 0.0:
            for i in range(f0, len(self.F)):
                a, b, c = self.F[i]
                self.F[i] = (a, c, b)
        return vol / 6.0

    def add_shell(self, rings, seg_mats, *, cap_start: int, cap_end: int, cap_start_pt=None, cap_end_pt=None,
                  flat: int = 0, seg_tex: list[int] | int = -1) -> None:
        """`add_loft` with both caps + automatic outward orientation (ring winding no longer matters)."""
        cur = self.mark()
        self.add_loft(rings, seg_mats, seg_tex=seg_tex, cap_start=cap_start, cap_end=cap_end,
                      cap_start_pt=cap_start_pt, cap_end_pt=cap_end_pt, flat=flat)
        self.orient_shell(cur)

    def add_ngon_tier(self, cx: float, cy: float, z0: float, z1: float, r0: float, r1: float, n: int, *,
                      mat: int, top_mat: int | None = None, phase: float = 0.0, bevel: float = 0.0, flat: int = 0) -> None:
        """Regular n-gon frustum step (dais tiers, plinths, drums) with an optional top chamfer."""
        def ring(r: float, z: float):
            return [(cx + r * math.cos(phase + 2 * math.pi * i / n), cy + r * math.sin(phase + 2 * math.pi * i / n), z) for i in range(n)]
        tm = mat if top_mat is None else top_mat
        if bevel > 0.0 and (z1 - z0) > bevel * 1.5:
            self.add_shell([ring(r0, z0), ring(r1 + bevel * 0.5, z1 - bevel), ring(r1 - bevel * 0.5, z1)], [mat, tm], cap_start=mat, cap_end=tm, flat=flat)
        else:
            self.add_shell([ring(r0, z0), ring(r1, z1)], [mat], cap_start=mat, cap_end=tm, flat=flat)

    def add_prism(self, poly_xy, z0: float, z1: float, *, mat: int, top_mat: int | None = None, bevel: float = 0.0, flat: int = 0) -> None:
        """Vertical prism over a convex polygon with a chamfered top edge (flagstones, inlays, sills)."""
        n = len(poly_xy)
        cx = sum(p[0] for p in poly_xy) / n
        cy = sum(p[1] for p in poly_xy) / n
        tm = mat if top_mat is None else top_mat

        def ring(z: float, shrink: float):
            out = []
            for x, y in poly_xy:
                d = math.hypot(x - cx, y - cy)
                k = max(0.0, 1.0 - shrink / d) if d > 1e-9 else 1.0
                out.append((cx + (x - cx) * k, cy + (y - cy) * k, z))
            return out
        b = min(bevel, (z1 - z0) * 0.5)
        if b > 0.0:
            self.add_shell([ring(z0, 0.0), ring(z1 - b, 0.0), ring(z1, b)], [mat, tm], cap_start=mat, cap_end=tm, flat=flat)
        else:
            self.add_shell([ring(z0, 0.0), ring(z1, 0.0)], [mat], cap_start=mat, cap_end=tm, flat=flat)

    def add_flagstone_field(self, x0: float, y0: float, x1: float, y1: float, z0: float, z1: float, nx: int, ny: int, *,
                            mats: list[int], gap: float = 5.0, jitter: float = 0.18, bevel: float = 3.0, seed: int = 7,
                            keep=None, lift: float = 3.0) -> int:
        """Irregular hand-laid flagstones: jittered shared grid corners, per-stone gap, chamfer, height and
        material variation. `keep(cx, cy)` may reject stones (e.g. outside an octagonal arena). Returns the count."""
        rng = np.random.default_rng(seed)
        gx = np.linspace(x0, x1, nx + 1)
        gy = np.linspace(y0, y1, ny + 1)
        P = np.zeros((nx + 1, ny + 1, 2))
        for i in range(nx + 1):
            for j in range(ny + 1):
                jx = 0.0 if i in (0, nx) else (rng.random() - 0.5) * 2.0 * jitter * (x1 - x0) / nx
                jy = 0.0 if j in (0, ny) else (rng.random() - 0.5) * 2.0 * jitter * (y1 - y0) / ny
                P[i, j] = (gx[i] + jx, gy[j] + jy)
        count = 0
        for i in range(nx):
            for j in range(ny):
                quad = [P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]]
                c = np.mean(quad, axis=0)
                m = mats[int(rng.integers(0, len(mats)))]
                dz = float(rng.random()) * lift
                if keep is not None and not keep(float(c[0]), float(c[1])):
                    continue
                poly = []
                for q in quad:
                    d = q - c
                    ln = float(np.linalg.norm(d))
                    poly.append(tuple(c + d * max(0.2, 1.0 - gap / max(ln, 1e-6))))
                self.add_prism(poly, z0, z1 + dz, mat=m, bevel=bevel)
                count += 1
        return count

    def add_tube(self, pts, mat, *, sides: int = 6, flat: int = 0, tip_start=None, tip_end=None) -> None:
        """Sweep an n-gon along `pts` = [(x, y, z, radius), ...] (chains, ribs, brackets, candle posts)."""
        P = np.array([p[:3] for p in pts], dtype=np.float64)
        rings = []
        prev = None
        for i, p in enumerate(pts):
            t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
            t = t / max(float(np.linalg.norm(t)), 1e-9)
            ref = np.array([0.0, 0.0, 1.0]) if abs(t[2]) < 0.92 else np.array([1.0, 0.0, 0.0])
            u = np.cross(t, ref)
            u /= max(float(np.linalg.norm(u)), 1e-9)
            if prev is not None and float(u @ prev) < 0.0:
                u = -u
            prev = u
            w = np.cross(t, u)
            r = float(p[3])
            rings.append([tuple(P[i] + u * r * math.cos(2 * math.pi * k / sides) + w * r * math.sin(2 * math.pi * k / sides)) for k in range(sides)])
        mats = mat if isinstance(mat, list) else [mat] * (len(rings) - 1)
        m0 = mats[0] if not isinstance(mats[0], list) else mats[0][0]
        m1 = mats[-1] if not isinstance(mats[-1], list) else mats[-1][0]
        self.add_shell(rings, mats, cap_start=m0, cap_end=m1, cap_start_pt=tip_start, cap_end_pt=tip_end, flat=flat)

    @staticmethod
    def pointed_arch_points(span: float, rise: float, n_side: int = 6) -> list[tuple[float, float]]:
        """(u, v) points of a Gothic two-centred pointed arch from (-span/2, 0) over the apex (0, rise) to (+span/2, 0)."""
        pts = []
        k = rise / (0.8660254 * span)
        for i in range(n_side + 1):
            a = math.radians(180.0 - 60.0 * i / n_side)
            pts.append((span * 0.5 + span * math.cos(a), span * math.sin(a) * k))
        for i in range(n_side - 1, -1, -1):
            a = math.radians(180.0 - 60.0 * i / n_side)
            pts.append((-(span * 0.5 + span * math.cos(a)), span * math.sin(a) * k))
        return pts

    def add_pointed_arch(self, cx: float, y: float, z_spring: float, span: float, rise: float, *, thick: float, depth: float,
                         mat: int, trim_mat: int | None = None, n_side: int = 6) -> None:
        """Archivolt of a pointed arch standing in the local XZ plane at depth `y` (rotate with `place()`)."""
        path = self.pointed_arch_points(span, rise, n_side)
        rings = []
        for i, (u, v) in enumerate(path):
            pu, pv = path[max(i - 1, 0)]
            nu, nv = path[min(i + 1, len(path) - 1)]
            tu, tv = nu - pu, nv - pv
            ln = max(math.hypot(tu, tv), 1e-9)
            ox, oz = tv / ln, -tu / ln  # outward normal of the arch curve (curve runs left -> apex -> right)
            if i == 0:
                ox, oz = -1.0, 0.0
            elif i == len(path) - 1:
                ox, oz = 1.0, 0.0
            rings.append([
                (cx + u, y - depth * 0.5, z_spring + v),
                (cx + u + ox * thick, y - depth * 0.5, z_spring + v + oz * thick),
                (cx + u + ox * thick * 1.12, y, z_spring + v + oz * thick * 1.12),
                (cx + u + ox * thick, y + depth * 0.5, z_spring + v + oz * thick),
                (cx + u, y + depth * 0.5, z_spring + v),
                (cx + u - ox * thick * 0.10, y, z_spring + v - oz * thick * 0.10),
            ])
        tm = mat if trim_mat is None else trim_mat
        self.add_shell(rings, [[tm, mat, mat, tm, mat, mat]] * (len(rings) - 1), cap_start=mat, cap_end=mat)

    def add_lancet_window(self, cx: float, y: float, z_sill: float, width: float, height: float, *, frame_mat: int,
                          glow_mat: int, mullion_mat: int | None = None, depth: float = 26.0, frame: float = 12.0) -> None:
        """Recessed lancet window: jambs + pointed archivolt + sill + glowing faceted pane + centre mullion."""
        jamb_h = height * 0.58
        rise = height - jamb_h
        for sx in (-1.0, 1.0):
            self.add_beveled_box(cx + sx * (width * 0.5 + frame * 0.5), y, z_sill, z_sill + jamb_h, frame * 0.5, depth * 0.5, bevel=3.0, mat=frame_mat)
        self.add_pointed_arch(cx, y, z_sill + jamb_h, width, rise, thick=frame, depth=depth, mat=frame_mat)
        self.add_beveled_box(cx, y, z_sill - frame, z_sill, width * 0.5 + frame * 1.3, depth * 0.62, bevel=3.0, mat=frame_mat)
        arch = self.pointed_arch_points(width, rise, 5)
        prof = [(-width * 0.5, 0.0)] + [(u, jamb_h + v) for u, v in arch] + [(width * 0.5, 0.0)]
        front = [(cx + u, y - depth * 0.10, z_sill + v) for u, v in prof]
        back = [(cx + u, y + depth * 0.22, z_sill + v) for u, v in prof]
        self.add_shell([front, back], [glow_mat], cap_start=glow_mat, cap_end=glow_mat, flat=1,
                       cap_start_pt=(cx, y - depth * 0.22, z_sill + height * 0.46))
        mm = frame_mat if mullion_mat is None else mullion_mat
        self.add_beveled_box(cx, y - depth * 0.16, z_sill, z_sill + height * 0.93, frame * 0.26, depth * 0.16, bevel=1.5, mat=mm)
        self.add_beveled_box(cx, y - depth * 0.16, z_sill + jamb_h * 0.62, z_sill + jamb_h * 0.62 + frame * 0.5, width * 0.47, depth * 0.14, bevel=1.5, mat=mm)

    def add_lantern(self, cx: float, cy: float, z_top: float, *, drop: float = 120.0, radius: float = 34.0, height: float = 84.0,
                    metal_mat: int, glow_mat: int, bars: int = 6) -> None:
        """Hanging caged lantern: chain, conical cap, faceted glowing core, bowed cage bars and a base finial."""
        z_cap = z_top - drop
        self.add_tube([(cx, cy, z_top, 3.2), (cx, cy, z_top - drop * 0.5, 3.2), (cx, cy, z_cap + 4.0, 3.2)], metal_mat, sides=4)
        n = max(bars, 5)
        def ring(r: float, z: float, ph: float = 0.0):
            return [(cx + r * math.cos(ph + 2 * math.pi * i / n), cy + r * math.sin(ph + 2 * math.pi * i / n), z) for i in range(n)]
        self.add_shell([ring(radius * 1.12, z_cap - 14.0), ring(radius * 0.72, z_cap - 4.0), ring(radius * 0.22, z_cap + 8.0)], [metal_mat, metal_mat],
                       cap_start=metal_mat, cap_end=metal_mat)
        zc = z_cap - 14.0 - height * 0.5
        self.add_shell([ring(radius * 0.34, zc + height * 0.46), ring(radius * 0.74, zc + height * 0.18), ring(radius * 0.80, zc - height * 0.12), ring(radius * 0.36, zc - height * 0.44)],
                       [glow_mat, glow_mat, glow_mat], cap_start=glow_mat, cap_end=glow_mat, flat=1)
        for i in range(n):
            a = 2 * math.pi * i / n + math.pi / n
            ca, sa = math.cos(a), math.sin(a)
            self.add_tube([(cx + ca * r, cy + sa * r, z, 2.6) for r, z in ((radius * 0.98, z_cap - 14.0), (radius * 1.10, zc + height * 0.2), (radius * 1.08, zc - height * 0.18), (radius * 0.70, zc - height * 0.5))],
                          metal_mat, sides=4)
        zb = zc - height * 0.5
        self.add_shell([ring(radius * 0.86, zb + 4.0), ring(radius * 0.92, zb - 4.0), ring(radius * 0.30, zb - 18.0)], [metal_mat, metal_mat],
                       cap_start=metal_mat, cap_end=metal_mat, cap_end_pt=(cx, cy, zb - 34.0))


def bake_world_ao_and_export_chunks(
    chunks: list[ClosedChunkBuilder],
    palettes: list[list[tuple[int, int, int]]],
    out_dir: str | Path,
    *,
    ao_radius_u: float = 160.0,
    ao_rays: int = 96,
    max_face_textures: int | None = None,
    use_blender_ao: bool = True,
) -> dict[str, Any]:
    """Bake unified world-space Micro-AO across ALL chunks together, paint 4-step OSRS tones,
    encode authentic `face_textures` + `texture_triangles` + `texture_coords` via `osrs_codec.py`,
    and verify roundtrip + TSPS budget + `0/0/0` manifold topology for every chunk."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Concatenate all chunks in shared world coordinates so Micro-AO crosses chunk seams seamlessly!
    all_v = []
    all_f = []
    v_off = 0
    slices: list[tuple[int, int, int, int]] = []
    for ch in chunks:
        vc = np.asarray(ch.V, dtype=np.float64)
        fc = np.asarray(ch.F, dtype=np.int64)
        all_v.append(vc)
        all_f.append(fc + v_off)
        slices.append((v_off, v_off + len(vc), sum(len(x.F) for x in chunks[:chunks.index(ch)]), 0))
        v_off += len(vc)

    V_world = np.vstack(all_v)
    F_world = np.vstack(all_f)

    # Scale world coords down by 1/1000 for numerical stability in Blender raycast AO
    scale_w = 1.0 / 1000.0
    ao_actually_used = False
    ao_fallback_reason: str | None = None
    if use_blender_ao:
        try:
            ao_v = CP.blender_bake("ao", V_world * scale_w, F_world, maxd=ao_radius_u * scale_w, nray=ao_rays)["AO"]
            ao_actually_used = True
        except Exception as exc:
            ao_fallback_reason = str(exc)
            # Pure-math fallback (height + normal lighting) if Blender unavailable under strict isolation
            ao_v = np.clip(1.0 - (V_world[:, 2] - V_world[:, 2].min()) / max(float(np.ptp(V_world[:, 2])), 1.0), 0.0, 1.0)
    else:
        ao_v = np.clip(1.0 - (V_world[:, 2] - V_world[:, 2].min()) / max(float(np.ptp(V_world[:, 2])), 1.0), 0.0, 1.0)

    ld_sun = np.array([-50.0, -50.0, 50.0], dtype=np.float64)
    ld_sun /= np.linalg.norm(ld_sun)

    chunk_reports = []
    bins_written: list[Path] = []
    v_cursor = 0
    for ch in chunks:
        vc = np.asarray(ch.V, dtype=np.float64)
        fc = np.asarray(ch.F, dtype=np.int64)
        mc = np.asarray(ch.MAT, dtype=np.int64)
        tc = np.asarray(ch.TEX, dtype=np.int32)
        flc = np.asarray(ch.FLAT, dtype=np.int32)
        prc = np.asarray(ch.PRIO, dtype=np.int32)
        alc = np.asarray(ch.ALPHA, dtype=np.int32)

        if max_face_textures == 0:
            tc[:] = -1

        ao_chunk_v = ao_v[v_cursor : v_cursor + len(vc)]
        v_cursor += len(vc)
        ao_f = ao_chunk_v[fc].mean(axis=1)
        _, fn, _ = OPS.face_geom(vc, fc)

        # Combine unified world-space Micro-AO + directional sun shading + rear lift into 4-step palette tones!
        lit = -(fn @ ld_sun)  # lower = brighter
        is_rear = fn[:, 1] > 0.15
        score = 0.55 * ao_f + 0.45 * np.clip((lit + 1.0) * 0.5, 0.0, 1.0)
        score = np.where(is_rear, score - 0.18, score)

        col_arr = np.zeros(len(fc), dtype=np.int32)
        for mi in sorted(set(mc.tolist())):
            pal = palettes[mi]
            sel = mc == mi
            n_lv = len(pal)
            if n_lv <= 1:
                t_idx = np.zeros(int(sel.sum()), dtype=np.int64)
            else:
                qs = np.linspace(0.0, 1.0, n_lv + 1)[1:-1]
                t_idx = np.digitize(score[sel], np.quantile(score[sel], qs))
                t_idx = np.where(is_rear[sel] & (t_idx == n_lv - 1), max(0, n_lv - 2), t_idx)
            for idx_local, fi in enumerate(np.flatnonzero(sel).tolist()):
                h, s, l = pal[int(t_idx[idx_local])]
                col_arr[fi] = pack_hsl(h, s, l)

        # Quantize & eliminate any degenerates while preserving closed 0/0/0 manifold
        Vo, Fo, [col_q, tc_q, flc_q, prc_q, alc_q], deg_rep = CP.quantize_no_degenerates(
            vc, fc, [col_arr, tc, flc, prc, alc]
        )
        Vo, Fo, [col_q, tc_q, flc_q, prc_q, alc_q] = CP.spatial_sort_mesh(
            Vo, Fo, [col_q, tc_q, flc_q, prc_q, alc_q]
        )

        # Build rev-239 planar texture mapping triangles if any face has a valid texture ID
        has_tex = bool((tc_q >= 0).any())
        model_dict: dict[str, Any] = {
            "vertices": Vo.tolist(),
            "faces": Fo.tolist(),
            "colors": [int(c) for c in col_q],
            "render_types": [int(x) for x in flc_q],
            "priorities": [int(x) for x in prc_q],
            "alphas": [int(x) for x in alc_q],
        }
        if has_tex:
            # Create one clean planar OSRS texture triangle mapping world X/Z span
            xmin, ymin, zmin = int(Vo[:, 0].min()), int(Vo[:, 1].min()), int(Vo[:, 2].min())
            xmax, ymax, zmax = int(Vo[:, 0].max()), int(Vo[:, 1].max()), int(Vo[:, 2].max())
            # Append 3 unused anchor vertices (or pick existing extreme indices) for the planar P/M/N projection triangle
            # Standard rev-239 technique: reference 3 spread vertices from the chunk itself
            p_i = int(np.argmin(Vo[:, 0] + Vo[:, 2]))
            m_i = int(np.argmax(Vo[:, 0] - Vo[:, 2]))
            n_i = int(np.argmax(Vo[:, 2] - Vo[:, 0]))
            if len({p_i, m_i, n_i}) < 3:
                p_i, m_i, n_i = 0, min(1, len(Vo) - 1), min(2, len(Vo) - 1)
            model_dict["face_textures"] = [int(x) for x in tc_q]
            model_dict["texture_types"] = [0]
            model_dict["texture_triangles"] = [[p_i, m_i, n_i]]
            model_dict["texture_coords"] = [0 if int(x) >= 0 else -1 for x in tc_q]

        raw = osrs_codec.encode_model(model_dict)
        bin_path = out / f"{ch.name}.bin"
        bin_path.write_bytes(raw)
        bins_written.append(bin_path)

        _, _, ec = OPS._edge_counts(Fo)
        rt = osrs_codec.verify_roundtrip([bin_path])
        bud = osrs_codec.measure_tsps_budget([bin_path])
        chunk_reports.append({
            "name": ch.name,
            "bin": str(bin_path),
            "verts": int(len(Vo)),
            "faces": int(len(Fo)),
            "bytes": len(raw),
            "packet_bytes": bud["models"][0]["packetBytes"],
            "packet_verdict": bud["models"][0]["verdict"],
            "open_edges": int((ec == 1).sum()),
            "nonmanifold_edges": int((ec > 2).sum()),
            "degenerate_faces": deg_rep["degenerate_left"],
            "textured_faces": int((tc_q >= 0).sum()),
            "roundtrip_ok": rt["ok"],
        })

    all_ok = all(
        c["roundtrip_ok"]
        and c["packet_verdict"] == "SAFE"
        and c["open_edges"] == 0
        and c["nonmanifold_edges"] == 0
        and c["degenerate_faces"] == 0
        for c in chunk_reports
    )
    summary = {
        "ok": all_ok,
        "chunks": chunk_reports,
        "total_verts": sum(c["verts"] for c in chunk_reports),
        "total_faces": sum(c["faces"] for c in chunk_reports),
        "total_packet_bytes": sum(c["packet_bytes"] for c in chunk_reports),
        "unified_world_ao": ao_actually_used,
        "ao_fallback_reason": ao_fallback_reason,
    }
    (out / "lair_kit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def export_chunks_world_ao(
    chunks: list[ClosedChunkBuilder],
    palettes: list[list[tuple[int, int, int]]],
    out_dir: str | Path,
    *,
    ao_radius_u: float = 260.0,
    ao_rays: int = 96,
    light_dir: tuple[float, float, float] = (-0.55, -0.55, 0.63),
    ao_weight: float = 0.54,
    rear_l_floor: int = 24,
    room_budget: bool = True,
    max_face_textures: int | None = None,
    use_blender_ao: bool = True,
    rear_tone_lift: bool = True,
) -> dict[str, Any]:
    """Unified world-space Micro-AO export for z-up game-space chunks (+x east, +y north, +z up).

    `rear_tone_lift`: faces whose normal points away from the south-east key light (rear / north-facing, the
    side the rear-3/4 audit camera sees) never receive the darkest tone of a >= 3-step ramp and are shifted one
    step brighter, mirroring `crisp_osrs_pipeline`'s rear bounce lift so rear34 renders do not crush below L14.

    This is the production path proven on the proof suites (previously duplicated inside suite scripts):
      * ONE Blender ray-cast AO bake over ALL chunks so crevice shading crosses chunk seams,
      * per-material percentile-stretched AO + key-light score digitised into the material's tone ramp
        (brightest tone first), with every tone clamped to `rear_l_floor` (anti-crush),
      * game (+x, +y north, +z up) -> OSRS (+x, -y up, +z north) axis conversion,
      * zero-area repair on the integer lattice, deterministic vertex/face sort,
      * per-chunk `0/0/0` topology, roundtrip and (room) packet-budget audit.
    Returns the same summary shape as `bake_world_ao_and_export_chunks` plus `ao_rays` / `ao_radius_u`.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    sizes = [len(ch.V) for ch in chunks]
    offs = np.concatenate([[0], np.cumsum(sizes)])
    V_world = np.vstack([np.asarray(ch.V, dtype=np.float64) for ch in chunks])
    F_world = np.vstack([np.asarray(ch.F, dtype=np.int64) + int(offs[i]) for i, ch in enumerate(chunks)])
    ao_used, ao_reason = False, None
    ao_v = None
    if use_blender_ao:
        try:
            sc = 1.0 / 1000.0
            ao_v = CP.blender_bake("ao", V_world * sc, F_world, maxd=ao_radius_u * sc, nray=ao_rays)["AO"]
            ao_used = True
        except Exception as exc:  # strict isolation / no Blender: explicit, recorded fallback
            ao_reason = str(exc)
    if ao_v is None:
        ao_v = np.clip(0.35 + 0.65 * (V_world[:, 2] - V_world[:, 2].min()) / max(float(np.ptp(V_world[:, 2])), 1.0), 0.0, 1.0)
    ld = np.asarray(light_dir, dtype=np.float64)
    ld /= np.linalg.norm(ld)

    def area2(Vq: np.ndarray, Fs: np.ndarray) -> np.ndarray:
        a, b, c = (Vq[Fs[:, k]].astype(np.float64) for k in range(3))
        return np.linalg.norm(np.cross(b - a, c - a), axis=1)

    reports: list[dict[str, Any]] = []
    for ci, ch in enumerate(chunks):
        vc = np.asarray(ch.V, dtype=np.float64)
        fc = np.asarray(ch.F, dtype=np.int64)
        mc = np.asarray(ch.MAT, dtype=np.int64)
        tc = np.asarray(ch.TEX, dtype=np.int32).copy()
        flc = np.asarray(ch.FLAT, dtype=np.int32)
        prc = np.asarray(ch.PRIO, dtype=np.int32)
        alc = np.asarray(ch.ALPHA, dtype=np.int32)
        if max_face_textures == 0:
            tc[:] = -1
        ao_f = ao_v[int(offs[ci]):int(offs[ci + 1])][fc].mean(axis=1)
        _, fn, _ = OPS.face_geom(vc, fc)
        comb = np.clip(ao_weight * ao_f + (1.0 - ao_weight) * np.clip((fn @ ld + 1.0) * 0.5, 0.0, 1.0), 0.0, 1.0)
        col = np.zeros(len(fc), dtype=np.int32)
        for mi in sorted(set(mc.tolist())):
            pal = [(h, s, max(int(l), int(rear_l_floor))) for h, s, l in palettes[mi]]
            sel = mc == mi
            if len(pal) == 1:
                col[sel] = pack_hsl(*pal[0])
                continue
            dark = 1.0 - comb[sel]
            lo, hi = np.percentile(dark, [4, 96])
            sv = np.clip((dark - lo) / max(float(hi - lo), 1e-6), 0.0, 1.0)
            ti = np.digitize(sv, np.percentile(sv, np.linspace(0.0, 100.0, len(pal) + 1)[1:-1]))
            ti = np.minimum(ti, len(pal) - 1)
            if rear_tone_lift and len(pal) >= 3:
                rear = fn[sel, 1] > 0.15
                ti = np.where(rear, np.maximum(np.minimum(ti, len(pal) - 2) - 1, 0), ti)
            lut = np.array([pack_hsl(*t) for t in pal], dtype=np.int32)
            col[sel] = lut[ti]
        Vo = np.rint(vc[:, [0, 2, 1]] * np.array([1.0, -1.0, 1.0])).astype(np.int32)
        for _ in range(30):
            bad = np.flatnonzero(area2(Vo, fc) == 0)
            if len(bad) == 0:
                break
            prog = False
            for fi in bad:
                fixed = False
                for vi in fc[fi]:
                    orig = Vo[vi].copy()
                    inc = fc[(fc == vi).any(axis=1)]
                    for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0), (1, 0, 1), (-1, 0, 1), (1, 1, 0), (0, 1, 1)):
                        Vo[vi] = orig + np.array(d, dtype=np.int32)
                        if (area2(Vo, inc) > 0).all():
                            prog = fixed = True
                            break
                    if fixed:
                        break
                    Vo[vi] = orig
            if not prog:
                break
        order = np.lexsort((Vo[:, 2], Vo[:, 0], Vo[:, 1]))
        inv = np.empty_like(order)
        inv[order] = np.arange(len(order))
        Vo = Vo[order]
        Fs = inv[fc]
        f_ord = np.lexsort((Fs.max(axis=1), Fs.min(axis=1)))
        Fs, col, tc, flc, prc, alc = Fs[f_ord], col[f_ord], tc[f_ord], flc[f_ord], prc[f_ord], alc[f_ord]
        md: dict[str, Any] = {
            "vertices": Vo.tolist(), "faces": Fs.tolist(), "colors": [int(c) for c in col],
            "render_types": [int(x) for x in flc], "priorities": [int(x) for x in prc], "alphas": [int(x) for x in alc],
        }
        if bool((tc >= 0).any()):
            md["face_textures"] = [int(t) for t in tc]
            md["texture_types"] = [0]
            md["texture_triangles"] = [[int(np.argmin(Vo[:, 0] + Vo[:, 2])), int(np.argmax(Vo[:, 0] - Vo[:, 2])), int(np.argmax(Vo[:, 2] - Vo[:, 0]))]]
            md["texture_coords"] = [0 if int(t) >= 0 else -1 for t in tc]
        raw = osrs_codec.encode_model(md)
        bp = out / f"{ch.name}.bin"
        bp.write_bytes(raw)
        rt = osrs_codec.verify_roundtrip([bp])
        bud = osrs_codec.measure_tsps_budget([bp], room=room_budget)
        _, _, ec = OPS._edge_counts(Fs)
        L = col & 127
        reports.append({
            "name": ch.name, "bin": str(bp), "verts": int(len(Vo)), "faces": int(len(Fs)), "bytes": len(raw),
            "packet_bytes": bud["models"][0]["packetBytes"], "packet_verdict": bud["models"][0]["verdict"],
            "open_edges": int((ec == 1).sum()), "nonmanifold_edges": int((ec > 2).sum()),
            "degenerate_faces": int((area2(Vo, Fs) == 0).sum()), "textured_faces": int((tc >= 0).sum()),
            "roundtrip_ok": bool(rt["ok"]), "min_L": int(L.min()) if len(L) else None,
        })
    ok = all(r["roundtrip_ok"] and r["packet_verdict"] == "SAFE" and r["open_edges"] == 0 and r["nonmanifold_edges"] == 0
             and r["degenerate_faces"] == 0 for r in reports)
    summary = {
        "ok": ok, "chunks": reports, "chunk_count": len(reports),
        "total_verts": sum(r["verts"] for r in reports), "total_faces": sum(r["faces"] for r in reports),
        "total_packet_bytes": sum(r["packet_bytes"] for r in reports),
        "max_packet_bytes": max((r["packet_bytes"] for r in reports), default=0),
        "unified_world_ao": ao_used, "ao_fallback_reason": ao_reason, "ao_rays": int(ao_rays), "ao_radius_u": float(ao_radius_u),
        "min_L": min((r["min_L"] for r in reports if r["min_L"] is not None), default=None),
    }
    (out / "lair_kit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
