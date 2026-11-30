"""paradigms.py (Blender 5.2.2, headless) - Sub-Study 2: four 3D authoring paradigms on two anatomical targets.
STATUS: UNTESTED.  Nothing built here is accepted; the owner judges the renders.

usage: blender -b --factory-startup --python-exit-code 1 --python paradigms.py -- TARGET PARADIGM [OUTDIR]
  TARGET   A = draconic skull + sweeping S neck + wing joint (vs Vorkath)
           B = armoured humanoid bust: helm, neck, shoulders, upper chest (vs Sol Heredit / Vardorvis)
  PARADIGM p1 = procedural bmesh lofting (rings bridged into tubes, cone thorns, fan plates laid ON the body): the way
                Vaelgor v3 and Kaelith v5 were authored
           p2 = metaball volume -> voxel remesh -> smooth -> geometric crease-sharpen -> collapse decimate to budget
           p3 = one quad control cage (rings of 8 locked to the spec's front / side / top extents, horns / jaw / limbs
                EXTRUDED from the cage so it stays one welded skin) -> Catmull-Clark level 1 with edge creases ->
                triangulate (no decimation: the cage size sets the budget)
           p4 = p3 base + fitted, welded armour plates: face regions of the base extruded outward 5-7 u (the step wall
                is welded to the base: no air gap) with an inset trim ridge; the base under a plate is replaced, not kept
Writes OUTDIR/<T>-<P>.json : V (x, h, z) game units, F, N (outward face normals), tag per face, timing, and
OUTDIR/<T>-<P>.blend.  The same paint rule (paint.py, geometric only) is applied afterwards to every paradigm.
Coordinates: Blender X = game x, Blender Y = game z (front = -Y), Blender Z = height; 1 Blender unit = 1 game unit.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, math, time
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
TARGET, PAR = argv[0].upper(), argv[1].lower()
OUT = Path(argv[2]) if len(argv) > 2 else Path(_AP.fix(r'<ROOT>/studies/research-w3a-npc-anatomy-sculpt/work/paradigms'))
OUT.mkdir(parents=True, exist_ok=True)
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
TAGS = ['skin', 'horn', 'plate', 'rim', 'membrane', 'claw']

# ------------------------------------------------------------------------------------------------ shared design spec
def G(x, h, z): return Vector((x, z, h))          # game (x, h, z) -> Blender


def catmull(pts, n):
    P = [np.array(p, float) for p in pts]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        for k in range(n):
            t = k / n
            a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
            out.append(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(P[-2])
    return np.array(out)


if TARGET == 'A':
    # head-neck axis from snout tip to chest base: (x, h, z), half width, half height, cross-section squareness
    AXIS = [((0, 262, -268), 13, 9, 0.6), ((0, 272, -220), 24, 17, 0.55), ((0, 286, -165), 36, 28, 0.45),
            ((0, 296, -118), 42, 37, 0.35), ((0, 284, -72), 30, 31, 0.2), ((0, 252, -38), 27, 29, 0.15),
            ((0, 214, 0), 31, 33, 0.15), ((0, 184, 52), 52, 50, 0.2), ((0, 150, 105), 68, 60, 0.25),
            ((0, 112, 150), 74, 62, 0.25)]
    JAW = [((0, 252, -124), 34, 11), ((0, 247, -180), 25, 8), ((0, 243, -238), 13, 5)]
    HORN = [((32, 318, -112), 11), ((46, 336, -62), 8), ((56, 344, -14), 5), ((60, 346, 26), 1.2)]
    BROW = [(30, 310, -152), (37, 306, -128)]
    WING = [((60, 168, 108), 21), ((128, 250, 140), 15), ((150, 186, 222), 10), ((158, 150, 262), 4)]
    THORNS = [(-40, 0.5), (0, 0.45), (52, 0.4)]                   # z of dorsal thorns along the neck, size
    BUDGET = 1400
else:
    AXIS = [((0, 40, 0), 70, 42, 0.45), ((0, 92, -2), 80, 48, 0.45), ((0, 138, 0), 84, 45, 0.5),
            ((0, 166, 2), 56, 36, 0.4), ((0, 182, 4), 22, 22, 0.1), ((0, 200, 2), 27, 30, 0.2),
            ((0, 224, 0), 33, 36, 0.3), ((0, 248, 2), 29, 31, 0.3), ((0, 262, 4), 14, 15, 0.2)]
    ARM = [((80, 146, 4), 30), ((98, 104, 6), 27), ((106, 62, 8), 23)]
    BUDGET = 1400

# ------------------------------------------------------------------------------------------------ mesh helpers
def new_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def tag_layer(bm):
    return bm.faces.layers.int.get('tag') or bm.faces.layers.int.new('tag')


def ring_pts(c, w, h, sq, n, frame):
    """superellipse-ish ring of n points around centre c in the plane (u, v)."""
    u, v = frame
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        e = 2.0 / (1.0 + 2.5 * sq)                              # sq 0 = ellipse, 1 = boxy
        x = math.copysign(abs(ca) ** e, ca) * w; y = math.copysign(abs(sa) ** e, sa) * h
        pts.append(c + u * x + v * y)
    return pts


def frames_along(centres, up=(0, 0, 1)):
    C = [Vector(c) for c in centres]
    out = []
    for i in range(len(C)):
        t = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized()
        u = Vector((1, 0, 0)) - t * t.x; u.normalize()
        v = t.cross(u).normalized()
        if v.z < 0: v = -v
        out.append((u, v))
    return out


def loft(bm, rings, tag, cap0=True, cap1=True):
    tl = tag_layer(bm)
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            f = bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])); f[tl] = TAGS.index(tag)
    if cap0:
        f = bm.faces.new(vs[0][::-1]); f[tl] = TAGS.index(tag)
    if cap1:
        f = bm.faces.new(vs[-1]); f[tl] = TAGS.index(tag)
    return vs


def cone(bm, base_c, base_r, tip, tag, n=6):
    tl = tag_layer(bm)
    base_c, tip = Vector(base_c), Vector(tip)
    d = (tip - base_c).normalized(); u = d.orthogonal().normalized(); v = d.cross(u)
    ring = [bm.verts.new(base_c + base_r * (math.cos(2 * math.pi * i / n) * u + math.sin(2 * math.pi * i / n) * v)) for i in range(n)]
    t = bm.verts.new(tip)
    for i in range(n):
        f = bm.faces.new((ring[i], ring[(i + 1) % n], t)); f[tl] = TAGS.index(tag)
    f = bm.faces.new(ring[::-1]); f[tl] = TAGS.index(tag)


def fan_plate(bm, outline, centre, tag, lift=0.0, normal=None):
    """a folded plate as Kaelith v5 builds them: an outline ring fanned to a raised centre, laid ON the body."""
    tl = tag_layer(bm)
    ring = [bm.verts.new(Vector(p)) for p in outline]; c = bm.verts.new(Vector(centre))
    for i in range(len(ring)):
        f = bm.faces.new((ring[i], ring[(i + 1) % len(ring)], c)); f[tl] = TAGS.index(tag)
    f = bm.faces.new(ring[::-1]); f[tl] = TAGS.index(tag)


def tube_path(pts_r, n, tag, bm, sq=0.0):
    C = [Vector(G(*p)) for p, r in pts_r]
    F = frames_along(C)
    rings = [ring_pts(C[i], r, r, sq, n, F[i]) for i, (p, r) in enumerate(pts_r)]
    return loft(bm, rings, tag)


def mirror_x(p): return (-p[0], p[1], p[2])

# ------------------------------------------------------------------------------------------------ P1 procedural
def build_p1():
    bm = bmesh.new()
    if TARGET == 'A':
        # skull + neck: one dense loft of elliptical rings at uniform spacing (accordion), 8 sides
        cs = catmull([a[0] for a in AXIS], 5)
        prof = lambda k: np.interp(np.linspace(0, len(AXIS) - 1, len(cs))[k], range(len(AXIS)), [a[k2] for a in AXIS]) if False else None
        idx = np.linspace(0, len(AXIS) - 1, len(cs))
        W_ = np.interp(idx, range(len(AXIS)), [a[1] for a in AXIS]); H_ = np.interp(idx, range(len(AXIS)), [a[2] for a in AXIS])
        Q_ = np.interp(idx, range(len(AXIS)), [a[3] for a in AXIS])
        C = [G(*p) for p in cs]; Fr = frames_along(C)
        loft(bm, [ring_pts(C[i], W_[i], H_[i], Q_[i], 10, Fr[i]) for i in range(len(C))], 'skin')
        # jaw: separate tube under the skull
        tube_path([(p, w) for p, w, h in JAW], 6, 'skin', bm, 0.3)
        # horns and brow: cones stuck into the skull
        for s in (1, -1):
            for (p, r), (q, _) in zip(HORN, HORN[1:]):
                cone(bm, G(p[0] * s, p[1], p[2]), r, G(q[0] * s, q[1], q[2]), 'horn', 5)
            for b in BROW: cone(bm, G(b[0] * s, b[1] - 6, b[2]), 9, G(b[0] * s * 1.25, b[1] + 8, b[2] + 6), 'horn', 4)
            wing = [((p[0] * s, p[1], p[2]), r) for p, r in WING]
            tube_path(wing, 4, 'skin', bm, 0.9)               # box-section wing arm
            cone(bm, G(*wing[-1][0]), 5, G(wing[-1][0][0] + 4 * s, wing[-1][0][1] - 40, wing[-1][0][2] + 30), 'claw', 4)
        # dorsal thorn shards along the neck (as Vaelgor's spikes)
        for z, sc in THORNS + [(-90, .35), (-10, .4), (25, .45), (80, .5), (120, .5)]:
            k = int(np.argmin([abs(c[2] - z) for c in cs])); c = cs[k]
            top = (c[0], c[1] + H_[k] * 0.92, c[2])
            cone(bm, G(*top), 10 * sc + 4, G(top[0], top[1] + 40 * sc, top[2] + 22 * sc), 'horn', 4)
    else:
        cs = catmull([a[0] for a in AXIS], 3)
        idx = np.linspace(0, len(AXIS) - 1, len(cs))
        W_ = np.interp(idx, range(len(AXIS)), [a[1] for a in AXIS]); H_ = np.interp(idx, range(len(AXIS)), [a[2] for a in AXIS])
        Q_ = np.interp(idx, range(len(AXIS)), [a[3] for a in AXIS])
        C = [G(*p) for p in cs]
        Fr = [(Vector((1, 0, 0)), Vector((0, 1, 0)))] * len(C)
        loft(bm, [ring_pts(C[i], W_[i], H_[i], Q_[i], 14, Fr[i]) for i in range(len(C))], 'skin')
        for s in (1, -1):
            tube_path([((p[0] * s, p[1], p[2]), r) for p, r in ARM], 10, 'skin', bm, 0.2)
            # pauldron: fan plate laid over the shoulder, 3 u above it (the Kaelith way)
            out = [G(s * (60 + 34 * math.cos(a)), 160 + 26 * math.sin(a) * 0.9, 4 + 40 * math.sin(a) * 0.2 + 30 * math.cos(a) * 0) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
            out = [G(s * (82 + 36 * math.cos(a)), 150 + 18 * math.sin(a), 4 + 46 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)[:-1]]
            fan_plate(bm, [o + Vector((0, 0, 14 + 8 * (1 - abs((o.x - s * 82) / 36)))) for o in out], G(s * 86, 186, 4), 'plate')
            cone(bm, G(s * 92, 178, 4), 10, G(s * 118, 214, 10), 'horn', 4)     # pauldron spike
        # helm: separate shell 3 u off the head + a visor fan plate in front + crest plate
        hc = [((0, 196, 2), 31, 33), ((0, 214, 1), 37, 39), ((0, 234, 1), 37, 39), ((0, 254, 2), 31, 33), ((0, 268, 4), 16, 17)]
        loft(bm, [ring_pts(G(*p), w, d, 0.3, 10, (Vector((1, 0, 0)), Vector((0, 1, 0)))) for p, w, d in hc], 'plate')
        vis = [G(x, h, -40) for x, h in ((-30, 236), (-24, 214), (-10, 200), (10, 200), (24, 214), (30, 236), (0, 240))]
        fan_plate(bm, vis, G(0, 220, -48), 'plate')
        crest = [G(0, h, z) for h, z in ((262, -20), (290, -6), (296, 20), (280, 40), (266, 30))]
        fan_plate(bm, [c + Vector((3, 0, 0)) for c in crest], G(0, 278, 12), 'plate')
        # breastplate: fan plate laid over the chest
        bp = [G(x, h, -50) for x, h in ((-62, 150), (-70, 100), (-50, 56), (0, 46), (50, 56), (70, 100), (62, 150), (0, 160))]
        fan_plate(bm, bp, G(0, 110, -62), 'plate')
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    return new_obj(f'{TARGET}-p1', bm)

# ------------------------------------------------------------------------------------------------ P2 metaballs
def build_p2():
    mb = bpy.data.metaballs.new('mb'); mb.resolution = 4.0; mb.render_resolution = 4.0; mb.threshold = 0.6
    ob = bpy.data.objects.new('mb', mb); bpy.context.scene.collection.objects.link(ob)

    def ball(p, rx, ry=None, rz=None, kind='ELLIPSOID', stiff=2.0):
        e = mb.elements.new(); e.type = kind; e.co = G(*p); e.stiffness = stiff
        ry = ry or rx; rz = rz or rx; R = max(rx, ry, rz)
        e.radius = R; e.size_x, e.size_y, e.size_z = rx / R, ry / R, rz / R      # size_* are ratios (clamped)
        return e

    def chain(pts_r, step=8, k=1.0):
        for (p, r), (q, r2) in zip(pts_r, pts_r[1:]):
            p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); n = max(int(L / step), 1)
            for i in range(n):
                t = i / n; ball(tuple(p + (q - p) * t), (r + (r2 - r) * t) * k)
    if TARGET == 'A':
        cs = catmull([a[0] for a in AXIS], 4)
        idx = np.linspace(0, len(AXIS) - 1, len(cs))
        W_ = np.interp(idx, range(len(AXIS)), [a[1] for a in AXIS]); H_ = np.interp(idx, range(len(AXIS)), [a[2] for a in AXIS])
        for c, w, h in zip(cs, W_, H_): ball(tuple(c), w * 1.05, h * 0.9, h * 1.05)
        for (p, w, h) in JAW: ball((p[0], p[1] + 6, p[2]), w, 18, h * 1.6)
        for s in (1, -1):
            chain([((p[0] * s, p[1], p[2]), r * 1.2) for p, r in HORN], 6)
            for b in BROW: ball((b[0] * s, b[1], b[2]), 12, 12, 8)
            chain([((p[0] * s, p[1], p[2]), r * 1.25) for p, r in WING], 8)
        for z, sc in THORNS:
            k = int(np.argmin([abs(c[2] - z) for c in cs])); c = cs[k]
            ball((c[0], c[1] + H_[k], c[2] + 6), 7, 12, 16)
    else:
        cs = catmull([a[0] for a in AXIS], 4)
        idx = np.linspace(0, len(AXIS) - 1, len(cs))
        W_ = np.interp(idx, range(len(AXIS)), [a[1] for a in AXIS]); H_ = np.interp(idx, range(len(AXIS)), [a[2] for a in AXIS])
        for c, w, h in zip(cs, W_, H_): ball(tuple(c), w * 0.95, h * 0.95, 16)
        for s in (1, -1):
            chain([((p[0] * s, p[1], p[2]), r * 1.25) for p, r in ARM], 6)
            ball((s * 62, 146, 2), 34, 30, 30)                       # deltoid connector (metaballs only merge when they overlap)
            ball((s * 86, 160, 4), 40, 36, 24)                       # pauldron mass
            ball((s * 104, 186, 8), 8, 8, 16)                        # pauldron spike nub
        ball((0, 228, 0), 40, 40, 44)                                # helm dome
        ball((0, 222, -32), 26, 10, 20)                              # visor
        for z in (-12, 8, 26): ball((0, 270, z), 5, 12, 12)          # crest
        ball((0, 108, -40), 60, 14, 50)                              # breastplate
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    mo = bpy.data.objects.new(f'{TARGET}-p2', me); bpy.context.scene.collection.objects.link(mo)
    bpy.data.objects.remove(ob)
    bpy.context.view_layer.objects.active = mo
    m = mo.modifiers.new('vox', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = 3.0; m.use_smooth_shade = True
    m = mo.modifiers.new('sm', 'LAPLACIANSMOOTH'); m.iterations = 4; m.lambda_factor = 0.6
    apply_all(mo)
    sharpen(mo, 0.6, 2)
    # cut the open bottom (chest base) like the other paradigms
    bm = bmesh.new(); bm.from_mesh(mo.data)
    zmin = (112 if TARGET == 'A' else 40) + 2
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < zmin for v in f.verts)], context='FACES')
    bm.to_mesh(mo.data); bm.free()
    tris = sum(len(p.vertices) - 2 for p in mo.data.polygons)
    m = mo.modifiers.new('dec', 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.ratio = min(1.0, BUDGET / max(tris, 1))
    m.use_collapse_triangulate = True
    apply_all(mo)
    bm = bmesh.new(); bm.from_mesh(mo.data); bmesh.ops.triangulate(bm, faces=bm.faces[:])
    tl = tag_layer(bm)
    for f in bm.faces: f[tl] = 0
    bm.to_mesh(mo.data); bm.free()
    return mo


def apply_all(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); old = ob.data; ob.data = me; bpy.data.meshes.remove(old)


def sharpen(ob, k, it):
    """geometric unsharp mask: push each vertex away from its neighbours' mean (emulates flatten/pinch brushes, which
    need a window context): crisper plane changes on a blobby voxel surface."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for _ in range(it):
        co = {v: v.co.copy() for v in bm.verts}
        for v in bm.verts:
            if not v.link_edges: continue
            m = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
            v.co = co[v] + (co[v] - m) * k * 0.5
    bm.to_mesh(ob.data); bm.free()

