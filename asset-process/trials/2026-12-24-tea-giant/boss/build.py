"""Tannin, a giant of tea, who stands up to his waist in his own great red mug. His arms are so long that a mug only reaches his mouth round the back of his neck.
osrs.py run build.py. The second form (low) is the same body after the milk. (x, up, back), front is minus back, a player is 190 high."""
import json, math, os, pathlib, random, sys
HERE = pathlib.Path(__file__).resolve().parent; os.chdir(HERE); sys.path.insert(0, str(HERE))
import numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from osrskit.colour import hsl as h

RED, REDD, REDL, WHITE = h(0, 7, 26), h(0, 7, 17), h(0, 7, 35), h(8, 1, 104)
STEEP = dict(name='steep', deep=h(3, 6, 21), dark=h(3, 6, 27), mid=h(3, 7, 34), lit=h(4, 7, 42), thin=h(5, 7, 55), flake=h(4, 2, 7), flake2=h(8, 3, 13), eye=h(9, 3, 116), pupil=h(3, 3, 6), gum=h(3, 7, 24), tea=h(3, 7, 26), tea2=h(4, 7, 34), brow=h(4, 2, 7), clear=56)
MILKY = dict(name='milky', deep=h(5, 4, 50), dark=h(6, 4, 58), mid=h(6, 4, 67), lit=h(7, 3, 77), thin=h(8, 2, 96), flake=None, flake2=None, eye=h(9, 1, 122), pupil=h(3, 3, 6), gum=h(5, 4, 50), tea=h(6, 4, 60), tea2=h(6, 4, 68), brow=h(4, 2, 7), clear=28)
STEEP.update(arm=(h(1, 7, 11), h(1, 7, 15), h(1, 7, 20), h(2, 7, 33)), hand=h(3, 7, 40), run=(h(4, 7, 38), h(3, 7, 31), h(2, 7, 26)), head=(h(5, 6, 50), h(6, 6, 58), h(7, 5, 68), h(8, 4, 82)), lid=h(6, 6, 61))          # it has stood: strong at the bottom and in the arms, weak at the top
MILKY.update(arm=(h(4, 7, 33), h(4, 7, 39), h(5, 7, 46), h(6, 7, 58)), hand=h(6, 7, 64), run=(h(7, 4, 72), h(6, 5, 62), h(5, 6, 53)), head=(h(7, 2, 84), h(8, 2, 92), h(8, 1, 100), h(8, 1, 110)), lid=h(7, 2, 86))
COLD = dict(STEEP, name='cold', deep=h(15, 2, 30), dark=h(15, 2, 36), mid=h(14, 2, 44), lit=h(14, 2, 52), thin=h(13, 1, 66), eye=None, gum=h(14, 2, 44), tea=h(14, 3, 30), tea2=None, brow=h(13, 3, 14), clear=104, arms=50, arm=(h(14, 3, 19), h(14, 3, 25), h(14, 3, 31), h(14, 3, 39)), hand=h(13, 2, 50), run=(h(14, 2, 46), h(14, 2, 40), h(14, 3, 35)), head=(h(13, 1, 58), h(13, 1, 64), h(12, 1, 72), h(12, 1, 84)), lid=h(13, 2, 44))          # gone cold: pale, greenish, a glass of it. Never the brown of a skin
# joints of the winding arm, shoulder to wrist, on his right (minus x); the left is its mirror
SHAPE = os.environ.get('SHAPE', 'pour')          # 'pour': the tea draws itself up in one stream, no shoulders, the head upright over it; 'old': as filed on 24 December
POUR = SHAPE == 'pour'; DZ = 56 if POUR else 0          # how much farther back the head stands
ARM = [(-54, 404, 0), (-124, 328, 6), (-172, 240, 11), (-186, 139, -10), (-184, 40, -49)] if POUR else [(-90, 442, -14), (-139, 344, 2), (-172, 240, 11), (-186, 139, -10), (-184, 40, -49)]
MOUTH = (0, 490, -142)
GRIP = (-183, 10, -59)          # where the right hand holds the handle


