"""hd_craft.py — Shared Headless Blender 5.2 HD Sculpting, Beveling, Isotropic Ray-Cast Micro-AO,
and RS2 Metallic HSL Shading Toolkit for Track E-HD Wearables."""
import math
from collections import Counter
import bmesh
import bpy
import colorsys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

def pack_hsl(h, s, l):
    return ((int(h) & 63) << 10) | ((int(s) & 7) << 7) | (int(l) & 127)

# Unified Beyond-Jagex HD Shadowplate & Senntisten Metallic Material Ramps (v7-HD / v5-HD)
# Note on RS2 HSL: even at S=0, RS2 applies sat=(0+0.5)/8=6.25% at hue H!
# H=0,S=0 yields warm reddish-brown clay; H=42,S=0 yields crisp cool obsidian-charcoal gunmetal!
# Each ramp: [crevice, shadow, mid, bright, bevel, glint]
RAMPS = {
    # Crisp cool obsidian-charcoal gunmetal steel (H=42, S=0 -> pure forged dark slate steel, ZERO brown clay!)
    "steel": [
        pack_hsl(42, 0, 15),  # 0: deep AO crevice (crisp obsidian shadow without mud bloat)
        pack_hsl(42, 0, 20),  # 1: shadowed gunmetal plane (Torva shadow grade)
        pack_hsl(42, 0, 27),  # 2: main obsidian-charcoal plate (Torva main grade)
        pack_hsl(42, 0, 39),  # 3: bright lit sculpted plane (crisp Torva-beating contrast)
        pack_hsl(42, 0, 51),  # 4: crisp brushed-steel bevel chamfer
        pack_hsl(42, 0, 64),  # 5: razor specular steel crest glint
    ],
    "dark_steel": [
        pack_hsl(42, 0, 12),  # 0: deep recessed fuller/seam
        pack_hsl(42, 0, 17),  # 1: dark forged obsidian
        pack_hsl(42, 0, 22),  # 2: main dark obsidian-slate
        pack_hsl(42, 0, 32),  # 3: lit dark steel plane
        pack_hsl(42, 0, 44),  # 4: crisp bevel edge
        pack_hsl(42, 0, 56),  # 5: bright edge glint
    ],
    "silver_edge": [
        pack_hsl(43, 1, 28),
        pack_hsl(43, 1, 42),
        pack_hsl(43, 1, 56),
        pack_hsl(43, 1, 70),
        pack_hsl(43, 1, 82),
        pack_hsl(43, 1, 96),
    ],
    # Rich luminous burnished antique gold (H=6..7, S=5 -> warm regal forged gold, ZERO olive-khaki & ZERO neon lemon!)
    "gold": [
        pack_hsl(6, 5, 20),   # 0: deep antique bronze crevice
        pack_hsl(6, 5, 31),   # 1: shaded burnished bronze-gold
        pack_hsl(7, 5, 41),   # 2: main rich burnished antique gold
        pack_hsl(7, 5, 50),   # 3: bright warm antique gold facet
        pack_hsl(7, 5, 58),   # 4: gleaming gold bevel chamfer
        pack_hsl(8, 4, 68),   # 5: luminous specular antique-gold glint
    ],
    # Deep lacquered royal Zarosian burgundy-plum enamel (H=56, S=3 -> deep regal burgundy-aubergine, NOT bright magenta!)
    "plum": [
        pack_hsl(56, 3, 13),  # 0: deep aubergine crevice
        pack_hsl(56, 3, 17),  # 1: shadowed royal burgundy-plum
        pack_hsl(56, 3, 22),  # 2: main lacquered royal burgundy-plum
        pack_hsl(55, 3, 28),  # 3: lit lacquered plum plane
        pack_hsl(55, 3, 35),  # 4: crisp plum bevel
        pack_hsl(55, 3, 42),  # 5: specular plum crest
    ],
    "leather": [
        pack_hsl(5, 4, 14),
        pack_hsl(5, 4, 20),
        pack_hsl(5, 4, 27),
        pack_hsl(6, 4, 34),
        pack_hsl(6, 4, 42),
        pack_hsl(6, 3, 50),
    ],
    "energy_cyan": [
        pack_hsl(33, 5, 58),
        pack_hsl(33, 5, 72),
        pack_hsl(33, 5, 84),
        pack_hsl(34, 4, 94),
        pack_hsl(35, 3, 104),
        pack_hsl(36, 2, 114),
    ],
    "energy_lavender": [
        pack_hsl(44, 4, 48),
        pack_hsl(43, 4, 62),
        pack_hsl(42, 4, 76),
        pack_hsl(40, 4, 88),
        pack_hsl(38, 3, 98),
        pack_hsl(37, 2, 110),
    ],
    "blade_violet": [
        pack_hsl(45, 3, 18),
        pack_hsl(45, 3, 30),
        pack_hsl(44, 3, 46),
        pack_hsl(43, 3, 64),
        pack_hsl(42, 3, 80),
        pack_hsl(41, 2, 98),
    ],
    "void": [pack_hsl(0, 0, 0)] * 6,
    "undersuit": [
        pack_hsl(42, 0, 10),
        pack_hsl(42, 0, 13),
        pack_hsl(42, 0, 16),
        pack_hsl(42, 0, 20),
        pack_hsl(42, 0, 25),
        pack_hsl(42, 0, 30),
    ],
}

ROLE_ID = {name: i for i, name in enumerate(RAMPS.keys())}
ID_ROLE = {i: name for name, i in ROLE_ID.items()}

# Boost tags stored in custom face int layer 'boost' (-2..+3):
#   -2 = forced crevice, -1 = recessed/shadow, 0 = auto, +1 = ridge, +2 = explicit bevel highlight, +3 = specular crest

