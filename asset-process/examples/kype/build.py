"""The Kype: a spawned-out salmon that would not die. It hauls itself up a cold river gorge on two long arms grown out of its
breast fins, its tail dragging behind, and bites with hooked jaws. Three tiles, own skeleton. `python osrs.py build .`
Numbers are in the sketch's units; everything is scaled by K at the end."""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from osrskit.colour import hsl as h

K = 0.84
RED, RED2, RED3 = h(1, 6, 41), h(0, 6, 32), h(2, 5, 50)
GRN, GRN2, GRN3 = h(13, 3, 31), h(13, 3, 25), h(12, 3, 39)
PALE, PALE2 = h(7, 2, 63), h(7, 2, 52)
GILL, MOUTH = h(0, 6, 19), h(1, 5, 13)
CHEEK = h(12, 3, 45)
PINK = h(2, 4, 56)
TOOTH, TOOTH2 = h(8, 2, 80), h(8, 3, 64)
EYE, PUPIL = h(8, 7, 66), h(0, 0, 6)
FIN, FIN2 = h(12, 3, 23), h(1, 5, 29)
FINL = h(12, 3, 31)

s = Skin()
s.glow('body', 0)                                    # every face carries one face label, so the whole beast can fade as it dies

# ---------------------------------------------------------------- the head's own frame: u up, b back (head is -b), pitched nose down
AT, BACK0, HK, PITCH = 204, -66, 1.1, 22.
C_, S_ = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))


def W(x, u, b):
    if b < -55:
        b = -55 + (b + 55) * .84
    f = -b
    return (x * HK * 1.13, AT + (u * C_ - f * S_) * HK, BACK0 - (f * C_ + u * S_) * HK)      # broad: a salmon's own width reads as a lizard's snout


def WD(u, b):                                        # a direction of the head frame, in the world
    f = -b
    return (0, u * C_ - f * S_, -(f * C_ + u * S_))


def hsec(b, half, label):
    return s.cut([W(x, u, b) for x, u in half], label)


# ---------------------------------------------------------------- one skin: snout -> gills -> hump -> tail
s.part('head', 'head')
def arc(half, bs, label):
    """a section whose points do not stand in one plane: each has its own b (the rounded rear edge of the gill cover)"""
    return s.cut([W(x, u, b) for (x, u), b in zip(half, bs)], label)


H_h = hsec(-138, [(0, 6), (8, 4), (13, -3), (13, -12), (9, -22), (4, -27), (0, -25)], 'head')
H_g = hsec(-124, [(0, 21), (10, 19), (17, 11), (17, 0), (13, -12), (7, -14), (0, -9)], 'head')
H_f = hsec(-101, [(0, 34), (15, 32), (26, 21), (24, 1), (20, -9), (10, -10), (0, -2)], 'head')
H_e = hsec(-81,  [(0, 42), (19, 40), (32, 32), (32, 3), (26, -13), (14, -14), (0, -4)], 'head')
H_d = hsec(-52,  [(0, 54), (30, 52), (53, 40), (54, 1), (41, -18), (23, -19), (0, -10)], 'head')
H_c = arc([(0, 56), (27, 54), (48, 38), (51, 2), (44, -26), (26, -35), (0, -31)], [-32, -31, -28, -26, -27, -31, -34], 'head')
H_cv = arc([(0, 60), (29, 57), (52, 38), (62, 2), (51, -32), (30, -45), (0, -48)], [-20, -16, -6, 6, 2, -10, -22], 'head')
H_ed = arc([(0, 61), (29, 58), (52, 39), (62, 1), (52, -31), (30, -46), (0, -50)], [-12, -7, 4, 17, 13, -1, -14], 'head')
H_sl = arc([(0, 58), (25, 54), (41, 36), (45, 3), (40, -27), (25, -43), (0, -51)], [-9, -4, 6, 18, 14, 1, -11], 'neck')
H_a = arc([(0, 61), (26, 57), (45, 38), (50, 3), (44, -30), (28, -49), (0, -60)], [4, 8, 16, 24, 21, 11, 2], 'neck')