def big_leaf(s, spine, wides, across, C, labels, lift=5, keel=7):
    """One rolled tea leaf, broad: a spine of points, half widths, closed on both sides, a midrib that stands up. C: (lit half, dark half, rib edge, underside)."""
    P = [np.array(p, float) for p in spine]; rows = []
    for i, (p, w) in enumerate(zip(P, wides)):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; a = np.array(across[i] if isinstance(across[0], (tuple, list)) else across, float); a -= d * (a @ d) / (d @ d); a /= np.linalg.norm(a); n = np.cross(d, a); n /= np.linalg.norm(n)
        if n @ np.array(OUT[0]) < 0: n = -n
        l = labels[i] if isinstance(labels, (list, tuple)) else labels
        rows.append([s.v(*(p - a * w), label=l), s.v(*(p + n * keel), label=l), s.v(*(p + a * w), label=l), s.v(*(p - n * lift), label=l)] if w > 0 else [s.v(*p, label=l)])
    for A, B in zip(rows, rows[1:]):
        if len(B) == 1: [s.tri(A[k], A[(k + 1) % 4], B[0], C[k]) for k in range(4)]
        elif len(A) == 1: [s.tri(A[0], B[(k + 1) % 4], B[k], C[k]) for k in range(4)]
        else: [s.quad(A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k], C[k]) for k in range(4)]
    if len(rows[0]) == 4: s.quad(*rows[0], C[3])


OUT = [(0, 0, -1)]


def leaf(s, look, spine, wides, across, C, labels): OUT[0] = look; big_leaf(s, spine, wides, across, C, labels)


def mug(s, at, r, high, tea, hand=(0, 0, 1), n=10):
    """his great red mug, standing on `at`, the handle toward `hand`"""
    x, u, b = at; tau = math.tau
    ring = lambda k, q: s.pts([(x + r * q * math.cos(tau * (i + .5) / n), u + high * k, b + r * q * math.sin(tau * (i + .5) / n)) for i in range(n)])
    A = [ring(0, .9), ring(.08, 1), ring(.86, 1), ring(.93, 1.05), ring(1, 1.03), ring(1, .86), ring(.84, .84)]
    s.cap(A[0], REDD); s.tube(A, [REDD, RED, REDL, WHITE, WHITE, WHITE], close=None); s.cap(A[6], tea)
    p = lambda o, k: (x + hand[0] * o * r, u + high * k, b + hand[2] * o * r); q = r * .17
    s.limb([(p(.9, .8), q, q), (p(1.42, .8), q, q), (p(1.74, .5), q, q), (p(1.42, .2), q, q), (p(.9, .2), q, q)], RED, ridge=(0, 1, 0), sides=5, stagger=False)


HEAD = [          # up, then half a level from the middle of the face to the nape: (x, back). No nose and no lips: it is a drop
    (464, [(0, -108), (16, -106), (31, -96), (38, -80), (32, -60), (17, -47), (0, -43)]),
    (482, [(0, -134), (18, -131), (37, -117), (46, -92), (40, -65), (21, -48), (0, -42)]),
    (493, [(0, -141), (19, -137), (40, -121), (49, -93), (43, -64), (22, -46), (0, -40)]),
    (496, [(0, -142), (19, -139), (41, -123), (50, -94), (44, -63), (23, -45), (0, -39)]),
    (512, [(0, -147), (18, -143), (43, -126), (52, -94), (46, -62), (24, -43), (0, -37)]),
    (525, [(0, -148), (9, -147), (35, -133), (52, -94), (46, -61), (24, -42), (0, -36)]),
    (546, [(0, -144), (9, -143), (35, -129), (51, -93), (45, -61), (24, -42), (0, -36)]),
    (560, [(0, -138), (18, -134), (39, -118), (48, -91), (43, -62), (23, -44), (0, -38)]),
    (576, [(0, -130), (17, -126), (36, -111), (44, -89), (39, -64), (21, -48), (0, -43)])]


