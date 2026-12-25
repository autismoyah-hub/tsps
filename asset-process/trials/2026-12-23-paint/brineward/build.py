"""Brineward: a knight left so long in a flooded salt mine that rose salt has grown out of one side of them.
Helm authored whole on the bare head; body and legs on Justiciar's meshes, whose fit, labels and seams are kept.
The growth runs one way: right temple, left shoulder, down the back and breast to the right hip. The colour ladder is in salt.py."""
import numpy as np
from osrskit.gear import Donor
from osrskit.sculpt import Skin
from salt import IRON, SALT, CRUST, EYE, GLINT, PIT, crystal, crust, druse, face
HUE, SAT = IRON[0] >> 10, IRON[0] >> 7 & 7                        # the iron's own family, for repainting it


# ------------------------------------------------------------------ helm
def helm():
    s = Skin(); s.part('shell', 1); I = IRON
    N = [s.v(7, 164, -8, 2), s.v(7, 165, 4, 2), s.v(-7, 165, 4, 2), s.v(-7, 164, -8, 2)]        # the donor's own neck ring
    # sections from the front middle round +x to the back: front, beside the nose, cheek, temple, behind the ear, nape, back
    J = s.cut([(0, 163, -18), (3, 164, -18), (8, 168, -13), (10, 169, -5), (11, 167, 2), (7, 165, 8), (0, 164, 9)])
    M = s.cut([(0, 172, -22), (3, 173, -20), (9, 174, -13), (11, 174, -6), (10, 173, 1), (6, 172, 4), (0, 172, 5)])
    U = s.cut([(0, 179, -20), (3, 179, -20), (10, 182, -13), (11, 181, -6), (10, 181, 2), (6, 180, 6), (0, 180, 6)])
    L = s.cut([(0, 181, -20), (3, 182, -20), (10, 187, -13), (11, 186, -6), (10, 186, 2), (6, 186, 5), (0, 186, 5)])
    W = s.cut([(0, 184, -23), (3, 186, -23), (10, 190, -15), (11, 189, -6), (10, 189, 2), (6, 189, 5), (0, 189, 5)])
    T = s.cut([(0, 195, -18), (2, 192, -16), (8, 192, -11), (9, 192, -6), (8, 192, 0), (5, 192, 3), (0, 192, 4)])
    s.bridge(N, J, PIT)
    s.between(J, M, [I[2], I[2], I[1], CRUST[1], CRUST[2], CRUST[2]])
    s.between(M, U, [I[4], I[3], I[2], I[2], CRUST[1], I[4]])
    s.between(U, L, [I[1], PIT, I[2], CRUST[1], I[5], I[5]], skip=(1,))
    for sd in (1, -1):
        o = s.opening(sd, [U, L], 1); i = [s.v(sd * 3, 179, -17), s.v(sd * 9, 182, -12), s.v(sd * 9, 185, -12), s.v(sd * 3, 181, -17)]
        s.bridge(o, i, PIT); s.tri(i[0], i[1], i[2], EYE); s.tri(i[2], i[3], i[0], GLINT)
    s.between(L, W, [CRUST[2], CRUST[2], CRUST[1], I[3], I[4], I[5]])
    s.between(W, T, [I[4], I[3], I[3], I[3], I[4], I[5]])
    s.fan(T, (0, 199, -4), lambda i: I[5] if i in (0, 13) else CRUST[0] if i in (6, 7) else I[4] if i in (4, 5, 8, 9) else I[2])
    s.part('salt', 1, flat=True)
    crust(s, (-9, 187, -3), 6.5, 10, 8, n=9, drip=6, seed=3)
    crust(s, (-5, 187, 4), 6, 5, 7, n=7, drip=5, seed=11)
    crystal(s, (-8, 190, -3), (-18, 210, 1), 6.2, turn=30, point=1.)
    crystal(s, (-9, 188, 1), (-21, 197, 8), 4.6, turn=10)
    crystal(s, (-7, 193, -9), (-10, 205, -17), 3.2, turn=55)
    crystal(s, (-9, 183, -11), (-17, 185, -18), 2.8, turn=20)          # out of the right eye
    crystal(s, (-6, 188, 4), (-10, 196, 14), 3., turn=45)
    crystal(s, (-4, 180, 5), (-8, 184, 16), 3.2, turn=25)
    return s


