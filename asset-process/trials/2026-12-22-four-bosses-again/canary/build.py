"""The Last Canary: he has caged himself. His flight feathers are the bars, his wings the hoop they hang from, and what sits in the cage is his own throat, swollen with a breath
he has held since the mine went silent. Five tiles, own skeleton. Build: python <kit>/osrs.py build .   Author space (x, up, back); he looks to negative back; +x is his own left."""
import math, os
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rigdef
from rigdef import at, root, QA, HOLD, ARM, CB
V3 = lambda *a: np.array(a, float)
Y, YL, YD, YX = h(8,7,46), h(9,7,56), h(7,7,34), h(5,5,16)              # plumage
AM, AD = h(6,7,29), h(5,6,20); C1, C2, C3 = h(7,7,41), h(6,7,32), h(5,6,23)                                              # the long coverts: amber
QM, QN = h(5,3,12), h(5,3,10); Q, QL, QD = h(5,2,9), h(5,2,14), h(5,2,6)                               # the bars
SA, SL, SD, SX = h(3,6,35), h(4,6,42), h(2,6,27), h(2,6,23)                             # the throat
MK, BI, BD = h(5,4,13), h(6,3,58), h(6,3,45)                              # mask, bill
EY, EL = h(31,4,40), h(31,4,58); LE, LD, CLW = h(5,3,38), h(5,3,29), h(5,2,12); MO = h(0,6,22)
IN, INL, SG = h(1,7,40), h(6,7,64), h(6,7,58)                            # what nobody sees until he sings: the inside of the wings, the lit throat
R = rigdef.rig(); s = Skin(); s.glow('body', 0)
def loop(c, A, B, n, p=2., turn=0., f=None, label=None):
    c, A, B = (np.array(x, float) for x in (c, A, B)); out = []
    for k in range(n):
        t = math.tau * (k + turn) / n; x, y = math.cos(t), math.sin(t); r = (abs(x) ** p + abs(y) ** p) ** (-1 / p); out.append(s.v(*(c + A * x * r + B * y * r + (V3(*f(x, y)) if f else 0)), label=label))
    return out
def flat(u, b, rx, rz, tilt=0., n=12, f=None, label=None): t = math.radians(tilt); return loop((0, u, b), (rx, 0, 0), (0, rz * math.sin(t), rz * math.cos(t)), n, 2.1, .5, f, label)

def feather(root, tip, look, w, c1, c2, under, sag=8., th=6., tilt=4., blunt=.34, label=None, back=True):
    """one covert: narrow where it is rooted, broad in the middle, a blunt end, a rib down its middle; c1 its upper half, c2 the lower. tilt lifts one edge, so that each lies over the next like a shingle"""
    a, b, o = V3(*root), V3(*tip), V3(*look); d = b - a; o = o - d * (o @ d) / (d @ d); o /= np.linalg.norm(o); q = np.cross(d / np.linalg.norm(d), o); Rf = []
    for u, k in ((0, .84), (.42, 1.), (.80, .90), (1., blunt)): c = a + d * u + o * sag * math.sin(math.pi * u * .9); Rf.append([s.v(*(c + q * w * k + o * tilt), label=label, new=True), s.v(*(c + o * th * (1 - .6 * u) + (d / np.linalg.norm(d) * w * .34 if u == 1. else 0)), label=label, new=True), s.v(*(c - q * w * k - o * tilt), label=label, new=True)])
    up_ = s.__dict__.setdefault('_up', set())
    def put(t_, c, s_):
        p = [np.array(s.P[i], float) for i in t_]; g_ = np.cross(p[1] - p[0], p[2] - p[0]) @ o * s_; up_.add(len(s.F)); s.tri(*(t_ if g_ > 0 else (t_[0], t_[2], t_[1])), c)
    for x, y in zip(Rf, Rf[1:]):
        for k, c in ((0, c1), (1, c2)): put((x[k], x[k+1], y[k+1]), c, 1); put((x[k], y[k+1], y[k]), c, 1)
        if back: put((x[0], x[2], y[2]), under, -1); put((x[0], y[2], y[0]), under, -1)
