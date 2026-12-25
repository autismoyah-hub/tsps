"""The Keystone: one wedge-shaped stone of the old road, worn hollow by every wheel and foot that crossed him, carried on the arm by two straps. One object, one idea.
Drawn flat (u along it, broad end +u; v across; w out of the face), then hung on the arm as the Dragonfire shield hangs."""
import math, random
import numpy as np
from osrskit.gear import lay
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
REF = 11283
S1, S2, S3, EDGE, DARK = h(7, 1, 72), h(7, 1, 80), h(7, 1, 64), h(7, 1, 48), h(7, 1, 18); IRON, IRON2, RUST = h(4, 1, 24), h(4, 1, 32), h(4, 2, 16)
WORN, WORN2 = h(7, 1, 108), h(7, 1, 100)
MOSS, MOSS2 = h(12, 5, 32), h(13, 4, 24)
LEATHER, LEATHER2 = h(5, 3, 26), h(5, 3, 18)
A = math.radians(24); L, X, O = np.array((0, math.sin(A), -math.cos(A))), np.array((0, math.cos(A), math.sin(A))), np.array((1., 0, 0)); C0 = np.array((34., 105., -1.))
s = Skin(); s.part('stone', 161, priority=10)
P = lambda u, v, w: tuple(C0 + L * u + X * v + O * w)
# rows across, from the broad end to the narrow: (u, half width up, half width down, how deep the wheels have worn it)
ROWS = [(50, 34, 36, 1.0), (44, 41, 40, 2.5), (22, 37, 36, 4.0), (-4, 32, 32, 4.5), (-30, 27, 27, 3.5), (-47, 22, 24, 2.0), (-53, 16, 19, .5)]
V_ = (-1, -.86, -.34, .30, .84, 1)          # edge, shoulder, rim of the hollow, rim, shoulder, edge
rnd = random.Random(2); F, B = [], []
for i, (u, a, b, d) in enumerate(ROWS):
    r = []
    for k, q in enumerate(V_):
        v = q * (b if q < 0 else a); w = (5, 10, 10 - d * 1.5, 10.5 - d * 1.3, 10, 5)[k] + (0 if i not in (0, 6) else -3); du = rnd.uniform(-1.4, 1.4)
        if i <= 1 and k >= 4: v -= 9; du -= 6                                   # the corner that has broken off
        r.append(s.v(*P(u + du, v, w)))
    F.append(r); B.append([s.v(*P(u, q * (b if q < 0 else a) - (9 if i <= 1 and q > .8 else 0), -4)) for q in (-1, 1)])
for i, (p, q) in enumerate(zip(F, F[1:])):
    for k in range(5):
        col = [EDGE, S1, WORN, S2, EDGE][k] if 0 < i < 5 else [EDGE, S3, WORN2, S1, EDGE][k]; s.quad(p[k], p[k + 1], q[k + 1], q[k], col, (i + k) % 2)
    s.quad(B[i][0], F[i][0], F[i + 1][0], B[i + 1][0], DARK); s.quad(F[i][5], B[i][1], B[i + 1][1], F[i + 1][5], EDGE); s.quad(B[i][1], B[i][0], B[i + 1][0], B[i + 1][1], S3 if i % 2 else EDGE)
for r, b in ((F[0], B[0]), (F[-1], B[-1])):
    for k in range(5): s.tri(r[k], r[k + 1], b[0] if k < 3 else b[1], EDGE)
    s.tri(b[0], b[1], r[3], EDGE)
# a crack from the broken corner, and what grew along the kerb side
s.part('crack', 161, priority=11); s.crack([(P(38, 24, 8.6), 3.4), (P(27, 20, 8.8), 3), (P(22, 12, 8.2), 2.4), (P(10, 10, 7.6), 1.6), (P(4, 3, 7), .8)], DARK, tuple(O), lift=1.4)
s.part('iron', 161, priority=11)          # the iron cramp a mason once let in across the crack: a flat bar, its two ends hammered down
for (u0, v0), (u1, v1), z0, z1, c in (((32, -6), (12, 26), 12.6, 12.6, IRON2), ((37, -11), (30, -3), 13.4, 13.4, IRON), ((14, 22), (7, 31), 13.4, 13.4, IRON)):
    d = np.array((u1 - u0, v1 - v0), float); d /= np.linalg.norm(d); n = np.array((-d[1], d[0])) * (3.4 if c == IRON2 else 5.2); q = [P(u0 - n[0], v0 - n[1], z0), P(u0 + n[0], v0 + n[1], z0), P(u1 + n[0], v1 + n[1], z1), P(u1 - n[0], v1 - n[1], z1)]
    a, b = [s.v(*x, new=True) for x in q], [s.v(*(np.array(x) - O * 6), new=True) for x in q]; s.quad(*a, c); [s.quad(a[(k + 1) % 4], a[k], b[k], b[(k + 1) % 4], RUST) for k in range(4)]
s.part('strap', 161, priority=10)
for u in (17, -17): o = [P(u + 4, 20, -5), P(u + 4, 0, -11), P(u + 4, -20, -5)]; n = [P(u - 4, 20, -5), P(u - 4, 0, -11), P(u - 4, -20, -5)]; a, b = s.pts(o), s.pts(n); [(s.quad(a[k], a[k + 1], b[k + 1], b[k], LEATHER), s.quad(b[k], b[k + 1], a[k + 1], a[k], LEATHER2)) for k in range(2)]
m = s.finish()
for x in 'mf': m.save(f'shield-{x}.bin')
try: lay(m, REF).save('shield-i.bin')
except Exception as e: print('lay', e)
print(len(s.F), 'faces')
