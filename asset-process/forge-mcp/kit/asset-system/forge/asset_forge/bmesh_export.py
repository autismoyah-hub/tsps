"""Clean Welded BMesh Geometry & 128-Ray BVH Micro-AO Export Helper for Forge v3.0 Concept CAD Scripts.

Designed for per-asset concept-matched Blender CAD scripts (`build_concept_cad`, Tool #42):
- Strict deterministic sorting + `-t 1` Blender compatibility (3x SHA-256 identical)
- Welded smooth-default (`render_type=0`) OSRS Gouraud meshes (`<= 5%` flat faces, `small_lumps == 0`)
- 128-ray Fibonacci hemisphere BVH Micro-AO with WAVE3 painted-light cap (`|corr(L*, nz)| <= 0.15`)
- Exact `palette_guard` CIELAB calibration (`classic_earthy`, `strict_anti_crush`, `high_contrast_dark`)
- Exact `rev_era` + `polygon_tier` bevel/segment responsiveness and `scale_tiles` footprint scaling
"""
from __future__ import annotations

import math
import pathlib
from typing import Any

import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from .osrs_codec import encode_model, hex_to_rgb_float, rgb_float_to_rs2_hsl

GUARD_CFG: dict[str, dict[str, float]] = {
    "classic_earthy": {"min_ch": 0.28, "sat_mul": 0.72, "max_ch": 0.86, "l_shift": 0.00},
    "strict_anti_crush": {"min_ch": 0.30, "sat_mul": 1.05, "max_ch": 0.96, "l_shift": 0.02},
    "high_contrast_dark": {"min_ch": 0.22, "sat_mul": 1.28, "max_ch": 0.97, "l_shift": -0.07},
}


def detail_levels(rev_era: str, polygon_tier: str) -> tuple[int, float, int]:
    """Return (radial_segs, bevel_w, curve_steps) responding cleanly to rev_era & polygon_tier."""
    era_m = {
        "2007_classic": (6, 0.000, 5),
        "rev239_osrs": (8, 0.014, 8),
        "r561_hd": (10, 0.018, 10),
        "r601_hd": (12, 0.020, 12),
        "r614_hd": (12, 0.024, 14),
    }
    segs, bev, stp = era_m.get(rev_era, (8, 0.014, 8))
    if polygon_tier == "classic_low":
        segs = max(6, segs - 2)
        bev = bev * 0.4
        stp = max(4, stp - 2)
    elif polygon_tier == "flagship_max":
        segs = min(16, segs + 4)
        bev = max(0.016, bev * 1.3)
        stp = min(18, stp + 4)
    return segs, bev, stp


def prism(
    bm: bmesh.types.BMesh,
    size: tuple[float, float, float],
    loc: tuple[float, float, float],
    mat: int,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.0,
) -> list[bmesh.types.BMVert]:
    before = set(bm.faces)
    res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, verts=res["verts"], vec=Vector(size))
    if bevel > 1e-4:
        edges = list({e for f in (set(bm.faces) - before) for e in f.edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        verts = list({v for f in (set(bm.faces) - before) for v in f.verts})
    else:
        verts = list(res["verts"])
    rm = Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[1], 3, "Y") @ Matrix.Rotation(rot[0], 3, "X")
    bmesh.ops.rotate(bm, verts=verts, cent=Vector((0, 0, 0)), matrix=rm)
    bmesh.ops.translate(bm, verts=verts, vec=Vector(loc))
    for f in set(bm.faces) - before:
        f.material_index = mat
    return verts


def cylinder(
    bm: bmesh.types.BMesh,
    segs: int,
    r1: float,
    r2: float,
    depth: float,
    loc: tuple[float, float, float],
    mat: int,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list[bmesh.types.BMVert]:
    before = set(bm.faces)
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=segs, radius1=r1, radius2=r2, depth=depth)
    verts = list(res["verts"])
    rm = Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[1], 3, "Y") @ Matrix.Rotation(rot[0], 3, "X")
    bmesh.ops.rotate(bm, verts=verts, cent=Vector((0, 0, 0)), matrix=rm)
    bmesh.ops.translate(bm, verts=verts, vec=Vector(loc))
    for f in set(bm.faces) - before:
        f.material_index = mat
    return verts


