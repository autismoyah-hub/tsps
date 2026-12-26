"""A porcupine in a wind that never stops: five huge quills laid shut like shingles. One closed skin.
Places are (x, up, back), x the creature's left, the head points to minus back. Only the left half is written; the right is its mirror, a few points moved (ODD)."""
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h

LIGHT, UPPER, UNDER = h(3, 1, 50), h(3, 1, 41), h(3, 1, 45)          # quill planes: along the back, inner half, outer half
LOW, LOWER = h(3, 1, 33), h(3, 1, 36)                                # the lowest quill, inner and outer half
STEP, RIM = h(3, 1, 26), h(3, 1, 19)                                # every step and all undersides
HIDE, SHADE, DUSK, DEEP = h(2, 3, 31), h(2, 3, 25), h(2, 3, 21), h(2, 3, 16)
BONE, CLAW, ROSE, EYE = h(5, 3, 108), h(4, 1, 74), h(3, 2, 58), h(4, 2, 5)

s = Skin()
ODD = {(29, 64, 199): (-2, -2, -6), (35, 62, 167): (-1, -1, -5), (28, 67, 167): (-1, -1, -5), (15, 75, 178): (-1, 1, 4), (37, 70, -62): (1, -1, 3),
       (11, 36, -119): (0, 2, 1), (21, 37, -108): (0, -2, -2), (45, 60, 102): (-1, -1, 2), (40, 28, -92): (1, 1, 0), (37, 36, -90): (1, -1, 0),
       (34, 0, -70): (-1, 0, 2)}
#                                                             # right side only: place on the left -> shift


class P(tuple):                                                      # a place with the two vertices it stands for
    pass


SEEN = {}
def p(x, up, back, label):
    x, up, back = round(x), round(up), round(back)
    if (x, up, back) in SEEN: return SEEN[x, up, back]
    q = P((x, up, back)); q.l = s.v(x, up, back, label)
    dx, du, db = ODD.get((x, up, back), (0, 0, 0))
    q.r = q.l if x == 0 else s.v(-x + dx, up + du, back + db, label.replace('FL', 'FR').replace('HL', 'HR').replace('quillL', 'quillR').replace('earL', 'earR'))
    SEEN[x, up, back] = q
    return q


def tri(a, b, c, col):
    if len({a, b, c}) < 3: return
    s.tri(a.l, b.l, c.l, col)
    if not (a[0] == b[0] == c[0] == 0): s.tri(a.r, c.r, b.r, col)


def d2(a, b): return sum((i - j) ** 2 for i, j in zip(a, b))


def quad(a, b, c, d, col, turn=None):                                # cut along the shorter diagonal unless told
    if turn is None: turn = d2(b, d) < d2(a, c)
    if turn: tri(a, b, d, col); tri(b, c, d, col)
    else: tri(a, b, c, col); tri(a, c, d, col)


def zipper(A, B, col):                                               # skin between two rows of unequal count
    i = j = 0
    f = col if callable(col) else (lambda *t: col)
    while i < len(A) - 1 or j < len(B) - 1:
        a = d2(A[i + 1], B[j]) if i < len(A) - 1 else 1e9
        b = d2(A[i], B[j + 1]) if j < len(B) - 1 else 1e9
        if a <= b: t = (A[i], A[i + 1], B[j]); i += 1
        else: t = (A[i], B[j + 1], B[j]); j += 1
        tri(*t, f(*t))


