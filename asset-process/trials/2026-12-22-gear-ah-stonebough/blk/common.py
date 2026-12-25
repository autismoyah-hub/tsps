"""Shared by the blockouts: one paint, one hood, four very different big shapes. Run from a variant folder's build.py."""
import numpy as np
from osrskit.gear import Donor, ladder
from osrskit.sculpt import Skin
from osrskit.colour import hsl

STONE = ladder(7, 1, (40, 54, 66, 78))       # bleached petrified bark
AGATE = ladder(1, 5, (22, 32, 42, 52))       # the cut face
AMBER = hsl(5, 6, 52)
DARK = ladder(5, 2, (7, 11, 16, 22))         # cloth
EYE, PIT = hsl(6, 7, 70), hsl(5, 2, 3)


def paint_body(d):
    gold = d.near(colour_is=lambda h, s, l: h in (4, 6)); red = d.near(colour_is=lambda h, s, l: h in (0, 3) and s >= 2)
    c = d.cen; rest = ~(gold | red)
    mantle = red & (c[:, 1] > 135); d.ramp(lambda *a: True, DARK, rest | (red & ~mantle)); d.ramp(lambda *a: True, STONE[1:], mantle)
    d.paint(gold & (c[:, 1] > 135), STONE[1]); d.paint(gold & (c[:, 1] <= 135) & (np.abs(c[:, 0]) < 20), AGATE[2]); d.paint(gold & (c[:, 1] <= 135) & (np.abs(c[:, 0]) >= 20), STONE[2])


def paint_legs(d):
    gold = d.near(colour_is=lambda h, s, l: h == 6); c = d.cen
    d.ramp(lambda *a: True, DARK, ~gold); d.paint(gold & (c[:, 1] > 95), AGATE[2]); d.paint(gold & (c[:, 1] <= 95), STONE[1])


def hood(mask=True):
    """Hood with a pale stone mask in it; agate eyes."""
    s = Skin(); s.part('hood', 1); D, S = DARK, STONE
    N = [s.v(7, 164, -8, 2), s.v(7, 165, 4, 2), s.v(-7, 165, 4, 2), s.v(-7, 164, -8, 2)]
    J = s.cut([(0, 163, -16), (4, 165, -15), (9, 167, -11), (11, 168, -4), (10, 167, 3), (7, 165, 7), (0, 164, 8)])
    M = s.cut([(0, 172, -21), (3, 173, -20), (9, 174, -15), (12, 175, -6), (11, 174, 3), (7, 173, 8), (0, 173, 9)])
    U = s.cut([(0, 179, -20), (2, 178, -19), (10, 181, -15), (13, 181, -6), (12, 181, 4), (7, 180, 9), (0, 180, 10)])
    L = s.cut([(0, 184, -20), (2, 185, -19), (10, 188, -16), (13, 187, -6), (12, 188, 4), (7, 188, 10), (0, 188, 11)])
    T = s.cut([(0, 191, -22), (4, 192, -21), (10, 193, -16), (12, 194, -6), (11, 195, 3), (7, 195, 9), (0, 196, 10)])
    C = s.cut([(0, 198, -17), (3, 198, -16), (6, 198, -11), (8, 199, -5), (7, 199, 1), (4, 200, 6), (0, 200, 7)])
    s.bridge(N, J, PIT)
    s.between(J, M, [S[1], S[1], D[2], D[1], D[1], D[0]]); s.between(M, U, [S[2], S[2], D[3], D[2], D[1], D[1]])
    s.between(U, L, [S[3], 0, D[3], D[2], D[2], D[1]], skip=(1,))
    for sd in (1, -1):
        o = s.opening(sd, [U, L], 1); i = [s.v(sd * 3, 180, -17), s.v(sd * 8, 183, -13), s.v(sd * 8, 185, -13), s.v(sd * 3, 184, -17)]
        s.bridge(o, i, PIT); s.tri(i[0], i[1], i[2], EYE); s.tri(i[2], i[3], i[0], EYE)
    s.between(L, T, [S[3], D[3], D[3], D[2], D[2], D[2]]); s.between(T, C, [D[3], D[3], D[3], D[2], D[2], D[2]]); s.fan(C, (0, 202, -3), D[3])
    return s