# ------------------------------------------------------------------ body
def shoulder():
    s = Skin(); s.part('salt', 25, flat=True)
    crust(s, (29, 164, 0), 14, 14, 10, n=10, drip=7, seed=5, ramp=[SALT[1], SALT[2], CRUST[0], CRUST[1], CRUST[2]])
    druse(s, (29, 164, 0), 14, 14, 10, n=11, size=4.2, seed=8)
    crystal(s, (27, 167, 1), (39, 196, 5), 7.5, turn=35)
    crystal(s, (33, 165, -3), (53, 178, -8), 5.8, turn=10)
    crystal(s, (24, 168, 5), (25, 188, 14), 4.6, turn=60)
    crystal(s, (31, 164, -7), (37, 176, -19), 3.6, turn=40)
    crystal(s, (36, 160, 4), (50, 161, 11), 3.4, turn=15)
    return s


def spine():
    s = Skin(); s.part('salt', 8, flat=True)
    crystal(s, (13, 152, 10), (22, 176, 23), 5.5, turn=25)
    crystal(s, (6, 142, 11), (9, 160, 25), 4.2, turn=50)
    crystal(s, (4, 132, 10), (1, 141, 20), 3., turn=10)
    crystal(s, (-2, 124, 10), (-6, 130, 18), 2.8, turn=40)
    crystal(s, (-7, 116, 11), (-12, 120, 18), 2.4, turn=20)
    return s


def cap():
    # the other shoulder, clean: one angular iron plate swept up to a point, edged with crust. Nothing of the donor's round lames shows on top.
    s = Skin(); s.part('cap', 21)
    R = [s.v(-19, 171, -9), s.v(-29, 173, -11), s.v(-38, 168, -10), s.v(-37, 168, 11), s.v(-28, 173, 12), s.v(-19, 171, 10)]     # front to back along the neck side and out
    ridge = [s.v(-20, 175, 0), s.v(-31, 178, 0)]; tip = s.v(-45, 180, 1)
    lip = [s.v(-19, 167, -10), s.v(-29, 167, -12), s.v(-37, 162, -11), s.v(-36, 162, 12), s.v(-28, 167, 13), s.v(-19, 167, 11)]
    I = IRON; o = lambda i, j, k, col: face(s, i, j, k, col, np.mean([s.P[q] for q in (i, j, k)], 0) - (-30, 160, 0))
    o(R[0], R[1], ridge[1], I[4]); o(R[0], ridge[1], ridge[0], I[4]); o(R[1], R[2], ridge[1], I[3]); o(R[2], tip, ridge[1], I[5])
    o(ridge[1], tip, R[3], I[4]); o(ridge[1], R[3], R[4], I[3]); o(ridge[1], R[4], ridge[0], I[3]); o(ridge[0], R[4], R[5], I[3])
    o(R[2], R[3], tip, I[2])
    for k in range(5):
        o(R[k], R[k + 1], lip[k + 1], CRUST[1]); o(R[k], lip[k + 1], lip[k], CRUST[1])
    rib = [s.v(-19, 176, -2), s.v(-31, 180, -2), s.v(-46, 181, 1), s.v(-31, 180, 2), s.v(-19, 176, 2)]
    for i, j, k in ((0, 1, 4), (1, 3, 4), (1, 2, 3)): face(s, rib[i], rib[j], rib[k], CRUST[1], (0, 1, 0))
    for k in range(1, 5):                                                                   # the underside, so a lifted arm never shows into it
        face(s, lip[0], lip[k], lip[k + 1], I[1], (0, -1, 0))
    A = [s.v(-25, 168, -11), s.v(-41, 163, -10), s.v(-41, 163, 11), s.v(-25, 168, 12)]; B = [s.v(-25, 160, -11), s.v(-38, 155, -9), s.v(-38, 155, 10), s.v(-25, 160, 12)]
    out = s.v(-43, 164, 1); foot = s.v(-40, 156, 1)
    for i, j, k, col in ((A[0], A[1], out, I[3]), (A[1], A[2], out, I[2]), (A[2], A[3], out, I[3]), (A[0], out, A[3], I[4]), (A[1], B[1], foot, CRUST[0]), (A[1], foot, out, CRUST[0]), (out, foot, A[2], CRUST[0]), (A[2], foot, B[2], CRUST[0]),
                         (R[0], lip[0], lip[5], I[1]), (R[0], lip[5], R[5], I[1]),
                         (A[0], B[0], B[1], I[1]), (A[0], B[1], A[1], I[1]), (A[2], B[2], B[3], I[1]), (A[2], B[3], A[3], I[1])): o(i, j, k, col)
    return s


