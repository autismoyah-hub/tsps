"""The hole in the sea. Every piece is drawn in the lair's own space (world.py) and written to pieces/; this also writes ensemble.json. Run: python build.py"""
import sys, json, math, random
import numpy as np
from world import *
from palette import *
import land as G
rows = []
def put(p, name, title, **k): rows.extend(p.emit(f'pieces/{name}', title, **k))
hash01 = lambda n: (math.sin(n * 127.1 + 11.7) * 43758.5453) % 1

# ================================================================ the sea's edge
SEALIT = dict(ambient=45, contrast=60)
NONE = -1                                                                             # a face nobody can see: kept for the closed solid, never drawn
def noise(t): return .16 * math.sin(math.radians(4 * t + 20)) + .10 * math.sin(math.radians(12 * t)) + .05 * math.sin(math.radians(28 * t + 50))
def crest(t): return 16 * math.sin(math.radians(8 * t + 70)) + 12 * math.sin(math.radians(20 * t))
def section(px, pz, nx, nz, w=0., c=0., g=0., f=1., hi=1., deep=9., n=0):
    """The wave that never falls: the outline of the wall over a point of its foot. nx, nz: outward. w: pushed out, c: crest up, g: ground, f: depth,
    hi: crest above the sea. n: number of the column: every second one stands high, so that the borders of the paints run up and down in tongues."""
    top = G.SEA; H = top + (26 + c) * hi; z = 1 if n % 2 else -1; j = lambda k, a, b: z * a + (a + b) * (2 * hash01(n * 7.3 + k) - 1)
    q = [(-.42 + .16 * hash01(n + .3), 0), (-.2 + j(1, 0, .06), 28 + j(2, 0, 8)), (.04, 44 + j(3, 3, 14)), (.14, 50 + (H - 50) * .33 + j(4, 12, 34)), (.13, 50 + (H - 50) * .64 + j(5, 9, 30)), (0, H - 40 + j(6, 5, 12)), (-.17, H - 9 + j(8, 0, 6)), (.05, H + 14 * hi), (.7 + j(9, .04, .2), top + 24 * hi), (2.1 + j(10, .05, .5), top + 16), (3.9, top - 10), (3.9, -30), (.6, -30)]
    q = [(d, u) if d <= deep else (deep + .02 * i, top + 4 if u > 0 else u) for i, (d, u) in enumerate(q)]
    return [((px + nx * (w + d * f)) * T, g + u if i < 3 else max(u, g + 4 * i) if i < 11 else u, (pz + nz * (w + d * f)) * T) for i, (d, u) in enumerate(q)]
def wall(p, L, seed):
    p.part('sea'); BAND = [FOAM3, FOAM2, SEA[0], SEA[1], SEA[2], SEA[3], FOAM, FOAM2, SEA[3], SEA[1], SEA[0], NONE, NONE]
    def col(b, k):
        n = hash01(seed(b) * 1.7 + k)
        if k == 1 and n > .5: return FOAM
        if k in (3, 4) and n > .8: return SEA[k - 1]
        if k == 5 and n > .75: return SEA[4]
        if k == 7 and n < .3: return SEA[4]
        return BAND[k]
    p.solid(L, col, bottom=NONE, top=NONE)
    for i, c in enumerate(p.C):
        if c == NONE: p.C[i] = 0; p.alpha[i] = 255
def ring(t): a = math.radians(t); return math.sin(a), math.cos(a)
for name, mid, rots in (('sea-a', 0, (0, 1, 3)), ('sea-b', 30, (0, 1, 2, 3)), ('sea-c', 60, (0, 1, 2, 3))):
    p = Big(); A = [mid - 15 + 2.5 * k for k in range(13)]; L = []
    for t in A: s, c = ring(t); L.append(section(12 * s, 12 * c, s, c, noise(t), crest(t), n=round(t % 90 / 2.5)))
    wall(p, L, lambda b, m=mid: round(((m - 15) % 90) / 2.5) + b); put(p, name, 'The standing sea', rots=rots, **SEALIT)