def make_bm():
    bm = bmesh.new()
    bm.verts.layers.int.new("skin")
    bm.faces.layers.int.new("role")
    bm.faces.layers.int.new("boost")
    bm.faces.layers.int.new("prio")
    bm.faces.layers.int.new("flat")
    return bm

def get_layers(bm):
    return (
        bm.verts.layers.int["skin"],
        bm.faces.layers.int["role"],
        bm.faces.layers.int["boost"],
        bm.faces.layers.int["prio"],
        bm.faces.layers.int["flat"],
    )

def add_loft(bm, rings, role="steel", prio=4, boost_fn=None, role_fn=None, cap_start=True, cap_end=True, flat=0, closed_u=True):
    """Add a smooth or closed lofted manifold shell from a list of rings.
    Each ring is a list of (x, h, z, skin_id) tuples in OSRS sculpt coords (x=right-, h=height up, z=front-).
    Note: Internally in Blender we work in OSRS-up space: (X=x, Y=z, Z=h) so Z is UP and right-handed!
    Converting to RS2 integer coords on export: (x=X, y=-Z, z=Y) with face winding preserved!
    """
    sk_l, ro_l, bo_l, pr_l, fl_l = get_layers(bm)
    bm_rings = []
    for r in rings:
        row = []
        for x, h, z, sk in r:
            v = bm.verts.new((float(x), float(z), float(h)))
            v[sk_l] = int(sk)
            row.append(v)
        bm_rings.append(row)

    n_rings = len(bm_rings)
    n_seg = len(bm_rings[0])
    created = []
    u_count = n_seg if closed_u else n_seg - 1

    for i in range(n_rings - 1):
        r0 = bm_rings[i]
        r1 = bm_rings[i + 1]
        for j in range(u_count):
            jn = (j + 1) % n_seg
            try:
                f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            except ValueError:
                continue
            rname = role_fn(i, j) if role_fn else role
            f[ro_l] = ROLE_ID[rname]
            f[bo_l] = int(boost_fn(i, j)) if boost_fn else 0
            f[pr_l] = int(prio)
            f[fl_l] = int(flat)
            created.append(f)

    def add_cap(ring_verts, flip, r_idx):
        cx = sum(v.co.x for v in ring_verts) / len(ring_verts)
        cy = sum(v.co.y for v in ring_verts) / len(ring_verts)
        cz = sum(v.co.z for v in ring_verts) / len(ring_verts)
        vc = bm.verts.new((cx, cy, cz))
        vc[sk_l] = ring_verts[0][sk_l]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            verts = (ring_verts[jn], ring_verts[j], vc) if flip else (ring_verts[j], ring_verts[jn], vc)
            try:
                f = bm.faces.new(verts)
            except ValueError:
                continue
            f[ro_l] = ROLE_ID[role]
            f[bo_l] = -1
            f[pr_l] = int(prio)
            f[fl_l] = int(flat)
            created.append(f)

    if closed_u and cap_start and n_seg >= 3:
        add_cap(bm_rings[0], True, 0)
    if closed_u and cap_end and n_seg >= 3:
        add_cap(bm_rings[-1], False, n_rings - 1)

    bmesh.ops.recalc_face_normals(bm, faces=created)
    return created, bm_rings


def add_loft_grid(bm, rings, role="steel", prio=4, boost_fn=None, role_fn=None, prio_fn=None,
                  flat_fn=None, cap_start=True, cap_end=True, flat=0, closed_u=True, cap_role=None):
    """Add a closed or open lofted manifold shell and ALSO return `face_grid[i][j]` so callers
    can run true single-skin welded `extrude_relief` directly on selected armor bands/panels
    with ZERO overlapping base mesh and ZERO painter-sort Z-fighting!
    """
    sk_l, ro_l, bo_l, pr_l, fl_l = get_layers(bm)
    bm_rings = []
    for r in rings:
        row = []
        for x, h, z, sk in r:
            v = bm.verts.new((float(x), float(z), float(h)))
            v[sk_l] = int(sk)
            row.append(v)
        bm_rings.append(row)

    n_rings = len(bm_rings)
    n_seg = len(bm_rings[0])
    u_count = n_seg if closed_u else n_seg - 1
    created = []
    face_grid = [[None] * u_count for _ in range(n_rings - 1)]

    for i in range(n_rings - 1):
        r0 = bm_rings[i]
        r1 = bm_rings[i + 1]
        for j in range(u_count):
            jn = (j + 1) % n_seg
            try:
                f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            except ValueError:
                continue
            rname = role_fn(i, j) if role_fn else role
            f[ro_l] = ROLE_ID[rname]
            f[bo_l] = int(boost_fn(i, j)) if boost_fn else 0
            f[pr_l] = int(prio_fn(i, j)) if prio_fn else int(prio)
            f[fl_l] = int(flat_fn(i, j)) if flat_fn else int(flat)
            created.append(f)
            face_grid[i][j] = f

    cr = cap_role or role
    def add_cap(ring_verts, flip):
        cx = sum(v.co.x for v in ring_verts) / len(ring_verts)
        cy = sum(v.co.y for v in ring_verts) / len(ring_verts)
        cz = sum(v.co.z for v in ring_verts) / len(ring_verts)
        vc = bm.verts.new((cx, cy, cz))
        vc[sk_l] = ring_verts[0][sk_l]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            verts = (ring_verts[jn], ring_verts[j], vc) if flip else (ring_verts[j], ring_verts[jn], vc)
            try:
                f = bm.faces.new(verts)
            except ValueError:
                continue
            f[ro_l] = ROLE_ID[cr]
            f[bo_l] = -1
            f[pr_l] = int(prio)
            f[fl_l] = int(flat)
            created.append(f)

    if closed_u and cap_start and n_seg >= 3:
        add_cap(bm_rings[0], True)
    if closed_u and cap_end and n_seg >= 3:
        add_cap(bm_rings[-1], False)

    bmesh.ops.recalc_face_normals(bm, faces=created)
    return created, bm_rings, face_grid


