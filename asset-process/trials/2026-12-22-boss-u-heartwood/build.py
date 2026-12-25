"""The Heartwood: the heart tree of a petrified forest. A stone trunk split from crown to crotch; the split is its
mouth, the last living amber beats in it, and each half has its own eye, arm and leg, so that it can come apart.
Build: python <kit>/osrs.py build .   (build.py makes model.bin and runs clips.py)"""
import math, os, sys
import numpy as np
from osrskit.sculpt import Skin
import time
T0 = time.time()
from osrskit.colour import hsl as h
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rigdef import rig

# paints: petrified bark (stone, main), cut wood (agate bands, second), pale splinters, amber
PAINT = dict(SOIL=h(3,2,22), SOIL2=h(2,2,16), SOIL3=h(4,2,28), BARK=h(7,1,31), BARK2=h(0,0,26), BARK3=h(6,1,40), KNOT=h(3,1,14),
             FANG=h(7,1,66), FANG2=h(6,1,50),
             CREAM=h(7,3,70), CREAM2=h(6,3,56), OCH=h(5,5,44), RUST=h(2,5,32), PLUM=h(58,2,27),
             AMB=h(6,7,60), AMB2=h(8,7,82), AMBD=h(4,7,46), AMBD2=h(5,7,52), DARK=h(3,2,9), CORE=h(3,1,18), CORE2=h(3,1,26))
globals().update(PAINT)
MID, MID2 = h(5,1,27), h(5,1,23)                          # the steps between the grey trunk and the brown boughs
HEAD = dict(crook=[0]*9, drop={1: 0, -1: 0}, shut={1: 0., -1: 0.}, teeth={1: [(1, 54, 0), (3, 58, 0), (5, 22, 0)], -1: [(2, 64, 0), (4, 46, 0), (0, 26, 0)]})
exec(open(os.path.join(HERE, 'head.py')).read()) if os.path.exists(os.path.join(HERE, 'head.py')) else None

s = Skin()
s.glow('body', 0)                                       # every face has a face label, so the dead halves can fade

# ------------------------------------------------------------------ the two halves
# label, up, gap (half the split), half width, front depth, back depth, centre (back), ridge of this row
ROWS = [('trunk', 166,  3,  86,  70,  74,  16),
        ('trunk', 204,  9,  98,  86,  82,  12),
        ('trunk', 262, 46,  80,  86,  78,   0),
        ('trunk', 325, 62,  88,  96,  86, -12),
        ('top',   384, 36, 128, 108, 102, -24),
        ('top',   440, 14, 150, 112, 114, -36),
        ('top',   506, 20, 134, 112, 106, -52),
        ('top',   552, 32, 108,  84,  88, -62),
        ('top',   592, 44,  86,  62,  66, -66)]
ANG  = [-90, -66, -44, -22, 0, 24, 48, 70, 90]
BUMP = [1.0, 1.08, .92, 1.09, .95, 1.09, .92, 1.06, 1.0]
STRIP = ['BARK3', 'BARK', 'BARK', 'BARK', 'BARK', 'BARK2', 'BARK', 'BARK']
JAG = {1:  [4, 104, -20, 6, -22, 70, -18, 2, -8, 0, -30, 0],
       -1: [0, 14, -18, 90, -16, -6, -22, 44, -6, 0, -26, 0]}


def half_loop(q, r):
    lab, u, g, W, F, B, zc = ROWS[r]
    pts = []
    for a, m in zip(ANG, BUMP):
        c, sn = math.cos(math.radians(a)), math.sin(math.radians(a))
        x = g + W * max(0, c) ** .75 * m
        z = zc + (F if a < 0 else B) * sn * (m if abs(a) < 80 else 1)
        pts.append([x, u, z])
    pts += [[g + 12, u, zc + B * .56], [g + 24, u, zc], [g + 12, u, zc - F * .56]]
    return lab, pts