def head(s, C):
    s.part('head'); rows = []
    for j, (u, half) in enumerate(HEAD):
        def lab(k): return 'jaw' if j <= 2 and k <= 4 else 'cheek' if j in (3, 4) and k in (2, 3) else 'head'
        full = [(x, u - (4 if j in (0, 1) and k > 4 else 0), b, lab(k)) for k, (x, b) in enumerate(half)]
        full += [(-x, uu, b, l) for x, uu, b, l in full[-2:0:-1]]; rows.append([s.v(x, uu, b, label=l) for x, uu, b, l in full])
    n = 12
    H0, H1, H2, H3 = C['head']
    def col(j, k):
        q = min(k, n - 1 - k)          # which strip, 0 at the front
        if j == 2: return H1 if q <= 1 else H0          # the mouth: a seam nobody sees until it opens
        if j == 5 and q == 1: return C['eye'] or H1
        if j >= 6: return H3 if q <= 2 else H2
        return (H2 if j > 3 else H1) if q <= 2 else H1 if j > 3 else H0
    clear = s._glow
    for j in range(len(rows) - 1):
        for k in range(n):
            c = col(j, k); s._glow = (clear[0], 0) if c == C['eye'] else (clear[0], int(clear[1] * (.5 if C['eye'] else .25))); s.quad(rows[j][k], rows[j][(k + 1) % n], rows[j + 1][(k + 1) % n], rows[j + 1][k], c)
    s._glow = clear; s.cap(rows[0], H0); top = rows[-1]
    # a drop has fallen into him: the crown it throws up, six broad points with a bead of tea leaving each
    m = s.v(0, 570, -86, label='head')
    for k in range(n): s.tri(top[k], top[(k + 1) % n], m, H1)
    s.part('splash', 'splash'); base = [s.v(*(np.array(s.P[i]) + (0, -4, 0)), label='splash', new=True) for i in top]; inn = [s.v(*(np.array(s.P[i], float) * (.72, 1, 1) + (0, 2, (-86 - s.P[i][2]) * .28)), label='splash') for i in top]
    for k in range(6):
        a, b_, c = (2 * k + 11) % n, 2 * k % n, (2 * k + 1) % n; o = np.array(s.P[top[b_]], float) - (0, 572, -86); o[1] = 0; o /= max(1, np.linalg.norm(o)); hgt = (30, 21, 34, 24, 32, 20)[k]; mid_ = np.array(s.P[top[b_]], float)
        w0, w1 = (s.v(*(np.array(s.P[base[e]], float) * .35 + mid_ * .65 + o * 13 + (0, hgt * .72, 0)), label='splash') for e in (a, c)); tip = s.v(*(mid_ + o * 21 + (0, hgt, 0)), label='splash')
        for f_, c0, c1 in ((base, H2, H3), (inn, H1, H2)):
            A_, B_, E_ = f_[a], f_[b_], f_[c]; T_ = ((A_, B_, w0), (B_, w1, w0), (B_, E_, w1), (w0, w1, tip))
            for e, q3 in enumerate(T_): s.tri(*(q3 if f_ is base else q3[::-1]), c1 if e == 3 else c0)
        if k % 2 == 0:
            z_ = mid_ + o * 31 + (0, hgt + 13, 0); P_ = [s.v(*(z_ + d), label='splash') for d in ((7, 0, 0), (0, 0, 7), (-7, 0, 0), (0, 0, -7), (0, 9, 0), (0, -8, 0))]
            for e in range(4): s.tri(P_[e], P_[(e + 1) % 4], P_[4], H3); s.tri(P_[(e + 1) % 4], P_[e], P_[5], H2)
    # eyes, with a lid each. No brows: nothing here is anybody's
    keep = s._glow; s._glow = (keep[0], 0)
    for q, nn in (((1, 'L'), (-1, 'R')) if C['eye'] else ()):
        s.part('head', 'head'); s.sheet([(q * 12, 526, -149), (q * 25, 526, -144), (q * 25, 540, -142), (q * 12, 540, -147)], C['pupil'])
        s.part('lid', 'brow' + nn); s.sheet([(q * 7, 542, -148.5), (q * 21, 540.5, -145.5), (q * 36, 538, -134), (q * 36, 548, -132), (q * 21, 551, -143), (q * 7, 551, -146.5)], C['lid'])
    for q in (() if C['eye'] else (1, -1)):          # asleep: a lid drawn down over each eye
        s.part('head', 'head'); s.sheet([(q * 9, 530, -148), (q * 22, 526, -145), (q * 35, 530, -134), (q * 35, 534, -134), (q * 22, 530.5, -145), (q * 9, 534, -148)], C['brow'])
    # one leaf floats on the tea at the top of him, as one always does
    s.part('brow', 'head'); s.limb([((-24, 578, -106), 1, 1), ((-9, 579, -96), 9, 2.5), ((10, 580, -86), 8, 2.5), ((29, 583, -72), 1, 1)], lambda i, k: C['brow'] if k % 2 else (C['flake2'] or C['brow']), ridge=(0, 1, 0), sides=4, stagger=False)
    s._glow = keep