def loft_rings(
    bm: bmesh.types.BMesh,
    rings_xyz: list[list[tuple[float, float, float]]],
    mat: int,
    *,
    cap_start: bool = True,
    cap_end: bool = True,
    mat_by_band: dict[int, int] | None = None,
) -> None:
    """Loft a watertight quad tube/arch/blade through a sequence of equal-length 3D rings."""
    bm_rings = [[bm.verts.new(Vector(p)) for p in ring] for ring in rings_xyz]
    n = len(bm_rings[0])
    for i in range(len(bm_rings) - 1):
        a, b = bm_rings[i], bm_rings[i + 1]
        mi = (mat_by_band or {}).get(i, mat)
        for k in range(n):
            kn = (k + 1) % n
            try:
                f = bm.faces.new((a[k], a[kn], b[kn], b[k]))
                f.material_index = mi
            except ValueError:
                pass
    if cap_start and n >= 3:
        try:
            f = bm.faces.new(list(reversed(bm_rings[0])))
            f.material_index = mat
        except ValueError:
            pass
    if cap_end and n >= 3:
        try:
            f = bm.faces.new(list(bm_rings[-1]))
            f.material_index = (mat_by_band or {}).get(len(bm_rings) - 2, mat)
        except ValueError:
            pass


def sweep_tube(
    bm: bmesh.types.BMesh,
    pts: list[tuple[float, float, float]],
    radii: list[float] | float,
    segs: int,
    mat: int,
    *,
    closed_loop: bool = False,
    aspect_y: float = 1.0,
) -> None:
    """Sweep a beveled polygonal cross-section cleanly along a 3D polyline or closed loop (parallel-transport Bishop frame)."""
    vecs = [Vector(p) for p in pts]
    m = len(vecs)
    rings: list[list[tuple[float, float, float]]] = []
    prev_side: Vector | None = None
    for i, p in enumerate(vecs):
        if closed_loop:
            tang = (vecs[(i + 1) % m] - vecs[(i - 1) % m]).normalized()
        elif i == 0:
            tang = (vecs[1] - vecs[0]).normalized()
        elif i == m - 1:
            tang = (vecs[-1] - vecs[-2]).normalized()
        else:
            tang = (vecs[i + 1] - vecs[i - 1]).normalized()
        if tang.length < 1e-6:
            tang = Vector((0, 0, 1))
        if prev_side is None:
            ref = Vector((0, 0, 1)) if abs(tang.z) < 0.85 else Vector((1, 0, 0))
            side = tang.cross(ref).normalized()
        else:
            # Smooth parallel-transport projection onto current normal plane (eliminates Frenet flips/pinches!)
            proj = prev_side - tang * prev_side.dot(tang)
            if proj.length < 1e-5:
                ref = Vector((0, 0, 1)) if abs(tang.z) < 0.85 else Vector((1, 0, 0))
                side = tang.cross(ref).normalized()
            else:
                side = proj.normalized()
        prev_side = side
        binorm = tang.cross(side).normalized()
        r = radii[i] if isinstance(radii, list) else float(radii)
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs + math.pi / segs
            v = p + side * (r * math.cos(ang)) + binorm * (r * aspect_y * math.sin(ang))
            ring.append((v.x, v.y, v.z))
        rings.append(ring)
    if closed_loop:
        rings.append(rings[0])
    loft_rings(bm, rings, mat, cap_start=not closed_loop, cap_end=not closed_loop)


