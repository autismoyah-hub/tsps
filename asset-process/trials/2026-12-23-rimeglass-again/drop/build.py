"""Rimeglass's drop: ONE pane out of his shell, with the three rim plates it grew on, carried on the arm by two straps. A shield by its form, a piece of him by its stuff; nothing else on it.
Drawn flat (u along the arm, forward +; v up; w out of the face), then hung as the Dragonfire shield hangs."""
import math
import numpy as np
from osrskit.gear import lay
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
REF = 11283
SEAM, SEAM2 = h(37,3,26), h(36,3,36); I0, I1, I2, I3, PALE = h(36,3,42), h(36,3,50), h(35,3,58), h(35,2,66), h(34,1,80)          # his ice, a step lighter than on him: it is held against dark armour
K1, K2, K3, HO = h(5,2,18), h(5,3,26), h(6,3,34), h(7,2,52); LEATHER, LEATHER2 = h(5,3,26), h(5,3,18)
A = math.radians(24); L, X, O = np.array((0, math.sin(A), -math.cos(A))), np.array((0, math.cos(A), math.sin(A))), np.array((1., 0, 0)); C0 = np.array((34., 107., -1.)); P = lambda u, v, w: tuple(C0 + L * u * .9 + X * v * .9 + O * w)
s = Skin(); s.part('pane', 161, priority=10)
OUT = np.array([(-43, -24), (-46, 14), (-20, 41), (17, 44), (43, 17), (40, -27)], float); c = np.array((-2., 6.)); n = len(OUT)          # his side plate: a roof over a straight sill
dome = lambda q: 9 - 7.5 * float((np.abs((q - c) / (46, 46)) ** 2).sum())
def ring(f, w, shift=(0, 0)): return [s.v(*P(*(c + np.array(shift) + (p - c) * f), dome(c + (p - c) * f) + w)) for p in OUT]
r0, r1, r2, r3, r4 = ring(1., -1), ring(.90, 3.5), ring(.86, 6.5), ring(.60, 9), ring(.52, 11.5); back = [s.v(*P(*(c + (p - c) * .97), dome(p) - 6)) for p in OUT]
side = lambda k: 0 if k == n - 1 else 2 if k in (1, 2) else 1          # the sill dark, the roof light
for a in range(n):
    b = (a + 1) % n; q = side(a)
    s.quad(back[a], back[b], r0[b], r0[a], SEAM); s.quad(r0[a], r0[b], r1[b], r1[a], (SEAM, SEAM, SEAM2)[q]); s.quad(r1[a], r1[b], r2[b], r2[a], (I0, I1, I2)[q]); s.quad(r2[a], r2[b], r3[b], r3[a], (I0, I1, I2)[q]); s.quad(r3[a], r3[b], r4[b], r4[a], (I1, I2, I3)[q])
s.fan(r4, s.v(*P(*(c + (1, 2)), 21)), PALE); s.cap(back[::-1], SEAM)
# the rim plates of horn under the sill, a seam between them, each worn pale below
s.part('rim', 161, priority=10); U = [-43, -15, 13, 40]; top = [-24, -25, -26, -27]; low = [-38, -43, -44, -38]
for k in range(3):
    u0, u1 = U[k] + .8, U[k + 1] - .8; t0, t1, l0, l1 = top[k] + 1, top[k + 1] + 1, low[k], low[k + 1]; mid = lambda a, b, f: a + (b - a) * f; w0 = 1.
    T, M, B = [s.pts([P(u0, a, w), P(u1, b, w)]) for a, b, w in ((t0, t1, w0 + 1), (mid(t0, l0, .55), mid(t1, l1, .55), w0 + 2.5), (l0, l1, w0 + 1.5))]; Z, Y = s.pts([P(u0, t0, -6), P(u1, t1, -6)]), s.pts([P(u0, l0, -4), P(u1, l1, -4)])
    s.quad(T[0], T[1], M[1], M[0], K2 if k != 1 else K3); s.quad(M[0], M[1], B[1], B[0], K3 if k != 1 else HO); s.quad(B[0], B[1], Y[1], Y[0], HO); s.quad(Y[0], Y[1], Z[1], Z[0], K1)
    for i, f in ((0, 1), (1, 0)): e = [Z[i], T[i], M[i], B[i], Y[i]]; m_ = e[2]; [s.tri(*( (x, y, m_) if f else (y, x, m_)), K1) for x, y in ((e[0], e[1]), (e[3], e[4]), (e[4], e[0]))]
s.part('strap', 161, priority=10)
for u in (17, -19): o = [P(u + 4, 24, -4), P(u + 4, 4, -12), P(u + 4, -18, -5)]; q = [P(u - 4, 24, -4), P(u - 4, 4, -12), P(u - 4, -18, -5)]; a, b = s.pts(o), s.pts(q); [(s.quad(a[k], a[k + 1], b[k + 1], b[k], LEATHER), s.quad(b[k], b[k + 1], a[k + 1], a[k], LEATHER2)) for k in range(2)]
m = s.finish()
for x in 'mf': m.save(f'shield-{x}.bin')
lay(m, REF).save('shield-i.bin'); print(len(s.F), 'faces')