def wisp(s, x, u, b, k=1., side=1, label='steam'):
    """a curl of steam, seen through"""
    s.part('steam', label); n0 = len(s.F); q = side
    s.limb([((x, u, b), 4 * k, 4 * k), ((x + 13 * k * q, u + 28 * k, b), 12 * k, 8 * k), ((x - 5 * k * q, u + 62 * k, b + 4), 10 * k, 7 * k), ((x + 9 * k * q, u + 104 * k, b), 1, 1)], h(8, 0, 112), sides=5, stagger=False)
    for i in range(n0, len(s.F)): s.alpha[i] = 140


BASE, TOP, RB, RT = 74, 284, 100, 120          # the great mug: foot and rim, radius below and above
HAND = (.88, 0, .47)          # where its handle points: his left, a little behind


def great_mug(s, C):
    s.part('mugbody', 'pelvis'); n = 16; tau = math.tau
    ring = lambda u, r: s.pts([(r * math.cos(tau * (i + .5) / n), u, r * math.sin(tau * (i + .5) / n)) for i in range(n)])
    A = [ring(BASE, RB - 12), ring(BASE + 14, RB), ring(BASE + 110, RB + 13), ring(TOP - 34, RT - 2), ring(TOP - 28, RT + 3), ring(TOP, RT + 5), ring(TOP + 3, RT - 3), ring(TOP - 4, RT - 13), ring(TOP - 26, RT - 16)]
    s.cap(A[0], REDD); s.tube(A, [REDD, RED, RED, WHITE, WHITE, WHITE, WHITE, h(8, 1, 80)], close=None)
    s.paint('mugbody', lambda c, nn, k: None if k != RED else REDL if nn[1] > -.2 and nn[0] < -.45 and nn[2] < -.2 else REDD if nn[2] > .75 else RED)
    def lies(pts, col):          # a flat shape on the round front of the mug
        f = lambda x, u: (x, u, -math.sqrt(max(0, (RB + 13 * (u - BASE) / 110 + 1.5 if u < BASE + 110 else RB + 14) ** 2 - x * x)) - 1); s.fan(s.pts([f(*q) for q in pts]), f(sum(x for x, _ in pts) / len(pts), sum(u for _, u in pts) / len(pts)), col)
    for q in (1, -1): lies([(q * 3, 128), (q * 30, 142), (q * 58, 176), (q * 62, 204), (q * 36, 196), (q * 12, 166)][::q], WHITE)
    lies([(-8, 166), (8, 166), (9, 196), (0, 226), (-9, 196)][::1], WHITE); lies([(-3, 108), (3, 108), (3, 160), (-3, 160)], WHITE)
    s.sheet([(100 * math.cos(tau * i / 12), TOP - 34, 100 * math.sin(tau * i / 12)) for i in range(12)], C['tea'])          # the tea, still there when he has gone down into it
    s.bridge(A[-1], s.pts([(76 * math.cos(tau * (i + .5) / 14), TOP - 24, 4 + 70 * math.sin(tau * (i + .5) / 14)) for i in range(14)]), C['tea'])
    hx, _, hb = HAND; p = lambda o, u: (hx * o, u, hb * o); q = 15
    s.limb([(p(108, 240), q, q + 4), (p(158, 242), q, q + 3), (p(190, 214), q, q + 3), (p(192, 164), q, q + 3), (p(160, 128), q, q + 3), (p(102, 128), q, q + 4)], RED, ridge=(hx, 0, hb), sides=6, stagger=False)


