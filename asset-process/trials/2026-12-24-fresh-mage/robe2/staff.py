"""The Vigil candlestick: a church candlestick carried as a staff. Authored whole up the shaft from the hand (up 0), then held as the
Sanguinesti staff is held."""
import numpy as np
from osrskit.gear import bind_like, ladder, lay_flat
from osrskit.sculpt import Skin
from osrskit.colour import hsl

exec(open('paints.py').read())
REF = 22323
WOOD = ladder(5, 3, (12, 18, 24, 30))


INV = False      # the inventory staff is shorter and stouter with a larger head, as the real ones are


def fit(x, u, b):
    u = u + 14 if u >= 62 else u      # the head stands clear above the hat
    if not INV: return x, u, b
    k = 1.7 if u < 101 else 2.1
    return x * k, (u * .5 if u < 88 else 44 + (u - 88) * 1.15), b * k


def V(s, x, u, b):
    x, u, b = fit(x, u, b); return s.v(int(round(x)), int(round(u)), int(round(b)))


def rr(s, th, r, up, c=(0, 0, 0)):
    if INV and np.ndim(up) == 1: up = np.full(len(th), 110.0)
    if INV and np.ndim(r) == 1 and np.max(r) < 12: r = float(np.min(r))
    n = len(th); a = lambda v: np.broadcast_to(np.array(v, float), (n,))
    return [V(s, c[0] + q * np.sin(t), u, c[2] - q * np.cos(t)) for t, q, u in zip(th, a(r), a(up))]


def join(s, A, B, col):
    n = len(A)
    for i in range(n):
        j = (i + 1) % n; s.quad(A[i], A[j], B[j], B[i], col(i) if callable(col) else col, i % 2)


def fan(s, A, tip, col):
    for i in range(len(A)): s.tri(A[i], A[(i + 1) % len(A)], tip, col(i) if callable(col) else col)


def staff(worn=True):
    s = Skin(); s.part('staff', 50, priority=10)
    six = np.arange(6) * np.pi / 3
    # one turned shaft: foot, grip, knops, the stem under the dish
    rows = [(-54, 2), (-49, 6), (-44, 2.6), (-12, 3), (-8, 4.4), (8, 4.4), (12, 2.8), (42, 3), (48, 7.5), (54, 2.6), (66, 2.8), (74, 9)]
    cols = [BRASS[1], BRASS[2], WOOD[1], BRASS[2], ROBE[2], BRASS[2], WOOD[2], BRASS[1], BRASS[3], WOOD[1], BRASS[2]]
    R = [rr(s, six, r, u) for u, r in rows]; fan(s, R[0][::-1], V(s, 0, -60, 0), BRASS[1])
    for a, b, c in zip(R, R[1:], cols): join(s, a, b, c)
    # the dish
    th = np.arange(12) * np.pi / 6
    d0 = rr(s, th, 8, 74); d1 = rr(s, th, 17, 80); d2 = rr(s, th, 17, 83); d3 = rr(s, th, 13, 81)
    join(s, rr(s, th, 6, 73), d0, BRASS[0]); join(s, d0, d1, lambda i: BRASS[1] if i % 2 else BRASS[2]); join(s, d1, d2, BRASS[3]); join(s, d2, d3, BRASS[2])
    # wax in the dish, running over its lip
    reach = np.array([13, 19, 13, 13, 14, 20, 14, 13, 18, 13, 13, 14], float) if not INV else np.full(12, 13.0)
    w1 = rr(s, th, reach, 84); w0 = rr(s, th, 8, 89); join(s, d3, w1, WAX[2]); join(s, w1, w0, WAX[3])
    for i, long in (() if INV else ((1, 17), (5, 24), (8, 11))):
        t = th[i]; x, b = np.sin(t), -np.cos(t); tx, tb = np.cos(t), np.sin(t)
        W = lambda out, across, u: V(s, x * out + tx * across, u, b * out + tb * across)
        top_l, top_r = W(17.5, -4, 84), W(17.5, 4, 84); low_l, low_r = W(18, -3, 83 - long), W(18, 3, 83 - long)
        belly = W(21.5, 0, 84 - long * .72); tip = W(18, 0, 80 - long); mid = W(19, 0, 86)
        ring = [top_l, low_l, tip, low_r, top_r, mid]
        for k in range(6): s.tri(ring[(k + 1) % 6], ring[k], belly, WAX[3])
    # the candle, its own drips as ridges
    M = 10; ph = np.arange(M) * 2 * np.pi / M + .2
    ridge = lambda on, a: np.array([a if i in on else 0 for i in range(M)], float)
    C = [rr(s, ph, 8.5, 87), rr(s, ph, 7.4 + ridge({1, 6, 8}, 2), 95), rr(s, ph, 7.2 + ridge({1, 3, 6}, 2), 99), rr(s, ph, 6.8 + ridge({3}, 1.8), 108),
         rr(s, ph, 6.6, np.array([112, 110, 107, 108, 113, 112, 108, 106, 109, 112], float))]
    for k, (a, b) in enumerate(zip(C, C[1:])): join(s, a, b, WAX[[2, 3, 3, 3][k]])
    inner = rr(s, ph, 4.5, 106); join(s, C[-1], inner, WAX[4]); fan(s, inner, V(s, 0, 105, 0), WAX[1])
    Q = np.arange(4) * np.pi / 2
    w = rr(s, Q, 1.4, 105); fan(s, w, V(s, 0, 112, 0), WICK)
    f0 = rr(s, Q, 1.8, 111); f1 = rr(s, Q, 6, 118); f2 = rr(s, Q, 3.2, 125, (.8, 0, 0))
    join(s, f0, f1, FLAME[1]); join(s, f1, f2, FLAME[0]); fan(s, f2, V(s, 2, 134, 1), FLAME[0]); fan(s, f0[::-1], V(s, 0, 110, 0), FLAME[2])
    g = rr(s, Q, 3, 117, (0, 0, -3)); fan(s, g, V(s, 0, 123, -5), FLAME[2])
    return s


m = staff().finish()
for x in 'mf':
    bind_like(m, REF, (0, 0, 0), x, axes=((0, 1, 0), (0, 0, -1))).save(f'staff-{x}.bin')
INV = True
lay_flat(staff().finish()).save('staff-i.bin')