# ---- the bird behind it all: rump low, back steep, shoulders high
s.part('body', 'hip'); B = [flat(196, 104, 48, 44), flat(232, 98, 98, 88, 8), flat(300, 82, 128, 112, 10)]
s.part('body', 'chest'); B += [flat(372, 58, 146, 112, 12), flat(440, 34, 156, 104, 14), flat(500, 8, 136, 88, 14)]
s.part('body', 'neck'); B += [flat(540, -26, 74, 68, 10), flat(572, -50, 66, 64, 6)]
C = [YX, AD, AM, YD, Y, Y, Y]
for i, (a, b) in enumerate(zip(B, B[1:])): s.between(a, b, (lambda k, i=i: (AD if i < 3 else YD) if 0 < k < 5 and i < 5 and k in (1, 4) else C[i]), both=False)
s.fan(B[0], (0, 178, 108), YX)

# ---- the throat: a great bare bag in pleats, tied off under the chin; the ragged yellow of the breast lies over its upper edge
def sac(k_, cols, lift=0):
    """a pear: it hangs from under the bill, narrow in the throat, full and heavy low down"""
    L = []
    for u, z, rx, rz in ((592, -112, 34, 30), (548, -114, 60, 52), (498, -116, 98, 90), (446, -110, 104, 92), (408, -102, 118, 106), (338, -98, 140, 132), (268, -86, 124, 114), (222, -76, 78, 72)): g_ = 9 if 480 < u < 560 else 5 if 400 < u < 480 else 0; L.append(loop((0, u - (lift if u < 300 else 0), z), (rx + lift, 0, 0), (0, 0, rz + lift), 14, 2., .5, lambda x, y, g_=g_: V3(x, 0, y) * g_ * (1, -1.4, .7, -.9)[int(((math.degrees(math.atan2(y, x)) % 360) / 25.71)) % 4]))
    def c_(i):                                         # k 9, 10: straight ahead; 3, 4: behind
        def f(k):
            side = min(abs(k - 9.5), 14 - abs(k - 9.5)); return cols[3] if side > 3.6 and i <= 3 and len(cols) > 3 else cols[1] if i <= 2 or side > 4 or (i == 1 and side > 1) or (i == 5 and side > 2) else cols[2] if side < (1.6 if i in (2, 4) else 2.6 if i == 3 else .6) else cols[0]
        return f
    for i, (a, b) in enumerate(zip(L, L[1:])): s.between(a, b, c_(i), both=False)
    s.fan(L[-1], (0, 206 - lift, -78), cols[1])
    if not lift: s.fan(L[0], (0, 604, -108), cols[1])
s.part('sac', 'sac'); sac(1, (SA, SD, SA, YD))
SHAPE = [(592, -112, 34, 30), (548, -114, 60, 52), (498, -116, 98, 90), (446, -110, 104, 92), (408, -102, 118, 106), (338, -98, 140, 132), (268, -86, 124, 114), (222, -76, 78, 72)]
def on(u, a, k=.965):
    z, rx, rz = (float(np.interp(-u, [-q[0] for q in SHAPE], [q[i] for q in SHAPE])) for i in (1, 2, 3)); b = math.radians(a); return (math.sin(b) * rx * k, u, z - math.cos(b) * rz * k)
# rows of feathers on it, no two alike in width or length; each row lies over the root of the next
TUFT = ((-84, 516, 92, 40), (-36, 498, 96, 42), (16, 506, 90, 40), (66, 494, 98, 42), (112, 512, 88, 38), (-112, 420, 118, 46), (-60, 404, 124, 50), (-8, 414, 116, 47), (46, 398, 128, 50), (98, 416, 116, 46), (-86, 302, 128, 48), (-34, 292, 132, 50), (22, 300, 124, 48), (76, 290, 130, 48))
def tufts(c, k=0., back=False):
    for i, (a, u, l, w) in enumerate(TUFT):
        p, m = V3(*on(u, a, .95)), V3(*on(max(212, u - l), a + (6, -5, 3, -7)[i % 4], 1.)); o = V3(math.sin(math.radians(a)), .15, -math.cos(math.radians(a))); m[1] = u - l; feather(p + o * k, m + o * (19 + k), o, w, c(u), c(u), SX, sag=7, th=9, tilt=2, blunt=.12, label='sac', back=back)