TIP = s.v(*W(0, -40, -134), label='head')
s.fan(H_h[::-1], TIP, GRN2)
snout = [GRN2, GRN2, GRN, GRN3, PALE, MOUTH]
face = [GRN2, GRN2, GRN, GRN3, PALE, MOUTH]
s.between(H_h, H_g, snout)
s.between(H_g, H_f, snout)
s.between(H_f, H_e, face)
s.between(H_e, H_d, face, skip=(2,))
s.between(H_d, H_c, face)
s.between(H_c, H_cv, [GRN2, GRN3, CHEEK, CHEEK, RED3, PALE2])          # the gill cover: a lighter plate
s.between(H_cv, H_ed, [GRN2, GRN2, PALE, PALE, PINK, PALE2])      # with a pale rim round its free edge
s.between(H_ed, H_sl, [RED2, RED2, GILL, GILL, GILL, GILL])           # its edge, with the red gill behind it
s.between(H_sl, H_a, [RED2, RED2, RED2, RED, RED, PALE])

# the eye: two faces set into the head under the brow
for q in (1, -1):
    s.part('eye', 'head')
    o = s.opening(q, [H_d, H_e], 2)
    ring = [math.tau * i / 6 for i in range(6)]
    br = s.pts([W(q * (45 + 5 * C_i), 21 + 17 * math.sin(t), -66 + 16 * math.cos(t)) for t in ring for C_i in [math.cos(t)]])
    s.bridge(o, br, GRN2)
    pi = [s.v(*W(q * (51.5 + 3 * math.cos(t)), 21 + 9 * math.sin(t), -66 + 8.5 * math.cos(t)), label='head', new=True) for t in ring]
    for i in range(6):
        s.tri(br[i - 1], br[i], pi[i], EYE)
        s.tri(br[i - 1], pi[i], pi[i - 1], EYE)
    for i in range(1, 5):
        s.tri(pi[0], pi[i], pi[i + 1], PUPIL)

for q in (1, -1):
    s.part('nostril', 'head')
    s.decal([W(q * 7, 27, -106), W(q * 13, 23, -112), W(q * 6, 25, -118)], MOUTH, WD(1, .25), lift=2.5)

s.part('body', 'chest')


def sec(top, tb, bot, bb, w, label):
    """a tilted section of the trunk: top (up, back), bottom (up, back), half width"""
    F = [1, .95, .80, .52, .25, .08, 0]
    WW = [0, .36, .76, 1, .89, .56, 0]
    return s.cut([(w * a, bot + f * (top - bot), bb + f * (tb - bb)) for f, a in zip(F, WW)], label)


T0 = sec(302, -48, 112, -4, 70, 'chest')
T1 = sec(312, -8, 98, 28, 76, 'chest')
T2 = sec(268, 52, 72, 72, 63, 'loin')
T3 = sec(184, 112, 36, 124, 43, 'hips')
T4 = sec(102, 176, 8, 180, 28, 'tail1')
T5 = sec(56, 230, 6, 234, 17, 'tail2')
T6 = sec(46, 268, 14, 268, 10, 'tail3')

hide = [RED2, RED2, RED, RED, PINK, PALE]
s.between(H_a, T0, hide)
s.between(T0, T1, hide, skip=(2, 3))
s.between(T1, T2, hide, skip=(2, 3))
s.between(T2, T3, hide)
s.between(T3, T4, hide)
s.between(T4, T5, [RED2, RED2, RED2, RED, RED, PALE2])
s.between(T5, T6, [FIN, FIN, RED2, RED2, RED2, PALE2])
s.cap(T6, FIN)

# ---------------------------------------------------------------- the lower jaw: its own piece, hooked up at the chin
s.part('jaw', 'jaw')


def jsec(b, ut, ub, w):
    m = (ut + ub) / 2
    return s.cut([W(x, u, b) for x, u in [(0, ut - 4), (w * .74, ut + 2), (w, m + 1), (w * .62, ub), (0, ub - 5)]], 'jaw')


J0 = jsec(-4, -36, -57, 36)
J1 = jsec(-48, -42, -68, 29)
J2 = jsec(-92, -44, -66, 26)
J3 = jsec(-129, -40, -60, 21)
J4 = jsec(-154, -18, -38, 14)
jc = [MOUTH, PALE2, PALE, PALE]
for a, b in zip((J0, J1, J2, J3), (J1, J2, J3, J4)):
    s.between(a, b, jc)
s.cap(J0, PALE2)
J5 = jsec(-159, 10, -12, 10)
s.between(J4, J5, jc)
s.fan(J5, s.v(*W(0, 30, -149), label='jaw'), PALE)

# teeth: unequal, two great fangs a jaw
for q in (1, -1):
    s.part('teethU', 'head')
    s.teeth([W(q * 28, -14, -55), W(q * 16, -10, -100), W(q * 7, -16, -132)], WD(-1, .05), [17, 31, 16], TOOTH, tip=TOOTH2, wide=.22, sink=6, spread=1.)
    s.part('teethL', 'jaw')
    s.teeth([W(q * 27, -39, -48), W(q * 22, -43, -92), W(q * 17, -40, -130)], WD(1, .04), [16, 22, 33], TOOTH, tip=TOOTH2, wide=.24, sink=6)

