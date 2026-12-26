"""The Gulper: a giant pelican with somebody half swallowed. python build.py -> model.bin and clips/ (needs KIT = the kit's folder in the environment, and clips.py beside it).
Places are (x, up, back): minus back is the front, plus x the bird's own left. Read off measure*.png in units; the picture overrules (notes.md)."""
import sys, os
sys.path.insert(0, os.environ['KIT'])
from osrskit.sculpt import Skin
from osrskit.colour import hsl
HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ paints
W, W2, W3, W4 = hsl(5, 1, 106), hsl(5, 1, 99), hsl(5, 1, 92), hsl(5, 1, 82)           # plumage: crown and shoulder, breast, flank, belly
SHADE = hsl(5, 1, 58)
BLACK, BLACK2 = hsl(5, 0, 14), hsl(5, 0, 23)
BILL, BILLT, BILLD, GAPE = hsl(4, 7, 54), hsl(5, 7, 57), hsl(4, 7, 38), hsl(3, 6, 20)
LEG, LEGT, LEGD = BILL, BILLT, BILLD
PUP = hsl(3, 3, 11)
SK, SK2, SK3, GUT = hsl(5, 3, 70), hsl(5, 3, 63), hsl(5, 3, 53), hsl(3, 3, 19)        # pouch, from its lit cheek down, and its inside
TR, TR2, CUFF = hsl(6, 0, 42), hsl(6, 0, 35), hsl(6, 0, 50)                            # trousers
BT, BTD, SOLE, SOLE2, WELT = hsl(3, 3, 26), hsl(3, 3, 19), hsl(3, 3, 35), hsl(3, 3, 26), hsl(3, 3, 11)
CLAW, CLAW2 = BLACK, BLACK2

# ------------------------------------------------------------------ joints: name, parent, place
J = [('hips', None, (0, 100, 45)), ('spine', 'hips', (0, 138, 45)), ('chest', 'spine', (0, 176, 38)), ('neck', 'chest', (0, 214, 44)), ('neck2', 'neck', (0, 260, 56)), ('head', 'neck2', (0, 284, 58)),
     ('jaw', 'head', (0, 276, 34)), ('pouch', 'jaw', (0, 236, -10)), ('crest', 'head', (0, 316, 56)), ('tail', 'hips', (0, 92, 172))]
for q, n in ((1, 'l'), (-1, 'r')):
    J += [(f'wing_{n}', 'chest', (q * 66, 214, 0)), (f'wingtip_{n}', f'wing_{n}', (q * 100, 150, 60)),
          (f'thigh_{n}', 'hips', (q * 50, 128, 12)), (f'leg_{n}', f'thigh_{n}', (q * 50, 66, 50)), (f'foot_{n}', f'leg_{n}', (q * 50, 17, 30)), (f'toes_{n}', f'foot_{n}', (q * 56, 5, -8)),
          (f'shin_{n}', 'pouch', (q * 13 + 1, 235, -50)), (f'calf_{n}', f'shin_{n}', (q * 25, 236, -89)), (f'boot_{n}', f'calf_{n}', (q * 36 + 3, 238, -138))]
from osrskit.rig import Rig
R = Rig('gulper')
for n, p, a in J: R.joint(n, p, a)
s = Skin(); s.glow('body', 0)


# ------------------------------------------------------------------ two small tools
def row(ps, q=1, label=None):
    """places -> [(vertex, place)], x mirrored by q"""
    return [(s.v(q * x, u, b, label if not isinstance(label, (list, tuple)) else label[i]), (q * x, u, b)) for i, (x, u, b) in enumerate(ps)]


