"""Holdfast, the whole island, laid after paint/island-2.png. P, and what the plugin must know: LAMPS, LEE, OPEN, GRASS, people's places. Tile (x, y) of the painting's grid (wind.py) lies at (x + 1, y + 8)."""
import sys, math, random
import numpy as np
from PIL import Image
from collections import deque
sys.path[:0] = ['E:/unified-scratch/area/shared', 'D:/work/_area/holdfast/world']
from bigplace import Place
import bigplace as _B, inspect as _i          # edges of paths and shore: neighbours must meet (weight 3 for .9), or they have teeth
exec(compile(_i.getsource(_B.cut).replace('+ .9 * sum', '+ 3 * sum').replace('range(8)', 'range(14)').replace('[:12]', '[:24]'), 'cut', 'exec'), _B.__dict__)
DX, DY = 1, 8; IM = np.asarray(Image.open('D:/work/_area/holdfast/paint/island-2.png').convert('RGB'), float)
def rgb(x, y):          # the painting's colour at a point of the island
    X, Y = 35 + (x - DX) * 23.2, 915 - (y - DY) * 17.4
    return IM[int(min(IM.shape[0] - 1, max(0, Y))), int(min(IM.shape[1] - 1, max(0, X)))] if 0 <= X < IM.shape[1] and 0 <= Y < IM.shape[0] else np.array([90., 105, 130])
def is_land(x, y):
    r, g, b = rgb(x, y); X, Y = 35 + (x - DX) * 23.2, 915 - (y - DY) * 17.4
    face = r < 101 and abs(r - g) < 15 and g - b < 13 and Y > 545 and X < 905          # a cliff's face is no ground
    return b < r + 8 and not face
G = np.array([[sum(is_land(x + i, y + j) for i in (.2, .5, .8) for j in (.2, .5, .8)) >= 5 for y in range(64)] for x in range(64)])
# one island, no skerries of a tile, no holes
def largest(A):
    S = np.zeros_like(A, int); n = 0; best = (0, 0)
    for x in range(64):
        for y in range(64):
            if A[x, y] and not S[x, y]:
                n += 1; Q = deque([(x, y)]); S[x, y] = n; k = 0
                while Q:
                    a, b = Q.popleft(); k += 1
                    for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        c, d = a + i, b + j
                        if 0 <= c < 64 and 0 <= d < 64 and A[c, d] and not S[c, d]: S[c, d] = n; Q.append((c, d))
                best = max(best, (k, n))
    return S == best[1]