# ---------------------------------------------------------------- the arms
SIDES = [8, 7, 6, 5, 6, 6, 4, 4, 5, 4]                      # many corners at the shoulder, four at the wrist


def armpath(q):
    # (x, up, back, half width, half depth): only where the form changes. Two rings close together at elbow and wrist,
    # a swelling below the elbow that ends in a ledge, a pinch before the hand
    pts = [((82, 190, 8), 27, 45), ((124, 196, 20), 33, 39), ((150, 182, 36), 19, 22), ((159, 171, 45), 18, 20),
           ((165, 156, 51), 24, 29), ((158, 126, 26), 33, 38, 12), ((148, 68, -40), 13, 14), ((144, 48, -64), 17, 18),
           ((143, 28, -79), 21, 15), ((143, 15, -93), 23, 11)]
    return [((q * p[0][0], p[0][1], p[0][2]), *p[1:]) for p in pts]


def armcol(seg, k):
    n = SIDES[max(0, min(len(SIDES) - 1, seg - 1))]
    side = math.cos(math.tau * k / n)
    if seg <= 1:                                        # the shoulder is the salmon's flank; the limb beyond its ledge is olive
        return RED if side > -.2 else RED2
    if seg >= 8:
        return GRN3
    if seg == 2 and k % 2:
        return RED if side > -.2 else RED2
    return GRN3 if side > -.15 else GRN if side > -.7 else GRN2


for q, n in ((1, 'L'), (-1, 'R')):
    s.part('arm' + n, 'arm' + n)
    o = s.opening(q, [T0, T1, T2], 2, 2)
    s.limb(armpath(q), armcol, ridge=(q, .25, .35), sides=SIDES, stagger=False, start=o, crest=.2, hollow=.08,
           labels=['shld' + n, 'arm' + n, 'arm' + n, 'arm' + n, 'fore' + n, 'fore' + n, 'fore' + n, 'hand' + n, 'hand' + n, 'hand' + n])
    # three fingers forward and a thumb inward, each ending in a pale claw
    s.part('finger', 'hand' + n)
    for root, mid, end, r in ((((151, 18, -89), (162, 14, -112), (174, 2, -134), 11)),
                              (((142, 18, -92), (141, 15, -120), (141, 2, -147), 11.5)),
                              (((132, 18, -91), (121, 13, -111), (110, 2, -132), 10.5)),
                              (((128, 21, -78), (111, 14, -83), (92, 2, -97), 10))):
        P = [((q * root[0], root[1], root[2]), r, r), ((q * mid[0], mid[1] + 1, mid[2]), r * .74, r * .74), ((q * end[0], end[1], end[2]), 1.4, 1.4)]
        s.limb(P, lambda seg, k: TOOTH2 if seg >= 1 else GRN2, sides=4, stagger=False, ridge=(0, 1, 0), crest=0, hollow=0, end='cap',
               labels=['hand' + n] * 3)


# ---------------------------------------------------------------- fins: thin fans, a hub on each face and one rim
def fan_fin(part, label, hubs, rim, cols, labels=None):
    s.part(part, label)
    a, b = s.v(*hubs[0], new=True), s.v(*hubs[1], new=True)
    R = [s.v(*p, new=True, label=(labels[i] if labels else None)) for i, p in enumerate(rim)]
    n = len(R)
    for i in range(n):
        j = (i + 1) % n
        s.tri(a, R[i], R[j], cols[i % len(cols)])
        s.tri(b, R[j], R[i], cols[i % len(cols)])


fan_fin('dorsal', 'dorsal', [(9, 288, 26), (-9, 288, 26)],
        [(0, 300, -42), (0, 390, -8), (0, 368, 18), (0, 376, 50), (0, 350, 74), (0, 332, 120), (0, 236, 82)],
        [FIN, FINL, FIN, FINL, FIN, FIN2, FIN2])                       # the rays: every other panel a shade up
fan_fin('tailfin', 'tail3', [(8, 36, 284), (-8, 36, 284)],
        [(0, 46, 250), (0, 96, 298), (0, 160, 348), (0, 98, 326), (0, 56, 316), (0, 26, 342), (0, 4, 340), (0, 10, 292), (0, 15, 250)],
        [FIN2, FIN, FINL, FIN, FINL, FIN, FINL, FIN2, FIN2])
