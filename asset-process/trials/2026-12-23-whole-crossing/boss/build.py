"""The Old Crossing: a stone troll who has been the river bridge for years. One welded skin; the road's slabs lie sunk in his back, tusks and eyes are his own.
Author space (x, up, back), head toward -back. `osrs.py build boss`; LOW=1 makes the form worn below half health: the road is off, and what it pressed flat stands up."""
import math, os, sys, pathlib, random
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from osrskit.sculpt import Skin
from parts import *
from rig_crossing import rig, LEGS, BACK

LOW = bool(os.environ.get('LOW'))
s = Skin(); s.glow('body', 0)
R_ = rig()
T = 364          # the height of the road's bed

# ---------------------------------------------------------------- trunk. (back, label, half width, keel, kerb left out, kerb height, wear of the road, height of the widest place)
#   wide at the shoulders, a waist, wide at the hips; the underside is the arch
ROWS = [(-304, 'chest', 104, 252, 0, 2, 300), (-272, 'chest', 142, 226, 14, 4, 305), (-226, 'chest', 170, 208, 24, 6, 300), (-160, 'chest', 166, 212, 12, 8, 300), (-104, 'chestm', 138, 238, 22, 10, 306), (-52, 'mid', 130, 256, 16, 13, 310),
        (8, 'mid', 128, 266, 26, 14, 312), (62, 'midl', 130, 264, 20, 13, 312), (112, 'loin', 138, 252, 8, 10, 308), (150, 'loin', 152, 240, 22, 8, 302), (206, 'pelvis', 164, 226, 26, 6, 296), (256, 'pelvis', 150, 232, 16, 4, 290), (298, 'pelvis', 102, 262, 4, 2, 296)]
RIGHT = {1: -4, 2: -14, 3: 10, 4: -16, 5: 8, 6: -18, 7: 4, 8: 14, 9: -14, 10: -6, 11: 8}                     # his right kerb is worn otherwise than the left
for n in ('chestm', 'midl'): pass


# below half the road is gone from end to end, and the back it kept flat stands up: high over the shoulders, a dip, lower over the hips; how wide it is and how high
BED = {-304: 60, -272: 92, -226: 108, -160: 100, -104: 104, -52: 96, 8: 94, 62: 96, 112: 100, 150: 104, 206: 104, 256: 88, 298: 50}
HUMP = {-304: 6, -272: 52, -226: 104, -160: 138, -104: 104, -52: 104, 8: 58, 62: 74, 112: 44, 150: 66, 206: 42, 256: 34, 298: 0}; hump = lambda z: float(np.interp(z, list(HUMP), list(HUMP.values())))
bed = lambda z: float(np.interp(z, list(BED), list(BED.values())))


def sec(z, label, rx, low, kerb, wear, wide):
    lab = {'chestm': 'chest', 'midl': 'loin'}.get(label, label); s.part('body', lab)
    kerb = kerb * .32 - 2; half = [(0, T - wear, z), (58, T - wear * .8, z), (104, T - 3, z), (122, T - 4 + kerb, z), (min(rx - 4, 146), T - 20 + kerb, z), (rx, wide, z), (rx * .9, low + 34, z), (rx * .5, low + 4, z), (0, low, z)]
    if LOW:
        h = hump(z); b = bed(z); half[:5] = [(0, T + h, z), (b * .42, T + h * .5, z), (b, T - 6 + h * .08, z), (122, T - 14, z), (min(rx - 4, 146), T - 28, z)]
    return s.cut(half, label=lab)


S = [sec(*r) for r in ROWS]
for i, d in RIGHT.items():
    n = len(S[i]); s.move([S[i][n - 3], S[i][n - 4]], up=d * .3)
road = lambda i: [EARTH if i % 3 else EARTH2, EARTH, LIT, LIT, HIDE, SIDE, DEEP, UNDER]
FORE, HIND = range(1, 4), range(8, 11)
for i, (A, B) in enumerate(zip(S, S[1:])):
    c = road(i)
    if LOW: c = [BACK1, BACK2, BACK3, HIDE, HIDE, SIDE, DEEP, UNDER]          # his own stone, dark because it has not seen the sun; nothing else on him changes
    elif i in (0, len(S) - 2): c = [HIDE, HIDE, HIDE, LIT, HIDE, SIDE, DEEP, UNDER]          # a sill of his own stone at either end of the road
    s.between(A, B, c, skip=(4, 5) if i in FORE else (4, 5) if i in HIND else ())
