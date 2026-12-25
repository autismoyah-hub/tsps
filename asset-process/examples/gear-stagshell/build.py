"""Stagshell: a knight wearing a stag beetle. Helm authored whole on the bare head; body and legs on Justiciar's meshes, whose fit,
labels and seams are kept. The one idea: mandibles on the brow, wing-cases on the back that part over a rust underwing."""
import numpy as np
from osrskit.gear import Donor, ladder
from osrskit.sculpt import Skin
from osrskit.colour import hsl, split

SHELL = ladder(31, 2, (4, 8, 12, 17, 23, 30))          # the case: oil-dark petrol
BRASS = ladder(6, 4, (28, 38, 48, 60))                 # every edge
CASE = ladder(30, 2, (9, 19, 27, 35))                 # the wing-cases: they face away from the light, so they are painted lighter
WING = ladder(4, 5, (9, 13, 18, 24))                   # the soft thing under the case
EYE, GLINT, PIT = hsl(4, 7, 50), hsl(6, 7, 76), hsl(31, 2, 2)


def horn(s, pts, r, col, n=5, flat=1.):
    """A tapering curved horn: pts from root to point, r the radius at each, col one colour per segment (or a list per segment)."""
    rings = []
    for i, (p, q) in enumerate(zip(pts[:-1], r)):
        d = np.array(pts[i + 1], float) - pts[max(i - 1, 0)]; rings.append(s.ring(p, q, q * flat, n, axis=d))
    s.cap(rings[0], col[0] if not isinstance(col[0], list) else col[0][0])
    for a, b, c in zip(rings, rings[1:], col): s.between(a, b, c, both=False)
    s.fan(rings[-1], pts[-1], col[-1])


def helm():
    s = Skin(); s.part('shell', 1); S, B = SHELL, BRASS
    N = [s.v(7, 164, -8, 2), s.v(7, 165, 4, 2), s.v(-7, 165, 4, 2), s.v(-7, 164, -8, 2)]                 # the donor's own neck ring
    # sections run from the front middle round +x to the back: front, beside the nose, cheek, temple, behind the ear, nape, back
    J = s.cut([(0, 164, -18), (3, 165, -17), (8, 168, -12), (10, 169, -5), (11, 167, 2), (7, 166, 6), (0, 165, 7)])                       # the nape flares: a dark step under the skull
    E = s.cut([(0, 166, -19), (3, 167, -18), (8, 170, -13), (11, 171, -5), (12, 169, 2), (7, 168, 7), (0, 167, 8)])
    M = s.cut([(0, 172, -21), (3, 173, -20), (9, 175, -13), (11, 175, -6), (10, 174, 1), (6, 173, 4), (0, 173, 5)])
    U = s.cut([(0, 179, -21), (2, 178, -20), (10, 182, -13), (12, 181, -6), (11, 181, 2), (6, 180, 6), (0, 180, 6)])
    L = s.cut([(0, 183, -21), (2, 184, -20), (10, 188, -13), (12, 187, -6), (11, 187, 2), (6, 187, 5), (0, 187, 6)])
    T = s.cut([(0, 188, -21), (2, 189, -21), (9, 192, -15), (11, 192, -6), (10, 191, 1), (6, 191, 5), (0, 191, 5)])
    C = s.cut([(0, 196, -16), (2, 196, -15), (6, 196, -11), (8, 196, -6), (7, 196, -1), (4, 195, 2), (0, 195, 3)])
    s.bridge(N, J, PIT)
    s.between(J, E, [PIT, B[1], B[2], B[2], B[2], B[2]]); s.between(E, M, [PIT, S[3], S[3], S[4], S[4], S[4]]); s.between(M, U, [B[1], S[4], S[3], S[2], S[1], S[2]])
    s.between(U, L, [B[2], 0, S[1], S[0], S[0], S[1]], skip=(1,))
    for sd in (1, -1):
        o = s.opening(sd, [U, L], 1); i = [s.v(sd * 3, 180, -17), s.v(sd * 9, 183, -12), s.v(sd * 9, 186, -12), s.v(sd * 3, 183, -17)]
        s.bridge(o, i, PIT); s.tri(i[0], i[1], i[2], EYE); s.tri(i[2], i[3], i[0], GLINT)
    s.between(L, T, [B[3], B[2], B[1], S[2], S[1], S[2]]); s.between(T, C, [B[2], S[5], S[4], S[3], S[2], B[1]]); s.fan(C, (0, 198, -7), lambda i: B[1] if i in (0, 13) else S[4])
    for sd in (1, -1):
        horn(s, [(sd * 9, 177, -15), (sd * 6, 170, -20), (sd * 2, 165, -20)], [3, 2.5], [B[1], B[2]], 4)          # the mouth parts
        horn(s, [(sd * 8, 189, -13), (sd * 14, 195, -10), (sd * 18, 203, -6), (sd * 16, 212, -7), (sd * 11, 217, -12), (sd * 5, 217, -16)],
             [4.4, 4, 3.4, 2.8, 1.9], [[S[2], S[4], S[4], S[3], S[2]], [S[2], S[5], S[5], S[3], S[2]], [B[0], B[2], B[2], B[1], B[0]], [B[1], B[3], B[3], B[2], B[1]], B[3]], 5)
        horn(s, [(sd * 17, 203, -7), (sd * 10, 207, -10)], [3], [B[2]], 4)                                          # the inner tooth
    return s


