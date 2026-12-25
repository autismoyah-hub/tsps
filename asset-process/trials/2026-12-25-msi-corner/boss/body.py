"""Snig, the weir giant: a lean, stooped giant of the fen with a gaff (a hooked pole) and a great wicker eel trap.
One skin for the body; the pole and the trap are what he holds. Front is minus back; units of the model, a player is 190 high.
Three stances (FORMS) were blocked out; the one kept is 'side'."""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
tau = math.tau

# three paints: fen skin, wet leather, willow
SKIN, SKIN_D, SKIN_L, SKIN_DD = h(10, 1, 56), h(10, 1, 47), h(9, 1, 66), h(10, 1, 36)
LEATH, LEATH_D = h(6, 3, 24), h(6, 3, 16)
WILLOW, WILLOW_D, HOOP, GAP = h(7, 3, 44), h(7, 3, 34), h(6, 3, 28), h(5, 4, 12)   # GAP: the dark seen between the staves
WOOD, WOOD_D, IRON, IRON_L = h(5, 4, 28), h(5, 4, 20), h(10, 0, 48), h(10, 0, 68)
MAW, TOOTH, EYE, GLINT = h(1, 5, 10), h(9, 2, 90), h(0, 0, 6), h(9, 6, 70)

# stances: where shoulder, elbow, wrist go on each side; what the hands hold
FORMS = {
    'side': dict(  # trap hangs from the left fist by his side, pole planted in the right
        L=((86, 268, -6), (128, 214, 8), (142, 172, -40)), R=((-86, 268, -6), (-130, 204, 4), (-134, 178, -62)),
        pole=((-142, 0, -74), (-128, 452, -54)), trap=((146, 158, -30), (166, 46, -168))),
    'back': dict(  # trap slung over the back, its mouth over his head; pole across him in both hands
        L=((86, 268, -6), (112, 196, -30), (62, 170, -96)), R=((-86, 268, -6), (-124, 204, -8), (-92, 200, -92)),
        pole=((150, 40, -110), (-230, 330, -84)), trap=((24, 190, 118), (-10, 420, -10))),
    'clap': dict(  # the trap held out before him in both hands, about to come down
        L=((86, 268, -6), (118, 232, -56), (66, 268, -132)), R=((-86, 268, -6), (-118, 232, -56), (-66, 268, -132)),
        pole=((-10, 250, 110), (60, 440, 70)), trap=((0, 320, -150), (0, 170, -176))),
}
POSE = FORMS['side']