# ------------------------------------------------------------------------------------------------ P3 cage + subdiv
def place_face(f, tgt, sc):
    """move an extruded face to tgt, rotated so it faces its direction of travel (a ring across the limb)."""
    c = f.calc_center_median(); n = f.normal.copy()
    d = (tgt - c); d = d.normalized() if d.length > 1e-6 else n
    q = n.rotation_difference(d)
    for v in f.verts: v.co = tgt + q @ ((v.co - c) * sc)


def cage_A(bm):
    tl = tag_layer(bm)
    C = [G(*a[0]) for a in AXIS]; Fr = frames_along(C)
    n = 8
    rings = [ring_pts(C[i], a[1], a[2], a[3], n, Fr[i]) for i, a in enumerate(AXIS)]
    # ring index: 0 = +x (side), 2 = up, 4 = -x, 6 = down  (v points up)
    vs = loft(bm, rings, 'skin', cap0=False, cap1=False)
    tip = bm.verts.new(G(0, 260, -282))
    for i in range(n):
        f = bm.faces.new((vs[0][(i + 1) % n], vs[0][i], tip)); f[tl] = 0
    # remove the bottom cap: open at the chest base, like a bust
    faces_between = lambda a, i: next(f for f in set(vs[a][i].link_faces) & set(vs[a][(i + 1) % n].link_faces) & set(vs[a + 1][i].link_faces))
    # jaw: extrude the two lower faces under stations 1-3 downward / forward
    jaw = [faces_between(a, i) for a in (1, 2) for i in (5, 6)]
    r = bmesh.ops.extrude_face_region(bm, geom=jaw)
    nv = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    for v in nv: v.co += Vector((0, -4, -16))
    for v in nv: v.co.x *= 0.85
    # horns: extrude the upper-side face of station 3-4 on each side along the horn path
    for side, fi in ((1, 1), (-1, 3)):
        f = faces_between(3, fi)
        for (p, r), k in zip(HORN[1:], range(3)):
            res = bmesh.ops.extrude_discrete_faces(bm, faces=[f]); f = res['faces'][0]
            place_face(f, G(p[0] * side, p[1], p[2]), 0.62 if k < 2 else 0.25)
            f[tl] = TAGS.index('horn')
            for e in f.edges:
                for lf in e.link_faces: lf[tl] = TAGS.index('horn')
        # brow ridge: pull the upper-side verts of stations 2-3 up/out
        for a in (2, 3):
            v = vs[a][1 if side == 1 else 3]; v.co += Vector((side * 4, -2, 9))
        # wing: extrude the side face of stations 7-8 along the wing path
        f = faces_between(7, 0 if side == 1 else 4)
        for (p, r), k in zip(WING[1:], range(3)):
            res = bmesh.ops.extrude_discrete_faces(bm, faces=[f]); f = res['faces'][0]
            place_face(f, G(p[0] * side, p[1], p[2]), [0.75, 0.6, 0.35][k])
    # dorsal ridge: lift the top verts of the neck stations into a crest line
    for a, lift in ((4, 10), (5, 12), (6, 12), (7, 10)):
        vs[a][2].co.z += lift
    return vs


