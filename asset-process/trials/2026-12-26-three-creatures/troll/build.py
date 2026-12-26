"""Hill troll: walks on his fists, his back a hill of turf, a sheep grazing on it. Run through the kit (KIT = its folder): python build.py -> model.bin, joints.json, clips/ (the movements stand below the body)
Places are (x, up, back): x to his own left, the face looks to minus back. Every number was read off four.png / picture.png."""
import sys, os, json, math
sys.path.insert(0, os.environ['KIT'])
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl
HERE = os.path.dirname(os.path.abspath(__file__))
s = Skin(); s.glow('body', 0)                                         # one face label for all: he fades as he dies
ST = lambda l: hsl(5, 1, int(l))                                      # stone hide, one hue
EARTH, EARTH2, GRASS = hsl(4, 4, 27), hsl(4, 4, 17), hsl(12, 6, 41)
MOUTH, TUSK, TUSK2, EYE, PUPIL = hsl(4, 5, 26), hsl(7, 2, 112), hsl(7, 2, 88), hsl(12, 7, 62), hsl(5, 1, 13)
HIDE = ST(38); CREASE, GROOVE, KNUCKLE = ST(32), ST(20), ST(41)

# ---------------------------------------------------------------- the joints: name, parent, place
J = [('hips', None, (0, 108, 92)), ('spine', 'hips', (0, 140, 45)), ('chest', 'spine', (0, 160, -5)),
     ('neck', 'chest', (0, 158, -58)), ('head', 'neck', (0, 160, -78)), ('jaw', 'head', (0, 128, -86)), ('lids', 'head', (0, 172, -120)),
     ('turf', 'spine', (0, 200, 20)), ('turf_f', 'chest', (0, 160, -5)), ('turf_b', 'hips', (0, 108, 92)), ('turf_l', 'turf', (92, 236, 0)), ('turf_r', 'turf', (-92, 236, 0)), ('sheep', 'turf', (6, 296, -8)), ('sheep_head', 'sheep', None)]
for c in 'lr': J += [('sheep_foreleg_' + c, 'sheep', None), ('sheep_hindleg_' + c, 'sheep', None)]
for c, k in (('l', 1), ('r', -1)):
    J += [('shoulder_' + c, 'chest', (96 * k, 172, -12)), ('arm_' + c, 'chest', (96 * k, 172, -12)), ('forearm_' + c, 'arm_' + c, (122 * k, 132, 0)), ('hand_' + c, 'forearm_' + c, (122 * k, 64, -46)),
          ('fingers_' + c, 'hand_' + c, (120 * k, 36, -92)), ('thumb_' + c, 'hand_' + c, (82 * k, 46, -44)),
          ('groin_' + c, 'hips', (46 * k, 92, 84)), ('thigh_' + c, 'hips', (46 * k, 92, 84)), ('shin_' + c, 'thigh_' + c, (46 * k, 57, 62)), ('foot_' + c, 'shin_' + c, (42 * k, 26, 84)), ('toes_' + c, 'foot_' + c, (42 * k, 10, 52))]

# ---------------------------------------------------------------- trunk: sections from the neck to the rump
def cut(back, half, label): return s.cut([(x, up, back) for x, up in half], label)
s.part('body')
N = cut(-72, [(0, 208), (34, 205), (51, 186), (52, 152), (46, 126), (22, 114), (0, 112)], 'neck')
T = [cut(-50, [(0, 218), (50, 212), (78, 190), (80, 150), (60, 112), (24, 92), (0, 88)], 'chest'),
     cut(-10, [(0, 236), (56, 224), (88, 200), (92, 150), (68, 106), (28, 76), (0, 72)], 'chest'),
     cut(40, [(0, 242), (58, 226), (92, 196), (90, 146), (63, 102), (30, 71), (0, 67)], 'spine'),
     cut(84, [(0, 232), (54, 212), (90, 180), (86, 140), (66, 102), (26, 70), (0, 65)], 'hips'),
     cut(121, [(0, 204), (40, 192), (74, 166), (74, 130), (54, 103), (22, 86), (0, 83)], 'hips'),
     cut(141, [(0, 180), (28, 176), (47, 154), (46, 128), (32, 116), (13, 109), (0, 107)], 'hips')]
s.between(N, T[0], HIDE)
for q_ in (4, 5, 7, 8): s.L[T[2][q_]] = 'hips'                       # where the legs begin: they tore from the spine when he reared
s.between(T[0], T[1], HIDE, skip=(2, 3)); s.between(T[1], T[2], HIDE, skip=(2, 3))
s.between(T[2], T[3], HIDE, skip=(4,)); s.between(T[3], T[4], HIDE, skip=(4,)); s.between(T[4], T[5], HIDE)
s.fan(T[5], (0, 114, 147), HIDE)

def tie(a, b, turn=(), col=HIDE, dark=()):
    """Skin between two rings of one count, point k to point k. dark: the strips that are grooves."""
    n = len(a)
    for i in range(n): j = (i + 1) % n; s.quad(a[i], a[j], b[j], b[i], GROOVE if i in dark else col, 1 if i in turn else 0)
FRONT = {q for q in range(10) if q % 3}; TIPS = {12 + q for q in range(10) if q % 3}

# ---------------------------------------------------------------- arms and legs, both sides
B, C, D, E, F = T[0], T[1], T[2], T[3], T[4]; n = len(B)
idx = lambda side, i: i if side > 0 else (n - i) % n
def grooved(k, xs, grow, deep, prof):
    """The front of a fist or foot: toe or finger edges at xs (pairs), a groove between each. prof: rows of f(x) -> (up, back). -> rows of places"""
    out = []
    for f, g in prof:
        r = []
        for i, (a, b) in enumerate(xs):
            r += [(a * k,) + f(a), (b * k,) + f(b)]
            if i < len(xs) - 1: m = (b + xs[i + 1][0]) / 2; u, z = f(m); r.append((m * k, u + g, z + deep))
        out.append(r)
    return out

