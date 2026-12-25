"""The Sand Warden: his two hands are the cell. The last prisoner burns between his fingers, and lights him from below.
Five tiles, own skeleton. Build: python <kit>/osrs.py build .   Author space (x, up, back); he looks to negative back; +x is his own left."""
import math, os
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rigdef
from rigdef import C, FING, LEN, ring
V3 = lambda *a: np.array(a, float)
RB, RL, RD, RX = h(1,5,26), h(1,5,31), h(1,5,19), h(0,5,8)              # the robe
SN, SL, SD = h(5,3,31), h(6,3,38), h(5,3,23)                             # sand worn into the foot of it, and the under-robe
W1, W2, W3 = h(4,7,44), h(3,6,36), h(2,6,30)                             # lit by the prisoner: near, less near, far
BO, BL, BD, BX = h(6,2,54), h(7,2,63), h(6,2,41), h(5,2,28); NA = h(5,2,20)   # the hands
CA, CB, RX2 = h(1,5,21), h(1,5,21), h(0,5,15)
DK, EY = h(2,3,5), h(7,7,66); FI, FM, FL = h(3,7,46), h(6,7,58), h(9,7,74)
R = rigdef.rig(); s = Skin(); s.glow('body', 0)
def loop(c, A, B, n, p=2., turn=0., f=None, label=None):
    c, A, B = (np.array(x, float) for x in (c, A, B)); out = []
    for k in range(n):
        t = math.tau * (k + turn) / n; x, y = math.cos(t), math.sin(t); r = (abs(x) ** p + abs(y) ** p) ** (-1 / p); out.append(s.v(*(c + A * x * r + B * y * r + (V3(*f(x, y)) if f else 0)), label=label))
    return out
def flat(u, b, rx, rz, tilt=0., n=16, p=2.3, f=None, label=None): t = math.radians(tilt); return loop((0, u, b), (rx, 0, 0), (0, rz * math.sin(t), rz * math.cos(t)), n, p, .5, f, label)

# ---- the robe: folds at the foot that die out at the waist; a hump of shoulders. k 0..7 is the back, 8..15 the front
DEEP = (.5, -.6, 1.5, -1.3, .1, .5, -.3, 1.4, -1.5, .2, .6, -.5, 1.1, -1., .4, -.8)                      # crest, valley, crest .. unequal
fold = lambda o: (lambda x, y: V3(x, 0, y) * o * DEEP[int(round((math.degrees(math.atan2(y, x)) % 360) / 22.5 - .5)) % 16])
s.part('robe', 'pelvis'); T = [flat(26, 72, 178, 156, 0, f=fold(17)), flat(96, 74, 158, 142, 0, f=fold(15)), flat(190, 72, 142, 128, 2, f=fold(13)), flat(292, 66, 126, 110, 4, f=fold(6))]
s.part('robe', 'waist'); T += [flat(356, 58, 134, 113, 6, f=fold(7)), flat(412, 46, 152, 122, 10, f=fold(10))]
s.part('robe', 'chest'); T += [flat(470, 26, 176, 132, 14, f=fold(8)), flat(528, -4, 184, 130, 18, f=fold(5)), flat(584, -34, 146, 106, 22), flat(622, -62, 88, 72, 22)]
for i, (a, b) in enumerate(zip(T, T[1:])): s.between(a, b, (lambda k, i=i: (RD if k in (2, 7, 8, 12) else RX2 if k in (3,) else RB) if i < 7 else RB), both=False, turn=0)
s.fan(T[-1], (0, 634, -76), RB)
def low(p): return 'L' if p[0] >= 0 else 'R'
for r_, j in ((T[0], 'skirt'), (T[1], 'skirt'), (T[2], 'thigh')):
    for i in r_:
        n = low(s.P[i])
        s.L[i] = j + n
