"""The Windfall: a great fallen apple that went bad and got up. The bite somebody took out of it is its mouth, and the grub that
lived in it is its tongue, and comes out again at the back. It walks on its own roots. Three tiles. `python osrs.py build .`"""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from osrskit.colour import hsl as h

RED, RED2, RED3 = h(0, 6, 35), h(63, 5, 28), h(1, 6, 43)
FLESH, FLESH2 = h(9, 3, 90), h(8, 3, 72)
ROT, ROT2 = h(5, 4, 20), h(5, 4, 26)
MAW, MAW2 = h(1, 5, 9), h(2, 5, 15)
BARK, BARK2, BARK3 = h(5, 3, 30), h(5, 3, 23), h(6, 3, 38)
GRUB, GRUB2, GRUBH = h(6, 3, 76), h(5, 3, 65), h(3, 4, 46)
LEAF, LEAF2 = h(19, 5, 36), h(19, 5, 27)
EYE, PUPIL = h(12, 3, 96), h(0, 0, 5)
LIFT = 40

s = Skin()
s.glow('body', 0)

# ------------------------------------------------------------ the apple
A = [0, 16, 32, 48, 66, 90, 120, 150, 180]
K = 5                                   # the corner of the mouth is at angle A[K]


def at(a, r, y, flat=.94):
    a = math.radians(a)
    return (r * math.sin(a), y, -r * flat * math.cos(a))


def ring(ys, r, label, lobe=0.):
    """16 points: angle index 0..8 then the mirror 7..1. ys: a height, or one for each of the nine angles"""
    half = [s.v(*at(A[k], r * (1 + lobe * math.cos(math.radians(A[k]) * 4)), ys[k] if isinstance(ys, list) else ys), label=label) for k in range(9)]
    left = [s.v(*at(-A[k], r * (1 + lobe * math.cos(math.radians(A[k]) * 4)), ys[k] if isinstance(ys, list) else ys), label=label) for k in range(7, 0, -1)]
    return half + left


def cell(i):                            # angle index of a strip between point i and i+1 round the whole ring
    return i if i < 8 else 15 - i


def band(a, b, colf):
    for i in range(16):
        j = (i + 1) % 16
        q = 1 if i < 8 else -1
        c = colf(cell(i), q)
        if c is not None:
            s.quad(a[i], a[j], b[j], b[i], c, i % 2 if i < 8 else 1 - i % 2)


E_u = [262, 232, 260, 234, 234, 208, 210, 212, 214]
E_l = [138, 168, 136, 164, 178, 208, 210, 212, 214]

s.part('body', 'body')
B1 = ring(84, 52, 'body', .06)
B2 = ring(96, 100, 'body', .09)
B3 = ring([124, 128, 124, 128, 134, 144, 148, 150, 150], 146, 'body', .05)
EL = ring(E_l, 170, 'body')
s.part('top', 'top')
# the seam round the sides and back is one ring of points; only its front part splits into two lips
EUf = [s.v(*at(A[k], 176, E_u[k]), label='top') for k in range(K)]
EUm = [s.v(*at(-A[k], 176, E_u[k]), label='top') for k in range(1, K)]
EU = [EL[i] for i in range(16)]
for k in range(K):
    EU[k] = EUf[k]
for k in range(1, K):
    EU[16 - k] = EUm[k - 1]
U1 = ring([278, 272, 268, 270, 276, 280, 280, 282, 282], 184, 'top')
U2 = ring([310, 316, 334, 344, 338, 330, 328, 328, 328], 176, 'top')
for i in (1, 2, 3, 13, 14, 15):
    p = np.array(s.P[U2[i]], float)
    n = np.array([p[0], 0, p[2]]) / math.hypot(p[0], p[2])
    s.move(U2[i], x=n[0] * 13, back=n[2] * 13, up=-4)
U3 = ring([364, 370, 372, 370, 366, 362, 362, 362, 362], 126, 'top', .06)
U4 = ring([386, 390, 394, 390, 384, 382, 382, 384, 384], 58, 'top', .1)


def skin_col(k, q, level):
    if level < 0:
        return RED2
    return RED if level < 3 else RED3


s.part('body', 'body')
bot = s.v(0, 100, 0, label='body')
s.fan(B1, bot, ROT)
band(B1, B2, lambda k, q: skin_col(k, q, -1))
band(B2, B3, lambda k, q: skin_col(k, q, -1))
band(B3, EL, lambda k, q: skin_col(k, q, 0))
s.part('top', 'top')
band(EU, U1, lambda k, q: skin_col(k, q, 1))

