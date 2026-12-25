"""The things the lair is made of, each drawn where it stands (osrskit.lair). U: the top of the disc; the water is 0."""
import sys, math, random
from pathlib import Path
K_ = Path(__file__).resolve().parents[1] / 'U/kit'; sys.path.append(str(K_ if K_.exists() else Path(__file__).resolve().parents[2] / 'kit'))
import numpy as np
h_black = 0
from osrskit.lair import *
from palette import *
from osrskit.effects import curve
U = 128
rad, deg = math.radians, math.degrees
def spun(t):
    """Local (x across, up, z out from the middle) -> the lair, turned to compass angle t."""
    s, c = math.sin(rad(t)), math.cos(rad(t)); return lambda x, u, z: (x * c + z * s, u, -x * s + z * c)
def way(t): s, c = math.sin(rad(t)), math.cos(rad(t)); return lambda x, u, z: np.array((x * c + z * s, u, -x * s + z * c), float)

# ================================================================ the floor: the mould he was kept in
POOL = (3, 1, -1, -4)                                                                # light falls outward: one step a course
COURSE = [(2.25, 3.7, 1), (3.7, 5.2, 2), (5.2, 6.6, 2), (6.6, 8.38, 3)]
def half(r):
    """Half the width of the channel of one of his arms, r tiles out; at the end it opens for the hand."""
    return .31 if r < 5.6 else .36 if r < 6.5 else .36 + (r - 6.45) / 1.93 * .42
JOINTS = []
def floor(p, R):
    base = U - 13; p.part('bed'); k0 = len(p.F)
    for r0, r1 in ((9.3, 8.4), (8.4, 7.2), (7.2, 5.9), (5.9, 4.6), (4.6, 3.4), (3.4, 2.2)):         # small faces: a huge one is painted over the stones that lie on it when the camera is near
        for k in range(36): p.pane([at(10 * k, r0, base), at(10 * k + 10, r0, base), at(10 * k + 10, r1, base), at(10 * k, r1, base)], K)
    p.part('slab')
    for k in range(8):
        a0 = 22.5 + 45 * (k - 1); m = a0 + 22.5
        for j, (r0, r1, n) in enumerate(COURSE):
            e = lambda r, f: at(a0 + deg(math.asin(half(r) / r)) + f * (45 - 2 * deg(math.asin(half(r) / r))), r, base)
            cut = [0] + sorted((i + 1) / n + R.uniform(-.07, .07) for i in range(n - 1)) + [1]
            for f0, f1 in zip(cut, cut[1:]):
                JOINTS.extend([(e(r1, f0), e(r1, f1)), (e(r0, f1), e(r1, f1))] if j > 0 else [])
                rm = r0 + (r1 - r0) * R.uniform(.4, .6); two = j and R.random() < .3
                for q0, q1 in ((r0, rm), (rm, r1)) if two else ((r0, r1),):
                    c = lighter(FLOOR[R.choice((0, 1, 1, 2, 2, 3))], POOL[j]); q = [e(q0, f0), e(q0, f1), e(q1, f1), e(q1, f0)]
                    if j and R.random() < .07: broken(p, q, R, c)
                    else: p.plate(q, 15 + R.uniform(-.5, .5), c, joint=1.1, edge=1.6, side=SIDE, tilt=.3, rnd=R, chip=.06)
    p.part('mould')
    for k in range(8):                                                    # the channels: a dark bottom, and ridges between where his fingers lay
        W = spun(22.5 + 45 * k); rr = [2.0, 5.6, 6.45, 7.4, 8.45]; L = [[W(s * half(r) * 1.05 * T, base + 1.5, r * T) for r in rr] for s in (-1, 1)]; p.band(L[0], L[1], lambda i: MOULD if i < 2 else MOULDD, loop=False)
        for x in (-.36, -.12, .12, .36): p.plate([W((x - .035) * T, base + 1, 7.35 * T), W((x + .035) * T, base + 1, 7.35 * T), W((x * 1.25 + .06) * T, base + 1, 8.4 * T), W((x * 1.25 - .06) * T, base + 1, 8.4 * T)], 11, lighter(FLOOR[0], -4), edge=2, side=SIDE)
        p.plate([W(-.3 * T, base + 1, 5.62 * T), W(.3 * T, base + 1, 5.62 * T), W(.32 * T, base + 1, 5.9 * T), W(-.32 * T, base + 1, 5.9 * T)], 7, MOULD, edge=5, side=MOULDD)       # the ring of his cuff
    p.band([at(a, 2.3, base + 1) for a in range(0, 360, 15)], [at(a, 1.7, base + 2) for a in range(0, 360, 15)], MOULD); p.band([at(a, 1.7, base + 2) for a in range(0, 360, 15)], [at(a, .02, base - 8) for a in range(0, 360, 15)], MOULDD)
def broken(p, q, R, c):
    """A slab struck in four: the shards meet in one point off the middle and lie unevenly, some sunk."""
    P = np.array(q, float); m = P[0] * R.uniform(.2, .4) + P[2] * R.uniform(.2, .4); s = 1 - 0; w = R.uniform(.35, .65), R.uniform(.35, .65); m = P[0] * (1 - w[0]) * (1 - w[1]) + P[1] * w[0] * (1 - w[1]) + P[2] * w[0] * w[1] + P[3] * (1 - w[0]) * w[1]; mid = [P[i] + (P[(i + 1) % 4] - P[i]) * R.uniform(.35, .65) for i in range(4)]
    for i in range(4): p.plate([m, mid[i - 1], P[i], mid[i]], R.choice((6, 10, 13, 15)), c if R.random() < .7 else lighter(c, -2), joint=1.4, edge=2, side=SIDE, tilt=1.6, rnd=R)

# ================================================================ the rim and what the disc stands on
def rim(p, R):
    p.part('rim'); n = 56
    for k in range(n):                                                    # a band of teeth like the band round his own face; much of its colour is gone
        a, b = 360 * k / n, 360 * (k + 1) / n; m = (a + b) / 2; y = U - 6
        p.plate([at(a, 8.42, y), at(b, 8.42, y), at(b, 9.0, y), at(a, 9.0, y)], 7, SIDE, joint=1, edge=1)
        lost = R.random(); c = LIDD if lost < .22 else GOLDD if lost < .3 else RIM[0]
        if lost < .86: p.plate([at(a + .5, 8.92, y + 7), at(b - .5, 8.92, y + 7), at(m, 8.5, y + 7)], 4, c, edge=2, side=SIDE)
    n = 40
    for k in range(n):
        a, b = 360 * k / n + R.uniform(-.8, .8), 360 * (k + 1) / n + R.uniform(-.8, .8); g = R.random(); y = U - 8; r1 = 9.72 - (.2 if g < .15 else 0)
        p.plate([at(a, 9.0, y), at(b, 9.0, y), at(b, r1, y), at(a, r1, y)], 34 + R.uniform(-3, 3) - (12 if g < .12 else 0), RIM[R.choice((0, 1, 1, 2))], joint=1.5, edge=7, side=FLOOR[0], tilt=3, rnd=R, chip=.2)
    for j, (u0, u1, r0, r1) in enumerate(((76, 122, 9.36, 9.46), (28, 74, 9.3, 9.4), (-30, 26, 9.24, 9.34))):
        for k in range(n):
            a, b = 360 * (k + j / 2) / n, 360 * (k + 1 + j / 2) / n; m = at((a + b) / 2, 1)
            p.plate([at(a, r0, u0), at(b, r0, u0), at(b, r1, u1), at(a, r1, u1)], 9, (FLOOR[1], FLOOR[0], WATER[5])[j], joint=2, edge=4, out=m, side=SIDE, tilt=3, rnd=R)
    p.band([at(a, 9.32, 121) for a in range(0, 360, 12)], [at(a, 9.2, -20) for a in range(0, 360, 12)], K, look=(0, 1, 0)); q = p.P
    k0 = len(p.F) - 60                                                    # the dark core looks outward
    for i in range(k0, len(p.F)):
        f = p.F[i]; A = np.array([p.P[j] for j in f], float); c = A.mean(0) * (1, 0, 1)
        if np.cross(A[1] - A[0], A[2] - A[0]) @ c < 0: p.F[i] = (f[0], f[2], f[1])

# ================================================================ a hand of the moon
ARM0 = 440
def hand_rig(name, t, reach=0.):
    """Joints of a hand: the whole of it about the foot of the arm, three to a finger, one for the thumb."""
    from osrskit.rig import Rig
    W = way(t); z0 = 10.25 * T - reach; g = Rig(name); g.joint('hand', None, W(0, -60, z0 + ARM0)); Y = U
    for i, x in enumerate((-105, -35, 35, 105)): g.joint(f'f{i}a', 'hand', W(x, Y + 150, z0 + 20)); g.joint(f'f{i}b', f'f{i}a', W(x * 1.05, Y + 170, z0 - 86)); g.joint(f'f{i}c', f'f{i}b', W(x * 1.12, Y + 118, z0 - 186))
    g.joint('t', 'hand', W(0, Y + 80, z0 + 120)); return g
def lifted(t, a):
    """A turn that lifts what lies toward the middle of the floor: a degrees about the hand's own cross axis, as the rig wants it."""
    from osrskit.rig import euler
    k = way(t)(1, 0, 0); k = k / np.linalg.norm(k); a = rad(a); C = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return euler(np.eye(3) + math.sin(a) * C + (1 - math.cos(a)) * C @ C)
