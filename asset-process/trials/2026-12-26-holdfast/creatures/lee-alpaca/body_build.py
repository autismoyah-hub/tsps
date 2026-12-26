"""An alpaca with its back to a gale that never stops. One closed skin: the wool is a stack of rows, each a strip from a root line to a ragged hem, whose underside runs back
in to the root line of the row beneath. Places are (x, up, back), one half with x >= 0; both halves are laid by `half`. build.py -> model.bin"""
import math
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h, lighter
WOOL, UNDER, UNDER2 = h(3, 3, 35), h(3, 3, 16), h(3, 3, 24)
HIDE, HIDE2, HIDE3 = h(3, 2, 48), h(3, 2, 41), h(3, 2, 33)
EAR, EAR2 = h(3, 2, 44), h(3, 2, 28)
FACE, FACE2, MOUTH, HOOF, HOOF2, EYE = h(8, 0, 20), h(8, 0, 15), h(8, 0, 7), h(8, 0, 14), h(8, 0, 9), h(8, 0, 3)
s = Skin(); s.part('wool')
EARS = {}
own = {}                        # wool face -> its lock
under = []                      # the faces that keep vertices of their own, so that a hem stays an edge in the smooth light
SIDE = 1
UNLIKE = {}                     # places of the creature's right side that differ from its left: filled below


def P(p, lab):
    if SIDE < 0: p = UNLIKE.get(p, p)
    return s.v(SIDE * p[0], p[1], p[2], label=lab)


def tri(a, b, c, col):
    if len({a, b, c}) == 3: s.tri(a, b, c, col)


def quad(a, b, c, d, col, turn=0):
    if turn: tri(a, b, d, col); tri(b, c, d, col)
    else: tri(a, b, c, col); tri(a, c, d, col)


tone = lambda col, a, b: UNDER2 if col == UNDER and s.P[a][1] + s.P[b][1] > 290 and s.P[a][2] > -115 else col


def zipp(a, b, col, hide=False, even=40):
    """Skin between two lines of any counts: of all ways the one with the shortest edges, `even` holding it from running ahead on one of them."""
    n0, na, nb = len(s.F), len(a), len(b); d = lambda i, j: math.dist(s.P[a[i]], s.P[b[j]]) + even * abs(i / (na - 1) - j / (nb - 1)); best = {(0, 0): (0, None)}
    for i in range(na):
        for j in range(nb):
            if i or j: best[i, j] = min((best[q][0] + d(i, j), q) for q in ((i - 1, j), (i, j - 1)) if q in best)
    i, j = na - 1, nb - 1
    while i or j:
        p, q = best[i, j][1]; tri(a[p], a[i], b[j], tone(col, a[i], b[j])) if p < i else tri(a[i], b[j], b[q], tone(col, a[i], b[j])); i, j = p, q
    if hide: under.extend(range(n0, len(s.F)))