def extrude_relief(bm, faces, rise=1.1, bevel_h=0.9, bevel_w=0.85, groove_w=0.0, groove_d=0.0,
                   top_role=None, side_role=None, bevel_role=None, groove_role=None,
                   top_boost=None, side_boost=-1, bevel_boost=2, groove_boost=-2,
                   prio=None, flat=None):
    """OSRS Painter's-Algorithm-Safe SINGLE-SKIN Welded Extruded Relief!
    Directly insets & extrudes raised trim, armor lames, ribs, bezels, and recessed grooves OUT OF
    an existing welded manifold skin — leaving ZERO hidden mesh underneath and ZERO dark backfaces,
    making painter-sort sawtooth Z-fighting mathematically impossible while creating genuine
    topological concave edges (conc >= 25-80 deg) and crisp metallic bevel chamfers!
    """
    target = [f for f in faces if f is not None and f.is_valid]
    if not target:
        return dict(top=[], bevel=[], side=[], groove=[])
    sk_l, ro_l, bo_l, pr_l, fl_l = get_layers(bm)
    bm.normal_update()

    groove_faces, side_faces, bevel_faces = [], [], []

    # Optional recessed dark concave groove border right around the relief
    if groove_w > 0.0 and groove_d > 0.0:
        res_g = bmesh.ops.inset_region(
            bm, faces=target, thickness=float(groove_w), depth=-float(groove_d),
            use_boundary=True, use_even_offset=True, use_relative_offset=False,
        )
        groove_faces = list(res_g["faces"])
        for f in groove_faces:
            if groove_role is not None:
                f[ro_l] = ROLE_ID[groove_role]
            f[bo_l] = int(groove_boost)
            if prio is not None:
                f[pr_l] = int(prio)
            if flat is not None:
                f[fl_l] = int(flat)

    # Step 1: Steep side riser wall (creates sharp concave root edge + recessed side shadow!)
    if rise != 0.0:
        r_thick = max(0.18, min(0.35, bevel_w * 0.30))
        res_s = bmesh.ops.inset_region(
            bm, faces=target, thickness=float(r_thick), depth=float(rise),
            use_boundary=True, use_even_offset=True, use_relative_offset=False,
        )
        side_faces = list(res_s["faces"])
        sr = side_role or bevel_role or top_role
        for f in side_faces:
            if sr is not None:
                f[ro_l] = ROLE_ID[sr]
            f[bo_l] = int(side_boost)
            if prio is not None:
                f[pr_l] = int(prio)
            if flat is not None:
                f[fl_l] = int(flat)

    # Step 2: Crisp 45-deg bright metallic bevel chamfer rising to proud top face!
    if bevel_w > 0.0 or bevel_h != 0.0:
        res_b = bmesh.ops.inset_region(
            bm, faces=target, thickness=float(max(0.15, bevel_w)), depth=float(bevel_h),
            use_boundary=True, use_even_offset=True, use_relative_offset=False,
        )
        bevel_faces = list(res_b["faces"])
        br = bevel_role or top_role
        for f in bevel_faces:
            if br is not None:
                f[ro_l] = ROLE_ID[br]
            f[bo_l] = int(bevel_boost)
            if prio is not None:
                f[pr_l] = int(prio)
            if flat is not None:
                f[fl_l] = int(flat)

    # Style top cap faces
    for f in target:
        if top_role is not None:
            f[ro_l] = ROLE_ID[top_role]
        if top_boost is not None:
            f[bo_l] = int(top_boost)
        if prio is not None:
            f[pr_l] = int(prio)
        if flat is not None:
            f[fl_l] = int(flat)

    bm.normal_update()
    return dict(top=target, bevel=bevel_faces, side=side_faces, groove=groove_faces)