def hand(p, t, R, side=1, lost=(), spread=1., lift=0., reach=0., phase=0.):
    """One of her eight hands, built of hewn blocks: out of the water, over the rim, fingers on the floor's edge. side: where the thumb is. lost: fingers (0 to 3) torn off. phase: hers, cut into its back."""
    W = way(t); z0 = 10.25 * T - reach; Y = U + lift; cut = dict(edge=6, joint=1.2, rnd=R, rough=2.6)
    worn = lambda c: [lighter(q, R.choice((0, 0, 0, -2, -3, 2))) for q in c]
    B = lambda a, b, wa, ha, wb, hb, cols=HAND, **k: p.stone(W(*a), W(*b), wa, ha, wb, hb, up=k.pop('up', W(0, 1, -.25)), cols=worn(cols), **{**cut, **k})
    top_ = lambda z: Y + 201 - (z - z0 - 12) * .26; M = lambda x, z, d: W(x, top_(z) + d, z); UP = W(0, 1, .26)
    for i, x in enumerate((-105, -35, 35, 105)):
        w = (56, 63, 64, 58)[i if side > 0 else 3 - i]; l = (.9, 1.02, 1.05, .86)[i if side > 0 else 3 - i]; x1 = x * 1.05 * spread; x2 = x * 1.12 * spread; a = (x, Y + 158, z0 + 12); b = (x1, Y + 178 + 6 * (i in (1, 2)), z0 - 88 * l); c = (x2, Y + 120, z0 - 188 * l); d = (x2 * 1.02, U + 22, z0 - 238 * l)
        p.part('finger', f'f{i}a')
        if i in lost: B(a, (x1, Y + 172, z0 - 50 * l), w, 66, w - 4, 60, rough=7); continue
        B(a, b, w, 68, w, 62)
        if i == (1 if side > 0 else 2): m0, m1 = [tuple(np.array(a) * (1 - f) + np.array(b) * f) for f in (.40, .62)]; B(m0, m1, w + 7, 76, w + 7, 72, cols=[LID, LIDD, LIDD, K], edge=3, rough=0)          # a ring on one finger
        p.part('finger', f'f{i}b'); B(b, c, w, 62, w - 5, 54, up=W(0, 1, -.8)); p.part('finger', f'f{i}c'); B(c, d, w - 5, 54, w - 16, 40, up=W(0, .4, -1))
        p.plate([W(d[0] - 15, U + 26, d[2] - 21), W(d[0] + 15, U + 26, d[2] - 21), W(d[0] + 14, U + 62, d[2] - 14), W(d[0] - 14, U + 62, d[2] - 14)], 5, NAIL, edge=3, out=W(0, .3, -1), side=HAND[1])
    p.part('palm', 'hand')
    for i, x in enumerate((-102, -34, 34, 102)):                          # the bones of the hand, each of two stones, the joints not in line
        f = (.38, .6, .45, .62)[i]; a, b = (x * .93, Y + 96, z0 + 205), (x, Y + 158, z0 + 12); m = tuple(np.array(a) * (1 - f) + np.array(b) * f); B(a, m, 66, 112, 67, 100); B(m, b, 67, 100, 68, 84)
        p.plate([M(x + 22 * math.sin(k * 1.047), z0 + 14 + 20 * math.cos(k * 1.047), -5) for k in range(6)], 12, HAND[0], edge=6, out=UP, side=HAND[2])                          # knuckle
    e = [math.pi * k / 8 for k in range(9)]; r, zc = 50, z0 + 112; q = lambda x, v: (x, zc - v); n = 14                              # her phase, sunk in a ring on the back of the hand
    ring_ = lambda r, d: [M(*q(r * math.sin(math.tau * k / n), r * math.cos(math.tau * k / n)), d) for k in range(n)]
    p.band(ring_(r + 14, -4), ring_(r + 10, 17), HAND[2], look=UP); p.band(ring_(r + 10, 17), ring_(r + 2, 17), HAND[0], look=UP); p.band(ring_(r + 2, 17), ring_(r, 11), HAND[3], look=UP)
    c_ = r - 1                                                            # lit and dark side lie edge to edge: one over the other would be sorted wrong
    for k in range(8):
        for f0, f1, col in ((1, -phase, FACE[0]), (-phase, -1, HAND[3])):
            q4 = [(c_ * f * math.sin(x), c_ * math.cos(x)) for f, x in ((f0, e[k]), (f0, e[k + 1]), (f1, e[k + 1]), (f1, e[k]))]
            if abs(f0 - f1) > .04: p.pane([M(*q(*v), 12) for v in dict.fromkeys((round(x, 3), round(y, 3)) for x, y in q4)], col, look=UP)
    s = side; p.part('thumb', 't'); B((s * 118, Y + 66, z0 + 150), (s * 176, Y + 92, z0 + 35), 84, 86, 66, 70); B((s * 176, Y + 92, z0 + 35), (s * 200, Y + 88, z0 - 55), 64, 66, 56, 54); B((s * 200, Y + 88, z0 - 55), (s * 178, U + 24, z0 - 128), 56, 54, 40, 38, up=W(0, 1, -.6))
    p.part('moss', 'hand')
    for x in (-68, 0, 68, -68, 0, 68, 30, -96):                           # moss has settled in the joints on the back of the hand
        z = z0 + R.uniform(34, 185); l, w = R.uniform(14, 34), R.uniform(5, 11)
        if R.random() < .25 or math.hypot(x, z - zc) < r + 22: continue
        p.pane([M(x + R.uniform(.6, 1.2) * w * math.sin(i * .785), z + R.uniform(.7, 1.2) * l * math.cos(i * .785), 3) for i in range(8)], MOSS[R.choice((0, 0, 1))])
    p.part('cuff', 'hand'); B((0, Y + 100, z0 + 198), (0, Y + 90, z0 + 214), 276, 158, 278, 160, edge=5, rough=1); B((0, Y + 92, z0 + 212), (0, Y + 70, z0 + 246), 268, 146, 272, 150, cols=[LIDD, LIDD, LIDD, K], edge=3, rough=0); B((0, Y + 70, z0 + 246), (0, Y + 58, z0 + 262), 282, 162, 284, 164, edge=5, rough=1)
    for k in range(9):                                                    # the band of teeth, as on the rim and on his own face; some of it has dropped out
        x = (k - 4) * 28; g_ = lambda x, f, d: W(x, Y + 155 - 22 * f + d, z0 + 252 + 32 * f)
        if R.random() < .16: continue
        p.plate([g_(x - 13, .95, 0), g_(x + 13, .95, 0), g_(x, .08, 0)], 5, HAND[1] if k % 3 else GOLDD, edge=2, out=W(0, 1, .7), side=HAND[3])
    p.part('arm', 'hand'); A_ = lambda f: (Y + 58 + (-60 - Y - 58) * f, z0 + 262 + (ARM0 - 262) * f); c0, c1 = A_(0), A_(1.02); p.stone(W(0, c0[0], c0[1]), W(0, c1[0], c1[1]), 236, 130, 250, 146, up=W(0, 1, .9), cols=[K2] * 4)
    for j, (f0, f1) in enumerate(((0, .27), (.27, .58), (.58, 1))):       # the arm: courses of three and four stones round a dark core, a stone gone here and there, a carved band between
        cuts = (-1, -.36, .30, 1) if j % 2 == 0 else (-1, -.58, .04, .52, 1); (y0, za), (y1, zb) = A_(f0), A_(f1); w0, w1 = 131 + 6 * f0, 131 + 6 * f1
        for a, b in zip(cuts, cuts[1:]):
            if j and R.random() < .12: continue
            m = (a + b) / 2; B((m * w0, y0 + R.uniform(-3, 3), za), (m * w1, y1 + R.uniform(-3, 3), zb), (b - a) * w0, 152 + 8 * f0, (b - a) * w1, 156 + 8 * f1, cols=HAND if j == 0 else [HAND[1], HAND[2], HAND[2], HAND[3]], up=W(0, 1, .9), rough=4)
        if j == 0: (ya, z_) = A_(f1 - .035); (yb, z2) = A_(f1 + .035); B((0, ya, z_), (0, yb, z2), 278, 170, 279, 171, cols=[HAND[0], HAND[1], HAND[2], HAND[3]], edge=4, up=W(0, 1, .9), rough=1)
def grip(t, c, sd):
    """She takes hold again: the fingers rise one after another, the hand comes in, and they close on the rim. c: cycle, held at the end."""
    o = {}; w = way(t)(0, 0, 1)
    for i in range(4): k = i if sd > 0 else 3 - i; up_ = curve((6 * k, 0), (26 + 5 * k, 1), (46 + 3 * k, 1), (54 + 2 * k, 0))(c); o[f'f{i}a'] = lifted(t, 33 * up_ - 5 * curve((52, 0), (64, 1))(c)); o[f'f{i}c'] = lifted(t, -34 * up_ - 8 * curve((52, 0), (64, 1))(c))
    m = curve((20, 0), (50, 1), (60, 1.15), (74, 1))(c); o['hand.move'] = tuple(-52 * m * w + np.array((0, 10 * curve((10, 0), (36, 1), (54, 0))(c), 0))); o['t'] = lifted(t, 12 * curve((10, 0), (34, 1), (50, 1), (58, 0))(c)); return o
def shift(t, c, sd):
    """Once in a long while: four fingers rise and settle, little finger first, and the wrist gives a little."""
    o = {}; w = way(t)(0, 0, 1)
    for i in range(4): k = i if sd > 0 else 3 - i; u = curve((14 * k, 0), (14 * k + 26, 1), (14 * k + 40, 1), (14 * k + 52, 0))(c); o[f'f{i}a'] = lifted(t, 13 * u); o[f'f{i}c'] = lifted(t, -20 * u)
    o['hand.move'] = tuple(9 * w * curve((0, 0), (50, 1), (88, 1), (118, 0))(c)); return o