# the cord round it, with one end hanging behind
s.part('cord', 'pelvis'); K_ = [flat(299, 66, 124, 108, 4), flat(309, 65, 148, 132, 4), flat(333, 63, 147, 131, 5), flat(345, 61, 122, 106, 6)]
for a, b, c_ in zip(K_, K_[1:], (SD, SN, SL)): s.between(a, b, c_, both=False)
s.limb([((-34,342,186), 14, 12), ((-36,318,202), 25, 21), ((-40,292,196), 14, 12)], lambda i, k: SN if k in (0, 1) else SD, ridge=(0, 0, 1), sides=6, stagger=False)
for x, l, w in ((-58, 118, 13), (-20, 82, 12)): s.limb([((-40 + (x + 40) * .3,306,194), w, 9), ((x,306-l*.55,206), w, 9), ((x*1.08,306-l,214), w*1.35, 10)], lambda i, k: SL if k == 0 else SN if i == 0 else SD, ridge=(0, 0, 1), sides=4, stagger=False)
# the ragged foot of it
s.part('hem', 'pelvis'); t_ = s.hem([(s.P[i][0] * .95, s.P[i][1] + 7, 72 + (s.P[i][2] - 72) * .95) for i in T[0]], lambda p: (p[0] * .001, -1, 0), [31, 22, 32, 25, 31, 20, 32, 24], SD, RX, loop=True, notch=.45, out=3)
for i, p in enumerate(s.P):
    if s.L[i] == 'pelvis' and p[1] < 60: s.L[i] = 'skirt' + low(p)

# ---- the hood: deep, pointed behind, bent over the light
s.part('hood', 'head'); hp = math.radians(-16); HC = V3(0, 612, -118); fw = V3(0, math.sin(hp), -math.cos(hp)); up = V3(0, math.cos(hp), math.sin(hp)); X = V3(1, 0, 0)
g = lambda z, y, rx, ry, n=12, p=2.2, f=None: loop(HC + fw * z + up * y, X * rx, up * ry, n, p, .5, f)
peak = lambda o: (lambda x, y: up * o * max(0, y) ** 3)
H = [g(-96, -14, 72, 66), g(-46, 4, 96, 92), g(14, 6, 100, 100, f=peak(8)), g(70, 0, 88, 92, f=peak(16)), g(96, -4, 70, 76, f=peak(20))]
for i, (a, b) in enumerate(zip(H, H[1:])): s.between(a, b, RL if i == 3 else (lambda k: RB if 1 <= k <= 4 else RD if k in (6, 7, 8, 9, 10) else RB), both=False, turn=0)
s.fan(H[0], tuple(HC - fw * 128 + up * 4), RD)
I = [g(80, -6, 50, 58, f=peak(12)), g(30, -4, 40, 48)]; s.between(H[-1], I[0], RX, both=False); s.between(I[0], I[1], DK, both=False); s.fan(I[1], tuple(HC + fw * 14), DK)
# what is in it: a long bone face that hardly shows, two eyes
s.part('face', 'head'); s.limb([(tuple(HC + fw * 58 + up * 38), 26, 12), (tuple(HC + fw * 66 + up * 12), 31, 14), (tuple(HC + fw * 70 - up * 18), 22, 14), (tuple(HC + fw * 74 - up * 50), 15, 12)], lambda i, k: BX if i < 2 else BD, ridge=tuple(fw), sides=6, stagger=False)
s.part('eye', 'head')
for q in (1, -1):
    e = HC + fw * 82 + up * 8 + X * q * 19; s.decal([tuple(e + X * q * x + up * y) for x, y in ((-12, -7), (-3, 4), (13, 10), (12, 0), (0, -9))], EY, tuple(fw + X * q * .25), lift=2)
s.part('neck', 'neck'); s.tube([loop((0, 590, -66), (78, 0, 0), (0, 20, 62), 10, 2, .5), loop((0, 606, -104), (72, 0, 0), (0, 30, 56), 10, 2, .5)], RD, close=None)