def bud():
    # two small crystals breaking out of the patch on the chest, so it reads as growth and not as paint
    s = Skin(); s.part('salt', 8, flat=True)
    crystal(s, (14, 152, -12), (19, 159, -23), 3.6, turn=20, point=1.1)
    crystal(s, (9, 156, -12), (10, 164, -19), 2.6, turn=50)
    return s


TRIM = CRUST[0:3]                                                                 # the donor's gold edge lines, turned into dried salt
CREEP = dict(front=[(25, 168), (6, 165), (12, 148), (8, 137), (17, 142), (27, 153)],
             back=[(25, 168), (1, 164), (9, 149), (6, 133), (15, 140), (27, 153)])

def body(sex):
    d = Donor(22327, sex)
    plate, gold, cloth, dark = (d.near(colour_is=f) for f in (lambda h, s, l: h == 58, lambda h, s, l: h in (6, 4), lambda h, s, l: h in (42, 3), lambda h, s, l: h == 0))
    emblem = gold & d.near(label=8, x=(0, 9), up=(118, 154), front=True)
    d.ramp(lambda *c: True, IRON[1:6], plate, lo=30, hi=90); d.ramp(lambda *c: True, IRON[0:3], cloth | dark); d.ramp(lambda *c: True, TRIM, gold); d.paint(emblem, IRON[3])
    for k in (2, 1, 0):                                                                 # backs are looked at and the light leaves them: two steps paler
        d.paint(d.near(label=(8, 4, 21, 25), front=False, colour_is=lambda h, s, l: (h, s, l) == (HUE, SAT, IRON[k] & 127)), IRON[k + 2])
    d.mark([(12, 140), (-10, 110), (-14, 112), (6, 140)], CRUST[2], d.near(label=(8, 4), up=(104, 145)), 'back')
    for facing in ('front', 'back'):
        chest = lambda: d.near(label=(8, 4), up=(98, 170))
        d.mark(CREEP[facing], CRUST[3], chest(), facing)
    grain = np.random.default_rng(4)                                                    # dried salt is grainy: three values, facet by facet
    for k in np.flatnonzero(d.C == CRUST[3]): d.C[k] = (CRUST[2], CRUST[1], CRUST[2], CRUST[0])[grain.integers(4)]
    d.paint(d.near(label=(8, 4), colour_is=lambda h, s, l: h == 1 and s == 1 and l == 90) & (d.cen[:, 1] < 148), CRUST[1])      # the lower crust one step down
    breast = lambda: d.near(label=(8, 4), up=(118, 158), x=(0, 14))                          # the brine stone: the eyes' colour, once more
    d.mark([(0, 149), (8, 139), (0, 127), (-8, 139)], CRUST[2], breast(), 'front')
    d.mark([(0, 145), (4, 138), (0, 131), (-4, 138)], EYE, breast(), 'front')
    d.paint(breast() & d.near(front=True, colour_is=lambda h, s, l: h == 31) & (d.cen[:, 0] < 0), GLINT)
    # the right shoulder is not Justiciar's: an angular iron pauldron of two lames covers the donor's round ones
    d.add(cap(), 'own', priority=10, tag='cap')
    if sex == 'f': d.move(d.verts(faces=d.tag == 'cap'), x=-3, up=-2)                              # her shoulders are narrower than the carry allows for
    d.add(shoulder(), 'own', priority=10).add(spine(), 'own', priority=3).add(bud(), 'own', priority=4)
    return d


# ------------------------------------------------------------------ legs
CHEVRON = [(-14, 103), (0, 86), (14, 103), (14, 98), (0, 79), (-14, 98)]


def hip_salt():
    s = Skin(); s.part('salt', 41, flat=True)
    crystal(s, (-15, 96, -8), (-24, 103, -17), 3.6, turn=20, point=1.1)
    crystal(s, (-19, 93, -6), (-30, 92, -10), 2.8, turn=50)
    crystal(s, (-12, 99, -10), (-14, 108, -18), 2.4, turn=10)
    crystal(s, (-13, 100, 10), (-20, 106, 19), 3.4, turn=30, point=1.1)
    crystal(s, (-18, 94, 8), (-28, 92, 14), 2.6, turn=15)
    return s