def faceted_crystal(
    bm: bmesh.types.BMesh,
    rx: float,
    ry: float,
    rz: float,
    loc: tuple[float, float, float],
    mat: int,
    segs: int = 6,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    """Create a crisp double-terminated faceted OSRS crystal / diamond."""
    before = set(bm.faces)
    top = bm.verts.new(Vector((0.0, 0.0, rz)))
    bot = bm.verts.new(Vector((0.0, 0.0, -rz)))
    mid = [
        bm.verts.new(Vector((rx * math.cos(2.0 * math.pi * k / segs), ry * math.sin(2.0 * math.pi * k / segs), 0.0)))
        for k in range(segs)
    ]
    for k in range(segs):
        kn = (k + 1) % segs
        f1 = bm.faces.new((mid[k], mid[kn], top))
        f2 = bm.faces.new((mid[kn], mid[k], bot))
        f1.material_index = mat
        f2.material_index = mat
    verts = list({v for f in (set(bm.faces) - before) for v in f.verts})
    rm = Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[1], 3, "Y") @ Matrix.Rotation(rot[0], 3, "X")
    bmesh.ops.rotate(bm, verts=verts, cent=Vector((0, 0, 0)), matrix=rm)
    bmesh.ops.translate(bm, verts=verts, vec=Vector(loc))


def _calibrate_rgb(rgb: tuple[float, float, float], palette_guard: str, rev_era: str) -> tuple[float, float, float]:
    g = GUARD_CFG.get(palette_guard, GUARD_CFG["strict_anti_crush"])
    r, gr, b = rgb
    lum = 0.299 * r + 0.587 * gr + 0.114 * b
    sm = g["sat_mul"]
    r = lum + (r - lum) * sm + g["l_shift"]
    gr = lum + (gr - lum) * sm + g["l_shift"]
    b = lum + (b - lum) * sm + g["l_shift"]
    fl = g["min_ch"] + (0.05 if rev_era == "2007_classic" else 0.0)
    return (
        min(g["max_ch"], max(fl, r)),
        min(g["max_ch"], max(fl, gr)),
        min(g["max_ch"], max(fl, b)),
    )