def body(C, low=False):
    s = Skin(); s.glow('cups', 0); great_mug(s, C); s.glow('body', C['clear']); s.part('body'); T = []
    #        up   back  half width, before, behind, label: the tea draws itself up out of the mug
    TRUNK = [(TOP - 24, 4, 84, 74, 82, 'pelvis'), (TOP - 4, 6, 71, 61, 67, 'pelvis'), (312, 8, 63, 54, 57, 'waist'), (350, 6, 63, 53, 56, 'waist'), (392, 2, 64, 53, 55, 'chest'), (426, -4, 59, 51, 52, 'chest'), (452, -10, 54, 48, 49, 'chest'), (470, -17, 50, 46, 45, 'chest'), (484, -23, 47, 45, 42, 'neck'), (500, -30, 42, 44, 36, 'head')] if POUR else [(TOP - 24, 4, 84, 74, 82, 'pelvis'), (TOP - 4, 8, 68, 58, 64, 'pelvis'), (312, 10, 58, 48, 50, 'waist'), (350, 4, 63, 51, 53, 'waist'), (392, -6, 79, 56, 58, 'chest'),
                             (426, -13, 90, 57, 60, 'chest'), (452, -22, 80, 50, 55, 'chest'), (470, -38, 62, 46, 48, 'chest'), (484, -60, 49, 48, 40, 'neck'), (500, -86, 42, 44, 36, 'head')]
    for u, b, w, f, r, l in TRUNK:
        ring = []
        for i in range(14):
            a = math.tau * (i + .5) / 14; c, t = math.cos(a), math.sin(a); d = r if t > 0 else f
            ring.append((w * math.copysign(abs(c) ** .95, c), u + (6 * t if u > 460 else 0), b + d * math.copysign(abs(t) ** 1., t)))
        T.append(s.pts(ring, label=l))
    s.tube(T, C['mid'], close='cap')
    for q, n in ((-1, 'R'), (1, 'L')):          # arms
        P = [(-q * x, u, b) for x, u, b in ARM]; clear = s._glow; s._glow = (clear[0], C.get('arms', 40)); s.part('arm'); names = ['arm' + n, 'arm' + n + '2', 'fore' + n, 'fore' + n + '2', 'hand' + n]
        mid = lambda a, b, w: tuple(a[i] + (b[i] - a[i]) * w for i in range(3))
        # tea that runs down in one stream: thick at the shoulder, gathering at the elbow and again above the wrist, no muscle anywhere
        way = [(mid(P[0], P[1], .10), 36 if POUR else 32, 38 if POUR else 36), (mid(P[0], P[1], .5), 29, 32), (P[1], 24, 26), (mid(P[1], P[2], .5), 21.5, 23), (P[2], 23, 25), (mid(P[2], P[3], .5), 25, 27), (P[3], 21, 23), (mid(P[3], P[4], .5), 16, 17), (P[4], 14, 16)]
        lab = [names[0], names[0], names[1], names[1], names[2], names[2], names[3], names[3], names[4]]
        s.limb(way, C['mid'], ridge=(q, 0, 0), sides=8, crest=.06, hollow=.03, labels=lab, start=s.hole((q * 63, 404, 0) if POUR else (q * 90, 428, -13), 29 if POUR else 27, part='body', sides=8), stagger=False)
        s.part('hand', 'hand' + n); W = P[4]; z = q * 183
        s.limb([(W, 14, 15), ((z, 18, -55), 13, 26), ((z - q * 2, -6, -59), 10, 24)], C['mid'], ridge=(q, 0, 0), sides=6, stagger=False)
        for a, b in enumerate((-78, -62, -46)):
            s.limb([((z - q * 2, 0, b), 7, 8), ((z - q * 6, -28, b - 3), 7, 7), ((z - q * 20, -42, b - 4), 2, 3)], C['lit'], ridge=(q, 0, 0), sides=4, stagger=False)
        s.limb([((z - q * 6, 22, -73), 6, 7), ((z - q * 20, 4, -87), 6, 6), ((z - q * 26, -14, -87), 2, 2)], C['lit'], ridge=(q, 0, 0), sides=4, stagger=False)
        # two short legs under the mug, the darkest of him: what settles
        s._glow = clear          # (the arms alone are thick, not to be seen through: they have to be read where they cross behind his head)
        s.part('leg'); th, sh, ft = 'thigh' + n, 'shin' + n, 'foot' + n
        way = [(48, 92, 2, 36, 38, th), (56, 66, -10, 29, 31, th), (58, 48, -13, 25, 27, sh), (60, 26, -8, 29, 33, ft), (64, 12, -18, 44, 52, ft), (68, 5, -28, 64, 80, ft)]; rr = [1.05, .92, 1.1, .9, 1.02, 1.16, .9, 1.08, .94, 1.12]; R_ = []
        for i, (x, u, b, w, d, l) in enumerate(way): R_.append(s.pts([(q * x + w * math.cos(math.tau * k / 10) * (rr[k] if i > 3 else 1), u, b + d * math.sin(math.tau * k / 10) * (rr[(k + 3) % 10] if i > 3 else 1)) for k in range(10)], label=l))
        s.tube(R_, [C['deep'], C['dark'], C['deep'], C['dark'], C['mid']], close='cap')
    # paint: deep at the bottom, thin and bright where the light comes through at the top and the edges
    def tone(c, n, k):
        v = (c[1] - 290) / 200 + .55 * n[1] - .25 * abs(n[2]) * (n[2] > 0)
        return C['deep'] if v < -.35 else C['dark'] if v < .05 else C['mid'] if v < .5 else C['lit'] if v < 1.0 else C['thin']
    s.paint('body', tone)
    a0, a1, a2, a3 = C['arm']; run = C['run']          # the arm that drinks begins in the body's own tone and grows stronger on its way to the hand: one stream one can follow round him, and never an arm of another colour set on him
    b0, b1, b2, b3 = C['dark'], C['mid'], C['lit'], C['thin']
    def limb_(c, n, k):
        d0, d1, d2, d3 = (a0, a1, a2, a3) if c[0] < 0 else (b0, b1, b2, b3); f_ = (412 - c[1]) / 360 + .035 * math.sin(math.atan2(c[2], abs(c[0]) - 130) * 3)
        if c[0] < 0 and f_ < .27: g_ = run[0 if f_ < .10 else 1 if f_ < .19 else 2]; return g_ + 7 if n[1] > .62 else g_ - 4 if n[2] > .5 else g_
        return d3 if n[1] > .62 else d2 if n[1] > .1 or n[0] * c[0] > 0 and n[2] < -.4 else d1 if n[2] < .5 else d0
    s.paint('arm', limb_); s.paint('hand', lambda c, n, k: (C['hand'] if c[0] < 0 else b3) if n[1] > .2 or n[0] * c[0] > .1 else a3 if c[0] < 0 else b2)
    # drips
    s.part('drip')
    DR = ((-52, 398, -40, 'chest', 40), (50, 402, -40, 'chest', 32), (-44, 386, 46, 'chest', 44), (40, 392, 46, 'chest', 34), (-22, 376, -51, 'chest', 26), (18, 412, -52, 'chest', 22), (-172, 226, 26, 'foreR', 40), (172, 226, 26, 'foreL', 36), (-188, 126, 8, 'foreR2', 24), (150, 318, 30, 'armL2', 26)) if POUR else ((-108, 402, 22, 'armR', 40), (112, 398, 20, 'armL', 34), (-88, 384, -44, 'chest', 44), (86, 388, -44, 'chest', 38), (-60, 380, 44, 'chest', 46), (52, 384, 46, 'chest', 36), (-172, 226, 26, 'foreR', 46), (172, 226, 26, 'foreL', 42), (-188, 126, 8, 'foreR2', 24), (156, 326, 27, 'armL2', 26), (-34, 384, -58, 'chest', 30), (30, 392, -56, 'chest', 20))
    for x, u, b, l, k in DR:
        s.limb([((x, u + 6, b), 8, 7), ((x, u - k * .4, b), 3.4, 3.4), ((x, u - k * .8, b), 7.5, 7.5), ((x, u - k * 1.05, b), 4, 4)], a2 if 'R' in l else C['lit'], sides=6, labels=[l, l, l, l], stagger=False)
    keep = s._glow; s._glow = (keep[0], 0)
    if C['flake']:          # leaves hang in him, seen through the tea: thick at the bottom, few higher up
        for i, (x, u, b, a, l) in enumerate(((-26, 306, -24, 25, 'waist'), (24, 322, -30, 150, 'waist'), (-6, 346, -34, 65, 'waist'), (30, 384, -40, 110, 'chest'), (-38, 402, -44, 40, 'chest'), (12, 330, 34, 60, 'waist'), (-22, 372, 40, 130, 'waist'))):
            s.part('flake', l); ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)); L = 58; f = lambda t_, w, e: (x + t_ * ca - w * sa, u + (t_ * sa + w * ca) * .9, b + e)
            way = [(f(-L / 2, 0, 0), 1.5, 1), (f(-L * .2, 3, -5), 9, 3), (f(L * .12, 4, -4), 11, 3), (f(L * .38, 0, 1), 5, 2), (f(L * .56, -5, 5), 1, 1)]
            s.limb(way, lambda i_, k: C['flake'] if k % 2 else C['flake2'], ridge=(0, 0, -1), sides=4, stagger=False)
        for a, r, L in ((3.7, 88, 34), (4.4, 92, 30), (5.3, 88, 36), (.5, 90, 30), (1.6, 90, 34), (2.6, 92, 32)):
            x, b = r * math.cos(a), r * math.sin(a); s.part('flake', 'pelvis'); s.blade((x - L / 2 * math.sin(a), TOP - 22, b + L / 2 * math.cos(a)), (x + L / 2 * math.sin(a), TOP - 20, b - L / 2 * math.cos(a)), 13, (0, 1, 0), C['flake'], C['flake2'], thick=5, bend=4)
    # what was picked for it: a sprig stands in his mug
    s.part('sprig', 'sprig'); G1, G2, GB = h(18, 6, 38), h(19, 6, 27), h(14, 5, 66); bx, bb = 74, -48
    s.limb([((bx, 252, bb), 5, 5), ((bx + 14, 312, bb - 8), 4, 4)], G2, sides=4, stagger=False)
    for (dx, du, db), w, l_ in (((1, .42, -.2), 21, 96), ((-.3, .5, -.85), 19, 84)): p_ = np.array((bx + 14, 308, bb - 8.)); d_ = np.array((dx, du, db)); s.limb([(tuple(p_), 3, 2), (tuple(p_ + d_ * l_ * .4 + (0, 12, 0)), w, 4), (tuple(p_ + d_ * l_ * .75 + (0, 9, 0)), w * .7, 3), (tuple(p_ + d_ * l_ + (0, -8, 0)), 1, 1)], lambda i, k: G1 if k % 2 else G2, ridge=(0, 1, 0), sides=4, stagger=False)
    s.limb([((bx + 14, 308, bb - 8), 5, 5), ((bx + 18, 336, bb - 10), 7, 7), ((bx + 24, 366, bb - 16), 1, 1)], GB, sides=5, stagger=False)
    s._glow = keep; n0 = len(s.P); head(s, C)
    if low:          # what the milk left on his chin
        M, M2 = h(8, 1, 116), h(8, 1, 100)          # what the milk left on his chin, and a few wide clouds of it still turning in him
        s.paint('body', lambda c, n, k: (C['lit'] if k == C['mid'] else C['mid'] if k == C['dark'] else k) if math.sin(c[0] / 46 + c[1] / 58) + math.cos(c[1] / 71 - c[2] / 40) > .95 else k)
        s.part('beard', 'jaw')
        for x, u, b, l, w in ((0, 484, -136, 40, 15), (19, 484, -131, 26, 12), (-20, 484, -131, 31, 12), (36, 486, -118, 16, 9), (-37, 486, -118, 14, 9)):
            s.limb([((x, u, b), w, 7), ((x, u - l * .5, b - 3), w * .8, 7), ((x, u - l * .85, b - 2), w * .7, 7), ((x, u - l, b - 1), w * .3, 3)], M if abs(x) < 25 else M2, sides=6, stagger=False)
    if DZ: s.P[n0:] = [(x, u, b + DZ) for x, u, b in s.P[n0:]]; s._at = {}; [s._at.setdefault(p, i) for i, p in enumerate(s.P)]
    s.glow('cups', 0); x, u, b = GRIP; s.part('mug', 'mug'); mug(s, (x, u - 46, b - 78), 40, 90, C['tea2'] or h(8, 1, 60))
    s.glow(None)
    if C['eye']: wisp(s, x, u + 40, b - 78, .7, 1, 'msteam'); wisp(s, 0, 584, -86 + DZ, 1.4, 1); wisp(s, 40 if POUR else 66, 440 if POUR else 450, 20 if POUR else 6, .7, -1)
    return s