halves = {}
for q in (1, -1):
    rows = []
    for r in range(len(ROWS)):
        lab, pts = half_loop(q, r)
        if r == 6:                                                    # the brow hangs over the eye
            for k, d in ((0, 10), (1, 16), (2, 12)): pts[k][2] -= d; pts[k][1] += 4
        if r == 5:
            for k in (1, 2): pts[k][2] += 4
        if r == 8:
            for k in range(12): pts[k][1] += JAG[q][k]
        if r in (5, 6):
            for k in (0, 1, 2): pts[k][1] -= HEAD['drop'][q]
        s.part(f'trunk{q}', f'{lab}{q}')
        rows.append([s.v(q * p[0] + (HEAD['crook'][r] if k in (0, 8, 9, 10, 11) else HEAD['crook'][r] * .4 if k == 1 else 0), p[1], p[2]) for k, p in enumerate(pts)])
    halves[q] = rows

for q in (1, -1):
    R = halves[q]
    holes = {(5, 0), (5, 1),                        # eye
             (4, 3), (4, 4),                        # arm
             (5, 5), (5, 6),                        # back bough
             (2, 5), (2, 6), (3, 5), (3, 6)}        # the knot on the back
    for r in range(len(R) - 1):
        lab = ROWS[r][0]
        s.part(f'trunk{q}', f'{lab}{q}')
        for k in range(12):
            if (r, k) in holes: continue
            j = (k + 1) % 12
            if k < 8: col = PAINT[STRIP[k]] if r > 0 else MID if k % 2 else BARK
            else:
                inner = [('OCH', 'RUST', 'RUST', 'CREAM2'), ('RUST', 'DARK', 'DARK', 'OCH')]
                col = PAINT[inner[1 if r in (1, 2, 3) else 0][k - 8]]
            s.quad(R[r][k], R[r][j], R[r + 1][j], R[r + 1][k], col, turn=(k + r) % 2)

    # ---- the broken crown: a saw-face of agate rings, seen from the play camera
    top = R[-1]; lab = f'top{q}'; s.part(f'crown{q}', lab)
    lab_, u, g, W, F, B, zc = ROWS[-1]
    mid = np.array([q * (g + W * .48), u, zc], float)
    def ring_in(f, du):
        return [s.v(*(mid + (np.array(s.P[i], float) - mid) * [f, 0, f] + [0, du + (s.P[i][1] - u) * f * .25, 0])) for i in top]
    a = ring_in(.72, -14); b = ring_in(.44, -8); c = ring_in(.2, -10)
    for k in range(12):
        j = (k + 1) % 12
        s.quad(top[k], top[j], a[j], a[k], CREAM2 if k % 3 else OCH)
        s.quad(a[k], a[j], b[j], b[k], RUST)
        s.quad(b[k], b[j], c[j], c[k], CREAM)
    s.fan(c, tuple(mid + [0, -6, 0]), PLUM)

    # ---- the eye: cut into the skin under the brow
    s.part(f'eye{q}', f'top{q}')
    loop = [R[5][0], R[5][1], R[5][2], R[6][2], R[6][1], R[6][0]]
    P = np.array([s.P[i] for i in loop], float); cen = P.mean(0)
    nrm = np.array([q * .5, 0., -.87])
    sock = []
    for n, p in enumerate(P):
        t = cen + (p - cen) * .7 - nrm * 9
        t[1] += [-2, 2, 6, 8, -4, -12][n]                             # the inner corner low: it frowns
        if n >= 3: t[1] -= (t[1] - cen[1] + 6) * HEAD['shut'][q]        # the lid: bark grown down over it
        sock.append(s.v(*t, label=f'top{q}', new=True))
    for k in range(6): s.quad(loop[k], loop[(k + 1) % 6], sock[(k + 1) % 6], sock[k], KNOT)
    back = [s.v(*(np.array(s.P[i], float) - nrm * 3), label=f'top{q}', new=True) for i in sock]
    for t in ((0, 1, 5), (1, 4, 5), (1, 3, 4), (1, 2, 3)): s.tri(back[t[0]], back[t[1]], back[t[2]], DARK)
    s.glow('eyes', 0)
    for t, col in (((0, 1, 4), 'AMB'), ((1, 3, 4), 'AMB2'), ((1, 2, 3), 'AMB'), ((0, 4, 5), 'DARK')):
        s.tri(sock[t[0]], sock[t[1]], sock[t[2]], PAINT[col])
    s.glow('body', 0)

    # ---- arm: a bough, thin at the elbow and a club below it
    s.part(f'arm{q}', f'sho{q}')
    shoulder = [R[4][3], R[4][4], R[4][5], R[5][5], R[5][4], R[5][3]]
    s.relabel(shoulder, f'clav{q}')
    path = [((q*188, 436, -28), 58, 66), ((q*234, 402, -12), 52, 60, 12), ((q*261, 354, 6), 30, 33), ((q*268, 330, 3), 33, 37),
            ((q*285, 280, -14), 56, 68, 14), ((q*287, 196, -50), 30, 32), ((q*290, 170, -58), 52, 42), ((q*290, 148, -61), 40, 32)]
    def bough(seg, k):
        if seg == 0: return BARK3 if k == 0 else BARK
        if seg == 1: return BARK if k in (0, 2) else MID           # tongues of bark run on down the outside
        if seg == 2: return MID if k == 0 else SOIL if k != 3 else SOIL2
        return SOIL3 if k == 0 else SOIL2 if k == 3 else SOIL
    s.limb(path, bough, sides=5, stagger=False, crest=.22, start=shoulder, labels=[f'clav{q}', f'sho{q}', f'sho{q}', f'fore{q}', f'fore{q}', f'fore{q}', f'hand{q}', f'hand{q}'])
    # shoulder stub: a lopped branch with its rings showing
    s.part(f'stub{q}', f'sho{q}')
    def stub(path, lab, part, start=None):
        """path: [(place, radius)] to the cut; the last ring is closed by rings of cut wood."""
        axis = np.array(path[-1][0], float) - np.array(path[-2][0], float); axis /= np.linalg.norm(axis)
        s.part(part, lab)
        rings = [start if (start and n == 0) else s.ring(c, r, r, 6, axis=tuple(axis), turn=15) for n, (c, r) in enumerate(path)]
        for n, (A, B) in enumerate(zip(rings, rings[1:])):
            for k in range(6): s.quad(A[k], A[(k+1) % 6], B[(k+1) % 6], B[k], BARK if k % 2 else BARK3)
        c, r = path[-1]; c = np.array(c, float)
        i1 = s.ring(tuple(c + axis * 4), r * .66, r * .66, 6, axis=tuple(axis), turn=15)
        for k in range(6): s.quad(rings[-1][k], rings[-1][(k+1) % 6], i1[(k+1) % 6], i1[k], CREAM2)
        i2 = s.ring(tuple(c + axis * 6), r * .34, r * .34, 6, axis=tuple(axis), turn=15)
        for k in range(6): s.quad(i1[k], i1[(k+1) % 6], i2[(k+1) % 6], i2[k], RUST)
        s.fan(i2, tuple(c + axis * 8), CREAM)
        return rings
    if q == 1: stub([((q*176, 445, -28), 30), ((q*218, 500, -8), 25), ((q*232, 532, -4), 22)], f'sho{q}', f'stub{q}')
    else:      stub([((q*186, 442, -28), 28), ((q*236, 476, -14), 20)], f'sho{q}', f'stub{q}')
    # fingers: three splinters and no two alike
    s.part(f'claw{q}', f'hand{q}')
    for base, mid_, tip, w in [((q*266,166,-72), (q*252,110,-116), (q*240,54,-112), 20),
                               ((q*304,166,-72), (q*318,110,-126), (q*310,44,-138), 22),
                               ((q*316,170,-36), (q*340,126,-42), (q*330,84,-64), 17)]:
        a = s.ring(base, w, w, 4, axis=tuple(np.subtract(mid_, base)), turn=45)
        b = s.ring(mid_, w * .72, w * .72, 4, axis=tuple(np.subtract(tip, base)), turn=45)
        for k in range(4): s.quad(a[k], a[(k+1) % 4], b[(k+1) % 4], b[k], BARK if k % 2 else BARK2)
        s.fan(b, tip, [FANG, FANG2, FANG, FANG2]); s.cap(a, BARK2)

    # ---- the bough on the back: one side long, one snapped short
    hole = [R[5][5], R[5][6], R[5][7], R[6][7], R[6][6], R[6][5]]
    s.part(f'bough{q}', f'top{q}')
    if q == 1:
        ring1 = s.ring((q*92, 492, 92), 34, 34, 6, axis=(q*.3, .6, .75), turn=15)
        s.bridge(hole, ring1, BARK2)
        stub_path = [((q*92, 492, 92), 34), ((q*128, 562, 148), 27), ((q*140, 630, 150), 23)]
    else:
        ring1 = s.ring((q*92, 486, 96), 36, 36, 6, axis=(q*.4, .4, .8), turn=15)
        s.bridge(hole, ring1, BARK2)
        stub_path = [((q*92, 486, 96), 36), ((q*132, 516, 156), 29)]
    stub(stub_path, f'top{q}', f'bough{q}', start=ring1)
    if q == 1:
        s.part(f'twig{q}', f'top{q}')
        s.bar([(q*124, 556, 144), (q*182, 586, 166), (q*200, 640, 190)], 13, BARK3, n=4, w2=3)

    # ---- the knot on its back: a sawn burl of agate rings with a bead of amber, the eye it shows whoever stands behind
    s.part(f'knot{q}', f'trunk{q}')
    loop = [R[2][5], R[2][6], R[2][7], R[3][7], R[4][7], R[4][6], R[4][5], R[3][5]]
    P = np.array([s.P[i] for i in loop], float); cen = P.mean(0); out_ = np.cross(P[2] - P[0], P[6] - P[0]); out_ /= np.linalg.norm(out_)
    if out_ @ np.array([q * .3, 0, 1.]) < 0: out_ = -out_
    across = np.cross((0., 1., 0.), out_); across /= np.linalg.norm(across); upward = np.cross(out_, across); upward *= np.sign(upward[1])
    turn = [math.atan2((p - cen) @ upward, (p - cen) @ across) for p in P]
    def oval(f, lift):                                       # round, whatever the shape of the hole it sits in
        return [s.v(*(cen + (across * math.cos(t) * 50 + upward * math.sin(t) * 58) * f + out_ * lift), label=f'trunk{q}', new=True) for t in turn]
    prev = loop
    for f, lift, col in ((1.0, 14, BARK3), (.78, 19, CREAM2), (.54, 17, RUST), (.3, 20, CREAM)):
        ring_ = oval(f, lift)
        for k in range(8): s.quad(prev[k], prev[(k + 1) % 8], ring_[(k + 1) % 8], ring_[k], col)
        prev = ring_
    s.glow('eyes', 0); s.fan(prev, tuple(cen + out_ * 26), AMB); s.glow('body', 0)

    # ---- leg: out of the foot of the half
    s.part(f'leg{q}', f'thigh{q}')
    hip = s.ring((q*86, 158, 4), 66, 72, 6, turn=0, label=f'thigh{q}')
    s.bridge(R[0], hip, MID)
    path = [((q*86, 158, 4), 66, 72), ((q*116, 134, -14), 66, 68), ((q*138, 106, -36), 42, 46), ((q*142, 90, -30), 50, 52),
            ((q*132, 50, 6), 33, 36), ((q*135, 32, -4), 48, 50), ((q*138, 34, -14), 52, 54)]
    s.limb(path, lambda seg, k: (MID if k in (0, 2) else SOIL) if seg == 0 else SOIL3 if k == 0 else SOIL2 if k == 3 or seg >= 4 else SOIL,
           sides=5, stagger=False, crest=.22, start=hip, labels=[f'thigh{q}', f'thigh{q}', f'thigh{q}', f'shin{q}', f'shin{q}', f'foot{q}', f'foot{q}'])
    s.part(f'toe{q}', f'foot{q}')
    for base, tip in [((q*150, 30, -34), (q*196, 2, -112)), ((q*126, 22, -34), (q*104, 2, -106)), ((q*152, 22, -6), (q*226, 2, -2))]:
        a = s.ring(base, 22, 17, 4, axis=tuple(np.subtract(tip, base)))
        s.fan(a, (tip[0], tip[1] + 6, tip[2]), [BARK, FANG2, BARK2, BARK]); s.cap(a, BARK2)

    # ---- a root that drags behind: the side view and the rear have somewhere to go
    s.part(f'root{q}', f'root{q}')
    pts, ws = [(q*62, 190, 70), (q*96, 104, 140), (q*104, 42, 190), (q*150, 22, 250), (q*(196 if q > 0 else 170), 16, 262 if q > 0 else 288)], [36, 26, 19, 11, 2]
    rings = [s.ring(p, w, w * .8, 5, axis=tuple(np.subtract(pts[min(i+1, 4)], pts[max(i-1, 0)]))) for i, (p, w) in enumerate(zip(pts, ws))]
    for A, B in zip(rings, rings[1:]):
        for k in range(5): s.quad(A[k], A[(k+1) % 5], B[(k+1) % 5], B[k], SOIL2 if k % 2 else SOIL)
    s.cap(rings[0], BARK2); s.fan(rings[-1], (q*(206 if q > 0 else 178), 16, 266 if q > 0 else 300), FANG2)

