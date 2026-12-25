"""Stonebough: a hunter the petrified forest has started to grow out of. One great stone bough from the back over the left shoulder.
Helm authored whole; body and legs on Masori's meshes (27229, 27232), whose fit, labels and seams are kept.
Three areas of colour: bleached stone, agate red cloth, charcoal."""
import numpy as np
from osrskit.gear import Donor, ladder
from osrskit.sculpt import Skin
from osrskit.colour import hsl

STONE = ladder(7, 1, (40, 54, 66, 78))       # bleached petrified bark
AGATE = ladder(2, 5, (20, 28, 36, 44))       # cloth and the cut face
DARK = ladder(5, 2, (8, 13, 19, 26))
AMBER, GLINT, PIT = hsl(6, 7, 56), hsl(8, 7, 84), hsl(5, 2, 3)


def helm():
    """A hood of red cloth over a mask of stone: slanted amber eyes, a nose ridge, one broken splinter over the left brow."""
    s = Skin(); s.part('hood', 1); R, S = AGATE, STONE
    N = [s.v(7, 164, -8, 2), s.v(7, 165, 4, 2), s.v(-7, 165, 4, 2), s.v(-7, 164, -8, 2)]                    # the donor's own neck ring
    # from the front middle round +x to the back: nose, mask, mask edge, hood edge, side, back quarter, back
    J = s.cut([(0, 163, -18), (3, 165, -17), (8, 169, -13), (11, 167, -9), (11, 168, 2), (7, 165, 7), (0, 163, 9)])
    M = s.cut([(0, 171, -22), (2, 172, -20), (9, 174, -15), (12, 173, -10), (12, 174, 2), (7, 173, 8), (0, 171, 11)])
    U = s.cut([(0, 179, -21), (2, 178, -19), (9, 181, -15), (13, 180, -13), (12, 181, 3), (7, 180, 9), (0, 178, 14)])
    L = s.cut([(0, 184, -21), (2, 185, -19), (9, 188, -15), (13, 187, -14), (12, 187, 3), (7, 187, 10), (0, 186, 15)])
    T = s.cut([(0, 189, -20), (3, 190, -19), (9, 192, -15), (12, 193, -15), (11, 193, 2), (7, 193, 9), (0, 193, 12)])
    C = s.cut([(0, 197, -18), (3, 197, -17), (6, 197, -14), (8, 197, -10), (7, 197, 0), (4, 196, 5), (0, 196, 7)])
    s.bridge(N, J, PIT)
    s.between(J, M, [S[2], S[1], DARK[0], R[1], R[1], R[0]]); s.between(M, U, [S[3], S[2], DARK[0], R[2], R[1], R[0]])
    s.between(U, L, [S[3], 0, DARK[0], R[2], R[2], R[1]], skip=(1,))
    for sd in (1, -1):
        o = s.opening(sd, [U, L], 1); i = [s.v(sd * 2, 179, -17), s.v(sd * 8, 183, -13), s.v(sd * 9, 186, -13), s.v(sd * 2, 182, -17)]
        s.bridge(o, i, PIT); s.tri(i[0], i[1], i[2], AMBER); s.tri(i[2], i[3], i[0], GLINT)
    s.between(L, T, [S[3], S[2], DARK[0], R[3], R[2], R[1]]); s.between(T, C, [S[2], S[2], R[3], R[3], R[2], R[2]]); s.fan(C, (0, 199, -4), R[2])
    # the splinter: the only thing on the head
    a = s.ring((7, 192, -13), 3.4, 3.4, 4, axis=(5, 8, 2)); b = s.ring((12, 200, -11), 2.4, 2.4, 4, axis=(4, 9, 2))
    s.between(a, b, [S[2], S[1]], both=False); s.fan(b, (13, 210, -8), lambda i: [S[3], S[2], S[1], S[2]][i % 4])
    return s


