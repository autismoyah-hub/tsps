"""The Unshorn's drop: his own horns on a black mask with a roll of his fleece round it, and a bit of the field still on top. The helm is fresh3's (another maker's Unshorn, the same morning: shape, fit, the whole build);
mine are the colours of my ram, the sod on the crown and a closer crown for the woman."""
import numpy as np
from osrskit.gear import Donor
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h

LEATHER = [h(6, 1, 9), h(6, 1, 16), h(6, 1, 23), h(6, 1, 28)]
WOOL = [h(7, 1, 50), h(7, 1, 62), h(7, 1, 76)]
HORN = [h(6, 2, 30), h(7, 2, 42), h(7, 2, 50), h(7, 2, 62)]
SOD = [h(14, 5, 21), h(14, 5, 26)]
PIT, EYE = h(5, 2, 4), h(8, 3, 80)


def horn(s, pts, r, cols, n=6):
    rings = []
    for i, (p, q) in enumerate(zip(pts[:-1], r)):
        d = np.array(pts[i + 1], float) - pts[max(i - 1, 0)]; rings.append(s.ring(p, q, q * .86, n, axis=d, turn=15))
    s.cap(rings[0], cols[0])
    for a, b, c in zip(rings, rings[1:], cols): s.between(a, b, c, both=False)
    s.fan(rings[-1], pts[-1], cols[-1])


def helm():
    s = Skin(); s.part('shell', 1); L = LEATHER
    N = [s.v(7, 164, -8, 2), s.v(7, 165, 4, 2), s.v(-7, 165, 4, 2), s.v(-7, 164, -8, 2)]
    J = s.cut([(0, 164, -18), (3, 165, -17), (8, 168, -12), (10, 169, -5), (11, 167, 2), (7, 166, 6), (0, 165, 7)])
    E = s.cut([(0, 166, -19), (3, 167, -18), (8, 170, -13), (11, 171, -5), (12, 169, 2), (7, 168, 7), (0, 167, 8)])
    M = s.cut([(0, 172, -21), (3, 173, -20), (9, 175, -13), (11, 175, -6), (10, 174, 1), (6, 173, 4), (0, 173, 5)])
    U = s.cut([(0, 179, -21), (2, 178, -20), (10, 182, -13), (12, 181, -6), (11, 181, 2), (6, 180, 6), (0, 180, 6)])
    B = s.cut([(0, 184, -23), (2, 185, -22), (11, 189, -15), (13, 188, -6), (12, 188, 3), (7, 188, 7), (0, 188, 8)])      # the fleece roll over the brow
    T = s.cut([(0, 190, -23), (2, 191, -22), (11, 193, -16), (13, 193, -6), (12, 192, 3), (7, 192, 7), (0, 192, 8)])
    C = s.cut([(0, 198, -15), (2, 198, -14), (6, 198, -11), (8, 198, -6), (7, 198, -1), (4, 197, 2), (0, 197, 3)])
    s.bridge(N, J, PIT)
    s.between(J, E, [PIT, WOOL[0], WOOL[0], WOOL[0], WOOL[0], WOOL[0]]); s.between(E, M, [PIT, L[2], L[3], L[2], L[2], L[2]]); s.between(M, U, [L[0], L[2], L[2], L[1], L[1], L[1]])
    s.between(U, B, [L[2], L[0], WOOL[1], WOOL[0], WOOL[1], WOOL[0]], skip=(1,))
    for sd in (1, -1):
        o = s.opening(sd, [U, B], 1); i = [s.v(sd * 3, 180, -17), s.v(sd * 9, 183, -12), s.v(sd * 9, 186, -12), s.v(sd * 3, 183, -17)]
        s.bridge(o, i, PIT); s.tri(i[0], i[1], i[2], EYE); s.tri(i[2], i[3], i[0], PIT)
    s.between(B, T, [WOOL[2], WOOL[1], WOOL[2], WOOL[1], WOOL[2], WOOL[1]]); s.between(T, C, [SOD[1], SOD[0], SOD[1], SOD[0], SOD[1], SOD[0]]); s.fan(C, (0, 200, -6), lambda i: SOD[i % 2])
    # the nose guard, a strip of bone
    horn(s, [(0, 190, -24), (0, 180, -23), (0, 171, -22), (0, 166, -20)], [3.2, 2.6, 1.8], [HORN[2], HORN[1], HORN[1]], 4)
    for sd in (1, -1):
        pts = [(sd * 9, 191, -10), (sd * 14, 197, -3), (sd * 18, 196, 5), (sd * 20, 188, 9), (sd * 20, 178, 6), (sd * 19, 173, -2), (sd * 18, 175, -10), (sd * 20, 180, -14), (sd * 23, 184, -15)]
        horn(s, pts, [5.4, 5.6, 5, 4.4, 3.6, 2.8, 2.0, 1.2], [HORN[1], HORN[0], HORN[1], HORN[2], HORN[1], HORN[2], HORN[3], HORN[3]])
    # a tuft of fleece over the crown and at the nape
    for dx, up, bk, ht in ((0, 196, -10, 9), (5, 195, -2, 7), (-4, 195, 0, 8), (0, 180, 10, -14), (6, 180, 8, -11), (-6, 180, 8, -12)):
        a = s.v(dx - 4, up, bk); b = s.v(dx + 4, up, bk); c = s.v(dx, up, bk + 6); d = s.v(dx + 1, up + ht, bk + 3)
        col = WOOL[2] if ht > 0 else WOOL[0]
        for p, q, r in ((a, b, d), (b, c, d), (c, a, d), (a, c, b)): s.tri(p, q, r, col)
    return s


for sex in 'mf':
    d = Donor(26382, sex).clear(); d.add(helm(), 'own', priority=6)
    d.scale(d.verts(label=1), (0, 182, -6), (.86, .9, .84) if sex == 'm' else (.95, .95, .94))
    if sex == 'f': d.scale(d.verts(label=1), (0, 178, -5), (.93, .87, .86)).move(d.verts(label=1), up=-.35, back=.6)
    d.save(f'head-{sex}.bin')
    if sex == 'm': d.save_inventory('head-i.bin')