for c, k in (('l', 1), ('r', -1)):
    P = lambda rows, lab: [s.v(x * k, u, z, lab) for x, u, z in rows]
    i = lambda cutt, q: cutt[idx(k, q)]
    s.part('arm')
    a0 = [i(B, 2), i(C, 2), i(D, 2), i(D, 3), i(D, 4), i(C, 4), i(B, 4), i(B, 3)]
    # order round the arm: front-out, out, back-out, back, back-in, in, front-in, front
    a1 = P([(100, 203, -54), (108, 208, -14), (104, 203, 28), (110, 176, 43), (98, 134, 30), (84, 116, -12), (84, 126, -50), (88, 170, -70)], 'shoulder_' + c)
    a2 = P([(137, 171, -51), (146, 161, -12), (138, 166, 24), (127, 152, 41), (108, 127, 29), (90, 111, -14), (92, 117, -51), (114, 147, -71)], 'arm_' + c)
    a3 = P([(140, 154, -44), (147, 147, -11), (140, 153, 18), (123, 140, 27), (106, 117, 19), (91, 108, -16), (95, 110, -44), (117, 134, -56)], 'forearm_' + c)
    a5 = P([(157, 116, -58), (171, 97, -14), (158, 112, 21), (127, 121, 33), (100, 97, 18), (86, 91, -24), (94, 91, -62), (121, 116, -69)], 'forearm_' + c)
    a6 = P([(146, 74, -74), (157, 60, -46), (147, 53, -16), (122, 50, -10), (99, 53, -16), (89, 62, -46), (97, 73, -73), (121, 77, -80)], 'hand_' + c)
    a7 = P([(153, 58, -92), (164, 46, -50), (156, 42, -9), (122, 42, -6), (92, 42, -10), (80, 48, -50), (88, 58, -91), (119, 62, -98)], 'hand_' + c)
    for a, b in ((a0, a1), (a1, a2), (a2, a3), (a3, a5), (a5, a6), (a6, a7)): tie(a, b, col=CREASE if a is a2 else HIDE)
    s.part('hand')
    bow = lambda z, h=0: (lambda x: z + abs(x - 118) ** 2 / 170 + h)
    up = lambda u: (lambda x: u - abs(x - 116) * .06)
    f = [(80, 97), (104, 118), (125, 140), (147, 162)]; b = [(156, 144), (138, 126), (120, 108), (102, 90)]
    rows = grooved(k, f, 0, 9, [((lambda x: (40 - abs(x - 116) * .07, -107 + (x - 118) ** 2 / 190)), -4), ((lambda x: (12, -109 + (x - 118) ** 2 / 190)), 0), ((lambda x: (0, -98 + (x - 118) ** 2 / 220)), 3)])
    rows[2] = [((x * k - 118) * .93 * k + 118 * k, u, z) for x, u, z in rows[2]]
    back = grooved(k, b, 0, -6, [((lambda x: (27, -17)), 0), ((lambda x: (15, -8)), 0), ((lambda x: (0, -17)), 2)])            # finger tips, curled under the palm
    sides = [[(165, 32, -52), (79, 34, -52)], [(164, 12, -52), (80, 12, -52)], [(155, 0, -52), (87, 0, -52)]]
    h = [[s.v(*q, 'hand_' + c if m == 0 and w else 'fingers_' + c) for w, g in enumerate((r, [(o[0] * k, *o[1:])], e, [(y[0] * k, *y[1:])])) for q in g] for m, (r, e, (o, y)) in enumerate(zip(rows, back, sides))]
    # back of the hand: from the ring of the wrist to the knuckles, by hand so that each finger has its plane
    top = h[0]; F3 = lambda a, b, cc, col=HIDE: s.tri(a, b, cc, col)
    # 0..10 knuckles from inside to outside, 11 outer side, 12..22 finger tips behind from outside to inside, 23 inner side
    DARK = FRONT | TIPS
    fi, fr, fo, oo, bo, bb, bi, ii = a7[6], a7[7], a7[0], a7[1], a7[2], a7[3], a7[4], a7[5]
    for q in range(0, 3): F3(fi, top[q], top[q + 1], GROOVE if q in DARK else HIDE)
    F3(fi, top[3], fr)
    for q in range(3, 7): F3(fr, top[q], top[q + 1], GROOVE if q in DARK else HIDE)
    F3(fr, top[7], fo)
    for q in range(7, 10): F3(fo, top[q], top[q + 1], GROOVE if q in DARK else HIDE)
    s.quad(fo, top[10], top[11], oo, HIDE); s.quad(oo, top[11], top[12], bo, HIDE)
    for q in range(12, 15): F3(bo, top[q], top[q + 1], GROOVE if q in DARK else HIDE)
    F3(bo, top[15], bb)
    for q in range(15, 19): F3(bb, top[q], top[q + 1], GROOVE if q in DARK else HIDE)
    F3(bb, top[19], bi)
    for q in range(19, 22): F3(bi, top[q], top[q + 1], GROOVE if q in DARK else HIDE)
    s.quad(bi, top[22], top[23], ii, HIDE); s.quad(ii, top[23], top[0], fi, HIDE)
    tie(h[0], h[1], dark=DARK, col=KNUCKLE); tie(h[1], h[2], dark=DARK, col=CREASE); s.cap(h[2], HIDE)
    s.part('thumb')
    th = [P([(x1, u + d, z0), (x1 + 2, u, z1), (x0, u - 1, z1 + 1), (x0, u + d - 1, z0 + 2)], 'thumb_' + c) for x0, x1, u, d, z0, z1 in ((77, 86, 55, 2, -74, -44), (69, 88, 41, 0, -90, -42), (68, 90, 12, 0, -93, -48), (75, 90, 1, 0, -84, -54))]
    s.tube(th, HIDE); s.cap(th[0], HIDE)
    s.part('leg')
    l0 = [i(D, 4), i(E, 4), i(F, 4), i(F, 5), i(E, 5), i(D, 5)]            # front-out, out, back-out, back-in, in, front-in
    l1 = P([(58, 84, 36), (68, 86, 72), (60, 80, 106), (33, 72, 104), (19, 65, 76), (28, 66, 39)], 'groin_' + c)
    l2 = P([(55, 58, 33), (67, 60, 60), (59, 60, 86), (34, 58, 86), (20, 56, 62), (29, 56, 34)], 'shin_' + c)
    l3 = P([(54, 42, 46), (64, 45, 74), (56, 46, 98), (34, 46, 97), (18, 44, 74), (29, 42, 46)], 'shin_' + c)
    l4 = P([(54, 28, 58), (60, 26, 82), (55, 27, 103), (31, 27, 103), (18, 26, 80), (28, 28, 57)], 'foot_' + c)
    for a, b in ((l0, l1), (l1, l2), (l2, l3), (l3, l4)): tie(a, b)
    s.part('foot')
    f = [(14, 27), (31.5, 41), (45, 53), (57, 65)]; arc = lambda z: (lambda x: z + max(0, x - 26) ** 2 / 95)
    rows = grooved(k, f, 0, 5, [((lambda x: (22 - (x - 15) * .08, arc(43)(x))), -4), ((lambda x: (11, arc(33)(x))), 0), ((lambda x: (0, arc(34)(x))), 0)])
    side = [[(67, 15, 78), (64, 16, 104), (48, 17, 111), (30, 16, 110), (17, 15, 98), (14, 15, 72)], [(70, 6, 80), (67, 7, 106), (48, 8, 113), (28, 7, 112), (15, 6, 100), (12, 6, 72)],
            [(68, 0, 80), (65, 0, 105), (48, 0, 111), (29, 0, 110), (16, 0, 98), (14, 0, 72)]]
    h = [P([(x * k, u, z) for x, u, z in r], 'toes_' + c) + P(q, 'foot_' + c) for r, q in zip(rows, side)]; top = h[0]
    fo, oo, bo, bi, ii, fi = l4; DARK = FRONT
    for q in range(0, 5): F3(fi, top[q], top[q + 1], GROOVE if q in DARK else HIDE)
    F3(fi, top[5], fo)
    for q in range(5, 10): F3(fo, top[q], top[q + 1], GROOVE if q in DARK else HIDE)
    s.quad(fo, top[10], top[11], oo, HIDE); s.quad(oo, top[11], top[12], bo, HIDE); F3(bo, top[12], top[13]); s.quad(bo, top[13], top[14], bi, HIDE)
    s.quad(bi, top[14], top[15], ii, HIDE); s.quad(ii, top[15], top[16], fi, HIDE); F3(fi, top[16], top[0])
    tie(h[0], h[1], dark=DARK, col=KNUCKLE); tie(h[1], h[2], dark=DARK, col=CREASE); s.cap(h[2], HIDE)

# ---------------------------------------------------------------- head: named corners, faces between them, mirrored
s.part('head')
V = dict(FT0=(0, 203, -108), FT1=(38, 206, -98), BIt=(6, 194, -145), BIb=(10, 183, -152), BIu=(12, 177, -143), BOt=(39, 201, -124), BOx=(55, 187, -106), BOb=(46, 186, -128), BOu=(47, 179, -117),
         G0=(0, 188, -137), NR=(0, 178, -141), NT=(9, 173, -144), LI=(13, 170, -138), LM=(27, 164, -132), LO=(43, 171, -117), E1=(16, 175, -135), E2=(34, 177.5, -121), E3a=(20, 169.5, -133), E3b=(29, 170, -126),
         T1=(22, 175.7, -130), T2=(27, 176.4, -126), PU=(24.5, 172, -129), T=(50, 175, -101), C1=(11, 163, -138), C2=(28, 154, -131), C3=(47, 162, -112),
         NM=(12, 150, -155), NB=(12, 121, -157), N0=(0, 109, -148), NSm=(19, 137, -141), NSb=(17, 118, -144), Wt=(16, 161, -140), W=(29, 146, -128), Wb=(18, 135, -132),
         U1=(12, 121, -131), U2=(25, 124, -124), M=(44, 131, -92), L1=(14, 114, -136), L2=(30, 117, -124), LL1=(15, 105, -140), LL2=(36, 111, -120), CH1=(18, 94, -124), CH2=(37, 104, -103),
         CK=(47, 146, -103), Jw=(51, 128, -82), Z=(37, 141, -118))
