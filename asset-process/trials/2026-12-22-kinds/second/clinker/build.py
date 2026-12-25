"""Clinker: a man-at-arms in the boards of his own boat. The helm is a skiff keel up, cut to a morion's shape; the breast is her bow.
Two paints, grey boards and sail barked red, and tar where boards meet; one thing stands off the outline: the hull on his head. Body and legs on Dragonstone's meshes, their gems and crest gone."""
import numpy as np
from osrskit.gear import Donor, ladder
from osrskit.sculpt import Skin
BOARD = ladder(7, 1, (20, 27, 34, 41, 48, 56)); SAIL = ladder(2, 4, (9, 13, 18, 23)); TAR = ladder(5, 1, (5, 8, 11, 15, 20)); PIT = TAR[0]
G = [(-33, 0, 193), (-27, 6, 189), (-17, 13, 185.5), (-6, 16, 184), (6, 15, 184.5), (15, 9, 187), (21, 0, 190)]          # her rail from bow to stern: back, half breadth, height
K = [(-34, 199), (-26, 204), (-16, 206), (-5, 206), (6, 205), (15, 201), (22, 195)]          # her keel over it

G = [(z, w, u - 1) for z, w, u in G]; K = [(z, u - 3) for z, u in K]          # as low on the head as the slot allows


def helm():
    s = Skin(); s.part('shell', 1); B = BOARD
    N = [s.v(7, 164, -8, 2), s.v(7, 165, 4, 2), s.v(-7, 165, 4, 2), s.v(-7, 164, -8, 2)]
    J = s.cut([(0, 164, -18), (3, 165, -17), (8, 168, -12), (10, 169, -5), (11, 167, 2), (7, 166, 6), (0, 165, 7)])
    E = s.cut([(0, 167, -20), (3, 168, -19), (9, 171, -13), (11, 171, -5), (12, 169, 2), (7, 168, 7), (0, 167, 8)])
    M = s.cut([(0, 178, -21), (3, 177, -20), (9, 178, -14), (11, 178, -6), (11, 177, 2), (6, 176, 5), (0, 176, 6)])
    U = s.cut([(0, 184, -20), (3, 183, -19), (9, 183, -14), (11, 183, -6), (11, 183, 2), (6, 183, 5), (0, 183, 6)])
    s.bridge(N, J, PIT); s.between(J, E, [TAR[3], TAR[3], TAR[2], TAR[3], TAR[3], TAR[4]]); s.between(E, M, [B[3], B[2], TAR[4], TAR[3], TAR[4], TAR[3]])
    s.between(M, U, [B[3], PIT, PIT, TAR[3], TAR[2], TAR[3]])          # the slot is what the rail leaves open
    s.part('hull', 1); n = len(G)
    for sd in (1, -1):
        def row(t, out=0.):          # t 0 at the rail, 1 at the keel; a hull is full below and hollow near the ends
            R = []
            for (z, w, u), (kz, ku) in zip(G, K): R.append(s.v(sd * (w * (1 - t) ** .62 + out * (w > 0)), u + (ku - u) * t ** .9, z + (kz - z) * t))
            return R
        rail, under, rows = row(0, 1.4), None, []
        inner = [s.v(sd * max(0, w - 3), u + 1, z * .86) for z, w, u in G]
        q = lambda a, b, cols: [s.quad(*((a[i], a[i + 1], b[i + 1], b[i]) if sd > 0 else (a[i], b[i], b[i + 1], a[i + 1])), cols[i] if isinstance(cols, list) else cols) for i in range(n - 1)]
        q(inner, rail, TAR[1])          # underside of the rail
        lo = rail
        for k, (t, c) in enumerate(((.13, None), (.40, 2), (.70, 3), (1., 4))):
            hi = row(t, 0 if t < 1 else 0)
            if c is None: q(lo, hi, TAR[3]); lo = hi; continue          # the rail itself, tarred
            q(lo, hi, [B[c - (i in (0, 5)) + (i == 2)] for i in range(n - 1)])
            if t < 1: step = row(t, -1.6); q(hi, step, TAR[1]); lo = step          # each board laps over the next: a dark step
    w_ = s; s = Skin(); s.part('keel', 1); top = [(z, u + 4 + 4 * (i == 0) + 1.5 * (i == 1)) for i, (z, u) in enumerate(K)]          # keel and stem: one timber that stands up at the bow
    L = {sd: ([s.v(sd * 1.6, u - 1, z) for z, u in K], [s.v(sd * 1.6, u, z - 2 * (i == 0)) for i, (z, u) in enumerate(top)]) for sd in (1, -1)}
    for sd in (1, -1):
        a, b = L[sd]
        for i in range(n - 1): s.quad(*((a[i], a[i + 1], b[i + 1], b[i]) if sd > 0 else (a[i], b[i], b[i + 1], a[i + 1])), TAR[2 + (i % 2)])
    a, b = L[1][1], L[-1][1]
    for i in range(n - 1): s.quad(a[i], a[i + 1], b[i + 1], b[i], TAR[4])
    s.quad(L[1][0][0], L[1][1][0], L[-1][1][0], L[-1][0][0], TAR[4]); s.quad(L[-1][0][-1], L[-1][1][-1], L[1][1][-1], L[1][0][-1], TAR[2]); return w_, s