# ---- the roof: seven rows from brow to where the quills part. back ridge | its edge | middle | edge | lowest: middle | edge
ROOF = [
    ('neck',   (0, 36, -124), (6, 45, -117),  (11, 36, -119), (17, 45, -109), (21, 37, -108), (24, 40, -102), 2),
    ('neck',   (0, 64, -100), (11, 63, -97),  (18, 58, -95),  (25, 55, -92),  (31, 50, -89),  (37, 45, -84),  4),
    ('chest',  (0, 84, -70),  (19, 82, -67),  (27, 75, -65),  (37, 70, -62),  (44, 62, -59),  (51, 53, -56),  5),
    ('chest',  (0, 91, -34),  (23, 88, -31),  (32, 81, -29),  (44, 75, -26),  (52, 66, -22),  (59, 56, -18),  6),
    ('loin',   (0, 91, 16),   (21, 87, 19),   (30, 80, 21),   (41, 74, 24),   (49, 66, 28),   (56, 56, 33),   6),
    ('pelvis', (0, 88, 62),   (16, 85, 62),   (24, 79, 64),   (34, 74, 66),   (42, 67, 69),   (51, 58, 72),   6),
    ('pelvis', (0, 86, 100),  (11, 83, 98),   (18, 78, 98),   (27, 74, 98),   (34, 67, 99),   (45, 60, 102),  6),
]
# the body under it: below the rim, flank, side of the belly, keel
BODY = [
    [(19, 33, -99), (20, 25, -97), (13, 13, -97), (0, 9, -97)],
    [(23, 38, -86), (25, 27, -84), (15, 16, -82), (0, 13, -82)],
    [(34, 48, -72), (33, 33, -74), (21, 20, -70), (0, 16, -68)],
    [(38, 51, -36), (37, 33, -36), (24, 18, -36), (0, 13, -34)],
    [(37, 51, 28), (37, 33, 26), (24, 20, 28), (0, 15, 22)],
    [(34, 53, 66), (33, 38, 68), (20, 28, 68), (0, 26, 64)],
]
INS = .24
def inside(e, m, lab): return p(*[a + INS * (b - a) for a, b in zip(e, m)], lab)


def roofrow(r):
    lab, a, ae, m, me, l, le, st = r
    out = 1 if st > 3 else 0
    return [p(*a, lab), inside(ae, a, lab), p(*ae, lab), p(ae[0] + out, ae[1] - st, ae[2], lab),
            p(*m, lab), inside(me, m, lab), p(*me, lab), p(me[0] + out, me[1] - st, me[2], lab),
            p(*l, lab), inside(le, l, lab), p(*le, lab), p(le[0] - 1, le[1] - max(st - 1, 4), le[2], lab)]


s.part('quills')
R = [roofrow(r) for r in ROOF]
B = [[p(*q, r[0]) for q in b] for r, b in zip(ROOF, BODY)]
PAINT = [LIGHT, LIGHT, STEP, UPPER, UPPER, UPPER, STEP, LOWER, LOWER, LOWER, RIM]
BACK = [LIGHT, LIGHT, STEP, UNDER, UNDER, UNDER, STEP, LOW, LOW, LOW, RIM]          # behind the shoulder the second goes darker, the lowest lighter
for i in range(6):
    s.part('quills')
    for k, c in enumerate(PAINT if i < 3 else BACK): quad(R[i][k], R[i][k + 1], R[i + 1][k + 1], R[i + 1][k], c)
for i in range(5):
    s.part('trunk')
    row0, row1 = [R[i][11]] + B[i], [R[i + 1][11]] + B[i + 1]
    for k, c in enumerate([RIM, SHADE, DUSK, DEEP]):
        if k == 1 and i == 0: continue                               # the ear grows here
        if k in (1, 2) and i in (2, 4): continue                     # the legs grow here
        quad(row0[k], row0[k + 1], row1[k + 1], row1[k], c)

# ---- rump: from the last section up to the undersides of the quills
s.part('trunk')
ub, um, ul = p(0, 77, 100, 'pelvis'), p(11, 71, 98, 'pelvis'), p(27, 61, 98, 'pelvis')
rump = [p(32, 53, 77, 'pelvis'), p(21, 45, 82, 'pelvis'), p(0, 42, 81, 'pelvis')]
zipper([R[5][11]] + B[5], [R[5][11]] + rump, lambda a, b, c: RIM if R[5][11] in (a, b, c) else SHADE if min(a[1], b[1], c[1]) > 30 else DEEP)
zipper([R[5][11]] + rump, [R[6][11], ul, um, ub], RIM)

# ---- the free ends. each: its border where it parts, a ring, the bone, the point
def ring(places, lab): return [p(*q, lab) for q in places]