for sd, tag in ((1, 'e'), (-1, 'w')):
    s, c = ring(180 - 15); L = [section(sd * 12 * s, 12 * c, sd * s, c, noise(165 if sd > 0 else 195), crest(165 if sd > 0 else 195), n=30 if sd > 0 else 6)]
    for x, z, nx, nz, f in ((2.62, -11.86, .5, -.87, .97), (2.2, -12.35, .75, -.66, .93), (2.02, -13, 1, 0, .9)): L.append(section(sd * x, z, sd * nx, nz, 0, 6, G.ground(z), f, deep=1., n=round(z * 9) * 2 + 1 if z != -13 else 26))
    p = Big(); wall(p, L, lambda b, q=sd: 40 + b * 3 + q); put(p, f'mouth-{tag}', 'The mouth', **SEALIT)
    for m in range(3):
        Z = [-13 - 4 * m - k / 2 for k in range(9)]; p = Big()
        wall(p, [section(sd * 2, z, sd, 0, .08 * math.sin(z * 2.1 + sd) if z % 4 else 0, 10 * math.sin(z * 1.7 + sd), G.ground(z), .9 if z == -13 else 1 - .72 * min(1, max(0, -19 - z) / 6), max(.12, 1 - max(0, -17 - z) / 8), n=round(-2 * z)) for z in Z], lambda b, q=sd, m=m: 60 + 9 * m + b * 2 + q); put(p, f'pass-{tag}{m}', 'The parted sea', **SEALIT)

# ================================================================ the bed, combed into one spiral of four arms
R0, R1, TURN = 2.9, 9.3, 270.
def arm(q): return R0 + (R1 - R0) * q / TURN
PITCH = (R1 - R0) / 3                                                                 # tiles from one arm to the next
def bed(q):
    """The bed across one arm at sweep q: (r, up, colour of the strip that starts here), from the arm's shaded foot to the foot of the next."""
    f = max(.02, min(1, q / 50, max(0, TURN - q) / 70)); r = arm(q); w = (.15 + .15 * min(1, q / TURN)) * f; o = [(r - w, 1, SANDD if f > .3 else FLAT), (r - .1 * w, 1 + 8 * f, SANDL if f > .3 else FLAT), (r + .5 * w, 1 + 6 * f, SAND if f > .3 else FLAT), (r + 1.7 * w, 1, FLAT)]
    f0 = max(0, min(1, q / 45, (TURN - 10 - q) / 60)); a = r + 1.7 * w; z = arm(q + 90) - (.15 + .15 * min(1, (q + 90) / TURN)) * max(.02, min(1, (q + 90) / 50, max(0, TURN - q - 90) / 70))
    for i in range(3):                                                                # three small ripples in the lee, that come and go
        c = a + (z - a) * (.25 + .24 * i); g = max(0, math.sin(math.radians(q * 3 + 130 * i)) * .6 + .5 * math.sin(math.radians(q * 7.3 + 77 * i)) + .25) * f0; v = .02 + .1 * g
        o += [(c - v, 1, RIP[0] if g > .25 else FLAT), (c, 1 + 4 * min(1, g), RIP[1] if g > .25 else FLAT), (c + v, 1, WET if i == 2 and f0 > .5 else FLAT)]
    return o + [(z, 1, 0)]
def pool(q): return .36 * max(0, math.sin(math.radians((q - 60) * 180 / 200)) ** .6 * (.62 + .5 * math.sin(math.radians(q * 6.1 + 40)) + .25 * math.sin(math.radians(q * 13.7)))) if 60 < q < 260 else 0          # how wide the water lies in the lee of the arm
p = Big(); p.part('bed')
STEP = [5 * k for k in range(19)]
def field(rows):
    """rows: one list of (r, up, colour) for each angle of the quarter."""
    X = [p.pts([at(t - .35 * (t == 0), r, u) for r, u, _ in s]) for t, s in zip(STEP, rows)]                 # a sliver under the next quarter: no hair cracks
    for x, y, s in zip(X, X[1:], rows):
        for k in range(len(x) - 1): p.floor(x[k], y[k], y[k + 1], x[k + 1], s[k][2])