s.fan(S[-1], (0, 312, 318), lambda k: [HIDE, HIDE, HIDE, LIT, HIDE, SIDE, DEEP, DEEP][min(k, 15 - k) % 8])


def tones(crest, side, under, n): return lambda k: crest if min(k, n - k) == 0 else side if min(k, n - k) < n / 2 - .3 else under


# ---------------------------------------------------------------- the arms he stands on: a heavy shoulder, a forearm like a pier, a broad flat hand; dark and green below the water line
for q, n in ((1, 'L'), (-1, 'R')):
    s.part('arm', f'F{n}0'); o = s.opening(q, S[1:5], 4, 2)
    # rings only where the form changes, set half a turn against each other, so that the edges run like muscle and not like hoops
    P = [((q * 156, 306, -204), 56, 74), ((q * 200, 262, -208), 58, 72), ((q * 222, 204, -160), 35, 41), ((q * 231, 174, -148), 38, 42), ((q * 229, 130, -184), 54, 63), ((q * 208, 52, -234), 29, 34)]
    g = [tones(LIT, HIDE, SIDE, 7), tones(LIT, HIDE, SIDE, 7), tones(HIDE, SIDE, DEEP, 7), tones(HIDE, SIDE, DEEP, 7), tones(LIT, HIDE, DEEP, 7), tones(LIT, HIDE, DEEP, 7)]
    R = s.limb(P, lambda i, k: g[min(i, 5)](k), ridge=(q, .15, -.45), sides=7, stagger=True, labels=[f'F{n}x', f'F{n}0', f'F{n}0', f'F{n}1', f'F{n}1', f'F{n}1'], start=o, end=None, crest=.2, hollow=.1)
    s.limb([((q * 206, 38, -242), 36, 40), ((q * 208, 19, -256), 62, 50), ((q * 208, 1, -260), 66, 56)], lambda i, k: [HIDE, SIDE, DEEP][min(i, 2)], ridge=(0, 0, -1), sides=[7, 7, 7], stagger=False, labels=[f'F{n}2'] * 3, start=R[-1], crest=.06, hollow=.02)
    s.part('finger', f'F{n}2')
    for dx, L, w, a in ((-45, 58, 17, -20), (-15, 76, 19, -5), (17, 72, 19, 6), (47, 54, 16, 20)):          # four thick fingers spread on the ground, unequal
        t = math.radians(a) * 1; d = np.array((math.sin(t) * 1, 0, -math.cos(t))); p = np.array((q * 208 + q * dx, 17, -292 + abs(dx) * .35)); a_ = s.ring(tuple(p), w, 15, 5, axis=tuple(d * (q if False else 1)), turn=90)
        b_ = s.ring(tuple(p + d * L * .55 + (0, 3, 0)), w * .95, 15, 5, axis=tuple(d + (0, -.35, 0)), turn=90); s.tube([a_, b_], [WET2 if abs(dx) > 30 else WET], close=None); s.fan(b_, tuple(p + d * L + (0, -13, 0)), [WET2, NAIL, NAIL, WET2, WETD]); s.cap(a_, WET2)
    s.part('finger', f'F{n}2'); p = np.array((q * 150, 18, -246)); d = np.array((-q * .8, 0, -.6)); a_ = s.ring(tuple(p), 17, 15, 5, axis=tuple(d), turn=90); s.fan(a_, tuple(p + d * 46 + (0, -14, 0)), [WET2, WET, WET2, WETD, WETD]); s.cap(a_, WET2)