s.part('breast', 'sac'); tufts(lambda u: SD if u > 480 else SA)
# the feathers of the breast part round it, a ragged edge down each side
s.part('bib', 'chest')
arc = [V3(math.sin(t) * 62, 566 - 4 * math.cos(t), -106 - math.cos(t) * 52) for t in np.radians(np.linspace(-112, 112, 7))]
s.hem([tuple(p) for p in arc], lambda p: (p[0] * .004, -1, -.42), [54, 84, 62, 98, 60, 80], lambda k: (Y, YL, Y, YL, Y, Y)[k], YX, notch=.5, out=7, thick=5, label='neck')
for q in (1, -1): s.hem([(q*66,566,-62), (q*104,512,-46), (q*132,446,-28), (q*140,372,-8), (q*126,300,14)], lambda p: (-p[0] * .0032, -.34, -1), [52, 72, 60, 78], lambda k: (YL, Y, Y, YD)[k], YX, notch=.5, out=8, thick=5)

# ---- the head: round, chin lifted, a black mask from bill to ear, a few raised feathers behind
s.part('head', 'head'); hp = math.radians(9); HC = V3(0, 640, -96); fw = V3(0, math.sin(hp), -math.cos(hp)); up = V3(0, math.cos(hp), math.sin(hp)); X = V3(1, 0, 0)
g = lambda z, y, rx, ry, n=12, p=2.1: loop(HC + fw * z + up * y, X * rx, up * ry, n, p, .5)
H = [g(-88, -10, 46, 44), g(-50, 2, 84, 74), g(4, 6, 92, 76), g(46, 0, 80, 62), g(74, -10, 50, 42)]
def hc(i):
    def f(k):              # k 0 starts at +x and goes up; the side strips are the mask
        side = k in (11, 0, 5, 6) if i == 3 else k in (0, 5) if i == 2 else False
        return MK if side else YL if k in (2, 3) and i in (1, 2, 3) else Y if k < 6 else YD
    return f
for i, (a, b) in enumerate(zip(H, H[1:])): s.between(a, b, hc(i), both=False)
s.fan(H[0], tuple(HC - fw * 102 - up * 10), Y)
s.bridge(B[-1], H[0], YD) if 0 else None
s.part('bill', 'head'); U = [g(78, 0, 50, 34, 8), g(120, -4, 34, 24, 8)]; s.bridge(H[-1], U[0], MK); s.between(U[0], U[1], lambda k: BI if k in (0, 1, 2, 3) else BD, both=False); s.fan(U[1], tuple(HC + fw * 186 - up * 26), lambda k: BI if k in (1, 2, 3, 4) else BD)
s.part('bill', 'jaw'); D_ = [g(58, -34, 46, 20, 8), g(104, -34, 32, 17, 8)]; s.between(D_[0], D_[1], lambda k: MO if k in (1, 2) else BD, both=False); s.fan(D_[1], tuple(HC + fw * 158 - up * 34), lambda k: MO if k in (2, 3) else BD); s.cap(D_[0], MO)
s.part('eye', 'head')
for q in (1, -1):
    e = HC + fw * 46 + up * 12 + X * q * 72; f = V3(q * .82, 0, 0) + fw * .57; f /= np.linalg.norm(f); a = np.cross(f, up); a *= -1 if a @ fw < 0 else 1
    s.decal([tuple(e + a * x + up * y) for x, y in ((-15, 8), (-1, 9), (13, 3), (18, -6), (3, -9), (-11, -5))], EY, tuple(f), lift=3); s.decal([tuple(e + a * x + up * y) for x, y in ((-1, 6), (4, 5), (5, -7), (0, -7))], MK, tuple(f), lift=4)