def rig():
    R = Rig('tannin'); J = R.joint
    J('pelvis', None, (0, 110, 0)); J('waist', 'pelvis', (0, 300, 10)); J('chest', 'waist', (0, 372, 0)); J('neck', 'chest', (0, 474, -20 if POUR else -36)); J('head', 'neck', (0, 500, -74 + DZ)); J('jaw', 'head', (0, 496, -88 + DZ)); J('cheek', 'head', (0, 497, -108 + DZ)); J('splash', 'head', (0, 572, -86 + DZ)); J('browL', 'head', (24, 552, -146 + DZ)); J('browR', 'head', (-24, 552, -146 + DZ)); J('sprig', 'pelvis', (74, 262, -48)); J('steam', 'head', (0, 584, -86 + DZ))
    for q, n in ((1, 'L'), (-1, 'R')):
        P = [(-q * x, u, b) for x, u, b in ARM]
        J('arm' + n, 'chest', P[0]); J('arm' + n + '2', 'arm' + n, P[1]); J('fore' + n, 'arm' + n + '2', P[2]); J('fore' + n + '2', 'fore' + n, P[3]); J('hand' + n, 'fore' + n + '2', P[4])
        J('thigh' + n, 'pelvis', (q * 48, 88, 0)); J('shin' + n, 'thigh' + n, (q * 58, 50, -14)); J('foot' + n, 'shin' + n, (q * 60, 18, 2))
    J('mug', 'handR', GRIP); J('msteam', 'mug', (GRIP[0], GRIP[1] + 42, GRIP[2] - 78)); return R