# ---- the wool: name, joint, root line (front to back), hem ('n' notch, 't' tip), tone of each lock
ROWS = [
 ('crown', 'head', [(0, 185, -119), (9, 182, -117), (11, 180, -107), (0, 182, -102)],
  [('n', 0, 175, -140), ('t', 8, 170, -144), ('n', 14, 172, -132), ('t', 20, 163, -128), ('n', 19, 171, -112), ('t', 16, 173, -96), ('n', 0, 177, -91)], [3, 0, -2]),
 ('fringe', 'head', [(0, 177, -132), (11, 175, -127), (15, 171, -117), (14, 170, -105), (0, 174, -97)],
  [('t', 0, 152, -158), ('n', 8, 163, -144), ('t', 13, 154, -145), ('n', 16, 166, -125), ('t', 19, 146, -122), ('n', 19, 160, -108), ('t', 0, 166, -58)], [4, -1, 2, -4]),
 ('throat', 'neck2', [(0, 141, -127), (8, 142, -126), (14, 150, -118), (12, 160, -101), (0, 166, -90)],
  [('n', 0, 135, -123), ('t', 6, 126, -122), ('n', 14, 138, -116), ('t', 21, 124, -121), ('n', 20, 147, -106), ('t', 27, 131, -108), ('n', 19, 158, -78), ('t', 15, 161, -64), ('n', 0, 165, -68)], [-6, -1, 3, -4]),
 ('neck', 'neck', [(0, 134, -116), (12, 137, -112), (15, 145, -101), (18, 157, -80), (0, 163, -70)],
  [('n', 0, 120, -114), ('t', 9, 100, -115), ('n', 18, 122, -107), ('t', 27, 104, -111), ('n', 28, 130, -95), ('t', 31, 112, -98), ('n', 25, 147, -67), ('t', 22, 156, -53), ('n', 0, 163, -48)], [1, -7, 4, -4]),
 ('mantle', 'chest', [(0, 124, -109), (14, 127, -103), (18, 144, -82), (17, 154, -59), (0, 160, -56)],
  [('t', 0, 78, -111), ('n', 11, 105, -108), ('t', 25, 78, -107), ('n', 34, 120, -83), ('t', 43, 104, -86), ('n', 28, 152, -28), ('t', 14, 162, -16), ('n', 0, 162, -18)], [-5, 2, 6, 3]),
 ('flank', 'chest', [(0, 107, -103), (18, 111, -95), (25, 127, -74), (22, 149, -36), (0, 158, -26)],
  [('n', 0, 84, -99), ('t', 12, 58, -97), ('n', 24, 88, -88), ('t', 37, 63, -89), ('n', 38, 104, -67), ('t', 45, 90, -70), ('n', 33, 137, 3), ('t', 17, 147, 4), ('n', 0, 150, 1)], [-6, -12, -1, -3]),
 ('skirt', 'chest', [(0, 88, -93), (14, 90, -88), (30, 112, -52), (29, 126, -20), (29, 135, -2)],
  [('t', 0, 46, -83), ('n', 12, 69, -83), ('t', 25, 45, -80), ('n', 35, 78, -57), ('t', 42, 61, -57), ('n', 38, 98, -21), ('t', 42, 77, -26), ('n', 35, 114, 4)], [-9, -5, -10, -13]),
 ('hem', 'chest', [(0, 72, -76), (19, 75, -65), (30, 92, -38), (32, 108, -10), (30, 117, -1)],
  [('n', 0, 58, -72), ('t', 13, 43, -65), ('n', 24, 61, -54), ('t', 35, 41, -48), ('n', 36, 70, -26), ('t', 38, 55, -26), ('n', 35, 86, -8), ('t', 36, 74, -8), ('n', 32, 106, 5)], [-14, -11, -14, -12]),
]
# a little unlike on its right side
for r in ROWS:
    for k, q in enumerate(r[3]):
        if q[0] == 't' and q[1] > 5: i = (q[1] * 7 + q[2] * 3 + k) % 5; UNLIKE[q[1:]] = (q[1] + (0, 1, -1, 0, 1)[i], q[2] + (3, -4, 5, -2, -5)[i], q[3] + (3, -3, 0, 4, -4)[i])


def wool():
    rear = []; hem = None; out = {}
    for name, lab, root, edge, tone in ROWS:
        s.part('wool ' + lab); R = [P(p, lab) for p in root]
        if hem is not None and name != 'throat': zipp(hem[:-2] if name == 'skirt' else hem, R, UNDER, True)
        H = [P(q[1:], lab) for q in edge]; kind = [q[0] for q in edge]; k = 0
        for i in range(len(R) - 1):
            n0 = len(s.F)
            c = lighter(WOOL, tone[i]); d = lighter(c, -2)
            if kind[k] == 'n':
                if name != 'crown' or i != 2: tri(R[i], H[k], H[k + 1], c)
                k += 1
            if name == 'crown' and i == 2: EARS[SIDE] = (R[i], H[k - 1], H[k])           # left open: the ear grows out of it
            tri(R[i], R[i + 1], H[k], c)
            if k + 1 < len(H): tri(R[i + 1], H[k], H[k + 1], d); k += 1
            own.update({f: (name, SIDE, i) for f in range(n0, len(s.F))})
        if name == 'crown': top = R
        if name in ('flank', 'skirt', 'hem'): rear += ([R[-1]] if name != 'flank' else []) + (H[-1:] if name != 'flank' else H[:-4:-1])
        if name == 'fringe': out['fringe'] = H
        if name == 'throat': out['throat'] = R
        hem = H
    s.part('wool head'); tri(top[0], top[1], top[2], lighter(WOOL, 3)); tri(top[0], top[2], top[3], lighter(WOOL, 3))
    return out, hem, rear