def cases():
    """One wing-case (the other is its mirror): convex, split from its twin by a widening gap. Like a real cape it has an outside
    painted over the legs and a lining under everything (add's `lining`)."""
    s = Skin()
    #        up   inner edge     ridge     outer slope   edge       (x, back)
    rows = [(161, (2, 10), (5, 13), (10, 13), (14, 7)), (154, (1, 16), (7, 20), (15, 18), (19, 9)), (141, (1, 18), (8, 23), (16, 21), (21, 10)),
            (127, (1, 19), (8, 25), (16, 22), (21, 11)), (113, (3, 20), (9, 26), (16, 23), (20, 13)), (100, (5, 22), (10, 27), (15, 24), (17, 17))]
    s.part('case', 8); R = []
    for h, a, b, c, e in rows:
        m = (a[0] + 2, h, a[1] + 1.4); w = (e[0] - 1.6, h, e[1] + 2.4); g = [(b[0] + t * (c[0] - b[0]), h, b[1] + t * (c[1] - b[1]) - .6 * (t in (.2, .45))) for t in (.2, .45)]   # a groove
                                        # the brass lips
        R.append(s.pts(((a[0], h, a[1]), m, (b[0], h, b[1]), *g, (c[0], h, c[1]), w, (e[0], h, e[1]))))
    tip = s.v(10, 85, 25)
    for i, (a, b) in enumerate(zip(R, R[1:])):
        for k in range(7): s.quad(a[k], a[k + 1], b[k + 1], b[k], [BRASS[3], CASE[2], CASE[3], CASE[0], CASE[3] if 0 < i < 4 else CASE[2], CASE[1], BRASS[1]][k], k % 2)
    for k in range(7): s.tri(R[-1][k], R[-1][k + 1], tip, BRASS[2] if k in (0, 6) else CASE[0] if k == 3 else CASE[2])
    return s