# ---------------------------------------------------------------- the legs: short, bent, great thighs; flat feet with three toes
for q, n in ((1, 'L'), (-1, 'R')):
    s.part('leg', f'H{n}0'); o = s.opening(q, S[8:12], 4, 2)
    P = [((q * 138, 290, 206), 54, 80), ((q * 178, 232, 166), 64, 78), ((q * 194, 180, 108), 41, 47), ((q * 194, 152, 106), 43, 47), ((q * 188, 112, 160), 44, 54), ((q * 173, 52, 226), 27, 30)]
    g = [tones(HIDE, HIDE, SIDE, 7), tones(LIT, HIDE, SIDE, 7), tones(HIDE, SIDE, DEEP, 7), tones(LIT, SIDE, DEEP, 7), tones(HIDE, SIDE, DEEP, 7), tones(HIDE, SIDE, DEEP, 7)]
    R = s.limb(P, lambda i, k: g[min(i, 5)](k), ridge=(q * .7, .1, -1), sides=7, stagger=True, labels=[f'H{n}x', f'H{n}0', f'H{n}0', f'H{n}1', f'H{n}1', f'H{n}1'], start=o, end=None, crest=.2, hollow=.1)
    # the foot: a heel under the shin, and a broad flat front with three great toes that starts inside it
    s.limb([((q * 174, 24, 214), 33, 38), ((q * 174, 1, 212), 36, 42)], lambda i, k: [HIDE if k in (0, 1, 6) else SIDE, DEEP][min(i, 1)], ridge=(0, 0, -1), sides=[7, 7], stagger=False, labels=[f'H{n}2'] * 2, start=R[-1], crest=.04, hollow=.02)
    s.part('foot', f'H{n}2'); F_ = []
    for z, y, w, up_, lo in ((206, 24, 31, 20, 23), (168, 26, 46, 15, 25), (128, 17, 58, 13, 16)): F_.append([s.v(q * 175 + q * x * w, y + (up_ if u > 0 else -lo) * abs(u), z + (4 if u > 0 else 0), new=True) for x, u in ((-1, -.9), (-1, .25), (-.45, 1), (.5, .95), (1, .15), (1, -.9))])
    s.between(F_[0], F_[1], lambda k: [SIDE, HIDE, LIT, HIDE, SIDE, DEEP][k], both=False); s.between(F_[1], F_[2], lambda k: [SIDE, HIDE, LIT, HIDE, SIDE, DEEP][k], both=False); s.cap(F_[2], SIDE); s.cap(F_[0][::-1], SIDE)
    s.part('toe', f'H{n}2')
    for dx, L, w, out_ in ((-42, 70, 24, -.12), (2, 88, 26, 0), (46, 74, 24, .5)):
        p = np.array((q * 175 + q * dx, 21, 140 + abs(dx) * .5)); d = np.array((q * out_, -.04, -1.)); d /= np.linalg.norm(d); a_ = s.ring(tuple(p), w * .92, 19, 5, axis=tuple(d), turn=90); b_ = s.ring(tuple(p + d * L * .58 + (0, 1, 0)), w * 1.04, 19, 5, axis=tuple(d), turn=90)
        s.tube([a_, b_], [WET], close=None); s.fan(b_, tuple(p + d * L + (0, -16, 0)), [NAIL, NAIL, NAIL, WET2, WETD]); s.cap(a_[::-1], WET2)

# ---------------------------------------------------------------- neck and head: a troll's: flat crown, a step for a brow, a blunt muzzle, an underjaw that juts past it


def hd(z, rows, label='head'):
    """a section of the head: (half width, up, how far behind z) from the crown to the palate"""
    s.part('head', label); return s.cut([(x, u, z + (d[0] if d else 0)) for x, u, *d in rows], label=label)


# a troll's: a crown as flat as a lintel, one heavy brow out over the eyes, broad cheeks, a short blunt muzzle
N = [hd(-318, [(0, 344), (42, 342), (72, 326), (82, 300), (82, 272), (66, 242), (34, 228), (0, 226)], 'neck'),
     hd(-342, [(0, 370), (48, 368), (80, 350), (92, 316), (90, 278), (70, 242), (36, 230), (0, 228)]),
     hd(-380, [(0, 391), (58, 389), (93, 371), (100, 336), (108, 298), (90, 260), (48, 248), (0, 246)]),
     hd(-430, [(0, 382, 4), (52, 385), (96, 366, 6), (102, 347, 10), (109, 304, 14), (93, 264, 8), (50, 257), (0, 255)]),
     hd(-420, [(0, 350, 4), (30, 345, 12), (72, 338, 14), (90, 326, 10), (106, 300, -6), (91, 263, -8), (50, 258, -8), (0, 256, -8)]),
     hd(-450, [(0, 341), (20, 338), (46, 322), (68, 308), (82, 291), (77, 268), (46, 262), (0, 260)]),
     hd(-490, [(0, 333), (27, 330), (50, 316), (61, 302), (67, 288), (62, 271), (40, 266), (0, 264)]),
     hd(-507, [(0, 318), (25, 316), (43, 304), (51, 294), (53, 284), (47, 275), (30, 271), (0, 270)])]