def lace(A, B, col, shut=False):
    """Skin between two rows of any counts: always the shorter next diagonal. col: a paint or f(middle)"""
    if shut: A, B = A + A[:1], B + B[:1]
    i = j = 0; d = lambda p, r: sum((x - y) ** 2 for x, y in zip(p[1], r[1]))
    while i < len(A) - 1 or j < len(B) - 1:
        a = j == len(B) - 1 or (i < len(A) - 1 and d(A[i + 1], B[j]) <= d(A[i], B[j + 1]))
        t = (A[i], B[j], A[i + 1]) if a else (A[i], B[j], B[j + 1]); i, j = i + a, j + (not a)
        if len({p[0] for p in t}) == 3: s.tri(*[p[0] for p in t], col([sum(p[1][k] for p in t) / 3 for k in range(3)]) if callable(col) else col)


def fan(R, c, col, shut=False):
    for a, b in zip(R, R[1:] + (R[:1] if shut else [])): s.tri(a[0], b[0], c[0], col)


def quad(a, b, c, d, col):
    for f in ((a, b, c), (a, c, d)):
        if len(set(f)) == 3: s.tri(*f, col)


def poly(R, col):
    for a, b in zip(R[1:], R[2:]): s.tri(R[0][0], a[0], b[0], col)


def both(f):
    for q, n in ((1, 'l'), (-1, 'r')): f(q, n)


# ------------------------------------------------------------------ trunk, neck and head: one skin of rings, each from the middle of the breast to the middle of the back
RINGS = [
    ('hips', [(0, 57, -54), (34, 57, -47), (64, 58, -22), (78, 60, 22), (71, 64, 74), (42, 72, 134), (0, 80, 184)]),
    ('hips', [(0, 86, -93), (46, 86, -80), (85, 86, -42), (101, 87, 14), (93, 88, 82), (55, 92, 148), (0, 97, 203)]),
    ('spine', [(0, 121, -114), (54, 121, -97), (97, 120, -50), (111, 121, 10), (104, 121, 76), (64, 122, 140), (0, 124, 194)]),
    ('chest', [(0, 156, -92), (50, 156, -80), (89, 155, -42), (101, 156, 10), (94, 157, 70), (60, 158, 126), (0, 160, 170)]),
    ('chest', [(0, 196, -52), (40, 196, -46), (70, 197, -24), (80, 200, 15), (74, 202, 66), (46, 203, 108), (0, 203, 130)]),
    ('chest', [(0, 226, -24), (32, 227, -20), (50, 228, -4), (54, 230, 24), (48, 230, 60), (30, 230, 84), (0, 230, 92)]),
    ('neck', [(0, 249, -6), (30, 249, -3), (46, 250, 16), (53, 250, 46), (47, 250, 78), (29, 250, 98), (0, 250, 105)]),
    ('neck2', [(0, 272, 18), (24, 272, 19), (40, 273, 34), (46, 274, 56), (41, 274, 82), (25, 274, 99), (0, 274, 105)]),
    ('head', [(0, 291, 10), (19, 290, 9), (33, 290, 24), (40, 293, 48), (36, 294, 72), (22, 295, 91), (0, 296, 98)]),
    ('head', [(0, 308, 0), (16, 308, 1), (31, 317, 21), (34, 321, 50), (30, 315, 67), (18, 313, 83), (0, 312, 89)]),
    ('head', [(0, 321, 18), (12, 321, 20), (19, 322, 34), (21, 323, 50), (17, 322, 66), (9, 320, 75), (0, 319, 78)])]
s.part('body')
C = [s.cut(h, l) for l, h in RINGS]
TONE = [[W4] * 6, [W4, W4, W4, W4, W3, W3], [W3, W3, W3, W3, W2, W2], [W2, W2, W2, W2, W2, W2], [W2] * 6, [W3, W2, W2, W2, W3, W3], [W2] * 6, [W2] * 6, [W] * 6, [W] * 6]
for i, (a, b) in enumerate(zip(C, C[1:])): s.between(a, b, TONE[i], skip=(1, 2) if i == 8 else ())
low = lambda q: row([(0, 43, -14), (32, 45, -6), (38, 45, 28), (32, 49, 76), (0, 60, 130)], q, 'hips')
for q in (1, -1):                                                                      # the keel: flat under the belly, rising to the tail as in the picture
    K = low(q); R0 = [(C[0][i if q == 1 else -i % 12], (q * x, u, b)) for i, (x, u, b) in enumerate(RINGS[0][1])]
    lace(R0, K, W4)
    m = row([(0, 44, 28), (0, 49, 76)], 1, 'hips'); poly([K[0], K[1], K[2], m[0]], W4); poly([m[0], K[2], K[3], m[1]], W4); poly([m[1], K[3], K[4]], W4)