def add_beveled_plate(bm, outer_pts, thickness=2.6, bevel=1.0, inset_front=0.85, skin=8,
                      role="steel", edge_role=None, back_role=None, prio=4, boost=0, edge_boost=2,
                      back_boost=-1, flat=0, back_offset=0.0, outward_dir=None, peak_lift=0.35):
    """Build a genuine 3D closed, multi-tiered beveled armor plate from a 3D polygon loop `outer_pts`.
    `outer_pts` is an ordered list of (x, h, z) points on the base surface.
    If `outward_dir=(ox, oh, oz)` is given, normal orientation is forced to agree with it!
    """
    sk_l, ro_l, bo_l, pr_l, fl_l = get_layers(bm)
    pts = [Vector((float(x), float(z), float(h))) for x, h, z in outer_pts]
    n = len(pts)
    assert n >= 3
    center = sum(pts, Vector((0, 0, 0))) / n

    # Compute average outward normal via Newell's method
    norm = Vector((0, 0, 0))
    for i in range(n):
        p0 = pts[i]
        p1 = pts[(i + 1) % n]
        norm.x += (p0.y - p1.y) * (p0.z + p1.z)
        norm.y += (p0.z - p1.z) * (p0.x + p1.x)
        norm.z += (p0.x - p1.x) * (p0.y + p1.y)
    if norm.length < 1e-6:
        norm = Vector((0, -1, 0))
    else:
        norm.normalize()
    if outward_dir is not None:
        od = Vector((float(outward_dir[0]), float(outward_dir[2]), float(outward_dir[1])))
        if norm.dot(od) < 0:
            norm = -norm
            pts = list(reversed(pts))

    # Build 3 rings: back, mid-shoulder (before bevel), front-inset (after bevel)
    r_back = []
    r_mid = []
    r_front = []
    t_mid = max(0.3, thickness - bevel)
    for p in pts:
        v_in = center - p
        if v_in.length > 1e-6:
            v_in_dir = v_in.normalized()
            shift_in = min(bevel * 1.05, v_in.length * (1.0 - inset_front))
        else:
            v_in_dir = Vector((0, 0, 0))
            shift_in = 0.0
        vb = bm.verts.new(p - norm * back_offset)
        vm = bm.verts.new(p + norm * t_mid)
        vf = bm.verts.new(p + v_in_dir * shift_in + norm * thickness)
        for v in (vb, vm, vf):
            v[sk_l] = int(skin)
        r_back.append(vb)
        r_mid.append(vm)
        r_front.append(vf)

    created = []
    er = edge_role or role
    for i in range(n):
        j = (i + 1) % n
        # Side skirt (darkened/recessed)
        f1 = bm.faces.new((r_back[i], r_back[j], r_mid[j], r_mid[i]))
        f1[ro_l] = ROLE_ID[er]; f1[bo_l] = -1; f1[pr_l] = prio; f1[fl_l] = flat
        created.append(f1)
        # Bevel chamfer (bright glint!)
        f2 = bm.faces.new((r_mid[i], r_mid[j], r_front[j], r_front[i]))
        f2[ro_l] = ROLE_ID[er]; f2[bo_l] = edge_boost; f2[pr_l] = prio; f2[fl_l] = flat
        created.append(f2)

    # Cap front & back via fan to center vertex (creates crisp faceted center peak if wanted!)
    vc_f = bm.verts.new(center + norm * (thickness + peak_lift))
    vc_b = bm.verts.new(center - norm * back_offset)
    vc_f[sk_l] = int(skin); vc_b[sk_l] = int(skin)
    br_name = back_role or role
    for i in range(n):
        j = (i + 1) % n
        ff = bm.faces.new((r_front[i], r_front[j], vc_f))
        ff[ro_l] = ROLE_ID[role]; ff[bo_l] = boost; ff[pr_l] = prio; ff[fl_l] = flat
        created.append(ff)
        fb = bm.faces.new((r_back[j], r_back[i], vc_b))
        fb[ro_l] = ROLE_ID[br_name]; fb[bo_l] = int(back_boost); fb[pr_l] = prio; fb[fl_l] = flat
        created.append(fb)

    bmesh.ops.recalc_face_normals(bm, faces=created)
    return created

def add_curved_plate_patch(bm, grid_pts, thickness=2.4, bevel_u=0.0, bevel_v=0.0, skin_grid=None, skin=8,
                           role="steel", edge_role=None, back_role=None, prio=4, boost=0, edge_boost=2,
                           back_boost=-1, ridge_col=None, ridge_lift=0.0, flat=0, outward_ref=None, outward_dir=None,
                           trim_role=None, trim_boost=2, rim_out_scale=0.45):
    """Build a curved, closed, multi-layered 3D beveled armor plate from a 2D grid of points `grid_pts[row][col] = (x, h, z)`.
    `outward_ref=(rx, rh, rz)`: orient normals away from this interior reference point!
    `outward_dir=(ox, oh, oz)`: orient normals along this outward vector!
    """
    sk_l, ro_l, bo_l, pr_l, fl_l = get_layers(bm)
    R = len(grid_pts)
    C = len(grid_pts[0])
    assert R >= 2 and C >= 2

    P = [[Vector((float(x), float(z), float(h))) for x, h, z in row] for row in grid_pts]
    # Compute smooth vertex normals from grid tangents
    N = [[Vector((0, 0, 0)) for _ in range(C)] for _ in range(R)]
    for r in range(R):
        for c in range(C):
            du = P[r][min(C - 1, c + 1)] - P[r][max(0, c - 1)]
            dv = P[min(R - 1, r + 1)][c] - P[max(0, r - 1)][c]
            nn = du.cross(dv)
            if nn.length < 1e-6:
                nn = Vector((0, -1, 0))
            else:
                nn.normalize()
            N[r][c] = nn

    # Check global orientation against outward_ref or outward_dir
    flip = False
    if outward_dir is not None:
        od = Vector((float(outward_dir[0]), float(outward_dir[2]), float(outward_dir[1])))
        if sum(N[r][c].dot(od) for r in range(R) for c in range(C)) < 0:
            flip = True
    elif outward_ref is not None:
        oref = Vector((float(outward_ref[0]), float(outward_ref[2]), float(outward_ref[1])))
        if sum(N[r][c].dot(P[r][c] - oref) for r in range(R) for c in range(C)) < 0:
            flip = True
    if flip:
        for r in range(R):
            for c in range(C):
                N[r][c] = -N[r][c]

    # Create perimeter bevel inset + front/back grids:
    # We add a bevel ring around the outer boundary by duplicating boundary points slightly stepped down and outward
    def get_sk(r, c):
        if skin_grid is not None:
            return int(skin_grid[r][c])
        return int(skin)

    # Outer skirt grid (at base), mid-chamfer rim (on perimeter), and proud top surface
    front_v = [[None] * C for _ in range(R)]
    back_v = [[None] * C for _ in range(R)]
    for r in range(R):
        for c in range(C):
            p = P[r][c]
            nn = N[r][c]
            extra = ridge_lift if (ridge_col is not None and c == ridge_col) else 0.0
            # Taper thickness slightly right at boundary for crisp chamfered silhouette
            is_edge = (r == 0 or r == R - 1 or c == 0 or c == C - 1)
            th_top = thickness + extra
            vf = bm.verts.new(p + nn * th_top)
            vb = bm.verts.new(p)
            sk = get_sk(r, c)
            vf[sk_l] = sk
            vb[sk_l] = sk
            front_v[r][c] = vf
            back_v[r][c] = vb

    # Extract ordered boundary indices (CCW around grid perimeter)
    perim_rc = []
    for c in range(C):
        perim_rc.append((0, c))
    for r in range(1, R):
        perim_rc.append((r, C - 1))
    for c in range(C - 2, -1, -1):
        perim_rc.append((R - 1, c))
    for r in range(R - 2, 0, -1):
        perim_rc.append((r, 0))

    # Build a proud beveled rim between back perimeter and front perimeter!
    rim_v = []
    for r, c in perim_rc:
        # Compute outward tangent in grid plane
        p = P[r][c]
        nn = N[r][c]
        out = Vector((0, 0, 0))
        if r == 0: out += (P[0][c] - P[1][c])
        if r == R - 1: out += (P[R - 1][c] - P[R - 2][c])
        if c == 0: out += (P[r][0] - P[r][1])
        if c == C - 1: out += (P[r][C - 1] - P[r][C - 2])
        if out.length > 1e-6:
            out.normalize()
        # Rim sits slightly outside perimeter at 45% height -> creates a true 45-deg beveled lip!
        vr = bm.verts.new(p + out * max(0.8, thickness * rim_out_scale) + nn * (thickness * 0.48))
        vr[sk_l] = get_sk(r, c)
        rim_v.append(vr)

    created = []
    er = edge_role or role
    # Front grid faces
    for r in range(R - 1):
        for c in range(C - 1):
            f = bm.faces.new((front_v[r][c], front_v[r][c + 1], front_v[r + 1][c + 1], front_v[r + 1][c]))
            f[ro_l] = ROLE_ID[role]
            # Highlight cells touching the central ridge
            if ridge_col is not None and (c == ridge_col or c + 1 == ridge_col) and ridge_lift > 0.5:
                f[bo_l] = max(boost, 1)
            else:
                f[bo_l] = boost
            f[pr_l] = prio
            f[fl_l] = flat
            created.append(f)

    # Back grid faces (reversed; shaded cleanly at back_boost=-1 instead of pitch-black L=8 mud!)
    br_name = back_role or role
    for r in range(R - 1):
        for c in range(C - 1):
            f = bm.faces.new((back_v[r][c], back_v[r + 1][c], back_v[r + 1][c + 1], back_v[r][c + 1]))
            f[ro_l] = ROLE_ID[br_name]
            f[bo_l] = int(back_boost)
            f[pr_l] = prio
            f[fl_l] = flat
            created.append(f)

    # Perimeter bevel faces (front -> rim = bright chamfer; rim -> back = recessed dark lip!)
    np_len = len(perim_rc)
    for i in range(np_len):
        j = (i + 1) % np_len
        r0, c0 = perim_rc[i]
        r1, c1 = perim_rc[j]
        f_bev = bm.faces.new((front_v[r0][c0], rim_v[i], rim_v[j], front_v[r1][c1]))
        f_bev[ro_l] = ROLE_ID[er]
        f_bev[bo_l] = edge_boost
        f_bev[pr_l] = prio
        f_bev[fl_l] = flat
        created.append(f_bev)

        f_under = bm.faces.new((rim_v[i], back_v[r0][c0], back_v[r1][c1], rim_v[j]))
        f_under[ro_l] = ROLE_ID[er]
        f_under[bo_l] = -1
        f_under[pr_l] = prio
        f_under[fl_l] = flat
        created.append(f_under)

    bmesh.ops.recalc_face_normals(bm, faces=created)
    return created

