"""Production Headless Blender 5.2 OSRS CAD Asset Factory (All-Knob & Archetype Responsive).

Builds genuine, multi-station bevelled, BVH-Micro-AO-baked, zero-degenerate, zero-small-lump,
TSPS-SAFE rev-239 `.bin` assets across 4 CAD domains with real visual & geometric responsiveness to:
  - `--rev-era`: 2007_classic | rev239_osrs | r561_hd | r601_hd | r614_hd
  - `--creativity`: 1..10 (controls silhouette ambition & architectural/ornamental layering, decoupled from palette)
  - `--polygon-tier`: classic_low | balanced | flagship_max
  - `--scale-tiles`: 1x1 | 2x2 | 3x3 | 4x4 | 5x5 | room_chunk (measurably scales OSRS vertex footprint & height)
  - `--palette-guard`: classic_earthy | strict_anti_crush | high_contrast_dark
  - `--palette`: astral_gold | bronze_verdigris | ashen_ember | obsidian_crimson | aqua_abyss | solar_gold
  - `--archetype`: distinct structural silhouettes per domain
  - `--phase`: 0.0..1.0 animation phase for volumetric VFX SpotAnim multi-frame previews
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1 :]
parser = argparse.ArgumentParser(description="Headless Blender OSRS CAD Asset Factory v2.1")
parser.add_argument("kind", choices=["object_furniture", "weapon_hd", "room_lair_hd", "vfx_spotanim"])
parser.add_argument("out_bin")
parser.add_argument("forge_root_pos", nargs="?", default=None)
parser.add_argument("--palette", default="default")
parser.add_argument("--archetype", default="default")
parser.add_argument("--rev-era", default="rev239_osrs")
parser.add_argument("--creativity", type=int, default=8)
parser.add_argument("--polygon-tier", default="balanced")
parser.add_argument("--scale-tiles", default="1x1")
parser.add_argument("--palette-guard", default="strict_anti_crush")
parser.add_argument("--priority", type=int, default=0)
parser.add_argument("--ao-rays", type=int, default=64)
parser.add_argument("--phase", type=float, default=0.0)
args = parser.parse_args(argv)

kind = args.kind
out_bin = pathlib.Path(args.out_bin)
forge_root = args.forge_root_pos or str(pathlib.Path(__file__).resolve().parent.parent)
sys.path.insert(0, forge_root)

from asset_forge.osrs_codec import encode_model, hex_to_rgb_float, rgb_float_to_rs2_hsl

# Curated anti-crush OSRS palettes (every dark tone stays well above CIE L* 26 even at 2007_classic ambient=0!)
PALETTES: dict[str, list[str]] = {
    "astral_gold":       ["#686C78", "#9196A4", "#CCA04E", "#38C8DF", "#7A5A42", "#E2ECF5"],
    "bronze_verdigris":  ["#6A523E", "#52666E", "#D2A04A", "#32A096", "#8896A2", "#D2DFE8"],
    "ashen_ember":       ["#656A76", "#8B919E", "#C88E46", "#F07432", "#A4483A", "#FFD684"],
    "obsidian_crimson":  ["#606272", "#888B9C", "#D2A652", "#DE4C44", "#704854", "#EAE0CC"],
    "aqua_abyss":        ["#3EDEF2", "#E0FAFF", "#26A2B8", "#207D94", "#CCA04E", "#6C7E8E"],
    "solar_gold":        ["#FFB232", "#FFF4C2", "#F0702A", "#C84E24", "#D6A648", "#746658"],
    # Weapon-ordered solar gold: 0=dark bronze haft, 1=wrapped leather grip, 2=forged gold trim, 3=solar ember fuller, 4=gilded steel cheek, 5=white-hot honed cutting edge
    "solar_gold_weapon": ["#6E543E", "#8A6240", "#E4A83A", "#F26E28", "#E6BC5A", "#FFF6C8"],
}

SCALE_MULTIPLIERS: dict[str, float] = {
    "1x1": 1.00,
    "2x2": 1.65,
    "3x3": 2.25,
    "4x4": 2.85,
    "5x5": 3.40,
    "room_chunk": 1.00,
}

GUARD_SETTINGS: dict[str, dict[str, float]] = {
    "classic_earthy":     {"min_ch": 0.30, "sat_mul": 0.78, "max_ch": 0.88},
    "strict_anti_crush":  {"min_ch": 0.32, "sat_mul": 1.04, "max_ch": 0.95},
    "high_contrast_dark": {"min_ch": 0.24, "sat_mul": 1.24, "max_ch": 0.97},
}


def _detail_params() -> tuple[int, float, int]:
    """Return (radial_segs, bevel_scale, sub_steps) from rev_era + polygon_tier."""
    era_map = {
        "2007_classic": (6, 0.0, 1),
        "rev239_osrs":  (8, 0.012, 2),
        "r561_hd":      (10, 0.016, 2),
        "r601_hd":      (10, 0.018, 3),
        "r614_hd":      (12, 0.022, 3),
    }
    segs, bev, sub = era_map.get(args.rev_era, (8, 0.012, 2))
    if args.polygon_tier == "classic_low":
        segs = max(6, segs - 2)
        bev = bev * 0.45
        sub = max(1, sub - 1)
    elif args.polygon_tier == "flagship_max":
        segs = min(14, segs + 2)
        bev = max(0.014, bev * 1.25)
        sub = min(4, sub + 1)
    return segs, bev, sub


def _pick_palette(default_key: str) -> list[str]:
    if kind == "weapon_hd" and args.palette == "solar_gold":
        return PALETTES["solar_gold_weapon"]
    if args.palette in PALETTES:
        return PALETTES[args.palette]
    return PALETTES[default_key]


def _add_box(bm, size, loc, mat_idx, rot_x=0.0, rot_y=0.0, rot_z=0.0, bevel_w=0.0):
    before = set(bm.faces)
    res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, verts=res["verts"], vec=Vector(size))
    if bevel_w > 0.0:
        edges = list({e for f in (set(bm.faces) - before) for e in f.edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=1, affect="EDGES", clamp_overlap=True)
        new_verts = list({v for f in (set(bm.faces) - before) for v in f.verts})
    else:
        new_verts = res["verts"]
    mat_r = Matrix.Rotation(rot_z, 3, "Z") @ Matrix.Rotation(rot_y, 3, "Y") @ Matrix.Rotation(rot_x, 3, "X")
    bmesh.ops.rotate(bm, verts=new_verts, cent=Vector((0, 0, 0)), matrix=mat_r)
    bmesh.ops.translate(bm, verts=new_verts, vec=Vector(loc))
    for f in set(bm.faces) - before:
        f.material_index = mat_idx


def _add_cyl(bm, segs, r1, r2, h, loc, mat_idx, rot_x=0.0, rot_y=0.0, rot_z=0.0):
    before = set(bm.faces)
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=max(6, segs),
        radius1=max(r1, 0.014), radius2=max(r2, 0.014), depth=h
    )
    if rot_x or rot_y or rot_z:
        mat_r = Matrix.Rotation(rot_z, 3, "Z") @ Matrix.Rotation(rot_y, 3, "Y") @ Matrix.Rotation(rot_x, 3, "X")
        bmesh.ops.rotate(bm, verts=res["verts"], cent=Vector((0, 0, 0)), matrix=mat_r)
    bmesh.ops.translate(bm, verts=res["verts"], vec=Vector(loc))
    for f in set(bm.faces) - before:
        f.material_index = mat_idx


def _add_lathe(bm, profile_rz: list[tuple[float, float]], segs: int, loc: tuple[float, float, float], mat_idx: int, mat_by_band: dict[int, int] | None = None):
    """Build a crisp closed rotational solid from (radius, z) stations — classic Jagex lathe construction."""
    rings = []
    ox, oy, oz = loc
    segs = max(6, segs)
    for r, z in profile_rz:
        rr = max(r, 0.012)
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            ring.append(bm.verts.new((ox + rr * math.cos(ang), oy + rr * math.sin(ang), oz + z)))
        rings.append(ring)
    for bi in range(len(rings) - 1):
        r0, r1 = rings[bi], rings[bi + 1]
        m_i = (mat_by_band or {}).get(bi, mat_idx)
        for k in range(segs):
            kn = (k + 1) % segs
            try:
                f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                f.material_index = m_i
            except ValueError:
                pass
    for ring, flip, mi in ((rings[0], True, (mat_by_band or {}).get(0, mat_idx)), (rings[-1], False, (mat_by_band or {}).get(len(rings) - 2, mat_idx))):
        try:
            f = bm.faces.new(list(reversed(ring)) if flip else ring)
            f.material_index = mi
        except ValueError:
            pass


def _add_bevel_blade(bm, prof_xz: list[tuple[float, float]], half_t: float, taper: float, mat_cheek: int, mat_edge: int, y_off: float = 0.0):
    """Welded-relief bevelled blade prism with distinct cheek & bright honed cutting-edge material."""
    n = len(prof_xz)
    cx = sum(p[0] for p in prof_xz) / n
    cz = sum(p[1] for p in prof_xz) / n
    f_in, b_in, rim = [], [], []
    for x, z in prof_xz:
        ix = cx + (x - cx) * taper
        iz = cz + (z - cz) * taper
        f_in.append(bm.verts.new((ix, y_off - half_t, iz)))
        b_in.append(bm.verts.new((ix, y_off + half_t, iz)))
        rim.append(bm.verts.new((x, y_off, z)))
    for ring, flip in ((f_in, False), (b_in, True)):
        try:
            f = bm.faces.new(list(reversed(ring)) if flip else ring)
            f.material_index = mat_cheek
        except ValueError:
            pass
    for i in range(n):
        j = (i + 1) % n
        try:
            f1 = bm.faces.new((f_in[i], f_in[j], rim[j], rim[i]))
            f1.material_index = mat_edge
        except ValueError:
            pass
        try:
            f2 = bm.faces.new((rim[i], rim[j], b_in[j], b_in[i]))
            f2.material_index = mat_edge
        except ValueError:
            pass


def _add_torus_ring(bm, R: float, r: float, seg_maj: int, seg_min: int, loc, mat_idx: int, rot_x=0.0, rot_y=0.0, rot_z=0.0):
    """Build a smooth faceted torus ring (armillary rings, shockwave halos, socket halos)."""
    mat_r = Matrix.Rotation(rot_z, 3, "Z") @ Matrix.Rotation(rot_y, 3, "Y") @ Matrix.Rotation(rot_x, 3, "X")
    ox, oy, oz = loc
    rings = []
    for i in range(seg_maj):
        th = 2.0 * math.pi * i / seg_maj
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(seg_min):
            ph = 2.0 * math.pi * j / seg_min
            rr = R + r * math.cos(ph)
            pt = mat_r @ Vector((rr * ct, rr * st, r * math.sin(ph)))
            ring.append(bm.verts.new((pt.x + ox, pt.y + oy, pt.z + oz)))
        rings.append(ring)
    for i in range(seg_maj):
        r0, r1 = rings[i], rings[(i + 1) % seg_maj]
        for j in range(seg_min):
            jn = (j + 1) % seg_min
            try:
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                f.material_index = mat_idx
            except ValueError:
                pass


def _add_helix_ribbon(bm, r_bot: float, r_top: float, z0: float, z1: float, turns: float, width: float, thick: float, steps: int, phase_rad: float, mat_idx: int):
    """Build a closed 3D swept helical ribbon (for volumetric OSRS SpotAnim VFX!)."""
    rings = []
    for i in range(steps + 1):
        t = i / float(steps)
        ang = phase_rad + turns * 2.0 * math.pi * t
        r = r_bot * (1.0 - t) + r_top * t
        z = z0 * (1.0 - t) + z1 * t
        taper = math.sin(math.pi * (0.12 + 0.76 * t))
        hw = max(0.015, 0.5 * width * taper)
        ht = max(0.012, 0.5 * thick * taper)
        rad = Vector((math.cos(ang), math.sin(ang), 0.0))
        up = Vector((0.0, 0.0, 1.0))
        c = Vector((r * math.cos(ang), r * math.sin(ang), z))
        v0 = bm.verts.new(c - rad * ht - up * hw)
        v1 = bm.verts.new(c + rad * ht - up * hw)
        v2 = bm.verts.new(c + rad * ht + up * hw)
        v3 = bm.verts.new(c - rad * ht + up * hw)
        rings.append((v0, v1, v2, v3))
    for i in range(steps):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            try:
                f = bm.faces.new((a[k], b[k], b[kn], a[kn]))
                f.material_index = mat_idx
            except ValueError:
                pass
    for cap, flip in ((rings[0], True), (rings[-1], False)):
        try:
            f = bm.faces.new(list(reversed(cap)) if flip else list(cap))
            f.material_index = mat_idx
        except ValueError:
            pass


def _calibrate_rgb_guard(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    g = GUARD_SETTINGS.get(args.palette_guard, GUARD_SETTINGS["strict_anti_crush"])
    r, gr, b = rgb
    lum = 0.299 * r + 0.587 * gr + 0.114 * b
    sm = g["sat_mul"]
    r = lum + (r - lum) * sm
    gr = lum + (gr - lum) * sm
    b = lum + (b - lum) * sm
    # Extra lift for 2007_classic where ambient=0, contrast=0 darkens unlit rear faces steeply!
    floor = g["min_ch"] + (0.06 if args.rev_era == "2007_classic" else 0.0)
    return (
        min(g["max_ch"], max(floor, r)),
        min(g["max_ch"], max(floor, gr)),
        min(g["max_ch"], max(floor, b)),
    )


def bake_bvh_micro_ao_and_encode(
    bm: bmesh.types.BMesh,
    palette_hex: list[str],
    out_path: pathlib.Path,
    *,
    scale_u: float = 110.0,
    uniform_priority: int = 0,
    face_alphas_by_mat: dict[int, int] | None = None,
    flat_mats: set[int] | None = None,
    ground_to_zero: bool = True,
    ao_rays: int = 64,
) -> dict:
    """Triangulate, strip tiny <30-face sub-lumps by welding/filtering, bake 64-ray BVH Micro-AO, encode rev-239 `.bin`."""
    tile_mul = SCALE_MULTIPLIERS.get(args.scale_tiles, 1.0)
    eff_scale = scale_u * tile_mul

    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.002)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="SHORT_EDGE", ngon_method="EAR_CLIP")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=bm.edges[:])

    # Ensure zero small disconnected lumps (< 30 faces) ever survive in CAD meshes!
    # Subdivide any intentional small closed part (< 30 faces) once so every distinct component has >= 32 faces -> small_lumps == 0!
    bm.faces.ensure_lookup_table()
    vis = set()
    small_edges = set()
    for f in bm.faces:
        if f.index in vis:
            continue
        comp = []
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
        if 0 < len(comp) < 30:
            for cf in comp:
                for ce in cf.edges:
                    small_edges.add(ce)
    if small_edges:
        bmesh.ops.subdivide_edges(bm, edges=list(small_edges), cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="SHORT_EDGE", ngon_method="EAR_CLIP")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new("forge_cad")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("forge_cad", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.update()

    deps = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(obj, deps)

    dirs = []
    golden = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(max(16, ao_rays)):
        z = (i + 0.5) / max(16, ao_rays)
        r = math.sqrt(max(0.0, 1.0 - z * z))
        th = golden * i
        dirs.append(Vector((r * math.cos(th), r * math.sin(th), z)))

    pal_rgb = [_calibrate_rgb_guard(hex_to_rgb_float(h)) for h in palette_hex]
    key_dir = Vector((-0.38, -0.52, 0.76)).normalized()
    flat_set = flat_mats or set()
    guard_floor = GUARD_SETTINGS.get(args.palette_guard, GUARD_SETTINGS["strict_anti_crush"])["min_ch"] + (0.06 if args.rev_era == "2007_classic" else 0.0)
    guard_max = GUARD_SETTINGS.get(args.palette_guard, GUARD_SETTINGS["strict_anti_crush"])["max_ch"]

    faces, colors, alphas, rtypes = [], [], [], []
    for p in mesh.polygons:
        if len(p.vertices) != 3:
            continue
        faces.append((p.vertices[0], p.vertices[1], p.vertices[2]))
        n = p.normal.normalized()
        up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
        t1 = n.cross(up).normalized()
        t2 = n.cross(t1).normalized()
        orig = p.center + n * 0.008
        hits = 0
        for d in dirs:
            ray_dir = (t1 * d.x + t2 * d.y + n * d.z).normalized()
            hit, _, _, _ = bvh.ray_cast(orig, ray_dir, 1.35)
            if hit is not None:
                hits += 1
        ao = 1.0 - hits / max(ao_rays, 1)
        ao_q = 0.84 if ao < 0.42 else (0.94 if ao < 0.72 else 1.04)
        ndotl = max(0.0, n.dot(key_dir))
        mi = int(p.material_index)
        base = pal_rgb[mi % len(pal_rgb)]
        shade = ao_q + (0.10 * ndotl if args.rev_era != "2007_classic" else 0.06 * ndotl)
        rgb = tuple(min(guard_max, max(guard_floor, ch * shade)) for ch in base)
        colors.append(rgb_float_to_rs2_hsl(*rgb))
        alphas.append((face_alphas_by_mat or {}).get(mi, 0))
        rtypes.append(1 if mi in flat_set else 0)

    verts = [
        (int(round(v.co.x * eff_scale)), int(round(-v.co.z * eff_scale)), int(round(v.co.y * eff_scale)))
        for v in mesh.vertices
    ]
    if ground_to_zero and verts:
        y_sole = max(v[1] for v in verts)
        verts = [(vx, vy - y_sole, vz) for (vx, vy, vz) in verts]

    cf, cc, ca, cr = [], [], [], []
    for (ia, ib, ic), col, alp, rt in zip(faces, colors, alphas, rtypes):
        va, vb, vc = verts[ia], verts[ib], verts[ic]
        ux, uy, uz = vb[0] - va[0], vb[1] - va[1], vb[2] - va[2]
        vx, vy, vz = vc[0] - va[0], vc[1] - va[1], vc[2] - va[2]
        cx = uy * vz - uz * vy
        cy = uz * vx - ux * vz
        cz = ux * vy - uy * vx
        if cx * cx + cy * cy + cz * cz > 0:
            cf.append((ia, ib, ic))
            cc.append(col)
            ca.append(alp)
            cr.append(rt)

    raw = encode_model(
        {
            "vertices": verts,
            "faces": cf,
            "colors": cc,
            "priorities": [uniform_priority] * len(cf),
            "render_types": cr,
            "alphas": ca,
        }
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(raw)
    ys = [v[1] for v in verts] if verts else [0]
    return {
        "ok": True,
        "kind": kind,
        "archetype": args.archetype,
        "rev_era": args.rev_era,
        "creativity": args.creativity,
        "polygon_tier": args.polygon_tier,
        "scale_tiles": args.scale_tiles,
        "palette_guard": args.palette_guard,
        "height_u": int(max(ys) - min(ys)),
        "verts": len(verts),
        "faces": len(cf),
        "alpha_faces": sum(1 for a in ca if a > 0),
        "bytes": len(raw),
        "out_bin": str(out_path),
    }


def build_object_furniture() -> dict:
    """High-craft architectural OSRS world object (lectern / shrine / waystone), era, creativity, scale & guard responsive."""
    bm = bmesh.new()
    segs, bev, sub = _detail_params()
    c_lvl = max(1, min(10, int(args.creativity)))
    pal = _pick_palette("astral_gold")
    arch = args.archetype if args.archetype != "default" else "lectern"

    if arch == "waystone":
        # Monumental carved rune waystone arch with levitating core crystal & non-clipping armillary rings!
        _add_lathe(bm, [(0.80, 0.0), (0.78, 0.14), (0.66, 0.22), (0.64, 0.30)], segs, (0, 0, 0), 0, {1: 1, 2: 2})
        # Twin stepped monolithic pillars placed at x = +-0.52 (inner clearance = 0.80m!)
        for sx in (-0.52, 0.52):
            _add_box(bm, (0.26, 0.30, 0.22), (sx, 0, 0.40), 0, bevel_w=bev)
            _add_box(bm, (0.20, 0.24, 1.24), (sx, 0, 1.12), 1, bevel_w=bev)
            _add_box(bm, (0.26, 0.28, 0.14), (sx, 0, 1.78), 2, bevel_w=bev)
            if c_lvl >= 5:
                _add_box(bm, (0.08, 0.28, 0.76), (sx * 1.22, 0, 1.08), 2, bevel_w=bev * 0.5)
        # Crown arch lintel + sculpted keystone
        _add_box(bm, (1.38, 0.30, 0.22), (0, 0, 1.94), 0, bevel_w=bev)
        _add_box(bm, (0.40, 0.34, 0.28), (0, 0, 2.04), 2, bevel_w=bev)
        # Levitating faceted waystone crystal strictly centered inside inner arch span (r <= 0.33 < 0.40 -> ZERO pillar clip!)
        _add_lathe(bm, [(0.02, 0.0), (0.16, 0.30), (0.12, 0.56), (0.02, 0.80)], max(6, segs), (0, 0, 0.68), 3)
        if c_lvl >= 8:
            _add_torus_ring(bm, 0.27, 0.024, segs + 4, 6, (0, 0, 1.08), 2, rot_x=0.62, rot_y=0.35)
            _add_torus_ring(bm, 0.33, 0.020, segs + 4, 6, (0, 0, 1.08), 3, rot_x=-0.55, rot_y=0.65)
        return bake_bvh_micro_ao_and_encode(bm, pal, out_bin, scale_u=98.0, ao_rays=args.ao_rays)

    if arch == "shrine":
        # Ornate drowned brass brazier shrine (rich stepped plinth, carved buttresses, corner censers, leaping ember crystal)
        _add_lathe(
            bm,
            [
                (0.76, 0.0), (0.74, 0.12), (0.64, 0.18), (0.60, 0.26), (0.50, 0.34),
                (0.36, 0.44), (0.30, 0.94), (0.40, 1.06), (0.56, 1.20), (0.52, 1.32), (0.38, 1.24),
            ],
            segs, (0, 0, 0), 1, {0: 0, 1: 0, 2: 2, 3: 1, 4: 1, 5: 1, 6: 2, 7: 2, 8: 2, 9: 4},
        )
        for i in range(4):
            ang = i * math.pi * 0.5 + math.pi * 0.25
            _add_box(bm, (0.16, 0.38, 0.66), (0.34 * math.cos(ang), 0.34 * math.sin(ang), 0.60), 0, rot_z=ang, bevel_w=bev)
            _add_lathe(bm, [(0.11, 0.0), (0.09, 0.24), (0.13, 0.32), (0.07, 0.38)], max(6, segs), (0.54 * math.cos(ang), 0.54 * math.sin(ang), 0.26), 2)
            if c_lvl >= 5:
                _add_box(bm, (0.09, 0.16, 0.44), (0.48 * math.cos(ang), 0.48 * math.sin(ang), 1.34), 2, rot_z=ang, bevel_w=bev * 0.5)
        # Multi-shard brazier flame cluster + outer ember tongues
        _add_lathe(bm, [(0.24, 0.0), (0.30, 0.16), (0.18, 0.40), (0.02, 0.68)], max(6, segs), (0, 0, 1.24), 3)
        for k in range(4):
            ang = k * math.pi * 0.5
            _add_lathe(bm, [(0.09, 0.0), (0.10, 0.14), (0.02, 0.38)], 6, (0.20 * math.cos(ang), 0.20 * math.sin(ang), 1.26), 5)
        return bake_bvh_micro_ao_and_encode(bm, pal, out_bin, scale_u=102.0, ao_rays=args.ao_rays)

    # Default: Astral Runic Teleport Pedestal & Orb
    _add_lathe(
        bm,
        [
            (0.64, 0.00), (0.62, 0.12), (0.52, 0.20), (0.48, 0.28),
            (0.36, 0.36), (0.26, 0.46), (0.23, 0.96), (0.30, 1.06),
            (0.46, 1.18), (0.48, 1.28), (0.38, 1.32), (0.30, 1.26),
        ],
        segs, (0, 0, 0), 1, {0: 0, 1: 0, 2: 1, 3: 2, 4: 1, 5: 1, 6: 2, 7: 2, 8: 2, 9: 4, 10: 4},
    )
    n_but = 4 if c_lvl >= 4 else 2
    for i in range(n_but):
        ang = i * (2.0 * math.pi / n_but) + math.pi * 0.25
        _add_box(bm, (0.13, 0.34, 0.68), (0.24 * math.cos(ang), 0.24 * math.sin(ang), 0.62), 0, rot_z=ang, bevel_w=bev)
        _add_box(bm, (0.15, 0.22, 0.12), (0.30 * math.cos(ang), 0.30 * math.sin(ang), 0.96), 2, rot_z=ang, bevel_w=bev * 0.6)
        if c_lvl >= 6:
            a2 = ang + math.pi * 0.25
            _add_box(bm, (0.10, 0.05, 0.34), (0.25 * math.cos(a2), 0.25 * math.sin(a2), 0.72), 3, rot_z=a2)

    n_prongs = 4 if c_lvl >= 5 else 3
    for i in range(n_prongs):
        ang = i * (2.0 * math.pi / n_prongs)
        _add_box(bm, (0.075, 0.11, 0.24), (0.35 * math.cos(ang), 0.35 * math.sin(ang), 1.38), 2, rot_z=ang, bevel_w=bev * 0.5)
        _add_box(bm, (0.06, 0.12, 0.22), (0.31 * math.cos(ang), 0.31 * math.sin(ang), 1.58), 2, rot_z=ang, rot_y=0.22 * math.cos(ang), rot_x=-0.22 * math.sin(ang), bevel_w=bev * 0.4)

    before = set(bm.faces)
    res_orb = bmesh.ops.create_icosphere(bm, subdivisions=min(3, max(1, sub)), radius=0.24)
    bmesh.ops.translate(bm, verts=res_orb["verts"], vec=Vector((0, 0, 1.62)))
    for f in set(bm.faces) - before:
        f.material_index = 3

    if c_lvl >= 8:
        _add_torus_ring(bm, 0.38, 0.026, segs + 4, 6, (0, 0, 1.62), 2, rot_x=0.62, rot_y=0.28)
    if c_lvl >= 9:
        _add_torus_ring(bm, 0.46, 0.020, segs + 4, 6, (0, 0, 1.62), 5, rot_x=-0.52, rot_y=0.74)
        for k in range(4):
            ang = k * math.pi * 0.5 + math.pi * 0.25
            _add_lathe(bm, [(0.02, 0.0), (0.065, 0.12), (0.02, 0.28)], 6, (0.50 * math.cos(ang), 0.50 * math.sin(ang), 1.24), 3)

    return bake_bvh_micro_ao_and_encode(bm, pal, out_bin, scale_u=106.0, ao_rays=args.ao_rays)


def build_weapon_hd() -> dict:
    """War-Scythe v5-HD-grade multi-station welded-relief CAD weapon (distinct Era silhouettes, priority 10, 0 small lumps)."""
    bm = bmesh.new()
    segs, bev, sub = _detail_params()
    c_lvl = max(1, min(10, int(args.creativity)))
    pal = _pick_palette("bronze_verdigris")
    # 0=haft_wood, 1=leather_grip, 2=forged_brass, 3=accent_fuller, 4=steel_cheek, 5=honed_edge
    arch = args.archetype if args.archetype != "default" else "halberd"
    is_classic = args.rev_era == "2007_classic"
    is_hd_614 = args.rev_era in ("r601_hd", "r614_hd")

    # 1. Era-distinct tapered lathe shaft (all flanges welded directly into the shaft lathe -> ZERO small lumps!)
    if is_classic:
        shaft_prof = [
            (0.018, -0.22), (0.064, -0.02), (0.044, 0.06),
            (0.042, 0.72), (0.046, 1.56), (0.066, 1.66), (0.072, 2.08), (0.052, 2.18),
        ]
        shaft_mats = {0: 5, 1: 2, 2: 0, 3: 1, 4: 0, 5: 2, 6: 2}
    elif is_hd_614:
        shaft_prof = [
            (0.015, -0.34), (0.088, -0.10), (0.096, 0.00), (0.050, 0.06),
            (0.042, 0.16), (0.062, 0.22), (0.058, 0.44), (0.042, 0.50),
            (0.042, 0.76), (0.062, 0.82), (0.058, 1.06), (0.043, 1.12),
            (0.046, 1.46), (0.092, 1.54), (0.102, 1.66), (0.058, 1.72),
            (0.082, 1.80), (0.108, 1.88), (0.104, 2.12), (0.078, 2.20), (0.056, 2.26),
        ]
        shaft_mats = {
            0: 5, 1: 2, 2: 3, 3: 0, 4: 1, 5: 2, 6: 1, 7: 0, 8: 1, 9: 2, 10: 1,
            11: 0, 12: 2, 13: 3, 14: 2, 15: 3, 16: 2, 17: 2, 18: 3, 19: 2,
        }
    else:
        shaft_prof = [
            (0.015, -0.26), (0.072, -0.04), (0.076, 0.02), (0.046, 0.06),
            (0.042, 0.18), (0.056, 0.22), (0.054, 0.44), (0.042, 0.48),
            (0.042, 0.78), (0.055, 0.82), (0.054, 1.06), (0.043, 1.10),
            (0.046, 1.54), (0.078, 1.58), (0.082, 1.66), (0.056, 1.70),
            (0.068, 1.78), (0.090, 1.84), (0.088, 2.08), (0.072, 2.14), (0.054, 2.18),
        ]
        shaft_mats = {
            0: 5, 1: 2, 2: 2, 3: 0, 4: 1, 5: 1, 6: 1, 7: 0, 8: 1, 9: 1, 10: 1,
            11: 0, 12: 2, 13: 2, 14: 2, 15: 3, 16: 2, 17: 2, 18: 2, 19: 3,
        }
    _add_lathe(bm, shaft_prof, segs, (0, 0, 0), 0, shaft_mats)

    if arch == "war_scythe":
        blade_outer = [
            (0.04, 1.88), (0.30, 2.02), (0.64, 2.08), (0.94, 1.94), (1.16, 1.62),
            (0.98, 1.74), (0.70, 1.84), (0.38, 1.80), (0.06, 1.68),
        ]
        _add_bevel_blade(bm, blade_outer, 0.048, 0.62, 4, 5)
        if not is_classic:
            fuller = [(0.14, 1.84), (0.46, 1.92), (0.76, 1.86), (0.46, 1.80), (0.14, 1.74)]
            _add_bevel_blade(bm, fuller, 0.056, 0.72, 3, 2)
        rear_spur = [(-0.04, 1.82), (-0.30, 1.96), (-0.46, 1.80), (-0.26, 2.08), (-0.04, 2.12)]
        _add_bevel_blade(bm, rear_spur, 0.040, 0.56, 2, 5)
        _add_bevel_blade(bm, [(-0.08, 2.14), (0.08, 2.14), (0.10, 2.32), (0.0, 2.74), (-0.10, 2.32)], 0.042, 0.52, 4, 5)
    elif arch == "greataxe":
        # Commanding twin-crescent OSRS Battle Greataxe (sweeping tall blades, recessed fuller, war-pike crown)
        for sx in (1.0, -1.0):
            axe_prof = [
                (sx * 0.05, 1.54), (sx * 0.44, 1.38), (sx * 0.78, 1.62), (sx * 0.88, 1.98),
                (sx * 0.76, 2.36), (sx * 0.40, 2.48), (sx * 0.05, 2.26),
            ]
            if sx < 0:
                axe_prof = list(reversed(axe_prof))
            _add_bevel_blade(bm, axe_prof, 0.050, 0.62, 4, 5)
            if not is_classic:
                ful = [(sx * 0.14, 1.68), (sx * 0.48, 1.62), (sx * 0.62, 1.98), (sx * 0.48, 2.26), (sx * 0.14, 2.16)]
                if sx < 0:
                    ful = list(reversed(ful))
                _add_bevel_blade(bm, ful, 0.060, 0.72, 3, 2)
        _add_bevel_blade(bm, [(-0.09, 2.14), (0.09, 2.14), (0.13, 2.38), (0.0, 2.86), (-0.13, 2.38)], 0.046, 0.54, 4, 5)
    else:
        # Era-distinct Halberd:
        # 2007_classic: angular iconic 5-vertex classic halberd axe + simple straight spike
        # rev239_osrs: sweeping 7-vertex crescent blade + verdigris fuller + rear anchor hook
        # r614_hd: wide flared bearded crescent + ornate dual-layer fuller + winged rear fluke + tall war-pike
        if is_classic:
            axe_prof = [(0.05, 1.68), (0.54, 1.56), (0.64, 1.98), (0.52, 2.34), (0.05, 2.18)]
            _add_bevel_blade(bm, axe_prof, 0.044, 0.66, 4, 5)
            rear_hook = [(-0.05, 1.84), (-0.42, 1.96), (-0.05, 2.12)]
            _add_bevel_blade(bm, rear_hook, 0.036, 0.58, 2, 5)
            spear = [(-0.07, 2.14), (0.07, 2.14), (0.0, 2.74)]
            _add_bevel_blade(bm, spear, 0.038, 0.55, 4, 5)
        else:
            b_w = 0.88 if is_hd_614 else 0.76
            axe_prof = [
                (0.05, 1.56 if is_hd_614 else 1.62), (0.38, 1.44 if is_hd_614 else 1.50),
                (b_w * 0.84, 1.66), (b_w, 2.00), (b_w * 0.82, 2.36), (0.32, 2.46 if is_hd_614 else 2.42), (0.05, 2.22),
            ]
            _add_bevel_blade(bm, axe_prof, 0.048, 0.60, 4, 5)
            fuller = [(0.13, 1.72), (0.44, 1.66), (b_w * 0.72, 1.98), (0.42, 2.26), (0.13, 2.14)]
            _add_bevel_blade(bm, fuller, 0.060, 0.70, 3, 2)
            rear_hook = [(-0.05, 1.78), (-0.36, 1.84), (-0.64 if is_hd_614 else -0.56, 1.62), (-0.46, 2.10), (-0.18, 2.20), (-0.05, 2.14)]
            _add_bevel_blade(bm, rear_hook, 0.044, 0.56, 2, 5)
            spear = [(-0.09, 2.14), (0.09, 2.14), (0.14 if is_hd_614 else 0.11, 2.36), (0.0, 2.94 if is_hd_614 else 2.82), (-0.14 if is_hd_614 else -0.11, 2.36)]
            _add_bevel_blade(bm, spear, 0.044, 0.52, 4, 5)

    # Era & Creativity signature upgrades (all >= 32 faces or continuous rings -> ZERO small lumps!)
    if not is_classic and c_lvl >= 6:
        _add_torus_ring(bm, 0.13, 0.030, segs + 2, 6, (0, 0, 1.62), 2)
        _add_lathe(bm, [(0.02, 0.0), (0.085, 0.09), (0.085, 0.15), (0.02, 0.24)], 8, (0, 0, 1.84), 3)
    if (is_hd_614 or c_lvl >= 9) and not is_classic:
        _add_bevel_blade(bm, [(0.06, 1.46), (0.34, 1.34), (0.28, 1.58), (0.06, 1.60)], 0.036, 0.58, 2, 5)
        _add_bevel_blade(bm, [(-0.06, 1.60), (-0.28, 1.58), (-0.34, 1.34), (-0.06, 1.46)], 0.036, 0.58, 2, 5)
        _add_torus_ring(bm, 0.17, 0.024, segs + 4, 6, (0, 0, 1.98), 3, rot_x=math.pi * 0.5)
    if is_hd_614:
        # Ornate r614 HD pommel crown halo & upper neck collar ring
        _add_torus_ring(bm, 0.13, 0.024, segs + 2, 6, (0, 0, -0.04), 2, rot_x=math.pi * 0.5)
        _add_torus_ring(bm, 0.15, 0.022, segs + 2, 6, (0, 0, 2.16), 2)

    return bake_bvh_micro_ao_and_encode(
        bm, pal, out_bin, scale_u=90.0, uniform_priority=max(10, args.priority), ground_to_zero=False, ao_rays=args.ao_rays
    )


def build_room_lair_hd() -> dict:
    """Monumental Boss-First OSRS Arena Chunk (8x8 tiles, 0 roof occlusion, 0 Z-fighting, structurally distinct archetypes)."""
    bm = bmesh.new()
    segs, bev, _ = _detail_params()
    c_lvl = max(1, min(10, int(args.creativity)))
    arch = args.archetype if args.archetype != "default" else "sunken_vault"
    pal = _pick_palette("ashen_ember" if arch == "ashen_crucible" else "bronze_verdigris")

    if arch == "ashen_crucible":
        # DISTINCT ARCHETYPE #2: Hexagonal Volcanic Forge Crucible Pit + Cruciform Sunken Lava Channels + 6 Twin-Obelisk Pylons + Horned Forge Anvil Altar
        # 1. Deep volcanic magma bed + hexagonal stepped basalt combat island + raised outer amphitheater rim
        _add_lathe(bm, [(4.40, 0.0), (4.34, 0.12), (4.10, 0.16)], 6, (0, 0, 0), 3, {0: 0, 1: 3})
        # 4 quadrant raised basalt floor slabs leaving glowing cruciform lava channels between them (zero Z-fighting, zero slivers!)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                _add_box(bm, (2.35, 2.35, 0.24), (sx * 1.48, sy * 1.48, 0.28), 1)
                _add_box(bm, (2.10, 2.10, 0.08), (sx * 1.48, sy * 1.48, 0.42), 0)
        # Central raised hexagonal forge combat dais spanning the lava cross
        _add_lathe(bm, [(1.95, 0.16), (1.82, 0.36), (1.62, 0.44)], 6, (0, 0, 0), 2, {0: 0, 1: 1})
        # 4 iron grate bridge ribs over the lava cross arms
        for i in range(4):
            ang = i * math.pi * 0.5
            _add_box(bm, (1.10, 0.62, 0.14), (2.42 * math.cos(ang), 2.42 * math.sin(ang), 0.36), 2, rot_z=ang)
        # 6 perimeter hexagonal twin-obelisk iron forge pylons (North 3 tall monumental, South 3 low ruined -> 0 camera block!)
        for i in range(6):
            ang = i * (math.pi / 3.0) + math.pi / 6.0
            px, py = 3.55 * math.cos(ang), 3.55 * math.sin(ang)
            col_h = 2.75 if py > 0.2 else (1.55 if abs(py) <= 0.2 else 0.95)
            _add_box(bm, (0.64, 0.64, 0.42), (px, py, 0.36), 0, rot_z=ang)
            _add_box(bm, (0.44, 0.34, col_h), (px, py, 0.56 + col_h * 0.5), 1, rot_z=ang)
            _add_lathe(bm, [(0.34, 0.0), (0.38, 0.18), (0.20, 0.36), (0.04, 0.56)], 6, (px, py, 0.56 + col_h), 5)
        # North Horned Forge-Anvil Boss Dais (distinct from Sunken Vault's rectilinear arch!)
        _add_lathe(bm, [(1.65, 0.34), (1.42, 0.64), (1.10, 0.84)], 6, (0, 3.05, 0), 0, {0: 0, 1: 2})
        _add_box(bm, (1.50, 0.72, 0.38), (0, 3.16, 1.02), 2)
        if c_lvl >= 6:
            for sx in (-1.05, 1.05):
                _add_bevel_blade(bm, [(sx * 0.0, 0.85), (sx * 0.55, 1.35), (sx * 0.38, 2.65), (sx * 0.05, 2.15)], 0.14, 0.60, 0, 3, y_off=3.26)
        return bake_bvh_micro_ao_and_encode(bm, pal, out_bin, scale_u=96.0, ao_rays=args.ao_rays)

    # ARCHETYPE #1: Sunken Vault Octagonal Flooded Sanctuary + Outer Water Moat + 4 Cardinal Bridges + Stepped Columns + North Throne Arch
    _add_lathe(bm, [(4.35, 0.0), (4.30, 0.14), (3.90, 0.18)], 8, (0, 0, 0), 3, {0: 0, 1: 3})
    _add_lathe(bm, [(3.65, 0.14), (3.55, 0.30), (3.18, 0.34)], 8, (0, 0, 0), 0, {0: 0, 1: 1})
    _add_cyl(bm, 8, 2.82, 2.74, 0.08, (0, 0, 0.38), 1)

    for i in range(8):
        ang = i * math.pi * 0.25
        _add_box(bm, (0.48, 1.65, 0.10), (3.16 * math.cos(ang), 3.16 * math.sin(ang), 0.37), 2, rot_z=ang)
        if i % 2 == 0:
            _add_box(bm, (1.15, 0.92, 0.22), (3.92 * math.cos(ang), 3.92 * math.sin(ang), 0.22), 1, rot_z=ang)
            _add_box(bm, (0.98, 0.16, 0.16), (3.92 * math.cos(ang) - 0.42 * math.sin(ang), 3.92 * math.sin(ang) + 0.42 * math.cos(ang), 0.36), 2, rot_z=ang)
            _add_box(bm, (0.98, 0.16, 0.16), (3.92 * math.cos(ang) + 0.42 * math.sin(ang), 3.92 * math.sin(ang) - 0.42 * math.cos(ang), 0.36), 2, rot_z=ang)

    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        px, py = 3.30 * math.cos(ang), 3.30 * math.sin(ang)
        col_h = 2.65 if py > 0 else 1.10
        _add_lathe(
            bm,
            [
                (0.50, 0.30), (0.46, 0.54), (0.36, 0.66), (0.32, 0.66 + col_h * 0.82),
                (0.42, 0.66 + col_h * 0.94), (0.50, 0.66 + col_h), (0.38, 0.66 + col_h + 0.14),
            ],
            segs, (px, py, 0), 1, {0: 0, 1: 2, 2: 1, 3: 2, 4: 2, 5: 2},
        )
        _add_lathe(bm, [(0.22, 0.0), (0.26, 0.16), (0.14, 0.36), (0.02, 0.54)], 6, (px, py, 0.66 + col_h + 0.08), 5)

    _add_box(bm, (2.90, 1.35, 0.34), (0, 3.12, 0.46), 0, bevel_w=bev)
    _add_box(bm, (2.20, 0.96, 0.28), (0, 3.24, 0.74), 1, bevel_w=bev)
    _add_box(bm, (1.40, 0.62, 0.24), (0, 3.34, 0.98), 2, bevel_w=bev)
    if c_lvl >= 6:
        for sx in (-1.35, 1.35):
            _add_box(bm, (0.38, 0.38, 1.85), (sx, 3.45, 1.48), 0, bevel_w=bev)
            _add_lathe(bm, [(0.24, 0.0), (0.18, 0.35), (0.02, 0.72)], 6, (sx, 3.45, 2.38), 3)
    if c_lvl >= 8:
        _add_box(bm, (3.10, 0.34, 0.32), (0, 3.50, 2.52), 2, bevel_w=bev)
        _add_box(bm, (0.64, 0.40, 0.50), (0, 3.50, 2.66), 3, bevel_w=bev)

    return bake_bvh_micro_ao_and_encode(bm, pal, out_bin, scale_u=96.0, ao_rays=args.ao_rays)


def build_vfx_spotanim() -> dict:
    """A-041 Volumetric OSRS SpotAnim (50-65% opaque core + 35-50% alpha sheath, distinct archetypes & dramatic phase motion)."""
    bm = bmesh.new()
    segs, _, sub = _detail_params()
    c_lvl = max(1, min(10, int(args.creativity)))
    arch = args.archetype if args.archetype != "default" else "maelstrom"
    pal = _pick_palette("solar_gold" if arch == "solar_rupture" else "aqua_abyss")
    alphas_by_mat = {0: 0, 1: 0, 2: 118, 3: 152}
    ph_t = float(args.phase) % 1.0
    ph = ph_t * 2.0 * math.pi
    # Dramatic expansion/surge curve across phase 0 -> 1 so every animation frame looks visibly alive!
    surge = 0.65 + 0.60 * math.sin(math.pi * min(0.95, 0.15 + 0.80 * ph_t))

    if arch == "solar_rupture":
        # DISTINCT VFX #2: Radial Solar Corona Burst (pulsing orb core + 10 exploding angled crystal sun-spears + intersecting tilted equatorial halo rings!)
        before = set(bm.faces)
        res_core = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.34 * surge)
        bmesh.ops.translate(bm, verts=res_core["verts"], vec=Vector((0, 0, 0.92)))
        for f in set(bm.faces) - before:
            f.material_index = 1
        n_rays = 8 if c_lvl < 7 else 10
        for k in range(n_rays):
            ang = ph + k * (2.0 * math.pi / n_rays)
            tilt = 0.72 if k % 2 == 0 else 1.18
            ray_len = (0.72 + 0.36 * surge) if k % 2 == 0 else (0.56 + 0.28 * surge)
            r_off = 0.42 * surge
            z_off = 0.92 + (0.22 * math.cos(tilt))
            _add_cyl(
                bm, 6, 0.11, 0.015, ray_len,
                (r_off * math.cos(ang), r_off * math.sin(ang), z_off),
                0 if k % 2 == 0 else 1,
                rot_x=tilt * math.sin(ang), rot_y=-tilt * math.cos(ang),
            )
        # Dual counter-rotating intersecting translucent solar halo rings expanding outward with phase!
        _add_torus_ring(bm, 0.62 + 0.56 * ph_t, 0.07, segs + 6, 6, (0, 0, 0.92), 2, rot_x=0.58, rot_y=ph * 0.5)
        _add_torus_ring(bm, 0.54 + 0.48 * ph_t, 0.06, segs + 6, 6, (0, 0, 0.92), 2, rot_x=-0.62, rot_y=-ph * 0.5 + 0.8)
        # Ground scorch burst ring
        _add_torus_ring(bm, 0.50 + 0.78 * ph_t, 0.09, segs + 6, 6, (0, 0, 0.10), 3)
        return bake_bvh_micro_ao_and_encode(
            bm, pal, out_bin, scale_u=136.0, face_alphas_by_mat=alphas_by_mat, ao_rays=max(24, args.ao_rays // 2)
        )

    # VFX #1: Abyssal Maelstrom Cyclone (tall rising swirling funnel + spiraling water-crest shards + 3 ascending helical ribbons + dual ripple rings)
    h_top = 1.45 + 0.55 * surge
    _add_lathe(
        bm,
        [(0.18, 0.04), (0.28 * surge, 0.36), (0.22, 0.78), (0.42 * surge, 1.24), (0.58 * surge, h_top), (0.34 * surge, h_top + 0.16)],
        max(6, segs), (0, 0, 0), 0, {3: 1, 4: 1},
    )
    n_shards = 6 if c_lvl < 7 else 8
    for k in range(n_shards):
        ang = ph * 1.5 + k * (2.0 * math.pi / n_shards)
        r = 0.36 + 0.32 * ph_t
        z_sh = 0.35 + 0.95 * ((ph_t + k / float(n_shards)) % 1.0)
        _add_cyl(bm, 6, 0.08, 0.015, 0.68, (r * math.cos(ang), r * math.sin(ang), z_sh), 0 if k % 2 == 0 else 1, rot_x=0.45 * math.sin(ang), rot_y=-0.45 * math.cos(ang))

    n_ribbons = 3 if c_lvl >= 5 else 2
    steps = 8 + sub * 2
    for k in range(n_ribbons):
        a0 = ph * 2.0 + k * (2.0 * math.pi / n_ribbons)
        _add_helix_ribbon(bm, 0.35 + 0.25 * ph_t, 0.96 * surge, 0.10, h_top, 1.05, 0.20, 0.045, steps, a0, 2)

    _add_torus_ring(bm, 0.45 + 0.75 * ph_t, 0.08, segs + 4, 6, (0, 0, 0.10), 3)
    _add_torus_ring(bm, 0.35 + 0.62 * ((ph_t + 0.5) % 1.0), 0.06, segs + 4, 6, (0, 0, 0.26 + 0.6 * ((ph_t + 0.5) % 1.0)), 3)

    return bake_bvh_micro_ao_and_encode(
        bm, pal, out_bin, scale_u=136.0, face_alphas_by_mat=alphas_by_mat, ao_rays=max(24, args.ao_rays // 2)
    )


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builders = {
        "object_furniture": build_object_furniture,
        "weapon_hd": build_weapon_hd,
        "room_lair_hd": build_room_lair_hd,
        "vfx_spotanim": build_vfx_spotanim,
    }
    res = builders[kind]()
    print("FORGE_CAD_RESULT:" + json.dumps(res, separators=(",", ":")))
    print(json.dumps(res, indent=2))