for j in range(3): field([bed(q + 90 * j) for q in STEP])
field([[(0, 1, SANDDD), (1.3, 1, WET), (2.3, 1, FLAT), (bed(q)[0][0], 1, 0)] for q in STEP])
field([[(bed(q + 270)[0][0], 1, FLAT), ((bed(q + 270)[0][0] + 10.6) / 2, 1, FLAT), (10.4 + .3 * math.sin(q * .28), 1, WET), (11.9, 1, 0)] for q in STEP])
p.part('pool')
for j in range(3):
    for q in STEP[:-1]:
        for d, e, c, u in ((-.02, 1, POOL, 3), (1, 1.22, POOLL, 3)):
            A = []
            for v in (q + 90 * j, q + 5 + 90 * j): w = pool(v); r = bed(v)[0][0]; A.append([at(v - 90 * j, r - w * e, u), at(v - 90 * j, r - w * max(d, 0) + (.03 if d < 0 else 0), u)])
            if pool(q + 90 * j) + pool(q + 5 + 90 * j) > .02: a_, b_ = p.pts(A[0]), p.pts(A[1]); p.floor(a_[0], b_[0], b_[1], a_[1], c)
put(p, 'spiral', 'Combed bed', rots=(0, 1, 2, 3), solid=False, box=(10, 10, 9, 9))

# ================================================================ the causeway
R = random.Random(7); z = -9.0
for m, end in enumerate((-12.9, -17, -21, -25.6)):
    p = Big(); p.part('slab')
    while z > end:
        d = R.uniform(.62, .95); n = R.choice((2, 3, 2)); W = 1.62; xs = [-W + R.uniform(-.12, .12)] + sorted(R.uniform(-.7, .7) if n == 2 else s * R.uniform(.35, .75) for s in ((0,) if n == 2 else (-1, 1))) + [W + R.uniform(-.12, .12)]
        for a, b in zip(xs, xs[1:]):
            k = R.random(); up = 6 + 5 * k; g0, g1 = G.ground(z - d), G.ground(z); n0 = len(p.P)
            if m == 0 and z > -10.4 and k > .72: continue                              # some of the first ones are gone under the sand
            p.board(((a + b) / 2 * T, -4, (z - d / 2) * T), ((b - a) * T - 9, 4 + up, d * T - 9), (STONED, STONE, STONED, STONEDD)[int(k * 4)], chamfer=3, top=(STONE, STONEL, STONE, STONED)[int(k * 4)], turn=R.uniform(-3, 3))
            for i in range(n0, len(p.P)): q = p.P[i]; p.P[i] = (q[0], round(q[1] + G.ground(q[2] / T)), q[2])
        z -= d
    put(p, f'causeway{m}', 'Causeway', solid=False)

# ================================================================ the light
p = Flow(); X, Z = 0, 12.2 * T; N = 12; LEAN = (30, -16)
def lathe(rows, col, x=X, z=Z, n=N, turn=None, **k): return p.solid([[(x + LEAN[0] * u / 300 + r * math.sin(math.tau * (i + .5) / n), u, z + LEAN[1] * u / 300 - r * math.cos(math.tau * (i + .5) / n)) for i in range(n)] for u, r in rows], col, **k)
p.part('plinth'); lathe([(0, 310), (24, 310), (30, 302)], [STONED, STONEL], top=STONE); lathe([(30, 262), (54, 260), (60, 252)], [STONED, STONEL], top=STONE)
p.part('tower'); lathe([(60, 214), (84, 200), (104, 192), (150, 174), (154, 173), (206, 154), (210, 153), (258, 138), (270, 150)], lambda b, k: (WEED if k % 3 else WEEDL, WEEDD if k % 4 else WEED, LIME if k % 2 else LIMED, LIMED, OXIDE if k % 2 else OXIDED, OXIDED, LIME if k % 2 else LIMEL, LIMED)[b])
p.part('gallery'); lathe([(266, 146), (276, 186), (290, 186), (294, 180)], [IROND, IRON, IRONL], top=IRON)
p.part('lamp'); lathe([(294, 104), (308, 104), (312, 112), (384, 112), (388, 100)], [IRON, IRONL, LAMP, IRONL], n=8)
for i in range(8): a = math.tau * (i + .5) / 8; p.beam((X + LEAN[0] + 114 * math.sin(a), 304, Z + LEAN[1] - 114 * math.cos(a)), (X + LEAN[0] * 1.27 + 114 * math.sin(a), 390, Z + LEAN[1] * 1.27 - 114 * math.cos(a)), 11, 11, IRON)
p.part('dome'); lathe([(384, 140), (396, 142), (424, 108), (446, 54), (454, 18), (484, 8)], [IRON, OXIDED, OXIDE, OXIDED, IRON], n=8)
p.part('gallery')
def lean(x, u, z): return X + LEAN[0] * u / 300 + x, u, Z + LEAN[1] * u / 300 + z
rail = [lean(178 * math.sin(math.tau * (i + .5) / 12), 330, -178 * math.cos(math.tau * (i + .5) / 12)) for i in range(12)]
for i, (a, b) in enumerate(zip(rail, rail[1:] + rail[:1])):
    if i in (3, 4): continue                                                          # torn away on the side the sea came from
    p.beam((a[0], 290, a[2]), a, 9, 9, IRON); p.beam(a, b, 8, 8, IRONL)