# ------------------------------------------------------------------ fangs pulled out of the two lips, one side between the other
for q, teeth in HEAD['teeth'].items():
    R = halves[q]
    for r, reach, hang in teeth:
        lab = ROWS[r][0]; s.part(f'teeth{q}', f'{lab}{q}')
        a, b = np.array(s.P[R[r][0]], float), np.array(s.P[R[r + 1][0]], float)
        mid = (a + b) / 2; inward = abs(mid[0] - HEAD['crook'][r])
        x = HEAD['crook'][r] + q * max(inward - reach, inward * .34)     # short of the middle: the light must be seen between them
        s.spike(tuple(mid), (x, mid[1] - (14 if r > 1 else -4) - hang, mid[2] - 12 - hang * .12), FANG, side=FANG2)

# ------------------------------------------------------------------ the heart: amber in the split, a dead stone under it
HC = (0, 326, -66)
def gem(radii, cols, lab, part, turn=0, n=7):
    s.part(part, lab)
    rs = [s.ring((HC[0], HC[1] + du, HC[2]), r, r * .86, n, turn=turn + 25 * i) for i, (du, r) in enumerate(radii)]
    for i, (A, B) in enumerate(zip(rs, rs[1:])):
        for k in range(n): s.quad(A[k], A[(k+1) % n], B[(k+1) % n], B[k], cols[(k + i * 2) % len(cols)])
    s.fan(rs[0], (HC[0], HC[1] + radii[0][0] - 18, HC[2]), cols[-1]); s.fan(rs[-1], (HC[0], HC[1] + radii[-1][0] + 20, HC[2]), cols[0])