top = s.v(0, 326, 44, 'head'); s.fan(C[10], top, W)


def eye(q, n):
    """The eye is an opening in the head's own skin, set in under the brow: an orange field that runs on from the bill, a heavy lid, half a pupil."""
    lo, hi = [C[8][q * k % 12] for k in (1, 2, 3)], [C[9][q * k % 12] for k in (1, 2, 3)]
    e = lambda b, u, o=0: s.v(q * round(17 + (b - 6) * .47 + (u - 303) * -.12 + o), u, b, 'head')
    I, B1, B2, O, T2, T1 = e(5, 300), e(14, 292), e(29, 291, 1), e(43, 304), e(33, 315), e(17, 311)
    L1, L2, P1, P2 = e(12, 303, 1), e(36, 306, 2), e(29, 297, 2), e(20, 297, 2)
    s.quad(lo[0], lo[1], B2, B1, W); s.quad(lo[1], lo[2], O, B2, W); s.tri(lo[2], hi[2], O, W); s.quad(hi[2], hi[1], T2, O, W4); s.quad(hi[1], hi[0], T1, T2, SHADE); s.quad(hi[0], lo[0], I, T1, BILL); s.tri(lo[0], B1, I, BILL)
    s.tri(I, T1, L1, BILLD); s.quad(T1, T2, L2, L1, BILL); s.tri(T2, O, L2, BILL)
    s.quad(L1, L2, P1, P2, PUP); s.quad(I, L1, P2, B1, BILLT); s.quad(P2, P1, B2, B1, BILLT); s.quad(P1, L2, O, B2, BILLT)


both(eye)

# ------------------------------------------------------------------ the upper bill: a narrow ridge, two broad sloping cheeks, a lip
s.part('bill', 'head')
B = [s.cut(h) for h in ([(4, 299, 30), (37, 287, 33), (42, 283, 38), (40, 280, 37), (0, 277, 30)], [(5, 307, 2), (22, 294, 5), (31, 283, 6), (29, 276, 4), (0, 274, 4)], [(9, 293, -26), (18, 283, -26), (25, 270, -26), (24, 264, -26), (0, 266, -26)],
                        [(10, 280, -62), (20, 270, -63), (28, 257, -64), (27, 251, -64), (0, 254, -64)], [(8, 267, -98), (18, 261, -97), (27, 254, -96), (26, 249, -96), (0, 251, -96)], [(3, 258, -120), (8, 255, -119), (12, 252, -118), (11, 248, -118), (0, 249, -118)])]
for a, b in zip(B, B[1:]): s.between(a, b, [BILLT, BILL, BILL, BILLD, GAPE])
s.cap(B[0], BILL); s.fan(B[5], (0, 250, -128), BILL)
both(lambda q, n: (s.tri(*[s.v(q * x, u, b, 'head', new=True) for x, u, b in ((15, 292, -11), (15, 285, -34), (20, 285, -16))], GAPE)))