s.part('neck', 'neck'); s.bridge(S[0], N[0], [SIDE, SIDE, HIDE, SIDE])
HC = [[HIDE, HIDE, HIDE, SIDE, SIDE, DEEP, DEEP], [HIDE, HIDE, HIDE, HIDE, SIDE, DEEP, DEEP], [LIT, LIT, LIT, HIDE, HIDE, SIDE, MAW], [DEEP, DEEP, DEEP, HIDE, HIDE, SIDE, MAW], [HIDE, DEEP, DEEP, HIDE, HIDE, SIDE, MAW], [LIT, LIT, HIDE, HIDE, HIDE, SIDE, MAW], [LIT, LIT, HIDE, HIDE, HIDE, LIP, MAW]]
s.part('head', 'head')
for i, (a, b) in enumerate(zip(N, N[1:])): s.between(a, b, HC[i])
s.fan(N[-1], (0, 296, -513), lambda k: HIDE if min(k, 13 - k) < 4 else LIP if min(k, 13 - k) > 5 else SIDE)
s.part('eye', 'head')
for q in (1, -1):          # small, round, old, far back under the brow
    e = np.array((q * 53, 337, -424)); f = (q * .34, .42, -.84)
    s.decal([tuple(e + (q * x, y, z)) for x, y, z in ((-19, 5, 3), (4, 11, 9), (24, 3, 12), (12, -9, 0), (-10, -8, -2))], PIT, f, lift=3)
    s.decal([tuple(e + (q * x, y, z)) for x, y, z in ((-5, 2, 1), (3, 5, 4), (9, 0, 4), (4, -5, 0), (-3, -4, 0))], EYE, f, lift=5)
    s.part('nostril', 'head'); s.decal([(q * 9, 309, -510), (q * 21, 314, -508), (q * 31, 306, -507), (q * 20, 300, -511)], PIT, (q * .2, .2, -1), lift=3); s.part('eye', 'head')
for q, n, up, out in ((1, 'L', 132, 104), (-1, 'R', 92, 92)):          # the ears; the right one has lost its tip
    s.part('ear', f'ear{n}'); b = s.ring((q * 90, 338, -356), 36, 15, 6, axis=(q * .75, .65, .05), across=(0, .1, 1)); m = s.ring((q * (90 + out * .5), 338 + up * .42, -352), 42, 9, 6, axis=(q * .6, .8, .1), across=(0, .15, 1))
    col = lambda k, q=q: [EARIN, EARIN, SIDE, HIDE, HIDE, SIDE][k if q < 0 else (k + 3) % 6]
    s.between(b, m, col, both=False); s.fan(m, (q * (90 + out), 338 + up, -330), col) if q > 0 else (s.fan(m, (q * (90 + out), 338 + up, -346), col)); s.cap(b, SIDE)

# the underjaw, a piece of its own: wider than the muzzle and out past it
s.part('jaw', 'jaw')


def jw(z, rows): return s.cut([(x, u, z) for x, u in rows], label='jaw')


#    inside, inner lip, outer lip, the thick of the jaw, its under edge, middle
J = [jw(-342, [(0, 254), (52, 257), (80, 260), (90, 238), (70, 206), (0, 200)]), jw(-412, [(0, 254), (70, 262), (101, 268), (110, 236), (82, 192), (0, 186)]), jw(-474, [(0, 256), (56, 268), (90, 275), (101, 242), (76, 194), (0, 188)]), jw(-512, [(0, 260), (36, 273), (64, 278), (73, 248), (54, 208), (0, 202)])]
for i, (a, b) in enumerate(zip(J, J[1:])): s.between(a, b, [MAW, LIP, HIDE, SIDE, DEEP] if i else [MAW, SIDE, SIDE, SIDE, DEEP])
s.fan(J[-1], (0, 244, -525), lambda k: [LIP, LIP, HIDE, HIDE, SIDE][min(k, 9 - k)]); s.fan(J[0][::-1], (0, 230, -328), DEEP)
s.part('teeth', 'jaw')
for x, z, hh, r, lean in ((71, -490, 78, 17, 7), (-70, -487, 58, 17, -8), (31, -514, 20, 9, 1), (-19, -516, 26, 10, -1)):
    b = s.ring((x, 264, z), r, r * .9, 5, axis=(lean * .02, 1, -.1)); c = s.ring((x + lean * .4, 264 + hh * .52, z - 7), r * .8, r * .72, 5, axis=(lean * .02, 1, .05)); s.between(b, c, TUSK2, both=False); s.fan(c, (x + lean, 264 + hh, z + 1), lambda k: TUSK if k % 3 else TUSK2); s.fan(b[::-1], (x, 248, z), TUSK2)