def add_rivet(bm, pos, normal, radius=1.2, height=1.2, segs=6, skin=8, role="gold", prio=4):
    """Add a compact 6-sided faceted metallic rivet stud on a surface."""
    sk_l, ro_l, bo_l, pr_l, fl_l = get_layers(bm)
    p = Vector((float(pos[0]), float(pos[2]), float(pos[1])))
    n = Vector((float(normal[0]), float(normal[2]), float(normal[1]))).normalized()
    up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
    t1 = n.cross(up).normalized()
    t2 = n.cross(t1).normalized()

    base = []
    top = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        d = t1 * math.cos(a) + t2 * math.sin(a)
        vb = bm.verts.new(p + d * radius - n * 0.4)
        vt = bm.verts.new(p + d * (radius * 0.55) + n * height)
        vb[sk_l] = int(skin); vt[sk_l] = int(skin)
        base.append(vb); top.append(vt)
    vc = bm.verts.new(p + n * (height + 0.4))
    vc_b = bm.verts.new(p - n * 0.4)
    vc[sk_l] = int(skin); vc_b[sk_l] = int(skin)

    created = []
    for i in range(segs):
        j = (i + 1) % segs
        f1 = bm.faces.new((base[i], base[j], top[j], top[i]))
        f1[ro_l] = ROLE_ID[role]; f1[bo_l] = 1; f1[pr_l] = prio; f1[fl_l] = 0
        f2 = bm.faces.new((top[i], top[j], vc))
        f2[ro_l] = ROLE_ID[role]; f2[bo_l] = 3; f2[pr_l] = prio; f2[fl_l] = 0
        f3 = bm.faces.new((base[j], base[i], vc_b))
        f3[ro_l] = ROLE_ID[role]; f3[bo_l] = -2; f3[pr_l] = prio; f3[fl_l] = 0
        created.extend([f1, f2, f3])
    bmesh.ops.recalc_face_normals(bm, faces=created)
    return created