s.part('brow', 'head')
for q in (1, -1): s.limb([(tuple(HC + fw * 12 + up * 40 + X * q * 82), 9, 12), (tuple(HC + fw * 44 + up * 33 + X * q * 80), 15, 14), (tuple(HC + fw * 74 + up * 20 + X * q * 46), 8, 9)], lambda i, k: YL if k == 0 else Y, ridge=tuple(up), sides=5, stagger=False)
# a ruff: the feathers of the neck lie in points over the back
s.part('ruff', 'chest'); arc = [V3(math.sin(t) * 88, 528 - 10 * math.cos(t), -18 - math.cos(t) * 78) for t in np.radians(np.linspace(100, 260, 7))]
s.hem([tuple(p) for p in arc], lambda p: (p[0] * .006, -1, .62), [84, 60, 104, 66, 92, 74], lambda k: Y, YX, notch=.5, out=9, thick=5)
s.part('nape', 'head'); s.hem([tuple(HC + fw * z + up * y + X * x) for x, y, z in ((-88, -8, -8), (-74, 34, -30), (-34, 62, -44), (10, 66, -46), (48, 54, -42), (78, 26, -26), (88, -10, -8))], lambda p: (p[0] * .002, -.75, 1), [58, 78, 62, 86, 60, 72], lambda k: YL, YD, notch=.5, out=11, thick=5)
s.part('nape', 'neck')
for x0, y0, z0, x1, y1, z1, w, c in ((0, 58, -52, 0, -96, -128, 40, Y), (38, 44, -50, 60, -86, -112, 38, YD), (-38, 44, -50, -58, -92, -114, 38, YD), (66, 14, -34, 96, -84, -66, 34, Y), (-66, 14, -34, -98, -78, -68, 34, Y)):
    feather(tuple(HC + X * x0 + up * y0 + fw * z0), tuple(HC + X * x1 + V3(0, y1, -z1)), tuple(V3(x0 * .012, .35, 1)), w, c, c, YX, sag=12, th=8, tilt=2, blunt=.4, label='neck')
s.part('crest', 'head')
for x, z, l, w in ((0, -44, 78, 24), (34, -56, 60, 20), (-36, -58, 66, 20)): r = HC + X * x + fw * z + up * 66; s.lock(tuple(r), tuple(r + X * x * .7 - fw * l + up * l * .5), w, tuple(up - fw * .3), Y, YD, thick=8)

# ---- wings: an arm that hoops the body at the height of the shoulders; from it the bars hang to the floor
def bar(q, i, n):
    """a flight feather: thick shaft, one bend, a broad belly, a point on the floor. Outside dark with a lit half; root in the yellow of the arm"""
    a, l = QA[i]; p0 = V3(*root(q, i)); t = math.radians(a); d = V3(q * math.sin(t), 0, -math.cos(t)); bul = (56, 50, 46, 62, 84)[i]; w = (30, 40, 44, 38, 30)[i]; u0 = p0[1]
    lean = V3(q * math.cos(t), 0, math.sin(t)) * (-10, 8, 14, -6, 12)[i]; end = p0[1] * (1 - l * .955)
    P = [p0 - V3(0, 16, 0) - d * 20, p0 + d * bul * .72 + V3(0, -u0 * .30, 0) + lean * .4, p0 + d * bul + V3(0, -u0 * .50, 0) + lean, p0 + d * bul * .66 + V3(0, -u0 * .76, 0) + lean * 1.1]; tip = p0 + d * bul * .12 + lean * .8; tip[1] = 3 + max(0, end) * .55
    s.part('bar', f'q{i}{n}'); Rr = []; side = np.cross(V3(0, 1, 0), d)
    for p, ww, th in zip(P, ((60, 74, 74, 62, 46)[i], (62, 76, 76, 60, 44)[i], w * 1.12, w * .8), (13, 13, 12, 10)): Rr.append([s.v(*(p + side * ww)), s.v(*(p + d * th)), s.v(*(p - side * ww * .9)), s.v(*(p - d * th * .55))])
    for j, (x, y) in enumerate(zip(Rr, Rr[1:])): s.between(x, y, lambda k, j=j: (C3, C3, QM)[j], both=False)
    s.fan(Rr[-1], tuple(tip), lambda k: QD); s.cap(Rr[0], YX)
    s.glow('song'); inn = lambda p, th: p - d * (th * .55 + 3)
    for j in range(1, 3):
        A = [P[j] + side * (w * .9), inn(P[j], 13), P[j] - side * (w * .82)]; A = [x - d * 3 for x in A]; E = [P[j+1] + side * w * (.92 if j == 1 else .72), inn(P[j+1], 12), P[j+1] - side * w * (.82 if j == 1 else .66)]; E = [x - d * 3 for x in E]
        for x, y, z, v in ((A[0], A[1], E[1], E[0]), (A[1], A[2], E[2], E[1])): s.decal([tuple(x), tuple(y), tuple(z), tuple(v)], IN if j == 1 else INL, tuple(-d), lift=0)
    s.glow('body', 0)
