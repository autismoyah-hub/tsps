"""The standing ray. One skin, made row by row from the peak of the hood to the root of the tail; every row runs spine -> back of the wing -> edge
-> belly side of the wing -> belly. Numbers are in the sketch's units, everything is scaled by K at the end. `python osrs.py build .`"""
import math, json, sys
import numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from osrskit.colour import hsl as h
from paint import *

K = .7
s = Skin()
V3 = lambda *a: np.array(a, float)

# ---------------------------------------------------------------- the rows: spine, belly, edge; how far back / front of the wing swells from the straight line
TB = (0, .16, .34, .56, .78, .92, 1)
TF = (0, .20, .45, .70, .90, 1)
ROWS = [
    # spine            belly              edge                back swell (5)            front swell (4)
    ((0, 632, -150), (0, 556, -190), (74, 598, -232), (8, 12, 10, 6, 2), (2, -2, -4, -2)),             # 1 hood
    ((0, 636, -96), (0, 512, -166), (166, 554, -222), (18, 30, 20, 10, 6), (10, 6, -10, -6)),           # 2 brow
    ((0, 604, -30), (0, 444, -156), (248, 500, -196), (30, 46, 34, 34, 18), (20, 12, -14, 4)),           # 3 shoulder
    ((0, 560, 22), (0, 388, -138), (314, 452, -150), (30, 40, 14, 48, 34), (22, 12, -22, 22)),           # 4 upper arm
    ((0, 502, 68), (0, 338, -116), (362, 392, -96), (26, 28, -2, 44, 44), (22, 8, -26, 26)),             # 5 elbow
    ((0, 440, 100), (0, 292, -90), (380, 312, -122), (24, 20, -10, 30, 36), (20, 4, -28, 26)),            # 6 under the elbow
    ((0, 372, 126), (0, 242, -56), (384, 204, -166), (22, 14, -12, 22, 34), (16, 0, -26, 26)),            # 7 forearm
    ((0, 308, 146), (0, 198, -20), (366, 92, -196), (18, 10, -10, 14, 32), (12, 0, -16, 26)),            # 8 wrist
    ((0, 254, 164), (0, 160, 16), (356, 16, -208), (16, 8, -8, 6, 36), (10, 0, -8, 30)),                # 9 hand
    ((0, 208, 182), (0, 126, 56), (292, 112, -84), (14, 8, 0, 2, 2), (8, 2, -2, 0)),                     # 10 hem, notch
    ((0, 172, 200), (0, 100, 96), (222, 74, 14), (12, 8, 4, 4, 2), (8, 4, 0, 0)),                        # 11 hem, point
    ((0, 144, 216), (0, 82, 132), (126, 112, 100), (10, 8, 6, 4, 2), (6, 4, 2, 0)),                      # 12 hip
    ((0, 126, 244), (0, 62, 192), (52, 92, 218), (6, 6, 4, 2, 1), (4, 3, 2, 1)),                         # 13 root of the tail
]
MOVE = {}                                              # (row, 'b'|'f', column): (x, up, back) by hand


def label(r, side, t, q):
    n = 'L' if q > 0 else 'R'
    mid = 'hood' if r <= 3 else 'chest' if r <= 6 else 'loin' if r <= 9 else 'hips'
    if side == 'f' and (r == 5 and t <= .45 or r == 6 and t <= .2): return 'jaw'
    if r <= 2 or r >= 12 or t < .4: return mid
    if t < .5 and r <= 4: return mid
    if t < .6: return 'web' + n if r < 10 else 'hem' + n
    if r <= 5: return 'arm' + n
    if r <= 8: return 'fore' + n
    if r == 9: return 'hand' + n
    return 'hem' + n


B, F = {}, {}                                          # (row, q, column) -> vertex
s.part('body', 'chest')
for i, (S, V, E, bk, fr) in enumerate(ROWS):
    r = i + 1; S, V, E = V3(*S), V3(*V), V3(*E)
    for q in (1, -1):
        for j, t in enumerate(TB):
            k = (0, *bk, 0)[j]; p = S * (1 - t) + E * t + V3(0, .35 * k, k) + V3(*MOVE.get((r, 'b', j), (0, 0, 0)))
            B[r, q, j] = s.v(q * p[0], p[1], p[2], label(r, 'b', t, q))
        for j, t in enumerate(TF):
            k = (0, *fr, 0)[j]; p = V * (1 - t) + E * t + V3(0, -.1 * k, -k) + V3(*MOVE.get((r, 'f', j), (0, 0, 0)))
            F[r, q, j] = B[r, q, 6] if j == 5 else s.v(q * p[0], p[1], p[2], label(r, 'f', t, q))
