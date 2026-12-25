"""Offcut: a filleted fish (head, backbone, tail) that walks on its two side fins. Two bodies on ONE skeleton.
(x across, up, back toward the tail; the head points to negative back). A tile is 128."""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from osrskit.colour import hsl as h

# the skeleton, the same for both forms
FOOT = {'L': (49.0, 0.0, -14.0), 'R': (-49.0, 0.0, -14.0)}
JOINTS = [('body', None, (0, 48, 0)), ('jaw', 'body', (0, 32, -6)), ('lure1', 'body', (0, 82, -22)), ('lure2', 'lure1', (0, 106, -26)),
          ('crest', 'body', (0, 80, 0)), ('spine1', 'body', (0, 50, 14)), ('spine2', 'spine1', (0, 43, 36)), ('spine3', 'spine2', (0, 32, 55)),
          ('tail', 'spine3', (0, 18, 76))]
for q, n in ((1, 'L'), (-1, 'R')):
    JOINTS += [(f'arm{n}', 'body', (q * 28, 36, -9)), (f'fore{n}', f'arm{n}', (q * 47, 37, 0)), (f'fin{n}', f'fore{n}', (q * 49, 8, -11))]


def rig(name='offcut', k=1.):
    R = Rig(name)
    for n, p, at in JOINTS: R.joint(n, p, tuple(round(c * k, 2) for c in at))
    return R


COMMON = dict(
    HIDE=h(2, 5, 36), HIDE_L=h(2, 5, 36), HIDE_D=h(2, 5, 30), BELLY=h(7, 3, 68), BELLY_D=h(7, 3, 68), LIP=h(5, 4, 58),
    MOUTH=h(0, 4, 13), TONGUE=h(0, 5, 34), TOOTH=h(9, 1, 88), MEAT=h(2, 4, 68), MEAT_D=h(2, 5, 30), GILL=h(5, 4, 58), BONE=h(8, 2, 72), BONE_D=h(8, 2, 72),
    WEB=h(4, 6, 43), WEB_D=h(4, 6, 43), RAY=h(2, 5, 30), EYE=h(8, 6, 66), EYE_D=h(6, 5, 42), PUPIL=h(2, 2, 6),
    # sections of the skull, snout to the cut: (back, [(x, up) from ridge to keel])
    head=[(-49, [(0, 61), (7, 59), (13, 54), (15, 48), (13, 42), (8, 40), (0, 41)]),
          (-37, [(0, 74), (9, 72), (24, 68), (25, 54), (22, 43), (12, 38), (0, 40)]),
          (-18, [(0, 87), (13, 81), (30, 74), (32, 54), (27, 39), (15, 31), (0, 31)]),
          (-2, [(0, 83), (15, 80), (29, 70), (33, 54), (27, 37), (15, 27), (0, 25)]),
          (5, [(0, 75), (12, 72), (22, 63), (25, 51), (21, 38), (12, 30), (0, 28)]),
          (14, [(0, 68), (10, 66), (17, 59), (19, 49), (15, 39), (9, 34), (0, 33)])],
    nose=(0, 49, -60),
    jaw=[(-52, [(0, 35), (11, 39), (13, 33), (8, 27), (0, 25)]),
         (-39, [(0, 32), (20, 39), (22, 30), (13, 21), (0, 19)]),
         (-20, [(0, 29), (26, 37), (25, 27), (15, 18), (0, 16)]),
         (-3, [(0, 31), (19, 36), (18, 27), (10, 21), (0, 20)])],
    chin=(0, 31, -62), hinge=(0, 30, 5),
    eye=((30, 66, -28), 12), arm=1.14, spine=1.0)