for q, n in ((1, 'L'), (-1, 'R')):
    s.part('wing', 'w1'+n); pa = [V3(*at(q, *a)) for a in ARM]; Rg = []
    for a, r, u, th, hh, lb in ((168, 96, 498, 60, 66, 'w1'), (140, 156, 534, 38, 58, 'w1'), (112, 226, 556, 25, 46, 'w1'), (86, 262, 556, 21, 40, 'w2'), (62, 270, 530, 19, 35, 'w2'), (44, 262, 494, 14, 27, 'w3'), (31, 246, 458, 8, 16, 'w3')):
        t = math.radians(a); d = V3(q * math.sin(t), 0, -math.cos(t)); c = V3(*at(q, a, r, u)); Rg.append([s.v(*(c + d * x * th + V3(0, y * hh, 0)), label=lb+n) for x, y in ((0, 1.), (.75, .62), (1., -.1), (.7, -.8), (-.5, -.85), (-1., 0), (-.65, .7))])
    for x, y in zip(Rg, Rg[1:]): s.between(x, y, lambda k: (C1, C1, YD, AD, YX, YX, YD)[k], both=False)
    s.cap(Rg[0], Y); s.cap(Rg[-1], Y)
    # the small feathers over the roots of the bars: one ragged edge along the arm
    s.part('cover', 'w2'+n)
    def lay_(A, col):
        for a, r_, u, l, w, lean in A:
            p = V3(*at(q, a, r_ - 13, u)); o = V3(*at(q, a, 1, 0)) - V3(*at(q, a, 0, 0)); o[1] = 0; e = V3(*at(q, a + lean, r_ + 26, u - l)); c1, c2 = col; feather(p, e, o + V3(0, .25, 0), w, c1, c2, YX, sag=9, th=6, tilt=5 * q, blunt=.52, label=('w3' if a < 58 else 'w2' if a < 104 else 'w1') + n)
    j_ = lambda k: (2, -3, 4, -2, 1, -4, 3, 0)[k % 8]
    lay_([(a + j_(k), rr, u, l, w, ln) for k, (a, rr, u, l, w, ln) in enumerate(((34, 262, 462, 128, 40, 9), (56, 283, 502, 176, 47, 9), (80, 286, 528, 206, 50, 8), (105, 272, 540, 190, 50, 8), (130, 222, 530, 170, 46, 7), (150, 178, 504, 136, 40, 6)))], (C3, C3))
    def arm_(a, k): T_ = ((31, 246, 458, 8, 16), (44, 262, 494, 14, 27), (62, 270, 530, 19, 35), (86, 262, 556, 21, 40), (112, 226, 556, 25, 46), (140, 156, 534, 38, 58), (168, 96, 498, 60, 66)); return float(np.interp(a, [x[0] for x in T_], [x[k] for x in T_]))
    for k, (a, l, w, lean) in enumerate(((33, 112, 40, 9), (52, 158, 52, 9), (75, 176, 58, 8), (99, 196, 60, 7), (123, 184, 58, 6), (147, 170, 54, 5), (170, 150, 48, 3))):
        a += (0, 2, -3, 2, -2, 1, 0)[k]; r_, u, th, hh = (arm_(a, m) for m in (1, 2, 3, 4)); o = V3(*at(q, a, 1, 0)) - V3(*at(q, a, 0, 0)); o[1] = 0
        feather(at(q, a, r_ - th * .4, u + hh * .92), V3(*at(q, a + lean, r_ + th + 24, u + hh - l)), o + V3(0, .45, 0), w, C1, C1, YX, sag=30, th=9, tilt=5 * q, blunt=.55, label=('w3' if a < 58 else 'w2' if a < 104 else 'w1') + n)
    # the mantle: feathers of the back close the wing from the neck to the shoulder; only before him it stands open
    up_ = s.__dict__.setdefault('_up', set()); M_ = []
    for a in (98, 117, 136, 155, 174):
        b = math.radians(a); I_ = V3(q * 78 * math.sin(b), 548, -24 - 74 * math.cos(b)); O_ = V3(*at(q, a, arm_(a, 1), arm_(a, 2) + arm_(a, 4) * .96)); m_ = (I_ + O_) / 2 + V3(0, 16, 0); M_.append([s.v(*I_, label='chest', new=True), s.v(*m_, label='w1'+n, new=True), s.v(*O_, label='w1'+n, new=True)])
    for x, y in zip(M_, M_[1:]):
        for k in (0, 1):
            for tr in ((x[k], x[k+1], y[k+1]), (x[k], y[k+1], y[k])):
                p = [np.array(s.P[v], float) for v in tr]; flip = np.cross(p[1] - p[0], p[2] - p[0])[1] < 0
                for col, fl in ((Y if k == 0 else C1, flip), (YX, not flip)): up_.add(len(s.F)); s.tri(*((tr[0], tr[2], tr[1]) if fl else tr), col)
    for p0_, p1_, look, w, c, lb in (((62, 540, -22), (196, 512, -34), (.3, 1, -.35), 46, C1, 'w1'), ((92, 520, -40), (190, 430, -78), (.6, .6, -.7), 38, C1, 'w1')):
        feather((q * p0_[0], *p0_[1:]), (q * p1_[0], *p1_[1:]), (q * look[0], *look[1:]), w, c, c, YX, sag=3, th=5, tilt=3 * q, blunt=.6, label=lb + (n if lb == 'w1' else ''))
    for i, p in enumerate(s.P):
        if s.L[i] == 'w2'+n and p[1] < 545 and s.part_of:                      # each stretch of it follows the part of the arm it lies on
            pass
    [bar(q, i, n) for i in range(5)]
