"""Vigil: a mage's cloth outfit. The one idea: the wearer is a candle: a fat candle on the hat, and its wax run down over them.
Hat authored whole; top on Infinity's mesh with an authored wax capelet (labels copied from Virtus's mantle); bottom on Infinity's."""
import numpy as np
from osrskit.gear import Donor, ladder, skirt
from osrskit.sculpt import Skin
from osrskit.colour import hsl

exec(open('paints.py').read())


def P(s, x, u, b, label=None):
    return s.v(int(round(x)), int(round(u)), int(round(b)), label) if label is not None else s.v(int(round(x)), int(round(u)), int(round(b)))


def round_ring(s, th, rx, rz, up, c=(0, 0, -5), label=None):
    """points round the head; th 0 = front, growing toward +x. up, rx, rz: numbers or one for each angle."""
    n = len(th); a = lambda v: np.broadcast_to(np.array(v, float), (n,))
    return [P(s, c[0] + r * np.sin(t), u, c[2] - q * np.cos(t), label) for t, r, q, u in zip(th, a(rx), a(rz), a(up))]


def join(s, A, B, col, flip=False):
    n = len(A)
    for i in range(n):
        j = (i + 1) % n; c = col(i) if callable(col) else col
        if flip: s.quad(A[j], A[i], B[i], B[j], c, i % 2)
        else: s.quad(A[i], A[j], B[j], B[i], c, i % 2)


def fan_in(s, A, tip, col):
    n = len(A)
    for i in range(n): s.tri(A[i], A[(i + 1) % n], tip, col(i) if callable(col) else col)


def hat():
    s = Skin(); s.part('hat', 1)
    N = 16; th = np.arange(N) * 2 * np.pi / N
    front = np.cos(th)                                                   # +1 at the front
    tilt = lambda base: base + 3.5 * front                               # the front of the brim is turned up off the face
    # the felt brim: under side out to the edge, top side back in
    u0 = round_ring(s, th, 11, 12, 186 + 2 * front)
    u1 = round_ring(s, th, 25, 26, tilt(185) - 1)
    t1 = round_ring(s, th, 25, 26, tilt(187.5))
    t0 = round_ring(s, th, 10.5, 11.5, 191 + 1.5 * front)
    join(s, u0, u1, ROBE[0]); join(s, u1, t1, lambda i: BRASS[2] if i % 2 else BRASS[1]); join(s, t1, t0, lambda i: ROBE[2] if i % 4 else ROBE[3])
    # wax spilled on the brim: an uneven collar round the candle's foot, with tongues to the edge
    reach = np.array([13, 14, 22, 23, 15, 14, 21, 22, 15, 14, 24, 24, 15, 13, 19, 19], float)
    w1 = round_ring(s, th, reach, reach + 1, tilt(188.8) - (reach - 13) * .12)
    w0 = round_ring(s, th, 10, 11, 195)
    join(s, w1, w0, WAX[3])
    # drips over the edge
    for i, long in ((3, 7), (6, 10), (10, 8), (13, 5)):
        t = th[i]; r = 25.6; x, b = r * np.sin(t), -5 - 26 * np.cos(t); u = tilt(187.5)[i] + .5
        dx, db = 3 * np.cos(t), 3 * np.sin(t)
        a = P(s, x - dx, u, b - db); c = P(s, x + dx, u, b + db); o = P(s, x * 1.09, u - long * .6, -5 + (b + 5) * 1.09); e = P(s, x, u - long, b)
        for f in ((a, o, c), (a, e, o), (o, e, c)): s.tri(*f, WAX[2])
    # the candle: ridges are the drips that run down its sides
    M = 12; ph = np.arange(M) * 2 * np.pi / M + .26
    ridge = lambda on, amt: np.array([amt if i in on else 0 for i in range(M)], float)
    rows = [(190, 11, {}, 0, (0, -5)), (199, 9.6, {1, 7, 10}, 2.2, (0, -5)), (203, 9.4, {1, 4, 7, 10}, 2.4, (0, -5)),
            (212, 8.8, {4, 10}, 2.2, (0, -4.5)), (219, 8.8, {4}, 1.5, (0.5, -4))]
    R = []
    for u, r, on, amt, (cx, cz) in rows:
        rr = r + ridge(on, amt); R.append(round_ring(s, ph, rr, rr, u, (cx + (u - 190) * .1, 0, cz)))
    lip = np.array([223, 221, 218, 219, 225, 224, 219, 217, 220, 223, 221, 224], float)
    R.append(round_ring(s, ph, 8, 8, lip, (3.9, 0, -4)))
    for k, (A, B) in enumerate(zip(R, R[1:])):
        join(s, A, B, WAX[[2, 2, 3, 3, 3][k]])
    inner = round_ring(s, ph, 5.5, 5.5, 217, (3.9, 0, -4)); join(s, R[-1], inner, WAX[4]); fan_in(s, inner, P(s, 3.9, 216, -4), WAX[1])
    # wick and flame
    Q = np.arange(4) * np.pi / 2
    w = round_ring(s, Q, 1.6, 1.6, 216, (4, 0, -4)); fan_in(s, w, P(s, 4, 224, -4), WICK)
    f0 = round_ring(s, Q, 2, 2, 222, (4, 0, -4)); f1 = round_ring(s, Q, 5.5, 5.5, 228, (4.3, 0, -4)); f2 = round_ring(s, Q, 3, 3, 234, (4.8, 0, -3))
    join(s, f0, f1, FLAME[1]); join(s, f1, f2, FLAME[0]); fan_in(s, f2, P(s, 6, 242, -2), FLAME[0]); fan_in(s, f0[::-1], P(s, 4, 221, -4), FLAME[2])
    g = round_ring(s, Q, 2.6, 2.6, 227, (4, 0, -6.5)); fan_in(s, g, P(s, 4.2, 232, -7), FLAME[2])
    return s