s.graft('finger', 'ear')

# ---------------------------------------------------------------- the road: old slabs sunk in his back, no two alike; turf where its edge has gone
rnd = random.Random(21)


def label_at(z): return 'chest' if z < -80 else 'mid' if z < 34 else 'loin' if z < 130 else 'pelvis'


LOOSE = {'chest': 'rA', 'mid': 'rB', 'loin': 'rC', 'pelvis': 'rD'}


def slab(x0, x1, z0, z1, col, up=0., chip=0, loose=False):
    z = (z0 + z1) / 2; s.part('slab', LOOSE[label_at(z)] if loose else label_at(z)); j = lambda a=5: rnd.uniform(-a, a); wear = lambda x, z_: T - np.interp(z_, [r[0] for r in ROWS], [r[5] for r in ROWS]) * max(0, 1 - (abs(x) / 112) ** 2)
    o = [(x0 + j(), z0 + j()), ((x0 + x1) / 2 + j(16), z0 + j(3)), (x1 + j(), z0 + j()), (x1 + j(), z1 + j()), ((x0 + x1) / 2 + j(16), z1 + j(3)), (x0 + j(), z1 + j())]
    if chip: a, b = o[chip % 6]; cx, cz = (x0 + x1) / 2, z; o[chip % 6] = (a + (cx - a) * .4, b + (cz - b) * .4)
    cx, cz = np.mean([a for a, _ in o]), np.mean([b for _, b in o]); tilt = (j(.02), j(.02)); bow = lambda x: -.42 * max(0, abs(x) - 104) ** 1.12; top = lambda x, zz: wear(x, zz) + 7 + up + bow(x) + (x - cx) * tilt[0] + (zz - cz) * tilt[1]
    base = [s.v(x, wear(x, zz) - 7 + bow(x), zz, new=True) for x, zz in o]; edge = [s.v(cx + (x - cx) * .97, top(x, zz), cz + (zz - cz) * .97, new=True) for x, zz in o]
    s.between(base, edge, SLABD, both=False); s.cap(edge, col)


COURSES = [(-296, -216, (-116, 14, 104), 1), (-208, -120, (-128, -30, 138), 0), (-112, -32, (-124, 40, 122), 3), (-24, 60, (-118, -46, 126), 0), (68, 132, (-130, 20, 118), 5), (140, 214, (-122, -22, 134), 2), (222, 294, (-112, 34, 106), 0)]
keep = set() if LOW else None
k = 0
for i, (z0, z1, X, chip) in enumerate(COURSES):
    for m, (a, b) in enumerate(zip(X, X[1:])):
        k += 1
        if (i, m) in ((2, 1),) or keep is not None and (i, m) not in keep: continue          # one has gone long ago: earth lies there
        slab(a + 4, b - 4, z0, z1, (SLAB, SLAB2, SLAB3)[(k * 7 + i * 2) % 3], up=rnd.uniform(-2, 3), chip=chip if m == 0 else 0, loose=(k * 5 + i) % 3 == 0)
# (until 23 December raw pink hide welled up in the middle of the road: a patch of another material, which no second form of the game's has)
for q in ():                                                        # no grass: tufts at the edge were named by five judges of eight and nobody missed them. It was: grass where the kerb is broken: up and out as it grows at a road's edge, in a few tufts
    for z, L in (((-128, 44), (112, 52)) if q > 0 else ((-60, 56),)):
        for d, l, o in ((-20, .55, 14), (-9, 1, 6), (1, .8, 20), (12, 1.05, 2), (23, .6, 16)):
            i = min(range(len(ROWS)), key=lambda i: abs(ROWS[i][0] - z)); w = 140; s.part('turf', label_at(z + d)); y = T - 8
            s.lock((q * (w - 26), y, z + d), (q * (w - 22 + o), y + L * l, z + d * 1.7), 11, (q * .5, .3, -.8), TURF if o < 10 else TURF2, thick=4)

