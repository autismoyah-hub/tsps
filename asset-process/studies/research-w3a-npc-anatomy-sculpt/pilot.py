"""pilot.py (Blender 5.2.2, headless) - Sub-Study 4 pilot built with the Sub-Study 2 winner (P4).   STATUS: UNTESTED.
"Ashen Sand-Wyrm" (working name): a volcanic wyrm rearing out of the arena floor.
Design (Board 03 laws, all UNTESTED): ONE idea + ONE hook (a tall S-neck crowned by long swept horns); the head carried
clear of the mass on the neck (focal point: open hinged jaw, welded teeth, ember eyes); wing-claw forelimbs with raised
elbows planted WIDE on the sand (ground anchor, negative space between limbs and body); one continuous welded skin with
dorsal scutes, skull / snout / shoulder / forearm plates WELDED on (P4); detail concentrated on the head, quiet dark
rest zones on the flanks.
usage: blender -b --factory-startup --python-exit-code 1 --python pilot.py -- [OUTDIR]
writes OUTDIR/pilot.json (V, F, N, tag; game units), OUTDIR/pilot.blend"""
import sys, math, time
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sculptkit as K
from sculptkit import G

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(argv[0]) if argv else Path(__file__).resolve().parent / 'pilot'
OUT.mkdir(parents=True, exist_ok=True)
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)

N = 12                       # ring index: 0 = +x, 3 = dorsal (back of neck -> top of head), 6 = -x, 9 = ventral
SPINE = [  # (x, h, z), half width, half depth, squareness  -- a swan S: chest keel forward, neck arched back, head forward
    ((0, 0, 84), 128, 104, .35), ((0, 40, 70), 104, 88, .3), ((0, 100, 34), 92, 78, .3), ((0, 160, -4), 76, 64, .25),
    ((0, 218, -16), 56, 50, .15), ((0, 276, 6), 45, 43, .1), ((0, 330, 46), 42, 40, .1), ((0, 384, 62), 43, 41, .15),
    ((0, 428, 34), 47, 44, .2), ((0, 446, -22), 52, 41, .3), ((0, 438, -74), 45, 34, .4), ((0, 420, -124), 31, 23, .5),
    ((0, 405, -164), 18, 13, .55)]
TIP = (0, 399, -182)
HORN = [((54, 484, 22), .72), ((66, 498, 74), .6), ((72, 494, 124), .42), ((74, 482, 168), .12)]
BROW = [((50, 460, -54), .55), ((60, 470, -32), .12)]
LIMB = [((104, 150, 10), 1.15), ((172, 226, -6), 1.0), ((196, 124, -52), .88), ((202, 44, -84), .78), ((208, 10, -110), .66)]
JAW = [((0, 402, -58), .9), ((0, 386, -108), .7), ((0, 378, -144), .45)]

bm = bmesh.new(); tl = K.tag_layer(bm)
C = [G(*s[0]) for s in SPINE]; Fr = K.frames_along(C)
rings = [K.ring_pts(C[i], s[1], s[2], s[3], N, Fr[i]) for i, s in enumerate(SPINE)]
vs = K.loft(bm, rings, 'skin')
tip = bm.verts.new(G(*TIP))
for i in range(N):
    f = bm.faces.new((vs[-1][i], vs[-1][(i + 1) % N], tip)); f[tl] = 0
dorsal = [Vector(vs[a][3].co) for a in range(len(vs))]                  # dorsal line, for the scutes
fb = lambda a, i: K.face_between(vs, a, i)

# lower jaw: hinged at the throat under the skull base, extruded forward under the snout -> a real open mouth
K.extrude_path(bm, fb(8, 9), [G(*p) for p, s in JAW], [s for p, s in JAW])
# horns (the hook) and brow spikes
for side, i in ((1, 2), (-1, 3)):
    K.extrude_path(bm, fb(9, i), [G(p[0] * side, p[1], p[2]) for p, s in HORN], [s for p, s in HORN], 'horn')
for side, i in ((1, 1), (-1, 4)):
    K.extrude_path(bm, fb(10, i), [G(p[0] * side, p[1], p[2]) for p, s in BROW], [s for p, s in BROW], 'horn')
# wing-claw forelimbs: raised elbows, planted wide; three claws splayed on the sand
for side, i in ((1, 0), (-1, 5)):
    f = K.extrude_path(bm, fb(2, i), [G(p[0] * side, p[1], p[2]) for p, s in LIMB], [s for p, s in LIMB])
    ring = [lf for e in f.edges for lf in e.link_faces if lf is not f]
    for lf, (dx, dz) in zip(sorted(ring, key=lambda q: q.normal.y)[:3], ((0, -1), (side * .8, -.6), (-side * .5, -.85))):
        c = lf.calc_center_median()
        K.extrude_path(bm, lf, [c + Vector((dx * 30, dz * 30, -8)), c + Vector((dx * 52, dz * 52, -10))], [.5, .12], 'claw')
    # elbow spur: the wing-finger silhouette above the elbow
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
ob = K.new_obj('pilot', bm)
K.subdivide(ob, crease_deg=40, crease=0.7, where=lambda m: m.z > 372 and abs(m.x) < 90)   # crisp head, round limbs