def build(form='side', broken=False, bare=False):
    """broken: the second form, the trap is gone (he has thrown what was left of it away)."""
    F = FORMS[form]; s = Skin()
    s.part('body', 'hips')
    # rings round the spine: centre (up, back), lean forward in degrees, half width, depth in front, depth behind, joint
    SP = [((150, 26), 8, 50, 34, 36, 'hips'), ((172, 24), 14, 46, 36, 36, 'belly'), ((198, 18), 24, 52, 38, 44, 'belly'),
          ((226, 8), 34, 74, 44, 56, 'chest'), ((254, -8), 46, 94, 46, 60, 'chest'), ((278, -28), 60, 90, 36, 50, 'chest'), ((290, -50), 74, 40, 30, 34, 'neck')]
    n = 12; T = []
    for j, ((u, b), lean, w, df, db, lab) in enumerate(SP):
        t = math.radians(lean); row = []
        for k in range(n):
            a = tau * k / n; c, sn = math.cos(a), math.sin(a); q = 1.0
            if k in (2, 10): q = 1.06
            if k in (5, 7): q = (1, 1.02, 1.05, 1.1, 1.14, 1.12, 1)[j]      # the two blades of the back
            if k == 6: q = (1, .94, .9, .9, .92, .94, 1)[j]                  # the furrow of the spine
            if k in (1, 11) and j in (3, 4): q = 1.08                        # the breast
            d = (df if c > 0 else db) * c * q; x = w * sn * q
            row.append(s.v(x, u - math.sin(t) * d, b - math.cos(t) * d, lab))
        T.append(row)

    def ring(A, C, col, skip=()):
        for k in range(n):
            if k in skip: continue
            j = (k + 1) % n; q = col(min(k, n - 1 - k))
            for tr in (((A[k], A[j], C[j]), (A[k], C[j], C[k])) if k < n // 2 else ((A[k], A[j], C[k]), (A[j], C[j], C[k]))): s.tri(*tr, q)
    paint = [  # one list a row of the trunk, from the breast (0) round to the spine (5)
        [SKIN, SKIN, SKIN, SKIN_D, SKIN_D, SKIN_D], [SKIN_L, SKIN_L, SKIN, SKIN_D, SKIN_D, SKIN_D], [SKIN_L, SKIN, SKIN, SKIN, SKIN_D, SKIN_D],
        [SKIN, SKIN, SKIN, SKIN, SKIN, SKIN_D], [SKIN, SKIN, SKIN, SKIN, SKIN_D, SKIN_D], [SKIN, SKIN, SKIN, SKIN, SKIN, SKIN_D]]
    for j in range(len(T) - 1): ring(T[j], T[j + 1], lambda m, j=j: paint[j][m])
    s.cap(list(reversed(T[0])), LEATH_D)

    # the head: a long skull, a heavy brow, a long flat jaw; bald under an eel-skin cap
    hu, hb = 318, -84; s.part('head', 'head')
    at = lambda x, u, b: (x, hu + u, hb + b)
    cut = lambda b, half: s.cut([at(x, u, b) for x, u in half], 'head')
    S = [cut(32, [(0, 26), (22, 20), (28, 0), (20, -22), (0, -28)]), cut(8, [(0, 38), (27, 30), (34, 6), (26, -20), (0, -24)]),
         cut(-16, [(0, 34), (24, 28), (35, 14), (28, -10), (0, -12)]), cut(-24, [(0, 20), (17, 18), (29, 6), (27, -9), (0, -11)]),
         cut(-38, [(0, 12), (10, 11), (17, 0), (22, -9), (0, -10)]), cut(-48, [(0, 4), (7, 3), (11, -3), (15, -9), (0, -10)])]
    s.bridge(T[-1], S[0], SKIN_D)
    s.between(S[0], S[1], [LEATH, LEATH, SKIN, SKIN_D]); s.between(S[1], S[2], [LEATH, LEATH, SKIN, SKIN_D]); s.between(S[2], S[3], [SKIN_DD, SKIN_DD, SKIN, SKIN_D])
    s.between(S[3], S[4], [SKIN, SKIN, SKIN, MAW]); s.between(S[4], S[5], [SKIN_L, SKIN, SKIN, MAW]); s.cap(S[5], SKIN_D)
    # eyes: small, deep under the brow
    s.part('eye', 'head')
    for q in (1, -1):
        e = [at(q * 8, 11, -27), at(q * 24, 16, -24), at(q * 22, 5, -28), at(q * 11, 4, -29)]
        v = [s.v(*p, 'head', new=True) for p in e]; v = v if q > 0 else v[::-1]
        s.tri(v[0], v[1], v[2], EYE); s.tri(v[0], v[2], v[3], EYE)
        g = [s.v(*at(q * x, u, -30), 'head', new=True) for x, u in ((13, 12), (19, 11), (15, 7))]; g = g if q > 0 else g[::-1]; s.tri(*g, GLINT)
    # under jaw, set forward, two blunt teeth
    s.part('jaw', 'jaw')
    jc = lambda b, w, top, bot: [s.v(*at(x, u, b), 'jaw') for x, u in ((-w, top), (w, top), (w * .72, bot), (-w * .72, bot))]
    J = [jc(6, 24, -16, -34), jc(-26, 27, -13, -38), jc(-46, 22, -13, -32), jc(-52, 13, -14, -28)]
    for a, b in zip(J, J[1:]):
        for k, c in enumerate((MAW, SKIN_D, SKIN_DD, SKIN_D)): j = (k + 1) % 4; s.tri(a[k], a[j], b[j], c); s.tri(a[k], b[j], b[k], c)
    s.cap(J[-1], SKIN); s.cap(list(reversed(J[0])), SKIN_DD)
    for q in (1, -1):
        o = [s.v(*at(q * 13 + 4.5 * math.sin(tau * k / 4 + .7), -14, -46 + 4.5 * math.cos(tau * k / 4 + .7)), 'jaw', new=True) for k in range(4)]; tip = s.v(*at(q * 15, -1, -48), 'jaw', new=True)
        for k in range(4): s.tri(o[k], o[(k + 1) % 4], tip, TOOTH)
    # ears, long and flat, standing off the cap
    s.part('ear', 'head')
    for q in (1, -1):
        s.sheet([at(q * 28, 14, 8), at(q * 48, 30, 18), at(q * 58, 20, 24), at(q * 42, -2, 18), at(q * 28, -8, 10)], SKIN_D, back=SKIN_DD, lift=4)

    # arms: long and lean above, heavy at the forearm, big hands
    for q, nn in ((1, 'L'), (-1, 'R')):
        sh, el, wr = (np.array(p, float) for p in F[nn])
        s.part('arm' + nn, 'arm' + nn)
        m1 = sh + (el - sh) * .34; m2 = el + (wr - el) * .28; m3 = el + (wr - el) * .86
        way = [(tuple(sh + (-q * 14, 2, 0)), 24, 28), (tuple(m1 + (q * 3, 0, 0)), 24, 26, 5), (tuple(el), 15, 16), (tuple(m2 + (q * 2, 0, 0)), 23, 22, 4), (tuple(m3), 13, 12), (tuple(wr), 13, 12)]
        rings = s.limb(way, lambda seg, k: SKIN_D if k > 2 else SKIN, ridge=(q, .2, .5), sides=7, labels=['arm' + nn] * 2 + ['fore' + nn] * 4, end=None)
        # a leather wrap on each forearm
        s.part('wrap' + nn, 'fore' + nn)
        a0, a1 = el + (wr - el) * .56, el + (wr - el) * .9
        s.limb([(tuple(a0), 20, 19), (tuple(a1), 16, 15)], LEATH, ridge=(q, .2, .5), sides=7, crest=0, hollow=0, end=None)
        # hand: a fist block round what it holds, three fingers and a thumb
        s.part('hand' + nn, 'hand' + nn)
        d = wr - el; d = d / np.linalg.norm(d); c = wr + d * 18
        w1 = s.ring(tuple(wr + d * 3), 15, 17, 7, axis=tuple(d), label='hand' + nn); s.bridge(rings[-1], w1, SKIN_D)
        w2 = s.ring(tuple(c), 19, 20, 7, axis=tuple(d), label='hand' + nn); s.tube([w1, w2], SKIN, close='cap')
        fwd = np.array((0, 0, -1.))
        for i, off in enumerate((-12, 1, 14)):
            base = c + np.array((off * q * .2, off * .8, -8));
            s.limb([(tuple(base), 7, 7), (tuple(base + np.array((-q * 6, -2, -16))), 6, 6), (tuple(base + np.array((-q * 20, -6, -8))), 4, 4)], [SKIN, SKIN_DD], ridge=(q, 0, 0), sides=4, crest=0, hollow=0)

    # legs: bent, set wide, long flat feet with three toes
    for q, nn in ((1, 'L'), (-1, 'R')):
        X = lambda v: q * v
        s.part('leg' + nn, 'thigh' + nn)
        way = [((X(34), 154, 26), 28, 32), ((X(54), 122, -4), 29, 32, 5), ((X(68), 92, -34), 17, 18), ((X(68), 70, -20), 20, 24, 4), ((X(66), 24, 14), 11, 12)]
        rings = s.limb(way, lambda seg, k: SKIN_D if k > 2 else SKIN, ridge=(0, 0, -1), sides=7, labels=['thigh' + nn] * 2 + ['shin' + nn] * 3, end=None)
        s.part('foot' + nn, 'foot' + nn)
        f = lambda pts: [s.v(X(66) + q * x, u, b, 'foot' + nn) for x, u, b in pts]
        Fo = [f([(-13, 0, 30), (13, 0, 30), (12, 19, 26), (-12, 19, 26)]), f([(-19, 0, -4), (21, 0, -4), (17, 27, 6), (-15, 27, 6)]), f([(-26, 0, -38), (32, 0, -34), (26, 12, -32), (-22, 14, -36)])]
        for a, b in zip(Fo, Fo[1:]):
            for k, c in enumerate((SKIN_DD, SKIN_D, SKIN, SKIN_D)): j = (k + 1) % 4; s.tri(a[k], a[j], b[j], c); s.tri(a[k], b[j], b[k], c)
        s.cap(list(reversed(Fo[0])), SKIN_D); s.cap(Fo[2], SKIN_D)
        for x, le, sp in ((-18, 60, -8), (2, 72, 2), (23, 58, 14)):
            s.limb([((X(66) + q * x, 8, -28), 9, 8), ((X(66) + q * (x + sp * .5), 7, -le + 12), 8, 6), ((X(66) + q * (x + sp), 3, -le - 4), 4, 3)], [SKIN, SKIN_DD], ridge=(0, 1, 0), sides=5, crest=0, hollow=0)

    # a kilt of eel skins: a belt, then tongues of unequal length
    s.part('kilt', 'hips')
    G0 = [s.v(52 * math.sin(a), 176 - 4 * math.cos(a), 24 - 40 * math.cos(a), 'hips') for a in [tau * k / 12 for k in range(12)]]
    G1 = [s.v(58 * math.sin(a), 156 - 4 * math.cos(a), 26 - 46 * math.cos(a), 'hips') for a in [tau * k / 12 for k in range(12)]]
    for k in range(12): j = (k + 1) % 12; s.tri(G0[k], G0[j], G1[j], LEATH_D); s.tri(G0[k], G1[j], G1[k], LEATH_D)
    for a, le, w in ((0.0, 82, 22), (.62, 60, 17), (-.66, 70, 18), (1.45, 48, 20), (-1.5, 54, 20), (2.3, 66, 19), (-2.35, 58, 19), (math.pi, 78, 24)):
        o = np.array((math.sin(a), 0, -math.cos(a))); t = np.array((math.cos(a), 0, math.sin(a)))
        c = np.array((60 * math.sin(a), 164, 26 - 47 * math.cos(a)))
        Q = [c - t * w, c + t * w, c + t * w * .7 + o * 7 + (0, -le * .72, 0), c + o * 10 + (0, -le, 0), c - t * w * .6 + o * 7 + (0, -le * .66, 0)]
        s.sheet([tuple(p) for p in Q], LEATH if le > 60 else LEATH_D, back=LEATH_D, lift=1.5)
    # a strap from the right shoulder to the belt, with a coil of line on it
    s.part('strap', 'chest')
    pts = [(-52, 298, -34), (-24, 262, -82), (12, 228, -62), (42, 192, -24)]
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a, float), np.array(b, float)
        s.sheet([tuple(a + (-7, 6, -2)), tuple(a + (7, -6, -2)), tuple(b + (7, -6, -2)), tuple(b + (-7, 6, -2))], LEATH, back=LEATH_D, lift=1)

    # the lead sinker on its bit of line and the cast net: not there until he takes them up
    if not bare:
        sinker(s, np.array(LEAD, float)); net(s, np.array(F['L'][2], float) + (10, -12, -8))
    # what he holds
    if not bare:
        pole(s, *F['pole'])
        if not broken: trap(s, *F['trap'])
    return s