p.part('tower')                                                                       # a door with a stone frame, two windows, and weed hanging where it was longest under
for (x, u, w, hh, z, c) in ((0, 60, 74, 100, -206, STONEL), (0, 66, 48, 82, -212, OAKDD), (14, 176, 40, 44, -162, LIMEL), (14, 181, 24, 32, -167, SEA[0])): q = lean(x, u, z); p.board(q, (w, hh, 26), c, chamfer=3, lean=(LEAN[0] * hh / 300, hh * .28))
R = random.Random(5)
for i in range(11):
    a = math.tau * (i + R.uniform(-.3, .3)) / 11; hh = R.uniform(46, 112); r0, r1 = 192, 172 + hh * .22; q0, q1 = lean(r0 * math.sin(a), 282, -r0 * math.cos(a)), lean(r1 * math.sin(a), 282 - hh, -r1 * math.cos(a)); p.beam(q1, q0, 9, 22, (WEED, WEEDL, WEEDD)[i % 3], taper=1.5)
p.part('beam', 'beam'); o = np.array((X + LEAN[0] * 1.16, 348, Z + LEAN[1] * 1.16))
for sd in (1, -1):
    L = [[(o[0] + sd * s, o[1] - s * .12 + r * math.sin(math.tau * k / 6), o[2] + r * math.cos(math.tau * k / 6) * .8) for k in range(6)] for s, r in ((60, 24), (240, 40), (440, 58), (660, 78))]
    [(p.glow('beam', v), p.solid(L[b:b + 2], LAMPL, bottom=False, top=False)) for b, v in enumerate((168, 200, 232))]
g = Rig('light'); g.joint('still', None, (0, 0, 0), own=['plinth', 'tower', 'gallery', 'lamp', 'dome']); g.joint('beam', 'still', tuple(o)); g.sampled('idle', lambda t: {'beam': (0, 180 * t / 240, 0)}, 240, 4)
put(p, 'light', 'The drowned light', rig=g, box=(7, 20, 5, 4), ambient=25, contrast=15)

# ================================================================ what followed the light
class Local(Big):
    """Drawn in a frame of its own (x across, up, back = away from the middle of the hole), then leaned and set at angle t, r tiles out."""
    def set(self, t, r, pitch=0., roll=0., turn=0., up=0., start=0):
        P = np.array(self.P[start:], float); c = lambda d: (math.cos(math.radians(d)), math.sin(math.radians(d)))
        k, q = c(roll); P = np.c_[P[:, 0] * k - P[:, 1] * q, P[:, 0] * q + P[:, 1] * k, P[:, 2]]
        k, q = c(pitch); P = np.c_[P[:, 0], P[:, 1] * k - P[:, 2] * q, P[:, 1] * q + P[:, 2] * k]
        k, q = c(t + turn); x = P[:, 0] * k + P[:, 2] * q; z = -P[:, 0] * q + P[:, 2] * k; o = at(t, r)
        self.P[start:] = [(round(a + o[0]), round(b + up), round(g + o[2])) for a, b, g in zip(x, P[:, 1], z)]; return self
