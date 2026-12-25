"""The one who buries. A body of no kind: pale clay, three paints, big calm planes; hands and feet dark with earth. step 1: with a head; 2: a face without a head; 3: neither face nor legs. Front is minus back; a player is 190 high."""
import math, random
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
tau = math.tau
SKIN = dict(clay=(h(8, 1, 41), h(8, 1, 34), h(7, 1, 27), h(8, 1, 48)), moss=(h(12, 1, 38), h(12, 1, 32), h(12, 1, 25), h(12, 1, 46)), hide=(h(3, 2, 42), h(3, 2, 35), h(2, 2, 27), h(4, 2, 50)), lichen=(h(12, 1, 40), h(12, 1, 33), h(12, 1, 26), h(12, 1, 46)))
SOLE = h(12, 1, 36)          # his feet: dark ones against the planks were taken for holes in the doors, pale ones were not seen
EARTH, EARTH2, EYE, DARK = h(12, 1, 27), h(12, 1, 20), h(12, 2, 98), h(12, 1, 8)          # hands and feet: the same skin, wet. Till 24 December, 21 h, they were earth brown and he was brown (old/brown)


def rings(s, SP, n=12, shape=None):
    T = []
    for j, ((u, b), lean, w, df, db, lab) in enumerate(SP):
        t = math.radians(lean); row = []
        for k in range(n):
            a = tau * k / n; c, sn = math.cos(a), math.sin(a); q = 1.06 if k in (2, 4, 8, 10) else 1.; q *= shape(j, k) if shape else 1; d = (df if c > 0 else db) * c * q
            row.append(s.v(w * sn * q, u - math.sin(t) * d, b - math.cos(t) * d, lab))
        T.append(row)
    return T