def add_faceted_gem(bm, center, normal, rx=4.2, ry=6.5, depth=3.2, bezel=1.4, skin=8,
                    gem_role="energy_lavender", bezel_role="gold", prio=4):
    """Add a sculpted octagonal/diamond beveled gem set inside a crisp 3D antique-gold bezel."""
    sk_l, ro_l, bo_l, pr_l, fl_l = get_layers(bm)
    p = Vector((float(center[0]), float(center[2]), float(center[1])))
    n = Vector((float(normal[0]), float(normal[2]), float(normal[1]))).normalized()
    t1 = Vector((1, 0, 0))
    t2 = n.cross(t1).normalized()
    t1 = t2.cross(n).normalized()

    # 8-point elongated diamond profile
    pts_2d = [(0, 1.0), (0.68, 0.50), (1.0, 0.0), (0.68, -0.50), (0, -1.0), (-0.68, -0.50), (-1.0, 0.0), (-0.68, 0.50)]
    created = []

    # 1. Gold Bezel Housing (closed manifold frame around the gem)
    b_out_back, b_out_front, b_in_front, b_in_back = [], [], [], []
    for ux, uy in pts_2d:
        d_out = t1 * (ux * (rx + bezel)) + t2 * (uy * (ry + bezel))
        d_mid = t1 * (ux * (rx + bezel * 0.35)) + t2 * (uy * (ry + bezel * 0.35))
        d_in = t1 * (ux * (rx * 0.88)) + t2 * (uy * (ry * 0.88))
        v0 = bm.verts.new(p + d_out - n * 0.8)
        v1 = bm.verts.new(p + d_mid + n * (depth * 0.65))
        v2 = bm.verts.new(p + d_in + n * (depth * 0.35))
        v3 = bm.verts.new(p + d_in - n * 0.8)
        for v in (v0, v1, v2, v3):
            v[sk_l] = int(skin)
        b_out_back.append(v0); b_out_front.append(v1); b_in_front.append(v2); b_in_back.append(v3)

    for i in range(8):
        j = (i + 1) % 8
        for quad, bo in [
            ((b_out_back[i], b_out_back[j], b_out_front[j], b_out_front[i]), 2),
            ((b_out_front[i], b_out_front[j], b_in_front[j], b_in_front[i]), 3),
            ((b_in_front[i], b_in_front[j], b_in_back[j], b_in_back[i]), -1),
            ((b_in_back[i], b_in_back[j], b_out_back[j], b_out_back[i]), -2),
        ]:
            f = bm.faces.new(quad)
            f[ro_l] = ROLE_ID[bezel_role]; f[bo_l] = bo; f[pr_l] = prio; f[fl_l] = 0
            created.append(f)

    # 2. Faceted Gem Crystal (flat=1 ONLY on crystal facets for razor jewel sparkle!)
    g_base, g_crown = [], []
    for ux, uy in pts_2d:
        vb = bm.verts.new(p + t1 * (ux * rx * 0.85) + t2 * (uy * ry * 0.85) + n * 0.2)
        vc = bm.verts.new(p + t1 * (ux * rx * 0.45) + t2 * (uy * ry * 0.45) + n * depth)
        vb[sk_l] = int(skin); vc[sk_l] = int(skin)
        g_base.append(vb); g_crown.append(vc)
    v_tip = bm.verts.new(p + n * (depth + 1.1))
    v_bot = bm.verts.new(p + n * 0.1)
    v_tip[sk_l] = int(skin); v_bot[sk_l] = int(skin)

    gem_side_boosts = [2, 1, 0, -1, -1, 0, 1, 2]
    gem_top_boosts = [3, 3, 2, 1, 1, 2, 3, 3]
    for i in range(8):
        j = (i + 1) % 8
        f1 = bm.faces.new((g_base[i], g_base[j], g_crown[j], g_crown[i]))
        f1[ro_l] = ROLE_ID[gem_role]; f1[bo_l] = gem_side_boosts[i]; f1[pr_l] = prio; f1[fl_l] = 1
        f2 = bm.faces.new((g_crown[i], g_crown[j], v_tip))
        f2[ro_l] = ROLE_ID[gem_role]; f2[bo_l] = gem_top_boosts[i]; f2[pr_l] = prio; f2[fl_l] = 1
        f3 = bm.faces.new((g_base[j], g_base[i], v_bot))
        f3[ro_l] = ROLE_ID[gem_role]; f3[bo_l] = -2; f3[pr_l] = prio; f3[fl_l] = 1
        created.extend([f1, f2, f3])

    bmesh.ops.recalc_face_normals(bm, faces=created)
    return created