import numpy as np
p = Local(); p.part('hull')
ST = ((-400, 14, 262, 330), (-330, 62, 186, 312), (-210, 112, 104, 292), (-60, 146, 50, 272), (130, 160, 24, 256), (330, 164, 20, 250))
def rib(z, w, lo, hi):
    y = lambda f: lo + (hi - lo) * f
    return [(0, lo, z), (w * .5, y(.12), z), (w * .84, y(.38), z), (w * .97, y(.66), z), (w, y(.74), z), (w * 1.0, hi, z), (w * .86, hi, z), (w * .84, y(.8), z), (-w * .84, y(.8), z), (-w * .86, hi, z), (-w, hi, z), (-w, y(.74), z), (-w * .97, y(.66), z), (-w * .84, y(.38), z), (-w * .5, y(.12), z)]
HC = [OAKDD, OAKD, OAK, OXIDE, OAKL, LIMED, OAKD, OAKDD, OAKD, LIMED, OAKL, OXIDE, OAK, OAKD, OAKDD]
p.solid([rib(*q) for q in ST], lambda b, k: lighter(HC[k], (0, 3, -2, 2, 0)[(b + k) % 5]))
p.part('stem'); p.solid([[(-9, y, z), (9, y, z), (9, y, z + 26), (-9, y, z + 26)] for y, z in ((12, 120), (30, -70), (84, -222), (170, -345), (262, -420), (352, -446), (366, -440))], OAKL)
p.part('spar'); p.beam((0, 306, -330), (0, 440, -640), 22, 22, OAKL, chamfer=4, taper=.55, ends=LIMED); p.rope([(0, 420, -600), (0, 330, -470), (0, 250, -410)], 4, OAKDD)
p.part('rail'); [p.beam((s * a[1] * .93, a[3] + 8, a[0]), (s * b[1] * .93, b[3] + 8, b[0]), 20, 14, LIMED if s > 0 else LIMED) for s in (1, -1) for a, b in zip(ST[1:], ST[2:])]
p.part('mast'); p.beam((0, 240, 90), (10, 560, 150), 30, 30, OAK, chamfer=5, taper=.8, ends=LIMED); p.rope([(150, 262, 60), (8, 520, 142)], 4, OAKDD); p.rope([(-150, 262, 60), (8, 520, 142)], 4, OAKDD)
p.set(-68, 12.1, pitch=7, roll=-11, turn=9, up=70); put(p, 'bow', 'The one that followed it', ambient=25, contrast=20)

p = Local(); p.part('anchor')
p.beam((0, 0, 0), (0, 380, 0), 50, 42, RUST, chamfer=9, taper=.7); p.beam((-130, 330, 0), (130, 330, 0), 36, 36, OAK, chamfer=7, ends=OAKL)
for s in (1, -1):
    c = [(s * x, y, 0) for x, y in ((0, 8), (80, 24), (144, 78), (174, 142))]
    for a, b, w in zip(c, c[1:], (54, 46, 34)): p.beam(a, b, 40, w, RUSTL if w == 46 else RUST, chamfer=7)
    p.solid([[(s * 112, 84, -56), (s * 112, 84, 56), (s * 132, 74, 0)], [(s * 146, 156, -48), (s * 146, 156, 48), (s * 168, 146, 0)], [(s * 196, 236, -2), (s * 196, 236, 2), (s * 200, 233, 0)]], RUSTL)
for k in range(8): t0, t1 = math.tau * k / 8, math.tau * (k + 1) / 8; p.beam((36 * math.cos(t0), 408 + 36 * math.sin(t0), 0), (36 * math.cos(t1), 408 + 36 * math.sin(t1), 0), 13, 13, RUSTL)
p.set(76, 10.7, pitch=24, roll=20, turn=24, up=-34); n = len(p.P)
o = np.array(p.P[-20:], float).mean(0); e = np.array(at(83, 12.3, 392)); K = 4; p.part('chain')
for k in range(K + 1): c = o + (e - o) * k / K - np.array([0, 40 * math.sin(math.pi * k / K), 0]); p.link(c, e - o, (0, 1, 0) if k % 2 else (.3, .1, 1), RUSTL, RUST, w=26, l=38, t=11)
put(p, 'anchor', 'Its anchor', ambient=25, contrast=20)