def cage_B(bm):
    tl = tag_layer(bm)
    C = [G(*a[0]) for a in AXIS]
    n = 10
    Fr = [(Vector((1, 0, 0)), Vector((0, 1, 0)))] * len(C)
    rings = [ring_pts(C[i], a[1], a[2], a[3], n, Fr[i]) for i, a in enumerate(AXIS)]
    vs = loft(bm, rings, 'skin', cap0=False, cap1=False)
    top = bm.verts.new(G(0, 268, 4))
    for i in range(n):
        f = bm.faces.new((vs[-1][i], vs[-1][(i + 1) % n], top)); f[tl] = 0
    fb = lambda a, i: next(f for f in set(vs[a][i].link_faces) & set(vs[a][(i + 1) % n].link_faces) & set(vs[a + 1][i].link_faces))
    # arms: extrude the side faces of station 1-2 (ring idx 0 = +x, 5 = -x) down the arm path (deltoid flows into arm)
    for side, fi in ((1, 0), (-1, 4)):
        f = fb(1, fi if side == 1 else 5 - 1)
        for (p, r), k in zip(ARM, range(3)):
            res = bmesh.ops.extrude_discrete_faces(bm, faces=[f]); f = res['faces'][0]
            place_face(f, G(p[0] * side, p[1], p[2]), [1.15, 1.0, 0.9][k])
    # face: brow ridge and nose / jaw shaping on the head stations (front = -Y = ring idx 7 / 8 region for n=10)
    front = [i for i in range(n) if ring_pts(Vector(), 1, 1, 0, n, Fr[0])[i].y < -0.5]
    for a, dz in ((5, -4), (6, -6), (7, -3)):
        for i in front: vs[a][i].co.y += dz
    for i in front: vs[6][i].co.z += 3
    # shoulders: lift the ring-2 side verts into a deltoid / trapezius slope
    for i in range(n):
        p = vs[2][i].co
        if abs(p.x) > 50: p.z += 10
        if abs(p.x) < 30: p.z += 6
    return vs