# ------------------------------------------------------------------ the lower jaw: two thin bows from the gape along the rim of the pouch
def bow(q, n):
    s.part('jaw', 'jaw')
    R = [row(p, q) for p in ([(37, 282, 34), (39, 276, 31), (31, 273, 30), (28, 281, 34)], [(29, 279, 4), (36, 267, 4), (26, 263, 4), (24, 279, 4)], [(23, 267, -26), (32, 256, -26), (25, 253, -26), (20, 267, -26)], [(23, 256, -62), (25, 250, -63), (22, 248, -63), (20, 255, -62)])]
    for a, b in zip(R, R[1:]):
        for k, c in enumerate((BILLD, BILLD, GAPE, BILL)): s.quad(a[k][0], a[(k + 1) % 4][0], b[(k + 1) % 4][0], b[k][0], c)
    poly(R[0], BILLD); poly(R[-1], BILLD)


both(bow)

# ------------------------------------------------------------------ the pouch: a bag with a real mouth, its floor in the dark
s.part('pouch', 'pouch')
P = [s.cut(h, l) for l, h in (
    ('pouch', [(0, 206, -106), (16, 204, -106), (29, 208, -94), (33, 224, -60), (26, 240, -28), (12, 250, 6)]),
    ('jaw', [(0, 230, -119), (20, 220, -123), (41, 224, -102), (42, 243, -66), (33, 259, -26), (22, 268, 16)]),
    ('pouch', [(0, 208, -135), (29, 206, -131), (53, 207, -102), (55, 220, -60), (42, 238, -20), (20, 240, 14)]),
    ('pouch', [(0, 183, -143), (33, 181, -138), (61, 183, -106), (62, 192, -68), (46, 206, -30), (16, 215, -5)]),
    ('pouch', [(0, 159, -133), (29, 158, -129), (53, 161, -104), (55, 166, -76), (40, 176, -48), (14, 180, -30)]),
    ('pouch', [(0, 144, -112), (19, 144, -109), (33, 147, -97), (33, 151, -82), (22, 158, -66), (8, 162, -56)]))]
s.cap(P[0], GUT)
for a, b, c in zip(P, P[1:], ([GUT] * 6, SK, SK, SK2, SK3)): s.between(a, b, c)
s.cap(P[-1], SK3)


# ------------------------------------------------------------------ whoever it was: two legs and two boots, soles to the front, toes up
def victim(q, n):
    o = 4 if q == 1 else 0                                                             # not alike: his left boot hangs lower and further out
    top_, lift = (13 * q + 1, 235, -50), -3 if q == 1 else 0
    ax, au = 34 * q + o * 1.5, 239 + lift
    def tube(ps, cols, label, k=6):
        rs = []
        for (x, u, b), r, l in ps: rs.append(s.ring((x, u, b), r, r, k, axis=(q * .2, -.05, -1), label=l, turn=30))
        s.tube(rs, cols, close='cap'); s.cap(rs[0], cols[0])
    s.part('trousers', f'shin_{n}')
    mid = [(top_[i] + (ax, au, -128)[i]) / 2 for i in range(3)]
    tube([(top_, 18, f'shin_{n}'), (mid, 18, f'calf_{n}'), ((ax - q * 3, au, -124), 15, f'calf_{n}'), ((ax - q * 3, au, -124), 18, f'calf_{n}'), ((ax - q, au, -138), 17, f'calf_{n}')], [TR2, TR, TR2, CUFF], f'shin_{n}')
    s.part('boot', f'boot_{n}')
    tube([((ax - q, au, -134), 12, f'boot_{n}'), ((ax, au, -148), 12, f'boot_{n}'), ((ax, au + 1, -166), 14, f'boot_{n}')], [BT, BTD], f'boot_{n}')
    # up the foot from heel to toe: height over the ankle, half width, sole, welt, instep, shift outward
    S = [(-40, 9, -170, -165, -159, -3), (-29, 16, -178, -171, -152, -3), (-13, 17, -180, -172, -147, -2), (-9, 14, -174, -168, -149, -2), (8, 15, -175, -168, -146, 0), (26, 20, -178, -170, -153, 2), (38, 20, -181, -173, -161, 3), (39, 19, -178, -172, -162, 3), (50, 16, -181, -175, -167, 3), (59, 7, -181, -177, -172, 3)]
    R = []
    for h, w, a, b, c, d in S:
        h = (h - 9.5) * .82 + 5
        x = ax + q * d; R.append([s.v(round(x + e), round(au + h), t, f'boot_{n}') for e, t in ((-w, a), (w, a), (w + 1, b), (w * .5, c), (-w * .5, c), (-w - 1, b))])
    for i, (a, b) in enumerate(zip(R, R[1:])):
        ledge = i in (2, 6)
        for k in range(6): quad(a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k], (WELT if ledge else SOLE if i in (0, 1, 4, 7, 8) else SOLE2, WELT, BT, BT if i > 3 else BTD, BT, WELT)[k])
    s.cap(R[0], SOLE2); s.cap(R[-1], SOLE)


