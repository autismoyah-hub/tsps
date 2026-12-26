"""The wading hog's skin: a plain farm pig held up at the height the river had. Head, hide and planes off paint/hog-sheet-1.png (its side view read at .28 units a pixel), the legs off hog-sheet-2.
(x, up, back), the snout to minus back. One line is level all through: WATER, where the river stood; below it everything is dark."""
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
HIDE, SHADE, BACK = h(2, 3, 54), h(2, 3, 49), h(2, 3, 44)
BELLY = h(2, 3, 42)
WET, WET2, HOOF = h(3, 2, 18), h(3, 2, 14), h(3, 1, 9)
DISC, DISC2, NOSTRIL, EYE, LID, EARIN = h(1, 3, 68), h(1, 3, 58), h(1, 3, 16), h(3, 1, 6), h(3, 3, 62), h(2, 3, 34)
WATER, UP = 104, 26                                       # the river's height; how far the whole body was lifted after the first board
s = Skin()


def C(back, rows, label): return s.cut([(x, u + UP, back) for x, u in rows], label)
def pts(P): return s.pts([(x, u + UP, b) for x, u, b in P])


# ---- trunk, front to rear: ridge, edge of the back, high side, widest, low side, edge of the belly, keel
s.part('body', 'chest')
T0 = C(-58, [(0, 190), (13, 187), (25, 176), (30, 160), (27, 145), (14, 135), (0, 132)], 'chest')
T1 = C(-41, [(0, 197), (17, 193), (31, 181), (37, 161), (34, 141), (18, 126), (0, 122)], 'chest')
T2 = C(-12, [(0, 199), (18, 195), (32, 182), (38, 160), (35, 138), (19, 120), (0, 115)], 'chest')
T3 = C(14, [(0, 200), (18, 196), (30, 183), (35, 158), (33, 134), (19, 116), (0, 111)], 'loin')
T4 = C(37, [(0, 202), (18, 198), (30, 185), (33, 162), (30, 139), (17, 121), (0, 117)], 'loin')
T5 = C(51, [(0, 201), (18, 197), (32, 184), (37, 161), (34, 139), (18, 125), (0, 122)], 'pelvis')
T6 = C(77, [(0, 187), (14, 185), (27, 173), (33, 156), (30, 139), (15, 131), (0, 129)], 'pelvis')
T7 = C(87, [(0, 176), (9, 174), (17, 166), (21, 154), (17, 142), (9, 136), (0, 135)], 'pelvis')
side = [BACK, BACK, HIDE, HIDE, SHADE, BELLY]; ham = [BACK, HIDE, HIDE, HIDE, SHADE, BELLY]
s.between(T0, T1, [BACK, SHADE, HIDE, HIDE, SHADE, BELLY]); s.between(T1, T2, side, skip=(3, 4)); s.between(T2, T3, side); s.between(T3, T4, side)
s.between(T4, T5, side); s.between(T5, T6, ham, skip=(3, 4)); s.between(T6, T7, [SHADE, HIDE, HIDE, HIDE, SHADE, BELLY])
s.fan(T7, (0, 155 + UP, 91), SHADE)

# ---- neck and head: a long plain pig's head that hangs forward and down
s.part('neck', 'neck')
N = C(-71, [(0, 185), (11, 183), (21, 173), (24, 159), (21, 145), (11, 134), (0, 131)], 'neck')
s.between(T0, N, [BACK, SHADE, HIDE, HIDE, SHADE, BELLY])
s.part('head', 'head')
HB = C(-82, [(0, 181), (9, 180), (17, 172), (21, 157), (20, 142), (10, 129), (0, 126)], 'head')
HR = C(-93, [(0, 172), (8, 171), (16, 165), (15, 154), (16, 140), (8, 126), (0, 123)], 'head')         # the brow: wider than the eye under it
HE = C(-99, [(0, 162), (7, 161), (11, 156), (13, 149), (13, 136), (7, 123), (0, 120)], 'head')
HM = C(-109, [(0, 149), (5, 148), (8, 144), (9, 138), (8, 130), (5, 122), (0, 120)], 'head')
HS = C(-115, [(0, 143), (5, 142), (8, 139), (9, 133), (8, 127), (5, 121), (0, 119)], 'head')
D0 = C(-116, [(0, 146), (6, 145), (10, 140), (11, 133), (10, 126), (6, 121), (0, 119)], 'head')        # the disc: a rim that stands out all round, leaning a little to the ground
D1 = C(-120, [(0, 144), (6, 143), (10, 139), (11, 132), (10, 125), (6, 120), (0, 118)], 'head')
s.between(N, HB, [BACK, SHADE, HIDE, HIDE, SHADE, BELLY])
s.between(HB, HR, [SHADE, HIDE, HIDE, HIDE, SHADE, BELLY])
s.between(HR, HE, [HIDE, HIDE, HIDE, HIDE, SHADE, SHADE], skip=(2,))
s.between(HE, HM, [HIDE, HIDE, HIDE, HIDE, SHADE, SHADE])
s.between(HM, HS, [HIDE, HIDE, HIDE, HIDE, SHADE, SHADE])
s.between(HS, D0, DISC2); s.between(D0, D1, DISC2); s.fan([s.v(*s.P[i], new=True) for i in D1], (0, 132 + UP, -120), DISC)
for q in (1, -1):
    s.part('nostril', 'head'); n = pts([(q*3, 135, -121), (q*6, 137, -121), (q*7, 131, -121), (q*4, 128, -121)]); s.quad(*n, NOSTRIL); s.fan(n, (q*5, 133 + UP, -117), NOSTRIL)
    s.part('eye', 'head'); o = s.opening(q, [HR, HE], 2)
    br = pts([(q*14, 161, -93), (q*10, 155, -98), (q*12, 152, -98), (q*14, 157, -93)]); s.bridge(o, br, SHADE)
    s.quad(*br, EYE)
    # the lop ear: rooted at the poll, hanging forward beside the eye; closed, its inside darker
    s.part('ear' + 'LR'[q < 0], 'ear' + 'LR'[q < 0])
    O = [(8, 180, -86), (13, 183, -74), (24, 175, -67), (31, 160, -70), (32, 145, -79), (28, 139, -88), (21, 150, -95), (14, 168, -95)]; mid = (25, 163, -84)
    a = [s.v(q*x, u + UP, b, new=True) for x, u, b in O]; b_ = [s.v(q*(x - 3), u - 1 + UP, b + 1, new=True) for x, u, b in O]
    for k in range(8):
        j = (k + 1) % 8; s.quad(a[k], a[j], b_[j], b_[k], SHADE)
    [s.tri(a[k], a[(k + 1) % 8], m, HIDE) for m in [s.v(q*27, 164 + UP, -85, new=True)] for k in range(8)]
    [s.tri(b_[(k + 1) % 8], b_[k], m, EARIN) for m in [s.v(q*21, 162 + UP, -82, new=True)] for k in range(8)]
