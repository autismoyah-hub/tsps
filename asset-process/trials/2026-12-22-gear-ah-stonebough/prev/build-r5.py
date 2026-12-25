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
BARK = ladder(6, 2, (22, 29, 36))                                   # the body: darker than the bough, so the bough is never an arm
AMBER, GLINT, PIT = hsl(6, 7, 56), hsl(8, 7, 84), hsl(5, 2, 3)


def helm():
    """A hood of red cloth over a mask of stone: slanted amber eyes, a nose ridge, one broken splinter over the left brow."""
    s = Skin(); s.part('hood', 1); R, S = AGATE, STONE
    N = [s.v(7, 164, -8, 2), s.v(7, 165, 4, 2), s.v(-7, 165, 4, 2), s.v(-7, 164, -8, 2)]                    # the donor's own neck ring
    # from the front middle round +x to the back: nose, mask, mask edge, hood edge, side, back quarter, back
    J = s.cut([(0, 166, -18), (3, 167, -17), (7, 169, -13), (9, 169, -9), (9, 169, 2), (6, 166, 6), (0, 165, 7)])
    M = s.cut([(0, 171, -23), (2, 172, -21), (9, 174, -15), (12, 173, -10), (12, 174, 2), (7, 173, 8), (0, 171, 11)])
    U = s.cut([(0, 179, -22), (2, 178, -20), (9, 181, -15), (13, 180, -13), (12, 181, 3), (7, 180, 9), (0, 178, 14)])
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