def rock(p, x, z, r, hh, seed, n=7):
    """A boulder with a weedy top, not a cone: a broken block with a flat lean."""
    R = random.Random(seed); g = [R.uniform(.78, 1.18) for _ in range(n)]; lx, lz = R.uniform(-.25, .25) * r, R.uniform(-.25, .25) * r
    L = [[(x + lx * u + r * s * g[i] * math.sin(math.tau * i / n), hh * u * (1 if u < 1 else .86 + .28 * R.random()), z + lz * u + r * s * g[i] * math.cos(math.tau * i / n)) for i in range(n)] for u, s in ((0, 1.08), (.45, .98), (.82, .74), (1, .42))]
    p.solid(L, lambda b, k: ((STONEDD, STONED), (STONED, STONE), (WEEDD, STONE, WEED))[b][k % (2 if b < 2 else 3)], top=WEEDL if seed % 3 else STONEL)
for name, seed, where in (('rocks-a', 3, ((0, 0, 66, 104), (-84, 30, 44, 62), (62, -40, 34, 36))), ('rocks-b', 8, ((0, 0, 52, 70), (70, 26, 60, 128), (-58, -22, 30, 30)))):
    for i, t in enumerate((38, 141, 222) if name == 'rocks-a' else (112, 250, -33)):
        p = Local(); p.part('rock'); [rock(p, x, z, r, q, seed + k) for k, (x, z, r, q) in enumerate(where)]; p.set(t, 10.95, turn=0); put(p, f'{name}{i}', 'Rocks')
p = Local(); p.part('wreck'); R = random.Random(3)                                    # an older ship, long since eaten: keel and ribs, low, on the camera's side
p.beam((-330, 6, -14), (250, 20, -4), 34, 34, OAKD, chamfer=6, ends=OAKL); p.beam((236, 14, -4), (352, 168, 10), 30, 32, OAKD, chamfer=5, taper=.7, ends=OAKL)
for i in range(6):                                                                    # it lies on its side: tall ribs toward the sea, stumps toward the fight
    x = -270 + 96 * i; f = (.62, 1, .94, .5, .9, .7)[i]
    c = [(x, 18, 0), (x + 3, 26, 66), (x + 6, 78, 112), (x + 9, 136, 128), (x + 12, 186, 116), (x + 14, 214, 92)][:3 + (f > .55) + (f > .8) + (f > .92)]
    for a, b, w in zip(c, c[1:], (30, 27, 24, 20, 15)): p.beam(a, b, 22, w, (OAK, OAKD, OAKL)[i % 3], chamfer=4, ends=OAKL)
    if i in (1, 2, 4): p.beam((x, 18, 0), (x + 4, 30, -62), 20, 24, OAK, chamfer=4, ends=OAKL); p.beam((x + 4, 28, -58), (x + 8, 62 + 9 * i, -92), 20, 19, OAK, chamfer=4, ends=OAKL)
for y, z, x0, x1, c in ((40, 100, -300, 130, OAK), (72, 124, -210, 238, OAKL), (106, 140, -190, 60, OAKD)): p.beam((x0, y, z), (x1, y + 5, z), 9, 30, c, chamfer=2, ends=OAKL)
p.set(127, 10.5, turn=0, pitch=0, roll=3, up=-4); put(p, 'wreck', 'An older one', box=(16, 1, 3, 4), ambient=25, contrast=20)

def star(p, x, z, r, c, turn=0):
    p.solid([[(x + r * f * (1 if k % 2 == 0 else .42) * math.sin(math.tau * k / 10 + turn), u, z + r * f * (1 if k % 2 == 0 else .42) * math.cos(math.tau * k / 10 + turn)) for k in range(10)] for u, f in ((0, 1), (9, .5))], c, bottom=False)
def shell(p, x, z, r, turn):
    A = [turn + math.radians(-80 + 32 * k) for k in range(6)]; q = [(x + r * math.sin(a), 2, z + r * math.cos(a)) for a in A]; o = (x, 2, z); m = [(x + r * .55 * math.sin(a), r * .5, z + r * .55 * math.cos(a)) for a in A]
    p.apart = True; Q, M, O = p.pts(q), p.pts(m), p.v(*o); p.apart = False
    for k in range(5): p.quad(Q[k], Q[k + 1], M[k + 1], M[k], (SHELL, SHELLD)[k % 2]); p.tri(M[k], M[k + 1], O, (SHELL, SHELLD)[k % 2])