gem([(-27, 18), (0, 29), (23, 18)], [CORE, CORE2, CORE], 'heart', 'core')
s.glow('heartlight', 0)
gem([(-38, 27), (-2, 49), (34, 32)], [AMB, AMB, AMB2, AMB, AMBD], 'heart', 'heart', turn=10)
s.glow('body', 0)
# roots that hold the heart to the two walls, hidden in it until the halves part: they stretch
s.part('strand', 'strand')
for du, dz, w in ((28, 4, 12), (-24, -10, 15), (2, 22, 9)):
    s.bar([(-20, HC[1] + du * .5 + 6, HC[2] + dz * .5), (-9, HC[1] + du * .4 - 18, HC[2] + dz * .5), (0, HC[1] + du * .35 - 24, HC[2] + dz * .5), (9, HC[1] + du * .4 - 18, HC[2] + dz * .5), (20, HC[1] + du * .5 + 6, HC[2] + dz * .5)], w * .55, AMBD, n=3, w2=w * .55, ends=False)

# ------------------------------------------------------------------ veins of light: not seen until it is hurt
s.glow('veins', 250)
def outward(i, q):
    p = np.array(s.P[i], float); r = int(min(range(len(ROWS)), key=lambda r: abs(ROWS[r][1] - p[1])))
    c = np.array([q * (ROWS[r][2] + ROWS[r][3] * .2), p[1], ROWS[r][6]]); n = p - c; n[1] = 0
    return n / max(1e-6, np.linalg.norm(n))