LEAD = (-129.0, 440.0, -118.0)          # under the hook of the upright pole


def sinker(s, c):
    s.glow('lead', 250); s.part('lead', 'lead', flat=True)
    hook = c + (0, 34, 6)
    s.sheet([tuple(hook + (-2, 0, 0)), tuple(hook + (2, 0, 0)), tuple(c + (2, 12, 0)), tuple(c + (-2, 12, 0))], LEATH_D, back=LEATH_D, lift=0)
    top, bot = s.v(*(c + (0, 16, 0)), 'lead', new=True), s.v(*(c + (0, -18, 0)), 'lead', new=True)
    R_ = [s.v(*(c + (15 * math.sin(tau * k / 6), -3, 15 * math.cos(tau * k / 6))), 'lead', new=True) for k in range(6)]
    for k in range(6): j = (k + 1) % 6; s.tri(top, R_[k], R_[j], IRON if k % 2 else IRON_L); s.tri(bot, R_[j], R_[k], h(10, 0, 34))
    s.glow(None)


def net(s, hand):
    """a cast net gathered at the fist: sixteen cords spreading to a weighted rim"""
    s.glow('net', 250); s.part('net', 'net')
    n = 14
    def ring(dn, r, w=0.0): return [hand + (r * math.sin(tau * (k + w) / n), -dn, r * math.cos(tau * (k + w) / n)) for k in range(n)]
    A, B, C = ring(4, 8), ring(62, 58), ring(112, 92)
    for k in range(n):
        j = (k + 1) % n
        for P, Q, wd in ((A, B, 3.2), (B, C, 3.2)):
            d = np.array((math.cos(tau * k / n), 0, -math.sin(tau * k / n))) * wd
            s.sheet([tuple(P[k] - d), tuple(P[k] + d), tuple(Q[k] + d), tuple(Q[k] - d)], h(7, 3, 46), back=h(7, 3, 36), lift=0)
        for Q, c in ((B, h(7, 3, 36)), (C, h(6, 3, 22))):
            s.sheet([tuple(Q[k]), tuple(Q[j]), tuple(Q[j] - (0, 6, 0)), tuple(Q[k] - (0, 6, 0))], c, back=c, lift=0)
        x = C[k] - (0, 6, 0); s.sheet([tuple(x + (-4, 0, 0)), tuple(x + (4, 0, 0)), tuple(x + (0, -10, 0))], IRON, back=IRON, lift=0)
    s.glow(None)


