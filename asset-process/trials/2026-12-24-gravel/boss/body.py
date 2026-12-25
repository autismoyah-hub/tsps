"""Gravel, a troll of the Stronghold, and the club he sleeps on. One skin, cut round a bent spine. Front is minus back; units of the model, a player is 190 high."""
import math, random
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
tau = math.tau
HIDE, HIDE2, HIDE3, PALE = h(7, 2, 42), h(7, 2, 36), h(7, 2, 29), h(7, 2, 50)
NAIL, TUSK, GUM, MAW, EYE, LID = h(7, 2, 24), h(10, 1, 100), h(0, 6, 20), h(0, 6, 11), h(0, 7, 34), h(7, 3, 14)
LIDS, FACE = h(7, 2, 55), h(7, 2, 47)
RAG, RAG2, ROPE = h(5, 4, 22), h(5, 4, 17), h(7, 3, 40); ROPE2 = h(6, 3, 27); IRON = h(10, 0, 46); WOOD, WOOD2 = h(5, 4, 24), h(5, 4, 18); WOOL, WOOL2 = h(8, 1, 58), h(8, 1, 47)
GRIT = (h(8, 1, 28), h(7, 1, 52), h(9, 1, 38))
FAT = dict(wide=.97, belly=1.06, up=1.06, neck=1.5, tall=24, head=1.0, arm=1.0, leg=1.0)