for q in (1, -1):
    R = halves[q]
    runs = [[(0, 2), (1, 1), (2, 2), (3, 1), (4, 2), (5, 3)], [(1, 4), (2, 3), (3, 4), (4, 6)], [(2, 6), (3, 5), (4, 7), (5, 8)],
            [(6, 3), (7, 4), (8, 3)], [(1, 7), (2, 6), (3, 7), (4, 6), (5, 7)]]
    for run in runs:
        for (r0, k0), (r1, k1) in zip(run, run[1:]):
            a, b = R[r0][k0], R[r1][k1]; na, nb = outward(a, q), outward(b, q)
            A, B = np.array(s.P[a], float) + na * 6, np.array(s.P[b], float) + nb * 6
            side = np.cross(B - A, na + nb); side /= max(1e-6, np.linalg.norm(side))
            s.part(f'vein{q}', f'{ROWS[r0][0]}{q}')
            s.decal([tuple(A - side * 7), tuple(B - side * 4), tuple(B + side * 4), tuple(A + side * 7)], AMB if r0 % 2 else AMBD2, tuple(na + nb), lift=2)
s.glow('body', 0)

# ------------------------------------------------------------------ strokes in the stone, then the light and the joints
for q in (1, -1):
    s.grain(f'trunk{q}', along=(0, 1, 0), share=.08, step=4, run=3, seed=3 + q)
    s.grain(f'arm{q}', along=(0, 1, 0), share=.06, step=4, run=2, seed=9 + q)