OLD = dict(
    HIDE=h(36, 2, 30), HIDE_L=h(36, 2, 30), HIDE_D=h(36, 2, 24), BELLY=h(9, 2, 56), BELLY_D=h(9, 2, 56), LIP=h(1, 4, 31),
    MOUTH=h(0, 4, 12), TONGUE=h(0, 5, 30), TOOTH=h(8, 2, 74), MEAT=h(2, 3, 62), MEAT_D=h(1, 4, 31), GILL=h(1, 4, 31), BONE=h(8, 2, 62), BONE_D=h(8, 2, 62),
    WEB=h(1, 4, 31), WEB_D=h(1, 4, 31), RAY=h(36, 2, 24), EYE=h(10, 6, 68), EYE_D=h(8, 5, 40), PUPIL=h(2, 2, 6),
    head=[(-40, [(0, 66), (14, 65), (25, 60), (27, 52), (23, 47), (13, 45), (0, 45)]),
          (-32, [(0, 79), (20, 78), (37, 71), (38, 58), (31, 47), (17, 43), (0, 43)]),
          (-16, [(0, 93), (21, 91), (43, 79), (46, 58), (38, 39), (20, 30), (0, 30)]),
          (-2, [(0, 95), (20, 92), (40, 78), (47, 57), (38, 35), (20, 25), (0, 23)]),
          (6, [(0, 85), (17, 82), (31, 70), (35, 54), (29, 37), (16, 29), (0, 27)]),
          (16, [(0, 73), (13, 71), (21, 62), (24, 50), (19, 39), (11, 33), (0, 32)])],
    nose=(0, 56, -45),
    jaw=[(-52, [(0, 47), (20, 53), (25, 45), (16, 36), (0, 33)]),
         (-40, [(0, 40), (33, 49), (35, 37), (23, 26), (0, 23)]),
         (-21, [(0, 30), (38, 41), (39, 27), (25, 15), (0, 13)]),
         (-2, [(0, 30), (29, 37), (30, 27), (17, 19), (0, 17)])],
    chin=(0, 41, -59), hinge=(0, 27, 7),
    eye=((43, 74, -23), 9.5), arm=1.34, spine=1.3)