s.halve(66, .42, spare=('slab', 'turf', 'eye', 'nostril', 'teeth', 'jaw', 'head', 'ear', 'neck', 'finger', 'toe', 'foot', 'spine'))
def laid(at, look, w, h, turn, col, thick=8, rim=SLABD):
    """one worn stone lying in his hide: its corners are let down onto the skin along `look`, its edge sinks in; it goes with the joint it lies on"""
    P_ = np.array(s.P, float); I = [i for i, p in enumerate(s.part_of) if p in ('body', 'arm', 'leg')]; F3 = np.array([s.F[i] for i in I]); A, B, C = P_[F3[:, 0]], P_[F3[:, 1]], P_[F3[:, 2]]; n = np.array(look, float); n /= np.linalg.norm(n)
    u = np.cross(n, (0, 0, 1.)); u = u / np.linalg.norm(u) if np.linalg.norm(u) > .2 else np.array((1., 0, 0)); v = np.cross(n, u); t = math.radians(turn); u, v = u * math.cos(t) + v * math.sin(t), v * math.cos(t) - u * math.sin(t); O = np.array(at, float) + n * 160; e1, e2 = B - A, C - A; hh = np.cross(-n, e2); det = (e1 * hh).sum(1)
    def down(x):
        o = O + u * x[0] + v * x[1]; q = o - A; ok = abs(det) > 1e-6; inv = 1 / np.where(ok, det, 1); a = (q * hh).sum(1) * inv; r = np.cross(q, e1); b = (r @ -n) * inv; d = (e2 * r).sum(1) * inv; hit = np.flatnonzero(ok & (a > -.01) & (b > -.01) & (a + b < 1.01) & (d > 0)); 
        if not len(hit): return None, None
        k = hit[np.argmin(d[hit])]; return o - n * d[k], F3[k]
    c0, f0 = down((0, 0))
    if c0 is None: return
    j = lambda a: rnd.uniform(-a, a); X = [(-w + j(5), -h + j(5)), (j(9), -h + j(4)), (w + j(5), -h + j(5)), (w + j(5), h + j(5)), (j(9), h + j(4)), (-w + j(5), h + j(5))]; pts = [down(x)[0] for x in X]
    if any(p is None for p in pts): return
    s.part('slab', s.L[f0[0]]); base = [s.v(*(p - n * 7), new=True) for p in pts]; mid_ = np.mean(pts, 0); edge = [s.v(*(mid_ + (p - mid_) * .95 + n * thick), new=True) for p in pts]; s.between(base, edge, rim, both=False); top_ = s.v(*(c0 + n * (thick + 1)), new=True)
    for k in range(6): s.tri(edge[k], edge[(k + 1) % 6], top_, col)


if True:
    for q in (1, -1):
        for n_, (at, look, w, h, turn, c) in enumerate((((q * 182, 318, -206), (q * .72, .69, 0), 34, 38, 6, SLAB2), ((q * 176, 316, -132), (q * .6, .8, .1), 24, 30, -8, SLAB), ((q * 206, 268, -214), (q * .95, .3, -.1), 32, 30, 10, SLAB3), ((q * 212, 266, -152), (q * .9, .25, .35), 21, 24, -12, SLAB2),
                                        ((q * 172, 312, 214), (q * .7, .7, .1), 34, 40, -5, SLAB), ((q * 172, 312, 138), (q * .66, .74, -.1), 23, 28, 9, SLAB3), ((q * 198, 250, 176), (q * .97, .2, 0), 32, 33, -10, SLAB2), ((q * 190, 240, 238), (q * .8, .1, .6), 22, 26, 12, SLAB),
                                        ((q * 262, 142, -186), (q * .95, .12, -.25), 24, 29, 8, SLAB3), ((q * 210, 176, 74), (q * .45, .2, -.87), 24, 22, -6, SLAB2))):
            if q < 0 and at[1] in (266, 312) and at[2] > 0 and w < 24 or q < 0 and at[1] == 266: continue          # not a pair of anything: two of them have come off on his right
            laid(at, look, w, h, turn + (0 if q > 0 else 7), c)