A = {f'A{q}': N[q] for q in range(7)}
jaw = {'L1', 'L2', 'LL1', 'LL2', 'CH1', 'CH2'}; made = {}
def hv(name):
    m = name.startswith('-'); q = name.lstrip('-')
    if q in A: return N[(len(N) - int(q[1])) % len(N)] if m else A[q]
    if (q, m) not in made: x, u, z = V[q]; made[q, m] = s.v(-x if m and x else x, u, z - (4 if z < -85 else 0), 'jaw' if q in jaw else 'head')
    return made[q, m]
def hf(names, tone, across=False, turn=0):
    names = names.split(); col = ST(tone) if isinstance(tone, (int, float)) and tone < 200 else tone
    for m in ((0,) if across else (0, 1)):
        q = [hv(('-' + a if not a.startswith('-') else a[1:]) if m else a) for a in names]; q = list(dict.fromkeys(q))
        if len(q) == 4: s.quad(*q, col, turn)
        elif len(q) == 3: s.tri(*q, col)
        else: [s.tri(q[0], q[t], q[t + 1], col) for t in range(1, len(q) - 1)]
DK, SH, MD, LT, HI = 13, 28, 41, 50, 57
hf('FT0 FT1 BOt BIt', LT); hf('FT0 BIt G0', SH); hf('G0 BIt BIb', SH); hf('G0 BIb BIu NR', SH)
hf('BIt BOt BOb BIb', HI); hf('BOt BOx BOb', LT); hf('FT1 BOx BOt', MD); hf('BIb BOb BOu BIu', SH); hf('BOb BOx BOu', SH); hf('BOu BOx T', SH)
hf('BIu E1 T1 T2 E2 BOu', DK); hf('BIu E1 LI', DK); hf('LI E1 E3a', DK); hf('LI E3a LM', DK); hf('E3a E3b LM', DK); hf('LM E3b LO', DK); hf('E3b E2 LO', DK); hf('E2 BOu LO', DK)
hf('E1 T1 PU E3a', EYE); hf('T2 E2 E3b PU', EYE); hf('PU E3b E3a', EYE); hf('T1 T2 PU', PUPIL)
hf('BOu T LO', SH); hf('LI LM C2 C1', MD); hf('LM LO C3 C2', LT); hf('LO T C3', MD)
hf('NR BIu LI NT', MD); hf('NT LI C1', SH); hf('NR NT -NT', HI, True); hf('NT -NT -NM NM', HI, True); hf('NM -NM -NB NB', HI, True); hf('NB -NB N0', LT, True)
hf('NT C1 Wt', MD); hf('NT Wt NM', LT); hf('NM Wt NSm', MD); hf('NM NSm NSb NB', LT); hf('NB NSb N0', MD); hf('N0 NSb -NSb', SH, True); hf('NSb NSm -NSm -NSb', SH, True)
hf('Wt W Wb NSm', HI); hf('NSm Wb -Wb -NSm', DK, True); hf('C1 C2 W Wt', SH); hf('W C2 U2 Wb', MD); hf('Wb U2 U1', SH); hf('Wb -Wb -U1 U1', SH, True)
hf('C2 Z U2', LT); hf('Z M U2', LT); hf('C2 C3 CK Z', MD); hf('Z CK M', MD); hf('CK Jw M', MD); hf('C3 T CK', SH)
hf('U1 -U1 -L1 L1', MOUTH, True); hf('U1 U2 L2 L1', MOUTH); hf('U2 M L2', MOUTH)
hf('L1 -L1 -LL1 LL1', LT, True); hf('L1 L2 LL2 LL1', LT); hf('L2 M LL2', LT); hf('M Jw LL2', MD)
hf('LL1 -LL1 -CH1 CH1', MD, True); hf('LL1 LL2 CH2 CH1', MD); hf('LL2 Jw CH2', SH)
hf('CH1 -CH1 A6', SH, True); hf('CH1 A6 A5', SH); hf('CH1 CH2 A5', SH); hf('CH2 Jw A4 A5', SH)
hf('FT0 FT1 A1 A0', SH); hf('FT1 BOx A2 A1', SH); hf('BOx T A3 A2', SH); hf('T CK A3', 32); hf('CK Jw A4 A3', 32)
s.part('lid', 'lids')                                                   # behind the eyes, in the head; the dead shuts them: they come forward by SHUT
SHUT = 14
for k in (1, -1):
    e = [s.v(k * x, u, z - 4 - 2.5 + SHUT, new=True) for x, u, z in ((14, 177, -137), (25, 178.5, -128.5), (37, 179.5, -119), (30, 168, -125), (19, 167.5, -134.5))]
    e = e if k > 0 else e[::-1]
    [s.tri(e[0], e[q], e[q + 1], ST(41)) for q in (1, 2, 3)]
s.part('tusk', 'jaw')
for k in (1, -1):
    t = [[s.v(k * (28 + a * w), u + z * .1, b - 4 + z * w) for a, z in ((1, 0), (0, 1), (-1, 0), (0, -1))] for w, u, b in ((6, 109, -126), (7, 119, -129))]
    s.tube(t, TUSK, close=None); s.fan(t[1], (k * 26, 138, -139), TUSK); s.cap(t[0], TUSK2)

# ---------------------------------------------------------------- the hill of turf: rim read point by point (x, up of the grass edge, thickness of earth, back)
s.part('turf', 'turf')
RIM = [(0, 209, 12, -130), (30, 219, 13, -128), (55, 211, 15, -114), (77, 200, 17, -95), (99, 222, 13, -58), (110, 214, 15, -18), (120, 220, 13, 12), (132, 205, 15, 38), (138, 185, 17, 60), (134, 192, 14, 84),
       (118, 173, 17, 110), (95, 183, 14, 128), (68, 154, 17, 142), (37, 185, 14, 146), (0, 190, 14, 148)]
odd = lambda x, u, q: (x, u + (5, -3, 0, 4, -4)[q % 5] if x < 0 else u)                    # his right side a little unlike the left
loop = [(x, u, t, z) for x, u, t, z in RIM] + [(-x, odd(-x, u, q)[1], t, z) for q, (x, u, t, z) in list(enumerate(RIM))[-2:0:-1]]
def out(x, z, d): r = math.hypot(x / 140, (z - 8) / 145) or 1; h = math.hypot(x, z - 8); return x * (1 + d / h), 8 + (z - 8) * (1 + d / h)
sod = lambda x, z: 'turf_f' if z < -80 else 'turf_b' if z > 115 else 'turf' if z > 30 else 'turf_l' if x > 0 else 'turf_r'      # which sod a point of the rim is: they bend with what lies under them
R0 = [s.v(x, u, z, sod(x, z)) for x, u, t, z in loop]
R1 = [s.v(*(lambda q: (q[0], u - t, q[1]))(out(x, z, 4)), sod(x, z)) for x, u, t, z in loop]
R2 = [s.v(*(lambda q: (q[0], u - t - 9, q[1]))(out(x, z, -5)), sod(x, z)) for x, u, t, z in loop]
R3 = [s.v(*(lambda q: (q[0], u - t - 3, q[1]))(out(x, z, -34 if abs(x) < 105 else -56)), sod(x, z)) for x, u, t, z in loop]
sym = lambda h: h + [(-x, u, z) for x, u, z in h[-2:0:-1]]
G1 = [s.v(*q, 'turf_f' if q[2] < -70 else 'turf_b' if q[2] > 100 else 'turf') for q in sym([(0, 240, -107), (47, 239, -96), (85, 240, -58), (97, 240, 2), (100, 231, 52), (78, 221, 94), (38, 222, 114), (0, 223, 118)])]
G2 = [s.v(*q) for q in sym([(0, 259, -70), (41, 260, -45), (58, 259, 8), (46, 262, 57), (0, 262, 83)])]
s.bridge(R0, G1, hsl(12, 6, 37)); s.bridge(G1, G2, hsl(12, 6, 41)); s.fan(G2, (0, 274, 16), hsl(12, 6, 45))      # three fields: skirt, shoulder, crown
tie3 = lambda a, b, col: [s.quad(a[q], a[(q + 1) % len(a)], b[(q + 1) % len(a)], b[q], col) for q in range(len(a))]
tie3(R0, R1, EARTH); tie3(R1, R2, EARTH2); tie3(R2, R3, EARTH2)
R4 = [s.v(x * .86, u - 16, 8 + (z - 8) * .86, 'turf_f' if z < -70 else 'turf_b' if z > 100 else 'turf') for x, u, z in sym([(0, 240, -107), (47, 239, -96), (85, 240, -58), (97, 240, 2), (100, 231, 52), (78, 221, 94), (38, 222, 114), (0, 223, 118)])]      # the underside goes on inward: when he rears one sees in there
s.bridge(R3, R4, EARTH2)

