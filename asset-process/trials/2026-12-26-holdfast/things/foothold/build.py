"""The Foothold: half a ship's anchor on a staff. One skin, drawn up the shaft from the hand (up 0), the fluke toward the front (-back); then held as the
real Elder maul is held. The points of the outline are read off picture.png in its pixels: at(px, py) -> (up, back)."""
import numpy as np
from osrskit.gear import bind_like, lay_flat
from osrskit.sculpt import Skin
from osrskit.colour import hsl

REF, K = 21003, 151 / 1174
IRON, WARM, DARK, FOOT = hsl(5, 0, 26), hsl(4, 0, 31), hsl(5, 0, 20), hsl(5, 0, 24)          # collar and hub, the arm's back, undersides, the foot
STEEL, STONE, TOP = hsl(8, 0, 66), hsl(7, 0, 62), hsl(7, 0, 66); WOOD, WOOD2 = hsl(5, 3, 31), hsl(5, 3, 28)


def crisp(m, least=32):
    """The light breaks at every edge sharper than `least` degrees, as in the painting: there the two planes get corners of their own."""
    F = m.F; V = np.array(m.V, float); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None]; up = list(range(len(F))); own = {}
    def root(i):
        while up[i] != i: i = up[i]
        return i
    for i, f in enumerate(F):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            e = tuple(sorted((int(f[a]), int(f[b])))); j = own.setdefault(e, i)
            if j != i and n[i] @ n[j] > np.cos(np.radians(least)): up[root(i)] = root(j)
    new, at, G = [], {}, []
    for i, f in enumerate(F): G.append([at.setdefault((root(i), int(v)), len(at)) for v in f])
    for (g, v) in at: new.append(v)
    m = m.copy(); m.d['faces'] = G; m.d['vertices'] = [m.d['vertices'][v] for v in new]; L = m.d['vertex_skins']; m.d['vertex_skins'] = [L[v] for v in new] if L else L; return m