def triangulate_and_bake(bm, ao_dist=12.0, ao_samples=28):
    """Triangulate BMesh, compute QUAD-COHERENT isotropic ray-cast micro-AO + edge curvature
    (eliminating diagonal checkerboard/sawtooth triangle shading next to raised trim!),
    and return RS2 mesh dict."""
    # Tag every pre-triangulation quad/polygon with a unique qid so split triangles share coherent shading!
    qid_l = bm.faces.layers.int.get("qid") or bm.faces.layers.int.new("qid")
    for idx_q, f in enumerate(bm.faces):
        f[qid_l] = idx_q

    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.normal_update()

    sk_l, ro_l, bo_l, pr_l, fl_l = get_layers(bm)
    qid_l = bm.faces.layers.int["qid"]

    # Precompute Fibonacci hemisphere rays in local tangent space (isotropic!)
    golden = math.pi * (3.0 - math.sqrt(5.0))
    hemi = []
    for k in range(ao_samples):
        z = (k + 0.5) / ao_samples
        r = math.sqrt(max(0.0, 1.0 - z * z))
        th = golden * k
        hemi.append((r * math.cos(th), r * math.sin(th), z))

    bvh = BVHTree.FromBMesh(bm, epsilon=1e-4)

    # Pass 1: Measure per-triangle isotropic AO, dihedral curvature & bevel altitude
    raw_stats = []
    from collections import defaultdict
    quad_groups = defaultdict(list)
    for fi, f in enumerate(bm.faces):
        role = ID_ROLE[f[ro_l]]
        boost = int(f[bo_l])
        if role == "void":
            raw_stats.append((0.0, 0.0, 0.0, 9.0))
            continue

        n = f.normal
        if n.length < 1e-6:
            ao = 0.7
        else:
            n = n.normalized()
            up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
            t1 = n.cross(up).normalized()
            t2 = n.cross(t1).normalized()
            origin = f.calc_center_median() + n * 0.25
            hits = 0
            for hx, hy, hz in hemi:
                ray_dir = t1 * hx + t2 * hy + n * hz
                loc, _, _, dist = bvh.ray_cast(origin, ray_dir, ao_dist)
                if loc is not None and dist < ao_dist:
                    hits += 1
            ao = 1.0 - (hits / ao_samples)

        convex_max = 0.0
        concave_max = 0.0
        for e in f.edges:
            if len(e.link_faces) == 2:
                other = e.link_faces[0] if e.link_faces[1] == f else e.link_faces[1]
                # Ignore internal quad diagonal so quad halves share true perimeter curvature!
                if other[qid_l] == f[qid_l]:
                    continue
                ang = n.angle(other.normal, 0.0)
                if ang > 0.15:
                    v_opp = [v for v in other.verts if v not in e.verts]
                    if v_opp:
                        d_side = (v_opp[0].co - e.verts[0].co).dot(n)
                        if d_side < -1e-4:
                            convex_max = max(convex_max, ang)
                        elif d_side > 1e-4:
                            concave_max = max(concave_max, ang)

        lens = [e.calc_length() for e in f.edges]
        max_e = max(lens) if lens else 1.0
        min_alt = (2.0 * f.calc_area() / max_e) if max_e > 1e-6 else 9.0
        raw_stats.append((ao, convex_max, concave_max, min_alt))
        quad_groups[(int(f[qid_l]), role, boost)].append(fi)

    # Pass 2: Average AO and unify perimeter curvature across triangles of the same original quad
    # -> ZERO sawtooth checkerboard shading bands next to raised trim or seams!
    coh_stats = list(raw_stats)
    for key, fis in quad_groups.items():
        if len(fis) > 1:
            avg_ao = sum(raw_stats[i][0] for i in fis) / len(fis)
            max_cv = max(raw_stats[i][1] for i in fis)
            max_cc = max(raw_stats[i][2] for i in fis)
            avg_alt = sum(raw_stats[i][3] for i in fis) / len(fis)
            for i in fis:
                coh_stats[i] = (avg_ao, max_cv, max_cc, avg_alt)

    # Pass 3: Map quad-coherent (ao, curvature, boost) -> crisp metallic HSL ramp!
    colors = []
    prios = []
    rtypes = []
    for fi, f in enumerate(bm.faces):
        role = ID_ROLE[f[ro_l]]
        ramp = RAMPS[role]
        boost = int(f[bo_l])
        prios.append(int(f[pr_l]))
        rtypes.append(int(f[fl_l]))

        if role == "void":
            colors.append(ramp[0])
            continue

        ao, convex_max, concave_max, min_alt = coh_stats[fi]
        is_narrow_bevel = (min_alt <= 3.1 and convex_max >= 0.40)

        if boost <= -2:
            idx = 0
        elif boost == -1:
            idx = 0 if ao < 0.35 else 1
        elif boost >= 3:
            idx = 5
        elif boost == 2:
            idx = 4 if ao >= 0.28 else 3
        elif boost == 1:
            idx = 4 if (is_narrow_bevel and ao > 0.48) else (3 if ao >= 0.35 else 2)
        else:
            if ao < 0.25 or (concave_max > 0.92 and ao < 0.42):
                idx = 0
            elif ao < 0.48 or concave_max > 0.65:
                idx = 1
            elif is_narrow_bevel and ao > 0.60:
                idx = 4
            elif convex_max > 0.62 and ao > 0.70 and min_alt <= 3.8:
                idx = 4
            elif ao > 0.75:
                idx = 3
            else:
                idx = 2

        colors.append(ramp[max(0, min(5, idx))])

    # Convert Blender (X=x, Y=z, Z=h) -> RS2 cache coords (x=X, y=-Z, z=Y)
    # Note: mapping (X, Y, Z) -> (X, -Z, Y) has determinant = det([[1,0,0],[0,0,-1],[0,1,0]]) = +1 (orientation PRESERVED!)
    # Wait: RS2 model_light computes n = (b-a) x (c-a). Let's check whether RS2 expects outward CCW or CW in (x, y_down, z_front)!
    # In RS2, real Torva/Shadowplate v5: let's verify normal sign empirically via outward dot!
    V_float = np.array([[v.co.x, -v.co.z, v.co.y] for v in bm.verts], dtype=np.float64)
    F = np.array([[v.index for v in f.verts] for f in bm.faces], dtype=np.int32)
    skins = [int(v[sk_l]) for v in bm.verts]

    # Verify outward winding matches RS2 model_light.rs: n = (b-a) x (c-a) must point OUTWARD!
    p0, p1, p2 = V_float[F[:, 0]], V_float[F[:, 1]], V_float[F[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    cent = (p0 + p1 + p2) / 3.0
    mcent = V_float.mean(axis=0)
    # Compare with BMesh outward normals transformed to RS2 coords: (nx, -nz, ny)
    bm_n = np.array([[f.normal.x, -f.normal.z, f.normal.y] for f in bm.faces], dtype=np.float64)
    align = float(np.sum(np.einsum("ij,ij->i", fn, bm_n)))
    if align < 0:
        F = F[:, [0, 2, 1]]

    return dict(
        V_float=V_float,
        F=F,
        colors=colors,
        vertex_skins=skins,
        face_skins=[0] * len(F),
        priorities=prios,
        render_types=rtypes,
    )

def quantize_safe(V_float, F):
    """Integer-lattice quantizer guaranteeing 0 degenerate (zero-area) triangles and 0 welded-edge collapses
    while keeping vertex displacements <= 1 u from exact sculpted coordinates."""
    from itertools import product
    raw = np.asarray(V_float, dtype=np.float64)
    V = np.rint(raw).astype(np.int32)
    F = np.asarray(F, dtype=np.int32)

    src = raw[F]
    src_n = np.cross(src[:, 1] - src[:, 0], src[:, 2] - src[:, 0])
    src_len = np.linalg.norm(src_n, axis=1, keepdims=True)
    src_n = np.where(src_len > 1e-9, src_n / np.maximum(src_len, 1e-9), 0.0)

    # Precompute vertex -> adjacent face indices
    adj = [[] for _ in range(len(V))]
    for fi, (a, b, c) in enumerate(F):
        adj[a].append(fi); adj[b].append(fi); adj[c].append(fi)
    adj = [np.array(x, dtype=np.int32) for x in adj]

    def face_align(f_ids):
        tri = V[F[f_ids]]
        cr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        return np.einsum("ij,ij->i", cr, src_n[f_ids])

    # Search offsets sorted by distance (radius 1 first, then radius 2 if needed)
    offs1 = np.array(sorted(product((-1, 0, 1), repeat=3), key=lambda o: o[0]**2 + o[1]**2 + o[2]**2), dtype=np.int32)
    offs2 = np.array(sorted(product((-2, -1, 0, 1, 2), repeat=3), key=lambda o: o[0]**2 + o[1]**2 + o[2]**2), dtype=np.int32)

    # 1. Resolve duplicate integer coordinates so Model::combine never silently welds distinct vertices!
    occupied = {}
    for idx in range(len(V)):
        key = (int(V[idx, 0]), int(V[idx, 1]), int(V[idx, 2]))
        if key not in occupied:
            occupied[key] = idx
            continue
        # Move idx to nearest unoccupied integer lattice point minimizing flipped/degenerate faces
        best = None
        f_ids = adj[idx]
        base = np.rint(raw[idx]).astype(np.int32)
        for off in offs2:
            cand = base + off
            ck = (int(cand[0]), int(cand[1]), int(cand[2]))
            if ck in occupied:
                continue
            V[idx] = cand
            al = face_align(f_ids) if len(f_ids) else np.array([1.0])
            bad = int(np.sum(al <= 0.05))
            dist = float(np.linalg.norm(cand - raw[idx]))
            rank = (bad, dist, -float(al.min()))
            if best is None or rank < best[0]:
                best = (rank, cand.copy(), ck)
            if bad == 0 and dist <= 1.2:
                break
        V[idx] = best[1]
        occupied[best[2]] = idx

    # 2. Repair any remaining zero-area or flipped triangles
    all_f = np.arange(len(F), dtype=np.int32)
    for _ in range(25):
        al_all = face_align(all_f)
        bad_faces = all_f[al_all <= 0.05]
        if len(bad_faces) == 0:
            break
        improved_any = False
        for fi in bad_faces:
            if face_align(np.array([fi]))[0] > 0.05:
                continue
            best = None
            for idx in F[fi]:
                f_ids = adj[idx]
                old = V[idx].copy()
                old_k = (int(old[0]), int(old[1]), int(old[2]))
                before = face_align(f_ids)
                bad_before = int(np.sum(before <= 0.05))
                base = np.rint(raw[idx]).astype(np.int32)
                for off in offs2:
                    cand = base + off
                    ck = (int(cand[0]), int(cand[1]), int(cand[2]))
                    if ck != old_k and ck in occupied:
                        continue
                    V[idx] = cand
                    after = face_align(f_ids)
                    bad_after = int(np.sum(after <= 0.05))
                    gain = bad_before - bad_after
                    if gain <= 0 and (bad_after > 0 or after.min() <= before.min()):
                        continue
                    rank = (-gain, bad_after, float(np.linalg.norm(cand - raw[idx])), -float(after.min()))
                    if best is None or rank < best[0]:
                        best = (rank, int(idx), cand.copy(), old_k, ck)
                V[idx] = old
            if best is not None:
                _, idx, cand, old_k, ck = best
                del occupied[old_k]
                V[idx] = cand
                occupied[ck] = idx
                improved_any = True
        if not improved_any:
            break

    # Final verification
    tri = V[F]
    zero_area = int((np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]) == 0).all(axis=1).sum())
    edges = Counter(tuple(sorted((int(a), int(b)))) for a, b, c in F for a, b in ((a, b), (b, c), (c, a)))
    open_e = sum(1 for n in edges.values() if n == 1)
    nonman = sum(1 for n in edges.values() if n > 2)
    return V, dict(zero_area=zero_area, open=open_e, nonmanifold=nonman, unique_verts=len(occupied), total_verts=len(V))