N = len(ROWS)
SKIPB = {(1, 1)}                                       # the knob of a real eye
SKIPF = {(2, 1), (4, 0)}                               # the false eyes; the mouth
for r in range(1, N):
    for q in (1, -1):
        for j in range(6):
            if (r, j) not in SKIPB: s.quad(B[r, q, j], B[r, q, j + 1], B[r + 1, q, j + 1], B[r + 1, q, j], back(r, j, q), (r + j) % 2)
        for j in range(5):
            if (r, j) == (8, 3):                       # the glove runs out along the hem in a slant, not in a square
                s.tri(F[r, q, j], F[r, q, j + 1], F[r + 1, q, j], P3); s.tri(F[r, q, j + 1], F[r + 1, q, j + 1], F[r + 1, q, j], D2)
            elif (r, j) not in SKIPF: s.quad(F[r, q, j], F[r, q, j + 1], F[r + 1, q, j + 1], F[r + 1, q, j], front(r, j, q), (r + j + 1) % 2)
# the peak of the hood: everything of row 1 runs to a small beak
PEAK = s.v(0, 604, -262, 'hood')
for q in (1, -1):
    for j in range(6): s.tri(B[1, q, j], B[1, q, j + 1], PEAK, back(0, j, q))
    for j in range(5): s.tri(F[1, q, j], F[1, q, j + 1], PEAK, front(0, j, q))


def shrink(loop, f, deep, lab, up=0., squash=1.):
    """a copy of a loop, f times as big about its middle, moved `deep` to the back"""
    P = np.array([s.P[i] for i in loop], float); c = P.mean(0); Q = c + (P - c) * V3(f, f * squash, f) + V3(0, up, deep)
    return [s.v(*p, label=lab, new=True) for p in Q]


# ---------------------------------------------------------------- the false eyes: two hollows with nothing in them, drooping outward
for q in (1, -1):
    s.part('hollow', 'hood')
    o = [F[2, q, 1], F[2, q, 2], F[3, q, 2], F[3, q, 1]]
    c = np.mean([s.P[i] for i in o], 0)
    rim = [s.v(c[0] + q * x, c[1] + u, c[2] + b, 'hood', new=True) for x, u, b in EYE_RIM]
    s.bridge(o, rim, HOLLOW_RIM)
    inn = shrink(rim, .74, 20, 'hood'); s.bridge(rim, inn, DARK2); s.cap(inn, DARK)
# ---------------------------------------------------------------- the mouth: wide, down at the corners, plates of teeth behind the lip
s.part('mouth', 'chest')
o = [F[4, 1, 0], F[4, 1, 1], F[5, 1, 1], F[5, 1, 0], F[5, -1, 1], F[4, -1, 1]]
lipU = [s.v(x, u, b, 'chest', new=True) for x, u, b in ((-34, 396, -160), (0, 402, -166), (34, 396, -160))]
cornL, cornR = s.v(66, 352, -146, 'chest', new=True), s.v(-66, 352, -146, 'chest', new=True)
lipD = [s.v(x, u, b, 'jaw', new=True) for x, u, b in ((36, 358, -152), (0, 366, -156), (-36, 358, -152))]
lip = [lipU[1], lipU[2], cornL, *lipD, cornR, lipU[0]]
s.bridge(o, lip, LIP)
inn = shrink(lip, .86, 26, 'chest')
for a in (3, 4, 5): s.L[inn[a]] = 'jaw'
s.bridge(lip, inn, GUM)
deep = shrink(inn, .8, 34, 'chest'); s.bridge(inn, deep, DARK2); s.cap(deep, DARK)

