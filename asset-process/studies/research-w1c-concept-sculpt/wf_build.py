"""wf_build.py: D0.6 workflow shootout. Three ways to author ONE design in headless Blender, so only the authoring
method differs (same design, same tri budget, same palette roles, same flat-per-plate paint, same export).  UNTESTED.

  blender -b --factory-startup --python-exit-code 1 --python wf_build.py -- WORKFLOW BENCH OUTDIR
  WORKFLOW  A | B | C          BENCH  head | cuirass

  A  PARAMETRIC LOFT   (our default so far) rings/tubes from formulas, roles painted by facing and ring index.
  B  BOX-MODEL CAGE    hand-placed section profiles with deliberate plate corners (explicit vertices), then
                       bmesh ops a low-poly artist would use: extrude 5-6 u brow/lame steps, bevel ridge edges into
                       1-segment chamfers (catchlight strips), inset+recess eye sockets / seams, inset (flush) emblem
                       with a dark collar ring (D0.5), horns extruded out of the skull (one skin), asymmetric wear.
  C  SCULPT -> RETOPO  a high-poly mass (metaballs + numpy sculpt brushes: draw / pinch / flatten with falloff),
                       then a generic low cage shrink-wrapped and relaxed onto it, then the SAME detailing ops as B,
                       chosen by the sculpt's curvature (creases bevelled where the retopo folds >= 25 deg).
Coordinates: game units, Blender X = x (character's right at -X), Y = game z (FRONT at -Y), Z = height.
Writes OUTDIR/{W}-{BENCH}.bin (+ -labelled.bin for the cuirass), .blend, roles.json, build.json.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, math, runpy, subprocess, random
from pathlib import Path
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

TF = Path(_AP.fix(r"<ROOT>"))
sys.path.insert(0, str(TF / "tools"))
import blender_kit as kit
PY = _AP.fix("<PYTHON>")
HERE = Path(__file__).resolve().parent

argv = sys.argv[sys.argv.index("--") + 1:]
WF, BENCH, OUT = argv[0], argv[1], Path(argv[2])
OUT.mkdir(parents=True, exist_ok=True)
random.seed(7)

# ---------------------------------------------------------------- shared palette (roles -> HSL16 parts, priority)
PAL = {
    "head": {
        "skin": (5, 2, 18, 4), "plate": (5, 2, 30, 4), "chamfer": (6, 2, 44, 4), "seam": (0, 0, 5, 4),
        "socket": (0, 0, 4, 4), "eye": (7, 7, 78, 4), "horn": (7, 2, 40, 4), "horntip": (8, 1, 62, 4),
        "tooth": (8, 1, 82, 4), "ember": (5, 7, 52, 4), "mouth": (2, 5, 14, 4)},
    "cuirass": {
        "plate": (40, 1, 30, 10), "chamfer": (40, 1, 48, 10), "under": (40, 1, 18, 3), "seam": (0, 0, 6, 3),
        "trim": (7, 4, 42, 10), "trimlight": (8, 4, 58, 10), "emblem": (8, 6, 76, 10), "collar": (0, 0, 9, 10),
        "back": (40, 1, 24, 3)},
}
ROLES = list(PAL[BENCH])


def R(role):
    return ROLES.index(role)


# ---------------------------------------------------------------- generic bmesh helpers
def bm_from(V, F, roles):
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(v)) for v in V]
    for f, r in zip(F, roles):
        try:
            face = bm.faces.new([vs[i] for i in f])
            face.material_index = R(r)
        except ValueError:
            pass
    bm.normal_update()
    return bm


def merge_into(bm, bm2):
    me = bpy.data.meshes.new("tmp"); bm2.to_mesh(me); bm.from_mesh(me); bpy.data.meshes.remove(me)


def recalc(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def faces_near(bm, p, r, normal=None, min_dot=0.3):
    p = Vector(p); out = []
    for f in bm.faces:
        c = f.calc_center_median()
        if (c - p).length <= r and (normal is None or f.normal.dot(Vector(normal)) >= min_dot):
            out.append(f)
    return out


def recess(bm, faces, inset, depth, rim_role, floor_role):
    """inset a face region then push it into the surface: a socket / seam with a rim."""
    if not faces:
        return []
    res = bmesh.ops.inset_region(bm, faces=faces, thickness=inset, depth=-depth, use_even_offset=True)
    for f in res["faces"]:
        f.material_index = R(rim_role)
    for f in faces:
        f.material_index = R(floor_role)
    return faces


def socket(bm, face, keep, depth, rim_role, floor_role):
    """inset ONE face so the floor keeps `keep` of its size, then sink the floor by depth: an eye / nostril."""
    if face is None:
        return
    size = math.sqrt(max(face.calc_area(), 1e-6))
    res = bmesh.ops.inset_individual(bm, faces=[face], thickness=size * (1 - keep) * 0.5, depth=-depth, use_even_offset=True)
    for f in res["faces"]:
        f.material_index = R(rim_role)
    face.material_index = R(floor_role)


def extrude_step(bm, faces, dist, side_role=None, top_role=None, normal=None):
    """extrude a face region along its mean normal by dist (a real 5-6 u step)."""
    if not faces:
        return []
    n = normal or sum((f.normal for f in faces), Vector()).normalized()
    res = bmesh.ops.extrude_face_region(bm, geom=faces)
    nv = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    nf = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)]
    bmesh.ops.translate(bm, vec=n * dist, verts=nv)
    bmesh.ops.delete(bm, geom=faces, context="FACES")
    for f in nf:
        if top_role: f.material_index = R(top_role)
    if side_role:
        for v in nv:
            for f in v.link_faces:
                if f not in nf:
                    f.material_index = R(side_role)
    return nf


def bevel_edges(bm, edges, offset, role):
    if not edges:
        return
    res = bmesh.ops.bevel(bm, geom=edges, offset=offset, offset_type="OFFSET", segments=1, profile=0.5,
                          affect="EDGES", clamp_overlap=True)
    for f in res["faces"]:
        f.material_index = R(role)


def crease_edges(bm, lo_deg, hi_deg=170, roles=None):
    out = []
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a = math.degrees(e.link_faces[0].normal.angle(e.link_faces[1].normal, 0))
            if lo_deg <= a <= hi_deg and (roles is None or {f.material_index for f in e.link_faces} <= {R(r) for r in roles}):
                out.append(e)
    return out


def mirror_x(bm):
    """mirror a half (x >= 0) built bmesh across x = 0 and weld the seam."""
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    res = bmesh.ops.duplicate(bm, geom=geom)
    nv = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.scale(bm, vec=Vector((-1, 1, 1)), verts=nv)
    nf = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)]
    bmesh.ops.reverse_faces(bm, faces=nf)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.05)


def tri_count(bm):
    return sum(len(f.verts) - 2 for f in bm.faces)


def loft(sections, close_start=False, close_end=False):
    """sections: list of rings (same count) -> V, quad faces (outward fixed later by recalc)."""
    m = len(sections[0]); V = [p for s in sections for p in s]; F = []
    for r in range(len(sections) - 1):
        for i in range(m):
            j = (i + 1) % m
            F.append((r * m + i, r * m + j, (r + 1) * m + j, (r + 1) * m + i))
    if close_start: F.append(tuple(range(m - 1, -1, -1)))
    if close_end: F.append(tuple((len(sections) - 1) * m + i for i in range(m)))
    return V, F


def tube(path, radii, sides, roll=0.0):
    """swept tube with a tip point; frames by parallel transport."""
    P = [Vector(p) for p in path]
    T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    N = [T[0].cross(ref).normalized()]
    for i in range(1, len(P)):
        n = N[-1] - T[i] * N[-1].dot(T[i]); N.append(n.normalized())
    secs = []
    for p, t, n, r in zip(P[:-1], T, N, radii):
        b = t.cross(n)
        secs.append([p + r * (math.cos(roll + math.tau * k / sides) * n + math.sin(roll + math.tau * k / sides) * b) for k in range(sides)])
    V, F = loft(secs, close_start=True)
    V.append(P[-1]); t = len(V) - 1; top = (len(secs) - 1) * sides
    for i in range(sides):
        F.append((top + i, top + (i + 1) % sides, t))
    return V, F


# ---------------------------------------------------------------- HEAD design (shared numbers)
# snout tip at -Y, back of skull at +Y, jaw bottom ~ z 95, crown ~ z 165. Horn roots and paths shared by all.
HORN = [(20, 22, 160), (30, 50, 176), (42, 80, 188), (52, 108, 196), (56, 128, 200)]
HORN_R = [9, 7.5, 5.5, 3.5]
CHEEKSPIKE = [(30, 28, 128), (40, 50, 124), (48, 74, 118)]
EYE = (21, -28, 141)


def head_sections_regular(n_ring=10, sides=10):
    """A: elliptical rings from back of skull to snout tip (centre z, half width, half height by formula)."""
    secs = []
    for i in range(n_ring):
        t = i / (n_ring - 1)
        y = 40 - 150 * t
        hw = 30 - 16 * t ** 1.2
        hh = 34 - 18 * t
        cz = 132 - 12 * t
        secs.append([(hw * math.cos(math.tau * k / sides), y, cz + hh * math.sin(math.tau * k / sides)) for k in range(sides)])
    return secs


def head_A():
    secs = head_sections_regular()
    V, F = loft(secs, close_start=True)
    tip = len(V); V.append((0, -114, 120))
    m = len(secs[0]); top = (len(secs) - 1) * m
    for i in range(m):
        F.append((top + i, top + (i + 1) % m, tip))
    # role by facing / ring index (procedural paint, as our old scripts did)
    roles = []
    for f in F:
        c = Vector([sum(V[i][k] for i in f) / len(f) for k in range(3)])
        if c.z > 138: roles.append("plate" if int((40 - c.y) / 15) % 2 == 0 else "chamfer")
        elif c.z < 116: roles.append("mouth")
        else: roles.append("skin")
    bm = bm_from(V, F, roles)
    # jaw loft
    js = []
    for i in range(7):
        t = i / 6; y = 10 - 100 * t; hw = 20 - 10 * t; cz = 104 - 16 * t; hh = 9 - 3 * t
        js.append([(hw * math.cos(math.tau * k / 8), y, cz + hh * math.sin(math.tau * k / 8)) for k in range(8)])
    Vj, Fj = loft(js, True, True)
    merge_into(bm, bm_from(Vj, Fj, ["skin"] * len(Fj)))
    for sgn in (1, -1):
        hp = [(sgn * x, y, z) for x, y, z in HORN]
        Vh, Fh = tube(hp, HORN_R, 6)
        merge_into(bm, bm_from(Vh, Fh, ["horn"] * (len(Fh) - 6) + ["horntip"] * 6))
        cp = [(sgn * x, y, z) for x, y, z in CHEEKSPIKE]
        Vc, Fc = tube(cp, [5, 3], 4)
        merge_into(bm, bm_from(Vc, Fc, ["horn"] * len(Fc)))
    recalc(bm)
    add_teeth(bm)
    for f in faces_near(bm, EYE, 9) + faces_near(bm, (-EYE[0], EYE[1], EYE[2]), 9):
        f.material_index = R("eye")
    return bm


def head_profile(y):
    """B: hand-authored half cross-sections (x, z) with deliberate plate corners at each station."""
    P = {
        40: [(0, 158), (14, 156), (24, 146), (28, 128), (24, 110), (10, 104), (0, 103)],      # back of skull
        20: [(0, 166), (16, 165), (27, 156), (31, 134), (28, 114), (14, 106), (0, 105)],     # crown / horn root
        -6: [(0, 162), (13, 163), (29, 156), (33, 136), (30, 117), (16, 110), (0, 109)],     # brow ledge corner
        -34: [(0, 154), (10, 155), (25, 150), (29, 132), (26, 117), (14, 113), (0, 112)],    # orbit front
        -62: [(0, 144), (9, 145), (19, 140), (21, 128), (19, 118), (11, 115), (0, 114)],     # snout mid
        -88: [(0, 136), (7, 137), (14, 133), (16, 125), (14, 118), (8, 116), (0, 116)],      # nostril
        -112: [(0, 127), (4, 127), (8, 124), (9, 121), (8, 118), (4, 117), (0, 117)],        # tip
    }
    return P[y]


STATIONS = [40, 20, -6, -34, -62, -88, -112]


def head_cage_half():
    secs = [[(x, y, z) for x, z in head_profile(y)] for y in STATIONS]
    V, F = loft_open(secs)
    return V, F


def loft_open(secs):
    m = len(secs[0]); V = [p for s in secs for p in s]; F = []
    for r in range(len(secs) - 1):
        for i in range(m - 1):
            F.append((r * m + i, r * m + i + 1, (r + 1) * m + i + 1, (r + 1) * m + i))
    F.append(tuple(i for i in range(m)))                   # back cap (half)
    F.append(tuple((len(secs) - 1) * m + i for i in range(m - 1, -1, -1)))   # tip cap (half)
    return V, F


def head_detail(bm, crease_lo=30):
    """the B/C detailing pass (identical ops; only the cage they act on differs)."""
    recalc(bm)
    for f in bm.faces:
        c = f.calc_center_median()
        f.material_index = R("plate") if f.normal.z > 0.45 else (R("mouth") if c.z < 114 else R("skin"))
    # 1 brow plates: a 5 u overhanging step above each orbit
    for sgn in (1, -1):
        brow = [f for f in bm.faces if sgn * f.calc_center_median().x > 9 and -36 < f.calc_center_median().y < 4
                and f.calc_center_median().z > 147 and f.normal.z > 0.2]
        extrude_step(bm, brow, 5.0, side_role="chamfer", top_role="plate", normal=Vector((sgn * 0.45, -0.55, 0.7)).normalized())
    # 2 crease bevels: ridges (24-80 deg folds) become 1-segment chamfer strips that catch a light tone
    bevel_edges(bm, crease_edges(bm, crease_lo, 80), 2.4, "chamfer")
    # 3 recessed orbits with a glowing eye floor; nostrils
    for sgn in (1, -1):
        side = [f for f in bm.faces if f.normal.dot(Vector((sgn, -0.35, 0.1)).normalized()) > 0.35]
        orb = sorted(side, key=lambda f: (f.calc_center_median() - Vector((sgn * EYE[0], EYE[1], EYE[2]))).length)[:1]
        recess(bm, orb, 1.8, 4.5, "socket", "eye")
        nos = faces_near(bm, (sgn * 8, -104, 128), 7, normal=(0, -1, 0.3), min_dot=0.1)
        socket(bm, nos[0] if nos else None, 0.4, 2.5, "socket", "socket")
    # 4 a dark seam groove along the jaw line (mouth) and an ember seam down the crown plate
    mouth = [f for f in bm.faces if f.material_index == R("mouth")]
    for f in mouth: f.material_index = R("mouth")
    ridge = [f for f in bm.faces if abs(f.calc_center_median().x) < 6 and -70 < f.calc_center_median().y < 10 and f.normal.z > 0.7]
    for f in ridge[:3]:
        socket(bm, f, 0.25, 1.6, "chamfer", "seam")
    # 5 asymmetric wear: chip the left brow plate corner and nick a cheek plate
    for v in bm.verts:
        if (v.co - Vector((-28, -6, 160))).length < 4: v.co += Vector((2.5, 0, -3.0))
        if (v.co - Vector((31, -34, 132))).length < 4: v.co += Vector((-2.0, 0, 1.5))


def horns_from_skull(bm, sgn):
    """extrude the horn out of the skull: pick the crown faces at the horn root and extrude along the path."""
    root = Vector((sgn * HORN[0][0], HORN[0][1], HORN[0][2]))
    cand = sorted([f for f in bm.faces if f.normal.z > -0.2], key=lambda f: (f.calc_center_median() - root).length)
    faces = [f for f in cand if (f.calc_center_median() - root).length < 10][:4] or cand[:2]
    prev = sum((f.calc_center_median() for f in faces), Vector()) / len(faces)
    cur = faces
    for k, p in enumerate(HORN[1:]):
        target = Vector((sgn * p[0], p[1], p[2]))
        res = bmesh.ops.extrude_face_region(bm, geom=cur)
        nv = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
        nf = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)]
        bmesh.ops.delete(bm, geom=cur, context="FACES")
        c = sum((v.co for v in nv), Vector()) / len(nv)
        bmesh.ops.translate(bm, vec=target - c, verts=nv)
        s = (HORN_R[min(k + 1, len(HORN_R) - 1)] / HORN_R[0]) if k < len(HORN) - 2 else 0.08
        bmesh.ops.scale(bm, vec=Vector((s, s, s)), space=Matrix.Translation(-target), verts=nv)
        for f in nf:
            f.material_index = R("horntip") if k >= len(HORN) - 3 else R("horn")
        for v in nv:
            for f in v.link_faces:
                if f not in nf:
                    f.material_index = R("horntip") if k >= len(HORN) - 3 else R("horn")
        cur = nf
    bmesh.ops.pointmerge(bm, verts=list({v for f in cur for v in f.verts}), merge_co=Vector((sgn * HORN[-1][0], HORN[-1][1], HORN[-1][2])))


def jaw_and_teeth(bm, crude=False):
    """lower jaw: a hand-shaped wedge with teeth extruded from its upper edge faces."""
    secs = [[(x, y, z) for x, z in prof] for y, prof in [
        (12, [(0, 98), (18, 100), (21, 108), (16, 112), (0, 111)]),
        (-20, [(0, 91), (16, 93), (19, 102), (14, 108), (0, 107)]),
        (-55, [(0, 85), (12, 86), (14, 95), (11, 101), (0, 100)]),
        (-90, [(0, 81), (8, 81), (10, 89), (7, 95), (0, 94)]),
        (-104, [(0, 82), (4, 82), (5, 87), (3, 91), (0, 91)])]]
    V, F = loft_open(secs)
    half = bm_from(V, F, ["skin"] * len(F))
    mirror_x(half)
    recalc(half)
    for f in half.faces:
        f.material_index = R("mouth") if f.normal.z > 0.5 else R("skin")
    merge_into(bm, half)
    add_teeth(bm)


def add_teeth(bm):
    """the same fangs for every workflow: upper row hanging from the snout edge, lower row on the jaw."""
    for sgn in (1, -1):
        for k, (y, up, lo) in enumerate([(-96, 118, 92), (-78, 116, 92), (-58, 113, 96), (-38, 111, 101)]):
            x = sgn * (8 + 3 * k)
            for base, tipz in ((up, up - (11 if k == 0 else 7)), (lo, lo + (10 if k == 0 else 6))):
                Vt = [(x - 1.8, y - 2, base), (x + 1.8, y - 2, base), (x, y + 2.5, base), (x, y, tipz)]
                t = bm_from(Vt, [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)], ["tooth"] * 4); recalc(t); merge_into(bm, t)


def head_B():
    V, F = head_cage_half()
    bm = bm_from(V, F, ["skin"] * len(F))
    mirror_x(bm)
    recalc(bm)
    head_detail(bm)
    for sgn in (1, -1):
        horns_from_skull(bm, sgn)
        Vc, Fc = tube([(sgn * x, y, z) for x, y, z in CHEEKSPIKE], [5, 3], 4, roll=math.pi / 4)
        merge_into(bm, bm_from(Vc, Fc, ["horn"] * len(Fc)))
    jaw_and_teeth(bm)
    recalc(bm)
    return bm


# ---------------------------------------------------------------- C: sculpt -> retopo
def metaball_mass(balls, res=2.5):
    mb = bpy.data.metaballs.new("mass"); mb.resolution = res; mb.render_resolution = res; mb.threshold = 0.6
    ob = bpy.data.objects.new("mass", mb); bpy.context.scene.collection.objects.link(ob)
    for (x, y, z), (rx, ry, rz) in balls:
        e = mb.elements.new(type="ELLIPSOID"); e.co = (x, y, z); e.radius = 1.0
        e.size_x, e.size_y, e.size_z = rx, ry, rz; e.stiffness = 2.0
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bm = bmesh.new(); bm.from_mesh(me)
    bpy.data.objects.remove(ob)
    return bm


def fit_bbox(bm, bx, by, bz):
    """scale the sculpt so its bounds equal the design envelope (the same numbers as the B cage)."""
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]; hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    tgt = (bx, by, bz)
    for v in bm.verts:
        v.co = Vector([tgt[i][0] + (v.co[i] - lo[i]) / max(hi[i] - lo[i], 1e-6) * (tgt[i][1] - tgt[i][0]) for i in range(3)])


def brush(bm, centre, radius, strength, kind="draw", axis=None):
    """numpy-free sculpt brush on a dense bmesh: draw (along normal), pinch (toward an axis line), flatten."""
    bm.normal_update()
    c = Vector(centre)
    for v in bm.verts:
        d = (v.co - c).length
        if d >= radius:
            continue
        w = (1 - (d / radius) ** 2) ** 2 * strength
        if kind == "draw":
            v.co += v.normal * w
        elif kind == "pinch":
            a = Vector(axis[0]); b = Vector(axis[1]); ab = b - a
            t = max(0, min(1, (v.co - a).dot(ab) / ab.length_squared)); q = a + ab * t
            v.co += (q - v.co) * min(0.9, w / 10)
        elif kind == "flatten":
            n = Vector(axis).normalized(); off = (v.co - c).dot(n)
            v.co -= n * off * min(0.9, w / 10)


def shrinkwrap(bm_low, bm_high, iters=3, relax=0.35, axis=None):
    """project the low cage onto the sculpt's OUTER surface (rays cast inward from outside, toward an axis line;
    nearest-point snapping fell into concavities and opened gaps), relax, project again."""
    tree = BVHTree.FromBMesh(bm_high)

    def project(v):
        if axis is None:
            hit = tree.find_nearest(v.co); return hit[0]
        a, b = Vector(axis[0]), Vector(axis[1]); ab = b - a
        t = max(0.0, min(1.0, (v.co - a).dot(ab) / ab.length_squared)); q = a + ab * t
        d = v.co - q
        if d.length < 1e-6: return None
        d.normalize()
        hit = tree.ray_cast(q + d * 400, -d)
        return hit[0]
    for _ in range(iters):
        for v in bm_low.verts:
            p = project(v)
            if p is not None: v.co = p
        new = {}
        for v in bm_low.verts:                 # relax (Laplacian) then project again: classic retopo
            if v.link_edges and not v.is_boundary:
                avg = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
                new[v] = v.co.lerp(avg, relax)
        for v, p in new.items(): v.co = p
    for v in bm_low.verts:
        p = project(v)
        if p is not None: v.co = p


def head_sculpt():
    balls = [((0, 22, 134), (31, 34, 32)), ((0, -40, 128), (24, 40, 24)), ((0, -88, 124), (15, 30, 13)),
             ((19, -14, 156), (13, 18, 8)), ((-19, -14, 156), (13, 18, 8)),            # brow ridges
             ((27, -8, 126), (10, 22, 13)), ((-27, -8, 126), (10, 22, 13)),            # cheekbones
             ((0, -40, 148), (6, 46, 6))]                                               # nose ridge
    hi = metaball_mass(balls, 2.0)
    fit_bbox(hi, (-33, 33), (-114, 42), (103, 168))
    for sgn in (1, -1):
        brush(hi, (sgn * 21, -28, 141), 10, -5, "draw")                                  # orbit dig
        brush(hi, (sgn * 22, -12, 158), 12, 3, "draw")                                   # brow overhang
        brush(hi, (sgn * 28, -10, 128), 14, 0, "pinch", axis=((sgn * 30, 20, 130), (sgn * 22, -60, 124)))   # cheek crease
        brush(hi, (sgn * 8, -104, 128), 5, -3, "draw")                                   # nostril
    brush(hi, (0, 0, 165), 26, 0, "flatten", axis=(0, 0.2, 1))                         # crown plane
    return hi


def head_C():
    hi = head_sculpt()
    # generic retopo cage: a UV-sphere-like 9 x 8 cage stretched to the mass bbox, then shrink-wrapped + relaxed
    xs = [v.co.x for v in hi.verts]; ys = [v.co.y for v in hi.verts]; zs = [v.co.z for v in hi.verts]
    cx, cy, cz = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, (max(zs) + min(zs)) / 2
    rx, ry, rz = (max(xs) - min(xs)) / 2 + 4, (max(ys) - min(ys)) / 2 + 4, (max(zs) - min(zs)) / 2 + 4
    low = bmesh.new()
    bmesh.ops.create_uvsphere(low, u_segments=10, v_segments=9, radius=1.0)
    for v in low.verts:
        # long axis along Y: swap so the sphere's poles sit at the snout tip and the back of the skull
        x, y, z = v.co
        v.co = Vector((cx + x * rx, cy + z * ry, cz + y * rz))
    shrinkwrap(low, hi, iters=4, axis=((0, -100, 126), (0, 30, 136)))
    for f in low.faces: f.material_index = R("skin")
    head_detail(low)
    for sgn in (1, -1):
        horns_from_skull(low, sgn)
        Vc, Fc = tube([(sgn * x, y, z) for x, y, z in CHEEKSPIKE], [5, 3], 4, roll=math.pi / 4)
        merge_into(low, bm_from(Vc, Fc, ["horn"] * len(Fc)))
    jaw_and_teeth(low)
    recalc(low)
    hi.free()
    return low


# ---------------------------------------------------------------- CUIRASS
ENV = json.loads((HERE / "data/torso-envelope-torva.json").read_text())


def env_at(h):
    hs = [e["h"] for e in ENV]
    h = max(min(h, hs[-1]), hs[0])
    for a, b in zip(ENV, ENV[1:]):
        if a["h"] <= h <= b["h"]:
            t = (h - a["h"]) / (b["h"] - a["h"]); return {k: a[k] + (b[k] - a[k]) * t for k in ("hx", "zf", "zb")}
    return ENV[-1]


def torso_ring(h, n, stand=3.0, front_flat=0.0):
    e = env_at(h); hx = max(e["hx"], 19) + stand; zf = min(e["zf"], -15) - stand; zb = max(e["zb"], 11) + stand
    pts = []
    for k in range(n):
        a = math.tau * k / n
        x = hx * math.sin(a)
        z = (zf if math.cos(a) > 0 else zb) * abs(math.cos(a)) ** (1 - front_flat)
        pts.append((x, z, h))              # Blender: X, Y(=game z, front -), Z height
    return pts


def cuirass_A():
    hs = [104, 112, 121, 130, 139, 148, 157, 165]
    secs = [torso_ring(h, 14) for h in hs]
    V, F = loft(secs)
    roles = []
    for f in F:
        c = sum((Vector(V[i]) for i in f), Vector()) / 4
        band = hs.index(min(hs, key=lambda q: abs(q - c.z)))
        roles.append(("trim" if band in (0, 4) else "plate") if c.y < 0 else "back")
    bm = bm_from(V, F, roles)
    # gorget: a lofted collar ring
    g = [[(r * math.sin(math.tau * k / 10), (-15 if math.cos(math.tau * k / 10) > 0 else 12) * abs(math.cos(math.tau * k / 10)) * r / 20, h) for k in range(10)]
         for h, r in [(163, 22), (170, 16)]]
    Vg, Fg = loft(g)
    merge_into(bm, bm_from(Vg, Fg, ["trim"] * len(Fg)))
    # pauldron caps: half-domes over the shoulders
    for sgn in (1, -1):
        rings = [[(sgn * (24 + 10 * math.sin(math.pi * k / 6) * s), -12 * math.cos(math.pi * k / 6) * s, h) for k in range(7)]
                 for h, s in [(150, 1.25), (158, 1.0), (165, 0.6)]]
        Vp, Fp = loft_open(rings)
        merge_into(bm, bm_from(Vp, Fp[:-2], ["plate"] * len(Fp[:-2])))
    recalc(bm)
    for f in faces_near(bm, (0, -21, 142), 8):
        f.material_index = R("emblem")
    return bm


def breast_half():
    """B: explicit half cross-sections of the breastplate with a centre keel, pec corners and side plane."""
    rows = {  # height: [(x, y)] half profile, front (-y) round to the side (x), deliberate plate corners
        104: [(0, -21), (8, -21), (16, -19), (22, -12), (23, 0), (21, 12), (0, 15)],
        116: [(0, -21), (8, -20), (16, -18), (22, -11), (23, 0), (21, 13), (0, 16)],
        128: [(0, -23), (9, -21), (17, -18), (23, -10), (24, 1), (21, 13), (0, 16)],
        140: [(0, -25), (6, -24), (15, -24), (23, -14), (24, 1), (21, 15), (0, 16)],     # pec plane, keel
        152: [(0, -24), (7, -23), (16, -22), (23, -13), (24, 2), (21, 15), (0, 16)],
        162: [(0, -19), (8, -18), (16, -16), (22, -9), (22, 3), (19, 12), (0, 13)],
    }
    hs = sorted(rows)
    secs = [[(x, y, h) for x, y in rows[h]] for h in hs]
    m = len(secs[0]); V = [p for s in secs for p in s]; F = []
    for r in range(len(secs) - 1):
        for i in range(m - 1):
            F.append((r * m + i, (r + 1) * m + i, (r + 1) * m + i + 1, r * m + i + 1))
    return V, F, hs


def cuirass_detail(bm, lame_heights=(116, 128), crease_lo=25):
    recalc(bm)
    for f in bm.faces:
        c = f.calc_center_median()
        f.material_index = R("plate") if c.y < 4 else R("back")
    # 0 pec plates: the upper chest steps 3 u out of the torso either side of the keel
    for sgn in (1, -1):
        pec = [f for f in bm.faces if 134 < f.calc_center_median().z < 160 and sgn * f.calc_center_median().x > 2
               and f.calc_center_median().y < -8 and f.normal.y < -0.4]
        extrude_step(bm, pec, 3.0, side_role="chamfer", top_role="plate", normal=Vector((sgn * 0.25, -1, 0.15)).normalized())
    # 1 abdominal lames: each lower band steps 5 u OUT over the one below it (real 5-6 u steps)
    for h0, h1 in ((104, 116), (116, 128)):
        band = [f for f in bm.faces if h0 < f.calc_center_median().z < h1 and f.calc_center_median().y < 0 and f.normal.y < -0.3]
        extrude_step(bm, band, 2.5, side_role="trim", top_role="plate", normal=Vector((0, -1, 0)))
    # 2 dark recessed seam at the waist and under the pecs
    seam = [f for f in bm.faces if 126 < f.calc_center_median().z < 132 and f.calc_center_median().y < 0 and abs(f.normal.y) > 0.5]
    recess(bm, seam, 1.0, 2.0, "seam", "seam")
    # 3 crease bevels -> catchlight chamfers on the keel and pec corners
    bevel_edges(bm, crease_edges(bm, crease_lo, 80, roles=("plate",)), 1.4, "chamfer")
    # 4 inlaid emblem (D0.5): a FLUSH split (inset, depth 0) with a dark collar ring, same priority as the plate
    chest = sorted([f for f in bm.faces if f.normal.y < -0.6 and f.calc_center_median().z > 134], key=lambda f: (f.calc_center_median() - Vector((0, -25, 144))).length)[:2]
    if chest:
        r1 = bmesh.ops.inset_region(bm, faces=chest, thickness=1.2, depth=0, use_even_offset=True)
        for f in r1["faces"]: f.material_index = R("collar")
        r2 = bmesh.ops.inset_region(bm, faces=chest, thickness=1.6, depth=0, use_even_offset=True)
        for f in r2["faces"]: f.material_index = R("trim")
        for f in chest: f.material_index = R("emblem")
    # 5 wear: a dented left lame corner
    for v in bm.verts:
        if (v.co - Vector((-22, -12, 116))).length < 4: v.co += Vector((1.5, 1.5, -1.0))


def cuirass_trim_pieces(bm):
    """gorget (bevelled collar) and pauldron plates: authored as stepped plates, not tubes."""
    g = []
    for h, s, stand in [(161, 1.0, 0), (166, 0.84, 1.5), (169, 0.74, 1)]:
        g.append([((19 + stand) * s * math.sin(math.tau * k / 12), ((-16 - stand) if math.cos(math.tau * k / 12) > 0 else (12 + stand)) * s * abs(math.cos(math.tau * k / 12)), h) for k in range(12)])
    Vg, Fg = loft(g)
    gb = bm_from(Vg, Fg, ["trim"] * 12 + ["trimlight"] * 12); recalc(gb); merge_into(bm, gb)
    for sgn in (1, -1):
        rows = [[(sgn * (22 + 9 * math.sin(math.pi * k / 4) * s), (-13 + 26 * k / 4) * s, h + (4 if k == 2 else 0)) for k in range(5)]
                for h, s in [(148, 1.15), (156, 1.05), (163, 0.8), (167, 0.5)]]
        m = 5; V = [p for r in rows for p in r]; F = []
        for r in range(3):
            for i in range(4):
                F.append((r * m + i, r * m + i + 1, (r + 1) * m + i + 1, (r + 1) * m + i))
        pb = bm_from(V, F, ["plate"] * len(F)); recalc(pb)
        res = bmesh.ops.solidify(pb, geom=pb.faces[:], thickness=2.0)
        for f in pb.faces:
            if f.calc_center_median().z < 150: f.material_index = R("trim")
        recalc(pb)
        merge_into(bm, pb)


def cuirass_B():
    V, F, hs = breast_half()
    bm = bm_from(V, F, ["plate"] * len(F))
    mirror_x(bm)
    cuirass_detail(bm)
    cuirass_trim_pieces(bm)
    recalc(bm)
    return bm


def cuirass_C():
    balls = [((0, -2, 134), (23, 17, 32)), ((10, -14, 147), (11, 9, 9)), ((-10, -14, 147), (11, 9, 9)),
             ((0, -12, 118), (16, 9, 12)), ((0, 6, 145), (20, 10, 18)), ((19, 0, 157), (8, 10, 7)), ((-19, 0, 157), (8, 10, 7))]
    hi = metaball_mass(balls, 1.8)
    fit_bbox(hi, (-21, 21), (-19, 14), (104, 166))
    for sgn in (1, -1):
        brush(hi, (sgn * 10, -22, 140), 9, 0, "pinch", axis=((sgn * 2, -24, 152), (sgn * 18, -18, 134)))
    brush(hi, (0, -22, 129), 18, -1.5, "draw")
    # generic cylinder cage, shrink-wrapped + relaxed onto the sculpt; open top/bottom
    low = bmesh.new()
    secs = [torso_ring(h, 14, stand=6) for h in (104, 115, 126, 137, 148, 158, 165)]
    V, Fq = loft(secs)
    for v in V: low.verts.new(Vector(v))
    low.verts.ensure_lookup_table()
    for f in Fq:
        low.faces.new([low.verts[i] for i in f]).material_index = R("plate")
    shrinkwrap(low, hi, iters=4, relax=0.3, axis=((0, -2, 100), (0, -2, 170)))
    for v in low.verts:                       # stand off the sculpt by 2 u (armour over the mass)
        v.co += v.normal * 2.0
    cuirass_detail(low)
    cuirass_trim_pieces(low)
    recalc(low)
    hi.free()
    return low


# ---------------------------------------------------------------- build, paint, export
def build():
    return {("A", "head"): head_A, ("B", "head"): head_B, ("C", "head"): head_C,
            ("A", "cuirass"): cuirass_A, ("B", "cuirass"): cuirass_B, ("C", "cuirass"): cuirass_C}[(WF, BENCH)]()


def main():
    kit.reset()
    bm = build()
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.3)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    if BENCH == "head":           # lift so the jaw sits above the floor and the base is at height 0
        zmin = min(v.co.z for v in bm.verts)
        bmesh.ops.translate(bm, vec=Vector((0, 0, -zmin)), verts=bm.verts[:])
    me = bpy.data.meshes.new(f"{WF}-{BENCH}")
    bm.to_mesh(me); bm.free()
    for role in ROLES:
        h, s, l, p = PAL[BENCH][role]
        me.materials.append(kit.mat(h, s, l, prio=p))
    for poly in me.polygons:
        poly.use_smooth = True
    me.transform(Matrix.Scale(1 / 128, 4))
    ob = bpy.data.objects.new(f"{WF}-{BENCH}", me)
    coll = bpy.data.collections.new("export"); bpy.context.scene.collection.children.link(coll); coll.objects.link(ob)
    stem = OUT / f"{WF}-{BENCH}"
    roles = [ROLES[p.material_index] for p in me.polygons]
    (OUT / f"{WF}-{BENCH}-roles.json").write_text(json.dumps(roles))
    bpy.ops.wm.save_as_mainfile(filepath=str(stem.with_suffix(".blend")))
    sys.argv = ["blender", "--", str(stem.with_suffix(".bin")), "--collection", "export", "--priority", "4"]
    runpy.run_path(str(TF / "tools/blender_export.py"), run_name="__main__")
    info = dict(workflow=WF, bench=BENCH, tris=len(me.polygons), blender=bpy.app.version_string)
    if BENCH == "cuirass":
        lab = OUT / f"{WF}-{BENCH}-labelled.bin"
        r = subprocess.run([PY, "-I", "-B", str(TF / "tools/label_armour.py"), str(stem.with_suffix(".bin")), "body", str(lab), "--sleeveless", "--quiet"],
                           capture_output=True, text=True)
        info["label"] = (r.stdout + r.stderr)[-600:]
        if r.returncode:
            raise SystemExit("label_armour failed: " + info["label"])
    (OUT / f"{WF}-{BENCH}-build.json").write_text(json.dumps(info, indent=1))
    print("BUILT", info)


main()