# ---------------------------------------------------------------- the sheep, heading to his right front, as all four views have it
WOOL = lambda l: hsl(7, 2, int(l))
O, a = np.array([8., -7.]), math.radians(45)
BIG, LONG, HIGH = 1.2, 1.3, 1.13                                       # the sheep as large as people wanted it
def sh(fw, sd, u):
    fw, sd, u = fw * LONG, sd * BIG, 274 + (u - 280) * HIGH
    return (O[0] - fw * math.sin(a) + sd * math.cos(a), u, O[1] - fw * math.cos(a) - sd * math.sin(a))   # forward, to its left, up
s.part('sheep', 'sheep')
def oval(fw, w, lo, hi, lean=0): return [s.v(*sh(fw + lean * math.sin(q), w * math.cos(q), (lo + hi) / 2 + (hi - lo) / 2 * math.sin(q))) for q in np.radians(np.arange(8) * 45 + 22.5)]
W = [oval(-31, 13, 294, 315), oval(-21, 21, 284, 328), oval(-9, 22.5, 288, 330), oval(3, 24.5, 282, 331.8), oval(13, 21.5, 288, 328), oval(21, 20, 283, 325), oval(30, 12, 287, 312)]      # the wool hangs in lumps
s.tube(W, WOOL(100), close=None); s.fan(W[0], sh(-35, 0, 305), WOOL(100)); s.fan(W[-1], sh(33, 0, 299), WOOL(100))
BLACK, BLACK2 = hsl(5, 1, 13), hsl(5, 1, 20)
s.part('sheephead', 'sheep_head')
def hr(fw, u, w, d, lean): return [s.v(*sh(fw + lean * y * d, x * w, u + y * d)) for x, y in ((-.6, 1), (.6, 1), (1, 0), (.5, -1), (-.5, -1), (-1, 0))]
H = [hr(27, 292, 7, 6, .3), hr(38, 289, 9, 8, .5), hr(45, 278, 7, 6, 1.), hr(48, 269, 4.6, 3.4, 1.)]
s.tube(H, BLACK, close='cap'); s.cap(H[0], BLACK)
for k in (1, -1):
    b = [s.v(*sh(*q)) for q in ((33, k * 7, 294), (38, k * 7, 293), (35, k * 7, 288))]; s.fan(b, sh(32, k * 18, 285), BLACK2); s.cap(b, BLACK2)
    e = [sh(42.3, k * 9.0, 286), sh(45.5, k * 8.0, 284.5), sh(43.3, k * 8.7, 281.5)]; s.tri(*[s.v(*q, new=True) for q in (e if k < 0 else e[::-1])], EYE)
def ground(x, z):
    """Height of the hill under a place: the same triangles as drawn."""
    best = 0
    for f, p in zip(s.F, s.part_of):
        if p != 'turf': continue
        q = np.array([s.P[i] for i in f], float); M = np.array([[*q[:, 0]], [*q[:, 2]], [1, 1, 1]])
        if abs(np.linalg.det(M)) < 1e-6: continue
        w = np.linalg.solve(M, [x, z, 1])
        if min(w) > -1e-6: best = max(best, w @ q[:, 1])
    return best
for nm, fw in (('fore', 16), ('hind', -20)):
    for c, sd in (('l', 11), ('r', -11)):
        s.part('sheepleg', f'sheep_{nm}leg_{c}'); x, _, z = sh(fw, sd, 0); g = 280 + (ground(x, z) - 274) / HIGH; kn = -3 if nm == 'hind' else 1
        s.tube([[s.v(*sh(fw + d + a_ * w, sd + b_ * w, u)) for a_, b_ in ((1, 1), (1, -1), (-1, -1), (-1, 1))] for d, w, u in ((0, 4.6, 291), (kn, 3, (g + 291) / 2 - 1), (0, 3.3, g - 1))], BLACK2)
s.part('sheepeye', 'sheep_head')

# ---------------------------------------------------------------- paint by planes: one tone a plane, lit from above, in few steps
q8 = lambda l, st=5: round(l / st) * st
def stone(p, nr, col):
    if col != HIDE: return None
    if p[1] > 201 and -40 < p[2] < 112 and nr[1] > .3: return hsl(12, 6, 37) if p[2] > -14 or abs(p[0]) < 48 else EARTH2                                     # under the turf, never seen: the client leaves single pixels open between faces, so they show grass
    if p[1] < 32 and -20 < p[2] < 0 and abs(p[0]) > 85: return ST(41)                                            # the finger tips behind, in the shade of the hand
    if nr[1] < -.15 and (abs(p[0]) > 78 or p[2] < 30): return ST(59 if abs(p[0]) > 78 and p[1] < 60 else 50 if abs(p[0]) > 78 or p[1] > 90 else 41)                 # palm, underarm, chest: the light is baked while he stands, raised they were black
    l = .74 * nr[1] - .55 * nr[2] + .16 * abs(nr[0]); r = max(nr[2], 0) * .55
    l += r * (1.5 if nr[1] > -.1 else 1.1)                             # behind, where the game's light is weak, the paint does not fall as low
    return ST(28 if l < -.42 else 32 if l < -.02 else 41 if l < .5 else 50)
s.paint(('body', 'arm', 'leg', 'hand', 'thumb', 'foot'), stone)
s.paint('sheep', lambda p, nr, col: WOOL(112 if nr[1] > .55 else 100 if nr[1] > 0 else 88 if nr[1] > -.5 else 74))
place = {'sheep_head': sh(27, 0, 295), 'sheep_foreleg_l': sh(16, 11, 291), 'sheep_foreleg_r': sh(16, -11, 291), 'sheep_hindleg_l': sh(-20, 11, 291), 'sheep_hindleg_r': sh(-20, -11, 291), 'sheep': (O[0], ground(*O), O[1])}
J = [(q, p, place.get(q, w)) for q, p, w in J]
from osrskit.rig import Rig, gait, more, key, carriage, rot
from osrskit.onto import strut
R = Rig('hilltroll')
for q, p, w in J: R.joint(q, p, tuple(float(v) for v in w))
R.pins(s)
m = s.finish(R.numbers()); m.save(os.path.join(HERE, 'model.bin'))
json.dump([dict(label=R.numbers()[q], name=q, parent=p, place=[round(float(v), 1) for v in w]) for q, p, w in J], open(os.path.join(HERE, 'joints.json'), 'w'), indent=1)
P_ = np.array([s.P[i] for i in sorted({i for f in s.F for i in f})]); print(len(s.F), 'faces', len(P_), 'points; low', P_.min(0), 'high', P_.max(0))

# ================================================================ the movements
T, S = math.tau, math.sin
LEGS = [(('arm_l', 'forearm_l', 'hand_l'), (122, 0, -58), None, 1), (('arm_r', 'forearm_r', 'hand_r'), (-122, 0, -58), None, 1),
        (('thigh_l', 'shin_l', 'foot_l'), (42, 0, 76), None, -1), (('thigh_r', 'shin_r', 'foot_r'), (-42, 0, 76), None, -1)]
BACK, WORST = 235, {}
TRUNK = dict(pelvis='hips', between=['spine'], neck=['neck'], head='head')


def about(k, deg):
    """A turn of deg degrees about the axis k."""
    x = np.array(k, float); x /= np.linalg.norm(x); K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); q = math.radians(deg); return np.eye(3) + math.sin(q) * K + (1 - math.cos(q)) * K @ K


def share(M, w):
    """The share w of a turn."""
    q = math.degrees(math.acos(max(-1., min(1., (np.trace(M) - 1) / 2)))); return np.eye(3) if q < .01 else about((M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]), q * w)


LEFT = (math.cos(a), 0, -math.sin(a))                                       # the sheep's own left: about it its nose goes up and a hanging leg forward