def branch(p, x, z, s, c, cl, seed):
    R = random.Random(seed)
    for k in range(4):
        a = math.tau * (k + R.random() * .5) / 4; e = (x + s * .45 * math.sin(a), s * R.uniform(.5, 1), z + s * .45 * math.cos(a)); m = (x + s * .2 * math.sin(a), s * .4, z + s * .2 * math.cos(a)); p.bar([(x, 0, z), m, e], 9 * s / 80, c, n=4, w2=5 * s / 80)
R = random.Random(21)
for i, t in enumerate((18, 60, 98, 152, 208, 236, 272, 322)):                         # small things the sea left, near its edge only
    p = Local(); p.part('litter'); k = i % 4
    if k == 0: star(p, 0, 0, 34, CORALL, .4); shell(p, 74, -28, 22, 1.2); shell(p, 52, 40, 14, 2.8)
    if k == 1: branch(p, 0, 0, 86, CORAL, CORALL, i); branch(p, 48, 34, 56, CORAL, CORALL, i + 9); rock(p, -40, 10, 26, 24, i)
    if k == 2: shell(p, 0, 0, 30, .5); rock(p, 58, 20, 20, 18, i); star(p, -52, 36, 24, h(7, 4, 44), 1)
    if k == 3: p.beam((-90, 4, -20), (80, 10, 30), 30, 9, OAKL, ends=OAK, chamfer=2); p.beam((-30, 13, 40), (60, 8, -50), 26, 9, OAK, ends=OAKL, chamfer=2); shell(p, 60, 60, 18, 2)
    p.set(t, R.uniform(9.75, 10.3), turn=R.uniform(-60, 60)); put(p, f'litter{i}', 'What the sea left', quiet=True, ambient=25, contrast=20, solid=False)

def boat(p, L=190, W=70, H=62):
    q = [(-L, 6, 30, H + 16), (-L * .5, W * .8, 6, H), (L * .2, W, 0, H - 4), (L, W * .72, 8, H + 4)]; r = lambda z, w, lo, hi: [(0, lo, z), (w * .7, lo + 12, z), (w, hi, z), (w * .86, hi, z), (w * .6, lo + 20, z), (-w * .6, lo + 20, z), (-w * .86, hi, z), (-w, hi, z), (-w * .7, lo + 12, z)]
    p.solid([r(*v) for v in q], [OAK] * 9 if 0 else lambda b, k: (OAK, OAKL, LIMED, OAKD, OAKDD, OAKD, LIMED, OAKL, OAK)[k]); [p.board((0, H - 24, z), (W * 1.5, 8, 30), OAKL) for z in (-40, 70)]
p = Local(); p.part('boat'); boat(p); p.beam((-60, 40, 120), (52, 70, -110), 9, 9, OAKL); p.beam((92, -40, 150), (92, 96, 150), 20, 20, OAKD, ends=OAKL, chamfer=3); p.rope([(92, 70, 150), (60, 48, 140), (30, 62, 170)], 4, LIMED)
p.set(180, 28.3, turn=14, up=344); put(p, 'boat', 'The way back', ambient=25, contrast=20)
for i, (t, r, lean_, hh) in enumerate(((24, 25, 20, 330), (-31, 31, -26, 420), (62, 33, 14, 360), (-98, 27, -17, 300))):      # others further out: only their masts are above water
    p = Local(); p.part('mast'); p.beam((0, -60, 0), (0, hh, 0), 30, 30, OAK, chamfer=5, taper=.6, ends=OAKL); p.beam((-hh * .36, hh * .7, 8), (hh * .33, hh * .74, 8), 16, 16, OAKL, taper=.8, ends=OAKD)
    p.cloth([[(x * hh, hh * (.7 - y) - (abs(x) < .1) * 8 * y * hh / 100, 14 + 14 * math.sin(y * 9 + x * 5)) for x in (-.33, -.2, -.05, .1)] for y in (0, .14, .27 + .02 * i)], lambda a, b: (LIMED, SHELLD)[(a + b) % 2], thick=3)
    p.rope([(0, hh * .97, 0), (-hh * .5, 0, 60)], 4, OAKDD)
    x, _, z = at(t, r); p.set(t, r, turn=40 * i, roll=lean_, pitch=9, up=G.SEA - 6); put(p, f'mast{i}', 'Others', quiet=True, ambient=25, contrast=20)