def pole(s, foot, head):
    """the gaff: a dark pole, a great iron hook turned forward at its head"""
    a, b = np.array(foot, float), np.array(head, float); ax = (b - a) / np.linalg.norm(b - a); L = np.linalg.norm(b - a)
    s.part('pole', 'pole')
    s.limb([(tuple(a), 7, 7), (tuple(a + ax * L * .5), 9, 9), (tuple(a + ax * (L - 40)), 8, 8), (tuple(b), 10, 10)], [WOOD_D, WOOD, LEATH_D], ridge=(0, 0, -1), sides=5, crest=0, hollow=0, labels=['pole'] * 4)
    s.part('hook', 'pole')
    fw = np.cross((1, 0, 0), ax); fw = fw / np.linalg.norm(fw)
    if fw[2] > 0: fw = -fw
    path = [(b - ax * 6, 9), (b + ax * 34, 10), (b + ax * 50 + fw * 26, 11), (b + ax * 32 + fw * 56, 10), (b - ax * 2 + fw * 60, 7), (b - ax * 22 + fw * 44, 1.5)]
    s.limb([(tuple(p), r * .62, r) for p, r in path], [IRON, IRON, IRON_L, IRON_L, IRON_L], ridge=(1, 0, 0), sides=4, crest=0, hollow=0, labels=['pole'] * len(path))