G[55:63, 20:30] = False          # the painting's jetty is no land
G = largest(G); G = ~largest(~np.pad(G, 0)) if True else G
for _ in range(2):          # teeth off the coast
    N_ = sum(np.roll(np.roll(G, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)); G = np.where(N_ >= 6, True, np.where(N_ <= 3, False, G))
G[48:60, 24:41] |= np.array([[42 - abs(y - 32) * .0 > 0 and x < 57 - .10 * (y - 32) ** 2 * .3 for y in range(24, 41)] for x in range(48, 60)]) & False
LAND = {(x, y) for x in range(64) for y in range(64) if G[x, y]}
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as blur
IN = edt(np.pad(G, 30))[30:-30, 30:-30]; OUT = edt(~np.pad(G, 30)); D = np.pad(np.zeros((64, 64)), 30) + np.where(np.pad(G, 30), edt(np.pad(G, 30)) - .5, .5 - OUT)          # how far inside the coast, in tiles
SM = blur(D, .8)
def coast(px, py):
    """how far inside the coast a POINT lies (> 0 land)"""
    x, y = px - .5 + 30, py - .5 + 30; i, j = int(math.floor(x)), int(math.floor(y)); a, b = x - i, y - j
    if not (0 <= i < SM.shape[0] - 1 and 0 <= j < SM.shape[1] - 1): return -40.
    return SM[i, j] * (1 - a) * (1 - b) + SM[i + 1, j] * a * (1 - b) + SM[i, j + 1] * (1 - a) * b + SM[i + 1, j + 1] * a * b
n1 = lambda x, y, s=0: math.sin(x * 1.27 + s) * math.cos(y * 1.61 - s * .7) * .5 + math.sin(x * .53 - y * .71 + s * 1.9) * .5
fbm = lambda x, y, s=0: .6 * n1(x, y, s) + .3 * n1(x * 2.1, y * 2.1, s + 3) + .1 * n1(x * 4.3, y * 4.3, s + 7)
pt = lambda X, Y: ((X - 35) / 23.2 + DX, (915 - Y) / 17.4 + DY); tile = lambda X, Y: tuple(int(math.floor(v)) for v in pt(X, Y))

# ---------------------------------------------------------------- where things stand
WALL = [[pt(*q) for q in L] for L in ([(1078, 118), (1050, 250), (1024, 372), (1036, 440)], [(1022, 520), (1008, 592), (1016, 655), (993, 750), (1012, 830)])]          # the long wall, with the one gap
MILL = (tile(113, 372)[0] + 1, tile(113, 372)[1] - 1); FLAT = [(MILL[0] - 1, MILL[1] - 1, MILL[0] + 4, MILL[1] + 3)]
LAMPS = [dict(at=(49, 34), always=True), dict(at=(44, 31), always=True), dict(at=(39, 31)), dict(at=(32, 41)), dict(at=(27, 34)), dict(at=(22, 19)), dict(at=(17, 24)), dict(at=(12, 36))]
NINTH = dict(at=(MILL[0] - 1, MILL[1] + 1), turn=1, ninth=True)          # behind the mill, facing west
HOUSES = [((47, 45), 3), ((44, 39), 3), ((50, 39), 3), ((44, 13), 3)]
SHED = ((46, 26), 0); RACKS = [((51, 34), 3), ((53, 32), 3), ((52, 26), 3)]; TABLE = ((50, 30), 1)
COW = (17, 45)          # the Cowherd stands here (2 x 2), his cow hangs to the east of him: level ground
FLAT += [(x, y, x + 5, y + 5) for (x, y), r in HOUSES] + [(COW[0] - 2, COW[1] - 3, COW[0] + 12, COW[1] + 5)]

def high_(x, y):          # of the tile's south-west corner
    d = coast(x, y); w = max(0, min(1, (46 - x) / 46)); top = 26 + 250 * w ** 1.35 + 26 * fbm(x * .22, y * .34, 4) * (.35 + w) + (10 if x < 46 else 0)
    edge = .45 if x < 40 else 3.6 + .7 * math.sin(y * .5)          # west and south: cliffs; east: a shore that comes up slowly
    if x >= 40: k = max(0, min(1, (d + .1) / edge)); k = k * k * (3 - 2 * k)
    else: k = max(0, min(1, (d + 1.35) / 1.9)) ** .8
    return top * k
LEVEL = {}
def high(x, y):
    for i, (a, b, c, d) in enumerate(FLAT):
        if a <= x <= c and b <= y <= d: return LEVEL.setdefault(i, 8 * round(high_((a + c) / 2, (b + d) / 2) / 8))
        m = max(a - x, x - c, b - y, y - d)
        if 0 < m <= 2 and coast(x, y) > .6: L = LEVEL.setdefault(i, 8 * round(high_((a + c) / 2, (b + d) / 2) / 8)); t = m / 3; return L * (1 - t) + high_(x, y) * t
    return high_(x, y)
P = Place(64, 64); P.high(lambda x, y: int(max(0, high(x, y))))
PATHS = [[pt(X, Y) for X, Y in [(170, 376), (215, 378), (262, 415), (330, 438), (400, 468), (450, 520), (466, 580), (452, 620), (500, 700), (560, 716), (612, 700), (664, 645), (712, 560), (706, 512), (640, 430), (624, 390), (650, 345), (720, 322), (775, 342), (850, 415), (905, 482), (950, 496), (1030, 482), (1085, 500), (1180, 530), (1262, 545)]], [pt(X, Y) for X, Y in [(1085, 500), (1100, 440), (1175, 385), (1240, 330)]], [pt(X, Y) for X, Y in [(1085, 505), (1110, 600), (1130, 760)]]]
def under(x, y):
    d = coast(x + .5, y + .5); w = max(0, min(1, (46 - x) / 46)); v = fbm(x * .33, y * .52, 7)
    if x >= 40 and d < 2.4: return 110 if v > -.1 else 109          # shingle
    if d < 1.4 and x < 40: return 144 if v > 0 else 91          # rock along the edge
    if x < 13 + 3 * v or w > .55 and v > .52: return 91 if v > -.25 else 144          # the naked cape
    return 48 if v > .30 else 52 if v > -.12 else 101 if v > -.4 else 128 if v > -.6 else 96
P.ground(under); P.cut(456, lambda px, py: coast(px, py) < (-1.55 if px < 38 else -1.55 + 1.5 * min(1, (px - 38) / 4)))
for L, wide in zip(PATHS, (1.9, 1.6, 1.5)):
    N0 = len(P.floors); f = P.road(L, wide, 240, uneven=.16, seed=3); paint, g_, hard, tag = P.floors[-1]; sh = g_.shape
    q = lambda x, y, sh=sh: sh(x, y) if coast(x + .5, y + .5) > .9 else None; k = lambda x, y, q=q: q(x, y) is not None and q(x, y)[0] == 0; k.shape = q; P.floors[-1] = (paint, k, hard, tag)
for i, L in enumerate(HOUSES): pass

ARRIVE = (56, 35); RAGNA = (50, 33); ORM = (50, 28); TOVE = (56, 40); ULLA = (MILL[0] + 4, MILL[1] + 1); STONE = (ORM[0], ORM[1] - 1); HAT = (TOVE[0], TOVE[1] - 1)          # who stands where

# ---------------------------------------------------------------- walls of dry stone: tile by tile along a line, straight ones on a tile's west edge, a slanting one where it steps
SOLID = {}
def dry(L, n=3, skip=()):
    Y = sorted({int(math.floor(L[0][1])), int(math.floor(L[-1][1]))}); prev = None
    for y in range(Y[1], Y[0] - 1, -1):
        for (a, b), (c, d) in zip(L, L[1:]):
            if min(b, d) <= y + .5 <= max(b, d): x = int(round(a + (c - a) * (y + .5 - b) / ((d - b) or 1e-9))); break
        else: continue
        if (x, y) in LAND and coast(x + .5, y + .5) > .2:
            if prev is not None and x != prev:          # it steps by a tile: a slanting piece on the tile between
                P.put(979, min(x, prev), y, 1 if x < prev else 0, 9); SOLID[min(x, prev), y] = n; prev = x; continue
            P.put({0: 5567, 1: 5568}.get(skip.index(y)) if y in skip else 979, x, y, 0, 0); SOLID[x - 1 + 0, y] = (n if y not in skip else 0, 'edge')
        prev = x
for L in WALL: dry(L, 4)
STUBS = [[pt(573, 505), pt(571, 600)], [pt(815, 428), pt(814, 528)]]
for L in STUBS: dry(L, 3)

# ---------------------------------------------------------------- things. A piece of ours is named; make_world.py gives it its number, see.py its folder
F_ = 'D:/work/_area/things/final/'; H_ = 'D:/work/_area/holdfast/things/'
OURS = dict(house=(F_ + 'house', (5, 5)), shed=(F_ + 'shed', (4, 2)), rack=(H_ + 'rack', (3, 2)), table=(F_ + 'table', (2, 1)), chair=(F_ + 'chair', (1, 1)), mill=(H_ + 'mill', (3, 3)), lamp=(H_ + 'lamp', (1, 1)), dark=(H_ + 'lamp-out', (1, 1)), net=(H_ + 'net', (1, 3)), netscarf=(H_ + 'net-scarf', (1, 3)), nethats=(H_ + 'net-hats', (1, 3)), jetty=(H_ + 'jetty', (5, 2)), grass=(H_ + 'tuft', (1, 1)), sward=(H_ + 'sward', (2, 2)), thorn=(H_ + 'thorn', (1, 1)), bank=(H_ + 'bank', (1, 2)))
size = lambda n, r: OURS[n][1][::1 if r % 2 == 0 else -1]; TAKEN, THINGS = {}, []
def own(n, x, y, r=0, lee=0, solid=True):
    w, h = size(n, r); THINGS.append((n, x, y, r)); P.put(n, x, y, r, 10)
    for i in range(w):
        for j in range(h):
            TAKEN[x + i, y + j] = n
            if solid: SOLID[x + i, y + j] = lee if i == w - 1 else 0
from osrskit.asset import game as _game
def free(x, y, w, h): return all((x + a, y + b) in LAND and (x + a, y + b) not in TAKEN for a in range(w) for b in range(h))
def real(i, x, y, r=0, lee=0, s=10, wh=None, solid=True):
    wh = _game().obj(i)['size'][::1 if r % 2 == 0 else -1]
    if s == 10 and i != 57271 and not free(x, y, *wh): return print('no room', i, x, y)
    P.put(i, x, y, r, s)
    for a in range(wh[0]):
        for b in range(wh[1]):
            TAKEN[x + a, y + b] = i
            if solid and s == 10: SOLID[x + a, y + b] = lee if a == wh[0] - 1 else 0
for (x, y), r in HOUSES: own('house', x, y, r, 5)
own('shed', *SHED[0], SHED[1], 2)
for (x, y), r in RACKS: own('rack', x, y, r, 1)
own('table', *TABLE[0], TABLE[1], 1); own('chair', 49, 28, 3, 1); own('chair', 52, 44, 3, 1)
own('mill', *MILL, 3, 4)
for l in LAMPS: own('lamp' if l.get('always') else 'dark', *l['at'], l.get('turn', 3), 3)
own('dark', *NINTH['at'], 1, 0)
for i, (n, x, y) in enumerate((('netscarf', 57, 46), ('nethats', 56, 43), ('net', 57, 49), ('nethats', 55, 40))): own(n, x, y, 0, 0)
ok_ = lambda x, y: (x, y) in LAND and coast(x + .5, y + .5) > .3
# laid by craft/laying.md, the painting put away: thorns, on the long legs too (one shelters behind them), and turf that the wind has piled against the walls
for x, y in ((37, 41), (37, 36), (24, 45), (31, 23), (20, 33), (20, 40), (8, 41), (40, 26), (38, 20), (33, 17), (27, 50), (41, 47), (15, 33), (42, 12)):
    if free(x, y, 1, 1): own('thorn', x, y, 0, 2)
    else: print('no room for a thorn', x, y)
HEAPED = set(); _e = sorted((x, y) for (x, y), v in SOLID.items() if isinstance(v, tuple) and v[0])
for x, y in _e:
    if {(x, y), (x, y + 1)} <= set(_e) and not {(x, y), (x, y + 1)} & set(TAKEN) and not {(x, y - 1)} & HEAPED - {None} and math.sin(y * .83 + x) > -.35: P.put('bank', x, y, 0, 10); HEAPED |= {(x, y), (x, y + 1)}; TAKEN[x, y] = TAKEN[x, y + 1] = 'bank'
# what a village has standing about: cabbages in the lee of the long wall, barrels and baskets by the doors, broken stone at the foot of heaps and walls
for x, y in [(45, y) for y in range(16, 25)] + [(46, y) for y in range(17, 23)] + [(46, 42), (46, 45)]:
    if free(x, y, 1, 1) and ok_(x, y): real(1161, x, y, (x * 3 + y) % 4, 0)
for i, x, y, r in ((362, 52, 17, 2), (27523, 53, 17, 0), (362, 50, 46, 3), (362, 55, 48, 1), (27523, 56, 29, 0), (27521, 54, 24, 1), (362, 45, 24, 0), (27521, 48, 24, 0), (27523, 57, 34, 3), (362, 58, 36, 0), (362, 58, 37, 2)):
    if free(x, y, 1, 1): real(i, x, y, r, 1)
for x, y in ((31, 27), (31, 26), (28, 26), (26, 27), (19, 32), (22, 31), (32, 21), (34, 20), (42, 46), (38, 46), (13, 49), (17, 50), (36, 10), (39, 12), (46, 10), (54, 14), (43, 16), (29, 43)):
    if (x, y) in LAND and free(x, y, 1, 1) and coast(x + .5, y + .5) > .6: real(10793, x, y, (x * 5 + y) % 4, 1)
JET = (55, 31); own('jetty', *JET, 0, 0, solid=False); real(57271, JET[0] + 3, JET[1] - 2, 1, wh=(3, 2))
# the game's own: barrels, baskets of fish, rocks one could crouch behind, rocks along the edge
for i, x, y, r in ((362, 47, 28, 0), (362, 48, 28, 1), (27523, 53, 36, 0), (27523, 51, 32, 1), (362, 51, 29, 0), (27523, 55, 30, 2), (362, 49, 44, 0), (27521, 52, 46, 1), (362, 49, 14, 1)): real(i, x, y, r, 1)
HEAPS = [(36, 24), (37, 23), (35, 23), (29, 27), (24, 25), (17, 31), (20, 30), (30, 20)]
R = random.Random(11)
for k, (x, y) in enumerate(HEAPS): real((21639, 21641, 21642, 21640)[k % 4], x, y, k % 4, 2)
for x, y in ((14, 48), (15, 49), (27, 52), (28, 51), (39, 45), (40, 44), (24, 15), (37, 12), (5, 41), (4, 40), (6, 33), (12, 31), (9, 44), (52, 50), (53, 51), (50, 12), (51, 13), (55, 23), (47, 9)):
    if (x, y) in LAND and coast(x + .5, y + .5) > .4 and (x, y) not in TAKEN: real(R.choice((21639, 21641, 21642, 21640)), x, y, R.randrange(4), 2)

# ---------------------------------------------------------------- the lee, the open, the grass
GATE = 43
def lees():
    L = set()
    for (x, y), v in SOLID.items():
        n, edge = v if isinstance(v, tuple) else (v, None)
        for i in range(1, n + 1):
            if (x + i, y) in SOLID and not isinstance(SOLID[x + i, y], tuple): break
            L.add((x + i, y))
    return L
BLOCK = {q for q, v in SOLID.items() if not isinstance(v, tuple)} | HEAPED; EDGE = {(q[0] + 1, q[1]) for q, v in SOLID.items() if isinstance(v, tuple)}          # tiles whose WEST side is a wall
def ok(x, y): return (x, y) in LAND and coast(x + .5, y + .5) > (.35 if x < 40 else .1) and (x, y) not in BLOCK
WALLX = {y: min([x for x, yy in EDGE if yy == y and x > 38] or [43]) for y in range(64)}
for y in range(64):
    if not any(yy == y and x > 38 for x, yy in EDGE): WALLX[y] = WALLX.get(y - 1, 43)
LEE = lees(); OPEN = {(x, y) for x, y in LAND if x < WALLX[y] and ok(x, y)}
BARE = {(int(a + (c - a) * t / 40 + i), int(b + (d - b) * t / 40 + j)) for L in PATHS for (a, b), (c, d) in zip(L, L[1:]) for t in range(41) for i in (-.6, .6) for j in (-.6, .6)}
KEEP = {(a + i, b + j) for a, b in (RAGNA, ORM, TOVE, ULLA, ARRIVE) for i in (-1, 0, 1) for j in (-1, 0, 1)}
GRASS = []; L_ = [q for q in sorted(LAND) if ok(*q) and coast(q[0] + .5, q[1] + .5) > 1.2 and q not in TAKEN and q not in BARE and q not in KEEP]; R.shuffle(L_)
for x, y in L_:
    v = fbm(x * .3, y * .5, 2)
    if (x < WALLX[y] or v > .1) and v > -.25 and not (x < 14 and R.random() < .75) and all(max(abs(x - a), abs(y - b)) > (1 if v > .25 else 2) for a, b in GRASS) and not (COW[0] - 1 <= x <= COW[0] + 11 and COW[1] - 2 <= y <= COW[1] + 4): GRASS.append((x, y)); TAKEN[x, y] = 'grass'; P.put('grass', x, y, 0, 10)
# long pale grass combed one way, in streaks along the wind; it lies in four fields and nowhere else
FIELDS = ((22, 49, 9, 3.4), (37, 24, 6.5, 6), (34, 14.5, 8, 4), (36, 45, 6, 3), (17, 30, 3, 3)); G2 = {(a, b) for a, b in GRASS}
def field(x, y): return max(1 - math.hypot((x - a) / c, (y - b) / d) for a, b, c, d in FIELDS) + .45 * math.sin(y * 1.9 + .8 * math.sin(x * .22)) + .25 * fbm(x * .3, y * .7, 4)
for y in range(8, 54):
    for x in range((y * 7) % 2 + 8, 46, 2):
        q = {(x + i, y + j) for i in (0, 1) for j in (0, 1)}
        if field(x + 1, y + 1) > .42 and all(t in LAND and ok(*t) and t not in BARE and t not in KEEP and TAKEN.get(t, 'grass') == 'grass' and coast(t[0] + .5, t[1] + .5) > 1 for t in q) and x + 1 < WALLX[y]:
            if any(TAKEN.get(t) == 'grass' for t in q): continue
            for t in q: TAKEN[t] = 'sward'
            GRASS.append((x, y, 1)); P.put('sward', x, y, 0, 10)
# small dark growth and dry stalks, in clumps, over half of what is left; driftwood where the ground is shingle
for x, y in L_:
    if (x, y) in TAKEN or (x, y) in KEEP: continue
    v = fbm(x * .37, y * .37, 21); d = coast(x + .5, y + .5)
    if R.random() < (.88 if v > .12 else .62 if v > -.15 else .24) * (.45 if x < 14 else 1): TAKEN[x, y] = 1; P.put(R.choice((3549, 3549, 5336, 5337, 5336) if v > -.05 else (16825, 16825, 9507, 3549)), x, y, R.randrange(4), P._shapes(3549)[0] if False else None)
for x, y in ((57, 25), (54, 21), (59, 34), (52, 13), (53, 46), (57, 37)):
    if free(x, y, 1, 1) and ok(x, y): real(14394, x, y, R.randrange(4), 0, 22)
for x, y in L_:          # pebbles and flat stones lying about
    if (x, y) in TAKEN: continue
    v = fbm(x * .4, y * .4, 9); q = .34 if x < 14 or coast(x + .5, y + .5) < 2.5 else .20 if v > .2 else .05
    if R.random() < q: TAKEN[x, y] = 1; P.put(R.choice((560, 561, 559, 21643, 21644, 21645, 21646, 21647, 21648)), x, y, R.randrange(4), 22)