# ================================================================ what moves
def curve(t, *pts):
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if t <= b: return x + (y - x) * (t - a) / (b - a)
    return pts[-1][1]
R = random.Random(12); C = 100
for name, mid, rots in (('fall-a', 0, (0, 1, 3)), ('fall-b', 30, (0, 1, 2, 3)), ('fall-c', 60, (0, 1, 2, 3))):
    p = Flow(); g = Rig(name); g.joint('root', None, (0, 0, 0)); a = math.radians(mid); d = (math.sin(a), math.cos(a))
    for k in range(5): g.joint(f'f{k}', 'root', at(mid, 12, 150))
    for k in range(3): g.joint(f'w{k}', 'root', at(mid, 11, 2))
    for i in range(15):                                                               # water coming down the face, in five waves
        k = i % 5; t = mid - 13.5 + 27 * (i + R.uniform(-.3, .3)) / 14; r = 12 + noise(t) - .05; w = R.uniform(.16, .42); hh = R.uniform(130, 250); p.part('fall', f'f{k}'); p.glow(f'f{k}', 136 if i % 3 else 104); p.apart = True
        q = p.pts([at(t, r, 170), at(t + w, r, 170 - hh * .3), at(t + w * .8, r, 170 - hh * .75), at(t + w * .1, r, 170 - hh), at(t - w, r, 170 - hh * .7), at(t - w * .8, r, 170 - hh * .25)]); p.apart = False
        for b, c in ((1, 2), (2, 3), (3, 4), (4, 5)): p._up = getattr(p, '_up', set()) | {len(p.F)}; p.tri(q[0], q[b], q[c], FOAM3 if i % 3 else FOAM2)
    for k in range(3):                                                                # and running out over the sand
        t = mid - 10 + 10 * k + R.uniform(-2, 2); w = R.uniform(5.5, 8); n = 8; reach = R.uniform(.8, 1.3); In = [at(t - w + 2 * w * i / n, 11.75 - reach * math.sin(math.pi * i / n) ** .55, 4) for i in range(n + 1)]; Out = [at(t - w + 2 * w * i / n, 12.0, 4) for i in range(n + 1)]
        Lip = [at(t - w + 2 * w * i / n, 11.75 - (reach + .3) * math.sin(math.pi * i / n) ** .5, 5) for i in range(n + 1)]
        p.part('wash', f'w{k}'); p.apart = True; I, O, E = p.pts(In), p.pts(Out), p.pts(Lip); p.apart = False
        for i in range(n): p.glow(f'w{k}', 88); p.floor(I[i], I[i + 1], O[i + 1], O[i], POOLL); p.glow(f'w{k}', 24); p.floor(E[i], E[i + 1], I[i + 1], I[i], FOAM2)
    def flow(t, d=d):
        o = {}
        for k in range(5): u = ((t / C) + k / 5) % 1; o[f'f{k}.move'] = (0, 190 - 300 * u * (.6 + .4 * u), 0); o[f'f{k}.fade'] = curve(u, (0, .62), (.15, 0), (.72, 0), (1, .62))
        for k in range(3): u = ((t / C) + k / 3 + .1) % 1; m = 100 * (1 - math.sin(math.pi * min(1, u * 1.25)) ** .8) ; o[f'w{k}.move'] = (d[0] * m, 0, d[1] * m); o[f'w{k}.fade'] = curve(u, (0, .5), (.12, 0), (.6, 0), (.82, .62), (1, .62))
        return o
    g.sampled('idle', flow, C, 4); c = at(mid, 11.5); put(p, name, 'Falling water', rots=rots, rig=g, box=(round(c[0] / T + MID - 1.5), round(c[2] / T + MID - 1.5), 3, 3), solid=False, **SEALIT)

json.dump({'name': 'The hole in the sea', 'room': [ROOM, ROOM], 'land': 'land.py', 'pieces': rows, 'actors': [{'use': '../pelagios', 'at': [7, 7], 'angle': 0}], 'players': [{'at': [9, 3], 'angle': 1024}], 'look_at': [9.5, 8]}, open('ensemble.json', 'w'), indent=0)