def trap(s, top, mouth, label='trap'):
    """a woven eel trap: a long bell of willow, three hoops, a dark mouth with withies turned inward"""
    a, b = np.array(top, float), np.array(mouth, float); ax = (b - a) / np.linalg.norm(b - a); L = np.linalg.norm(b - a)
    u = np.cross(ax, (0, 0, 1)); u /= np.linalg.norm(u); v = np.cross(ax, u)
    n = 14
    def rr(t, r, turn=0.0): return [s.v(*(a + ax * L * t + (u * math.cos(tau * (k + turn) / n) + v * math.sin(tau * (k + turn) / n)) * r), label, new=True) for k in range(n)]
    s.part('trap', label)
    prof = [(0, 12, None), (.06, 15, 'h'), (.12, 13, None), (.30, 33, None), (.36, 37, 'h'), (.42, 36, None), (.60, 30, None), (.66, 33, 'h'), (.72, 32, None), (.90, 48, None), (1.0, 60, 'h')]
    rows = [rr(t, r) for t, r, _ in prof]
    for i in range(len(rows) - 1):
        hoop = prof[i + 1][2] == "h"                  # one thin hoop, the rest open staves
        for k in range(n):
            j = (k + 1) % n; c = HOOP if hoop else (WILLOW if k % 2 == 0 else GAP)
            s.tri(rows[i][k], rows[i][j], rows[i + 1][j], c); s.tri(rows[i][k], rows[i + 1][j], rows[i + 1][k], c)
    s.cap(list(reversed(rows[0])), HOOP)
    inner = rr(.72, 18, .5)
    for k in range(n):
        j = (k + 1) % n; s.tri(rows[-1][j], rows[-1][k], inner[k], WILLOW_D if k % 2 else MAW); s.tri(rows[-1][j], inner[k], inner[j], MAW)
    s.cap(inner, MAW)