# ---------------------------------------------------------------- the real eyes, on knobs on its back
for q in (1, -1):
    s.part('knob', 'hood')
    o = [B[1, q, 1], B[1, q, 2], B[2, q, 2], B[2, q, 1]]
    c = np.mean([s.P[i] for i in o], 0)
    a = [s.v(c[0] + q * x, c[1] + u, c[2] + b, 'hood', new=True) for x, u, b in ((-20, 12, -14), (4, 6, -32), (30, 0, -18), (34, -2, 12), (12, 6, 30), (-16, 14, 18))]
    s.bridge(o, a, KNOB)
    e = [s.v(c[0] + q * x, c[1] + u, c[2] + b, 'hood', new=True) for x, u, b in ((-12, 46, -8), (6, 44, -22), (22, 36, -14), (24, 34, 8), (10, 42, 20), (-9, 46, 10))]
    s.bridge(a, e, KNOB2); s.cap(e, KNOB)
    # the eye itself looks out over the side: a slanted almond, a slit down the middle
    s.part('eye', 'hood')
    lo = (V3(*s.P[a[2]]) + V3(*s.P[a[3]])) / 2; hi = (V3(*s.P[e[2]]) + V3(*s.P[e[3]])) / 2; m = lo * .48 + hi * .52 + V3(q * 3.5, 1.5, 0); up = (hi - lo) / 2; al = V3(0, 0, 1)
    ring = [m + up * y + al * z for y, z in ((.15, -25), (.80, -9), (.72, 10), (-.1, 23), (-.72, 9), (-.62, -11))]
    v = [s.v(*p, label='hood', new=True) for p in ring]; s.cap(v, EYE)
    v = [s.v(*(m + V3(q * 1.6, .6, 0) + up * y + al * z), label='hood', new=True) for y, z in ((.8, 0), (.05, 5), (-.72, 0), (.05, -5))]; s.quad(*v, DARK)

# ---------------------------------------------------------------- the tail grows out of the last row and curls up behind him like a hook
s.part('tail', 'tail1')
root = [B[N, 1, j] for j in range(7)] + [F[N, 1, j] for j in range(4, -1, -1)] + [F[N, -1, j] for j in range(1, 5)] + [B[N, -1, j] for j in range(6, 0, -1)]
TAIL = [((0, 74, 300), 34, 30), ((0, 58, 372), 25, 24), ((0, 82, 452), 21, 20), ((0, 158, 528), 18, 18), ((0, 268, 566), 15, 15), ((0, 384, 554), 13, 13), ((0, 474, 500), 11, 12), ((0, 506, 440), 10, 12), ((0, 502, 400), 3, 3)]
TL = ['tail1', 'tail1', 'tail2', 'tail2', 'tail3', 'tail3', 'tail4', 'tail5', 'tail5']
s.limb(TAIL, tailcol, ridge=(0, 1, 0), sides=[8, 7, 6, 6, 5, 5, 5, 5, 4], stagger=False, start=root, crest=.2, hollow=.05, labels=TL)
s.part('barb', 'tail5')
s.limb([((0, 504, 440), 9, 13), ((0, 502, 400), 13, 17), ((0, 484, 330), 8, 10), ((0, 452, 268), 1.5, 1.5)], lambda g, k: BONE if k in (0, 1, 3) else BONE2, sides=4, stagger=False, ridge=(0, 1, 0), crest=.1, hollow=0)
for q in (1, -1): s.spike((q * 12, 498, 396), (q * 30, 520, 424), BONE2, part='barb')

# ---------------------------------------------------------------- hands at the wing tips: three blunt fingers, nails of bone; small fin feet under the hips
for q, n in ((1, 'L'), (-1, 'R')):
    s.part('finger', 'hand' + n)
    for (x, u, b), (x1, u1, b1), (x2, u2, b2), w in (((344, 46, -190), (322, 30, -240), (304, 3, -276), 19), ((358, 54, -194), (360, 36, -256), (360, 3, -300), 22), ((368, 48, -184), (394, 31, -230), (416, 3, -260), 19)):
        big = lambda x, u, b, k=1.34: (356 + (x - 356) * k, u * (1 + (k - 1) * .5) if u > 5 else u, -190 + (b + 190) * k)          # big hands: a fifth of the arm and more
        (x, u, b), (x1, u1, b1), (x2, u2, b2), w = big(x, u, b), big(x1, u1, b1), big(x2, u2, b2), w * 1.3
        s.limb([((q * x, u, b), w, 22), ((q * x1, u1, b1), w * .9, 19), ((q * (x1 * .35 + x2 * .65), u1 * .35 + u2 * .65 + 3, b1 * .35 + b2 * .65), w * .66, 11), ((q * x2, u2, b2), 2, 2)],
               lambda g, k: BONE if g >= 2 else FINGER, sides=5, stagger=False, ridge=(0, 1, 0), crest=.1, hollow=0, labels=['hand' + n] * 4)
    # the leg grows out of the belly under the hip
    s.part('foot', 'leg' + n)
    at = s.P[F[12, q, 2]]; lp = s.hole(at, 21, part='body'); s.relabel(lp, 'hips')
    s.limb([((q * 92, 84, 150), 30, 34), ((q * 118, 64, 186), 25, 28), ((q * 128, 34, 180), 19, 18), ((q * 138, 17, 140), 34, 16), ((q * 146, 5, 92), 42, 5)],
           lambda g, k: FOOT if g >= 4 else FOOT2, sides=6, stagger=False, ridge=(0, 1, 0), crest=.1, hollow=0, start=lp, labels=['leg' + n, 'leg' + n, 'foot' + n, 'foot' + n, 'foot' + n])

