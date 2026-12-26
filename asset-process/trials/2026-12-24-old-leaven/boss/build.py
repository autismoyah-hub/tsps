"""Old Leaven, second round: a sourdough nobody ever baked. A round loaf with the rings of its proving basket on it, run out over the floor; the baker's one slash is all the face he has, and something looks out of it.
Two forms on ONE skeleton: raw (model.bin) and baked (low/model.bin). Joints and clip names are the first round's. In both lies hidden the loaf cut in six slices: that is his end.
python kit/osrs.py build boss   (builds both, then the clips)"""
import math, sys, pathlib, random
import numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from osrskit.colour import hsl as h

HERE = pathlib.Path(__file__).parent
RAW = dict(seam=None, skin=h(7, 2, 70), skin2=h(7, 2, 63), low=h(6, 2, 50), foot=h(6, 2, 42), ring=h(8, 1, 100), gap=h(6, 2, 56), ear=h(8, 1, 88), under=h(6, 2, 44), hole=h(3, 4, 9), hole2=h(4, 4, 18), eye=h(9, 5, 100), string=h(7, 2, 66), blis=h(8, 1, 90), blis2=h(7, 2, 60), crust=h(6, 3, 48), crumb=h(8, 2, 84), pore=h(6, 2, 60))
BAKED = dict(seam=h(8, 3, 82), skin=h(6, 5, 42), skin2=h(5, 5, 35), low=h(5, 5, 25), foot=h(4, 6, 15), ring=h(8, 2, 88), gap=h(5, 6, 27), ear=h(4, 6, 15), under=h(8, 3, 80), hole=h(1, 6, 16), hole2=h(2, 6, 26), eye=h(8, 7, 72), string=h(5, 4, 34), blis=h(6, 5, 42), blis2=h(3, 5, 15), crust=h(5, 6, 27), crumb=h(8, 3, 86), pore=h(7, 3, 64))
WOOD, WOOD2, WOOD3, IRON = h(5, 4, 30), h(5, 4, 21), h(6, 4, 38), h(34, 1, 40)
LIN, LIN2, BLU, CHAR, CHAR2, SCO = h(7, 1, 108), h(7, 1, 88), h(39, 4, 38), h(7, 2, 52), h(6, 2, 41), h(38, 3, 18)
N, tau = 14, math.tau
#        up, wide, front, back, label: the loaf from the floor to its crown; the slash lies between the 7th and the 8th
ROWS = [(0, 340, 346, 326, 'base'), (24, 350, 358, 336, 'base'), (58, 312, 320, 300, 'base'), (118, 266, 276, 266, 'belly'), (166, 268, 280, 264, 'belly'), (204, 252, 262, 252, 'belly'), (222, 226, 232, 232, 'chest'), (250, 250, 262, 250, 'chest'), (294, 242, 254, 242, 'chest'),
        (408, 206, 206, 210, 'head'), (438, 180, 182, 184, 'head'), (464, 142, 144, 146, 'head'), (484, 106, 108, 110, 'head'), (504, 54, 56, 58, 'head')]
LOBE = (1.0, 1.08, 1.05, .94, .96, 1.07, 1.09, .97, .92, 1.02, 1.08, 1.0, .91, .95)          # how far the dough has run at the floor: no two alike
SLASH = (330, 232, 238, 232)


def radius(u): return float(np.interp(u, [r[0] for r in ROWS], [r[1] for r in ROWS]))


def skeleton():
    R = Rig('leaven')
    R.joint('base', None, (0, 30, 0))
    R.joint('belly', 'base', (0, 70, 0)); R.joint('chest', 'belly', (0, 250, 10)); R.joint('head', 'chest', (0, 340, 0)); R.joint('jaw', 'head', (0, 350, -60))
    R.joint('peel', 'head', (40, 450, 70))
    for q, n in ((1, 'L'), (-1, 'R')):
        R.joint('arm' + n, 'chest', (q * 175, 268, -20)); R.joint('fore' + n, 'arm' + n, (q * 292, 168, -70)); R.joint('hand' + n, 'fore' + n, (q * 282, 78, -175))
    R.joint('lump', None, (0, 170, 0))                     # a pinch of dough he will throw: hidden inside him until then
    for k in range(6): R.joint(f'cut{k}', None, (0, 2, CUT[k][1]))          # the slices, each on its back foot, from the front to the heel
    return R