def make(wood=3.9, cut=0, head=1.0, out=0, fist=()):
    """wood: half the staff's width; cut: how much shorter the staff is; head: how much larger the head ; out: how much further the stone stands out (these for the inventory);
    fist: from where to where the staff is cut away under the hand, as on most real ones (only worn)."""
    s = Skin(); base = 94
    def p(x, px, py, dx=0):                                                                   # a point of the head
        u, b = (1220 - py) * K - 25.7, (px - 647) * K; return s.v(x * head, (u - base) * head + base - cut, b * head)
    def octo(u, h, c): return [s.v(x, u, b) for x, b in ((h, -c), (h, c), (c, h), (-c, h), (-h, c), (-h, -c), (-c, -h), (c, -h))]
    def wrap(A, B, col): [s.quad(A[i], A[(i + 1) % 8], B[(i + 1) % 8], B[i], col(i) if callable(col) else col) for i in range(8)]
    # the foot and the staff
    s.part('foot', 50, flat=True); f = wood * 1.17; A = octo(-26, 2.6, 1.3); s.cap(A, DARK); B = octo(-19.5, f, f * .45); wrap(A, B, DARK); C = octo(-13.5, f, f * .45); wrap(B, C, FOOT); D = octo(-12, wood, wood * .42); wrap(C, D, IRON)
    s.part('staff', 50); h0 = 8.4 * head; E = octo(base - cut, wood, wood * .42); grain = lambda i: WOOD if i % 2 == 0 else WOOD2
    if fist: a, b = (octo(u, wood, wood * .42) for u in fist); wrap(D, a, grain); s.cap(a, WOOD2); s.cap(b, WOOD2); wrap(b, E, grain)
    else: wrap(D, E, grain)
    # the hub, eight-sided: open to the front for the arm, to the back for the collar
    s.part('hub', 50, flat=True); F = octo(base - cut, h0, h0 * .58); wrap(E, F, DARK)
    def level(a): return [p(x * d, px, py) for d, q in ((1, a), (-1, a[::-1])) for x, px, py in q]        # front corner, .. round to the back; given for one side, from the arm to the collar
    side = lambda P, Q, R, S: [p(*P), p(*R), p(*S), p(-S[0], *S[1:]), p(-R[0], *R[1:]), p(-P[0], *P[1:]), p(-Q[0], *Q[1:]), p(*Q)]
    L1 = side((9.5, 601, 232), (5, 550, 211), (9.5, 688, 232), (6, 726, 228)); L2 = side((9.5, 601, 120), (4, 561, 83), (9.5, 690, 147), (6, 724, 138)); L3 = side((7.8, 609, 62), (4.6, 587, 62), (7.8, 686, 62), (4.6, 708, 62))
    top = side((6.2, 614, 48), (3.8, 598, 48), (6.2, 680, 48), (3.8, 697, 48))
    wrap(F, L1, DARK); [s.quad(L1[i], L1[(i + 1) % 8], L2[(i + 1) % 8], L2[i], IRON) for i in (0, 4)]; wrap(L2, L3, IRON); wrap(L3, top, WARM); s.cap(top, WARM)
    # the arm: a back, a ridge down each side, an inner edge
    s.part('arm', 50, flat=True)
    ring = lambda o, r, i: ([p(d * o[0], *o[1:]) for d in (1, -1)], [p(d * r[0], *r[1:]) for d in (1, -1)], [p(d * i[0], *i[1:]) for d in (1, -1)])
    R1 = ring((3, 445, 110), (6.5, 477, 145), (3, 495, 212)); R2 = ring((4, 354, 172), (6, 400, 195), (3, 444, 234)); R3 = ring((3, 274, 270), (6, 341, 306), (4, 405, 295)); A4 = ring((3, 250, 377), (5, 289, 444), (2, 434, 350))
    Q, P, P1, Q1 = (L2[7], L2[6]), (L2[0], L2[5]), (L1[0], L1[5]), (L1[7], L1[6]); O, G, N = R1
    s.quad(Q[0], Q[1], O[1], O[0], WARM); s.quad(Q1[0], Q1[1], N[1], N[0], DARK)
    for d in (0, 1): s.quad(Q[d], P[d], G[d], O[d], WARM); s.tri(P[d], P1[d], G[d], IRON); s.tri(P1[d], N[d], G[d], IRON); s.tri(P1[d], Q1[d], N[d], IRON)
    for X, Y in ((R1, R2), (R2, R3), (R3, A4)):
        s.quad(X[0][0], X[0][1], Y[0][1], Y[0][0], WARM); s.quad(X[2][0], X[2][1], Y[2][1], Y[2][0], DARK)
        for d in (0, 1): s.quad(X[0][d], X[1][d], Y[1][d], Y[0][d], WARM); s.quad(X[1][d], X[2][d], Y[2][d], Y[1][d], WARM if Y is A4 else IRON)
    s.part('fluke', 50, flat=True); e1, e2, e3 = p(0, 247, 396), p(0, 274, 524), p(0, 407, 402); O, G, N = A4
    for d in (0, 1): s.quad(O[d], G[d], e2, e1, STEEL); s.quad(G[d], N[d], e3, e2, STEEL)
    s.tri(O[0], O[1], e1, STEEL); s.tri(N[0], N[1], e3, STEEL)
    # the collar, and the stone that stands through it
    s.part('collar', 50, flat=True); up, dn = ([p(x, px, y) for x, px in ((10, 762), (8.6, 876), (-8.6, 876), (-10, 762))] for y in (145, 220))
    s.quad(L2[1], L1[1], dn[0], up[0], IRON); s.quad(L2[4], L1[4], dn[3], up[3], IRON)
    for i in range(3): s.quad(up[i], dn[i], dn[i + 1], up[i + 1], IRON)
    plan = ((7.6, 762), (6.4, 860), (-6.4, 860), (-7.6, 762), (-4, 738), (4, 738))
    for lip, hub, y1, y2, c in ((up, L2, 80 - out, 57 - out, WARM), (dn, L1, 277 + out, 286 + out, DARK)):
        loop = lip + [hub[3], hub[2]]; s.tri(hub[1], hub[2], lip[0], c); s.tri(hub[4], hub[3], lip[3], c)
        yl = 145 if hub is L2 else 220; a, b, t = ([p(x * k, 795 + (px - 795) * m, y) for x, px in plan] for k, m, y in ((1, 1, yl), (1, 1, y1), (.72, .74, y2)))
        s.part('collar', 50, flat=True); [s.quad(loop[i], loop[(i + 1) % 6], a[(i + 1) % 6], a[i], c) for i in range(6)]
        s.part('stone', 50, flat=True); [s.quad(a[i], a[(i + 1) % 6], b[(i + 1) % 6], b[i], STONE) for i in range(6)]; [s.quad(b[i], b[(i + 1) % 6], t[(i + 1) % 6], t[i], TOP if hub is L2 else STONE) for i in range(6)]; s.cap(t, TOP if hub is L2 else STONE)
    return crisp(s.finish())


if __name__ == '__main__':
    m = make(fist=(-2, 3))
    for x in 'mf': bind_like(m, REF, (0, 0, 0), x, axes=((0, 1, 0), (0, 0, -1))).save(f'weapon-{x}.bin')
    lay_flat(make(wood=8, cut=30, head=1.15, out=16)).save('weapon-i.bin')