def legs(sex):
    d = Donor(22328, sex)
    plate, gold, cloth, dark = (d.near(colour_is=f) for f in (lambda h, s, l: h in (58, 53), lambda h, s, l: h == 6, lambda h, s, l: h == 42, lambda h, s, l: h == 0))
    d.ramp(lambda *c: True, IRON[1:6], plate, lo=30, hi=80); d.ramp(lambda *c: True, IRON[1:3], cloth); d.ramp(lambda *c: True, IRON[0:4], dark, lo=12, hi=30); d.ramp(lambda *c: True, TRIM, gold)
    # the growth runs on down the diagonal to the right hip: grain on the donor's own facets, a few points out of it
    grain = np.random.default_rng(6)
    hip = d.near(up=(93, 108), colour_is=lambda h, s, l: h == HUE, where=lambda c: (c[:, 0] < -9))
    for k in np.flatnonzero(hip): d.C[k] = (CRUST[0], SALT[1], SALT[2], CRUST[1])[grain.integers(4)]
    d.paint(d.near(up=(20, 30), colour_is=lambda h, s, l: h == HUE), IRON[5])                    # a paler cuff at the ankle
    d.paint(d.near(label=(31, 32, 33, 34, 35, 36, 37, 38, 39, 40), up=(31, 66), colour_is=lambda h, s, l: h < 8), IRON[2])
    d.mark(CHEVRON, CRUST[1], d.near(up=(70, 114), x=(0, 17)), 'front')                        # the front panel: two lines running down to one place
    for k in (2, 1, 0):
        d.paint(d.near(front=False, colour_is=lambda h, s, l: (h, s, l) == (HUE, SAT, IRON[k] & 127)), IRON[k + 2])
    d.move(d.verts(where=lambda P: (np.abs(P[:, 0]) < 5) & (P[:, 1] < 66) & (P[:, 1] > 45) & (P[:, 2] < -8)), up=-9)
    # the coat hangs longer on the salt side (positive x)
    q = d.verts(where=lambda P: (P[:, 0] > 8) & (P[:, 1] > 45) & (P[:, 1] < (86 if sex == 'm' else 90)))
    lab = np.isin(d.L[q], (41, 42, 43)); q = q[lab]; top = 86 if sex == 'm' else 90
    d.P[q, 1] -= 14 * np.clip((top - d.P[q, 1]) / 28, 0, 1); d.P[q, 0] += 2
    mid = d.verts(where=lambda P: (np.abs(P[:, 0]) < 8.5) & (P[:, 1] < 106) & (P[:, 1] > 55)); d.L[mid] = 41
    d.add(hip_salt(), 'nearest', priority=2)
    return d


for sex in 'mf':
    h = Donor(22326, sex).clear(); h.add(helm(), 'own', priority=6)
    for sd in (1, -1):                                                                  # the cheek edge: brow, cheek and collar all point at one place
        h.mark([(sd * 11.5, 181), (sd * 1, 166), (sd * 1, 169), (sd * 11.5, 184)], CRUST[1], h.near(up=(163, 186), where=lambda c: (c[:, 2] < -6) & (c[:, 0] * sd > 0)), 'front')
    if sex == 'f':                                                                      # her head is smaller than the general carry gives
        h.scale(h.verts(label=1), (0, 178, -5), (.93, .93, .86))
        h.move(h.verts(label=1, where=lambda P: (P[:, 1] < 163) & (P[:, 2] < -11)), up=2)
    for n, d in (('head', h), ('body', body(sex)), ('legs', legs(sex))):
        d.save(f'{n}-{sex}.bin')
        if sex == 'm' and n in ('head', 'legs'):                                    # upright and centred: lay() turned the lopsided helm on its side, and the legs read as a sleeve
            keep = d.P.copy()
            if n == 'legs':                                                                   # inventory only: the feet apart, so it reads as two legs and not as a column
                low = d.P[:, 1] < 66; d.P[low, 0] += np.sign(d.P[low, 0]) * (66 - d.P[low, 1]) * .28
            d.P = d.P - np.rint((d.P[d.F].max((0, 1)) + d.P[d.F].min((0, 1))) / 2); d.model().save(f'{n}-i.bin'); d.P = keep
        elif sex == 'm': d.save_inventory(f'{n}-i.bin')