def limb(s, pts, r, n=6, col=None, end='ring'):
    """A stone limb. end: 'ring' a sawn cross-section (rings of agate), 'broken' a splintered break, 'none'."""
    col = col or [STONE[2], STONE[1], STONE[3], STONE[1], STONE[2], STONE[0]]
    axes = [np.subtract(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]) for i in range(len(pts))]
    R = [s.ring(p, q, q, n, axis=a) for p, q, a in zip(pts, r, axes)]
    for a, b in zip(R, R[1:]): s.between(a, b, col[:n], both=False)
    d = np.array(axes[-1], float); d /= np.linalg.norm(d); P = np.array(pts[-1], float)
    if end == 'ring':
        inner = s.ring(tuple(P + d * 1.5), r[-1] * .68, r[-1] * .68, n, axis=d); core = s.ring(tuple(P + d * 2), r[-1] * .3, r[-1] * .3, n, axis=d)
        s.between(R[-1], inner, AGATE[3], both=False); s.between(inner, core, STONE[3], both=False); s.fan(core, tuple(P + d * 2.5), AMBER)
    elif end == 'broken':
        u = np.cross(d, (0, 0, 1)); u /= np.linalg.norm(u); v = np.cross(d, u)
        heart = s.v(*(P + d * 2))
        hi = [13, 2, 6, 1, 9, 3]; tips = [s.v(*(np.array(s.P[R[-1][i]], float) + d * hi[i % 6])) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            s.quad(R[-1][i], R[-1][j], tips[j], tips[i], col[i % len(col)]); s.tri(tips[i], tips[j], heart, AGATE[3 - i % 2])
    return R


def bough():
    s = Skin(); s.part('bough', 8)
    limb(s, [(-2, 134, 11), (13, 154, 18), (27, 170, 17)], [7, 10, 10], end='none')
    limb(s, [(27, 170, 17), (39, 188, 14), (39, 208, 12)], [9, 7, 5.5], end='broken')       # the leader: up past the head, broken off
    limb(s, [(26, 171, 16), (35, 171, 9), (44, 174, 3)], [8, 7.5, 9], end='ring')           # the sawn stub: its cut face looks forward and out
    limb(s, [(36, 190, 14), (50, 196, 15), (54, 207, 15)], [4.5, 3, 2], n=4, end='none')     # one twig
    return s


def pauldron():
    """A slab of bark the bough has pushed up through the left shoulder."""
    s = Skin(); s.part('paul', 25)
    A = [s.v(*p) for p in ((19, 164, -9), (30, 166, -10), (39, 154, -8), (19, 164, 8), (30, 167, 9), (39, 155, 7))]
    B = [s.v(*p) for p in ((23, 157, -13), (31, 156, -13), (35, 147, -10), (23, 157, 12), (31, 157, 12), (35, 147, 9))]
    s.quad(A[0], A[1], A[4], A[3], STONE[3]); s.quad(A[1], A[2], A[5], A[4], STONE[2])
    for a, b, c, e, col in ((A[0], A[1], B[1], B[0], STONE[2]), (A[1], A[2], B[2], B[1], STONE[1])): s.quad(a, b, c, e, col)
    for a, b, c, e, col in ((A[4], A[3], B[3], B[4], STONE[2]), (A[5], A[4], B[4], B[5], STONE[1])): s.quad(a, b, c, e, col)
    s.quad(A[2], A[5], B[5], B[2], STONE[0])
    return s


def body(sex):
    d = Donor(27229, sex); c = d.cen
    gold = d.near(colour_is=lambda h, s, l: h in (4, 6)); red = d.near(colour_is=lambda h, s, l: h in (0, 3) and s >= 2); arm = ~d.near(label=(8, 4, 2))
    mantle = (red | gold) & (c[:, 1] > 135) & ~arm
    d.ramp(lambda *a: True, DARK, arm); d.ramp(lambda *a: True, STONE[:3], ~arm & ~mantle); d.ramp(lambda *a: True, AGATE[1:], mantle)
    d.paint(gold & arm, STONE[2])                                                            # the two bracers
    d.paint(gold & ~arm & (c[:, 1] <= 135), DARK[1])                                         # the belt
    g = d.verts(label=(21, 25), where=lambda P: P[:, 1] > 150); d.shave(g, (24, 148, 0), (11, 13, 12))
    d.add(bough(), 'own', priority=4); d.add(pauldron(), 'own', priority=10)
    return d


def legs(sex):
    d = Donor(27232, sex); c = d.cen; gold = d.near(colour_is=lambda h, s, l: h == 6); cloth = d.near(pri=2) & ~gold
    d.ramp(lambda *a: True, DARK[1:], ~gold & ~cloth); d.ramp(lambda *a: True, AGATE, cloth)
    d.paint(gold & (c[:, 1] > 95), DARK[1]); d.paint(gold & (c[:, 1] <= 95), STONE[2])
    return d


for sex in 'mf':
    h = Donor(26382, sex).clear(); h.add(helm(), 'own', priority=6)
    if sex == 'f': h.scale(h.verts(label=1), (0, 178, -5), (.93, .93, .86))
    for n, d in (('head', h), ('body', body(sex)), ('legs', legs(sex))):
        d.save(f'{n}-{sex}.bin')
        if sex == 'm': d.save_inventory(f'{n}-i.bin')
