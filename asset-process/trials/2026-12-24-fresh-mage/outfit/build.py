"""Vigil: a mage's cloth outfit. The one idea: the wearer is a candle: a fat candle on the hat, and its wax run down over them.
Hat authored whole; top on Infinity's mesh with an authored wax capelet (labels copied from Virtus's mantle); bottom on Infinity's."""
import numpy as np
from osrskit.gear import Donor, ladder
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


# the skirt, authored: (up, half width, front depth, back depth). Labels come from Virtus's skirt, vertex by nearest vertex.
# Her hem hangs higher and her waist is wider behind: her own numbers.
SKIRT = {'m': dict(waist=(113, 13.5, 11, 9.5), belt=(108, 14.5, 12, 11), hip=(97, 17, 13, 14), knee=(58, 19.5, 15, 15), shin=(30, 23, 17, 17.5), low=(8, 27.5, 20, 21), floor=(-3, 31, 23, 24)),
         'f': dict(waist=(113, 13, 9.5, 12), belt=(108, 14.5, 10.5, 14), hip=(97, 17, 12.5, 15), knee=(60, 19.5, 14.5, 15), shin=(40, 23, 15.5, 17), low=(25, 27.5, 17, 20), floor=(16, 31, 19, 23))}
NS = 24
# wax running from the belt: {step round the waist: how far down}; two neighbours alike make one rounded run. Step 0 is the front, 6 the wearer's +x.
RUNS = {23: 72, 0: 72, 3: 92, 4: 92, 11: 80, 12: 80, 16: 96}
# the pooled hem: how high the wax stands, above the floor, at each step
POOL = [9, 8, 8, 23, 24, 9, 8, 13, 9, 28, 29, 10, 8, 8, 18, 19, 8, 9, 31, 30, 10, 8, 16, 9]


def skirt(sex, donor):
    Q, L = donor.P.copy(), donor.L.copy()
    lab = lambda x, u, b: int(L[np.argmin((((Q - (x, u, b)) * (1, 1.3, 1)) ** 2).sum(1))])
    s = Skin(); s.part('skirt', 41)
    th = np.arange(NS) * 2 * np.pi / NS; sx, cz = np.sin(th), np.cos(th); K = SKIRT[sex]; floor = K['floor'][0]

    def at(i, up, rx, zf, zb, turn=0.0):
        c, q = np.cos(th[i] + turn), np.sin(th[i] + turn); rz = zf if c > 0 else zb
        x = rx * np.sign(q) * abs(q) ** .85; b = -rz * np.sign(c) * abs(c) ** .85 - 1
        return P(s, x, up, b, lab(x, up, b))
    ring = lambda key, out=0.0: [at(i, K[key][0], K[key][1] + out, K[key][2] + out, K[key][3] + out) for i in range(NS)]

    def between(up):
        """radii of the skirt at height up, read off the rows above"""
        rows = sorted(K.values()); u = [r[0] for r in rows]
        return [np.interp(up, u, [r[k] for r in rows]) for k in (1, 2, 3)]
    waist, belt = ring('waist'), ring('belt')
    drip = []
    for i in range(NS):
        u = RUNS.get(i, 105 if i % 2 else 103) + (0 if sex == 'm' else 3)
        rx, zf, zb = between(u)
        turn = 0.0 if i not in RUNS else np.radians(5) * (1 if (i + 1) % NS in RUNS else -1)
        drip.append(at(i, u, rx + .4, zf + .4, zb + .4, turn))
    hip = [at(i, 66 if sex == 'm' else 68, *between(66 if sex == 'm' else 68)) for i in range(NS)]
    edge = []
    for i in range(NS):
        u = floor + POOL[i] * (1 if sex == 'm' else .85); rx, zf, zb = between(u); edge.append(at(i, u, rx + .5, zf + .5, zb + .5))
    lip = [at(i, floor + 3, *[v + .7 for v in between(floor + 3)]) for i in range(NS)]
    foot = ring('floor')

    def rows(A, B, col):
        for i in range(NS):
            j = (i + 1) % NS; c = col(i, j) if callable(col) else col
            s.quad(B[i], B[j], A[j], A[i], c, i % 2)
    rows(waist, belt, BRASS[1])
    rows(belt, drip, lambda i, j: WAX[4] if (i in RUNS or j in RUNS) else ROBE[2])
    rows(drip, hip, lambda i, j: ROBE[3] if i % 6 in (1, 2) else ROBE[2])
    rows(hip, edge, lambda i, j: ROBE[3] if i % 6 in (1, 2) else ROBE[1])
    rows(edge, lip, WAX[4])
    rows(lip, foot, WAX[3])

    def drop(step, up, wide=4.6, tall=6.5):
        t = 2 * np.pi * step / NS; rx, zf, zb = between(up); rz = zf if np.cos(t) > 0 else zb
        def pt(across, u, out):
            x = (rx + out) * np.sign(np.sin(t)) * abs(np.sin(t)) ** .85; b = -(rz + out) * np.sign(np.cos(t)) * abs(np.cos(t)) ** .85 - 1
            x, b = x + across * np.cos(t), b + across * np.sin(t)
            return P(s, x, u, b, lab(x, u, b))
        rim = [pt(-wide, up + 1, .5), pt(0, up - tall, .8), pt(wide, up + 1, .5), pt(0, up + tall + 1, .2)]
        apex = pt(0, up, 3.8)
        for i in range(4): s.tri(rim[(i + 1) % 4], rim[i], apex, WAX[4] if i < 2 else WAX[3])
    lift = 0 if sex == 'm' else 3
    for step, low in ((23.5, 72), (3.5, 92), (11.5, 80), (16, 96)): drop(step, low + lift)
    return s


def legs(sex):
    d = Donor(26245, sex); s = skirt(sex, d); d.clear(); d.add(s, 'own', priority=1, lining=(ROBE[0], 0))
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