# ---- the wax over the shoulders: (angle in degrees from the front, how far down it runs)
# the wax that has run over the edge of the capelet: (degrees from the front, half width, how low it hangs, how far out)
DRIPS = [(12, 4.6, 129, 0), (42, 3.6, 137, 0), (70, 3, 143, 0), (100, 3.6, 139, 0), (164, 5.5, 127, 0), (206, 3.4, 141, 0), (262, 3, 147, 0), (322, 4.2, 140, 0)]


def capelet(sex):
    v = Donor(26243, sex)
    g = v.verts(label=(21, 25, 59, 60, 8), where=lambda Q: Q[:, 1] > 128)
    Q, L = v.P[g], v.L[g]
    lab = lambda x, u, b: int(L[np.argmin((((Q - (x, u, b)) * (1, 1, 1.2)) ** 2).sum(1))])
    s = Skin(); s.part('wax', 8)
    w = 1. if sex == 'm' else .93; dn = 0 if sex == 'm' else -1
    N = 16; th = np.arange(N) * 2 * np.pi / N + np.radians(0)
    sx, cz = np.sin(th), np.cos(th)
    V = lambda x, u, b: P(s, x, u + dn, b, lab(x, u + dn, b))

    def at(t, rx, rzf, rzb, u, out=0.0):
        c = np.cos(t); rz = rzf if c > 0 else rzb
        lop = 1 + .09 * np.sin(t)
        return ((rx * (lop if rx > 25 else 1) + out) * w * np.sin(t), u, -(rz + out) * np.sign(c) * abs(c) ** .7)
    ring = lambda rx, rzf, rzb, up: [V(*at(th[i], rx, rzf, rzb, np.broadcast_to(np.array(up, float), th.shape)[i])) for i in range(N)]
    wave = np.where(np.arange(N) % 2, 1.0, -1.0)
    neck = ring(9, 9, 8, 164 + 1 * (cz < 0))
    top = ring(23, 13.5, 12.5, 164.5 - 4 * np.abs(cz))
    low = ring(34, 16.5, 15.5, 155.5 - 2.5 * np.abs(cz) + wave * .5)
    under = ring(32, 14.5, 13.5, 152 - 2.5 * np.abs(cz) + wave * .5)
    join(s, neck, top, WAX[2])
    join(s, top, low, WAX[3])
    join(s, low, under, WAX[1])
    for deg, half, lo, _ in DRIPS:
        t = np.radians(deg); c = np.cos(t)
        side = abs(np.sin(t))
        rx, rzf, rzb = 33, 16, 15
        tang = np.array([np.cos(t), 0, np.sin(t)])
        top_u = 154 - 2 * abs(c)
        def pt(across, u, out):
            x, _, b = at(t, rx - (top_u - u) * .55, rzf - (top_u - u) * .12, rzb - (top_u - u) * .12, u, out)
            p = np.array([x, u, b]) + tang * across
            return V(*p)
        m = lo + 4.5
        edge = [pt(-half - 1.2, top_u, .2), pt(-half * .55, m + (top_u - m) * .45, .6), pt(-half, m, .6), pt(-half * .55, lo + .5, .6),
                pt(half * .55, lo + .5, .6), pt(half, m, .6), pt(half * .55, m + (top_u - m) * .45, .6), pt(half + 1.2, top_u, .2)]
        belly = pt(0, m + .5, 3.0)
        mid = pt(0, top_u + .5, .8)
        for i in range(7): s.tri(edge[i + 1], edge[i], belly, WAX[4] if i in (2, 3) else WAX[3] if i < 4 else WAX[2])
        s.tri(edge[0], mid, belly, WAX[3]); s.tri(mid, edge[7], belly, WAX[3])
    return s


def body(sex):
    d = Donor(6916, sex)
    d.paint(d.near(), ROBE[2])
    d.paint(d.near(label=(8, 4)) & d.near(where=lambda c: np.abs(c[:, 0]) > 9), ROBE[1])
    arm = d.near(where=lambda c: np.abs(c[:, 0]) > 20)
    d.paint(arm & d.near(up=(100, 113)), WAX[4]); d.paint(arm & d.near(up=(115, 129)), ROBE[1])
    up = 0 if sex == 'm' else -3
    d.add(capelet(sex), 'own', priority=10)
    return d