def head(fringe, J):
    s.part('head'); v = lambda *p: P(p, 'head'); j = lambda *p: P(p, 'jaw'); CH, CH2 = lighter(WOOL, -9), lighter(WOOL, -12)
    U = [v(0, 164, -137), v(8, 163, -134), v(13, 164, -127), v(16, 164, -117), v(15, 162, -107), v(0, 168, -93)]
    zipp(fringe, U, UNDER, True)
    ef, et, eb, ed, ec = v(10, 160, -132), v(14, 163, -126), v(15, 161, -118), v(13, 158, -126), v(12, 161, -125)
    a, b, c = v(10, 153, -131), v(9, 145, -129), v(15, 151, -121)
    quad(U[1], U[2], et, ef, CH); quad(U[2], U[3], eb, et, CH); tri(U[1], ef, a, FACE); tri(ef, ed, a, HIDE3); tri(a, ed, c, HIDE3); tri(ed, eb, c, CH); tri(eb, U[3], c, CH); tri(a, c, b, CH)
    tri(ef, et, ec, EYE); tri(et, eb, ec, EYE); tri(eb, ed, ec, EYE); tri(ed, ef, ec, EYE)
    tri(b, c, J[1], CH2); tri(J[1], c, J[2], CH2); tri(c, U[3], J[2], CH2); quad(U[3], U[4], J[3], J[2], CH2); tri(U[4], U[5], J[3], CH2); tri(U[5], J[4], J[3], CH2)
    # muzzle: bridge, side, lip, the mouth drawn in, jaw
    m = [v(0, 155, -147), v(5, 154, -146), v(8, 148, -143), v(7, 142, -142)]; n = [v(0, 149, -153), v(4, 148, -152), v(6, 144, -151), v(4, 140, -152)]; tip = v(0, 142, -155)
    base = [U[0], U[1], a, b]
    for k in range(3): quad(base[k], base[k + 1], m[k + 1], m[k], (FACE, FACE, FACE2)[k], k == 1)
    quad(m[0], m[1], n[1], n[0], FACE); no = v(6, 147, -149); tri(m[1], m[2], no, FACE); tri(m[1], no, n[1], FACE); tri(n[1], no, n[2], MOUTH); tri(no, m[2], n[2], FACE); quad(m[2], m[3], n[3], n[2], FACE2)
    lip = v(0, 140, -153); tri(n[0], n[1], tip, FACE); tri(n[1], n[2], tip, FACE); tri(n[2], n[3], tip, FACE2); tri(n[3], lip, tip, FACE2)
    g = [v(5, 142, -141), v(3, 140, -149), v(0, 140, -150)]                                                                       # the mouth's line lies in
    tri(b, m[3], g[0], MOUTH); quad(m[3], n[3], g[1], g[0], MOUTH); quad(n[3], lip, g[2], g[1], MOUTH)
    l = [j(7, 140, -141), j(4, 138, -150), j(0, 138, -151)]; w = [j(4, 136, -140), j(3, 135, -147), j(0, 135, -148)]; w0 = j(0, 136, -140)
    tri(b, g[0], l[0], MOUTH); quad(g[0], g[1], l[1], l[0], MOUTH); quad(g[1], g[2], l[2], l[1], MOUTH)
    quad(l[0], l[1], w[1], w[0], FACE); quad(l[1], l[2], w[2], w[1], FACE); quad(w[0], w[1], w[2], w0, FACE2); tri(b, l[0], w[0], FACE2); tri(b, w[0], J[1], FACE2); quad(J[1], w[0], w0, J[0], FACE2)


def ring(cx, y, zf, zb, w, lab, inn=None):
    """A leg's section, six corners: front outer, outer, back outer, back inner, inner, front inner."""
    d = zb - zf; i = w if inn is None else inn; f = lambda x, z, up=0: P((round(cx + x), y + up, round(z)), lab)
    return [f(w * .5, zf), f(w, zf + d * .5), f(w * .5, zb), f(-i * .5, zb), f(-i, zf + d * .5), f(-i * .5, zf)]


def shaft(A, B, col, turn=(0, 1, 0, 1, 0, 1)):
    for k in range(6): n = (k + 1) % 6; quad(A[k], A[n], B[n], B[k], col if isinstance(col, int) else col[k], turn[k])