s.graft('finger')

# ---------------------------------------------------------------- marks let into the skin
def inset(quad, uv, col, only=None):
    """a many-cornered spot welded into the quad a-b-c-d: the two faces go, the skin closes again round it"""
    a, b, c, d = quad; old = [i for i, f in enumerate(s.F) if set(f) <= {a, b, c, d}]
    if len(old) != 2: print('spot misses', quad); return
    hide = s.C[old[0]]; s._drop(old); P = [np.array(s.P[i], float) for i in quad]
    at = lambda u, v: (P[0] * (1 - u) + P[1] * u) * (1 - v) + (P[3] * (1 - u) + P[2] * u) * v
    I = [s.v(*at(u, v), label=s.L[min(quad, key=lambda i: math.dist(s.P[i], at(u, v)))], new=True) for u, v in uv]
    s.bridge(list(quad), I, hide); s.cap(I, col)


def round_(u, v, w, k=6, turn=0.): return [(u + w * math.cos(math.tau * i / k + turn), v + w * math.sin(math.tau * i / k + turn)) for i in range(k)]


s.part('body', 'chest')
for (r, j), u, v, w in SPOTS:
    for q in (1, -1): inset((B[r, q, j], B[r, q, j + 1], B[r + 1, q, j + 1], B[r + 1, q, j]), round_(u, v, w), SPOT)
for r in GILLS:
    for q in (1, -1): s.slit(s.P[F[r, q, 1]], s.P[F[r, q, 2]], 11, GILL, deep=3, part='body')

# ---------------------------------------------------------------- skeleton
R = Rig('ray')
R.joint('hips', None, (0, 140, 196))
R.joint('loin', 'hips', (0, 290, 112))
R.joint('chest', 'loin', (0, 410, 20))
R.joint('hood', 'chest', (0, 500, -70))
R.joint('jaw', 'chest', (0, 356, -96))
PT = [(0, 96, 246), (0, 60, 380), (0, 150, 522), (0, 330, 566), (0, 476, 498)]
for i, p in enumerate(PT): R.joint(f'tail{i + 1}', f'tail{i}' if i else 'hips', p)
for q, n in ((1, 'L'), (-1, 'R')):
    R.joint('web' + n, 'chest', (q * 176, 500, -110))
    R.joint('hem' + n, 'web' + n, (q * 200, 230, -10))
    R.joint('arm' + n, 'chest', (q * 176, 500, -110))
    R.joint('fore' + n, 'arm' + n, (q * 340, 380, -92))
    R.joint('hand' + n, 'fore' + n, (q * 356, 60, -194))
    R.joint('leg' + n, 'hips', (q * 70, 112, 176))
    R.joint('foot' + n, 'leg' + n, (q * 126, 44, 188))

s.P = [tuple(int(round(c * K)) for c in p) for p in s.P]; s._at = {}
for j in R.J.values(): j['pivot'] = tuple(round(c * K, 1) for c in j['pivot'])
grains(s)
R.pins(s)
m = s.finish(R.numbers())
if '--still' in sys.argv or not __import__('pathlib').Path('clips.py').exists(): m.save('model.bin')
else:
    import clips
    R.soften(m, 2, rigid=['handL', 'handR', 'tail5']); m.save('model.bin')
    clips.make(R, s, K)
    # 22 December, evening: a real one's hips, chest and head laid under the big moves (osrskit.onto); names, lengths and hits as they were
    from osrskit.onto import onto
    way = dict(pelvis='hips', between=['loin'], neck=['hood'], limbs=[('arm' + n, 'fore' + n, 'hand' + n) for n in 'LR'], stand=40)
    print(onto(R, s, ['warn', 'slam'], 'heave', 120, 480, k=.45, **way)); print(onto(R, s, ['sting'], 'hop', 40, 480, k=.42, **way))
    R.write('clips', weighted=True)