# the skirt, second version: one skin round both legs, shut below (gear.skirt), eight rows of twenty points; labels of a Virtus robe. A run of wax is a pair of points close together whose faces are wax.
#        angle from the front: three folds between runs; each run is (its middle, how far down)
RUNS = [(14, 74), (75, 91), (176, 69), (262, 84), (318, 90)]; W = {14: 9, 75: 5, 176: 8, 262: 6, 318: 6}          # W: half its width in degrees
AT = sorted([m + s for m, _ in RUNS for s in (-W[m], W[m])] + [40, 56, 98, 118, 138, 156, 196, 216, 236, 290])
RUN = {AT.index(m - W[m]): low for m, low in RUNS}                                  # the point its strip begins at
N = len(AT); FOLD = [1 if k % 2 else 0 for k in range(N)]                        # out and in by turns: deeper toward the hem
POOL = [22, 20, 27, 41, 43, 24, 21, 30, 24, 20, 24, 38, 45, 26, 21, 23, 35, 37, 22, 20]          # how high the pooled wax stands
HEM = [15, 12, 13, 18, 14, 12, 17, 13, 12, 16, 17, 12, 14, 19, 15, 12, 13, 18, 16, 12]


def legs(sex):
    fold = lambda w, deep: [w + (deep if f else -deep) for f in FOLD]
    drip = [98 if i % 2 else 96 for i in range(N)]
    for i, low in RUN.items(): drip[i], drip[i + 1] = low, low + 1
    wide = lambda u: np.interp(u, (47, 60, 97, 103), (24.5, 21.5, 16.5, 15)); fr = lambda u: np.interp(u, (47, 60, 97, 103), (16, 14.5, 12.5, 11.5)); ba = lambda u: np.interp(u, (47, 60, 97, 103), (20, 17, 13, 12))
    on = [.9 if i in RUN or i - 1 in RUN else 0 for i in range(N)]
    rows = [(114, 13, 8, 8), (107, 15, 11.5, 11), (103, 15.4, 12, 12), (drip, wide(drip) + on, fr(drip) + on, ba(drip) + on), (60, fold(21.5, .8), fold(14.5, .6), fold(17, .8)), (47, fold(24.5, 1.2), fold(16, .8), fold(20, 1.2)),
            (POOL, fold(28, 1.4), fold(18, 1), fold(24, 1.4)), ([h + 4 for h in HEM], fold(31, 1.6), fold(20.5, 1.2), fold(27, 1.6)), (HEM, fold(30.5, 1.6), fold(20, 1.2), fold(26.5, 1.6))]

    def col(r, i):
        if r == 0: return ROBE[1]
        if r == 1: return BRASS[2] if i % 3 else BRASS[1]
        if r == 2: return WAX[3] if i in RUN else ROBE[1]
        if r == 6: return WAX[3] if i % 3 else WAX[2]
        if r == 7: return WAX[1]
        return ROBE[[2, 1][i % 2] + (1 if i % 5 == 2 else 0)] if r < 5 else ROBE[[1, 0][i % 2] + (1 if i % 5 == 2 else 0)]
    s = skirt(rows, col, angles=AT, dark=hsl(44, 3, 6)); s.part('drop', 41, priority=1)
    for i, low in RUN.items():                                                    # each run ends in a drop, a low pyramid lying on the cloth
        t = np.radians((AT[i] + AT[i + 1]) / 2); u0 = low - 1; rz = (fr if np.cos(t) > 0 else ba)

        def pt(across, u, out):
            x = (wide(u) + out) * np.sign(np.sin(t)) * abs(np.sin(t)) ** .85; b = -(rz(u) + out) * np.sign(np.cos(t)) * abs(np.cos(t)) ** .85
            return P(s, x + across * np.cos(t), u, b + across * np.sin(t))
        rim = [pt(-3.4, u0 + 2, .6), pt(0, u0 - 6, .8), pt(3.4, u0 + 2, .6), pt(0, u0 + 7, .8)]; apex = pt(0, u0, 3.6)
        for k in range(4): s.tri(rim[k], rim[(k + 1) % 4], apex, WAX[4] if k > 1 else WAX[2])
    d = Donor(26245, sex); d.clear(); d.add(s, 'own', priority='own', like='skirt')
    return d


for sex in 'mf':
    h = Donor(6918, sex).clear(); h.add(hat(), 'own', priority=6)
    if sex == 'f': h.scale(h.verts(label=1), (0, 178, -5), (.93, .93, .9))
    for n, d in (('head', h), ('body', body(sex)), ('legs', legs(sex))):
        d.save(f'{n}-{sex}.bin')
        if sex == 'm': d.save_inventory(f'{n}-i.bin')


# the inventory body and skirt: the worn mesh about its own middle (save_inventory, laying it as the donor's lies, sank the capelet into the chest)
import numpy as np
from osrskit.model import Model
for n in ('body', 'legs'):
    m = Model.load(f"{n}-m.bin"); m.d['priorities'] = None; m.d['priority'] = 0; V = m.V.astype(float); m.V = np.round(V - (V.max(0) + V.min(0)) / 2).astype(m.V.dtype); m.save(f'{n}-i.bin')