def build(P=FAT, awake=False, bare=False):
    s = Skin(); W, B, U = P['wide'], P['belly'], P['up']; Z = P['tall']; K = (92 + Z) / 92; rnd = random.Random(7)
    s.part('body', 'hips')
    # rings round the spine: centre (up, back), lean in degrees, half width, depth to the front, depth to the back, label, how square
    SP = [((92, 34), 0, 74, 62, 58, 'hips'), ((122, 30), 4, 92, 100 * B, 66, 'belly'), ((158, 28), 8, 98, 112 * B, 74, 'belly'), ((196, 26), 14, 92, 92 * B, 82, 'belly'),
          ((230, 20), 24, 98, 70, 84, 'chest'), ((262, 6), 36, 108, 58, 74, 'chest'), ((284, -16), 52, 92, 46, 54, 'chest'), ((290, -44), 70, 52, 36, 40, 'neck')]
    n = 12; T = []
    for j, ((u, b), lean, w, df, db, lab) in enumerate(SP):
        t = math.radians(lean); row = []; u = 92 + Z + (u - 92) * U
        for k in range(n):
            a = tau * k / n; c, sn = math.cos(a), math.sin(a); q = 1.07 if k in (2, 10) else 1.0; q *= 1 + .025 * math.sin(k * 5.1 + j * 2.3)
            if k in (5, 7): q *= (1, 1.02, 1.12, 1.05, 1.16, 1.1, 1, 1)[j]          # the blades of the back, a hollow between them
            if k == 6: q *= (1, 1, .96, .92, .9, .93, 1, 1)[j]
            d = (df if c > 0 else db) * c * q; x = w * W * sn * q
            row.append(s.v(x, u - math.sin(t) * d, b * 1. - math.cos(t) * d, lab))
        T.append(row)
    def ring(A, C, col, skip=()):
        for k in range(n):
            if k in skip: continue
            j = (k + 1) % n; a, b_, c, d = A[k], A[j], C[j], C[k]; q = col(k, min(k, n - 1 - k))
            for t_ in (((a, b_, c), (a, c, d)) if k < n // 2 else ((a, b_, d), (b_, c, d))): s.tri(*t_, q)
    paints = [HIDE2, HIDE, HIDE, HIDE, HIDE, HIDE, HIDE2]
    for j in range(len(T) - 1): ring(T[j], T[j + 1], lambda k, m: PALE if m <= 1 and j in (1, 2) else HIDE3 if (m == 5 and j in (2, 3, 4)) or (j == 0 and m < 2) else HIDE2 if m == 4 and j in (1, 2, 3) else paints[j])
    s.cap(list(reversed(T[0])), HIDE3)
    # the head: skull, brow over the eyes, a blunt snout
    H = P['head']; hy, hz = 92 + Z + (290 - 92) * U + 6 * P['neck'], -58 - 6 * P['neck']; s.part('head', 'head'); at = lambda x, u, b: (x * H, hy + u * H, hz + b * H)
    def cut(z, half): return s.cut([at(x, u, z) for x, u in half], 'head')
    S = [cut(8, [(0, 34), (26, 28), (38, 4), (30, -24), (0, -34)]), cut(-22, [(0, 46), (28, 41), (45, 12), (38, -18), (0, -24)]), cut(-46, [(0, 46), (28, 44), (50, 24), (42, -10), (0, -14)]),
         cut(-53, [(0, 31), (22, 28), (43, 14), (40, -10), (0, -14)]), cut(-72, [(0, 22), (19, 18), (31, 3), (36, -10), (0, -14)]), cut(-86, [(0, 11), (17, 9), (27, -2), (28, -11), (0, -13)])]
    s.bridge(T[-1], S[0], HIDE2)
    s.between(S[0], S[1], [FACE, FACE, HIDE2, HIDE3]); s.between(S[1], S[2], [FACE, FACE, HIDE, MAW]); s.between(S[2], S[3], [HIDE2, HIDE2, HIDE2, GUM]); s.between(S[3], S[4], [FACE, FACE, HIDE, MAW]); s.between(S[4], S[5], [FACE, HIDE, HIDE, MAW]); s.cap(S[5], HIDE3)
    # eyes: under the brow. Shut: a dark crescent that hangs down; open: a red slit
    s.part('eye', 'head')
    for q in (1, -1):          # a lid like half a walnut under the brow; shut, its lash hangs in a dark bow; open, it is drawn up over a red eye
        O = [(-14, 3), (-7, 12), (6, 13), (15, 4), (11, -7), (0, -11), (-10, -7)]; ro = [s.v(*at(q * (26 + x), 25 + u, -51 - (3 if u > 5 else 5)), 'head', new=True) for x, u in O]; ri = [s.v(*at(q * (26 + x * .55), 25 + u * .55, -62 + (2 if u > 5 else 0)), 'head', new=True) for x, u in O]
        lid = [LIDS, LIDS, LIDS, LIDS, LID, LID, LIDS] if not awake else [LIDS, LIDS, LIDS, EYE, EYE, EYE, EYE]
        for k in range(7): m = (k + 1) % 7; f = ((ro[k], ro[m], ri[m]), (ro[k], ri[m], ri[k])); [s.tri(*(g if q < 0 else g[::-1]), lid[k]) for g in f]
        c = s.v(*at(q * 26, 24, -65), 'head', new=True)
        for k in range(7): m = (k + 1) % 7; g = (ri[k], ri[m], c); s.tri(*(g if q < 0 else g[::-1]), LIDS if not awake else h(0, 0, 4) if k in (4, 5) else EYE)
    # the under jaw stands out before the snout, two tusks in it
    s.part('jaw', 'jaw')
    def jc(z, w, top, bot): return [s.v(*at(x, u, z), 'jaw') for x, u in ((-w, top), (w, top), (w * .8, bot), (-w * .8, bot))]
    J = [jc(6, 32, -20, -42), jc(-40, 44, -13, -52), jc(-76, 41, -13, -48), jc(-94, 28, -13, -37)]
    for z0, z1, w0, w1 in ((-52, -76, 44, 42), (-76, -95, 42, 29)):          # the gum, red, all round
        for q in (1, -1): v = [s.v(*at(q * x, u, z), 'jaw', new=True) for x, u, z in ((w0, -9, z0), (w1, -9, z1), (w1 + 1, -19, z1), (w0 + 1, -19, z0))]; v = v if q > 0 else v[::-1]; s.tri(v[0], v[1], v[2], GUM); s.tri(v[0], v[2], v[3], GUM)
    v = [s.v(*at(x, u, -96), 'jaw', new=True) for x, u in ((-29, -9), (29, -9), (30, -19), (-30, -19))]; s.tri(v[0], v[1], v[2], GUM); s.tri(v[0], v[2], v[3], GUM)
    for a, b in zip(J, J[1:]):
        for k, c in enumerate((MAW, HIDE2, HIDE3, HIDE2)): j = (k + 1) % 4; s.tri(a[k], a[j], b[j], c); s.tri(a[k], b[j], b[k], c)
    s.cap(J[-1], HIDE); s.cap(list(reversed(J[0])), HIDE3)
    s.part('tusk', 'jaw')
    for x, z, r, le in ((29, -82, 9, 36), (-29, -82, 9, 28), (9, -90, 6, 13), (-8, -90, 6, 11)):
        o = [s.v(*at(x + r * math.sin(tau * k / 4 + .5), -16, z + r * math.cos(tau * k / 4 + .5)), 'jaw', new=True) for k in range(4)]; tip = s.v(*at(x * 1.06, -16 + le, z - 2), 'jaw', new=True)
        for k in range(4): s.tri(o[k], o[(k + 1) % 4], tip, TUSK)
    # ears: asleep they hang, awake they stand
    for q, nn in ((1, 'L'), (-1, 'R')):
        s.part('ear' + nn, 'ear' + nn); r = [at(q * 38, 30, -14), at(q * 42, 4, -14), at(q * 40, 16, 4)]; tip = at(q * 104, 74, 14) if awake else at(q * 88, -52, -6); mid = at(q * 76, 52 if awake else 6, -12); low = at(q * 66, 16 if awake else -30, 0)
        s.sheet([r[0], mid, tip, low, r[1]], HIDE2, back=HIDE3, lift=4)
    # arms: long, thin above and heavy below, knuckles near the floor
    A = P['arm']; sy = 92 + Z + (262 - 92) * U
    for q, nn in ((1, 'L'), (-1, 'R')):
        s.part('arm' + nn, 'arm' + nn); X = lambda v: q * v * W
        way = [((X(80), sy - 4, 4), 28 * A, 40 * A), ((X(108), sy - 26, 4), 36 * A, 41 * A), ((X(123), sy - 74, 6), 27 * A, 30 * A, 3), ((X(126), sy - 100, 4), 27 * A, 28 * A), ((X(130), sy - 136, -8), 33 * A, 33 * A, 5), ((X(130), sy - 178, -22), 20 * A, 20 * A)]
        rings = s.limb(way, lambda seg, k: (HIDE2 if k > 2 else HIDE), ridge=(q, 0, .3), sides=7, labels=['arm' + nn] * 3 + ['fore' + nn] * 3, end=None)
        c = np.array((X(130), sy - 200, -30)); s.part('hand' + nn, 'hand' + nn); w = s.ring(tuple(c + (0, 8, 2)), 25 * A, 29 * A, 7, label='hand' + nn); s.bridge(rings[-1], w, HIDE2); w2 = s.ring(tuple(c + (0, -16, -6)), 22 * A, 30 * A, 7, label='hand' + nn); s.tube([w, w2], HIDE, close='cap')
        for i, b in enumerate((-24, -4, 15)): s.limb([(tuple(c + (q * 3, -10, b - 4)), 11 * A, 11 * A), (tuple(c + (q * 2, -30, b - 8)), 11 * A, 11 * A), (tuple(c + (-q * 9, -44, b - 10)), 7 * A, 7 * A)], [HIDE, HIDE3], ridge=(q, 0, 0), sides=5, crest=0, hollow=0)
        s.limb([(tuple(c + (-q * 14, 0, -20)), 10 * A, 10 * A), (tuple(c + (-q * 22, -22, -32)), 8 * A, 8 * A)], [HIDE3], ridge=(q, 0, 0), sides=5, crest=0, hollow=0)
    # legs: short and thick, long flat feet
    G = P['leg']
    for q, nn in ((1, 'L'), (-1, 'R')):
        s.part('leg' + nn, 'thigh' + nn); X = lambda v: q * v * W
        way = [((X(44), 118 * K, 30), 44 * G, 54 * G), ((X(56), 84 * K, 12), 39 * G, 45 * G, 6), ((X(60), 56 * K, -4), 26 * G, 28 * G), ((X(60), 38 * K, 10), 27 * G, 31 * G, 4), ((X(60), 15, 22), 21 * G, 23 * G)]
        rings = s.limb(way, lambda seg, k: HIDE2 if seg in (1, 3) else HIDE, ridge=(0, 0, -1), sides=7, labels=['thigh' + nn] * 2 + ['shin' + nn] * 3, end=None)
        s.part('foot' + nn, 'foot' + nn); f = lambda pts: [s.v(X(60) + q * x * G, u, b, 'foot' + nn) for x, u, b in pts]
        F = [f([(-20, 0, 44), (20, 0, 44), (18, 20, 42), (-18, 20, 42)]), f([(-27, 0, 0), (29, 0, 0), (25, 27, 4), (-22, 27, 4)]), f([(-32, 0, -44), (40, 0, -38), (33, 15, -36), (-28, 17, -40)])]
        s.bridge(rings[-1], F[1], HIDE2) if 0 else None
        for a, b in zip(F, F[1:]):
            for k, c in enumerate((HIDE3, HIDE2, HIDE, HIDE2)): j = (k + 1) % 4; s.tri(a[k], a[j], b[j], c); s.tri(a[k], b[j], b[k], c)
        s.cap(list(reversed(F[0])), HIDE2); s.cap(F[2], HIDE2)
        for x, le in ((-20, 76), (4, 80), (27, 68)): s.limb([((X(60) + q * x * G, 9, -34), 11 * G, 9), ((X(60) + q * x * 1.1 * G, 7, -le + 14), 10 * G, 7), ((X(60) + q * x * 1.15 * G, 3, -le), 5 * G, 3)], [HIDE, NAIL], ridge=(0, 1, 0), sides=5, crest=0, hollow=0)
    # a goat's hide about the hips on a rope, the ring of keys on it
    s.part('rag', 'hips')
    G0 = [s.v(80 * W * math.sin(a) * 1.02, 106 + Z - 6 * math.cos(a), 32 - (96 if math.cos(a) > 0 else 72) * math.cos(a), 'hips') for a in [tau * k / 12 for k in range(12)]]
    G1 = [s.v(88 * W * math.sin(a) * 1.02, 84 + Z - 4 * math.cos(a), 32 - (98 if math.cos(a) > 0 else 76) * math.cos(a), 'hips') for a in [tau * k / 12 for k in range(12)]]
    for k in range(12): j = (k + 1) % 12; s.tri(G0[k], G0[j], G1[j], RAG); s.tri(G0[k], G1[j], G1[k], RAG)
    for a, le, w in ((0, 66, 50), (math.pi, 74, 54), (1.0, 40, 40), (-1.0, 48, 40), (2.2, 44, 42), (-2.2, 36, 42)):
        o = np.array((math.sin(a), 0, -math.cos(a))); t = np.array((math.cos(a), 0, math.sin(a))); r = 1 / math.hypot(math.cos(a) / (99 if math.cos(a) > 0 else 76), math.sin(a) / (88 * W)); c = o * r + np.array((0, 0, 32)); Q = [c - t * w + (0, 88 + Z, 0) - o * 7, c + t * w + (0, 88 + Z, 0) - o * 7, c + t * w * .8 + o * 3 + (0, 90 + Z - le * .8, 0), c + t * w * .1 + o * 6 + (0, 90 + Z - le, 0), c - t * w * .7 + o * 3 + (0, 90 + Z - le * .7, 0)]
        s.sheet([tuple(p) for p in Q], RAG2 if le > 50 else RAG, back=RAG2, lift=1)
    if not bare:
        # he slept on the gravel so often that it sticks: his left side, from the cheek to the hip
        s.part('grit', 'belly'); V = np.array(s.P, float); FF = [(t, l) for t, l in ((f, s.L[f[0]]) for f in s.F) if all(s.L[i] in ('belly', 'chest', 'armL', 'hips') for i in t)]; spots = []
        for t, lab in FF:
            c = V[list(t)].mean(0); m = np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]]); ar = np.linalg.norm(m) / 2
            if c[0] > 58 and c[1] > 104 + Z and ar > 160 and c[2] < 70: spots.append((c, m / (2 * ar), lab))
        rnd.shuffle(spots); kept = []
        for c, m, lab in spots:
            if len(kept) >= 17: break
            if m[0] < 0: m = -m
            if any(np.linalg.norm(c - k) < 26 for k in kept): continue
            kept.append(c); r = rnd.choice((8, 10, 13, 16)); a = np.cross(m, (0, 1, 0)); a /= np.linalg.norm(a) or 1; b = np.cross(m, a); k0 = rnd.uniform(0, 1); O = [s.v(*(c - m * 2 + (a * math.cos(tau * (i + k0) / 5) * r * rnd.uniform(.8, 1.2) + b * math.sin(tau * (i + k0) / 5) * r)), lab, new=True) for i in range(5)]; tip = s.v(*(c + m * r * .55 + a * r * .2), lab, new=True); g = rnd.choice(GRIT)
            for i in range(5): s.tri(O[i], O[(i + 1) % 5], tip, g)
    # the stone he throws when he is awake: not there until he has picked it up
    s.glow('stone', 250); s.part('stone', 'stone', flat=True); r0 = random.Random(2); c = np.array((118 * W, sy - 252, -44)); V = [[s.v(*(c + (math.sin(tau * (k + .5 * j) / 6) * w * r0.uniform(.85, 1.15), u, math.cos(tau * (k + .5 * j) / 6) * w * r0.uniform(.85, 1.15))), 'stone', new=True) for k in range(6)] for j, (u, w) in enumerate(((-18, 25), (12, 31)))]
    lo, hi = s.v(*(c + (0, -32, 0)), 'stone', new=True), s.v(*(c + (4, 30, 0)), 'stone', new=True)
    for k in range(6): j = (k + 1) % 6; g = GRIT[k % 3]; s.tri(lo, V[0][j], V[0][k], GRIT[2]); s.tri(V[0][k], V[0][j], V[1][k], GRIT[2]); s.tri(V[0][j], V[1][j], V[1][k], g); s.tri(V[1][k], V[1][j], hi, GRIT[1])
    s.glow(None)
    # the club: a young tree, its head a stone in goat's wool, bound with rope: what he lays his cheek on. In his right hand, its head on the floor before him
    s.part('club', 'club'); g = np.array((-130 * W, sy - 224, -36)); E_ = np.array((-108 * W, 33, -200)); ax = (E_ - g) / np.linalg.norm(E_ - g); L = np.linalg.norm(E_ - g)
    s.limb([(tuple(g - ax * 46), 9, 9), (tuple(g), 9, 9), (tuple(g + ax * L * .7), 13, 13), (tuple(E_), 15, 15)], [WOOD2, WOOD, WOOD2], ridge=(0, 1, 0), sides=5, crest=0, hollow=0, labels=['club'] * 4)
    s.part('wool', 'club'); side = np.cross(ax, (0, 1, 0)); side /= np.linalg.norm(side); upv = np.cross(side, ax); RR = []
    for d, r in ((-62, 24), (-50, 37), (-24, 33), (-14, 32), (14, 39), (38, 31), (47, 33), (66, 25)):          # a stone rolled in a goat's hide, tied twice
        RR.append([s.v(*(E_ + ax * 8 + side * d + (ax * math.cos(tau * k / 7) * 1.05 + upv * math.sin(tau * k / 7) * .9) * r * (rnd.uniform(.88, 1.12) if d not in (-24, -14, 38, 47) else 1)), 'club') for k in range(7)])
    for i, (a, b) in enumerate(zip(RR, RR[1:])):
        for k in range(7): j = (k + 1) % 7; c = ROPE2 if i in (2, 5) else (WOOL, WOOL2)[(i * 2 + k) % 3 == 0]; s.tri(a[k], a[j], b[j], c); s.tri(a[k], b[j], b[k], c)
    s.cap(RR[-1], WOOL2); s.cap(list(reversed(RR[0])), WOOL2)
    return s


def zed(s, k):
    """a Z of sleep, as the game's own trolls breathe them: seen from both sides"""
    s.glow(f'z{k}', 250); s.part(f'zed{k}', f'z{k}'); r = (15, 19, 23)[k]; w = r * .34; P = lambda x, u, b: s.v(x, 400 + u, -60 + b, new=True); c = h(9, 1, 100)
    for b, f in ((-1, 1), (1, 0)):
        for q in ([(-r, r), (r, r), (r, r - w), (-r, r - w)], [(r, r - w), (-r + w * 1.3, -r + w), (-r, -r + w), (r - w * 1.3, r - w)], [(-r, -r + w), (r, -r + w), (r, -r), (-r, -r)]):
            v = [P(x, u, b) for x, u in q]; n0 = len(s.F)
            for t in ((0, 1, 2), (0, 2, 3)): s.tri(*(v[i] for i in (t if f else t[::-1])), c)
            s.__dict__.setdefault('_up', set()).update(range(n0, len(s.F)))
    s.glow(None)