def hoof(A, cx, y, zf, zb, lab):
    """Black and cloven: two toes that part from the front to the heel."""
    f = lambda x, up, z: P((cx + x, up, z), lab); T = ring(cx, y, zf, zb, 6, lab); fm, bm = f(0, y + 1, zf - 1), f(0, y, zb)
    for k in (0, 1, 3, 4): n = (k + 1) % 6; quad(A[k], A[n], T[n], T[k], HIDE2 if k in (1, 4) else HIDE)
    for a, b, p, q, m in ((A[5], A[0], T[5], T[0], fm), (A[2], A[3], T[2], T[3], bm)): tri(a, b, m, HIDE); tri(a, p, m, HIDE); tri(b, q, m, HIDE)
    for q, (fr, o, bk) in ((1, (T[0], T[1], T[2])), (-1, (T[5], T[4], T[3]))):
        tp, si, he, cl, hi = f(q * 4, 0, zf - 7), f(q * 8, 0, zf + 3), f(q * 7, 0, zb), f(q, 0, zb - 1), f(q * 2, 0, zf - 5)
        tri(fr, tp, si, HOOF); tri(fr, si, o, HOOF); quad(o, si, he, bk, HOOF2); quad(bk, he, cl, bm, HOOF2); tri(fr, fm, hi, HOOF); tri(fr, hi, tp, HOOF); tri(fm, bm, cl, HOOF2); tri(fm, cl, hi, HOOF2)
        tri(tp, si, he, HOOF2); tri(tp, he, cl, HOOF2); tri(tp, cl, hi, HOOF2)


def body(hem, rear):
    side = 'L' if SIDE > 0 else 'R'; s.part('trunk'); cut = lambda z, pts, lab: [P((x, y, z + (e[0] if e else 0)), lab) for x, y, *e in pts]
    # inside the wool: the lining, the floor and the fore leg
    Fl = [P(p, 'chest') for p in [(0, 80, -66), (15, 80, -63), (24, 86, -50), (27, 96, -24), (26, 102, -6)]]
    zipp(hem, Fl, UNDER, True)
    T = [cut(-5, [(0, 147), (15, 144), (27, 134), (29, 117), (22, 102), (0, 97)], 'loin'), cut(16, [(0, 149), (13, 146), (24, 136), (26, 119), (19, 104), (0, 99)], 'loin'),
         cut(33, [(0, 152), (15, 149), (26, 139, 3), (31, 114, -6), (15, 102, -3), (0, 101)], 'pelvis'), cut(50, [(0, 154), (17, 151), (34, 142), (36, 120), (12, 102), (0, 104)], 'pelvis'),
         cut(64, [(0, 149), (15, 147), (30, 137), (34, 117, 2), (14, 105, 1), (0, 107)], 'pelvis'), cut(69, [(0, 141), (9, 139), (20, 131), (22, 117, -1), (11, 109, -2), (0, 110, -3)], 'pelvis')]
    rr = rear + [Fl[-1]]; n0 = len(s.F); zipp(rr, T[0][:5], UNDER); under.extend(range(n0, len(s.F)))
    F = ring(21, 78, -53, -39, 6, 'F%s0' % side); s.part('floor'); n0 = len(s.F)
    quad(Fl[0], Fl[1], F[0], F[5], UNDER); tri(Fl[1], Fl[2], F[0], UNDER); tri(Fl[2], F[1], F[0], UNDER); tri(Fl[2], Fl[3], F[1], UNDER); tri(Fl[3], F[2], F[1], UNDER); tri(Fl[3], Fl[4], F[2], UNDER)
    quad(F[2], Fl[4], T[0][4], F[3], UNDER); tri(F[3], T[0][4], T[0][5], UNDER); tri(F[3], T[0][5], F[4], UNDER); tri(F[4], T[0][5], Fl[0], UNDER); tri(F[4], Fl[0], F[5], UNDER); under.extend(range(n0, len(s.F)))
    s.part('trunk'); hide = [HIDE, HIDE, HIDE, HIDE2, HIDE3]
    for i in range(5):
        for k in range(5):
            if k == 3 and i in (2, 3): continue
            quad(T[i][k], T[i][k + 1], T[i + 1][k + 1], T[i + 1][k], HIDE2 if i == 4 else hide[k], (i + k) % 2)
    E = T[5]; tr, tb = P((5, 134, 70), 'tail'), P((0, 127, 69), 'tail')
    for a, b in ((0, 1), (1, 2), (2, 3)): tri(tr, E[a], E[b], HIDE2)
    tri(tr, E[3], tb, HIDE3); tri(tb, E[3], E[4], HIDE3); tri(tb, E[4], E[5], HIDE3)
    s.part('tail'); t0, t1, t2, te = P((0, 133, 74), 'tail'), P((5, 124, 73), 'tail'), P((0, 120, 70), 'tail'), P((0, 101, 68), 'tail')
    quad(E[0], tr, t1, t0, HIDE); quad(tr, tb, t2, t1, HIDE3); tri(t0, t1, te, HIDE); tri(t1, t2, te, HIDE3)
    s.part('legs'); LEG = [HIDE, HIDE2, HIDE3, HIDE3, HIDE2, HIDE]; f0, f1, f2 = ('F%s%d' % (side, k) for k in range(3)); h0, h1, h2 = ('H%s%d' % (side, k) for k in range(3))
    A = F
    for y, zf, zb, w, lab in ((60, -52, -41, 6, f0), (48, -53, -40, 7, f1), (39, -52, -42, 5, f1), (28, -50, -42, 4, f1), (17, -51, -41, 5, f2)): B = ring(23, y, zf, zb, w, lab); shaft(A, B, LEG); A = B
    hoof(A, 23, 10, -53, -42, f2)
    A = [T[2][3], T[3][3], T[4][3], T[4][4], T[3][4], T[2][4]]
    for cx, y, zf, zb, w, inn, lab in ((24, 96, 28, 60, 11, 10, h0), (24, 82, 32, 55, 8, 8, h0), (24, 66, 46, 64, 6, 6, h1), (24, 57, 49, 62, 6, 6, h1), (24, 40, 51, 60, 4, 4, h1), (24, 19, 50, 60, 5, 5, h2)):
        B = ring(cx, y, zf, zb, w, lab, inn); shaft(A, B, LEG); A = B
    hoof(A, 24, 12, 46, 58, h2)