def limb(s, pts, r, n=6, col=None, end='ring', turn=0):
    """A stone limb: an uneven section and one dark furrow up the bark. end: 'ring' a sawn cross-section, 'broken' a splintered break, 'none'."""
    col = col or [STONE[2], STONE[1], STONE[3], STONE[0], STONE[2], STONE[1]]
    wob = [1.12, .92, 1.05, .8, 1.1, .96]
    axes = [np.subtract(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]) for i in range(len(pts))]
    R = [s.ring(p, q, q, n, axis=a, shape=lambda k, t, i=i: (wob[(k + i * turn) % 6],) * 2) for i, (p, q, a) in enumerate(zip(pts, r, axes))]
    for a, b in zip(R, R[1:]): s.between(a, b, col[:n], both=False)
    s.cap(R[0][::-1], col[3])                                 # closed at the root, inside the wearer
    d = np.array(axes[-1], float); d /= np.linalg.norm(d); P = np.array(pts[-1], float)
    if end == 'ring':                                        # the sawn face: bark rim, red, pale, red, amber heart
        bands = [(.82, 1.0, STONE[3]), (.56, 1.6, AGATE[3]), (.34, 2.0, STONE[3]), (.17, 2.2, AGATE[2])]
        last = R[-1]
        for f, out, c in bands:
            nxt = s.ring(tuple(P + d * out), r[-1] * f, r[-1] * f, n, axis=d); s.between(last, nxt, c, both=False); last = nxt
        s.fan(last, tuple(P + d * 2.6), AMBER)
    elif end == 'cap': s.cap(R[-1], col[0])
    elif end == 'broken':
        heart = s.v(*(P + d * 3))
        hi = [19, 6, 4, 2, 5, 3]; tips = [s.v(*(np.array(s.P[R[-1][i]], float) + d * hi[i % 6])) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            s.quad(R[-1][i], R[-1][j], tips[j], tips[i], col[i % len(col)]); s.tri(tips[i], tips[j], heart, AGATE[3 - i % 2])
    return R


def bough():
    """Out of the middle of the back, behind the left shoulder, and forking above it: two broken limbs, no hand's worth of fingers."""
    s = Skin(); s.part('bough', 8)
    limb(s, [(0, 128, 10), (12, 150, 19), (23, 170, 19), (27, 184, 18)], [6, 10, 11.5, 11], end='cap', turn=1)     # the trunk
    limb(s, [(27, 184, 18), (23, 201, 18), (28, 214, 16), (27, 224, 16)], [8.5, 7, 6.5, 6.5], end='broken')         # the leader, straight up past the crown
    limb(s, [(29, 182, 17), (43, 189, 15), (55, 190, 14), (59, 200, 13)], [8, 6.5, 5.5, 5.5], end='broken', turn=1)  # the other goes out sideways
    return s


def stub():
    """Where a second bough was sawn off: it stands out of the left shoulder and shows its rings to whoever faces the wearer."""
    s = Skin(); s.part('stub', 25)
    limb(s, [(19, 155, 3), (28, 158, -1), (34, 160, -6)], [9, 12, 12.5], end='ring')
    return s


def body(sex):
    d = Donor(27229, sex); c = d.cen
    gold = d.near(colour_is=lambda h, s, l: h in (4, 6)); red = d.near(colour_is=lambda h, s, l: h in (0, 3) and s >= 2); arm = ~d.near(label=(8, 4, 2))
    mantle = (red | gold) & (c[:, 1] > 135) & ~arm
    d.ramp(lambda *a: True, DARK, arm); d.ramp(lambda *a: True, BARK, ~arm & ~mantle); d.ramp(lambda *a: True, AGATE[1:], mantle)
    d.paint(gold & arm, STONE[2])                                                            # the two bracers
    d.paint(gold & ~arm & (c[:, 1] <= 135), DARK[1])                                         # the belt
    g = d.verts(label=(21, 25), where=lambda P: P[:, 1] > 150); d.shave(g, (24, 148, 0), (11, 13, 12))
    d.add(bough(), 'own', priority=4); d.add(stub(), 'own', priority=10, tag='stub')
    return d


def legs(sex):
    d = Donor(27232, sex); c = d.cen; gold = d.near(colour_is=lambda h, s, l: h == 6); cloth = d.near(pri=2) & ~gold
    d.ramp(lambda *a: True, DARK[1:], ~gold & ~cloth); d.ramp(lambda *a: True, AGATE, cloth)
    d.ramp(lambda h, s, l: h == 2, AGATE[1:] + [hsl(2, 5, 50)], cloth & (d.nrm[:, 2] > .2))          # the rear gets little light in the client
    d.paint(gold & (c[:, 1] > 95), DARK[1]); d.paint(gold & (c[:, 1] <= 95), STONE[2])
    return d


for sex in 'mf':
    h = Donor(26382, sex).clear(); h.add(helm(), 'own', priority=6)
    shell = lambda: h.verts(label=1, where=lambda P: P[:, 1] > 170)
    h.scale(shell(), (0, 180, -5), (.9, .94, .91) if sex == 'm' else (.89, .89, .86))
    if sex == 'f':
        h.move(h.verts(label=1, where=lambda P: (P[:, 1] > 180) & (P[:, 1] < 190) & (P[:, 2] < -10)), back=-1)          # her brow is further out, her jaw further in
        h.move(h.verts(label=1, where=lambda P: (P[:, 1] <= 176) & (P[:, 2] < -10)), back=2)
        h.move(h.verts(label=1, where=lambda P: (P[:, 1] > 172) & (P[:, 1] < 182) & (np.abs(P[:, 0]) > 7)), x=.6).move(h.verts(label=1, where=lambda P: P[:, 1] > 190), up=-.6)
    for n, d in (('head', h), ('body', body(sex)), ('legs', legs(sex))):
        d.save(f'{n}-{sex}.bin')
        if sex == 'm' and n == 'body':                          # a chest piece: front on, sleeves off, so the sawn stub shows its rings
            d.delete(~d.near(label=(8, 4, 2, 21, 25)) | ((d.tag == 'ours') & (d.lab() == 8)), close=DARK[2])
            d.P -= (d.P.min(0) + d.P.max(0)) / 2; d.C[(d.C & 127) < 40] += 14; d.save(f'{n}-i.bin')
        elif sex == 'm' and n == 'head': d.save_inventory(f'{n}-i.bin')
        elif sex == 'm':
            d.P -= (d.P.min(0) + d.P.max(0)) / 2; l = d.C & 127; d.C[l < 40] += 18          # charcoal is the same value as the inventory's ground
            d.save(f'{n}-i.bin')