# ---------------------------------------------------------------- the four big shapes
def rings():
    """A saw-cut slice of the petrified trunk, worn behind the head: concentric agate. -> (back face sheet, front face sheet, rim)."""
    cx, cu = 0, 172; n = 14; a = np.linspace(0, 2 * np.pi, n, endpoint=False) + .11
    wob = [1, 1.04, .97, 1.02, 1.07, .98, 1.0, .95, 1.03, 1.0, 1.06, .96, 1.02, .99]
    radii = [(34, 0, 0), (28, 0, 0), (21, 2, -2), (15, 3, -3), (8, 4, -5)]
    cols = [STONE[1], AGATE[2], STONE[3], AGATE[1]]
    def ring(k, back):
        r, dx, du = radii[k]; return [(cx + dx + r * wob[i] * np.cos(a[i]), cu + du + r * wob[i] * np.sin(a[i]), back) for i in range(n)]
    out = []
    for back, look in ((17, 1), (14, -1)):
        s = Skin(); s.part('disc', 8)
        for k in range(4):
            O, I = ring(k, back), ring(k + 1, back)
            for i in range(n): j = (i + 1) % n; s.decal([O[i], O[j], I[j], I[i]], cols[k], (0, 0, look), lift=0)
        s.decal(ring(4, back), AMBER, (0, 0, look), lift=0); out.append(s)
    s = Skin(); s.part('rim', 8); O, I = ring(0, 17), ring(0, 14)
    for i in range(n):
        j = (i + 1) % n; mid = np.array(O[i]) / 2 + np.array(O[j]) / 2 - (cx, cu, 17); s.decal([O[i], O[j], I[j], I[i]], STONE[0], (mid[0], mid[1], 0), lift=0)
    out.append(s); return out


def stump():
    """A broken hollow trunk standing round the neck: ragged, one side splintered high."""
    s = Skin(); s.part('stump', 8); n = 14
    top = [170, 173, 180, 196, 188, 205, 192, 200, 186, 197, 216, 194, 178, 172]     # from the front, round by +x
    B, O, I, J = [], [], [], []
    for i in range(n):
        t = 2 * np.pi * i / n; sx, sz = np.sin(t), -np.cos(t)
        B.append(s.v(20 * sx, 150, 1 + 14 * sz)); O.append(s.v(25 * sx, top[i], 2 + 18 * sz)); I.append(s.v(21 * sx, top[i] - 2, 2 + 14 * sz)); J.append(s.v(14 * sx, 162, 2 + 10 * sz))
    for i in range(n):
        j = (i + 1) % n
        s.quad(B[i], B[j], O[j], O[i], STONE[1 + i % 2]); s.quad(O[i], O[j], I[j], I[i], AGATE[3]); s.quad(I[i], I[j], J[j], J[i], AGATE[1 + i % 2])
    return s


def shelves():
    """Three petrified bracket fungi stepping up one shoulder."""
    s = Skin(); s.part('shelf', 25)
    for (x, u, b, rx, ry) in ((33, 148, 2, 22, 18), (36, 164, 4, 19, 15), (32, 179, 6, 13, 11)):
        n = 10
        a = s.ring((x - 6, u - 8, b), rx * .45, ry * .45, n); m = s.ring((x, u, b), rx, ry, n); t = s.ring((x, u + 4, b), rx * .9, ry * .9, n)
        s.between(a, m, STONE[2], both=False); s.between(m, t, STONE[3], both=False); s.fan(t, (x, u + 6, b), lambda i: AGATE[2 + i % 2]); s.cap(a, STONE[0])
    return s


def bough():
    """One great stone bough out of the back, forking high over the left shoulder."""
    s = Skin(); s.part('bough', 8)
    def limb(pts, r, caps=True):
        R = [s.ring(p, q, q, 6, axis=np.subtract(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)])) for i, (p, q) in enumerate(zip(pts, r))]
        for i, (a, b) in enumerate(zip(R, R[1:])): s.between(a, b, [STONE[1], STONE[2], STONE[1], STONE[0], STONE[0], STONE[2]], both=False)
        if caps: s.fan(R[-1], pts[-1], AGATE[3])
    limb([(-6, 140, 13), (8, 162, 17), (24, 182, 16)], [8, 8, 7])
    limb([(24, 182, 16), (40, 196, 13), (44, 222, 12)], [6.5, 5, 3.5])
    limb([(22, 181, 16), (19, 204, 19), (26, 228, 18)], [5, 4, 3])
    limb([(36, 194, 14), (52, 199, 14)], [3.5, 2.5])
    return s


def build(variant):
    for sx in 'm':
        h = Donor(26382, sx).clear(); h.add(hood(), 'own', priority=6)
        b = Donor(27229, sx); paint_body(b)
        g = b.verts(label=(21, 25), where=lambda P: P[:, 1] > 150); b.shave(g, (24, 148, 0), (11, 13, 12))
        l = Donor(27232, sx); paint_legs(l)
        if variant == 'rings':
            back, front, rim = rings(); b.add(back, 8, priority=4); b.add(front, 8, priority=1); b.add(rim, 8, priority=1)
        elif variant == 'stump': b.add(stump(), 8, priority=4)
        elif variant == 'shelf': b.add(shelves(), 25, priority=4)
        elif variant == 'bough': b.add(bough(), 8, priority=4)
        for n, d in (('head', h), ('body', b), ('legs', l)): d.save(f'{n}-{sx}.bin')