def band(s, A, B, col, n=12):
    for k in range(n):
        j = (k + 1) % n; c = col(min(k, n - 1 - k))
        for t in (((A[k], A[j], B[j]), (A[k], B[j], B[k])) if k < n // 2 else ((A[k], A[j], B[k]), (A[j], B[j], B[k]))):
            if len(set(t)) == 3: s.tri(*t, c)


def arm(s, q, nn, way, C, wide=1.):
    A, B, D, P = C; s.part('arm' + nn, 'arm' + nn); L = ['arm' + nn] * 3 + ['fore' + nn] * (len(way) - 3)
    R = s.limb([((q * x, u, b), rx, ry) for (x, u, b), rx, ry in way], lambda seg, k: (A, A, B, B, EARTH)[min(seg, 4)] if k < 3 else (B, B, D, D, EARTH2)[min(seg, 4)], ridge=(q, 0, .2), sides=8, labels=L, end=None, crest=.12, hollow=.05)
    (x, u, b), rx, ry = way[-1]; s.part('hand' + nn, 'hand' + nn); W = wide          # a hand like a spade: broad, flat, three blunt fingers side by side
    p = [s.ring((q * (x + dx), u - du, b - db), t * W, d * W, 8, label='hand' + nn) for dx, du, db, t, d in ((0, 14, 4, 19, 34), (-2, 40, 12, 17, 46), (-6, 58, 16, 14, 47))]; s.bridge(R[-1], p[0], EARTH); s.tube(p, EARTH, close=None); s.cap(p[-1], EARTH2)
    for i in (-1, 0, 1): s.limb([((q * (x - 6), u - 54 * 1, b - 16 + i * 30 * W), 12 * W, 14.5 * W), ((q * (x - 8), u - 54 - 26 * W, b - 20 + i * 31 * W), 12 * W, 15 * W), ((q * (x - 16), u - 54 - 48 * W, b - 22 + i * 31 * W), 8 * W, 12 * W)], [EARTH, EARTH2], ridge=(q, 0, 0), sides=6, crest=0, hollow=0)
    s.limb([((q * (x - 14), u - 22, b - 34 * W), 11 * W, 12 * W), ((q * (x - 24), u - 22 - 30 * W, b - 50 * W), 8 * W, 9 * W)], [EARTH], ridge=(q, 0, 0), sides=5, crest=0, hollow=0)


def leg(s, q, nn, C, hip=(40, 112, 28), G=1., tall=0):
    A, B, D, P = C; s.part('leg' + nn, 'thigh' + nn); x, u, b = hip
    R = s.limb([((q * (x - 4), u - 10, b), 34 * G, 42 * G), ((q * (x + 8), u * .7, b - 10), 34 * G, 39 * G), ((q * (x + 11), u * .42, b - 18), 25 * G, 27 * G), ((q * (x + 11), 14, b - 6), 23 * G, 26 * G)], [B, B, B], ridge=(0, 0, -1), sides=8, labels=['thigh' + nn] * 2 + ['shin' + nn] * 2, end=None, crest=.1, hollow=.04)
    s.part('foot' + nn, 'foot' + nn); X = q * (x + 12); F = [[s.v(X + q * a * G, v, c, 'foot' + nn) for a, v, c in P_] for P_ in ([(-20, 0, 48), (20, 0, 48), (17, 18, 44), (-17, 18, 44)], [(-27, 0, 0), (29, 0, 0), (24, 27, 6), (-22, 27, 6)], [(-30, 0, -46), (34, 0, -44), (28, 12, -42), (-25, 12, -44)])]
    for a, c in zip(F, F[1:]):
        for k, col in enumerate((EARTH2, SOLE, SOLE, SOLE)): j = (k + 1) % 4; s.tri(a[k], a[j], c[j], col); s.tri(a[k], c[j], c[k], col)
    s.cap(list(reversed(F[0])), SOLE); s.cap(F[2], SOLE)


def eye(s, at, r, lab, q, open_=True):
    x, u, b = at; o = [s.v(x + r * 1.15 * math.cos(tau * k / 6), u + r * .8 * math.sin(tau * k / 6), b + abs(r * .3 * math.cos(tau * k / 6)), lab, new=True) for k in range(6)]; c = s.v(x, u + 1, b - 5 - r * .4, lab, new=True)
    big = [s.v(x + r * 1.9 * math.cos(tau * k / 7), u + 2 + r * 1.5 * math.sin(tau * k / 7), b + 2 + abs(r * .5 * math.cos(tau * k / 7)), lab, new=True) for k in range(7)]; m = s.v(x, u + 2, b - 1, lab, new=True)          # a dark hollow, and a pale spark in it
    for k in range(7): s.tri(big[k], big[(k + 1) % 7], m, DARK)
    o = [s.v(x + r * .8 * math.cos(tau * k / 5), u + 1 + r * .62 * math.sin(tau * k / 5), b - 5 + r * .3 * math.sin(tau * k / 5), lab, new=True) for k in range(5)]
    for k in range(5): s.tri(o[k], o[(k + 1) % 5], c, EYE)


def spark(s, at, r, lab, q):
    """no white, no pupil, no lid: a pale spark that lies in the fold"""
    x, u, b = at; o = [s.v(x + r * math.cos(tau * k / 6), u + r * math.sin(tau * k / 6), b + q * r * math.cos(tau * k / 6) * .35, lab, new=True) for k in range(6)]; c = s.v(x, u, b - 4, lab, new=True)
    for k in range(6): s.tri(o[k], o[(k + 1) % 6], c, EYE)
    o = [s.v(x + 1.65 * r * math.cos(tau * k / 6), u + 1.3 * r * math.sin(tau * k / 6), b + 3 + q * 1.65 * r * math.cos(tau * k / 6) * .35, lab, new=True) for k in range(6)]; c = s.v(x, u, b + 1, lab, new=True)          # a hollow for each: one dark slit for both was taken for a veil or a mask
    for k in range(6): s.tri(o[k], o[(k + 1) % 6], c, DARK)


def _head(s, neck, C, hy, hz):
    """a head of the plainest kind"""
    A, B, D, P = C
    s.part('head', 'head'); pass
    def cut(z, half): return s.cut([(x, hy + u, hz + z) for x, u in half], 'head')
    S = [cut(22, [(0, 30), (24, 22), (32, 0), (24, -24), (0, -32)]), cut(-8, [(0, 44), (30, 36), (40, 6), (32, -28), (0, -40)]), cut(-36, [(0, 38), (28, 32), (38, 8), (32, -26), (0, -40)]), cut(-52, [(0, 20), (20, 16), (30, 2), (26, -24), (0, -36)]), cut(-60, [(0, 2), (9, 0), (22, -8), (18, -24), (0, -32)])]
    s.bridge(neck, S[0], B); [s.between(a, b, [A, A, B, B]) for a, b in zip(S, S[1:])]; s.cap(S[-1], B)
    s.part('nose', 'head'); s.tri(s.v(0, hy + 14, hz - 54), s.v(9, hy - 6, hz - 60), s.v(0, hy - 6, hz - 74), P); s.tri(s.v(0, hy + 14, hz - 54), s.v(0, hy - 6, hz - 74), s.v(-9, hy - 6, hz - 60), P); s.tri(s.v(9, hy - 6, hz - 60), s.v(-9, hy - 6, hz - 60), s.v(0, hy - 6, hz - 74), D)
    s.part('eye', 'head'); [eye(s, (q * 17, hy + 11, hz - 57), 5.5, 'head', q) for q in (1, -1)]
    s.part('mouth', 'head'); v = [s.v(x, hy + u, hz - z) for x, u, z in ((-15, -18, 61), (15, -18, 61), (12, -22, 62), (-12, -22, 62))]; s.quad(*v, DARK)


def build(step=2, skin='clay'):
    s = Skin(); C = A, B, D, P = SKIN[skin]; s.part('body', 'hips'); face = 'head'
    if step == 1: SP = [((104, 28), 0, 62, 50, 52, 'hips'), ((144, 28), 4, 78, 70, 66, 'belly'), ((188, 24), 10, 88, 72, 78, 'belly'), ((232, 12), 22, 98, 62, 80, 'chest'), ((264, -8), 38, 90, 48, 62, 'chest'), ((280, -34), 56, 44, 34, 38, 'chest')]
    elif step == 2: SP = [((104, 26), 0, 62, 50, 52, 'hips'), ((144, 26), 4, 82, 72, 70, 'belly'), ((190, 22), 9, 98, 82, 86, 'belly'), ((222, 14), 14, 112, 84, 98, 'chest'), ((256, 8), 18, 108, 88, 98, 'head'), ((268, 8), 18, 104, 76, 97, 'head'), ((290, 4), 20, 96, 80, 88, 'head'), ((318, -2), 24, 68, 54, 62, 'head'), ((332, -6), 26, 36, 28, 32, 'head')]
    else: SP = [((46, 66), -58, 26, 26, 24, 'hips'), ((86, 58), -30, 50, 44, 44, 'hips'), ((132, 42), -6, 76, 62, 64, 'belly'), ((184, 28), 8, 98, 74, 84, 'belly'), ((234, 12), 20, 114, 74, 94, 'chest'), ((278, -10), 36, 102, 66, 84, 'chest'), ((306, -34), 52, 66, 50, 54, 'chest'), ((316, -56), 64, 30, 26, 24, 'chest')]
    T = rings(s, SP, shape=lambda j, k: 1.07 if k == 6 else .97 if k in (5, 7) else .95 if k in (3, 9) else 1); m0 = len(T)          # a ridge down the back, flat flanks
    if step == 2:          # the fold is a short one: at the shoulders its lips are one skin
        for k in range(2, 11): T[5][k] = T[4][k]
    for j in range(m0 - 1): band(s, T[j], T[j + 1], lambda m, j=j: DARK if step == 2 and j == 4 and m <= 1 else D if m == 5 else B if m >= 3 or j == 0 else P if m == 0 and 1 <= j <= 2 and step < 3 else A)
    s.cap(list(reversed(T[0])), D); s.cap(T[-1], A)
    if step == 1:          # a head of the plainest kind on a neck
        _head(s, T[-1], C, 296, -58)
    if step == 2:          # the back runs over and lies folded upon the breast; in the fold two sparks
        s.part('eye', 'head')
        for q in (1, -1):
            c = (q * 25, 243.5, -76); o = [s.v(c[0] + 8 * math.cos(tau * k / 6), c[1] + 4.6 * math.sin(tau * k / 6), c[2] - .5 - 2 * math.sin(tau * k / 6) * -1, 'head', new=True) for k in range(6)]; m = s.v(c[0], c[1], c[2] - 6, 'head', new=True)
            for k in range(6): s.tri(o[k], o[(k + 1) % 6], m, EYE)
    if step < 3:
        for q, nn in ((1, 'L'), (-1, 'R')):
            sy = {1: 250, 2: 246}[step]; arm(s, q, nn, [((70, sy - 4, 8), 26, 40), ((104, sy - 24, 6), 35, 39), ((122, sy - 70, 6), 27, 30), ((126, sy - 94, 2), 26, 27), ((130, sy - 128, -8), 29, 31), ((130, sy - 158, -16), 22, 26)], C, .92); leg(s, q, nn, C)
    else:
        for q, nn in ((1, 'L'), (-1, 'R')): arm(s, q, nn, [((70, 236, -4), 36, 50), ((122, 222, -12), 50, 52), ((146, 172, -14), 40, 42), ((152, 150, -20), 40, 40), ((154, 122, -30), 44, 44), ((154, 96, -36), 34, 38)], C, 1.42)
    return s


def hasp():
    """The one who holds a door: a back as broad as a door leaf, legs set wide, a small face sunk between the shoulders."""
    s = Skin(); C = A, B, D, P = SKIN['moss']; s.part('body', 'hips')
    SP = [((106, 20), 0, 66, 40, 38, 'hips'), ((150, 22), 0, 88, 50, 42, 'belly'), ((200, 22), 4, 118, 52, 48, 'chest'), ((250, 16), 10, 142, 50, 52, 'chest'), ((288, 6), 18, 128, 44, 46, 'chest'), ((304, -6), 26, 62, 38, 34, 'chest'), ((336, -16), 14, 36, 32, 32, 'head'), ((356, -16), 6, 18, 18, 18, 'head')]
    T = rings(s, SP)
    for j in range(len(T) - 1): band(s, T[j], T[j + 1], lambda m, j=j: DARK if step == 2 and j == 4 and m <= 1 else D if m == 5 else B if m >= 3 or j == 0 else A)
    s.cap(list(reversed(T[0])), D); s.cap(T[-1], A); s.part('eye', 'head'); [eye(s, (q * 13, 330, -50), 5.5, 'head', q) for q in (1, -1)]
    for q, nn in ((1, 'L'), (-1, 'R')): arm(s, q, nn, [((98, 258, 8), 28, 38), ((142, 244, 6), 38, 38), ((152, 190, 4), 29, 30), ((154, 168, 0), 28, 28), ((156, 136, -10), 31, 32), ((154, 104, -18), 23, 27)], C, .95); leg(s, q, nn, C, (52, 118, 22), 1.1)
    return s


def door(step=2, awake=False, held=False, skin='moss', big=False, dome=False, tall=0):
    """The one who holds a door: a back as broad as a leaf of it. 1: a head on a neck; 2: no head, a fold with two sparks in it; 3: neither face nor legs."""
    s = Skin(); C = A, B, D, P = SKIN[skin]; s.part('body', 'hips'); fold = None
    if step == 1: SP = [((106, 20), 0, 66, 42, 40, 'hips'), ((150, 22), 0, 88, 54, 46, 'belly'), ((200, 22), 4, 118, 58, 56, 'chest'), ((248, 14), 12, 138, 54, 60, 'chest'), ((280, 0), 28, 118, 44, 48, 'chest'), ((292, -26), 50, 46, 32, 34, 'chest')]
    elif dome: SP = [((106, 20), 0, 64, 44, 40, 'hips'), ((150, 22), 0, 86, 58, 46, 'belly'), ((200, 20), 4, 116, 64, 58, 'chest'), ((248, 14), 10, 136, 62, 62, 'chest'), ((286, 4), 18, 116, 52, 52, 'chest'), ((302, -8), 30, 58, 40, 40, 'chest'), ((314, -20), 24, 70, 50, 46, 'head'), ((336, -27), 14, 77, 64, 50, 'head'), ((345, -26), 6, 71, 51, 50, 'head'), ((357, -26), 6, 69, 49, 48, 'head'), ((377, -26), 4, 57, 42, 41, 'head'), ((392, -24), 2, 28, 22, 22, 'head')]
    elif step == 2: SP = [((106, 20), 0, 66, 42, 40, 'hips'), ((150, 22), 0, 90, 56, 46, 'belly'), ((200, 20), 5, 120, 64, 58, 'chest'), ((240, 14), 12, 138, 68, 66, 'chest'), ((258, 13), 14, 138, 61, 66, 'head'), ((282, 6), 18, 122, 60, 62, 'head'), ((310, -2), 24, 88, 46, 48, 'head'), ((328, -8), 26, 48, 26, 28, 'head')]; fold = 4
    else: SP = [((52, 58), -50, 28, 24, 22, 'hips'), ((92, 50), -26, 58, 40, 38, 'hips'), ((138, 36), -4, 88, 54, 52, 'belly'), ((190, 24), 8, 118, 62, 62, 'belly'), ((240, 12), 18, 140, 62, 66, 'chest'), ((284, -4), 28, 118, 54, 58, 'chest'), ((310, -20), 40, 70, 40, 40, 'chest')]
    T = rings(s, SP, shape=lambda j, k: 1.06 if k == 6 else .97 if k in (5, 7) else 1)
    if fold:
        for k in range(1, 12): T[fold][k] = T[fold - 1][k]
        if awake: x, u, b = s.P[T[fold][0]]; T[fold][0] = s.v(x, u + 9, b + 4, 'head')          # the fold is drawn up: he looks
    for j in range(len(T) - 1): band(s, T[j], T[j + 1], lambda m, j=j: (D if j == 8 and m <= 2 else B if m >= 3 else A) if dome and j >= 5 else DARK if fold and j == fold - 1 and m < 1 else D if m == 5 else B if m >= 3 or j == 0 else A)
    s.cap(list(reversed(T[0])), D); s.cap(T[-1], A)
    if step == 1: _head(s, T[-1], C, 312, -52)
    if dome:
        s.part('eye', 'head')
        for q in (1, -1): spark(s, (q * 33, 351, -78), 7 if not awake else 8, 'head', q)
    if step == 2 and not dome:
        s.part('eye', 'head'); at = lambda i: np.array(s.P[i], float); lo, hi = at(T[3][0]), at(T[4][0])
        for q in (1, -1):          # two sparks that lie on the skin of the fold, whichever way it slopes
            e = at(T[3][1 if at(T[3][1])[0] * q > 0 else 11]); w = 22 / abs(e[0]); a, b = lo + (e - lo) * w, hi + (e - hi) * w; m = (a + b) / 2; y = (b - a) / np.linalg.norm(b - a); x = (e - lo) / np.linalg.norm(e - lo) * q * (1 if e[0] * q > 0 else -1); n = np.cross(x, y); n = n * (-1 if n[2] > 0 else 1) / np.linalg.norm(n); hh = max(5.5, np.linalg.norm(b - a) * .42)
            m = a * .3 + b * .7
            for turn in (0, 1):          # wound both ways, each with corners of its own: `finish` may turn an open piece
                o = [s.v(*(m + x * 9.5 * math.cos(tau * k / 6) + y * hh * math.sin(tau * k / 6) + n * 7), "head", new=True) for k in range(6)]; c = s.v(*(m + n * 12), 'head', new=True); n0 = len(s.F)
                for k in range(6): s.tri(*((o[k], o[(k + 1) % 6], c) if turn else (o[(k + 1) % 6], o[k], c)), h(9, 5, 88) if awake else EYE)
                s.__dict__.setdefault('_up', set()).update(range(n0, len(s.F)))
    if step < 3:
        for q, nn in ((1, 'L'), (-1, 'R')):          # the arm that holds the doors has grown to twice the other
            k = (1.5 if q > 0 else .86) if big else 1.; dx = 14 if big and q > 0 else 0
            arm(s, q, nn, [((96 - dx * .4, 250, 8), 26 * k, 36 * min(k, 1.3)), ((142 + dx, 240 + dx, 6), 38 * k, 38 * k), ((152 + dx, 188, 4), 29 * k, 30 * k), ((154 + dx, 166, 0), 28 * k, 28 * k), ((156 + dx, 134, -10), 31 * k, 32 * k), ((154 + dx, 102, -18), 23 * k, 27 * k)], C, .95 * (1.36 if big and q > 0 else .9 if big else 1)); leg(s, q, nn, C, (54, 116, 20), 1.1, tall)
        if held:          # the stones he scoops up: not there until he has them
            s.glow('stone', 250); s.part('stone', 'stone', flat=True); rr = random.Random(3)
            for i in range(7):
                c = np.array((-138 + rr.uniform(-22, 22), 34 + rr.uniform(-8, 14), -36 + rr.uniform(-28, 28))); w = rr.uniform(10, 17); o = [s.v(*(c + (w * math.cos(tau * k / 5), rr.uniform(-3, 3), w * math.sin(tau * k / 5))), 'stone', new=True) for k in range(5)]; up, lo = s.v(*(c + (0, w * .8, 0)), 'stone', new=True), s.v(*(c - (0, w * .8, 0)), 'stone', new=True); g = (h(6, 3, 24), h(6, 2, 34), h(5, 3, 18))[i % 3]
                for k in range(5): s.tri(o[k], o[(k + 1) % 5], up, g); s.tri(o[(k + 1) % 5], o[k], lo, g)
            s.glow(None)
    else:
        for q, nn in ((1, 'L'), (-1, 'R')): arm(s, q, nn, [((100, 246, 2), 36, 48), ((150, 230, -4), 50, 50), ((168, 176, -8), 40, 42), ((172, 152, -14), 39, 40), ((174, 122, -24), 43, 44), ((172, 94, -30), 33, 38)], C, 1.4)
    return s