# ------------------------------------------------------------------ welded armour (P4) on the subdivided quad surface
bm = bmesh.new(); bm.from_mesh(ob.data); bm.normal_update(); tl = K.tag_layer(bm)
cen = lambda f: f.calc_center_median()
D = np.array([list(p) for p in dorsal])


def along(p):
    """(distance to the dorsal line, arc parameter, dorsal direction there)"""
    best = (1e9, 0, Vector((0, 0, 1)))
    s0 = 0.0
    for a in range(len(D) - 1):
        A, B = Vector(D[a]), Vector(D[a + 1]); ab = B - A; L = ab.length
        t = max(0, min(1, (p - A).dot(ab) / (L * L)))
        d = (p - (A + ab * t)).length
        if d < best[0]:
            ctr = C[a].lerp(C[a + 1], t); best = (d, s0 + t * L, ((A + ab * t) - ctr).normalized())
        s0 += L
    return best


info = {f: along(cen(f)) for f in bm.faces if f[tl] == 0}
# dorsal scutes: alternate bands along the back of the neck (s ~ 150 .. 470), then one skull plate and one snout plate
bands = [(40 + 30 * k, 40 + 30 * k + 21) for k in range(15)]
for lo, hi in bands:
    sel = [f for f, (d, s, dd) in info.items() if f.is_valid and lo <= s < hi and d < 26 and f.normal.dot(dd) > 0.55]
    K.plate(bm, sel, 6, 2.5)
for k in range(7):
    lo, hi = 70 + 34 * k, 70 + 34 * k + 22
    sel = [f for f in bm.faces if f.is_valid and f[tl] == 0 and lo < cen(f).z < hi and cen(f).y < -20 and abs(cen(f).x) < 30 and f.normal.y < -0.6]
    for g in K.plate(bm, sel, 3, 1.5, 'belly', 'belly', lift=0.5): pass
sk = [f for f, (d, s, dd) in info.items() if f.is_valid and f[tl] == 0 and -110 < cen(f).y < -10 and cen(f).z > 438 and f.normal.z > 0.5]
K.plate(bm, sk, 5, 3)
sn = [f for f in bm.faces if f.is_valid and f[tl] == 0 and -168 < cen(f).y < -116 and cen(f).z > 410 and f.normal.z > 0.55]
K.plate(bm, sn, 4, 2.5)
for side in (1, -1):
    sh = [f for f in bm.faces if f.is_valid and f[tl] == 0 and 60 < side * cen(f).x < 112 and 140 < cen(f).z < 215 and -30 < cen(f).y < 40
          and f.normal.z > 0.45]
    K.plate(bm, sh, 5, 2.5)
bm.normal_update()
# mouth, teeth, eyes, throat (tags for the paint rule)
for f in bm.faces:
    c = cen(f)
    if f[tl] == 0 and c.y < -48 and 384 < c.z < 414 and abs(c.x) < 30 and f.normal.z < -0.4: f[tl] = K.TAGS.index('mouth')
    if f[tl] == 0 and c.y < -52 and 374 < c.z < 402 and abs(c.x) < 30 and f.normal.z > 0.4: f[tl] = K.TAGS.index('mouth')
    if f[tl] == 0 and any((c - G(s * 41, 436, -88)).length < 9 for s in (1, -1)): f[tl] = K.TAGS.index('eye')
upper = sorted([f for f in bm.faces if f[tl] == K.TAGS.index('mouth') and f.normal.z < -0.4 and 14 < abs(cen(f).x) < 28], key=lambda f: cen(f).y)
lower = sorted([f for f in bm.faces if f[tl] == K.TAGS.index('mouth') and f.normal.z > 0.4 and 10 < abs(cen(f).x) < 26], key=lambda f: cen(f).y)
for row, dz in ((upper, -13), (lower, 11)):
    for f in row[::2][:10]:
        if not f.is_valid: continue
        c = cen(f); K.extrude_path(bm, f, [c + Vector((0, 0, dz))], [.15], 'tooth')
bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
bm.to_mesh(ob.data); bm.free()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'pilot.blend'))
n = K.export_json(ob, OUT / 'pilot.json', dict(name='Ashen Sand-Wyrm (W3-A pilot)'))   # no timing in the file: byte-identical re-runs
print(f'pilot: {n} tris  {time.time() - t0:.1f}s')