from osrskit.rig import euler
PADS = {f'sheep_{n_}leg_{c}': (sh(fw, sd, 0)[0], sh(fw, sd, 0)[2]) for n_, fw in (('fore', 16), ('hind', -20)) for c, sd in (('l', 11), ('r', -11))}      # where its feet stand


def sheep(p, hop=0, level=.4, graze=0, look=0, legs=(0, 0), tip=0, chew=0, slide=0, stand=0, steps=None):
    """The sheep on its hill. hop: units over the grass; level: how much of the hill's tilt it stands out of; graze: 0 muzzle in the grass .. 1 head up; look: head to its left;
    legs: degrees (fore ones forward, hind ones back); tip: its own nose up; slide: units forward.
    stand: 0..1 how far each foot seeks its own place on the turf, however it slopes; steps: {leg: (units forward, lifted)} for one that walks."""
    def own(j, parent, M): R.put(p, j, None, R.frame(p, parent)[0] @ M); p[j + '.move'] = (0, 0, 0)
    M, _ = R.frame(p, 'turf'); own('sheep', 'turf', M.T @ share(M, 1 - level) @ about(LEFT, tip)); p['sheep.move'] = (-math.sin(a) * slide, hop, -math.cos(a) * slide)
    own('sheep_head', 'sheep', about((0, 1, 0), -look) @ about(LEFT, 52 * graze + 5 * chew))
    for c in 'lr': own('sheep_foreleg_' + c, 'sheep', about(LEFT, legs[0])); own('sheep_hindleg_' + c, 'sheep', about(LEFT, -legs[1]))
    if stand > .01:
        w = np.array([-math.sin(a), 0, -math.cos(a)]); M, o = R.frame(p, 'turf'); B, b = R.frame(p, 'sheep')
        for j, (x, z) in PADS.items():
            f, up = (steps or {}).get(j, (0, 0)); at = np.array([x, 0, z]) + w * f; at[1] = ground(at[0], at[2]) + up; J0 = np.array(R.J[j]['pivot'], float); H = B @ J0 + b; T_ = M @ at + o
            v0 = B @ (np.array([x, ground(x, z), z]) - J0); v1 = T_ - H; n0, n1 = np.linalg.norm(v0), np.linalg.norm(v1); ax = np.cross(v0, v1); an = math.degrees(math.asin(min(1, np.linalg.norm(ax) / n0 / n1)))
            Q = about(ax, an * stand) if an > .1 else np.eye(3); p[j] = euler(B.T @ Q @ B); p[j + '.move'] = tuple(B.T @ (v1 / n1 * (n1 - n0)) * stand)
    return p


SHOULDER = [(100, 203, -54), (108, 208, -14), (104, 203, 28)]; EDGE = [(77, 200, -95), (99, 222, -58), (110, 214, -18), (120, 220, 12), (132, 205, 38)]      # top of the shoulder, and the rim over it


def done(p, hip=.5):
    """Last of all: the helpers at shoulder and hip take their half, and the sods give way to what pushes up under them."""
    for c, k in (('l', 1), ('r', -1)):
        R.share(p, 'thigh_' + c, 'groin_' + c, hip); R.share(p, 'arm_' + c, 'shoulder_' + c); M, o = R.frame(p, 'turf'); up = out = 0
        for x, u, z in SHOULDER:
            q = M.T @ (R.world(p, 'shoulder_' + c, (k * x, u, z)) - o); up = max(up, q[1] + 7 - np.interp(q[2], [e_[2] for e_ in EDGE], [e_[1] for e_ in EDGE])); out = max(out, k * q[0] + 1 - np.interp(q[2], [e_[2] for e_ in EDGE], [e_[0] for e_ in EDGE]))
        p['turf_' + c + '.move'] = (k * min(24., out), min(30., up), 0)
    nod = p.get('neck', (0,))[0] + p.get('head', (0,))[0] - 5; f_ = p.get('turf_f', (0, 0, 0)); p['turf_f'] = (f_[0] + max(0, min(9, .45 * nod)), *f_[1:])                                                                            # the front one with the brow
    return p


# ---------------------------------------------------------------- the poses by hand: everything runs through its points without stopping at them
from scipy.interpolate import PchipInterpolator
def track(*pts):
    """A curve through (cycle, values), smooth, never past a point; before the first and after the last it stands."""
    ts = [q[0] for q in pts]; f = PchipInterpolator(ts, np.array([np.atleast_1d(q[1]) for q in pts], float)); return lambda t: f(min(max(t, ts[0]), ts[-1]))
WR, SOLE = {'l': (122, 64, -46), 'r': (-122, 64, -46)}, {'l': (42, 0, 76), 'r': (-42, 0, 76)}      # where wrists and soles rest


still = lambda v: (lambda t: np.atleast_1d(np.array(v, float)))
ELBOW = (.35, -.1, 1)
def cut_(times): return dict(hold=[b_ - a_ for a_, b_ in zip(times, times[1:])], ease='hold')

FAR = []


def posed(t, name, body, hands, feet, base=None, knee=still((.35, .3, -1)), open_=0, shrug=None):
    """body: {joint: track of turns, or of places for 'x.move'}, on top of the idle's first pose. hands: {side: (wrist's place, how flat the fist lies 0..1, its own turn, elbow: out, up, back)}; feet: {side: (sole's place, toes up, yaw)}."""
    p = more(base or idle0(0), {j: tuple(f(t)) for j, f in body.items()})
    if open_ > 0: p['fingers_r.scale'], p['fingers_r.move'] = (1 + .12 * open_, 1 - .5 * open_, 1), (0, 17 * open_, -72 * open_); p['thumb_r.move'] = (12 * open_, 31 * open_, -16 * open_)        # the right fist opens: the fingers come out from under it, flat
    if shrug is not None: k_ = 'r' if name == 'death' else 'l'; m_ = R.frame(p, 'chest')[0].T @ np.array(shrug(t)); p[f'arm_{k_}.move'] = tuple(m_); p[f'shoulder_{k_}.move'] = tuple(m_ * (.35 if name == 'death' else .65))        # the shoulder goes with the arm (a place in the world)
    for c, k in (('l', 1), ('r', -1)):
        at, flat, tw, el = (f(t) for f in hands[c]); arm = ('arm_' + c, 'forearm_' + c, 'hand_' + c); x, u, z = el; pole = R.frame(p, 'chest')[0] @ np.array([k * x, u, z])
        for _ in range(4):                                                             # a hand that would go into the floor is lifted out of it
            rr = R.reach(p, arm, at, pole); F = R.frame(p, 'forearm_' + c)[0]; local = share(F.T, float(flat[0]))
            R.put(p, 'hand_' + c, None, F @ local @ rot(tw[0], tw[1] * k, tw[2] * k)); p['hand_' + c + '.move'] = (0, 0, 0)
            lo = min(0, R.low(p, s, ['hand_' + c] + ['fingers_' + c, 'thumb_' + c] * (c == 'l' or open_ <= 0))) if name in ('attack', 'death') else 0
            if lo > -.4: break
            at = np.array(at) - np.array([0, lo, 0])
        WORST[name] = max(WORST.get(name, 0), rr); FAR.append((name, t, 'arm_' + c, round(float(rr), 2))) if rr > 1 and flat[0] > .9 else None
        at, tip, yaw = (f(t) for f in feet[c]); M = rot(float(tip[0]), float(yaw[0]) * k, 0); leg = ('thigh_' + c, 'shin_' + c, 'foot_' + c)
        rr = R.reach(p, leg, np.array(at) + M @ np.array([0, 26, 8.]), tuple(np.array(knee(t)) * (k, 1, 1))); WORST[name + ' leg'] = max(WORST.get(name + ' leg', 0), rr); FAR.append((name, t, 'leg_' + c, round(float(rr), 2))) if rr > 1 else None; R.put(p, 'foot_' + c, None, M); p['foot_' + c + '.move'] = (0, 0, 0)
    return p


Z = still(0); FIST = still((0, 0, 0)); RESTH = {c: (still(WR[c]), still(1), FIST, still(ELBOW)) for c in 'lr'}; RESTF = {c: (still(SOLE[c]), Z, Z) for c in 'lr'}

