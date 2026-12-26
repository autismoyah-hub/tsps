"""Storm hood: dark seal hide tight round crown, cheeks and neck, the crown drawn to one blunt point that bends over behind; a broad band of pale
bone across the eyes with one long black slit; a lighter flap over nose and mouth; a short collar. After picture.png. Run by `osrs.py build`.
All of it is new: of the donor (30073) only what it hides and how it hangs in the bag is used."""
import numpy as np
from osrskit.gear import Donor, ladder
from osrskit.sculpt import Skin
from osrskit.colour import hsl, lighter

# the sides and the back lie away from the light: painted no darker than the front, they come out darker
HIDE = ladder(5, 2, (18, 34, 35, 27, 34)); FLAP = ladder(6, 2, (42, 49, 55)); BONE = ladder(7, 2, (62, 72, 82)); BLACK = hsl(5, 1, 3)


class Section(tuple):
    """Left and right half of a section; dup: its points a second time, for a hard edge."""


def sec(s, half, new=False):
    """Half a section, x >= 0, from the front round to the back -> (left half, right half)."""
    a = [s.v(x, u, b, new=new) for x, u, b in half]; S = Section((a, [i if x == 0 else s.v(-x, u, b, new=new) for i, (x, u, b) in zip(a, half)])); S.dup = {}; return S


def tri(s, *p):
    if len(set(p[:3])) == 3: s.tri(*p)


def quad(s, a, b, c, d, col, turn=0, cheek=False):
    s._pri = max(s._pri, 7) if s._part == 'hide' and (col in FLAP or cheek) else 6 if s._part != 'band' else s._pri          # the flap must show over the wearer's beard
    if turn: a, b, c, d = b, c, d, a
    tri(s, a, b, c, col); tri(s, c, d, a, col)


def strips(s, A, B, cols, turn='', front=True, skip=(), hard=0, cheek=False):
    """Skin between two sections: cols[0] is the flat front between the two halves, cols[k + 1] the strip from point k to k + 1; turn: a digit a strip, which way it is cut."""
    if hard:                                                     # the front has points of its own along the ridge at `hard`: the light breaks there, as in the picture
        ways = turn or '0' * (len(A[0]) - 1)
        def again(S):
            for i in S[0][:hard + 1] + S[1][:hard + 1]:
                if i not in S.dup: S.dup[i] = s.v(*s.P[i], new=True)
            return tuple([S.dup[i] for i in h[:hard + 1]] for h in S)
        strips(s, again(A), again(B), cols, ways[:hard]); skip, front = tuple(range(hard)), False
    if front: quad(s, A[1][0], A[0][0], B[0][0], B[1][0], cols[0])
    for a, b in zip(A, B):
        for k in range(len(a) - 1):
            if k not in skip: quad(s, a[k], a[k + 1], b[k + 1], b[k], cols[k + 1], int(turn[k]) if turn else 0, cheek and k == 1)