# ---- sleeves: hang wide from the shoulder, widest at the wrist; the hands grow out of them
def tones(a, b, c, n): return lambda k: a if min(k, n - k) == 0 else b if min(k, n - k) < n / 2 - .3 else c
for q, n in ((1, 'L'), (-1, 'R')):
    s.part('arm', 'arm'+n)
    P = [((q*120,520,2), 78, 92), ((q*186,470,-10), 78, 88), ((q*240,404,-30), 60, 68), ((q*255,372,-44), 58, 62), ((q*256,354,-62), 59, 62), ((q*252,337,-84), 62, 66)]
    r = s.limb(P, lambda i, k: tones(SL, SN, SD, 8)(k) if i == 4 else tones(RL, RB, RD, 8)(k), ridge=(q, .5, 0), sides=8, stagger=False, labels=['sh'+n, 'arm'+n, 'arm'+n, 'fore'+n, 'fore'+n, 'fore'+n], end=None)
    e = np.array([s.P[v] for v in r[-1]], float); ec = e.mean(0); back = V3(q*.25, .42, .86)
    for v, p in zip(r[-1], e): s.move(v, *(V3(0, -11, 4) * max(0, (ec[1] - p[1]) / 60)))                       # the mouth of the sleeve hangs
    e = np.array([s.P[v] for v in r[-1]], float); in1 = [s.v(*(ec + (p - ec) * .84 + back * 4), label='fore'+n) for p in e]; in2 = [s.v(*(ec + (p - ec) * .60 + back * 74), label='fore'+n) for p in e]
    s.between(r[-1], in1, SN, both=False); s.between(in1, in2, RX, both=False); s.cap(in2, RX)
    # wrist, heel of the hand, palm: half of a bowl
    s.part('hand'+n, 'hand'+n); w00 = s.ring((q*252,340,-66), 27, 30, 7, axis=(-q*.15, -.4, -.9), label='fore'+n); w0 = s.ring((q*243,312,-122), 27, 30, 7, axis=(-q*.35, -.4, -.85), label='fore'+n); w = s.ring((q*212,280,-176), 27, 32, 7, axis=(-q*.6, -.35, -.72)); w2 = s.ring((q*168,254,-216), 41, 48, 7, axis=(-q*.75, -.15, -.6)); w3 = s.ring((q*112,240,-242), 40, 74, 7, axis=(-q*1., .1, -.25)); w4 = s.ring((q*44,238,-262), 28, 72, 7, axis=(-q, .15, 0))
    s.tube([w00, w0, w, w2, w3, w4], [BD, BO, BO, BO, BO], close=None); s.cap(w4, BD); s.cap(w00, BD)
    # four fingers: root, knuckle, long bone, knuckle, tip bent in over the light; thick, unequal
    for i, (a, l, t) in enumerate(FING):
        l = l * LEN[q][i]; t0 = math.radians(a); d = V3(q * math.sin(t0), 0, -math.cos(t0)); at = lambda r, u: V3(*ring(q, i, r, u)); u = lambda x: 250 + x * l
        lean = np.cross((0, 1, 0), d) * (16, -20, 12, -8)[i] * (1 if q > 0 else -.6); at = (lambda r, u, a0=at, lean=lean: a0(r, u) + lean * max(0, (u - 262) / 150)); bow = (6, -7, 9, 0)[i] * (1 if q > 0 else -.5)
        s.part('finger'+n, f'f{i}{n}'); pth = [(at(72, u(-6)), t * .98, t), (at(116 + bow, u(80)), t * .74, t * .76), (at(124, u(95)), t * .98, t * 1.02), (at(114 - bow, u(160)), t * .64, t * .66), (at(107, u(174)), t * .80, t * .84), (at(62, u(214)), t * .46, t * .46)]
        rr = s.limb([(tuple(p), x, y) for p, x, y in pth], lambda j, k: BL if k == 0 else BO if k in (1, 3) else BD, ridge=tuple(d), sides=4, crest=.12, hollow=0., stagger=False, labels=[f'f{i}{n}'] * 2 + [f'g{i}{n}'] * 4, end=None)
        s.part('nail', f'g{i}{n}'); s.fan(rr[-1], tuple(at(34 if i != 3 else 40, u(222))), NA)

# ---- feet, as bony as the hands, under the robe
for q, n in ((1, 'L'), (-1, 'R')):
    s.part('foot', 'foot'+n); s.limb([((q*94,74,50), 30, 32), ((q*94,48,16), 33, 36), ((q*96,22,-74), 45, 20)], lambda i, k: BD, sides=6, stagger=False, ridge=(0, 1, 0))
    for dx, L in ((-30, 78), (0, 90), (30, 72)): p = V3(q*96 + dx, 15, -80); a = s.ring(tuple(p), 17, 14, 4, axis=(dx * .006, 0, -1), turn=45); b = s.ring(tuple(p + V3(dx * .12, 4, -L * .5)), 15, 13, 4, axis=(0, -.3, -1), turn=45); s.tube([a, b], BO, close=None); s.cap(a, BO); s.fan(b, tuple(p + V3(dx * .25, -14, -L)), NA)