def cover_labels():
    import collections
    own = {v for f, p in zip(s.F, s.part_of) if p == 'cover' for v in f}
    for v in own:
        x, u, b = s.P[v]; q = 'L' if x > 0 else 'R'; a = math.degrees(math.atan2(abs(x), -(b - CB))); s.L[v] = ('w3' if a < 58 else 'w2' if a < 104 else 'w1') + q

# ---- tail: three bars more, so that the cage closes behind
for i, x in enumerate((-1, 0, 1)):
    s.part('bar', f't{i}'); p0 = V3(x * 36, 252, 168); d = V3(x * .35, 0, 1); d /= np.linalg.norm(d); w = (32, 42, 34)[i]; side = np.cross(V3(0, 1, 0), d); P = [p0, p0 + d * 56 + V3(0, -44, 0), p0 + d * 92 + V3(0, -140, 0)]; Rr = [[s.v(*(p + side * ww)), s.v(*(p + d * th)), s.v(*(p - side * ww)), s.v(*(p - d * th * .6))] for p, ww, th in zip(P, (w * .7, w, w * .9), (14, 12, 10))]
    s.between(Rr[0], Rr[1], [AD, AD, AD, AD], both=False); s.between(Rr[1], Rr[2], [QM, QM, QM, QM], both=False); s.fan(Rr[2], tuple(p0 + d * (100, 112, 96)[i] + V3(0, -(246, 249, 240)[i], 0)), [QD, QD, QD, QD]); s.cap(Rr[0], YX)