# ---------------------------------------------------------------- idle: he breathes, looks along the ground; the sheep tears grass, once looks up
def idle0(t):
    u = t / 96; br = S(T * u * 2); look = key(t, (0, 0), (20, 0), (36, 1), (56, 1), (76, -.5), (96, 0))
    return {'hips.move': (3 * S(T * u), -3 - 1.2 * br, 1.5 * br), 'hips': (0, 0, .8 * S(T * u)), 'spine': (1.2 * br, 0, 0), 'chest': (1.5 * br, 1.5 * look, -1.2 * S(T * u)), 'chest.move': (0, 2.5 * br, 0),
            'neck': (1.5 * S(T * u * 2 + .7), 7 * look, 0), 'head': (2 + 3 * S(T * u * 2 + 1.1), 9 * look, 3 * look), 'jaw': (-4 - 3 * S(T * u * 2 + 1.5), 0, 0), 'turf_l': (0, 0, -1.5 * br), 'turf_r': (0, 0, 1.5 * br)}


def idle(t):
    p = posed(t, 'idle', {}, RESTH, RESTF, idle0(t)); up = key(t, (0, 0), (44, 0), (52, 1), (70, 1), (78, 0), (96, 0))
    return done(sheep(p, graze=.8 * up + .12 * max(0, S(T * t / 24)), look=key(t, (0, 0), (50, 0), (58, 38), (68, 30), (76, 0), (96, 0)), chew=S(T * t / 8)))


R.sampled('idle', idle, 96, 4)

# ---------------------------------------------------------------- walk
CYC, DUTY, LOW, UP_ = 40, .5, .022, .055
base = carriage(LEGS, BACK, 'heavy', low=LOW, **TRUNK)
def walkbody(u): return more(base(u), {'jaw': (-5 - 3 * S(2 * T * u), 0, 0), 'turf_l': (0, 0, -3 * S(2 * T * u - .8)), 'turf_r': (0, 0, 3 * S(2 * T * u - .8))})
g = gait(R, LEGS, CYC, 4., DUTY, UP_ * BACK, walkbody, tip=14)
R.sampled('walk', g, CYC, 2); print('walk: reach', round(g.reach, 3), 'half stance', round(g.half, 1))
print(strut(R, s, 'walk', 'bear', BACK, limbs=[l[0] for l in LEGS], k=1.15, flex=1.6, lift=1.1, **TRUNK))
for p_ in R.clips['walk']['keys'].values():                                            # the fists swing higher than the short hind legs may
    for c in 'lr':
        lo = max(0, R.low(p_, s, ['hand_' + c, 'fingers_' + c]) - 2); arm = ('arm_' + c, 'forearm_' + c, 'hand_' + c)
        if lo: E, M = R.world(p_, arm[2]), R.frame(p_, arm[2])[0]; R.reach(p_, arm, E + np.array([0, 1.3 * lo, 0])); R.put(p_, arm[2], None, about((1, 0, 0), -.9 * lo) @ M); p_[arm[2] + '.move'] = (0, 0, 0)
for t_, p_ in R.clips['walk']['keys'].items():
    u = t_ / CYC; done(sheep(p_, hop=max(0, 5 * S(2 * T * u - 1.4)), graze=.55 + .12 * S(2 * T * u - 1.6), look=10 * S(T * u), chew=S(4 * T * u), tip=4 * S(2 * T * u - 1)))

# ---------------------------------------------------------------- attack: sinks, heaves himself up, left fist high, comes down with all of him a step ahead, walks back; the sheep flies
HIT, LEN = 30, 60
AB = {'hips.move': track((0, (0, 0, 0)), (5, (-5, -20, 24)), (10, (-7, -14, 6)), (16, (-9, 0, -20)), (22, (-9, 0, -28)), (25, (-5, 0, -36)), (HIT, (5, -22, -52)), (34, (7, -29, -58)), (39, (5, -16, -52)), (45, (0, 0, -26)), (52, (-2, -5, -8)), (LEN, (0, 0, 0))),
      'hips': track((0, (0, 0, 0)), (5, (-3, 4, -2)), (10, (12, 6, -5)), (16, (34, 6, -8)), (22, (46, 7, -7)), (25, (39, 2, -1)), (HIT, (8, -3, 3)), (34, (5, -5, 4)), (40, (3, -2, 2)), (46, (6, 1, -4)), (53, (1, 2, -1)), (LEN, (0, 0, 0))),
      'spine': track((0, (0, 0, 0)), (5, (-9, 5, 0)), (10, (-4, 9, -2)), (17, (13, 11, -5)), (23, (19, 11, -6)), (26, (10, 3, -2)), (HIT, (-9, -7, 2)), (35, (-9, -9, 3)), (41, (0, -3, 0)), (47, (8, 6, -4)), (54, (-1, 1, 0)), (LEN, (0, 0, 0))),
      'chest': track((0, (0, 0, 0)), (5, (-13, 7, 3)), (11, (-7, 14, 0)), (18, (15, 19, -6)), (24, (21, 18, -8)), (27, (8, 2, -2)), (HIT, (-12, -12, 2)), (35, (-9, -16, 4)), (42, (3, -5, 0)), (48, (9, 8, -6)), (54, (-3, 0, 1)), (LEN, (0, 0, 0))),
      'chest.move': track((0, (0, 0, 0)), (5, (0, -14, 0)), (12, (0, 0, 0)), (22, (0, 4, 0)), (HIT, (0, -18, -8)), (35, (0, -30, -10)), (42, (0, 0, 0)), (LEN, (0, 0, 0))), 'neck.move': track((0, (0, 0, 0)), (24, (0, 0, 0)), (HIT, (0, 0, -8)), (35, (0, 3, -12)), (43, (0, 0, 0)), (LEN, (0, 0, 0))),
      'neck': track((0, (0, 0, 0)), (5, (6, -6, 0)), (12, (-8, -12, 0)), (19, (-24, -16, 3)), (25, (-28, -14, 3)), (HIT, (13, 12, -2)), (36, (15, 13, -3)), (43, (-4, 0, 2)), (50, (3, -6, 3)), (LEN, (0, 0, 0))),
      'head': track((0, (0, 0, 0)), (5, (10, -8, 2)), (12, (-8, -14, 4)), (19, (-28, -16, 8)), (25, (-32, -13, 8)), (HIT, (12, 12, -4)), (36, (16, 14, -6)), (43, (-6, 4, 4)), (50, (4, -8, 6)), (LEN, (0, 0, 0))),
      'jaw': track((0, (0, 0, 0)), (8, (-3, 0, 0)), (17, (-20, 0, 0)), (24, (-26, 0, 0)), (HIT, (-8, 0, 0)), (35, (-22, 0, 0)), (46, (-4, 0, 0)), (LEN, (0, 0, 0))),
      'turf_f': track((0, (0, 0, 0)), (24, (0, 0, 0)), (HIT, (2, 0, 0)), (34, (9, 0, 0)), (39, (-2, 0, 0)), (44, (3, 0, 0)), (LEN, (0, 0, 0))), 'turf_b': track((0, (0, 0, 0)), (HIT - 1, (0, 0, 0)), (34, (-7, 0, 0)), (39, (2, 0, 0)), (45, (0, 0, 0)), (LEN, (0, 0, 0))),
      'turf_l': track((0, (0, 0, 0)), (12, (0, 0, -4)), (18, (0, 0, -3)), (25, (0, 0, -6)), (HIT, (0, 0, 2)), (34, (0, 0, -9)), (39, (0, 0, 3)), (46, (0, 0, -2)), (LEN, (0, 0, 0))),
      'turf_r': track((0, (0, 0, 0)), (12, (0, 0, 2)), (25, (0, 0, 3)), (HIT, (0, 0, -2)), (34, (0, 0, 9)), (40, (0, 0, -3)), (48, (0, 0, 2)), (LEN, (0, 0, 0)))}