SKIN = tuple(p + q for p in ('trunk', 'arm', 'leg') for q in ('1', '-1'))
def graft(*parts, **kw):
    """s.graft asks the skin for its outward faces once per face, which took four minutes here: ask once."""
    memo = s._oriented(); s._oriented = lambda: memo
    s.graft(*parts, **kw); del s._oriented
graft(*[p + q for p in ('claw', 'toe', 'stub') for q in ('1', '-1')], 'twig1', onto=SKIN)
graft('root1', 'root-1', onto=('trunk1', 'trunk-1'))
print('T skin', round(time.time() - T0))
R_ = rig()
s.move([i for i, (p, l) in enumerate(zip(s.P, s.L)) if str(l).startswith('foot') and p[1] < 0], up=19)
R_.pins(s)
model = s.finish(R_.numbers())
R_.fade('body', [s.glows['body']]); R_.fade('veins', [s.glows['veins']]); R_.fade('eyes', [s.glows['eyes']]); R_.fade('heartlight', [s.glows['heartlight']])
os.makedirs(os.path.join(HERE, 'block', 'uneven'), exist_ok=True)
model.copy().save(os.path.join(HERE, 'block', 'uneven', 'model.bin'))      # as painted, to compare
model = model.even(spare=[R_.numbers()['heart']])                          # the jump of tone from face to face goes; borders between paints stay
model.save(os.path.join(HERE, 'model.bin'))
print('T model', round(time.time() - T0))
if os.path.exists(os.path.join(HERE, 'clips.py')):
    from clips import make
    make(R_, s, os.path.join(HERE, 'clips'))
    print('T clips', round(time.time() - T0))