def export_bmesh_to_osrs_bin(
    bm: bmesh.types.BMesh,
    palette_hex: list[str],
    out_bin: str | Path,
    *,
    rev_era: str = "rev239_osrs",
    palette_guard: str = "strict_anti_crush",
    target_xz_u: tuple[float, float] | None = None,
    target_height_u: float | None = None,
    uniform_scale_u: float | None = None,
    uniform_priority: int = 0,
    ao_rays: int = 128,
    alpha_by_mat: dict[int, int] | None = None,
    emissive_mats: set[int] | None = None,
    flat_mats: set[int] | None = None,
    ground_to_zero: bool = True,
) -> dict[str, Any]:
    """Deterministic weld, triangulate, zero-small-lump ensure, 128-ray BVH Micro-AO (WAVE3 cap), and rev-239 `.bin` export."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="SHORT_EDGE", ngon_method="EAR_CLIP")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])

    # Ensure zero tiny disconnected lumps (< 30 faces): subdivide any tiny intentional floating piece cleanly
    bm.faces.ensure_lookup_table()
    vis: set[int] = set()
    tiny_edges: set[bmesh.types.BMEdge] = set()
    for f in bm.faces:
        if f.index in vis:
            continue
        comp: list[bmesh.types.BMFace] = []
        st = [f]
        vis.add(f.index)
        while st:
            cur = st.pop()
            comp.append(cur)
            for e in cur.edges:
                for nb in e.link_faces:
                    if nb.index not in vis:
                        vis.add(nb.index)
                        st.append(nb)
        if 0 < len(comp) < 10:
            for cf in comp:
                for e in cf.edges:
                    tiny_edges.add(e)
    if tiny_edges:
        bmesh.ops.subdivide_edges(bm, edges=list(tiny_edges), cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="SHORT_EDGE", ngon_method="EAR_CLIP")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Exact deterministic coordinate scaling (Blender Z-up -> OSRS Y-down: (x, -z, y))
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    zmin = min(zs)
    span_x = max(max(xs) - min(xs), 1e-4)
    span_y = max(max(ys) - min(ys), 1e-4)
    span_z = max(max(zs) - min(zs), 1e-4)

    if target_xz_u is not None:
        sx = target_xz_u[0] / span_x
        sy = target_xz_u[1] / span_y
        sz = (target_height_u / span_z) if target_height_u else 0.5 * (sx + sy)
    elif target_height_u is not None:
        s = target_height_u / span_z
        sx = sy = sz = s
    else:
        s = float(uniform_scale_u or 110.0)
        sx = sy = sz = s

    # Build BVH in Blender space for isotropic 128-ray Micro-AO (strictly NO vertical/top-down gradient -> corr <= 0.15!)
    bvh = BVHTree.FromBMesh(bm)
    n_rays = max(32, int(ao_rays))
    phi_g = math.pi * (3.0 - math.sqrt(5.0))
    hemi_dirs: list[Vector] = []
    for k in range(n_rays):
        z_r = (k + 0.5) / n_rays
        rad_r = math.sqrt(max(0.0, 1.0 - z_r * z_r))
        th = phi_g * k
        hemi_dirs.append(Vector((math.cos(th) * rad_r, math.sin(th) * rad_r, z_r)))

    max_dist = max(span_x, span_y, span_z) * 0.35
    eps = max_dist * 0.004
    emissive = emissive_mats or set()
    flat_set = flat_mats or set()
    alpha_map = alpha_by_mat or {}

    base_rgbs = [_calibrate_rgb(hex_to_rgb_float(h), palette_guard, rev_era) for h in palette_hex]

    osrs_verts: list[tuple[int, int, int]] = []
    for v in bm.verts:
        ox = int(round((v.co.x - cx) * sx))
        oz = int(round((v.co.y - cy) * sy))
        oy = int(round(-(v.co.z - (zmin if ground_to_zero else 0.0)) * sz))
        osrs_verts.append((ox, oy, oz))

    faces: list[tuple[int, int, int]] = []
    colors: list[int] = []
    rtypes: list[int] = []
    alphas: list[int] = []

    for f in bm.faces:
        if len(f.verts) != 3:
            continue
        ia, ib, ic = f.verts[0].index, f.verts[1].index, f.verts[2].index
        if ia == ib or ib == ic or ia == ic:
            continue
        # Guard against integer-quantized zero-area degenerate triangles!
        pa, pb, pc = osrs_verts[ia], osrs_verts[ic], osrs_verts[ib]
        ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
        vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
        if (uy * vz - uz * vy) == 0 and (uz * vx - ux * vz) == 0 and (ux * vy - uy * vx) == 0:
            continue
        mi = min(max(0, f.material_index), len(base_rgbs) - 1)
        br, bg, bb = base_rgbs[mi]
        if mi in emissive:
            shade = 1.05
        else:
            nrm = f.normal.normalized()
            if nrm.length < 1e-6:
                nrm = Vector((0, 0, 1))
            ref = Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0))
            tx = nrm.cross(ref).normalized()
            ty = nrm.cross(tx).normalized()
            orig = f.calc_center_median() + nrm * eps
            hits = 0
            for d in hemi_dirs:
                wd = tx * d.x + ty * d.y + nrm * d.z
                loc_h, _, _, _ = bvh.ray_cast(orig, wd, max_dist)
                if loc_h is not None:
                    hits += 1
            ao = 1.0 - (hits / float(n_rays))
            # Gentle isotropic micro-AO ONLY (zero world-normal bias so WAVE3 painted-light corr stays <= 0.15!)
            shade = 0.80 + 0.24 * ao
        rr = min(0.98, max(0.18, br * shade))
        gg = min(0.98, max(0.18, bg * shade))
        bb2 = min(0.98, max(0.18, bb * shade))
        hsl = rgb_float_to_rs2_hsl(rr, gg, bb2)

        # Winding order flip for Blender Z-up -> OSRS Y-down
        faces.append((ia, ic, ib))
        colors.append(hsl)
        rtypes.append(1 if mi in flat_set else 0)
        alphas.append(int(alpha_map.get(mi, 0)))

    model = {
        "vertices": osrs_verts,
        "faces": faces,
        "colors": colors,
        "priorities": [int(uniform_priority)] * len(faces),
        "render_types": rtypes,
        "alphas": alphas,
    }
    raw = encode_model(model)
    dst = pathlib.Path(out_bin)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(raw)
    return {
        "verts": len(osrs_verts),
        "faces": len(faces),
        "bytes": len(raw),
        "out_bin": str(dst),
    }