TW = 70                                                                       # the raised fist shows its back and thumb to the front, not the dark palm
UPARM = (1, .1, .1)
SHRUG = track((0, (0, 0, 0)), (9, (0, 0, 0)), (16, (8, 18, -4)), (21, (14, 42, 14)), (26, (14, 42, 14)), (28, (6, 18, -6)), (HIT, (0, 0, 0)), (LEN, (0, 0, 0)))
AH = {'l': (track((0, WR['l']), (5, (128, 66, -40)), (9, (146, 104, -56)), (13, (184, 190, -50)), (17, (200, 316, 40)), (21, (170, 392, 154)), (25, (168, 400, 130)), (28, (150, 270, -100)), (HIT, (90, 64, -166)), (36, (90, 64, -166)), (40, (92, 78, -152)), (45, (106, 92, -92)), (50, WR['l']), (LEN, WR['l'])),
            track((0, 1), (5, 1), (9, .3), (14, 0), (26, 0), (HIT, 1), (LEN, 1)), track((0, (0, 0, 0)), (5, (0, 0, 0)), (14, (-20, 0, 0)), (20, (0, TW, 0)), (26, (10, TW, 0)), (HIT, (0, 0, 0)), (LEN, (0, 0, 0))), track((0, ELBOW), (6, ELBOW), (14, UPARM), (26, UPARM), (HIT, (.8, .1, .7)), (40, ELBOW), (LEN, ELBOW))),
      'r': (track((0, WR['r']), (8, WR['r']), (13, (-128, 122, -84)), (18, (-126, 166, -96)), (24, (-122, 150, -96)), (HIT - 1, (-138, 64, -96)), (40, (-138, 64, -96)), (45, (-132, 84, -70)), (50, WR['r']), (LEN, WR['r'])),
            track((0, 1), (8, 1), (13, .3), (24, .2), (HIT - 1, 1), (LEN, 1)), FIST, still(ELBOW))}
# the feet step under him as he goes up, one after the other, and stand flat through the whole blow, knees outward; then back again
LF, RF = (66, 0, 36), (-66, 0, 30)
AF = {'l': (track((0, SOLE['l']), (6, SOLE['l']), (9, (52, 14, 60)), (12, LF), (47, LF), (51, (50, 12, 60)), (55, SOLE['l']), (LEN, SOLE['l'])), track((0, 0), (6, 0), (9, 8), (12, 0), (47, 0), (51, -8), (55, 0), (LEN, 0)), track((0, 0), (6, 0), (12, 26), (47, 26), (55, 0), (LEN, 0))),
      'r': (track((0, SOLE['r']), (10, SOLE['r']), (13, (-52, 14, 56)), (16, RF), (40, RF), (44, (-50, 12, 56)), (48, SOLE['r']), (LEN, SOLE['r'])), track((0, 0), (10, 0), (13, 8), (16, 0), (40, 0), (44, -8), (48, 0), (LEN, 0)), track((0, 0), (10, 0), (16, 26), (40, 26), (48, 0), (LEN, 0)))}
KNEE = (.35, .3, -1); WIDE = (1, .6, -.25)
AK = track((0, KNEE), (2, KNEE), (6, WIDE), (12, KNEE), (24, KNEE), (HIT - 1, WIDE), (38, WIDE), (45, KNEE), (LEN, KNEE))
def attack(t):
    k = lambda *q: float(track((0, 0), *q)(t)[0])
    return done(sheep(posed(t, 'attack', AB, AH, AF, knee=AK, shrug=SHRUG), hop=k((HIT - 1, 0), (HIT + 3, 42), (HIT + 6, 58), (HIT + 10, 44), (HIT + 15, 0), (HIT + 18, 6), (HIT + 21, 0), (LEN, 0)), level=k((8, .4), (22, .35), (HIT, .8), (50, .6), (LEN, .4)) or .4,
        graze=k((6, .8), (14, 1.2), (HIT, .8), (HIT + 9, 1.2), (LEN - 9, .9), (LEN, 0)), legs=(k((8, 10), (16, 32), (25, 26), (HIT, 0), (HIT + 4, 66), (HIT + 10, 68), (HIT + 15, 14), (HIT + 20, 0), (LEN, 0)), k((8, 0), (16, 12), (HIT, 0), (HIT + 4, 60), (HIT + 10, 64), (HIT + 15, 12), (HIT + 20, 0), (LEN, 0))),
        tip=k((HIT, 0), (HIT + 4, 14), (HIT + 12, -10), (HIT + 17, 0), (LEN, 0)), chew=S(T * t / 9) if t > 4 and t < LEN else 0, look=k((HIT, 0), (HIT + 9, 24), (LEN - 6, 10), (LEN, 0))))
AT = [0, 3, 6, 9, 12, 15, 18, 21, 24, 26, 28, 30, 33, 36, 39, 42, 45, 48, 51, 54, 57, 60]
R.clip('attack', LEN, {t: attack(t) for t in AT}, priority=6, **cut_(AT))

# ---------------------------------------------------------------- being hit: his right arm gives way under him, the left fist steps back, he pushes himself up again
BL = 48
BB = {'hips.move': track((0, (0, 0, 0)), (4, (-3, -4, 8)), (10, (-8, -8, 20)), (18, (-6, -8, 16)), (32, (0, -4, 4)), (BL, (0, 0, 0))), 'hips': track((0, (0, 0, 0)), (4, (2, 3, -2)), (10, (-4, 5, -5)), (20, (-3, 3, -3)), (34, (1, -1, 1)), (BL, (0, 0, 0))),
      'spine': track((0, (0, 0, 0)), (5, (3, 5, -3)), (11, (-5, 7, -6)), (20, (-4, 5, -5)), (35, (1, -1, 1)), (BL, (0, 0, 0))), 'chest': track((0, (0, 0, 0)), (4, (6, 8, -5)), (11, (-5, 12, -12)), (20, (-4, 8, -9)), (36, (2, -2, 1)), (BL, (0, 0, 0))),
      'neck': track((0, (0, 0, 0)), (4, (2, 8, 0)), (10, (2, 14, -6)), (20, (-6, 6, -4)), (36, (2, -3, 0)), (BL, (0, 0, 0))), 'head': track((0, (0, 0, 0)), (4, (8, 10, -4)), (10, (6, 18, -12)), (20, (-6, 8, -8)), (36, (3, -4, 2)), (BL, (0, 0, 0))),
      'jaw': track((0, (0, 0, 0)), (4, (-18, 0, 0)), (11, (-14, 0, 0)), (24, (-5, 0, 0)), (BL, (0, 0, 0))), 'turf_l': track((0, (0, 0, 0)), (5, (0, 0, -8)), (10, (0, 0, -14)), (16, (0, 0, 5)), (22, (0, 0, -3)), (BL, (0, 0, 0))), 'turf_r': track((0, (0, 0, 0)), (6, (0, 0, 10)), (12, (0, 0, -5)), (18, (0, 0, 4)), (BL, (0, 0, 0)))}
BH = {'l': (track((0, WR['l']), (3, (124, 78, -44)), (7, (130, 96, -26)), (12, (130, 64, -8)), (28, (130, 64, -8)), (33, (126, 82, -28)), (38, WR['l']), (BL, WR['l'])), still(1), FIST, still(ELBOW)),
      'r': (track((0, WR['r']), (4, WR['r']), (10, (-132, 64, -54)), (30, (-132, 64, -54)), (36, (-128, 72, -52)), (41, WR['r']), (BL, WR['r'])), still(1), FIST, track((0, ELBOW), (4, ELBOW), (10, (1, .1, .6)), (24, (1, .1, .6)), (36, ELBOW), (BL, ELBOW)))}
def block(t):
    k = lambda *q: float(track((0, 0), *q)(t)[0])
    return done(sheep(posed(t, 'block', BB, BH, RESTF), hop=k((3, 0), (8, 16), (14, 0), (17, 3), (20, 0), (BL, 0)), graze=k((4, .9), (24, 1.1), (38, .8), (BL, 0)), legs=(k((3, 0), (8, 34), (14, 14), (30, 6), (BL, 0)), k((3, 0), (8, 34), (14, 14), (30, 4), (BL, 0))), look=k((8, 10), (20, -25), (34, -15), (BL, 0)), tip=k((3, 0), (8, 8), (14, -4), (22, 0), (BL, 0))))
BT = [0, 2, 4, 6, 8, 11, 14, 17, 20, 24, 28, 32, 36, 40, 44, 48]
R.clip('block', BL, {t: block(t) for t in BT}, priority=5, **cut_(BT))