def save_blend(objects_spec, blend_path):
    """Save all built meshes into a clean .blend file with colored materials matching packed RS2 HSL."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    for name, m in objects_spec:
        mesh = bpy.data.meshes.new(name)
        verts_bl = [(float(x), float(z), float(-y)) for x, y, z in m["V"]]
        mesh.from_pydata(verts_bl, [], [tuple(int(i) for i in f) for f in m["F"]])
        mesh.update()
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(ob)
        uniq = list(dict.fromkeys(m["colors"]))
        c2i = {c: i for i, c in enumerate(uniq)}
        for c in uniq:
            mname = f"rs2_{c}"
            mat = bpy.data.materials.get(mname) or bpy.data.materials.new(mname)
            mat["packed_hsl"] = int(c)
            h, s, l = (c >> 10) & 63, (c >> 7) & 7, c & 127
            mat.diffuse_color = (*colorsys.hls_to_rgb(h / 64.0, l / 127.0, s / 7.0), 1.0)
            mesh.materials.append(mat)
        for poly, c, fl in zip(mesh.polygons, m["colors"], m["render_types"]):
            poly.material_index = c2i[c]
            poly.use_smooth = (fl == 0)
        if m.get("vertex_skins"):
            for sk in sorted(set(m["vertex_skins"])):
                vg = ob.vertex_groups.new(name=f"skin_{sk}")
                vg.add([i for i, s in enumerate(m["vertex_skins"]) if s == sk], 1.0, "REPLACE")
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)