def hood():
    s = Skin(); s.part('hide', 1, priority=6); H, F = HIDE, FLAP
    #          flap edge      flap's outer     temple           ear             behind it       nape
    J = sec(s, [(3, 166, -18), (6, 166, -17), (10, 166, -9), (10, 166, -2), (7, 167, 6), (0, 167, 8)])          # in the collar
    K = sec(s, [(5, 173, -20), (8, 174, -18), (12, 174, -9), (11, 174, -2), (7, 175, 5), (0, 175, 7)])
    M = sec(s, [(7, 182, -21), (10, 182, -18), (12, 183, -7), (12, 183, 0), (8, 183, 7), (0, 183, 10)])          # under the band
    U = sec(s, [(7, 190, -19), (10, 190, -16), (12, 190, -7), (12, 190, 0), (8, 189, 8), (0, 189, 11)])          # over it
    A = sec(s, [(6, 198, -15), (9, 196, -13), (11, 196, -6), (10, 195, 1), (7, 194, 7), (0, 194, 9)])
    B = sec(s, [(5, 206, -6), (8, 203, -5), (9, 201, -1), (9, 199, 3), (6, 198, 7), (0, 197, 8)])
    C = sec(s, [(4, 210, 4), (6, 207, 4), (7, 205, 5), (6, 202, 7), (4, 200, 9), (0, 199, 9)])
    D = sec(s, [(4, 208, 12), (5, 204, 11), (0, 200, 11)]); T = sec(s, [(3, 200, 19), (3, 196, 17), (0, 195, 15)])
    six = lambda h: [h[i] for i in (0, 0, 1, 1, 2, 2)]
    strips(s, J, K, [F[2], F[0], H[3], H[2], H[2], H[2]], '00101', cheek=True); strips(s, K, M, [F[2], F[0], H[3], H[2], H[2], H[2]], '01010', cheek=True)
    strips(s, M, U, [0, 0, 0, H[2], H[2], H[2]], '00010', front=False, skip=(0, 1))                                                    # the band lies in front of the rest
    strips(s, U, A, [H[4], H[4], H[3], H[2], H[2], H[2]], '10010', hard=1); strips(s, A, B, [H[4], H[4], H[3], H[2], H[2], H[2]], '10101', hard=1)
    strips(s, B, C, [H[4], H[4], H[3], H[2], H[1], H[1]], '10010', hard=1); E = Section((six(D[0]), six(D[1]))); E.dup = D.dup; strips(s, C, E, [H[4], H[4], H[3], H[2], H[1], H[1]], hard=1)
    strips(s, D, T, [H[4], H[4], H[3]], '10'); s.cap([T[0][0], T[0][1], T[0][2], T[1][1], T[1][0]], H[2])

    # ---- the band: its own points, so that its edge stays hard; two units proud, a lip back to the hide all round, the slit cut in it
    s.part('band', 1, priority=7); W = BONE; new = lambda p: sec(s, p, new=True)
    lo = new([(8, 181, -22), (12, 181, -17), (13, 182, -8), (13, 184, -5)]); hi = new([(8, 191, -22), (12, 191, -17), (13, 191, -8), (13, 189, -5)])
    sl = new([(8, 185, -22), (10, 185, -20), (11, 186, -18), (11, 187, -18), (10, 188, -20), (8, 188, -22)])
    quad(s, lo[1][0], lo[0][0], sl[0][0], sl[1][0], W[1]); quad(s, sl[1][5], sl[0][5], hi[0][0], hi[1][0], W[1]); q = sl; quad(s, q[1][0], q[0][0], q[0][5], q[1][5], BLACK)
    m, u = M, U; s._pri = 6; quad(s, m[1][0], m[0][0], lo[0][0], lo[1][0], W[0]); quad(s, hi[1][0], hi[0][0], u[0][0], u[1][0], W[2])
    for a, b, c, d, e, f in zip(lo, hi, sl, q, m, u):
        s._pri = 7; quad(s, a[0], a[1], c[1], c[0], W[1]); s.tri(a[1], c[2], c[1], W[1]); quad(s, a[1], b[1], c[3], c[2], W[1]); s.tri(b[1], c[4], c[3], W[1]); quad(s, b[1], b[0], c[5], c[4], W[1])
        quad(s, a[1], a[2], b[2], b[1], W[1]); quad(s, a[2], a[3], b[3], b[2], W[0])
        quad(s, d[0], d[1], d[4], d[5], BLACK); quad(s, d[1], d[2], d[3], d[4], BLACK)
        s._pri = 6; quad(s, e[0], e[1], a[1], a[0], W[0]); quad(s, e[1], e[2], a[2], a[1], W[0]); s.tri(e[2], a[3], a[2], W[0])
        quad(s, f[0], f[1], b[1], b[0], W[2]); quad(s, f[1], f[2], b[2], b[1], W[2]); s.tri(f[2], b[3], b[2], W[2]); quad(s, e[2], f[2], b[3], a[3], W[0])

    # ---- the collar: thick, wider below, its rim standing off the neck; shut below down to the neck of the body
    s.part('collar', 1, priority=6); P = FLAP
    R = sec(s, [(5, 167, -20), (10, 167, -17), (13, 167, -9), (13, 167, -2), (9, 168, 8), (0, 168, 11)]); O = sec(s, [(6, 161, -21), (12, 161, -17), (14, 161, -9), (14, 161, -1), (10, 162, 9), (0, 162, 12)])
    strips(s, J, R, [P[2]] * 6, '01010'); strips(s, O, R, [P[1], P[1], P[0], P[0], P[1], P[1]], '10101')
    n = [s.v(7, 164, -8, 2), s.v(7, 165, 4, 2), s.v(-7, 165, 4, 2), s.v(-7, 164, -8, 2)]
    s.bridge(O[0] + O[1][-2::-1], n, HIDE[0]); return s


for sex in 'mf':
    d = Donor(30073, sex).clear(); d.add(hood(), 'own', priority='own', warp=False)
    if sex == 'f': own = np.unique(d.F); d.P[own] = d.P[own] * (.92, .94, .88) + (0, 162 - .94 * 164, 3)          # her head is smaller and lies further back; the kit's own carry pinched the point
    d.save(f'head-{sex}.bin')
    if sex == 'm': d.C = np.array([lighter(c, 7) if c in HIDE[1:4] else c for c in d.C]); d.save_inventory('head-i.bin')          # in the bag the dark side went black