s.slit((8, 127 + UP, -110), (12, 134 + UP, -96), 2, NOSTRIL, deep=1); s.slit((-8, 127 + UP, -110), (-12, 134 + UP, -96), 2, NOSTRIL, deep=1)

# ---- the tail: one thick curl
s.part('tail', 'tail')
t = [((0, 177, 84), 4, 4), ((2, 183, 92), 3.5, 3.5), ((4, 192, 95), 3, 3), ((4, 198, 90), 3, 3), ((2, 195, 84), 2.5, 2.5), ((-1, 188, 85), 2, 2), ((-3, 186, 91), 1.5, 1.5)]
s.limb([((x, u + UP, b), w, d) for (x, u, b), w, d in t], [SHADE, HIDE, HIDE, HIDE, SHADE, SHADE], sides=4, stagger=False, crest=0, hollow=0, end='cap', ridge=(1, 0, 0))

# ---- legs. rows from the sole up: (up, back of the leg's line, half width, half depth, how much higher the front corner stands)
FORE = [(0, -6, 7.8, 9.8, 0), (10, -2, 6.2, 6.8, 0), (17, 1, 7.8, 8.6, 1), (26, 1, 5.8, 6.2, 0), (62, 2, 5.8, 6.8, 1), (74, -.5, 8.6, 9.6, 3), (86, 0, 7, 7.8, 0), (WATER, 1, 8, 9.4, 0), (132, 1, 11, 14, 2)]
HIND = [(0, -4, 7.6, 9.4, 0), (10, 0, 6, 6.5, 0), (17, 3, 7.5, 8.2, 1), (26, 6, 5.5, 5.9, 0), (60, 15, 5.7, 7.3, -1), (72, 19, 7, 11, -3), (86, 14, 6.6, 9.6, 0), (WATER, 7, 8.6, 13, 0), (133, -1, 13, 21, 3)]
FORM = [(-.62, 1), (.8, .92), (1, -.8), (-.1, -1), (-.95, -.6)]                   # a flat front, a flat outside, a corner behind
LX, FB, HB_ = 23, -27, 64


def leg(q, rows, at, cuts, names):
    s.part(names[0][0].lower() + 'leg', names[0]); R = []
    for i, (u, b, w, d, t) in enumerate(rows):
        lab = names[2] if i < 3 else names[1] if i < 5 else names[0]; x0 = LX + (3 if i > 7 else 0)
        R.append([s.v(q*(x0 + fx*w), u + (t*fy if u else 0), at + b - fy*d, label=lab) for fx, fy in FORM])
    for i in range(len(R) - 1):
        wet = rows[i + 1][0] <= WATER
        for k in range(5):
            j = (k + 1) % 5; c = HOOF if i == 0 else (WET2 if k in (3, 4) else WET) if wet else (HIDE if k in (0, 1) else SHADE)
            s.quad(R[i][k], R[i][j], R[i + 1][j], R[i + 1][k], c, turn=(k + i) % 2)
    s.cap(R[0], HOOF); s.bridge(s.opening(q, cuts, 3, 2), R[-1], [HIDE, HIDE, HIDE, HIDE, SHADE, SHADE])
    return R


for q, S in ((1, 'L'), (-1, 'R')):
    leg(q, FORE, FB, [T1, T2], ['F' + S + '0', 'F' + S + '1', 'F' + S + '2']); leg(q, HIND, HB_, [T5, T6], ['H' + S + '0', 'H' + S + '1', 'H' + S + '2'])