def quill(border, rg, tip, cols, half=False):
    """border and rg: rows in the same turn. half: the back quill, both on the middle line at both ends"""
    A, C = list(border), list(rg)
    if not half: A.append(A[0]); C.append(C[0])
    s.part('quills'); zipper(A, C, cols)
    s.part('points')
    for a, b in zip(C, C[1:]): tri(a, b, tip, BONE)


def topside(col, *tops): return lambda a, b, c: col if all(q in tops for q in (a, b, c)) else RIM


r = R[6]
g = ring([(0, 85, 130), (4, 85, 130), (7, 82, 129), (6, 77, 130), (0, 77, 130)], 'quill')
quill([r[0], r[1], r[2], r[3], um, ub], g, p(0, 82, 158, 'quill'), topside(LIGHT, *r[:3], *g[:3]), half=True)
g = ring([(10, 78, 150), (15, 78, 150), (21, 74, 150), (20, 69, 151), (11, 71, 151)], 'quillL1')
quill([r[3], r[4], r[5], r[6], r[7], ul, um], g, p(15, 75, 178, 'quillL1'), topside(UNDER, *r[3:7], *g[:3]))
g = ring([(23, 67, 167), (28, 67, 167), (35, 62, 167), (33, 57, 168), (24, 60, 168)], 'quillL2')
quill([r[7], r[8], r[9], r[10], r[11], ul], g, p(29, 64, 199, 'quillL2'), topside(LOW, *r[7:11], *g[:3]))

# ---- head: a step under the teeth of quill, then brow, cheek, muzzle, nose
s.part('head')
U = [p(*q, 'head') for q in ((0, 35, -122), (6, 42, -115), (11, 35, -117), (16, 42, -108), (20, 35, -105))]
zipper(R[0], U + B[0][:1], RIM)
J = 'jaw'
br0, br1, br2, ck = [p(*q, 'head') for q in ((0, 31, -125), (8, 33, -123), (18, 32, -112), (19, 21, -109))]
ja, jk = p(13, 11, -109, J), p(0, 8, -109, J)
zipper(U + B[0], [br0, br1, br2, ck, ja, jk], lambda a, b, c: HIDE if (a[1] + b[1] + c[1]) > 72 else SHADE if (a[1] + b[1] + c[1]) > 45 else DEEP)
st0, st1, cf = [p(*q, 'head') for q in ((0, 25, -128), (9, 25, -126), (14, 18, -123))]
jf, j0 = p(10, 10, -120, J), p(0, 7, -120, J)
quad(br0, br1, st1, st0, HIDE); quad(ck, ja, jf, cf, SHADE); quad(ja, jk, j0, jf, DEEP)
ef, eu, eb, el = [p(*q, 'head') for q in ((11, 25, -121), (13, 28, -118), (16, 27, -114), (14, 24, -117))]
zipper([br1, br2], [ef, eu, eb], DUSK)                               # the shade under the brow
tri(br1, st1, ef, HIDE); zipper([br2, ck, cf, st1], [eb, el, ef], HIDE)
s.part('eye'); quad(ef, eu, eb, el, EYE, 0)
s.part('head')
N = [p(*q, l) for q, l in (((0, 22, -135), 'head'), ((7, 21, -134), 'head'), ((11, 15, -131), 'head'), ((7, 9, -128), J), ((0, 7, -128), J))]
for a, b, c, d, col in zip([st0, st1, cf, jf], [st1, cf, jf, j0], N[1:], N, (HIDE, HIDE, DUSK, DEEP)): quad(a, b, c, d, col)
nose = p(0, 15, -137, 'head')
for a, b, col in zip(N, N[1:], (SHADE, SHADE, DEEP, DEEP)): tri(a, b, nose, col)