both(victim)


# ------------------------------------------------------------------ legs and webbed feet
def foot(q, n):
    l, f, t = f'leg_{n}', f'foot_{n}', f'toes_{n}'
    s.part('leg', l)
    rg = lambda u, x, b, w, d, lab: row([(x - w, u, b - d * .55), (x, u + 1, b - d), (x + w, u, b - d * .55), (x + w * .8, u, b + d), (x - w * .8, u, b + d)], q, lab)
    a = rg(19, 50, 31, 12, 15, f); L = [rg(94, 50, 36, 17, 18, f'thigh_{n}'), rg(68, 50, 36, 16, 17, l), rg(44, 50, 32, 13, 14, l), rg(29, 50, 31, 11, 12, l), a]
    for A_, B_ in zip(L, L[1:]):
        for k, c in enumerate((LEGT, LEG, LEG, LEGD, LEG)): s.quad(A_[k][0], A_[(k + 1) % 5][0], B_[(k + 1) % 5][0], B_[k][0], c)
    poly(L[0], LEGD)
    s.part('foot', f)
    E = [(37, 4, 49), (34, 4, 20), (21, 4, -8), (28, 13, -12), (35, 4, -16), (43, 6, -13), (50, 4, -28), (58, 14, -28), (66, 4, -27), (72, 6, -11), (79, 4, -14), (86, 13, -10), (93, 4, -5), (68, 4, 22), (63, 4, 49)]
    lab = [f, f] + [t] * 11 + [f, f]; e = row(E, q, lab); hi, si, t1i, t1r, t1o, n1, t2i, t2r, t2o, n2, t3i, t3r, t3o, so, ho = e
    T = lambda c, *p: s.tri(*[x[0] for x in p], c)
    poly([a[4], a[3], ho, hi], LEGD); T(LEGD, a[3], so, ho); T(LEGD, a[2], a[3], so); T(LEGD, a[4], hi, si); T(LEG, a[0], si, a[4])
    T(LEGD, a[2], so, t3o); T(LEG, a[2], t3o, t3r); T(LEGT, a[2], t3r, t3i); T(LEG, a[2], t3i, n2); T(LEG, a[2], n2, a[1])
    T(LEG, a[1], n2, t2o); T(LEGT, a[1], t2o, t2r); T(LEGT, a[1], t2r, t2i); T(LEG, a[1], t2i, n1); T(LEG, a[1], n1, a[0])
    T(LEG, a[0], n1, t1o); T(LEGT, a[0], t1o, t1r); T(LEG, a[0], t1r, t1i); T(LEG, a[0], t1i, si)
    rim = [hi, si, t1i, t1o, n1, t2i, t2o, n2, t3i, t3o, so, ho]; fl = row([(x[1][0] * q, 0, x[1][2]) for x in rim], q, [f, f] + [t] * 8 + [f, f])
    for i in range(12): poly([rim[i], rim[(i + 1) % 12], fl[(i + 1) % 12], fl[i]], LEGD)
    for i, r, o in ((t1i, t1r, t1o), (t2i, t2r, t2o), (t3i, t3r, t3o)): T(LEGD, i, r, o)
    m = row([(50, 0, 10)], q, f)[0]; fan(fl, m, LEGD, True)
    s.part('claw', t)
    for x, b, tip in ((28, -11, (24, 1, -30)), (58, -27, (59, 1, -48)), (86, -9, (94, 1, -26))):
        o = 7; k = [s.v(q * px, pu, pb, t, new=True) for px, pu, pb in ((x - o, 2, b), (x, 14.4, b), (x + o, 2, b))]; z = s.v(q * tip[0], tip[1], tip[2], t, new=True)
        s.tri(k[0], k[1], z, CLAW2); s.tri(k[1], k[2], z, CLAW); s.tri(k[2], k[0], z, CLAW); s.tri(*k, CLAW)