# ---- legs: feathered thigh, bare shank bent back, four long toes
for q, n in ((1, 'L'), (-1, 'R')):
    s.part('leg', 'T'+n); s.limb([((q*58,302,52), 62, 72), ((q*78,240,58), 56, 64), ((q*84,186,86), 40, 44), ((q*84,160,98), 32, 34), ((q*85,100,70), 24, 26), ((q*86,42,42), 24, 26), ((q*86,15,32), 29, 30)],
        lambda i, k: [AM, AM, AD, LE, LE, LD, LD][min(i, 6)] if k == 0 else [AD, AD, YX, LE, LD, LD, LD][min(i, 6)], sides=[7, 7, 6, 5, 5, 5, 5], ridge=(0, 0, -1), stagger=False, labels=['T'+n] * 3 + ['S'+n] * 3 + ['F'+n])
    s.part('toe', 'F'+n)
    for a, L in ((-36, 98), (2, 118), (40, 100), (184, 68)):
        t = math.radians(a) * (1 if q > 0 else -1); d = V3(math.sin(t), 0, -math.cos(t)); p = V3(q*86, 13, 28) + d * 10; r1 = s.ring(tuple(p), 18, 14, 4, axis=tuple(d), turn=45); r2 = s.ring(tuple(p + d * L * .5 + V3(0, 5, 0)), 15, 13, 4, axis=tuple(d + V3(0, -.4, 0)), turn=45); s.tube([r1, r2], LD, close=None); s.cap(r1, LD); s.fan(r2, tuple(V3(1, 0, 1) * (p + d * L) + V3(0, 1, 0)), CLW)
# ---- the throat lit from inside
s.glow('lit'); s.part('lit', 'sac'); sac(1, (h(5,7,53), h(3,7,43), h(5,7,53)), 3)
tufts(lambda u: h(3,7,46) if u > 480 else h(5,7,57) if u > 380 else h(6,7,60), 5.)
s.glow('body', 0)
s.graft('wing', onto=('body',)); s.graft('leg', onto=('body', 'wing')); s.graft('crest', 'brow', onto=('head', 'bill'))
s.grain('body', along=lambda p: (0, 1, .3), share=.35, step=4, only=[Y, YL, YD]); s.grain(('wing', 'cover'), along=lambda p: (0, 1, 0), share=.25, step=3, only=[AM, AD]); s.grain('sac', along=lambda p: (0, -.3, -1), share=.35, step=4, only=[SD, SX]); s.grain('head', along=lambda p: (0, 0, 1), share=.25, step=3, only=[Y, YL, YD])
s.glow(None)
R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F), 'faces')
def sac_up(R, s):
    """The blown-up throat is larger than R.low knows (it is scaled): where it would go into the floor the hips go up by as much, the feet stay."""
    import numpy as np; own = set(R.J['sac']['own']); B = np.array([q for q, l in zip(s.P, s.L) if l in own], float)
    for c in ('song_warning', 'song'):
        for p in R.clips[c]['keys'].values():
            for _ in range(3):
                if 'sac.scale' not in p: break
                M, t = R.frame(p, 'sac'); v = np.array(R.J['sac']['pivot'], float); lo = float((((B - v) * np.array(p['sac.scale'], float) + v) @ M.T + t)[:, 1].min())
                if lo > -12: break
                L = [(a + n, b + n, f + n) for a, b, f in (('T', 'S', 'F'),) for n in 'LR']; E = [(l, R.world(p, l[2]), R.frame(p, l[2])[0]) for l in L]; x, y, z = p.get('hip.move', (0, 0, 0)); p['hip.move'] = (x, y - lo - 8, z)
                for l, e, M in E: R.reach(p, l, e, (0, 0, -1)); R.put(p, l[2], e, M)
if os.path.exists('clips.py'): import clips; clips.animate(R, s); from osrskit.onto import onto; print(onto(R, s, ['song_warning', 'song'], 'howl', 124, 480, wait=52, rock=14, pelvis='hip', neck=['neck'], head='head', limbs=[(a+n, b+n, c+n) for a, b, c in (('T', 'S', 'F'),) for n in 'LR'], k=.65, late=2, clear=['sac'], hang=dict(tail=24))); sac_up(R, s); from osrskit.onto import strut; print(strut(R, s, 'walk', 'demon', 480, pelvis='hip', neck=['neck'], head='head', limbs=[('T'+n, 'S'+n, 'F'+n) for n in 'LR'], k=.9, flex=1.3, lift=1.5, nod=.6, hang=dict(tail=22))); R.write('clips')          # a real one's hips, chest and head laid under the song