# ---------------------------------------------------------------- skeleton
R = Rig('kype')
R.joint('hips', None, (0, 80, 130))
R.joint('loin', 'hips', (0, 125, 92))
R.joint('chest', 'loin', (0, 175, 44))
R.joint('neck', 'chest', (0, 200, -30))
R.joint('head', 'neck', (0, 206, -58))
R.joint('jaw', 'head', W(0, -34, -2))
R.joint('gillL', 'head', W(46, 6, -30))
R.joint('gillR', 'head', W(-46, 6, -30))
R.joint('dorsal', 'chest', (0, 280, 20))
R.joint('tail1', 'hips', (0, 58, 160))
R.joint('tail2', 'tail1', (0, 34, 212))
R.joint('tail3', 'tail2', (0, 30, 252))
for q, n in ((1, 'L'), (-1, 'R')):
    R.joint('shld' + n, 'chest', (q * 80, 190, 8))
    R.joint('arm' + n, 'chest', (q * 80, 190, 8))
    R.joint('fore' + n, 'arm' + n, (q * 160, 166, 46))
    R.joint('hand' + n, 'fore' + n, (q * 143, 30, -78))

# the rear edge of each gill cover moves with its own joint, so the covers can flare
for q, n in ((1, 'L'), (-1, 'R')):
    ids = [c_[i] if q > 0 else c_[12 - i] for c_ in (H_ed, H_cv) for i in (2, 3, 4)]
    s.relabel(ids, 'gill' + n)

s.graft('finger', 'dorsal')      # (grafting the tail fin left a slit in the tail root: it only stands in it)

# a spawner's black spots along the back and tail root: few, big, mirrored
def spot(a, b, c, d, t, w, col):
    """a dark diamond let INTO the hide's quad a-b-c-d (welded, not laid on): the quad is opened and closed again round it"""
    old = [i for i, f in enumerate(s.F) if set(f) <= {a, b, c, d}]
    assert len(old) == 2, old
    hide_ = s.C[old[0]]
    s._drop(old)
    P = [np.array(s.P[i], float) for i in (a, b, c, d)]
    mid = lambda u, v: (P[0] * (1 - u) + P[1] * u) * (1 - v) + (P[3] * (1 - u) + P[2] * u) * v
    at = [(t[0], t[1] - w * 1.3), (t[0] + w, t[1]), (t[0], t[1] + w * 1.3), (t[0] - w, t[1])]
    I = [s.v(*mid(u, v), label=s.L[min((a, b, c, d), key=lambda i: math.dist(s.P[i], mid(u, v)))], new=True) for u, v in at]
    C4 = (a, b, c, d)
    for k in range(4):
        x, y = C4[k], C4[(k + 1) % 4]
        s.tri(x, y, I[k], hide_)
        s.tri(y, I[(k + 1) % 4], I[k], hide_)
    s.tri(I[0], I[1], I[2], col)
    s.tri(I[0], I[2], I[3], col)


s.part('body', 'chest')
SPOT = h(1, 4, 14)
for (A, B, k, t, w, lab) in ((T1, T2, 1, (.55, .45), .25, 'loin'), (T2, T3, 0, (.6, .35), .3, 'hips'), (T2, T3, 2, (.35, .65), .22, 'hips'),
                            (T3, T4, 1, (.55, .5), .31, 'tail1'), (T4, T5, 0, (.55, .5), .27, 'tail2'), (T4, T5, 2, (.4, .5), .2, 'tail2')):
    for q in (1, -1):
        at = lambda c, i: c[i if q > 0 else (12 - i) % 12]
        s.part('body', lab)
        spot(at(A, k), at(A, k + 1), at(B, k + 1), at(B, k), t, w, SPOT)

# everything to size
s.P = [tuple(int(round(c * K)) for c in p) for p in s.P]
s._at = {}
for j in R.J.values():
    j['pivot'] = tuple(round(c * K, 1) for c in j['pivot'])

print('knit', s.knit(('body', 'armL', 'armR'), 1.5))
s.grain(('body',), along=(0, -.5, 1), share=.16, step=4, run=3, seed=4, only=(RED, RED2, RED3))

R.pins(s)
m = s.finish(R.numbers())
m.even(8, hold=[(1, 4, 14), (12, 3, 45), (12, 3, 31)])          # chosen by eye, 22 December: before-after.png
m.save('model.bin')

FEET = {n: (q * 143 * K, 0, -92 * K) for q, n in ((1, 'L'), (-1, 'R'))}
import clips
clips.make(R, s, FEET, K)
R.write('clips')