both(foot)


# ------------------------------------------------------------------ wings: a white shoulder that ends in four great lobes, black flight feathers under it
def wing(q, n):
    w, t = f'wing_{n}', f'wingtip_{n}'
    s.part('covert', w)
    A = row([(44, 208, -14), (42, 222, 18), (38, 218, 72), (32, 203, 112), (28, 170, 152)], q, w)
    B_ = row([(64, 220, -34), (72, 234, -14), (77, 238, 14), (76, 229, 70), (66, 204, 122), (50, 160, 168)], q, w)
    C_ = row([(86, 200, -45), (101, 211, -20), (110, 212, 12), (108, 200, 70), (90, 176, 130)], q, w)
    D_ = row([(92, 177, -48), (110, 180, -25), (120, 180, 6), (122, 175, 48), (116, 171, 100), (94, 160, 146)], q, w)
    e = [(90, 159, -35), (104, 151, -14), (119, 132, 26), (121, 153, 20), (127, 137, 72), (123, 158, 62), (121, 143, 118), (113, 161, 105), (102, 146, 158), (96, 162, 141), (68, 135, 197), (50, 149, 174)]
    E_ = row(e, q, w); lo = row([(x - 7, u + 5, b - 2) for x, u, b in e], q, w)
    lace(A, B_, W); lace(B_, C_, W); lace(C_, D_, W2); s.tri(B_[5][0], C_[4][0], D_[5][0], W2); lace(D_, E_, lambda c: W2 if c[2] < 24 or 66 < c[2] < 110 or c[2] > 148 else W3); s.tri(B_[5][0], D_[5][0], E_[11][0], W2)
    lace(E_, lo, SHADE); lace(lo, A, SHADE); s.tri(A[4][0], B_[5][0], E_[11][0], W2); s.tri(A[4][0], E_[11][0], lo[11][0], SHADE)
    fr = [A[0], B_[0], C_[0], D_[0], E_[0], lo[0]]; poly(fr, W2)
    s.part('flight', t)
    tp = [(90, 160, -28), (106, 162, 30), (106, 164, 84), (88, 158, 130), (46, 146, 160)]
    md = [(103, 147, -13), (122, 128, 38), (124, 120, 92), (105, 114, 150)]
    ed = [(109, 134, 4), (121, 102, 46), (118, 88, 106), (97, 74, 162), (50, 64, 222), (64, 84, 192), (46, 88, 210), (58, 110, 182), (42, 114, 200), (50, 138, 176)]
    X, M, Y = row(tp, q, [w] * 5), row(md, q, t), row(ed, q, t)
    back = row([(x - 7, u, b) for x, u, b in md], q, t)
    lace(X, M, BLACK); lace(M, Y[:4], BLACK); [fan([a, b], M[3], c) for a, b, c in zip(Y[3:9], Y[4:10], (BLACK2, BLACK, BLACK2, BLACK, BLACK2, BLACK))]; s.tri(Y[9][0], X[4][0], M[3][0], BLACK)
    lace(X, back, BLACK2); lace(back, Y[:4], BLACK2); fan(Y[3:10], back[3], BLACK2); s.tri(Y[9][0], X[4][0], back[3][0], BLACK2)
    s.tri(X[0][0], M[0][0], back[0][0], BLACK); s.tri(M[0][0], Y[0][0], back[0][0], BLACK)