def build(form):
    P = OLD if form == 'old' else COMMON
    old = form == 'old'
    c = type('C', (), P)
    s = Skin()
    s.glow('body', 0)                                                   # the whole thing can fade out at the end of the death

    def plate(outline, n, t, cols, label, part):
        """A thin closed fin: outline = points in order (flat-ish), n = its normal, t = half thickness, cols = f(k) for the fan triangle k."""
        s.part(part, label)
        n = np.array(n, float); n /= np.linalg.norm(n)
        O = [np.array(p, float) for p in outline[1:]]; root = np.array(outline[0], float)
        a = [s.v(*(p + n * t * .45), label=label) for p in O]; b = [s.v(*(p - n * t * .45), label=label) for p in O]
        ra = s.v(*(root + n * t), label=label); rb = s.v(*(root - n * t), label=label)
        for k in range(len(O) - 1):
            s.tri(ra, a[k], a[k + 1], cols(k)); s.tri(rb, b[k + 1], b[k], cols(k))
            s.quad(a[k], b[k], b[k + 1], a[k + 1], c.RAY)
        s.tri(ra, rb, b[0], c.RAY); s.tri(ra, b[0], a[0], c.RAY)
        s.tri(rb, ra, a[-1], c.RAY); s.tri(rb, a[-1], b[-1], c.RAY)

    # -------------------------------------------------------------- the skull
    s.part('head', 'body')
    S = [s.cut([(x, u, b) for x, u in rows]) for b, rows in c.head]
    top = [c.HIDE_D, c.HIDE, c.HIDE, c.HIDE_L]
    front = top + [c.LIP, c.MOUTH]                                      # ahead of the jaw hinge the underside is the roof of the mouth
    back = top + [c.BELLY_D, c.BELLY]
    s.between(S[0], S[1], front, skip=())
    s.between(S[1], S[2], front[:4] + [c.LIP, c.MOUTH], skip=(2,) if old else (0, 2))     # strip 2 is the eye socket, strip 0 the crest's slot
    s.between(S[2], S[3], back, skip=(0, 4))                           # strip 4: the fin's root
    s.between(S[3], S[4], [c.HIDE_D, c.GILL, c.GILL, c.GILL, c.BELLY_D, c.BELLY], skip=(0,))       # the gill line: a pale rim round the back of the cheek
    s.between(S[4], S[5], back)
    s.fan(S[0], c.nose, lambda i: [c.HIDE, c.HIDE, c.HIDE, c.HIDE_L, c.LIP, c.MOUTH][min((i - 1) % 12, 11 - (i - 1) % 12)])
    # the cut: a ring of dark red, then pale meat, the backbone coming out of the middle
    zc, uc = c.head[-1][0], 50
    meat = []
    for i in S[5]:
        x, u, b = s.P[i]
        meat.append(s.v(x * .84, uc + (u - uc) * .84, zc + 3))
    s.part('cut', 'body')
    s.bridge(S[5], meat, c.MEAT_D)

    # -------------------------------------------------------------- eyes: a raised rim drawn out of the socket, a flat iris, a pupil
    (ex, eu, eb), er = c.eye
    for q in (1, -1):
        s.part('eye', 'body')
        axis = np.array((q * .70, .42, -.58)); axis /= np.linalg.norm(axis)
        o = s.opening(q, [S[1], S[2]], 2)
        cen = np.array((q * ex, eu, eb), float)
        rim = s.ring(cen, er * 1.22, er * 1.22, 7, axis=tuple(axis), turn=90)
        s.bridge(o, rim, c.HIDE_D)
        iris = s.ring(cen + axis * 1.5, er * .9, er * .9, 7, axis=tuple(axis), turn=90)
        s.bridge(rim, iris, lambda k: c.HIDE_D)
        pup = s.ring(cen + axis * 3.0 + np.array((0, 0, -er * .12)), er * .42, er * .52, 5, axis=tuple(axis), turn=90)
        s.bridge(iris, pup, lambda k: c.EYE)
        s.fan(pup, tuple(cen + axis * 3.6), c.PUPIL)
        # brow: a heavy lid over the eye
        s.part('brow', 'body')
        b0 = np.array((q * ex * .82, eu + er * 1.05, eb - er * .9)); b1 = np.array((q * ex * .98, eu + er * .72, eb + er * 1.0))
        mid = (b0 + b1) / 2 + np.array((q * er * .45, er * .5, -2))
        a = s.v(*b0); d = s.v(*b1); m = s.v(*mid); inn = s.v(q * ex * .7, eu + er * 1.3, eb); und = s.v(*(cen + axis * 1.0 + np.array((0, er * .78, 0))))
        for t in ((a, m, inn, c.HIDE), (m, d, inn, c.HIDE), (a, und, m, c.HIDE_D), (und, d, m, c.HIDE_D), (a, inn, und, c.HIDE_D), (inn, d, und, c.HIDE_D)):
            s.tri(*t)

    # -------------------------------------------------------------- the lower jaw
    s.part('jaw', 'jaw')
    J = [s.cut([(x, u, b) for x, u in rows], 'jaw') for b, rows in c.jaw]
    jc = [c.MOUTH, c.LIP, c.BELLY, c.BELLY_D]
    for a, b in zip(J, J[1:]): s.between(a, b, jc)
    s.fan(J[0], c.chin, lambda i: [c.MOUTH, c.LIP, c.BELLY, c.BELLY_D][min((i - 1) % 8, 7 - (i - 1) % 8)])
    s.fan(J[-1], c.hinge, c.BELLY_D)

    def fang(base, tip, r, label, part='tooth'):
        s.part(part, label)
        a = s.ring(base, r, r, 3, axis=tuple(np.array(tip, float) - base), label=label); s.fan(a, tip, c.TOOTH); s.cap(a, c.TOOTH)

    if old:
        for q in (1, -1):
            for base, tip, r in (((q * 9, 49, -52), (q * 11, 65, -55), 4.8), ((q * 23, 49, -46), (q * 28, 73, -47), 6.4), ((q * 33, 45, -33), (q * 37, 59, -32), 4.6)):
                fang(np.array(base, float), tip, r, 'jaw')
    else:
        for q in (1, -1):
            for base, tip, r in (((q * 8, 37, -53), (q * 9, 47, -56), 3.4), ((q * 17, 38, -42), (q * 19, 49, -43), 3.8)):
                fang(np.array(base, float), tip, r, 'jaw')
            fang(np.array((q * 11, 43, -47), float), (q * 12, 33, -50), 3.2, 'body')

    # -------------------------------------------------------------- the two side fins it walks on: arm, forearm, a webbed hand
    k = c.arm
    for q, n in ((1, 'L'), (-1, 'R')):
        s.part('arm', f'arm{n}')
        o = s.opening(q, [S[2], S[3]], 4)
        path = [((q * (49 if old else 37), 28 if old else 30, -9), 6.0 * k, 7 * k), ((q * (59 if old else 46), 29 if old else 31, -6), 6 * k, 7 * k), ((q * (60 if old else 48), 39, 0), 5.4 * k, 6.2 * k), ((q * 48, 23, -5), 4.2 * k, 4.6 * k), ((q * 49, 9, -11), 5.6 * k, 5.6 * k)]
        rings = s.limb(path, lambda i, kk: c.HIDE_L if kk == 0 else c.HIDE if i < 1 else c.HIDE_D if kk in (2, 3) else c.HIDE, ridge=(q * 1, .2, 0), sides=[6, 6, 6, 4, 5],
               labels=[f'arm{n}', f'arm{n}', f'fore{n}', f'fore{n}', f'fin{n}'], start=o, stagger=False, end=None)
        if old: tips = [(40, -10), (25, -34), (35, -30), (40, -49), (49, -35), (62, -48), (63, -30), (82, -25), (69, -17), (76, 1), (60, -2), (45, 1)]
        else: tips = [(39, -11), (32, -31), (41, -27), (46, -41), (54, -28), (67, -34), (63, -20), (73, -10), (59, -5), (47, -2)]
        s.part('fin', f'fin{n}')
        hem = [s.v(q * x, 3.5 if i % 2 else 2.0, b, label=f'fin{n}') for i, (x, b) in enumerate(tips)]
        s.bridge(rings[-1], hem, lambda i: c.WEB if (i // 2) % 2 == 0 else c.WEB_D)
        s.fan(hem, (q * 50, 0.6, -15), c.RAY)

    # -------------------------------------------------------------- dorsal fin (and, on the old one, the lure), grown out of the top of the skull
    def fin(root, tips, label, cols, t_=1.7):
        """A thin fin out of an opening: tips = (up, back) along its free edge, front to back."""
        a = [s.v(t_, u, b, label=label(b)) for u, b in tips]; z = [s.v(-t_, u, b, label=label(b)) for u, b in tips]
        s.part('crest', 'crest'); s.bridge(root, a + z[::-1], cols)
        for k in range(len(tips) - 1): s.quad(a[k], a[k + 1], z[k + 1], z[k], c.RAY)

    if old:
        # a low ragged sail
        fin([S[2][0], S[2][1], S[3][1], S[4][1], S[4][0], S[4][-1], S[3][-1], S[2][-1]], [(108, -11), (97, -5), (114, 3), (95, 7), (101, 17)], lambda b: 'crest', lambda i: c.WEB if (i // 2) % 2 else c.WEB_D)
        s.part('lure', 'body')
        base = s.hole(s.P[S[1][0]], 6)
        s.part('lure', 'lure1')
        a = s.ring((0, 96, -30), 4.2, 4.2, 4, axis=(0, 1, .2), turn=45, label='lure1'); b = s.ring((0, 110, -26), 3.0, 3.0, 4, axis=(0, 1, -.3), turn=45, label='lure1')
        d = s.ring((0, 122, -39), 2.6, 2.6, 4, axis=(0, .4, -1), turn=45, label='lure2'); e = s.ring((0, 118, -54), 2.2, 2.2, 4, axis=(0, -.6, -1), turn=45, label='lure2')
        s.bridge(base, a, c.HIDE); s.tube([a, b, d, e], [c.HIDE, c.HIDE, c.HIDE_D], close=None)
        s.part('bulb', 'lure2'); s.glow('bulb', 0)                     # the light goes out when it dies
        G1, G2, G3 = h(13, 5, 92), h(15, 5, 76), h(15, 5, 76)
        m = s.ring((0, 108, -57), 9.5, 9.5, 6, label='lure2')
        u_ = s.ring((0, 115, -55), 5, 5, 6, label='lure2'); l_ = s.ring((0, 101, -59), 5.5, 5.5, 6, label='lure2')
        s.bridge(e, u_, G3); s.between(u_, m, [G2, G2, G1], both=False); s.between(m, l_, [G1, G1, G2], both=False); s.fan(l_, (0, 95, -60), G2)
        s.glow('body', 0)
    else:
        # five points and the skin between them; the front ones ride on the lure joints and flick on their own
        fin([S[1][0], S[1][1], S[2][1], S[3][1], S[4][1], S[4][0], S[4][-1], S[3][-1], S[2][-1], S[1][-1]],
            [(99, -28), (89, -20), (100, -10), (88, -3), (94, 7), (83, 10), (86, 18)], lambda b: 'lure1' if b < -8 else 'crest', lambda i: c.WEB if (i // 4) % 2 == 0 else c.WEB_D)

    # -------------------------------------------------------------- backbone: one tube, knob and waist, ribs drawn out of the knobs
    w = c.spine
    # short knobs (a rib pair grows from each) and long bare waists between them: the air is what says "bone"
    path = [((0, 50, zc - 2), 5.0, 'spine1'), ((0, 49, 22), 6.6, 'spine1'), ((0, 47, 27), 3.4, 'spine1'), ((0, 44, 35), 3.0, 'spine2'),
            ((0, 42, 40), 6.0, 'spine2'), ((0, 38, 45), 3.0, 'spine2'), ((0, 32, 54), 2.7, 'spine3'), ((0, 29, 59), 5.2, 'spine3'),
            ((0, 25, 64), 2.6, 'spine3'), ((0, 18, 76), 2.4, 'tail'), ((0, 14, 85), 4.4, 'tail')]
    s.part('spine', 'spine1')
    rings = []
    for i, (p, r, lab) in enumerate(path):
        d = np.array(path[min(i + 1, len(path) - 1)][0], float) - np.array(path[max(i - 1, 0)][0], float)
        rings.append(s.ring(p, r * w * 1.12, r * w * 1.34, 6, axis=tuple(d), turn=90, label=lab))
    # ribs and a top spine are drawn out of openings at the knobs, so backbone and ribs are one skin
    ribs = {1: (31, 22), 4: (24, 15), 7: (15, 0)}
    for i, (a, b_) in enumerate(zip(rings, rings[1:])):
        col = c.BONE_D if i % 2 else c.BONE
        mid = [np.mean([s.P[a[k]], s.P[a[(k + 1) % 6]], s.P[b_[k]], s.P[b_[(k + 1) % 6]]], 0) for k in range(6)]
        cx = np.mean(mid, 0)
        opened = {}
        if i in ribs:
            ln, up_ = ribs[i]
            for q in (1, -1):                    # the lower strip on each side
                k = min(range(6), key=lambda k: -q * (mid[k][0] - cx[0]) + .9 * (mid[k][1] - cx[1]))
                opened[k] = ('rib', q, ln)
            if up_: opened[max(range(6), key=lambda k: mid[k][1])] = ('top', 0, up_)
        for k in range(6):
            j = (k + 1) % 6
            if k not in opened: s.part('spine', path[i][2]); s.quad(a[k], a[j], b_[j], b_[k], col, k % 2); continue
            kind, q, ln = opened[k]
            lab = path[i][2]; s.part('rib', lab)
            loop = [a[k], a[j], b_[j], b_[k]]
            (x, u, b), r = path[i][0], path[i][1]
            if kind == 'rib':
                ln = ln * (1.2 if old else 1)
                elb = s.ring((q * (r * w + ln * .52), u - ln * .32, b + ln * .32 + 2), 2.0 * w, 2.0 * w, 3, axis=(q * .6, -1, .3), label=lab)
                s.bridge(loop, elb, c.BONE)
                s.fan(elb, (q * (r * w + ln * .56), max(2, u - ln * 1.04), b + ln * .7), c.BONE_D)
            else:
                ln = ln * (1.3 if old else 1)
                nb = s.ring((0, u + r * w + ln * .32, b + ln * .3 + 2), 2.0 * w, 2.0 * w, 3, axis=(0, 1, .7), label=lab)
                s.bridge(loop, nb, c.BONE); s.fan(nb, (0, u + r * w + ln * .84, b + ln * 1.0), c.BONE)
    s.part('cut', 'body'); s.bridge(meat, rings[0], c.MEAT)
    # -------------------------------------------------------------- the tail fin, still whole, grown out of the end of the backbone
    tips = [(52, 108), (30, 104), (35, 118), (19, 102), (13, 111), (9, 101), (2, 118)] if old else [(45, 106), (26, 100), (15, 96), (7, 100), (2, 109)]
    a_ = [s.v(1.7, u, b, label='tail') for u, b in tips]; z = [s.v(-1.7, u, b, label='tail') for u, b in tips]
    s.part('tailfin', 'tail'); s.bridge(rings[-1], a_ + z[::-1], lambda i: c.WEB if (i // 2) % 2 else c.WEB_D)
    for k in range(len(tips) - 1): s.quad(a_[k], a_[k + 1], z[k + 1], z[k], c.RAY)

    if old:
        # barnacles on the near brow, and a hook from one that tried
        for (x, u, b), r, up_ in (((17, 88, -20), 9, 8), ((27, 82, -7), 6.5, 6)):
            s.part('barnacle', 'body')
            ax = np.array((x * .5, 30, b * .1)); ax /= np.linalg.norm(ax)
            a = s.ring((x, u - 2, b), r, r, 5, axis=tuple(ax), label='body'); d = s.ring(tuple(np.array((x, u - 2, b)) + ax * up_), r * .55, r * .55, 5, axis=tuple(ax), label='body')
            s.between(a, d, c.TOOTH, both=False); s.fan(d, tuple(np.array((x, u - 2, b)) + ax * (up_ - 3)), c.HIDE_D); s.cap(a, c.HIDE_D)
    if not old: s.grain('head', along=(0, -.35, 1), share=.16, step=4, seed=4, only={c.HIDE})
    else: s.grain('head', along=(0, -.35, 1), share=.2, step=4, seed=9, only={c.HIDE})
    return s