def build(C, out, low=False):
    s = body(C, low); R = rig(); R.DZ, R.POUR = DZ, POUR; R.pins(s); m = s.finish(R.numbers()); os.makedirs(out, exist_ok=True); m.save(f'{out}/model.bin'); print(C['name'], len(m.F), 'faces, high', -m.V[:, 1].min()); return R, s


if __name__ == '__main__':
    R, s = build(STEEP, '.'); build(MILKY, 'low', True); build(COLD, 'cold')
    if (HERE / 'clips.py').exists():
        import clips; clips.make(R, s)
    d = dict(name='Tannin', kind='creature', size=3, ambient=26, contrast=24, build='build.py', models=['model.bin'], peers=[7416, 891, 14176], lineup=[7416, 8195, 12812, 10654, 14520, 2215, 10521, 14176], spot='arena', head=[0, 530, -110 + DZ], feet=[[132, 5, -28], [-132, 5, -28]], clips={p.name: f'clips/{p.name}' for p in sorted((HERE / 'clips').glob('*')) if p.is_dir() and not p.name.startswith('_')} if (HERE / 'clips').exists() else {})
    (HERE / 'asset.json').write_text(json.dumps(d, indent=1)); d2 = dict(d, name='Tannin with milk', clips={k: '../' + v for k, v in d['clips'].items()}); d2.pop('build'); (HERE / 'low/asset.json').write_text(json.dumps(d2, indent=1)); d3 = dict(d2, name='Tannin gone cold', clips={k: v for k, v in d2['clips'].items() if k in ('wait', 'walk')}); d3['clips']['idle'] = '../clips/wait'; (HERE / 'cold/asset.json').write_text(json.dumps(d3, indent=1))