for SIDE in (1, -1):
    out, hem, rear = wool(); head(out['fringe'], out['throat']); body(hem, rear)
for q in (1, -1):               # ears: long, narrow, laid back, one a little higher than the other
    s.part('ear'); up = q < 0; r = []
    for x, y, z, w, deep, hollow in ((21, 173 + up, -94, 6, 4, -2), (24, 173 + 2 * up, -81, 5, 3, -1)):     # inner edge, hollow, outer edge, back: the hollow looks up and out
        r.append([s.v(q * (x + a * w * .75 + n * .5), y - a * w * .65 + n * .85, z, label='head') for a, n in ((-1, 0), (0, hollow), (1, 0), (0, -deep))])
    tip = s.v(q * 27, 174 + 3 * up, -62, label='head')
    top, fr, bk = EARS[q]; inn, hol, outer, back = r[0]
    tri(top, fr, hol, EAR2); tri(top, hol, inn, EAR2); tri(fr, outer, hol, EAR2); quad(fr, bk, back, outer, EAR); quad(bk, top, inn, back, EAR)
    for a, b in zip(r, r[1:]):
        for k in range(4): n = (k + 1) % 4; quad(a[k], a[n], b[n], b[k], EAR2 if k < 2 else EAR)
    for k in range(4): tri(r[1][k], r[1][(k + 1) % 4], tip, EAR2 if k < 2 else EAR)

F = s._oriented(); s.F = list(F); s._oriented = lambda: s.F
twin = {}; own.update({k: 'under' for k in under})
for k, lock in own.items():
    if lock not in ('under',) and lock[0] == 'crown': continue                       # the crown is one calm cap
    for i in s.F[k]: twin.setdefault((lock, i), None)
    s.F[k] = tuple(twin.get((lock, i)) or twin.__setitem__((lock, i), s.v(*s.P[i], label=s.L[i], new=True)) or twin[(lock, i)] for i in s.F[k])
ORDER = ['pelvis', 'loin', 'chest', 'neck', 'neck2', 'head', 'jaw', 'tail'] + [a + b + c for a in 'FH' for b in 'LR' for c in '012']
m = s.finish({n: k + 1 for k, n in enumerate(ORDER)}); m.save('model.bin'); print(len(s.F), 'triangles')