# ================================================================ her face
LIDS = {}
def face(p, R, eyes=None):
    """The moon asleep on her back in the water, tilted 46 degrees so that she faces the camera, a crescent behind her. One smooth mask in one paint; eyes, brow, nose and mouth
    are carved pieces of their own laid on it, so every border of a paint is an edge of the stone."""
    tilt = rad(46); C, S = math.cos(tilt), math.sin(tilt); z0, y0 = 11.6 * T, -34; LEN = 570.; HW = 282.
    P = lambda x, v, d: (x, y0 + v * LEN * S + d * C, z0 + v * LEN * C - d * S); out = np.array((0, C, -S)); g = lambda x, s: math.exp(-(x / s) ** 2); behind = np.array(P(0, .5, -900))
    wide = lambda v: HW * math.sqrt(max(.02, 1 - (abs(v - .56) / (.60 if v < .56 else .50)) ** 2.5))
    def d(x, v):
        f = min(1, abs(x) / wide(v)); z = 185 * (1 - f ** 2.5) ** .55 * (1 - .4 * max(0, .3 - v) / .3) * (1 - .5 * max(0, v - .8) / .2)
        return z + 26 * g(abs(x) - 140, 62) * g(v - .42, .09) - 34 * g(abs(x) - 112, 70) * g(v - .6, .075) + 20 * g(x, 46) * g(v - .13, .055) + 14 * g(x, 90) * g(v - .27, .07) + 12 * g(v - .73, .05)
    F_ = [0, .1, .21, .32, .43, .54, .65, .76, .87, .95, 1]; V = [.0, .05, .1, .15, .2, .26, .32, .38, .44, .5, .55, .6, .65, .7, .75, .81, .87, .93, .985]; face.space = P, d, out; p.part('face'); k0 = len(p.F)
    I = [[p.v(*P(s * f * wide(v), v, d(s * f * wide(v), v)), new=True) for s, f in [(-1, f) for f in F_[:0:-1]] + [(1, f) for f in F_]] for v in V]
    for a, b, v in zip(I, I[1:], V):
        for k in range(len(a) - 1): p.quad(a[k], a[k + 1], b[k + 1], b[k], FACE[3] if v < .05 else FACE[2] if v < .1 or k in (0, len(a) - 2) else FACE[1], int(k < len(a) // 2))
    p._look(k0, None, behind)
    def laid(line, hi, col, side, lo=-4):                                  # a carved piece: outline [(x, v)], its top drawn in to the points of `hi` [(x, v, height)]
        A = [P(x, v, d(x, v) + lo) for x, v in line]; B = [P(x, v, d(x, v) + h_) for x, v, h_ in hi]; k = len(p.F); p.apart = True; a, b = p.pts(A), p.pts(B); p.apart = False
        for i in range(len(a)): j = (i + 1) % len(a); p.quad(a[i], a[j], b[j], b[i], side)
        p.cap(b, col); p._look(k, None, np.mean(A, 0) - out * 300)
    whole = p
    for s in (1, -1):
        e = [(-66, .012), (-46, .036), (-14, .048), (18, .046), (46, .030), (66, .004), (44, -.032), (16, -.050), (-16, -.050), (-46, -.030)]; X = lambda q: (s * (112 + q[0]), .590 + q[1])
        p = eyes or whole; p.part('eye', 'eyes'); laid([(s * (112 + .98 * x), .59 + .98 * v) for x, v in e], [(s * (112 + .95 * x), .59 + .95 * v, 1) for x, v in e], FACE[4], FACE[4], -3); laid([X((.93 * x, .9 * v)) for x, v in e], [(*X((.8 * x, .74 * v)), 9) for x, v in e], EYE, WATER[0], 0); laid([X((17 * math.sin(i * .785), .032 * math.cos(i * .785) - .002)) for i in range(8)], [(*X((13 * math.sin(i * .785), .026 * math.cos(i * .785) - .002)), 13) for i in range(8)], FACE[4], FACE[4], 6)
        lid = f'lid{s}'; LIDS[lid] = P(s * 112, .643, d(112, .64) + 4); p.part('lid', lid)
        laid([X(q) for q in e], [(*X((.7 * x, .6 * v - .004)), 25) for x, v in e], FACE[0], FACE[1], 0); up_ = [(-60, .018), (-44, .038), (-14, .050), (18, .048), (46, .032), (62, .010)]; lo_ = [(-52, .012), (-38, .022), (-12, .030), (16, .029), (40, .020), (54, .006)]
        p.band([P(*X(q), d(*X(q)) + 5 + 4 * (0 < i < 5)) for i, q in enumerate(up_)], [P(*X(q), d(*X(q)) + 13 + 7 * (0 < i < 5)) for i, q in enumerate(lo_)], LID, look=out, loop=False)      # turquoise only along the fold, as on the moon he carries
        low = [e[5], *e[6:], e[0]]; w = (0, .013, .020, .020, .013, 0); A = [P(*X((1.06 * x, v + .003)), d(*X((x, v))) + 13) for x, v in low]; B = [P(*X((1.1 * x, v - k - .002)), d(*X((x, v))) + 9) for (x, v), k in zip(low, w)]; p.band(A, B, FACE[4], look=out, loop=False)
        for x, v in low[1:-1]: p.pane([P(s * (112 + 1.08 * x) - 6, .59 + v - .012, d(112, .56) + 9), P(s * (112 + 1.08 * x) + 6, .59 + v - .012, d(112, .56) + 9), P(s * (112 + 1.3 * x), .59 + v - .044, d(112, .53) + 9)], FACE[4], look=out)
        p = whole; p.part('brow'); m = [(20, .655), (52, .700), (112, .722), (172, .695), (205, .645)]; laid([(s * x, v + .017) for x, v in m] + [(s * x, v - .017) for x, v in m[::-1]], [(s * x, v + .006, 20) for x, v in m] + [(s * x, v - .010, 15) for x, v in m[::-1]], FACE[0], FACE[2])
    p.part('nose'); laid([(-20, .665), (20, .665), (24, .55), (50, .425), (34, .392), (0, .382), (-34, .392), (-50, .425), (-24, .55)], [(-9, .655, 18), (9, .655, 18), (10, .55, 40), (24, .432, 70), (18, .405, 62), (0, .398, 66), (-18, .405, 62), (-24, .432, 70), (-10, .55, 40)], FACE[0], FACE[1]); [p.pane([P(s * 12, .397, d(0, .39) + 34), P(s * 32, .400, d(0, .39) + 26), P(s * 24, .384, d(0, .39) + 6)], FACE[4], look=(0, -.2, -1)) for s in (1, -1)]
    p.part('lips'); laid([(-86, .286), (-34, .327), (0, .313), (34, .327), (86, .286), (40, .280), (0, .276), (-40, .280)], [(-70, .289, 10), (-30, .312, 28), (0, .304, 26), (30, .312, 28), (70, .289, 10), (36, .287, 26), (0, .284, 30), (-36, .287, 26)], FACE[2], FACE[3]); laid([(-80, .278), (0, .268), (80, .278), (44, .232), (0, .222), (-44, .232)], [(-62, .272, 10), (0, .262, 28), (62, .272, 10), (36, .243, 24), (0, .236, 28), (-36, .243, 24)], FACE[1], FACE[3]); laid([(-88, .285), (0, .278), (88, .285), (0, .266)], [(-84, .284, 5), (0, .276, 14), (84, .284, 5), (0, .268, 14)], FACE[4], FACE[4])
    p.part('mark'); r = 40; e = [math.pi * i / 6 for i in range(7)]; o = [(r * math.cos(i), .845 - r * math.sin(i) / LEN) for i in e]; q = [(r * .94 * math.cos(i), .845 - (r * .42 * math.sin(i) - 8) / LEN) for i in e[-2:0:-1]]
    for i in range(6): A = [o[i], o[i + 1]] + ([q[4 - i], q[5 - i]] if 0 < i < 5 else [q[4]] if i == 0 else [q[0]]); p.pane([P(x, v, d(x, v) + 5) for x, v in A], GOLDL, look=out)        # a crescent on her brow, still gilded
    p.part('crack'); c = [(-250, .52), (-206, .475), (-214, .43), (-160, .36), (-168, .31), (-128, .2)]
    for (x, v), (x2, v2), w in zip(c, c[1:], (7, 9, 8, 7, 5)): p.pane([P(x - w, v, d(x, v) + 4), P(x + w, v, d(x, v) + 4), P(x2 + w - 1, v2, d(x2, v2) + 4), P(x2 - w + 1, v2, d(x2, v2) + 4)], FACE[4], look=out)
    p.part('crown'); n = 26; T0, T1 = -196, 74                              # the crescent behind her: one sickle of stone in five lengths, thick over her right brow, two horns
    def Q(f, side, up_, dr=0): a = rad(T0 + (T1 - T0) * f); w = 150 * math.sin(math.pi * f) ** .85; r = (300 + w + 8 - dr if side else 296 + dr * .5); return P(r * math.sin(a), .56 + r * math.cos(a) / LEN, up_)
    for lo_, hi_ in ((0, 5), (5, 10), (10, 15), (15, 20), (21, 26)):
        g_ = [(lo_ + (hi_ - lo_) * i / 5 + (.12 if i == 0 and lo_ else -.12 if i == 5 and hi_ < n else 0)) / n for i in range(6)]; O_, I_ = [Q(f, 1, -60) for f in g_], [Q(f, 1, -8, 12) for f in g_]; J_ = [Q(f, 0, 6) for f in g_]
        p.band(O_, I_, FACE[2], look=(0, .3, -1), loop=False); p.band(I_, J_, lambda k: FACE[1], look=out, loop=False)
        for i, sgn in ((0, -1), (5, 1)): p.pane([O_[i], I_[i], J_[i], Q(g_[i], 0, -60)], FACE[4], look=np.array(P(*(100 * sgn * np.array((math.cos(rad(T0 + (T1 - T0) * g_[i])), -math.sin(rad(T0 + (T1 - T0) * g_[i])) / LEN))), 0)) - np.array(P(0, 0, 0)))
    for k in range(9):                                                    # small moons cut along the sickle
        f = .22 + .07 * k; m = np.array(Q(f, 1, 0, 12)) * .5 + np.array(Q(f, 0, 6)) * .5; q_ = 9 + 13 * math.sin(math.pi * f); p.pane([tuple(m + np.array((q_ * math.sin(i * 1.047), q_ * math.cos(i * 1.047) * S + 4 * C, q_ * math.cos(i * 1.047) * C - 4 * S))) for i in range(6)], FACE[3] if k % 3 else LIDD, look=out)

# ================================================================ the water: dark; it glows only where stone stands in it
def seg(p, a, b): a, b, p = np.array(a), np.array(b), np.array(p); t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(p - a - (b - a) * t)
def far(a, r):
    """How many tiles a point of the water is from the nearest thing that stands in it."""
    q = (r * math.sin(rad(a)), r * math.cos(rad(a))); k = round((a - 22.5) / 45) * 45 + 22.5; w = lambda z: (z * math.sin(rad(k)), z * math.cos(rad(k)))
    return min(r - 9.42, seg(q, w(10), w(13.4)) - 1.12, math.hypot(q[0] / 1.12, q[1] - 12.7) - 1.5)
LEVEL = [0, .16, .38, .66, 1.0, 1.45, 2.0, 2.8, 3.8]
def water(p):
    p.part('water'); A = [a * 2. for a in range(180)]; rim_ = 17.6; prev = [at(a, 9.2, 2) for a in A]
    R_ = np.arange(9.4, rim_, .06); D = [[far(a, r) for r in R_] for a in A]
    for i, lv in enumerate(LEVEL[1:] + [99]):
        now = []
        for a, d in zip(A, D):
            l = (lv * (1 + .28 * math.cos(rad(a))) + (.09 + .05 * lv) * math.sin(rad(a * 9 + 50 * i)) * math.sin(rad(a * 4 + 31 * i))) if lv < 99 else 99; ok = [r for r, v in zip(R_, d) if v < l]; now.append(at(a, max(ok) if ok else 9.45, 2))
        p.band(prev, now, WATER[i]); prev = now
def shade(p):
    """What a real light would do under her hands: a dark patch on the floor under the fingers, one on the water under the palm. Two layers, see-through, soft at the rim."""
    p.part('shade')
    for k in range(8):
        W = spun(22.5 + 45 * k)
        for (z, u, a, b, al) in ((8.72, U + 30, 1.5, .62, 150), (8.05, U + 5, 1.62, .55, 176), (8.12, U + 6, 1.3, .36, 150), (10.9, 4, 1.75, 1.3, 206), (10.8, 5, 1.3, .9, 206)):
            n = len(p.F); m = 14; e = [W(a * T * math.sin(6.283 * i / m), u, z * T + b * T * math.cos(6.283 * i / m)) for i in range(m)]; c = W(0, u, z * T)
            for i in range(m): p.pane([e[i - 1], e[i], c], h(31, 1, 4))
            p.alpha[n:] = [al] * (len(p.F) - n)
def glints(p, R):
    """Thin bright lines that lie along the lit water, so that it is not one flat paint from near by."""
    p.part('glint'); n = 0
    while n < 190:
        a, r = R.uniform(0, 360), R.uniform(9.9, 14.6); v = far(a, r)
        if not .12 < v < 1.25: continue
        x, _, z = at(a, r); e = .04; gx = far(deg(math.atan2(x + 8, z)) % 360, math.hypot(x + 8, z) / T) - v; gz = far(deg(math.atan2(x, z + 8)) % 360, math.hypot(x, z + 8) / T) - v; g = math.hypot(gx, gz)
        if g < 1e-4: continue
        d_ = np.array((gz, 0, -gx)) / g; s_ = np.array((gx, 0, gz)) / g; o = np.array((x, 4.5, z)); l, w, b = R.uniform(16, 52), R.uniform(1.6, 3.2), R.uniform(-5, 5); i = min(7, sum(v > q * 1.05 for q in LEVEL[1:]))
        p.pane([tuple(o - d_ * l + s_ * b), tuple(o + s_ * w), tuple(o + d_ * l + s_ * b), tuple(o - s_ * w)], lighter(WATER[i], 7)); n += 1
def lilies(p, R):
    p.part('lily'); spots = [(R.uniform(0, 360), R.uniform(13, 14.5)) for _ in range(26)] + [(45 * k + R.uniform(-13, 13), R.uniform(10.9, 13)) for k in range(8) for _ in range(3) if k]
    for a, r in spots:
        if far(a, r) < .5: continue
        for _ in range(R.choice((1, 2, 3, 4))):
            x, _, z = at(a + R.uniform(-4, 4), r + R.uniform(-.5, .5)); q = R.uniform(17, 34); t = R.uniform(0, 6.28); c = LEAF[R.choice((1, 2, 2))]; y = 5 + R.random() * 3
            p.apart = True; m = p.v(x, y, z); o = [p.v(x + q * math.sin(t + i * .72), y + (3 if i % 2 else 1), z + q * math.cos(t + i * .72)) for i in range(9)]; p.apart = False; k0 = len(p.F)
            for i in range(8): p.tri(m, o[i], o[i + 1], c if i % 3 else lighter(c, 4))
            p._look(k0, None, np.array((x, -1e5, z)))
def rubble(p, a, r, up, size, R, cols, sunk=.3):
    """One fallen block, lying as it fell."""
    x, _, z = at(a, r); w, d_, t = size * R.uniform(.8, 1.3), size * R.uniform(.6, 1), R.uniform(0, 6.28); dx, dz = math.sin(t), math.cos(t); y = up - size * sunk
    p.stone((x - dx * w * .5, y + R.uniform(0, size * .5), z - dz * w * .5), (x + dx * w * .5, y + R.uniform(0, size * .5), z + dz * w * .5), d_, d_ * .8, d_ * .95, d_ * .75, up=(R.uniform(-.5, .5), 1, R.uniform(-.5, .5)), cols=cols, edge=size * .1, rnd=R, rough=size * .07)

# ================================================================ the shaft
NS = 24; RW = 14.95; LEANS = .24; STEP = ((146, .10), (330, .12), (520, .06))                    # foot of the wall in tiles from the middle; how far it leans back; ledges (height, depth)
FRIEZE = (166, 312)
def pt(a, r, up):
    """On the sides of a ring of 24 corners."""
    s = 360 / NS; k = math.floor(a / s); f = a / s - k; A, B = (np.array(at(q * s, r / math.cos(math.pi / NS), up)) for q in (k, k + 1)); return tuple(A + (B - A) * f)
def rw(u): return RW + max(u, -20) * LEANS / T + sum(d for h_, d in STEP if u >= h_)
def inward(a): return np.array(at(a, -1.)) / T
def on(a, u, o=0., r=None): return tuple(np.array(pt(a, (rw(u) if r is None else r), u)) + inward(a) * o)          # a point on the wall: compass angle, height, units out of it
def wide_(x): return deg(x / (RW * T))                                                       # units along the wall -> degrees
FALL = [(66, 10.5, 60), (152, 7.5, 150), (287, 12, 40)]                                       # where it has fallen in: middle, half width in degrees, how low it goes
NICHE = [21, 104, 122, 213, 236, 256, 326, 341]
def gone(a, u):
    """How far a point of the wall lies inside a fall (below 0: it stands)."""
    v = -9.
    for c, w, low in FALL: d = abs((a - c + 180) % 360 - 180) / w; v = max(v, (u - low - 560 * d ** 1.7 - 34 * math.sin(a * 2.3) * math.sin(u * .031 + a)) / 100)
    return v
def tint(a, u, c, R):
    """The paint of a stone: the water lights the foot, old water has run down in streaks from the ledges, one course one paint otherwise."""
    s = math.sin(rad(a * 11 + 40)) + math.sin(rad(a * 17 + 100)) + .8 * math.sin(rad(a * 29))
    if u < 60: return h(30, 2, 21)
    if u < 140: return h(30, 2, 19) if R.random() < .8 else c
    if s > 1.25 and (u < 330 or s > 1.6): return h(27, 1, split(c)[2] - 5 + (R.random() < .3) * 2) if s < 2.2 else h(24, 2, 17)
    return c
def flatly(a, u):
    """A slab of the frieze is flat, also where the wall turns a corner behind it: what is carved on it lies in ITS plane. -> f(x, v, out)"""
    A, B = (np.array(on(a + q, u)) for q in (-2.2, 2.2)); s = (B - A) / np.linalg.norm(B - A); O = (A + B) / 2; v = np.array(on(a, u + 60)) - np.array(on(a, u)); v /= np.linalg.norm(v); n = np.cross(s, v); n = n if n @ inward(a) > 0 else -n; return lambda x, w, o: tuple(O + s * x + v * w + n * o)
def relief(p, a, u, pts, o, thick, col, side): f = flatly(a, u); p.plate([f(x, v, o + 4) for x, v in pts], thick, col, edge=2.5, out=inward(a), side=side)
def carve_hand(p, a, u, turn, R, col, side):
    """A hand that reaches sideways for the sun (turn 1 or -1). About 1 tile wide."""
    q = lambda P: [(turn * x, v) for x, v in P]; lose = R.random()
    relief(p, a, u, q([(-62, -20), (-34, -24), (-34, 24), (-62, 20)]), 1, 9, col, side); relief(p, a, u, q([(-31, -28), (2, -30), (6, 28), (-31, 26)]), 1, 12, col, side)
    for i, (v, l) in enumerate(((-24, 44), (-9, 56), (6, 55), (21, 44))):
        if lose < .3 and i == int(lose * 13): continue
        relief(p, a, u, q([(6, v - 6), (l * .6, v - 7 + i * 1.5 - 2), (l, v - 4 + i * 2 - 3), (l, v + 4 + i * 2 - 3), (l * .6, v + 6 + i * 1.5 - 2), (6, v + 6)]), 1, 8, col, side)
    relief(p, a, u, q([(-22, 27), (-8, 27), (14, 46), (8, 54), (-10, 46)]), 1, 8, col, side)
def carve_sun(p, a, u, R, col, side):
    """The sun with eight arms, as they kept him."""
    n = 10; relief(p, a, u, [(30 * math.sin(6.283 * i / n), 30 * math.cos(6.283 * i / n)) for i in range(n)], 1, 13, col, side); lose = R.randrange(14)
    for k in range(8):
        if k == lose: continue
        t = rad(22.5 + 45 * k); s, c = math.sin(t), math.cos(t); w = lambda r, x: (s * r + c * x, c * r - s * x); relief(p, a, u, [w(33, -5), w(46, -5), w(50, -11), w(63, -9), w(63, 9), w(50, 11), w(46, 5), w(33, 5)], 1, 8, col, side)
    for x in (-11, 11): p.pane([flatly(a, u)(x + d, 4 + v, 19.5) for d, v in ((-8, 4 if x < 0 else -1), (8, -1 if x < 0 else 4), (6 if x < 0 else 7, -6), (-7 if x < 0 else -6, -6 + 4))], WALL[0], look=inward(a))
    p.pane([flatly(a, u)(d, v - 12, 19.5) for d, v in ((-12, -6), (-7, 2), (7, 2), (12, -6), (6, -3), (-6, -3))], WALL[0], look=inward(a))
def carve_moon(p, a, u, f, col, side):
    """Her phase: f -1 dark .. 0 half .. 1 full, on a sunk disc with a rim."""
    n = 12; relief(p, a, u, [(44 * math.sin(6.283 * i / n), 44 * math.cos(6.283 * i / n)) for i in range(n)], 1, 5, WALL[0], side)
    e = [math.pi * i / 6 for i in range(7)]; r = 38; A = [(r * math.sin(i), r * math.cos(i)) for i in e]; B = [(-r * f * math.sin(i), r * math.cos(i)) for i in e]
    if f < -.93: return
    f_ = flatly(a, u)
    for i in range(6): p.pane([f_(x, v, 13) for x, v in ([A[i], A[i + 1], B[i + 1], B[i]] if 0 < i < 5 else [A[0], A[1], B[1]] if i == 0 else [A[5], A[6], B[5]])], col, look=inward(a))
def shaft(p, R, gate=10.6):
    """The wall of the shaft, from the water up: a plinth in the light of the water, a course and a ledge, the frieze (her hands hold the sun, between her phases), a ledge, three courses of
    upright stones that lean like shingles, a broken top. It has fallen in at three places, and eight niches are cut into it."""
    arch = lambda a, u: any(abs((a - n + 180) % 360 - 180) < wide_(74) and 336 < u < 512 for n in NICHE)
    def stands(a, u, h_): return not (abs(a - 180) < gate and u > 60 and u < 470) and not arch(a, u + h_ / 2) and gone(a, u + h_ * .6) < 0
    p.part('wall'); ROWS = [(-10, 66, 74, .0), (56, 80, 104, .25), (334, 92, 158, .6), (426, 88, 150, .6), (522, 84, 158, .6), (606, 70, 140, .8)]
    for j, (u, hh, n, ups) in enumerate(ROWS):
        w_ = [R.choice((.6, .8, 1, 1, 1.2, 1.5)) for _ in range(n)]; e = [R.uniform(0, 3)]
        for v in w_: e.append(e[-1] + 360 * v / sum(w_))
        for a, b in zip(e, e[1:]):
            m = (a + b) / 2 % 360
            if not stands(m, u, hh): continue
            if j == 5 and math.sin(rad(m * 3 + 20)) + .7 * math.sin(rad(m * 7)) + R.uniform(-.4, .4) < 0: continue
            near_ = gone(m, u + hh * .6) > -.5; t = hh * (1.03 + R.uniform(-.07, .05) * (j > 1)); lean_ = R.uniform(6, 14) * (j > 1); o = R.uniform(0, 7) + (R.random() < .12) * R.uniform(6, 20) + near_ * R.uniform(0, 14); s = R.uniform(-3, 3) * (1 + 2 * near_)
            c = tint(m, u, WALL[(2, 2, 3, 3, 2, 1)[j]] if R.random() > .2 else WALL[4], R); top = rw(u) + t * LEANS / T
            p.plate([on(a, u + s, lean_), on(b, u - s, lean_), on(b, u + t - s, 0, top), on(a, u + t + s, 0, top)], 11 + o, c, joint=1.2, edge=4.5, out=inward(m), side=WALL[0], tilt=4 + 5 * (j > 1), rnd=R, chip=.12)
    for u, n, c in ((146, 86, 4), (312, 96, 4), (514, 80, 3)):                                 # ledges: capping stones that stand out and catch the light
        e = [360 * (k + R.uniform(-.2, .2)) / n for k in range(n)]; e.append(e[0] + 360)
        for a, b in zip(e, e[1:]):
            m = (a + b) / 2 % 360
            if not stands(m, u + 4, 18) or R.random() < .06 or u == 514 and arch(m, 505): continue
            q = lambda x, d, h_: tuple(np.array(pt(x, rw(u - 2), u)) + inward(m) * d + np.array((0, h_, 0))); p.plate([q(a, 24, 0), q(b, 24, 0), q(b, -22, 0), q(a, -22, 0)], 18, WALL[c] if R.random() < .8 else WALL[3], joint=1.5, edge=5, side=WALL[2], tilt=2.5, rnd=R, chip=.25)
    # the frieze
    u0, u1 = FRIEZE; mid = (u0 + u1) / 2; n = 80; seq = 0
    for k in range(n):
        a, b = 360 * k / n, 360 * (k + 1) / n; m = (a + b) / 2
        if not stands(m, u0, u1 - u0): continue
        if R.random() < .05: continue                                                          # a slab has dropped out: the dark core
        p.plate([on(a, u0), on(b, u0), on(b, u1, 0, rw(u0) + (u1 - u0) * LEANS / T), on(a, u1, 0, rw(u0) + (u1 - u0) * LEANS / T)], 5, tint(m, u0, WALL[1], R), joint=1.5, edge=2, out=inward(m), side=WALL[0], rnd=R, tilt=1.5)
        kind = k % 4; dull = R.random()
        if kind == 0: carve_moon(p, m, mid, math.cos(math.pi * ((k // 4) % 10) / 9), CARVE[1 if dull < .7 else 2], WALL[0])
        elif kind == 2: carve_sun(p, m, mid, R, SUNW if dull < .3 else CARVE[2], WALL[0])
        elif R.random() < .93: carve_hand(p, m, mid, 1 if kind == 1 else -1, R, CARVE[0 if dull < .7 else 2], WALL[0])
    # the dark core behind the stones, looking inward; none where the wall has fallen in, none in the niches
    U_ = [-14, 60, 146, 166, 240, 312, 336, 424, 512, 520, 600, 676]
    for u, v in zip(U_, U_[1:]):
        for k in range(120):
            a, b = 3 * k, 3 * k + 3; m = a + 1.5
            if stands(m, u, v - u) and not (u >= 600 and math.sin(rad(m * 3 + 20)) + .7 * math.sin(rad(m * 7)) < .3): p.pane([on(a, u, -3), on(b, u, -3), on(b, v, -3, rw(u) + (v - u) * LEANS / T), on(a, v, -3, rw(u) + (v - u) * LEANS / T)], K2, look=inward(m))
    for k in range(120):                                                                        # the top of the wall and the ground behind it, so that nobody looks down behind the stones
        for (r0, u0_), (r1, u1_), c in (((rw(660) - .02, 664), (rw(660) + .7, 684), EARTH[k % 3]), ((rw(660) + .7, 684), (18.3, 706), LEAF[0])): p.pane([pt(3 * k, r0, u0_), pt(3 * k + 3, r0, u0_), pt(3 * k + 3, r1, u1_), pt(3 * k, r1, u1_)], c)
    for a in NICHE:                                                                             # niches: a dark room half a tile deep with one of her hands on a block, held up for an offering
        if gone(a, 430) > -.3: continue
        r0 = rw(336); r1 = r0 + .85; w = wide_(74); A, B = a - w, a + w; F = lambda x, u, r: pt(x, r, u); L_ = inward(a); s = np.array(F(B, 0, 1)) - np.array(F(A, 0, 1)); s = s / np.linalg.norm(s); p.part('niche')
        p.pane([F(A, 330, r1), F(B, 330, r1), F(B, 516, r1), F(A, 516, r1)], h(31, 1, 7), look=L_); p.pane([F(A, 334, r0 - .1), F(B, 334, r0 - .1), F(B, 334, r1), F(A, 334, r1)], WALL[3]); [p.pane([F(x, 330, r0 - .05), F(x, 330, r1), F(x, 516, r1), F(x, 516, r0 + .2)], WALL[1], look=s * q) for x, q in ((A, 1), (B, -1))]
        for x, q in ((A, -1), (B, 1)): p.stone(np.array(F(x, 334, r0)) + L_ * 12 + s * q * 9, np.array(F(x, 500, r0 + .3)) + L_ * 12 + s * q * 9, 26, 34, 24, 32, up=L_, cols=[WALL[4], WALL[4], WALL[2], WALL[1]], edge=4, rnd=R, rough=1.5)
        p.stone(np.array(F(A, 502, r0 + .3)) + L_ * 14 - s * 26, np.array(F(B, 502, r0 + .3)) + L_ * 14 + s * 26, 36, 40, up=(0, 1, 0), cols=[WALL[4], WALL[4], WALL[2], WALL[1]], edge=4, rnd=R, rough=2)
        o = np.array(F(a, 334, r0 + .32)); G = lambda x, u, z: o + s * x + np.array((0, u, 0)) + L_ * z; p.part('idol'); p.stone(G(0, 0, 0), G(0, 34, 0), 84, 62, 72, 54, up=L_, cols=[WALL[4], WALL[4], WALL[3], WALL[1]], edge=4)
        lost = R.random(); IH = [CARVE[2], WALL[4], WALL[3], WALL[1]]; p.stone(G(0, 34, 0), G(0, 66, 2), 34, 28, 40, 30, up=L_, cols=IH, edge=3); p.stone(G(0, 66, 2), G(0, 100, 4), 56, 26, 58, 24, up=L_, cols=IH, edge=3)
        for i, (x, l) in enumerate(((-21, 34), (-7, 44), (7, 42), (21, 32))):
            if lost < .4 and i >= 4 - int(lost * 10): l *= .35
            p.stone(G(x, 99, 4), G(x * 1.35, 99 + l, 10), 12, 14, 9, 10, up=L_, cols=IH, edge=2)
        p.stone(G(26, 76, 4), G(46, 104, 12), 13, 14, 10, 10, up=L_, cols=IH, edge=2)
def falls(p, R):
    """What lies where the wall has fallen in: the earth behind it, a slope of its own stones down into the water, and a tree whose roots have done it."""
    for c, w, low in FALL:
        p.part('earth'); A = [c + (w + 2.5) * (i / 7 - 1) for i in range(15)]; U_ = [-14, 60, 150, 250, 350, 450, 560, 650, 690]; g = {}
        for i, a in enumerate(A):
            for j, u in enumerate(U_): d = min(1, abs(a - c) / w); f = max(0, 1 - d ** 2); g[i, j] = pt(a, rw(min(u, 640)) + .12 + f * (.15 + .95 * max(0, u - low * .4) / 600) + .10 * math.sin(i * 2.1 + j * 1.7) * f, u)
        for i in range(14):
            for j in range(8): p.pane([g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]], EARTH[(i * 3 + j * 5) % 3], look=inward(c))
        top_ = 150 + .55 * low; reach = 2.3; H_ = lambda a, r: top_ * max(0, 1 - ((RW + .15 - r) / reach)) ** 1.15 * max(0, 1 - (abs(a - c) / (w * 1.25)) ** 2) - 6      # the heap: high against the wall, gone two tiles out
        B_ = [RW + .5 - (reach + .5) * i / 5 for i in range(6)]; A = [c + w * 1.25 * (i / 6 - 1) for i in range(13)]
        for i in range(12):
            for j in range(5): p.pane([at(A[i], B_[j], H_(A[i], B_[j])), at(A[i + 1], B_[j], H_(A[i + 1], B_[j])), at(A[i + 1], B_[j + 1], H_(A[i + 1], B_[j + 1])), at(A[i], B_[j + 1], H_(A[i], B_[j + 1]))], (EARTH + [WALL[1]])[(i * 3 + j * 5) % 4])
        p.part('fallen')
        for k in range(int(w * 7)):                                                               # its own stones, large below, lying in the heap
            f = R.random(); a = c + R.gauss(0, w * .5); r = RW + .1 - reach * (1 - f) * R.uniform(.85, 1.1); u = H_(a, r)
            if u < -8: continue
            size = R.uniform(48, 88) * (1.15 - .5 * f); o = np.array(at(a, r, u + size * .1)); t = R.uniform(0, 6.28); e = np.array((math.sin(t), R.uniform(-.35, .35), math.cos(t))) * size * .55; p.stone(o - e, o + e, size * R.uniform(.6, .95), size * R.uniform(.45, .7), up=(R.uniform(-.5, .5), 1, R.uniform(-.5, .5)), cols=[tint(a, 200, WALL[R.choice((2, 3, 4))], R), WALL[3], WALL[2], WALL[0]], edge=6, rnd=R, rough=5)
        for k in range(int(w * 1.4)): a = c + R.gauss(0, w * .6); rubble(p, a, R.uniform(RW - 2.6, RW - 1.6), 3, R.uniform(26, 60), R, [WALL[4], WALL[3], WALL[2], WALL[0]], sunk=.35)
        p.part('root')
        for k in range(5): a = c + w * (k / 2 - 1) * .75; q = root(p, a, 99, 670, low * .5 + R.uniform(-30, 120), R.uniform(24, 44), R); [root(p, a + R.uniform(-2, 2), 99, q[i][1], max(-10, q[i][1] - R.uniform(160, 320)), R.uniform(10, 16), R) for i in (1, 2, 3) if R.random() < .7]
        p.part('fern')
        for k in range(int(w * 1.1)): a = c + R.gauss(0, w * .5); u = R.uniform(120, 460); r = RW - R.uniform(0, 1.6); clump(p, at(a, rw(u) + .1, u + 10) if k % 2 else at(a, r, max(4, H_(a, r)) + 22), R, R.uniform(56, 104), 6, [LEAF[1], LEAF[2], LEAF[1]], .55)
def buttress(p, t, phase, R):
    """One of eight: a pier of hewn blocks against the wall, broader at the foot, and on it a great moon in one of her phases. phase: -1 dark, .. 0 half .., 1 full."""
    W = way(t); p.part('pier'); y, h_ = -12, [70, 78, 84, 84, 78, 80]; z = (RW - .14) * T
    for j, hh in enumerate(h_):
        w = 258 - 9 * j - 14 * (j > 0); C_ = [WALL[(3, 2, 3, 2, 3, 3)[j]] if j else h(30, 2, 21), WALL[2], WALL[1], WALL[0]]; za, zb = z + y * LEANS, z + (y + hh) * LEANS; x0 = R.uniform(-.14, .14) * w                       # two blocks to a course, the joint off the middle
        for x, ww in ((-w / 4 + x0 / 2, w / 2 + x0), (w / 4 + x0 / 2, w / 2 - x0)): p.stone(W(x, y, za), W(x, y + hh, zb), ww, 118 - 6 * j, ww, 114 - 6 * j, up=W(0, 0, -1), cols=C_, edge=7, corner=.2, rnd=R, rough=4)
        y += hh
        if j == 0: p.stone(W(0, y - 4, zb), W(0, y + 16, zb), 268, 134, 262, 128, up=W(0, 0, -1), cols=[WALL[4], WALL[4], WALL[2], WALL[1]], edge=5, corner=.15, rnd=R, rough=2)
    p.stone(W(0, y, z + y * LEANS), W(0, y + 34, z + y * LEANS + 8), 252, 132, 238, 112, up=W(0, 0, -1), cols=[WALL[4], WALL[4], WALL[2], WALL[0]], edge=9, corner=.15, rnd=R, rough=4)
    p.part('phase'); c0 = 226.; n = np.array(W(0, LEANS, -1)); n /= np.linalg.norm(n); v = np.array(W(0, 1, LEANS)); v /= np.linalg.norm(v); s = np.array(W(1, 0, 0)); O = np.array(W(0, c0, z + c0 * LEANS)) + n * 54; q = lambda x, u: tuple(O + s * x + v * u); r = 92
    m = 16; ring_ = lambda r, d: [tuple(np.array(q(r * math.sin(math.tau * i / m), r * math.cos(math.tau * i / m))) + n * d) for i in range(m)]
    p.band(ring_(r + 20, -4), ring_(r + 15, 12), WALL[2], look=n); p.band(ring_(r + 15, 12), ring_(r + 3, 12), WALL[4], look=n); p.band(ring_(r + 3, 12), ring_(r + 1, 2), WALL[0], look=n); p.pane(ring_(r + 1, 2), WALL[0], look=n)
    O = O + n * 5; e = [math.pi * i / 8 for i in range(9)]; lit = [q(r * math.sin(i), r * math.cos(i)) for i in e] + [q(-r * phase * math.sin(i), r * math.cos(i)) for i in e[-2:0:-1]]
    if phase > -.9: p.plate(lit, 7, FACE[1], edge=3, out=n, side=FACE[3]) if phase >= 0 else crescent(p, q, r, phase, n)
    for x, u, d in ((38, 30, 13), (56, -18, 9), (24, -46, 11)):                                # craters on the lit side
        if phase >= 0: p.pane([tuple(np.array(q(x + d * math.sin(i * 1.047), u + d * math.cos(i * 1.047))) + n * 8) for i in range(6)], FACE[2], look=n)
def crescent(p, q, r, f, n):
    e = [math.pi * i / 8 for i in range(9)]; k0 = len(p.F)
    for a, b in zip(e, e[1:]): p.pane([q(r * math.sin(a), r * math.cos(a)), q(r * math.sin(b), r * math.cos(b)), q(-r * f * math.sin(b), r * math.cos(b)), q(-r * f * math.sin(a), r * math.cos(a))], FACE[1], look=n)

def causeway(p, R):
    """The way in: a gate in the south wall and a bridge of slabs on the axis, between two of her arms."""
    W = spun(180); p.part('bridge'); z = 9.72; k = 0
    while z < 15.9:
        l = R.uniform(.62, .95); cut = [-1.18, R.uniform(-.35, .35), 1.18] if k % 2 else [-1.18, R.uniform(-.6, -.4), R.uniform(.4, .6), 1.18]
        for a, b in zip(cut, cut[1:]): p.plate([W(a * T, U - 14, z * T), W(b * T, U - 14, z * T), W(b * T, U - 14, (z + l) * T), W(a * T, U - 14, (z + l) * T)], 16 + R.uniform(-1.5, 1.5), FLOOR[R.choice((0, 1, 2))], joint=1.6, edge=3, side=SIDE, tilt=1, rnd=R, chip=.2)
        for s in (-1, 1):
            if R.random() < .86: p.stone(W(s * 1.3 * T, U - 12, z * T), W(s * 1.3 * T, U - 12, (z + l) * T), 34, 40 + R.uniform(-4, 6), up=(0, 1, 0), cols=[RIM[R.choice((0, 1))], RIM[0], SIDE, SIDE], rnd=R, rough=2)
        z += l; k += 1
    p.part('pier')
    for z in (10.6, 12.4, 14.2): p.stone(W(0, -10, z * T), W(0, U - 18, z * T), 290, 100, 310, 110, up=W(0, 0, 1), cols=[WALL[3], WALL[2], WALL[1], WALL[0]], edge=6, corner=.2, rnd=R, rough=3); p.stone(W(0, U - 40, z * T), W(0, U - 14, z * T), 336, 128, 336, 128, up=W(0, 0, 1), cols=[WALL[3], WALL[2], WALL[1], WALL[0]], edge=5, corner=.2)
    p.part('gate'); lean = lambda u: (RW - .1) * T + u * LEANS
    for s in (-1, 1):
        y = -10
        for hh in (92, 96, 90, 88, 84): p.stone(W(s * 224, y, lean(y)), W(s * 224, y + hh, lean(y + hh)), 128, 150, 122, 146, up=W(0, 0, -1), cols=[WALL[4], WALL[3], WALL[2], WALL[0]], edge=8, corner=.2, rnd=R, rough=4); y += hh
    p.stone(W(-300, y + 44, lean(y) + 6), W(300, y + 44, lean(y) + 6), 160, 92, up=(0, 1, 0), cols=[WALL[4], WALL[3], WALL[3], WALL[0]], edge=9, corner=.2, rnd=R, rough=4)
    for s in (-1, 1): p.pane([W(s * 166, U, RW * T), W(s * 166, U, 17.9 * T), W(s * 166, y + 20, 17.9 * T), W(s * 166, y + 20, RW * T)], K, look=W(-s, 0, 0))
    p.pane([W(-170, U, 17.7 * T), W(170, U, 17.7 * T), W(170, y + 20, 17.7 * T), W(-170, y + 20, 17.7 * T)], h_black, look=W(0, 0, -1))
def scar(p, t, r, turn, fade, R):
    """Where he fell before: the ring of his face and its rays, scoured into the stone and long cold, cracked, and moss in it. No filled face: dark sockets make a skull of it."""
    x, _, z = at(t, r); c, s = math.cos(rad(turn)), math.sin(rad(turn)); y = U + 4.5; pol = lambda q, a: (q * math.sin(rad(a)), q * math.cos(rad(a)))
    def mark(pts, col, dy=0., al=120): n = len(p.F); p.pane([(x + a * c + b * s, y + dy, z - a * s + b * c) for a, b in pts], col); p.alpha[n:] = [min(250, int(al + 90 * fade))] * (len(p.F) - n)
    p.part('scar')
    for k in range(24): a, b = 15 * k, 15 * k + 15; mark([pol(150, a), pol(150, b), pol(76, b), pol(76, a)], BURN, 0, 176); mark([pol(76, a), pol(76, b), (0, 0)], BURN, 0, 176)          # a breath of soot
    for k in range(8):
        if R.random() < .12: continue
        a0, a1 = 45 * k + 5, 45 * k + 40; m = (a0 + a1) / 2; mark([pol(150, a0), pol(150, m), pol(172, m), pol(172, a0)], BURN, 1); mark([pol(150, m), pol(150, a1), pol(172, a1), pol(172, m)], BURN, 1); a = 45 * k; mark([pol(162, a - 9), pol(244 * R.uniform(.82, 1.06), a + 1), pol(162, a + 9)], BURN, 1)
    L_ = lambda P, w, al=84: [mark([(ax - (by - ay) / n * w, ay + (bx - ax) / n * w), (bx - (by - ay) / n * w, by + (bx - ax) / n * w), (bx + (by - ay) / n * w, by - (bx - ax) / n * w), (ax + (by - ay) / n * w, ay - (bx - ax) / n * w)], BURN, 1.5, al) for (ax, ay), (bx, by) in zip(P, P[1:]) for n in [math.hypot(bx - ax, by - ay)]]
    for q in (1, -1):
        L_([(q * 14, 62), (q * 60, 84), (q * 112, 82)], 7); mark([(q * 22, 28), (q * 60, 47), (q * 108, 56), (q * 92, 34), (q * 56, 24)], BURN, 1.5, 70); L_([(q * 9, 40), (q * 12, 0), (q * 27, -14), (q * 6, -22)], 4)          # brow, slit of an eye, nose, the two bars on his cheek
    L_([(-92, -62), (-48, -46), (48, -46), (92, -62)], 6); L_([(-92, -62), (-62, -106), (0, -116), (62, -106), (92, -62)], 6); L_([(-70, -78), (70, -78)], 3); [L_([(v, -50), (v, -106 - 0 * v)], 3) for v in (-44, -15, 15, 44)]                       # his mouth is all teeth
    p.part('crack')
    for k in range(3):
        a = 120 * k + R.uniform(-20, 20) + 66; P = [pol(q, a + R.uniform(-7, 7)) for q in ((20, 90, 150, 205, 262) if k == 0 else (118, 150, 190, 230, 270))]
        for i, (A, B) in enumerate(zip(P, P[1:])): n = math.hypot(B[0] - A[0], B[1] - A[1]); w = 4.5 - i; k0 = len(p.F); X = (B[1] - A[1]) / n * w; Z = -(B[0] - A[0]) / n * w; p.pane([(x + a_ * c + b_ * s, y + 2, z - a_ * s + b_ * c) for a_, b_ in ((A[0] - X, A[1] - Z), (A[0] + X, A[1] + Z), (B[0] + X * .7, B[1] + Z * .7), (B[0] - X * .7, B[1] - Z * .7))], K)
    p.part('moss')
    for k in range(int(16 + 16 * fade)):
        a = R.choice((40, 60, 210)) + R.gauss(0, 24); q = R.uniform(120, 190); u, v = pol(q, a); moss(p, x + u * c + v * s, z - u * s + v * c, rad(a + 90 - turn) if R.random() < .6 else R.uniform(0, 6), R.uniform(12, 32), R.uniform(6, 15), y + 2, MOSS[R.choice((0, 0, 1))], R)

# ================================================================ what grows
def root(p, a, r0, u0, u1, thick, R, cols=ROOT):
    """A root down the wall: from (r0, u0) to the height u1, wandering, thinner downward, with one side shoot."""
    P, n = [], 6; w = R.uniform(-3, 3); aa = a
    for i in range(n):
        f = i / (n - 1); u = u0 + (u1 - u0) * f; r = min(r0, rw(u)) - .14 - (.2 if i == 0 else 0) - .12 * (i % 2); aa += R.uniform(-1.3, 1.3) + w * .3; k = thick * (1 - .75 * f); P.append((at(aa, r, u), k, k * .8))
    p.limb(P, cols[R.choice((0, 1, 1))], sides=5, ridge=[-q for q in at(a, 1)], end='fan') if False else p.tube([p.ring(q, x, y, 5, axis=tuple(np.array(P[min(i + 1, n - 1)][0]) - np.array(P[max(i - 1, 0)][0]))) for i, (q, x, y) in enumerate(P)], lambda k: cols[k % 3], close=None)
    return [q for q, _, _ in P]
def leaf(p, o, t, long, wide, rise, droop, c, R):
    """One big leaf: two halves folded on its rib, going out from o in direction t, up and over. 8 faces, seen from above."""
    o = np.array(o, float); d = np.array((math.sin(t), 0, math.cos(t))); s = np.array((d[2], 0, -d[0])); y = np.array((0, 1., 0)); rib = [o, o + d * long * .45 + y * rise, o + d * long + y * (rise - droop)]; p.apart = True
    a, m, b = p.v(*rib[0]), p.v(*rib[1]), p.v(*rib[2]); l, r = p.v(*(rib[0] * .6 + rib[1] * .4 + s * wide * .5 - y * 4)), p.v(*(rib[0] * .6 + rib[1] * .4 - s * wide * .5 - y * 4)); l2, r2 = p.v(*(rib[1] * .6 + rib[2] * .4 + s * wide * .42 - y * wide * .2)), p.v(*(rib[1] * .6 + rib[2] * .4 - s * wide * .42 - y * wide * .2)); p.apart = False; k0 = len(p.F)
    p.tri(a, l, m, c); p.tri(l, l2, m, c); p.tri(l2, b, m, c); e = lighter(c, 4); p.tri(a, m, r, e); p.tri(m, r2, r, e); p.tri(m, b, r2, e); p._look(k0, None, np.array((o[0], -1e5, o[2])))
def clump(p, o, R, size, n, c, rise=.5):
    t0 = R.uniform(0, 6.28)
    for i in range(n): leaf(p, o, t0 + 6.28 * i / n + R.uniform(-.3, .3), size * R.uniform(.75, 1.2), size * R.uniform(.3, .45), size * rise * R.uniform(.6, 1.3), size * R.uniform(.5, .9), c[R.randrange(len(c))], R)
def crown(p, o, r, c, R):
    """The top of a tree seen from above: a dome of 24 faces, uneven."""
    x, y, z = o; p.apart = True; n = 7; A, B = ([p.v(x + r * f * R.uniform(.8, 1.2) * math.sin(6.283 * (i + s) / n), y + u * r, z + r * f * R.uniform(.8, 1.2) * math.cos(6.283 * (i + s) / n)) for i in range(n)] for f, u, s in ((1, 0, 0), (.62, .34, .5))); m = p.v(x + R.uniform(-.1, .1) * r, y + .48 * r, z); p.apart = False; k0 = len(p.F)
    for i in range(n): j = (i + 1) % n; p.tri(A[i], A[j], B[i], c[0]); p.tri(B[i], A[j], B[j], c[1]); p.tri(B[i], B[j], m, c[1] if i % 2 else c[2])
    p._look(k0, None, np.array((x, y - r, z)))
def lip(p, R, ground):
    """The jungle: leaves that hang over the edge of the shaft, then one dark roof of tree tops, a few palms standing out of it."""
    dark = [lighter(LEAF[0], -4), LEAF[0], lighter(LEAF[0], 2)]; p.part('leaf')
    for k in range(120):
        a = k * 3 + R.uniform(-1, 1)
        if abs(a - 180) < 13: continue
        clump(p, at(a, R.uniform(16.8, 18.1), 640 + R.uniform(-30, 50)), R, R.uniform(100, 180), 7, [LEAF[0], LEAF[0], LEAF[1]], .45)
    for k in range(110):                                                  # on the camera's side only low ferns
        a = 180 + R.uniform(-48, 48); r = R.uniform(18, 27); clump(p, at(a, r, 690 + R.uniform(-10, 14)), R, R.uniform(110, 190), 7, dark + [LEAF[0]], .3)
    p.part('crown')
    for ring_, n in ((18.9, 40), (21.6, 44), (24, 46), (27, 48), (31, 50), (36, 50)):
        for k in range(n):
            if abs(360 * k / n - 180) < 40 and ring_ < 26: continue
            crown(p, at(360 * (k + R.uniform(-.3, .3)) / n, ring_ + R.uniform(-.8, .8), 690 + R.uniform(60, 230) + (ring_ - 19) * 6), R.uniform(190, 270) * (1 + (ring_ - 19) / 22), dark, R)
    p.part('trunk')
    for k in range(13):
        a = k * 360 / 13 + R.uniform(-9, 9); r = R.uniform(20, 25)
        if abs(a - 180) < 45: continue
        r = r; hh = R.uniform(420, 620); x, _, z = at(a, r); g = 690; tx, tz = x + R.uniform(-60, 60), z + R.uniform(-60, 60)
        p.tube([p.ring((x, g, z), 26, 26, 5), p.ring(((x + tx) / 2 + 14, g + hh * .5, (z + tz) / 2), 17, 17, 5), p.ring((tx, g + hh, tz), 13, 13, 5)], ROOT[0], close=None); clump(p, (tx, g + hh, tz), R, R.uniform(210, 300), 9, LEAF[:2], .3); clump(p, (tx, g + hh + 20, tz), R, R.uniform(120, 170), 6, LEAF[:2], .7)
def moss(p, x, z, along, long, wide, y, c, R):
    """A tuft that follows a joint."""
    s, k, n = math.sin(along), math.cos(along), 8; p.apart = True; o = [p.v(x + s * long * math.cos(i * 6.283 / n) * R.uniform(.7, 1.2) + k * wide * math.sin(i * 6.283 / n) * R.uniform(.6, 1.3), y, z + k * long * math.cos(i * 6.283 / n) * R.uniform(.7, 1.2) - s * wide * math.sin(i * 6.283 / n) * R.uniform(.6, 1.3)) for i in range(n)]; m = p.v(x, y + 4, z); p.apart = False; k0 = len(p.F)
    [p.tri(m, o[i], o[(i + 1) % n], c) for i in range(n)]; p._look(k0, None, np.array((x, -1e5, z)))
def ledges(p, R):
    """Ferns on the ledges of the wall and moss at its foot, in families."""
    fam = [R.uniform(0, 360) for _ in range(12)]
    for f in fam:
        for _ in range(R.choice((3, 4, 6))):
            a = (f + R.gauss(0, 5)) % 360; u = R.choice((164, 330, 330, 532))
            if abs(a - 180) < 14 or gone(a, u) > -.2: continue
            p.part('fern'); clump(p, on(a, u + 2, 6), R, R.uniform(46, 84), 6, [LEAF[1], LEAF[2], LEAF[1]], .55)
    p.part('wallmoss')
    for _ in range(330):                                                  # damp climbs the lowest courses and hangs under the ledges
        a = (R.choice(fam) + R.gauss(0, 14) if R.random() < .6 else R.uniform(0, 360)) % 360; k = R.random(); u = abs(R.gauss(0, 60)) if k < .6 else 150 - abs(R.gauss(0, 26)) if k < .75 else 318 - abs(R.gauss(0, 30))
        if u > 330 or abs(a - 180) < 13 or gone(a, u) > -.2: continue
        q = R.uniform(12, 30); n = 7; e = [on(a + wide_(q * R.uniform(.7, 1.3) * math.sin(6.283 * i / n)), u + q * R.uniform(.45, .9) * math.cos(6.283 * i / n), 24 if u < 150 else 12, rw(u)) for i in range(n)]; p.pane(e, MOSS[R.choice((0, 0, 1))], look=inward(a))
def litter(p, R):
    """What gathers along the last two tiles of the floor: moss that follows the joints, leaves, chips; thicker outward, hardly any in the middle."""
    p.part('moss')
    for a, b in JOINTS:
        a, b = np.array(a), np.array(b); r = np.linalg.norm((a + b)[[0, 2]]) / 2 / T; n = np.linalg.norm(b - a)
        for _ in range(3):
            if R.random() < ((r - 4.2) / 4.4) ** 1.4: f = R.uniform(.1, .9); q = a + (b - a) * f; moss(p, q[0], q[2], math.atan2(b[0] - a[0], b[2] - a[2]), R.uniform(14, 40), R.uniform(5, 11), U + 3, MOSS[R.choice((0, 0, 0, 1))], R)
    for k in range(120):
        a = R.uniform(0, 360); x, _, z = at(a, 8.4 + R.uniform(-.1, .08)); moss(p, x, z, rad(a + 90), R.uniform(18, 46), R.uniform(7, 16), U + 5, MOSS[R.choice((0, 0, 1, 1, 2))], R)
        if k < 60: a = 22.5 + 45 * (k % 8) + R.uniform(-1.5, 1.5); x, _, z = at(a, R.uniform(4.5, 7.4)); moss(p, x, z, rad(a), R.uniform(16, 40), R.uniform(6, 14), U - 10, MOSS[0], R)
    for _ in range(230):
        a = R.uniform(0, 360); r = 8.35 - abs(R.gauss(0, .8)); q = (a - 22.5) % 45; q = min(q, 45 - q); x, _, z = at(a, r, 0); y = U + 4
        if r < 5.2: continue
        if R.random() < .55:
            p.part('dead')
            for _ in range(R.choice((1, 1, 2, 3))): leaf(p, (x + R.uniform(-30, 30), y + 1, z + R.uniform(-30, 30)), R.uniform(0, 6.28), R.uniform(14, 24), R.uniform(8, 12), 4, 3, R.choice((LEAF[2], LEAF[1], ROOT[1], ROOT[2])), R)
        elif q * rad(1) * r > .5:
            p.part('chip')
            for _ in range(R.choice((1, 2, 3))): s = R.uniform(5, 12); t = R.uniform(0, 6.28); X, Z = x + R.uniform(-34, 34), z + R.uniform(-34, 34); p.plate([(X + s * math.sin(t + i * 1.57 + R.uniform(-.3, .3)), y - 1, Z + s * math.cos(t + i * 1.57 + R.uniform(-.3, .3))) for i in range(4)], s * .7, FLOOR[R.choice((1, 3))], edge=s * .3, side=SIDE)

# ================================================================ what moves
from osrskit.rig import Rig
from osrskit.effects import curve
def tears(p, g, C_=128):
    """She weeps in her sleep: three drops from each eye run down the cheek into the water, over a wet streak."""
    P, d, out = face.space; path = [(112, .535), (124, .48), (128, .42), (120, .35), (106, .28), (92, .20), (80, .12), (70, .03)]; g.joint('root', None, P(0, .4, 0))
    for s in (1, -1):
        p.part('streak', 'root'); p.glow('wet', 96); L_ = [[P(s * x + q * w, v, d(x, v) + 3) for (x, v), w in zip(path, (3, 5, 6, 7, 7, 8, 9, 10))] for q in (-1, 1)]; p.band(L_[0], L_[1], WATER[2], look=out, loop=False)
        for k in range(3):
            j = f'd{s}{k}'; g.joint(j, 'root', P(s * 112, .5, d(112, .5) + 6)); p.part('drop', j); p.glow(j, 0); o = lambda x, v, h_=0: P(s * 112 + x, .5 + v, d(112, .5) + 6 + h_)
            e = [o(0, .042), o(9, -.006), o(0, -.022), o(-9, -.006)]; [p.pane([e[i - 1], e[i], o(0, .004, 7)], (h(30, 3, 92), h(30, 4, 74))[i % 2], look=out) for i in range(4)]
    q0 = np.array(P(112, .5, d(112, .5)))
    def pose(t):
        o = {}
        for s in (1, -1):
            for k in range(3):
                u = (t / C_ + k / 3 + (.17 if s < 0 else 0)) % 1; f = u ** 1.5 * (len(path) - 1); i = min(len(path) - 2, int(f)); x, v = (np.array(path[i]) * (1 - f + i) + np.array(path[i + 1]) * (f - i)); m = np.array(P(x, v, d(x, v))) - q0; o[f'd{s}{k}.move'] = (s * m[0], m[1], m[2]); o[f'd{s}{k}.fade'] = curve((0, 1), (.08, 0), (.9, 0), (1, 1), ease=None)(u) if False else (1 - u / .08 if u < .08 else 0 if u < .92 else (u - .92) / .08)
        return o
    g.sampled('idle', pose, C_, 4)
def ripples(p, g, t, r, wide, C_=160):
    """Rings that go out over the water from where something stands in it."""
    x, _, z = at(t, r); g.joint('root', None, (x, 2, z)); n = 18
    for k in range(3):
        g.joint(f'r{k}', 'root', (x, 2, z)); p.part('ring', f'r{k}'); p.glow(f'r{k}', 120); q = lambda f, i: (x + wide * f * math.sin(math.tau * i / n), 5 + k * .8, z + wide * f * math.cos(math.tau * i / n)); keep = [i for i in range(n) if (i * 5 + k * 3) % 7]          # broken here and there
        for i in keep: p.pane([q(1, i), q(1, i + 1), q(.95, i + 1), q(.95, i)], h(29, 4, 62))
    def pose(c):
        o = {}
        for k in range(3): u = (c / C_ + k / 3) % 1; f = .72 + .75 * u; o[f'r{k}.scale'] = (f, 1, f); o[f'r{k}.fade'] = max(0, .52 * (1 - u / .15)) if u < .15 else .52 * ((u - .35) / .65) if u > .35 else 0
        return o
    g.sampled('idle', pose, C_, 4)
def fireflies(p, g, R, n=9, C_=240):
    """Small lights over the water, each on a round of its own."""
    g.joint('root', None, (0, 200, 0)); Q = []
    for k in range(n):
        a = 360 * k / n + R.uniform(-14, 14); r = R.uniform(10.6, 15); o = np.array(at(a, r, R.uniform(70, 300))); Q.append((R.uniform(40, 120), R.uniform(20, 60), R.uniform(0, 6.28), R.choice((1, -1)), R.uniform(0, 1))); g.joint(f'f{k}', 'root', tuple(o)); p.part('fly', f'f{k}'); p.glow(f'f{k}', 0); p.blob(tuple(o), 7, [h(12, 5, 74), h(12, 5, 96), h(12, 4, 110)], n=4)
    def pose(c):
        o = {}
        for k, (a, b, f, s, l) in enumerate(Q): u = s * math.tau * c / C_ + f; o[f'f{k}.move'] = (a * (math.sin(u) - math.sin(f)), b * (math.sin(2 * u) - math.sin(2 * f)), a * (math.cos(u) - math.cos(f))); w = (c / C_ * 2 + l) % 1; o[f'f{k}.fade'] = .85 * max(0, 1 - abs(w - .5) / .2)
        return o
    g.sampled('idle', pose, C_, 6)
def freshprint(p, g, C_=96):
    """His face, just burnt in: the lines still glow and breathe. The server puts it where he fell; later it gives way to the cold one (scar)."""
    y = U + 5; pol = lambda q, a: (q * math.sin(rad(a)), q * math.cos(rad(a))); g.joint('root', None, (0, y, 0)); M = lambda pts, col, dy: p.pane([(a, y + dy, b) for a, b in pts], col); w = [1 + .05 * math.sin(k * 2.4) + .04 * math.sin(k * 4.3) for k in range(16)]
    p.part('burn', 'root'); p.glow('burn', 0)
    for i in range(16):
        a, b = i * 22.5, i * 22.5 + 22.5; j = (i + 1) % 16; M([pol(172 * w[i], a), pol(172 * w[j], b), pol(120, b), pol(120, a)], BURN, 0); M([pol(120, a), pol(120, b), pol(56, b), pol(56, a)], BURN, 0); M([pol(56, a), pol(56, b), (0, 0)], BURN, 0); M([pol(184 * w[i], a), pol(184 * w[j], b), pol(170 * w[j], b), pol(170 * w[i], a)], h(3, 5, 26), 0)
    for i in range(8): M([pol(176, 45 * i - 9), pol(246 + 14 * (i % 2), 45 * i + 2), pol(176, 45 * i + 9)], BURN, 0)
    def sheet(name, al, c1, c2, c3, dy):
        p.glow(name, al)
        for q in (1, -1): M([(q * 14, 8), (q * 30, 34), (q * 104, 66), (q * 112, 30), (q * 84, 0), (q * 48, -6)], c1, dy)
        M([(-15, 2), (0, 34), (15, 2), (26, -32), (-26, -32)], c3, dy); M([(-92, -74), (-50, -48), (50, -48), (92, -74), (72, -116), (0, -128), (-72, -116)], c2, dy); M([(-104, 88), (0, 74), (104, 88), (84, 116), (0, 104), (-84, 116)], c3, dy)
        for k in range(8): M([pol(146, 45 * k + 10), pol(146, 45 * k + 35), pol(164, 45 * k + 35), pol(164, 45 * k + 10)], c3, dy)
    sheet('low', 0, h(3, 6, 30), h(3, 6, 30), h(2, 5, 22), 1); sheet('high', 40, h(6, 6, 52), h(5, 6, 46), h(4, 6, 38), 2)
    p.glow('burn', 0); [M([(x - 12, -49 - abs(x) * .3), (x + 12, -49 - abs(x) * .3), (x + 9, -74 - abs(x) * .3), (x - 9, -74 - abs(x) * .3)], BURN, 3) for x in (-46, -15, 15, 46)]
    g.sampled('idle', lambda t: {'high.fade': .42 + .42 * math.cos(math.tau * t / C_)}, C_, 4)
def eyes_rig():
    """The lids fold up into the crease over the eye: a scale about the crease, which lies in the plane of the face, so they need not turn."""
    g = Rig('eyes'); P, d, out = face.space; g.joint('eyes', None, P(0, .59, 0)); [g.joint(k, 'eyes', q) for k, q in LIDS.items()]
    S = lambda a, b: {'lid1.scale': (1, a, a), 'lid-1.scale': (1, b, b)}
    dream = lambda c: S(*[1 - .16 * max(0, math.sin((c - 420 - k) / 9)) * (420 < c < 480) for k in (0, 5)])
    g.clip('asleep', 640, {0: S(1, 1), **{t: dream(t) for t in range(420, 484, 4)}, 484: S(1, 1)}, True, [420] + [4] * 16 + [156], 'hold')                           # now and then the lids tremble
    wake = lambda c: S(*[curve((0, 1), (8, .9), (18, 1), (34 + k, .84), (46 + k, .97), (84 + k, .56), (104 + k, .6), (140 + k, .15))(c) for k in (0, 6)])
    g.clip('waking', 210, {t: wake(t) for t in range(0, 150, 3)}, False, [3] * 50 + [60], 'hold', loop_frames=1); return g