# ---------------------------------------------------------------- death: rears, falls on his fists; the left arm gives way, that shoulder and that side of the hill hit the ground, the right arm slides out with an open hand, chin down, eyes shut.
# The sheep is thrown up, lands on the slope, looks about, goes a step up and grazes on
DL = 200
NECK, HEAD, RIGHT = (-14, 6, -8), (-8, 8, -12), (-118, 31, -136)           # how neck and head lie, and where the right wrist slides to
def lie(*q): return (*q, (DL, q[-1][1]))
DB = {'hips.move': track(*lie((0, (0, 0, 0)), (6, (3, -8, 12)), (18, (4, 5, 0)), (26, (2, 5, -4)), (36, (0, -8, -20)), (42, (2, -20, -28)), (47, (6, -31, -32)), (53, (8, -60, -32)), (57, (8, -54, -32)), (61, (8, -60, -32)), (65, (8, -56, -32)), (69, (8, -59, -32)))),
      'hips': track(*lie((0, (0, 0, 0)), (6, (-3, -4, 2)), (18, (30, -6, 4)), (26, (36, 4, -3)), (36, (2, 3, 0)), (42, (-7, 1, 8)), (47, (-9, 0, 12)), (53, (-3, 0, 8)), (61, (-2, 0, 11)), (65, (-2, 0, 9)), (69, (-2, 0, 11)))),
      'spine': track(*lie((0, (0, 0, 0)), (6, (-5, -3, 0)), (19, (9, -5, 2)), (27, (9, 4, -2)), (37, (-3, 3, 1)), (43, (-6, 0, 6)), (47, (-6, 0, 10)), (53, (-1, 0, 6)), (61, (0, 0, 8)))),
      'chest': track(*lie((0, (0, 0, 0)), (6, (-7, -4, 0)), (20, (12, -8, 3)), (28, (10, 7, -3)), (37, (-5, 4, 1)), (42, (-7, -3, 9)), (47, (-4, -6, 12)), (51, (2, -4, 6)), (56, (-1, -5, 11)), (65, (0, -5, 9)), (69, (-1, -5, 11)))),
      'neck': track(*lie((0, (0, 0, 0)), (6, (-3, 4, 0)), (18, (-4, -8, 0)), (27, (-8, 9, 0)), (38, (4, 4, 0)), (46, (12, 8, -8)), (52, (-6, 4, -6)), (56, (0, 5, -6)), (62, NECK))),
      'head': track(*lie((0, (0, 0, 0)), (6, (-4, 5, 0)), (18, (6, -10, 0)), (27, (0, 12, 4)), (38, (8, 4, 0)), (46, (16, 8, -10)), (52, (-6, 6, -8)), (56, (2, 7, -8)), (62, HEAD))),
      'jaw': track(*lie((0, (0, 0, 0)), (17, (-24, 0, 0)), (28, (-20, 0, 0)), (44, (-14, 0, 0)), (53, (3, 0, 0)))),
      'groin_l.move': track(*lie((0, (0, 0, 0)), (44, (0, 0, 0)), (52, (0, 12, 0)))),
      'lids.move': track(*lie((0, (0, 0, 0)), (50, (0, 0, 0)), (57, (0, 0, -SHUT)))),
      'turf_l': track(*lie((0, (0, 0, 0)), (18, (0, 0, -10)), (36, (0, 0, -6)), (47, (0, 0, -12)), (52, (0, 0, 3)), (60, (0, 0, -4)))), 'turf_r': track(*lie((0, (0, 0, 0)), (18, (0, 0, 10)), (36, (0, 0, 6)), (47, (0, 0, 16)), (52, (0, 0, -3)), (60, (0, 0, 2))))}
FLATL, FLATR = (1, .22, .6), (1, .15, .5)
DH = {'l': (track(*lie((0, WR['l']), (8, WR['l']), (14, (134, 130, -90)), (20, (138, 190, -70)), (27, (136, 196, -60)), (35, (136, 66, -100)), (40, (142, 64, -106)), (47, (170, 58, -96)), (54, (176, 54, -98)))), track(*lie((0, 1), (8, 1), (14, .2), (28, .2), (36, 1))), track(*lie((0, (0, 0, 0)), (39, (0, 0, 0)), (47, (6, -12, 0)), (53, (8, -16, 0)))), track(*lie((0, ELBOW), (8, ELBOW), (20, (.8, -.3, .6)), (35, ELBOW), (42, FLATL)))),
      'r': (track(*lie((0, WR['r']), (6, WR['r']), (12, (-132, 130, -90)), (18, (-138, 200, -76)), (25, (-138, 210, -60)), (35, (-136, 66, -108)), (44, (-132, 64, -112)), (52, (-124, 50, -128)), (58, RIGHT))), track(*lie((0, 1), (6, 1), (12, .2), (27, .2), (35, 1))), track(*lie((0, (0, 0, 0)), (44, (0, 0, 0)), (52, (0, 8, 0)), (58, (0, 16, 0)))), track(*lie((0, ELBOW), (6, ELBOW), (18, (.8, -.3, .6)), (35, ELBOW), (52, FLATR))))}
DF = {c: (track(*lie((0, SOLE[c]), (38 + d, SOLE[c]), (42 + d, (62 * k, 5, 74)), (46 + d, (84 * k, 0, 70)))), Z, track(*lie((0, 0), (38 + d, 0), (46 + d, 22)))) for c, k, d in (('l', 1, 0), ('r', -1, 4))}
def death(t):
    k = lambda *q: float(track((0, 0), *q)(t)[0]); K = lambda *q: float(track(*q)(t)[0])
    p = posed(t, 'death', DB, DH, DF, knee=track(*lie((0, KNEE), (36, KNEE), (44, (1, .35, -.45)))), open_=K((44, 0), (58, 1)), shrug=track(*lie((0, (0, 0, 0)), (44, (0, 0, 0)), (52, (-10, -20, -12)), (58, (-16, -40, -24)))))
    go = {j: (K((118 + d, 0), (126 + d, 17)), 5 * max(0, S(math.pi * (t - 118 - d) / 8)) if 118 + d < t < 126 + d else 0) for j, d in (('sheep_foreleg_r', 0), ('sheep_hindleg_l', 5), ('sheep_foreleg_l', 10), ('sheep_hindleg_r', 15))}
    f = sum(v[0] for v in go.values()) / 4; x0 = 8 - math.sin(a) * f; z0 = -7 - math.cos(a) * f; up = ground(x0, z0) - ground(8, -7)
    p = sheep(p, hop=k((46, 0), (50, 34), (53, 38), (59, -3), (61, 2), (63, -4), (DL, -4)) + up, level=K((0, .4), (44, .4), (56, .3), (DL, .3)), slide=f, stand=K((0, 0), (28, 0), (35, 1), (45, 1), (48, 0), (55, 0), (59, 1), (DL, 1)), steps=go,
        graze=k((8, .9), (30, 1.2), (62, .8), (74, 1.15), (134, .9), (146, 0), (DL, 0)) + (.12 * max(0, S(T * t / 22)) if t > 148 else 0), look=k((62, 0), (72, 0), (78, 55), (90, 55), (100, -55), (110, -50), (118, 0), (DL, 0)),
        legs=(k((8, 6), (18, 26), (34, 0), (46, 0), (51, 50), (59, 0), (DL, 0)), k((8, 0), (18, 10), (34, 0), (46, 0), (51, 46), (59, 0), (DL, 0))), chew=S(T * t / 9) if t > 62 else 0)
    p = done(p, hip=K((0, .5), (40, .5), (50, .8), (DL, .8))); p['body.fade'] = k((DL - 28, 0), (DL - 4, 1), (DL, 1)); return p
DT = [0, 3, 6, 9, 12, 15, 18, 22, 26, 29, 32, 35, 38, 41, 44, 47, 50, 53, 56, 59, 62, 65, 69, 74, 79, 85, 91, 97, 103, 109, 115, 119, 122, 125, 128, 131, 134, 137, 141, 146, 152, 158, 164, 170, 176, 182, 188, 194, 200]
R.fade('body', [s.glows['body']])
R.clip('death', DL, {t: death(t) for t in DT}, priority=10, loop_frames=1, **cut_(DT))
R.write(os.path.join(HERE, 'clips')); print('worst reach', {k: round(float(v), 3) for k, v in WORST.items()}, FAR)