# the brow row, left open for the two eyes
EYES = {1: (1, 2), -1: (1, 2)}
for i in range(16):
    k, q = cell(i), 1 if i < 8 else -1
    if k in (1, 2):
        continue
    j = (i + 1) % 16
    s.quad(U1[i], U1[j], U2[j], U2[i], skin_col(k, q, 2), i % 2)
band(U2, U3, lambda k, q: skin_col(k, q, 3))
band(U3, U4, lambda k, q: skin_col(k, q, 3))
s.fan(U4, s.v(0, 352, 0, label='top'), ROT)

for q in (1, -1):                       # the eyes: unequal, sunk in bruised sockets
    idx = (lambda k: k) if q > 0 else (lambda k: (16 - k) % 16)
    loop = [U1[idx(1)], U1[idx(2)], U1[idx(3)], U2[idx(3)], U2[idx(2)], U2[idx(1)]]
    P = np.array([s.P[v] for v in loop], float)
    c = P.mean(0)
    out = np.array([c[0], 0, c[2]]); out /= np.linalg.norm(out)
    sh = .86 if q > 0 else .66
    inner = [s.v(*(c + (p - c) * sh - out * 9), label='top') for p in P]
    for i in range(6):
        j = (i + 1) % 6
        s.quad(loop[i], loop[j], inner[j], inner[i], ROT)
    mid = s.v(*(c - out * 4), label='top')
    for i in range(6):
        s.tri(inner[i], inner[(i + 1) % 6], mid, EYE)
    side = np.cross((0, 1, 0), out)
    r = 14 if q > 0 else 12
    pc = c + out * 2 - side * (q * 4)
    d = [s.v(*(pc + side * r * math.sin(math.tau * j / 6) + np.array((0, r * math.cos(math.tau * j / 6), 0))), label='top', new=True) for j in range(6)]
    cen = s.v(*(pc + out * 2), label='top', new=True)
    for j in range(6):
        s.tri(cen, d[j], d[(j + 1) % 6], PUPIL)

# ------------------------------------------------------------ the bite: cream flesh in teeth, then a dark throat
D_u = [6, 48, 6, 44, 4]
D_l = [50, 6, 52, 6, 4]
for q in (1, -1):
    iu = (lambda k: k) if q > 0 else (lambda k: (16 - k) % 16)
    corner = EL[iu(K)]
    s.part('top', 'top')
    lipU = [EU[iu(k)] for k in range(K)] + [corner]
    TU = [s.v(*at(q * A[k], 158, E_u[k] - D_u[k]), label='top') for k in range(K)] + [corner]
    CU = [s.v(*at(q * A[k] * .9, 92, 236 - 3 * k), label='top') for k in range(K)]
    s.part('body', 'body')
    lipL = [EL[iu(k)] for k in range(K)] + [corner]
    TL = [s.v(*at(q * A[k], 154, E_l[k] + D_l[k]), label='body') for k in range(K)] + [corner]
    CL = [s.v(*at(q * A[k] * .9, 92, 160 + 4 * k), label='body') for k in range(K)]
    for k in range(K):
        s.part('top', 'top')
        s.quad(lipU[k], lipU[k + 1], TU[k + 1], TU[k], FLESH, k % 2)
        s.quad(TU[k], TU[k + 1], CU[min(k + 1, K - 1)] if k < K - 1 else corner, CU[k], MAW2)
        s.part('body', 'body')
        s.quad(lipL[k + 1], lipL[k], TL[k], TL[k + 1], FLESH2, k % 2)
        s.quad(TL[k + 1], TL[k], CL[k], CL[k + 1] if k < K - 1 else corner, MAW2)
    s.part('body', 'body')
    for k in range(K - 1):
        s.quad(CU[k], CU[k + 1], CL[k + 1], CL[k], MAW, k % 2)
    s.tri(CU[K - 1], corner, CL[K - 1], MAW)

# ------------------------------------------------------------ the grub: tongue in front, tail out of the back


def worm(path, radii, labels, cols, sides=6):
    R = []
    for i, (p, r) in enumerate(zip(path, radii)):
        a, b = np.array(path[max(0, i - 1)], float), np.array(path[min(len(path) - 1, i + 1)], float)
        R.append(s.ring(p, r, r * .9, sides, axis=tuple(b - a), across=(1, 0, 0), label=labels[i]))
    for i in range(len(R) - 1):
        s.between(R[i], R[i + 1], cols[i], both=False)
    return R