def body(sex):
    d = Donor(22327, sex); up = 0 if sex == 'm' else -3
    blue, gold, iron = (d.near(colour_is=f) for f in (lambda h, s, l: h == 42, lambda h, s, l: h in (4, 6), lambda h, s, l: s == 0 and h == 58))
    star = d.near(label=8, up=(114, 156), front=True) & gold; rest = ~(blue | gold | iron)
    d.ramp(lambda *c: True, WING[:3], blue); d.ramp(lambda *c: True, BRASS, gold); d.ramp(lambda *c: True, SHELL[1:], iron); d.ramp(lambda *c: True, SHELL[:2], rest); d.paint(star, SHELL[3])
    # the case parts over the belly: an inverted V of underwing, its lips brass
    chest = lambda: d.near(label=(8, 4), front=True, up=(100, 160 + up)) & (d.pri == 3)
    d.slice((1, 0, 0), (1, 0, 0), chest()); d.slice((-1, 0, 0), (1, 0, 0), chest())
    for sd in (1, -1):
        n = np.array([sd * 34, 15, 0.]); d.slice((0, 146 + up, 0), n, chest()); d.slice(np.array([0, 146 + up, 0]) + n / np.linalg.norm(n) * 2, n, chest())
    q = d.cen; m = chest(); t = (np.abs(q[:, 0]) * 34 + (q[:, 1] - 146 - up) * 15) / np.hypot(34, 15)
    d.paint(m & (t < 0), WING[2]); d.paint(m & (t >= 0) & (t < 2), BRASS[2]); d.paint(m & (np.abs(q[:, 0]) < 1) & (q[:, 1] > 146 + up), BRASS[2])
    # the belly's rings
    for h in (138, 130, 122): d.band((0, h + up, 0), (0, 1, 0), 2, WING[0], d.near(label=(8, 4), front=True, colour_is=lambda h, s, l: h == 4) & (d.pri == 3))
    back = d.near(label=8, front=False, x=(0, 9), up=(108, 150)); d.paint(back, WING[2])
    g = d.verts(label=(21, 25), where=lambda P: (P[:, 1] > 161 + 1.5 * up) & (np.abs(P[:, 0]) < (27 if sex == 'm' else 20)))
    w = 1. if sex == 'm' else .74                                                                          # shoulders: each lame ends in a spur, the top one highest
    for lo, hi, x, u in ((154, 158, 5, 6), (148, 153, 3.5, 3), (140, 145, 2.5, 1)):
        d.move(d.verts(label=(21, 25), where=lambda P: (np.abs(P[:, 0]) > 34 * w) & (np.abs(P[:, 2]) < 2) & (P[:, 1] >= lo + up) & (P[:, 1] <= hi + up)), x=x * w, up=u)
    d.shave(g, (26, 150, 0) if sex == 'm' else (19, 146, 0), (12, 14.5, 12)); d.add(cases(), 'own', priority=3, mirror=True, lining=(SHELL[0], 0), tag='case'); return d


def legs(sex):
    d = Donor(22328, sex); blue, gold, iron = (d.near(colour_is=f) for f in (lambda h, s, l: h == 42, lambda h, s, l: h == 6, lambda h, s, l: h in (58, 53)))
    d.ramp(lambda *c: True, SHELL[:3], ~(blue | gold | iron)); d.ramp(lambda *c: True, WING, blue); d.ramp(lambda *c: True, BRASS, gold); d.ramp(lambda *c: True, SHELL[1:5], iron)
    cloth = lambda: d.near(colour_is=lambda h, s, l: h == 4)
    d.paint(cloth(), WING[2]); d.slice((0, 0, 0), (1, 0, 0), cloth())
    for h in (102, 90, 78, 66): d.band((0, h, 0), (0, 1, 0), 2.5, WING[0], cloth())
    hem = d.verts(where=lambda P: (np.abs(P[:, 0]) < 2) & (P[:, 1] < 68) & (np.abs(P[:, 2]) > 8)); d.move(hem, up=-7); mid = d.verts(faces=cloth(), where=lambda P: (np.abs(P[:, 0]) < 8.5) & (P[:, 1] < 106)); d.L[mid] = 41      # the middle hangs from the pelvis, not from one leg
    k = d.verts(label=(33, 36), where=lambda P: P[:, 2] < -8); d.move(k, up=2, back=-3)                  # knee cops
    d.log.append(f'{len(hem)} hem points lowered'); return d


for sex in 'mf':
    h = Donor(26382, sex).clear(); h.add(helm(), 'own', priority=6)
    if sex == 'f': h.scale(h.verts(label=1), (0, 178, -5), (.93, .93, .86)).move(h.verts(label=1), back=.6).move(h.verts(label=1, where=lambda P: (P[:, 1] < 179) & (P[:, 2] < -10)), back=1)                                # her head is smaller than the general carry gives
    for n, d in (('head', h), ('body', body(sex)), ('legs', legs(sex))):
        d.save(f'{n}-{sex}.bin')
        if sex == 'm': d.save_inventory(f'{n}-i.bin', without=('case',))