if LOW:          # four of the road's stones have stayed at the foot of his back, over shoulders and hips, let in as the others are into his limbs
    for at, look, w, h, turn, c in (((104, 366, -186), (.8, .6, 0), 33, 38, 8, SLAB2), ((-100, 370, -118), (-.78, .62, .1), 36, 32, -12, SLAB), ((-108, 360, 172), (-.7, .7, 0), 34, 38, 10, SLAB2), ((104, 362, 122), (.72, .7, 0), 27, 31, -14, SLAB3)): laid(at, look, w, h, turn, c)
# the lump of bank he tears up and throws: unseen until he has it in his hand
s.glow('rock', 250); s.part('rock', 'rock'); C_ = np.array((-208., -14., -262.)); rr = random.Random(4)
rows = [[s.v(*(C_ + (math.cos(a) * r_ * rr.uniform(.82, 1.14), y_, math.sin(a) * r_ * rr.uniform(.82, 1.14))), new=True) for a in np.arange(7) * math.tau / 7] for y_, r_ in ((-44, 36), (-10, 64), (26, 58))]
for (a, b), c in zip(zip(rows, rows[1:]), (lambda k: EARTH if k % 3 else EARTH2, lambda k: SIDE if k % 3 else DEEP)): s.between(a, b, c, both=False)
s.fan(rows[-1], tuple(C_ + (6, 52, -4)), lambda k: HIDE if k % 2 else SIDE); s.fan(rows[0][::-1], tuple(C_ + (0, -58, 6)), EARTH2); s.glow('body', 0)
# river stone is one stone, but not one colour: warm where the road's dust has lain, grey on the flanks, green-grey toward the water; the tones by plane stay as they are
from osrskit.colour import split, hsl as _h
def weather(c, n, col):
    hh, ss, ll = (int(v) for v in split(col))
    if col not in (LIT, HIDE, SIDE, DEEP, UNDER, MUZ): return None
    y = c[1]; under = n[1] < -.35
    if y < 118 and abs(c[0]) > 118 and c[2] > -330:          # hands and feet have stood in the river for years; the line is as ragged as the skin is cut
        tone = 5 if col == LIT else 2 if col == HIDE else -2 if col == SIDE else -6
        return _h(13, 2, 27 + tone) if y < 52 else _h(12, 1, 32 + tone) if y < 88 else _h(11, 1, 37 + tone)
    if c[2] < -300: return _h(8 if ll > 44 else 9, 1, ll - 2)          # neck and head
    if under: return _h(13, 1, max(20, ll - 5))
    if y > 268: return _h(8, 1, ll + 1)
    if y > 200: return _h(9, 1, ll - 2)
    if y > 150: return _h(11, 1, ll - 3)
    return _h(13, 1, ll - 6)
s.paint(('body', 'arm', 'leg', 'foot', 'neck', 'head', 'jaw', 'ear'), weather)
s.glow(None)
R_.pins(s); m = s.finish(R_.numbers()); name = os.environ.get('OUT') or ('low/model_low.bin' if LOW else 'model.bin')
pathlib.Path('low').mkdir(exist_ok=True); m.save(name); print(name, len(s.F), 'faces')
if not LOW and os.path.exists('clips.py') and not os.environ.get('NOCLIPS'):
    import clips; clips.animate(R_, s)
    # the same body as he lies asleep, for the crossing in the lair (lair/build.py cuts it into tiles)
    p = clips.animate.asleep(); num = R_.numbers(); of = {}
    for lab, k in num.items():
        j_ = next((j for j, d in R_.J.items() if lab in d['own']), None)
        if j_: of.setdefault(int(k), j_)
    V, L = m.V, m.L; A = np.stack((V[:, 0], -V[:, 1], V[:, 2]), 1); W = A.copy()
    for k in set(L.tolist()):
        if k in of: M, x = R_.frame(p, of[k]); i = L == k; W[i] = A[i] @ M.T + x
    np.savez('asleep.npz', part=np.array(['head' if s_.split('.')[0] in ('neck', 'head', 'jaw', 'earL', 'earR', 'rock') else 'body' for s_ in [of.get(int(k), '') for k in L[m.F[:, 0]]]]), P=W, F=m.F, C=m.C, alpha=np.array(m.d['alpha'] or [0] * len(m.F)), pri=np.array(m.d['priorities'] or [0] * len(m.F)))