both(wing)

# ------------------------------------------------------------------ tail: two pairs of short dark feathers over the white rump
s.part('tail', 'tail')
rt = s.v(0, 98, 178), s.v(0, 78, 180); mid = s.v(0, 74, 224)
for q in (1, -1):
    p = [s.v(q * x, u, b) for x, u, b in ((38, 90, 166), (36, 66, 220), (27, 76, 216), (15, 62, 240))]; u = s.v(q * 34, 74, 168)
    s.tri(rt[0], p[0], p[2], BLACK2); s.tri(p[0], p[1], p[2], BLACK); s.tri(rt[0], p[2], p[3], BLACK2); s.tri(rt[0], p[3], mid, BLACK2)
    s.tri(rt[1], u, p[2], BLACK); s.tri(u, p[1], p[2], BLACK); s.tri(rt[1], p[2], p[3], BLACK); s.tri(rt[1], p[3], mid, BLACK); s.tri(p[0], u, p[1], BLACK); s.quad(rt[0], rt[1], u, p[0], BLACK)


# ------------------------------------------------------------------ crest and cheek: points that leave the head with one bend
def tuft(a, b, tip, w, th, side, col=W, under=W3, label='crest'):
    """a: root, b: the bend, tip; w half width along `side`, th the thickness"""
    s.part('crest', label); ab = []
    for c, k in ((a, 1.), (b, .72)): ab.append([s.v(*[round(c[i] + k * d[i]) for i in range(3)], new=True) for d in ([w * v for v in side], [0, th, 0], [-w * v for v in side], [0, -th, 0])])
    z = s.v(*tip, new=True)
    for k, c in enumerate((col, col, under, under)): s.quad(ab[0][k], ab[0][(k + 1) % 4], ab[1][(k + 1) % 4], ab[1][k], c); s.tri(ab[1][k], ab[1][(k + 1) % 4], z, c)
    s.quad(*ab[0], under)


tuft((0, 315, 46), (1, 323, 84), (4, 330, 120), 13, 8, (1, 0, 0))
for q in (1, -1):
    tuft((q * 14, 312, 50), (q * 20, 316, 84), (q * 20, 311, 114 - 3 * q), 11, 7, (.9, q * -.5, 0))
    tuft((q * 25, 306, 52), (q * 36, 300, 82), (q * 41, 279, 110), 14, 7, (q * .35, -.9, 0), W2)
    tuft((q * 33, 291, 54), (q * 42, 284, 75), (q * 46, 265, 94), 11, 6, (q * .3, -.9, 0), W2, label='head')

def brow(q, n):
    """The scowl: a white ledge that stands out over the lid, low at the bill, high behind."""
    s.part('brow', 'head'); P = lambda x, u, b: s.v(q * x, u, b, 'head', new=True)
    a, b, c = P(9, 305, -8), P(29, 311, 14), P(38, 318, 48)                             # its edge
    d, e, f = P(6, 312, -2), P(20, 321, 20), P(27, 325, 50)                             # over the crown
    g, h, i = P(8, 303, 4), P(22, 308, 20), P(30, 315, 46)                              # back under it
    s.quad(d, e, b, a, W); s.quad(e, f, c, b, W); s.quad(a, b, h, g, SHADE); s.quad(b, c, i, h, SHADE); s.quad(g, h, e, d, W); s.quad(h, i, f, e, W); s.tri(a, d, g, W); s.tri(c, f, i, W)


both(brow)

R.pins(s)
R.fade('body', [s.glows['body']])
m = s.finish(R.numbers()); os.chdir(HERE); m.save('model.bin'); print('faces', len(m.F), {k: v for k, v in m.facts().items() if k in ('tris', 'open_edges', 'height', 'lowest', 'colours')})
if 'body' not in sys.argv:
    import clips
    clips.animate(R, s); R.write('clips')