CUT = [(-236 + k * 78, -236 + (k + 1) * 78 - 5) for k in range(6)]


def two(s, a, b, c, col):
    """seen from both sides; the back has corners of its own, or the light of the two sides cancels out"""
    n0 = len(s.F); s.tri(a, b, c, col); d = [s.v(*s.P[i], s.L[i], new=True) for i in (a, c, b)]; s.tri(*d, col)
    s.__dict__.setdefault('_up', set()).update(range(n0, len(s.F)))          # left as they are: `finish` turns loose faces outward by itself, and then both looked the same way


def build(baked):
    C = BAKED if baked else RAW
    s = Skin(); s.glow('body', 0); s.part('body', 'belly'); rnd = random.Random(4)
    s.glow('shade', 150); s.part('shade', 'base'); mid = s.v(0, 5, 0); v = [s.v(424 * (1 + .04 * math.sin(k * 2.1)) * math.sin(tau * k / 12), 5, -412 * (1 + .04 * math.sin(k * 2.1)) * math.cos(tau * k / 12)) for k in range(12)]          # the dark he sits in, as under the game's own
    for k in range(12): s.tri(mid, v[(k + 1) % 12], v[k], h(6, 2, 6))
    s.glow('body', 0); s.part('body', 'belly')
    ids = []
    for i, (up, wx, df, db, lab) in enumerate(ROWS):
        row = []
        for k in range(N):
            a = tau * k / N; c, sn = math.cos(a), math.sin(a); q = 1 + (LOBE[k] - 1) * (1.25, 1.0, .45)[i] if i < 3 else 1 + .016 * math.sin(a * 3 + i * 1.3)
            if i < 9: uu = up + (26 * math.sin(a - .8) + 8 * math.sin(a * 3)) * (0, 0, 0, .3, .7, 1, 1, .8, .1)[i]
            else: jig = random.Random(i * 31 + k); q *= 1 + jig.uniform(-.06, .06) * (i > 9); uu = up + jig.uniform(-8, 8) * (i > 9)          # the crown is made by hand: no ring runs true
            row.append(s.v(wx * sn * q, uu, -(df if c > 0 else db) * c * q, lab))
        ids.append(row)
    # the slash: a seam round the loaf that is closed at the back and sides and gapes in front. ang: strips from the middle, m 0..3
    su, sw, sf, sb = SLASH; M = lambda k: min(k, N - k); gape = (1., .94, .56, 0.); LOWER, UPPER, INL, INU, EAR = [], [], {}, {}, {}
    for k in range(N):
        a = tau * k / N; c, sn = math.cos(a), math.sin(a); m = M(k); d = sf if c > 0 else sb; tilt = .13 * sw * sn * max(0, c) ** .4
        if m >= 3: v = s.v(sw * sn, su + tilt * (m < 5), -d * c, 'chest'); LOWER.append(v); UPPER.append(v); continue
        g = gape[m]; LOWER.append(s.v(sw * sn * 1.0, su - 30 * g + tilt, -(d + 30) * c, 'jaw')); UPPER.append(s.v(sw * sn * 1.02, su + 70 * g + tilt, -(d + 0) * c, 'head'))
        INL[k] = s.v(sw * sn * .8, su - 24 * g + tilt, -(d + 4) * c, 'jaw'); INU[k] = s.v(sw * sn * .8, su + 62 * g + tilt, -(d - 84) * c, 'head')
    # the ear: the lip of the cut stands off the loaf above it
    for k in range(N):
        m = M(k)
        if m <= 2: a = tau * k / N; EAR[k] = s.v((sw + 6) * math.sin(a), su + (88, 84, 68)[m] + .13 * sw * math.sin(a), -(sf - 8) * math.cos(a), 'head')

    def ring(A, B, col):
        for k in range(N):
            j = (k + 1) % N; c = col(k, min(k, N - 1 - k)); a, b, c2, d = A[k], A[j], B[j], B[k]
            for t in (((a, b, c2), (a, c2, d)) if k < N // 2 else ((a, b, d), (b, c2, d))):
                if len(set(t)) == 3: s.tri(*t, c)
    body = [C['foot'], C['low'], C['skin2'], C['skin'], C['skin2'], C['low'], C['skin2'], C['skin']]          # two rolls, and between them the crease in which he folds
    for i in range(8): ring(ids[i], ids[i + 1], lambda k, m: C['low'] if i == 2 and m in (2, 5, 7) else body[i])
    ring(ids[8], LOWER, lambda k, m: C['skin2'] if m > 3 else C['skin'])
    mid = [EAR.get(k, UPPER[k]) for k in range(N)]
    for k in range(N):          # the ear's edge, from lip to its root
        j = (k + 1) % N; q = [UPPER[k], UPPER[j], mid[j], mid[k]]
        for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
            if len(set(t)) == 3: s.tri(*t, C['ear'])
    ring(mid, ids[9], lambda k, m: C['skin2'] if m > 2 else C['ear'] if baked else C['skin2'])
    crown = [C['skin'], C['ring'], C['gap'], C['ring'], C['gap'], C['ring']]          # the rings the basket left, in flour
    for i in range(9, len(ids) - 1): ring(ids[i], ids[i + 1], lambda k, m: C['skin2'] if (i, k) in ((9, 5), (11, 9), (11, 10), (9, 11), (9, 12)) else crown[i - 9])
    s.fan(ids[-1], (8, 512, 4), C['gap']); s.fan(list(reversed(ids[0])), (0, 3, 0), C['foot'])
    # inside the slash
    def strip(P, Q_, col):
        ks = [N - 3, N - 2, N - 1, 0, 1, 2, 3]
        for a, b in zip(ks, ks[1:]):
            pa, pb, qa, qb = [D.get(x, LOWER[x]) if isinstance(D, dict) else D[x] for D, x in ((P, a), (P, b), (Q_, a), (Q_, b))]
            for t in ((pa, pb, qb), (pa, qb, qa)):
                if len(set(t)) == 3: s.tri(*t, col)
    strip(LOWER, INL, C['under'] if baked else C['hole2']); DEEP = {k: s.v(sw * math.sin(tau * k / N) * .74, su + 8 * gape[M(k)] + .13 * sw * math.sin(tau * k / N), -(sf - 78) * math.cos(tau * k / N), 'jaw') for k in INL}; strip(INL, DEEP, C['hole2']); strip(DEEP, INU, C['hole']); strip(INU, UPPER, C['under'])
    # what looks out of it
    s.part('eye', 'head')
    for q in (1, -1):
        cx, cy, z = q * 68, su + 31 + q * 8, -(sf - 26); P = [(cx - q * 40, cy - 13), (cx - q * 6, cy + 4), (cx + q * 38, cy + 25), (cx + q * 30, cy - 14), (cx - q * 8, cy - 27)]
        v = [s.v(x, u, z - 10 + abs(x) * .16, 'head') for x, u in P]; o = s.v(cx, cy - 5, z - 24, 'head')
        for k in range(5): two(s, v[k], v[(k + 1) % 5], o, C['eye'])
    # strings of dough from lip to lip: they stretch as it opens
    s.part('teeth', 'head')
    for x, w, le in ((-148, 14, 6), (0, 13, 9), (150, 16, -6)):          # none before an eye
        z = lambda f, xx: -math.sqrt(max(1, f * f - xx * xx)); y = .13 * x
        T_ = [s.v(x - w, su + 56 + y, z(sf + 2, x), 'head'), s.v(x + w, su + 56 + y, z(sf + 2, x), 'head')]; Mi = [s.v(x + le - w * .3, su + 12 + y, z(sf + 8, x), 'head'), s.v(x + le + w * .3, su + 12 + y, z(sf + 8, x), 'head')]; B = [s.v(x + le - w * .8, su - 31 + y, z(sf + 32, x), 'jaw'), s.v(x + le + w * .8, su - 31 + y, z(sf + 32, x), 'jaw')]
        for U, L in ((T_, Mi), (Mi, B)): two(s, U[0], U[1], L[1], C['string']); two(s, U[0], L[1], L[0], C['string'])
    # he runs: tongues of dough that have slipped over the edge of a fold and hang there
    s.part('run', 'belly')
    for a_, u0, u1, w in ((-.92, 214, 118, 34), (.05, 200, 120, 26)):
        P = []
        for t_, ww in ((0, .75), (.35, .7), (.75, 1.), (1., .55)): u = u0 + (u1 - u0) * t_; R0 = radius(u) * 1.04 + (4, 9, 17, 9)[int(t_ * 3.1)]; P.append([s.v((R0 + (9 if x_ == 0 else 0)) * math.sin(a_ + x_ * ww * w / 250), u, -(R0 + (9 if x_ == 0 else 0)) * math.cos(a_ + x_ * ww * w / 250), 'belly') for x_ in (-1, 0, 1)])
        for A_, B_ in zip(P, P[1:]):
            for x_ in (0, 1): s.tri(A_[x_], A_[x_ + 1], B_[x_ + 1], C['skin']); s.tri(A_[x_], B_[x_ + 1], B_[x_], C['skin'])
        tip = s.v((radius(u1) + 6) * math.sin(a_), u1 - 16, -(radius(u1) + 6) * math.cos(a_), 'belly')
        for x_ in (0, 1): s.tri(P[-1][x_], P[-1][x_ + 1], tip, C['low'])
    # blisters: he is alive with gas; two have burst
    s.part('blister', 'belly')
    for a_, u, r, burst in ((-.6, 172, 44, 0), (.42, 262, 34, 1), (.3, 112, 40, 0), (-1.5, 140, 40, 1)):
        R0 = radius(u) + 3; lab = 'base' if u < 100 else 'belly' if u < 222 else 'chest'; o = np.array((math.sin(a_), .12, -math.cos(a_))); o /= np.linalg.norm(o); t = np.array((math.cos(a_), 0, math.sin(a_))); b = np.cross(t, o); c = np.array((math.sin(a_) * R0, u, -math.cos(a_) * R0))
        v = [s.v(*(c - o * 8 + (t * math.cos(tau * k / 7) + b * math.sin(tau * k / 7)) * r), lab) for k in range(7)]; w = [s.v(*(c + o * r * (.42 if not burst else .3) + (t * math.cos(tau * k / 7) + b * math.sin(tau * k / 7)) * r * .6), lab) for k in range(7)]; tip = s.v(*(c + o * (r * .56 if not burst else -2)), lab)
        for k in range(7): j = (k + 1) % 7; s.tri(v[k], v[j], w[j], C['blis2'] if not burst else C['skin2']); s.tri(v[k], w[j], w[k], C['blis2'] if not burst else C['skin2']); s.tri(w[k], w[j], tip, C['blis'] if not burst else C['hole2'])
    # what is left of his tub: staves the dough has run through, and a hoop
    s.part('tub', 'base', flat=True)
    for a_, high, lean, w in ((2.98, 128, .34, 52), (3.28, 214, .34, 52), (3.58, 176, .34, 52), (3.88, 236, .34, 52), (4.18, 118, .34, 52)):
        o = np.array((math.sin(a_), 0, -math.cos(a_))); t = np.array((math.cos(a_), 0, math.sin(a_))); P = lambda d, u, x: s.v(*(o * (292 + u * lean + d) + t * x + np.array((0, u, 0))), 'base'); wd = (WOOD, WOOD2, WOOD3)[int(high) % 3]
        out = [P(12, 0, -w), P(12, 0, w), P(12, high - 20, w), P(12, high + 14, w * .3), P(12, high - 6, -w)]; inn = [P(-8, 0, -w), P(-8, 0, w), P(-8, high - 20, w), P(-8, high + 14, w * .3), P(-8, high - 6, -w)]
        for F in (out, inn): two(s, F[0], F[1], F[2], wd if F is out else WOOD2); two(s, F[0], F[2], F[4], wd if F is out else WOOD2); two(s, F[4], F[2], F[3], wd if F is out else WOOD2)
        for k in range(5): j = (k + 1) % 5; two(s, out[k], out[j], inn[j], WOOD3); two(s, out[k], inn[j], inn[k], WOOD3)
        for u in (74, 116):
            if high > u + 26: e = [P(24, u, -w - 9), P(24, u, w + 9), P(24, u + 22, w + 9), P(24, u + 22, -w - 9)]; two(s, e[0], e[1], e[2], IRON); two(s, e[0], e[2], e[3], IRON)
    # arms: ropes of dough, thinnest above, heaviest at the fist; no elbow, no finger
    for q, n in ((1, 'L'), (-1, 'R')):
        s.part('arm' + n, 'arm' + n)
        rings = s.limb([((q * 196, 270, -8), 70, 66), ((q * 262, 262, -20), 58, 56), ((q * 316, 214, -44), 46, 46), ((q * 326, 154, -84), 52, 50), ((q * 312, 100, -140), 70, 60)], lambda seg, k: C['skin'] if seg % 2 else C['skin2'], ridge=(q, 0, 0), sides=7, stagger=True, crest=0, hollow=0, end=None, labels=['chest', 'arm' + n, 'arm' + n, 'fore' + n, 'hand' + n])
        s.part('hand' + n, 'hand' + n); a = s.ring((q * 300, 66, -196), 92, 58, 8, axis=(0, -.35, -1), label='hand' + n); s.bridge(rings[-1], a, C['skin']); s.cap(a, C['low'])
        for dx, r, reach in ((-60, 41, -300), (6, 47, -322), (70, 40, -294)):          # three folds, as a fist that has been in dough
            s.limb([((q * (300 + dx * .82), 78, -196), r * .8, r * .8), ((q * (300 + dx), 62, -238), r, r * 1.08), ((q * (300 + dx * 1.04), 44, reach + 24), r * .92, r * .86), ((q * (300 + dx), 20, reach), r * .42, r * .36)], [C['skin'], C['skin'], C['low']], ridge=(0, 1, 0), sides=7, stagger=False, crest=0, hollow=0)
    # the baker's towel, flung over his left shoulder as a baker has it: a narrow strip, front to back, two blue stripes at either end
    s.part('cloth', 'chest', priority=1); lin, lin2, blu = (LIN, LIN2, BLU) if not baked else (CHAR, CHAR2, SCO)
    way = [(45, 142, 92, 72), (46, 180, 94, 68), (47, 202, 94, 68), (48, 222, 94, 70), (53, 276, 92, 58), (63, 334, 88, 42), (82, 362, 84, 30), (102, 334, 86, 46), (111, 272, 92, 62), (115, 214, 96, 74), (117, 190, 97, 72), (119, 166, 98, 70), (122, 118, 100, 76)]; G = []          # angle from the front, up, width, off the skin
    for j, (deg, u, w, off) in enumerate(way):
        a = math.radians(deg); row = []
        for x, fold in ((-.5, 4), (-.12, 14), (.2, 5), (.5, 9)):
            b = a + x * w / 250; hem = (0, -22, 6, -14)[(-.5, -.12, .2, .5).index(x)] if j in (0, len(way) - 1) else 0; ww = float(np.interp(u, [r[0] for r in ROWS], [(r[2] if math.cos(b) > 0 else r[3]) * abs(math.cos(b)) + r[1] * abs(math.sin(b)) for r in ROWS])); R0 = min(ww, 1.05 * radius(u)) + off + fold; tilt = 26 * x * (1 if 4 <= j <= 7 else 0)
            row.append(s.v(R0 * math.sin(b), u + hem + tilt, -R0 * math.cos(b), 'belly' if u < 215 else 'chest'))
        G.append(row)
    for j in range(len(way) - 1):
        for k in range(3): c = blu if j in (1, 10) else (lin, lin2, lin)[k]; two(s, G[j][k], G[j][k + 1], G[j + 1][k + 1], c); two(s, G[j][k], G[j + 1][k + 1], G[j + 1][k], c)
    # the baker's peel, left in him: somebody tried. A long ash shaft, the blade broad and nearly square, its corners worn, flour on it
    s.glow('peel', 0); s.part('peel', 'peel', flat=True)
    A = np.array((48, 470, 66), float); ax = np.array((.40, .84, .40)); ax /= np.linalg.norm(ax); ac = np.array((1, -.25, -.4)); ac = ac - ax * ac.dot(ax); ac /= np.linalg.norm(ac); nr = np.cross(ac, ax); P = lambda d, w, t: tuple(A + ax * d + ac * w + nr * t)
    s.bar([tuple(A - ax * 60), tuple(A + ax * 176)], 12, WOOD2, n=6); O = [(158, 14), (176, 58), (190, 76), (300, 82), (326, 74), (336, 50)]
    F, B = [[(s.v(*P(d, -w, t)), s.v(*P(d, w, t))) for d, w in O] for t in (7, -7)]
    for V, flip in ((F, 0), (B, 1)):
        for i, ((a0, a1), (b0, b1)) in enumerate(zip(V, V[1:])):
            c = (WOOD, WOOD3, WOOD3, h(8, 1, 74) if not baked else CHAR2, WOOD if not baked else CHAR2)[i]
            for t in ((a0, a1, b1), (a0, b1, b0)): s.tri(*(t if not flip else t[::-1]), c)
    for i in range(len(O) - 1):
        for k in (0, 1): q = (F[i][k], F[i + 1][k], B[i + 1][k], B[i][k]); q = q if k else q[::-1]; s.tri(q[0], q[1], q[2], WOOD2); s.tri(q[0], q[2], q[3], WOOD2)
    q = (F[-1][0], F[-1][1], B[-1][1], B[-1][0]); two(s, q[0], q[1], q[2], WOOD2); two(s, q[0], q[2], q[3], WOOD2)
    s.glow('body', 0)
    # the pinch he throws
    s.part('lump', 'lump')
    r0 = s.ring((0, 148, 0), 26, 26, 7, label='lump'); r1 = s.ring((0, 172, 0), 38, 38, 7, turn=25, label='lump'); r2 = s.ring((0, 196, 0), 24, 24, 7, label='lump')
    s.tube([r0, r1, r2], C['skin'], close=None); s.fan(list(reversed(r0)), (0, 134, 0), C['low']); s.fan(r2, (0, 212, 0), C['ring'])
    # baked, the crust has burst where it could not stretch: cut into the skin itself, the crumb in it
    if baked:
        for a_, u0, u1, w, part in ((-.95, 90, 250, 40, 'body'), (1.35, 84, 210, 44, 'body'), (.32, 76, 166, 34, 'body'), (-2.6, 90, 200, 40, 'body')):
            R0, R1 = radius(u0), radius(u1); s.slit((R0 * math.sin(a_), u0, -R0 * math.cos(a_)), (R1 * math.sin(a_ + .15), u1, -R1 * math.cos(a_ + .15)), w, C['seam'], part=part)
        for q, n in ((1, 'L'), (-1, 'R')):
            for a, b in (((262, 318, -20), (322, 262, -44)), ((362, 210, -44), (372, 150, -84)), ((366, 140, -90), (362, 90, -150))): s.slit((q * a[0], a[1], a[2]), (q * b[0], b[1], b[2]), 34, C['seam'], part='arm' + n)
    # the end of him: six slices, their crumb to the front
    s.glow('slices')
    for k, (z0, z1) in enumerate(CUT):
        s.part(f'slice{k}', f'cut{k}'); half = lambda u, z: math.sqrt(max(0, radius(u) ** 2 - z * z)); mid_ = min(abs(z0), abs(z1)) if z0 * z1 > 0 else 0
        top = max(u for u in range(10, 514, 2) if radius(u) > mid_ + 30); us = [4 + (top - 4) * q for q in (0, .2, .5, .78, .94)]
        O = [(max(34, half(u, mid_)), u) for u in us] + [(max(20, half(top, mid_) * .55), top + 6)]; O = O + [(-x, u) for x, u in reversed(O)]; n = len(O); cu = sum(u for _, u in O) / n
        f, inn, b = [s.v(x, u, z0) for x, u in O], [s.v(x * .88, cu + (u - cu) * .88 + 2, z0 - 1) for x, u in O], [s.v(x, u, z1) for x, u in O]; c0, c1 = s.v(0, cu, z0 - 1), s.v(0, cu, z1)
        for i in range(n):
            j = (i + 1) % n; crust = C['ring'] if i in (4, 6) else C['crust']
            s.tri(f[i], f[j], inn[j], C['crust']); s.tri(f[i], inn[j], inn[i], C['crust']); s.tri(inn[i], inn[j], c0, C['crumb']); s.tri(b[j], b[i], c1, C['crumb'] if k < 5 else C['crust']); s.tri(f[j], f[i], b[i], crust); s.tri(f[j], b[i], b[j], crust)
        for _ in range(5):
            u = rnd.uniform(60, max(80, top - 90)); w = half(u, mid_) * .72; x = rnd.uniform(-w, w); r = rnd.uniform(11, 24); v = [s.v(x + r * 1.3 * math.cos(tau * i / 5 + 1), u + r * math.sin(tau * i / 5 + 1), z0 - 4) for i in range(5)]; [s.tri(v[0], v[i + 1], v[i], C['pore']) for i in (1, 2, 3)]; [s.tri(v[0], v[i], v[i + 1], C['pore']) for i in (1, 2, 3)]
    return s


def save(baked, path):
    R = skeleton(); s = build(baked); R.pins(s); m = s.finish(R.numbers()).even(2); m.save(path); print(path.name if not baked else 'low', len(s.F), 'triangles')
    return R, s


if __name__ == '__main__':
    save(True, HERE / 'low' / 'model.bin')
    R, s = save(False, HERE / 'model.bin')
    sys.path.insert(0, str(HERE))
    import clips
    clips.make(R, s)