s.part('grub', 'g1')
tg = worm([(0, 196, -20), (6, 184, -70), (14, 180, -100), (30, 172, -138), (44, 164, -164), (60, 166, -198), (70, 182, -222)],
          [22, 27, 22, 28, 23, 33, 25], ['g1', 'g1', 'g2', 'g2', 'g3', 'g3', 'g3'], [GRUB2, GRUB, GRUB2, GRUB, GRUB2, GRUBH], 8)
s.cap(tg[-1], GRUBH)
s.cap(tg[0], GRUB2)
for q in (1, -1):                       # its own two beady eyes, flat on top of its head
    s.part('grub', 'g3')
    s.decal([(60 + q * 5, 204, -214), (60 + q * 20, 201, -208), (60 + q * 13, 191, -226)], PUPIL, (q * .3, 1, -.8), lift=5)

s.part('tail', 't1')
tl = worm([(0, 196, 140), (0, 196, 188), (0, 212, 222), (0, 244, 242), (0, 280, 246), (0, 312, 232), (0, 330, 208)],
          [42, 33, 38, 28, 30, 20, 10], ['t1', 't1', 't1', 't2', 't2', 't3', 't3'], [GRUB2, GRUB, GRUB2, GRUB, GRUB2, GRUB], 8)
s.fan(tl[-1], s.v(0, 342, 190, label='t3'), GRUB2)

# ------------------------------------------------------------ stalk and leaf
s.part('stalk', 'stalk')
s.bar([(0, 356, 4), (2, 402, 4), (16, 436, 16), (42, 458, 26)], 17, [BARK2, BARK, BARK2], n=5, w2=12)
s.part('leaf', 'leaf')
s.blade((-4, 398, 4), (-128, 440, -6), 40, (0, 1, -.35), LEAF, edge=LEAF2, thick=4, belly=.42, bend=10)

# brown rot: a ragged hole where the grub comes out behind, and one soft spot low on the other side
def rot(c, n, col):
    if col not in (RED, RED2, RED3):
        return None
    for centre, rad in (((-140, 140, 40), 62),):
        d = math.dist(c, centre) / rad + .3 * math.sin(c[0] * .19 + c[1] * .13 + c[2] * .23)
        if d < .75:
            return ROT
        if d < 1.08:
            return ROT2


s.paint(('body', 'top'), rot)

# where the grub burst out behind: a ragged collar of torn flesh, the same zigzag as its teeth
def skin_r(y):
    return np.interp(y, [84, 96, 126, 178, 214, 280, 328, 366], [52, 100, 146, 170, 178, 184, 176, 126])


def on_back(x, y, out):
    r = skin_r(y) * .94
    return (x, y, math.sqrt(max(100., r * r - x * x)) + out)


def collar(rx, ry, out, n=16):
    R = []
    for i in range(n):
        a = math.tau * i / n
        x, y = rx[i % len(rx)] * math.sin(a), 214 + ry[i % len(ry)] * math.cos(a)
        R.append(s.v(*on_back(x, y, out), label='top' if y > 216 else 'body', new=True))
    return R


s.part('burst', 'body')
C0 = collar([40], [40], 12)
C1 = collar([66, 58, 70, 60, 56, 68, 62, 72], [62, 70, 56, 66, 58, 60, 72, 54], 6)
OUT_ = [88, 70, 76, 106, 72, 66, 92, 74, 70, 96, 82, 68, 112, 78, 64, 72]
C2 = collar([v * .9 for v in OUT_], OUT_, 1)
for i in range(16):
    j = (i + 1) % 16
    s.quad(C0[i], C0[j], C1[j], C1[i], ROT, i % 2)
    s.quad(C1[i], C1[j], C2[j], C2[i], (FLESH2, FLESH2, ROT2, FLESH, ROT2)[i % 5], i % 2)
s.move(range(len(s.P)), up=LIFT)

# ------------------------------------------------------------ roots for arms and legs


def bark(seg, k):
    return BARK3 if k == 0 else BARK if k in (1, 5, 6) else BARK2