# ---- the prisoner: a flame with a face in it, seen from any side
s.part('flame', 'flame'); c = V3(*C); fl = lambda u, r, tw=0, dx=0, dz=0, n=7: loop(c + V3(dx, u, dz), (r, 0, 0), (0, 0, r), n, 2., tw)
F_ = [fl(-84, 22), fl(-62, 46, .3), fl(-24, 58, .7), fl(14, 50, 1.2, 4), fl(50, 36, 1.7, -4), fl(84, 23, 2.2, 7, 4), fl(118, 11, 2.7, -3, 6)]
for a, b_, c_ in zip(F_, F_[1:], (FI, FI, FI, FM, FM, FL)): s.between(a, b_, (lambda k, c_=c_: FM if c_ == FI and k in (1, 4) else FL if c_ == FM and k in (2, 5) else c_), both=False)
s.fan(F_[0], tuple(c + V3(0, -96, 0)), FI); s.fan(F_[-1], tuple(c + V3(6, 172, 14)), FL)
for t0, u0, l, r in ((62, -20, 84, 17), (128, 6, 66, 14), (188, -28, 92, 18), (246, 0, 60, 14), (312, -14, 78, 16)): a = math.radians(t0); p = c + V3(math.cos(a) * 44, u0, math.sin(a) * 44); s.lock(tuple(p), tuple(p + V3(math.cos(a + .5) * 26, l, math.sin(a + .5) * 26)), r * 1.5, (math.cos(a), .2, math.sin(a)), FM, FI, thick=9)
s.part('look', 'flame')
for x, y, w, hh in ((-17, 20, 8, 15), (17, 22, 8, 15), (1, -18, 8, 14)): s.decal([(x - w, C[1] + y, C[2] - 55 + y * .24), (x, C[1] + y + hh, C[2] - 49 + y * .24), (x + w, C[1] + y, C[2] - 55 + y * .24), (x, C[1] + y - hh, C[2] - 58 + y * .24)], DK, (0, 0, -1), lift=5)

# ---- paint: sand has climbed the foot of the robe; the light falls on what looks at it
def light(c, n, o):
    d = V3(*C) - c; L = np.linalg.norm(d); f = (d / L) @ n
    if o in (RB, RL, RD, RX) and f > .12 and c[2] < 40:
        v = L * (1.5 - .62 * f)
        if v < 205: return W1
        if v < 275: return W2
        if v < 345: return W3
    return None
def sand(c, n, o):
    a = math.degrees(math.atan2(c[2] - 72, c[0])) % 360; k = int(a // 22.5)
    if c[1] < 92 and o in (RB, RD): return SN if o == RB else SD
def breast(c, n, o):
    a = math.degrees(math.atan2(-(c[2] - 20), c[0])); k = abs(a - 90)
    if o in (RB, RD) and 0 < a < 180 and 190 < c[1] < 560 and k < 62: return W1 if k < 23 and 250 < c[1] < 520 else W2 if k < 45 else W3
def warm(c, n, o):
    d = V3(*C) - c; d[1] *= .3; f = (d / np.linalg.norm(d)) @ n
    return (h(6,5,58) if f > .8 else h(5,5,47)) if f > .45 else None
s.graft('arm', onto=('robe',)); s.graft('fingerL', onto=('handL',)); s.graft('fingerR', onto=('handR',));
for i in {v for f, p in zip(s.F, s.part_of) if p == 'arm' for v in f}:                    # the armpit goes half with the arm, so that the side does not tear when he reaches down
    if s.L[i] == 'waist': s.L[i] = 'sh' + low(s.P[i])
s.paint('robe', sand); plain = list(s.C); s.paint('robe', breast); [(s.paint('finger'+q, warm), s.paint('hand'+q, warm)) for q in 'LR']; s.paint('hood', light); s.paint('arm', light); s.paint('neck', light)
# ---- the light is a sheet of its own over the plain cloth and bone, so that it goes out with the fire (glow 'light')
lit = [(i, s.C[i]) for i in range(len(s.F)) if s.C[i] != plain[i]]; face_ = [list(s._oriented()[i]) for i, _ in lit]
for i, _ in lit: s.C[i] = plain[i]
s.part('light', 'chest'); s.glow('light', 0)
nor, new_ = {}, {}
for q in face_:
    p = np.array([s.P[v] for v in q], float); n = np.cross(p[1] - p[0], p[2] - p[0])
    for v in q: nor[v] = nor.get(v, 0) + n / max(1e-9, np.linalg.norm(n))
for v, n in nor.items(): new_[v] = s.v(*(np.array(s.P[v], float) + n / max(1e-9, np.linalg.norm(n)) * 2.8), label=s.L[v], new=True)       # one sheet, not single panes: no slits of dark between them
for (i, col), q in zip(lit, face_): s.tri(*[new_[v] for v in q], col); s.__dict__.setdefault('_up', set()).add(len(s.F) - 1)
s.glow('body', 0)
s.glow(None)
R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F), 'faces')
if os.path.exists('clips.py'): import clips; clips.animate(R, s); R.write('clips')