def build_p3(name=None, keep_bm=False):
    bm = bmesh.new()
    (cage_A if TARGET == 'A' else cage_B)(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = new_obj(name or f'{TARGET}-p3', bm)
    # creases: edges with a dihedral > 40 deg on the cage keep their fold through the subdivision
    bm = bmesh.new(); bm.from_mesh(ob.data)
    cr = bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(40): e[cr] = 0.7
    bm.to_mesh(ob.data); bm.free()
    m = ob.modifiers.new('sub', 'SUBSURF'); m.levels = 1; m.render_levels = 1; m.quality = 3
    apply_all(ob)
    return ob


def finish_tris(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(ob.data); bm.free()

# ------------------------------------------------------------------------------------------------ P4 base + welded plates
def plate(bm, faces, depth, inset, tag_plate, tag_rim, layers=1):
    """extrude a face region outward by `depth` (step wall welded to the base), then inset a trim band and raise it."""
    tl = tag_layer(bm)
    faces = [f for f in faces if f.is_valid]
    if not faces: return []
    for k in range(layers):
        r = bmesh.ops.extrude_face_region(bm, geom=faces)
        nf = [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]
        nv = list({v for f in nf for v in f.verts})
        nrm = {v: v.normal.copy() for v in nv}
        for v in nv: v.co += nrm[v] * depth
        for f in nf: f[tl] = TAGS.index(tag_plate)
        for e in {e for f in nf for e in f.edges}:
            for lf in e.link_faces:
                if lf not in nf: lf[tl] = TAGS.index(tag_plate)
        faces = nf
        bm.normal_update()
    ins = bmesh.ops.inset_region(bm, faces=faces, thickness=inset, depth=0.0)
    for f in ins['faces']: f[tl] = TAGS.index(tag_rim)
    rimv = {v for f in ins['faces'] for v in f.verts} - {v for f in faces for v in f.verts}
    bm.normal_update()
    for f in faces:
        for v in f.verts: v.co += v.normal * 1.5
    return faces


def build_p4():
    ob = build_p3(f'{TARGET}-p4')            # plates are cut on the QUAD surface, then triangulated once
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.normal_update()
    tl = tag_layer(bm)
    cen = lambda f: f.calc_center_median()
    if TARGET == 'A':
        # skull plate: the top of the skull from the brow back to the skull base
        sk = [f for f in bm.faces if f[tl] == 0 and -175 < cen(f).y < -95 and f.normal.z > 0.55 and abs(cen(f).x) < 34]
        plate(bm, sk, 5, 3, 'plate', 'rim')
        # snout plate
        sn = [f for f in bm.faces if f.is_valid and f[tl] == 0 and -262 < cen(f).y < -190 and f.normal.z > 0.6 and abs(cen(f).x) < 18]
        plate(bm, sn, 4, 2.5, 'plate', 'rim')
        # neck scutes: dorsal faces in bands along the neck, every other band
        for z0 in (-70, -30, 10, 50, 92):
            sc = [f for f in bm.faces if f.is_valid and f[tl] == 0 and z0 < cen(f).y < z0 + 22 and f.normal.z > 0.45 and abs(cen(f).x) < 24]
            plate(bm, sc, 5, 2.5, 'plate', 'rim')
        # wing-joint plate over the shoulder
        for s in (1, -1):
            sh = [f for f in bm.faces if f.is_valid and f[tl] == 0 and s * cen(f).x > 52 and 90 < cen(f).y < 160 and cen(f).z > 150 and s * f.normal.x > 0.2]
            plate(bm, sh, 6, 3, 'plate', 'rim')
    else:
        # helm: everything above the jaw line on the head becomes a plate shell (welded), the face band stays recessed
        hm = [f for f in bm.faces if f[tl] == 0 and cen(f).z > 214 and not (cen(f).y < -20 and 212 < cen(f).z < 232)]
        plate(bm, hm, 5, 2.5, 'plate', 'rim')
        cheek = [f for f in bm.faces if f.is_valid and f[tl] == 0 and 188 < cen(f).z < 214 and abs(cen(f).x) > 12 and cen(f).y < 10]
        plate(bm, cheek, 4, 2, 'plate', 'rim')
        for s in (1, -1):
            pa = [f for f in bm.faces if f.is_valid and f[tl] == 0 and s * cen(f).x > 52 and cen(f).z > 118 and f.normal.z > -0.2]
            plate(bm, pa, 7, 3, 'plate', 'rim')
        bp = [f for f in bm.faces if f.is_valid and f[tl] == 0 and cen(f).y < -20 and 52 < cen(f).z < 156 and abs(cen(f).x) < 60]
        plate(bm, bp, 5, 3, 'plate', 'rim')
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(ob.data); bm.free()
    return ob


# ------------------------------------------------------------------------------------------------ run + export
ob = {'p1': build_p1, 'p2': build_p2, 'p3': build_p3, 'p4': build_p4}[PAR]()
if PAR == 'p3': finish_tris(ob)
bm = bmesh.new(); bm.from_mesh(ob.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.5)
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=0.3)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bm.normal_update()
tl = tag_layer(bm)
V = [(v.co.x, v.co.z, v.co.y) for v in bm.verts]
for i, v in enumerate(bm.verts): v.index = i
F, N, T = [], [], []
for f in bm.faces:
    if f.calc_area() < 1e-3: continue
    F.append([v.index for v in f.verts]); N.append((f.normal.x, f.normal.z, f.normal.y)); T.append(TAGS[f[tl]])
bm.to_mesh(ob.data); bm.free()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f'{TARGET}-{PAR}.blend'))
(OUT / f'{TARGET}-{PAR}.json').write_text(json.dumps(dict(target=TARGET, paradigm=PAR, V=V, F=F, N=N, tag=T,
                                                          seconds=round(time.time() - t0, 2), blender=bpy.app.version_string)))
print(f'{TARGET}-{PAR}: {len(V)} verts {len(F)} tris  {time.time() - t0:.1f}s')