for q, n in ((1, 'L'), (-1, 'R')):
    s.part('arm' + n, 'arm' + n)
    big = 1.12 if q < 0 else 1.
    s.limb([((q * 140, 282, 8), 36, 40), ((q * 206, 300, 14), 46 * big, 46 * big, 9), ((q * 236, 220, 18), 25, 28),
            ((q * 256, 140, -14), 40 * big, 42 * big, 10), ((q * 258, 72, -48), 23, 24), ((q * 260, 46, -64), 44 * big, 30)],
           bark, ridge=(q, .3, .3), sides=[7, 7, 6, 7, 6, 7], stagger=True,
           labels=['arm' + n, 'arm' + n, 'fore' + n, 'fore' + n, 'hand' + n, 'hand' + n])
    s.part('twig' + n, 'fore' + n)
    s.limb([((q * 236, 222, 20), 19, 19), ((q * 268, 258, 40), 11, 11), ((q * 282, 306, 44), 3, 3)],
           lambda seg, k: BARK2 if seg == 0 else BARK3, ridge=(0, 0, -1), sides=4, stagger=False, labels=['fore' + n] * 3, crest=0, hollow=0)
    s.part('claw' + n, 'hand' + n)
    for dx, dz, r in ((-34, -126, 17), (4, -146, 19), (40, -112, 17)):
        s.limb([((q * (260 + dx * .4), 36, -72), r + 4, r + 4), ((q * (260 + dx * .85), 32, (dz - 68) / 2), r, r), ((q * (260 + dx), 3, dz), 2, 2)],
               lambda seg, k: BARK if seg == 0 else BARK3, ridge=(0, 1, 0), sides=4, stagger=False, labels=['hand' + n] * 3, crest=0, hollow=0)
    s.part('thigh' + n, 'thigh' + n)
    s.limb([((q * 76, 150, 2), 48, 50), ((q * 118, 88, -22), 36, 38, 9), ((q * 116, 36, 10), 25, 26), ((q * 128, 27, -8), 36, 34)],
           bark, ridge=(0, 0, -1), sides=[7, 7, 6, 7], stagger=False, labels=['thigh' + n, 'shin' + n, 'foot' + n, 'foot' + n])
    s.part('toe' + n, 'foot' + n)
    for dx, dz, r in ((-32, -74, 18), (12, -94, 20), (54, -54, 17)):
        s.limb([((q * (128 + dx * .3), 18, -20), r + 4, r), ((q * (128 + dx), 2, dz), 3, 3)],
               lambda seg, k: BARK, ridge=(0, 1, 0), sides=4, stagger=False, labels=['foot' + n] * 2, crest=0, hollow=0)

s.grain(('body', 'top'), along=(0, 1, 0), share=.14, step=3, run=3, seed=5, only=(RED, RED3))

s.grain(('armL', 'armR', 'thighL', 'thighR'), along=(0, 1, 0), share=.3, step=5, run=2, seed=9)
s.part('shadow', 'shadow')
s.shadow(215, 170, back=0, label='shadow')

# ------------------------------------------------------------ skeleton
R = Rig('windfall')
L = LIFT
R.joint('hips', None, (0, 110 + L, 0))
R.joint('body', 'hips', (0, 150 + L, 0))
R.joint('top', 'body', (0, 208 + L, 70))
R.joint('stalk', 'top', (0, 358 + L, 4))
R.joint('leaf', 'stalk', (-4, 398 + L, 4))
R.joint('g1', 'body', (0, 192 + L, -20))
R.joint('g2', 'g1', (12, 180 + L, -98))
R.joint('g3', 'g2', (40, 166 + L, -156))
R.joint('t1', 'body', (0, 196 + L, 145))
R.joint('t2', 't1', (0, 232 + L, 236))
R.joint('t3', 't2', (0, 300 + L, 240))
for q, n in ((1, 'L'), (-1, 'R')):
    R.joint('arm' + n, 'body', (q * 150, 284, 8))
    R.joint('fore' + n, 'arm' + n, (q * 236, 220, 18))
    R.joint('hand' + n, 'fore' + n, (q * 258, 72, -48))
    R.joint('thigh' + n, 'hips', (q * 76, 150, 2))
    R.joint('shin' + n, 'thigh' + n, (q * 118, 88, -22))
    R.joint('foot' + n, 'shin' + n, (q * 116, 36, 10))
R.joint('shadow', None, (0, 0, 0))

R.pins(s)
m = s.finish(R.numbers())
m.even(8, hold=[(6, 3, 76), (5, 3, 65)])          # chosen by eye, 22 December: before-after.png
R.fade('body', [s.glows['body']])
m.save('model.bin')

import clips
clips.make(R, s)
# 22 December, evening: a real one's hips and shoulders laid under the fall (osrskit.onto); names, lengths and the hit as they were
from osrskit.onto import onto
print(onto(R, s, ['warn', 'slam'], 'jump', 120, 300, pelvis='hips', chest='body', limbs=[(a + n, b + n, c + n) for a, b, c in (('thigh', 'shin', 'foot'), ('arm', 'fore', 'hand')) for n in 'LR'], k=.5, flex=1.5, hang=dict(stalk=16, leaf=11, g2=18, t2=22)))
R.write('clips')