s.part('ear')
base = [B[0][0], B[0][1], B[1][1], B[1][0]]
rim = [(25, 36, -97), (23, 26, -100), (32, 23, -97), (40, 28, -92), (37, 36, -90)]
mid = [sum(q[i] for q in rim) / 5 for i in range(3)]
E1 = [p(*q, 'earL') for q in rim]
E2 = [p(*[a + .34 * (m - a) for a, m in zip(q, mid)][:2], q[2] + .34 * (mid[2] - q[2]) + 1, 'earL') for q in rim]
zipper(base + base[:1], E1 + E1[:1], HIDE)
for i in range(5): quad(E1[i], E1[(i + 1) % 5], E2[(i + 1) % 5], E2[i], SHADE)
for i in (1, 2, 3): tri(E2[0], E2[i], E2[i + 1], ROSE) if i < 4 else None

# ---- legs. each ring: outer front, front, inner front, inner back, back, outer back
def leg(i, name, haunch, knee, hock, ankle, toes):
    a, z = B[i], B[i + 1]
    loop = [a[0], a[1], a[2], z[2], z[1], z[0]]
    s.part('leg' + name)
    for n, (places, lab) in enumerate(((haunch, 0), (knee, 1), (hock, 1), (ankle, 2))):
        new = [p(*q, name + str(lab)) for q in places]
        for k in range(6):
            col = HIDE if k in (0, 4, 5) else SHADE if k == 1 else DEEP
            quad(loop[k], loop[(k + 1) % 6], new[(k + 1) % 6], new[k], col)
        loop = new
    lab = name + '2'
    sole = [p(x, 0, b, lab) for x, b in toes]
    v, rest = sole[:4], sole[4:]
    r = [p((v[k][0] + v[k + 1][0]) / 2, 7, (v[k][2] + v[k + 1][2]) / 2 - 1, lab) for k in range(3)]          # the knuckles
    zipper(loop[:3], [v[0]] + r + [v[3]], HIDE)
    A, C = [loop[2], loop[3], loop[4], loop[5], loop[0]], [v[3]] + rest + [v[0]]
    for k in range(4): quad(A[k], A[k + 1], C[k + 1], C[k], DEEP if k < 1 else HIDE)
    for k in range(1, 6): tri(sole[0], sole[k], sole[k + 1], DEEP)
    for k in (0, 1): tri(r[k], r[k + 1], v[k + 1], DUSK)
    s.part('claws')
    for k in range(3):
        t = p(r[k][0], 0, r[k][2] - 9, lab)
        tri(v[k], r[k], t, CLAW); tri(r[k], v[k + 1], t, CLAW); tri(v[k + 1], v[k], t, CLAW)
    s.part('leg' + name)


leg(2, 'FL', [(43, 44, -68), (39, 33, -74), (24, 24, -66), (24, 22, -44), (38, 32, -37), (43, 45, -46)],
    [(45, 26, -59), (35, 21, -61), (24, 21, -56), (24, 22, -39), (35, 26, -34), (45, 27, -39)],
    [(44, 18, -56), (34, 16, -57), (24, 17, -54), (24, 17, -38), (34, 18, -33), (44, 18, -37)],
    [(44, 9, -58), (34, 10, -60), (23, 9, -57), (24, 7, -38), (34, 7, -34), (44, 7, -37)],
    [(45, -62), (38, -66), (30, -66), (22, -62), (23, -38), (34, -34), (45, -38)])
leg(4, 'HL', [(43, 44, 31), (39, 32, 23), (24, 22, 34), (24, 27, 58), (38, 39, 66), (43, 47, 58)],
    [(45, 26, 38), (35, 20, 37), (24, 19, 43), (24, 24, 61), (35, 28, 66), (45, 29, 63)],
    [(44, 16, 48), (34, 13, 47), (24, 14, 50), (24, 17, 66), (34, 19, 71), (44, 19, 68)],
    [(44, 9, 46), (34, 10, 43), (23, 9, 46), (24, 7, 65), (34, 7, 69), (44, 7, 66)],
    [(45, 41), (38, 37), (30, 37), (22, 41), (23, 65), (34, 69), (45, 65)])

m = s.finish(); m.save('model.bin'); print(len(s.F), 'triangles', s.numbers if hasattr(s, 'numbers') else '')