def body(sex):
    d = Donor(24037, sex); f = {k: d.near(colour_is=t) for k, t in dict(teal=lambda h, s, l: h in (35, 36), gem=lambda h, s, l: h in (49, 50), dark=lambda h, s, l: h == 0, steel=lambda h, s, l: h == 42, red=lambda h, s, l: h == 10).items()}
    d.ramp(lambda *c: True, BOARD[1:5], f['teal']); d.ramp(lambda *c: True, BOARD[2:4], f['gem']); d.ramp(lambda *c: True, TAR, f['dark'] & ~d.near(label=(21, 25))); q = d.cen; g = q[f['gem'] & d.near(label=(21, 25))]; frame = f['dark'] & d.near(label=(21, 25)) & (np.linalg.norm(q[:, None] - g[None], axis=2).min(1) < 7.5); d.ramp(lambda *c: True, TAR[1:4], f['dark'] & d.near(label=(21, 25)) & ~frame); d.paint(frame | f['gem'] & d.near(label=(21, 25)), BOARD[3]); d.ramp(lambda *c: True, SAIL[1:], f['steel']); d.ramp(lambda *c: True, SAIL, f['red'])
    q = d.cen; g = q[f['gem'] & d.near(label=8)]; d.paint((f['dark'] | f['gem']) & d.near(label=8, front=True) & (np.linalg.norm(q[:, None] - g[None], axis=2).min(1) < 8), BOARD[3]); ridge = d.verts(label=8, where=lambda P: (np.abs(P[:, 0]) < 4) & (P[:, 2] < -8) & (P[:, 1] > 120)); d.move(ridge, back=-3)          # her stem
    wood = lambda front: d.near(label=8, front=front, colour_is=lambda h, s, l: h == 7) & (d.pri == 3); n0 = len(d.P)
    d.slice((0, 0, 0), (1, 0, 0), wood(True)); d.slice((0, 0, 0), (1, 0, 0), wood(False))
    for front in (True, False):
        for sd in (1, -1):
            for i, h in enumerate((128, 145)):          # laps, rising to the stem as a bow's do
                side = wood(front) & (d.cen[:, 0] * sd > 0); d.band((0, h if front else h - 2, 0), (sd * (.34 if front else .16), 1, 0), 2.2, TAR[3], side)
    m = wood(True); q = d.cen
    for sd in (1, -1): d.band((sd * 1.6, 0, 0), (-sd, 0, 0), 1.6, TAR[3], d.near(label=8, front=True, colour_is=lambda h, s, l: h in (5, 7)) & (d.pri == 3) & (d.cen[:, 1] > 118) & (d.cen[:, 0] * sd > 0))
    d.tidy(n0); return d


def legs(sex):
    d = Donor(24040, sex); f = {k: d.near(colour_is=t) for k, t in dict(teal=lambda h, s, l: h in (35, 36), gem=lambda h, s, l: h in (49, 50), dark=lambda h, s, l: h == 0, steel=lambda h, s, l: h == 42).items()}
    d.ramp(lambda *c: True, BOARD[1:5], f['teal']); d.ramp(lambda *c: True, BOARD[2:4], f['gem']); d.ramp(lambda *c: True, SAIL, f['dark']); d.ramp(lambda *c: True, BOARD[:2], f['steel']); return d


for sex in 'mf':
    h = Donor(26382, sex).clear(); [h.add(part, 'own', priority=6 + i) for i, part in enumerate(helm())]
    if sex == 'f': h.scale(h.verts(label=1), (0, 178, -5), (.93, .95, .9))
    for n, d in (('head', h), ('body', body(sex)), ('legs', legs(sex))):
        d.save(f'{n}-{sex}.bin')
        if sex == 'm': d.save_inventory(f'{n}-i.bin')
