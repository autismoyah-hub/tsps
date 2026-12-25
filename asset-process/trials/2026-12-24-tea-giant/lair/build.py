"""The Long Steep: a table laid for tea on a hill of tea rows, and everything on it is of a giant's size (the game's own tea stall, a hundred times as large). osrs.py run build.py writes pieces/ and ensemble.json."""
import json, math, os, pathlib, random, shutil, sys
os.chdir(pathlib.Path(__file__).resolve().parent); sys.path.insert(0, '.')
import numpy as np
from osrskit.lair import Lair
from osrskit.rig import Rig, key
from osrskit.colour import hsl as h
import land
shutil.rmtree('pieces', ignore_errors=True)
L = Lair(27, light=(30, 30)); R = random.Random(8); T = 128; tau, S, C_ = math.tau, math.sin, math.cos
at = lambda tx, ty: ((tx - 13.5) * T, (ty - 13.5) * T)          # tiles from the south-west corner -> units from the middle (x east, z north)
WOOD = (h(8, 1, 60), h(8, 1, 63), h(8, 1, 57), h(7, 1, 61)); WOODD, SEAM, END = h(5, 4, 26), h(5, 3, 14), h(6, 4, 33)
CHINA, CHINA2, CHINA3, LINE = h(8, 1, 88), h(8, 1, 74), h(8, 1, 60), h(38, 5, 34); IRON, IRON2 = h(34, 1, 16), h(34, 1, 26); STAIN, STAIN2 = h(4, 4, 34), h(4, 4, 40)
CLOTH, CLOTH2, BLUE = h(8, 1, 100), h(8, 1, 86), h(38, 5, 40); TEA, TEAL, MILK, MILK2 = h(4, 7, 28), h(5, 7, 38), h(8, 1, 118), h(8, 1, 100)

# ---------------------------------------------------------------- the boards, laid the long way, the joints open
p = L.piece(); y = land.Y0
while y < land.Y1 - .01:
    w = min(1.5, land.Y1 - y); x = land.X0 - R.choice((.18, .3, .1)); end = land.X1 + R.choice((.14, .26, .08)); c = R.choice(WOOD)
    while x < end - .01:
        l = R.uniform(4.2, 7.5); l = l if end - x - l > 2.4 else end - x; n = max(1, round(l / 2.5))
        (_, z0), (_, z1) = at(0, y), at(0, y + w); m = (z0 + z1) / 2 + R.uniform(-34, 34); c = R.choice(WOOD); c2 = c - 1
        for i in range(n):          # one board, cut only so that the kit can sort it by place
            a, b = x + l * i / n, x + l * (i + 1) / n; x0, x1 = at(a, y)[0], at(b, y)[0]; g0, g1 = (3 if i == 0 else 0), (3 if i == n - 1 else 0)
            for (u, v, cc) in ((z0 + 3, m, c), (m, z1 - 3, c2)): p.plate([(x0 + g0, -26, u), (x1 - g1, -26, u), (x1 - g1, -26, v), (x0 + g0, -26, v)], 30, cc, joint=0, edge=0, out=(0, 1, 0), side=WOODD)
        for _ in range(int(l * .9)):          # the grain
            a = R.uniform(x + .2, x + l - 1.4); b = a + R.uniform(.5, 1.3); u = R.uniform(z0 + 16, z1 - 16); k = R.uniform(2, 4.5); v = [p.v(at(a, 0)[0], 4.4, u), p.v(at((a + b) / 2, 0)[0], 4.4, u + k), p.v(at(b, 0)[0], 4.4, u + 1), p.v(at((a + b) / 2, 0)[0], 4.4, u - k)]; p.quad(*v, c - 9)
        if R.random() < .8:          # a peg at each end
            for e in (x + .22, x + l - .22): p.board((at(e, 0)[0], 3.6, (z0 + z1) / 2), (17, 1.6, 17), h(5, 4, 30))
        x += l
    y += w
L.scatter(p, 'board', 'Table', cell=3, ambient=30, contrast=30, solid=False)
p = L.piece()          # its edge: an apron under the boards, all round, and the dark below it
(x0, z0), (x1, z1) = at(land.X0 + .02, land.Y0 + .02), at(land.X1 - .02, land.Y1 - .02)          # a piece takes the height of the tile it is cut to: that must be one of the table's
for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
    n = 4
    for i in range(n):
        q = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t); (ax, az), (bx, bz) = q(i / n), q((i + 1) / n); p.beam((ax, -78, az), (bx, -78, bz), 30, 100, WOODD if i % 2 else h(5, 4, 23), chamfer=5)
for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)): p.beam((x, -700, z), (x, -30, z), 150, 150, WOODD, chamfer=18)
L.scatter(p, 'apron', 'Table', cell=3, ambient=30, contrast=30, solid=False)

# ---------------------------------------------------------------- rings: every one the size of his mug, where he has stood it down in a hundred years
p = L.piece()
def ring(tx, ty, r, seed, gap=.16, c=STAIN):
    q = random.Random(seed); x, z = at(tx, ty); n = 20; a0 = q.uniform(0, tau); hole = q.uniform(0, tau)
    for i in range(n):
        a, b = a0 + tau * i / n, a0 + tau * (i + 1) / n; m = (a + b) / 2
        if abs((m - hole + math.pi) % tau - math.pi) < gap * math.pi: continue
        w0, w1 = (9 + 5 * S(m * 2 + seed), 9 + 5 * S(b * 2 + seed)); v = [p.v(x + (r + s) * C_(t), 5.2, z + (r + s) * S(t)) for t, s in ((a, -w0), (a, w0), (b, w1), (b, -w1))]; p.quad(v[3], v[2], v[1], v[0], c if i % 7 else STAIN2)
for i, (tx, ty) in enumerate(((12.5, 12.5), (13.3, 11.6), (11.6, 13.2), (16.2, 8.6), (17.1, 9.3), (9.6, 7.4), (18.4, 13.6), (11.2, 5.4), (19.6, 6.2))): ring(tx, ty, (104, 100, 106)[i % 3], i, (.12, .3, .2, .42)[i % 4])
for i, (tx, ty) in enumerate(((9.4, 12.2), (16.4, 14.6))): ring(tx, ty, 40, 50 + i, .2, STAIN2)
L.scatter(p, 'ring', 'Tea stain', cell=3, ambient=30, contrast=30, solid=False)


# ---------------------------------------------------------------- the pot, on its iron stand over a lamp
def lathe(p, x, y, z, rows, cols, n=14):
    V = [[p.v(x + r * C_(tau * (k + .5) / n), y + u, z + r * S(tau * (k + .5) / n)) for k in range(n)] for u, r in rows]
    for j in range(len(V) - 1):
        for k in range(n): l = (k + 1) % n; p.quad(V[j][l], V[j][k], V[j + 1][k], V[j + 1][l], cols[j] if not callable(cols[j]) else cols[j](k))
    return V


PX, PZ = at(5.45, 13.64); SH, Q = 250, 1.35; TILT = 22
def pot_mesh(p):
    p.part('pot', 'pot'); q = Q; X, Y, Z = PX, SH, PZ
    lathe(p, X, Y, Z, [(0, 60 * q), (0, 88 * q), (18 * q, 96 * q), (62 * q, 146 * q), (112 * q, 166 * q), (150 * q, 160 * q), (166 * q, 154 * q), (204 * q, 118 * q), (222 * q, 84 * q), (232 * q, 88 * q)], [CHINA3, CHINA3, CHINA3, CHINA2, CHINA, LINE, CHINA, CHINA, LINE])
    V = lathe(p, X, Y, Z, [(230 * q, 88 * q), (246 * q, 74 * q), (262 * q, 40 * q), (268 * q, 14 * q), (280 * q, 12 * q), (290 * q, 22 * q), (302 * q, 20 * q), (308 * q, 4 * q)], [CHINA2, CHINA, CHINA, LINE, LINE, LINE, LINE])
    pts = [((120, 66), 40), ((178, 92), 34), ((214, 150), 25), ((248, 204), 20), ((285, 225), 18)]          # the spout: a swan's neck
    G = []
    for i, ((a, b), r) in enumerate(pts):
        d = np.array(pts[min(i + 1, 4)][0], float) - np.array(pts[max(i - 1, 0)][0], float); d /= np.linalg.norm(d); m = np.array((-d[1], d[0]))
        G.append([p.v(X + q * (a + r * C_(tau * k / 8) * m[0]), Y + q * (b + r * C_(tau * k / 8) * m[1]), Z + q * r * S(tau * k / 8)) for k in range(8)])
    for j in range(4):
        for k in range(8): l = (k + 1) % 8; p.quad(G[j][l], G[j][k], G[j + 1][k], G[j + 1][l], (CHINA2, CHINA, CHINA, LINE)[j])
    m = p.v(X + q * 283, Y + q * 222, Z)
    for k in range(8): p.tri(G[4][k], G[4][(k + 1) % 8], m, TEA); p.tri(G[4][(k + 1) % 8], G[4][k], m, TEA)
    p.rope([(X - q * a, Y + q * b, Z) for a, b in ((140, 168), (200, 190), (244, 160), (250, 112), (214, 66), (150, 56))], 17 * q, CHINA2, n=6)
    # the picker's mark on both cheeks, as on his mug
    for sg in (1, -1):
        for a, b, l in ((-34, 104, 1), (34, 104, 1), (0, 122, 0)):
            r = 170 * q; f = lambda x, u: (X + q * x, Y + q * u, Z + sg * math.sqrt(max(0, r * r - (q * x) ** 2)) * (1.012 if abs(u - 112) < 45 else 1))
            O = [(a * .1, 84), (a * .9 + (-9 if a == 0 else 0), 98 if a else 104), (a * 1.7, 132 if a else 142), (a * .6 + (9 if a == 0 else 0), 122 if a else 104)]; v = [p.v(*f(*o)) for o in O]
            for t in ((0, 1, 2), (0, 2, 3)): p.tri(v[t[0]], v[t[1]], v[t[2]], LINE); p.tri(v[t[2]], v[t[1]], v[t[0]], LINE)


p = L.flow(); pot_mesh(p); G = Rig('pot'); PIV = (PX + 80 * Q, SH, PZ); G.joint('pot', None, PIV); G.sampled('still', lambda t: {}, 60, 30)
sg = 1; test = {'pot': (0, 0, 20)}; w_ = G.world(test, 'pot', (PX + 285 * Q, SH + 225 * Q, PZ)); sg = 1 if w_[1] < SH + 225 * Q else -1
tilt = lambda t: key(t, (0, 0), (30, TILT), (96, TILT + 3), (126, 0))
G.clip('pour', 150, {t: {'pot': (0, 0, sg * (tilt(t) + (.5 * S(t * .5) if 30 < t < 100 else 0)))} for t in range(0, 150, 3)}, hold=3, ease='hold', loop_frames=1)
TIP = G.world({'pot': (0, 0, sg * (TILT + 1))}, 'pot', (PX + 285 * Q, SH + 222 * Q, PZ)); print('the spout, tipped: tile', round(TIP[0] / T + 13.5, 2), round(TIP[2] / T + 13.5, 2), 'high', round(TIP[1]))
L.put(p, 'pot', 'Great teapot', box=(4, 12, 3, 3), rig=G, idle='still', states={'pouring': 'pour'}, random_start=False, ambient=30, contrast=30, solid=True)
p = L.piece()
for k in range(3):
    a = tau * k / 3 + .5; p.rope([(PX + 150 * C_(a), 4, PZ + 150 * S(a)), (PX + 118 * C_(a), 60, PZ + 118 * S(a)), (PX + 112 * C_(a), 180, PZ + 112 * S(a)), (PX + 132 * C_(a), SH - 8, PZ + 132 * S(a))], 12, IRON2, n=5)
for y_, r in ((SH - 8, 130), (96, 116)): p.rope([(PX + r * C_(tau * k / 12), y_, PZ + r * S(tau * k / 12)) for k in range(13)], 10, IRON, n=5)
lathe(p, PX, 4, PZ, [(0, 62), (12, 66), (40, 58), (58, 30), (64, 16)], [IRON, h(6, 5, 40), h(6, 5, 48), h(6, 5, 34)], n=10)
L.put(p, 'stand', 'Iron stand', box=(4, 12, 3, 3), ambient=30, contrast=30, solid=True)
p = L.flow(); p.part('flame', 'flame')
lathe(p, PX, 62, PZ, [(0, 10), (26, 24), (56, 17), (96, 2)], [h(3, 7, 40), h(6, 7, 56), h(9, 7, 80)], n=6); G = Rig('flame'); G.joint('flame', None, (PX, 62, PZ))
G.sampled('burn', lambda t: {'flame.scale': (1 + .12 * S(tau * t / 30), 1 + .2 * S(tau * t / 20 + 1), 1 + .12 * C_(tau * t / 30))}, 60, 4); L.put(p, 'flame', 'Lamp', box=(5, 13, 1, 1), rig=G, idle='burn', ambient=60, contrast=30, solid=False)
# a drop that hangs at the spout; when the pot is tipped it is a stream
def moved(name, k, p, rig, clip):
    """another state of a piece: another mesh that moves"""
    d_ = L.out / name / 'asset.json'; d = json.loads(d_.read_text()); cx, up, cz = L.moved[name]; p.P = [(a - cx, b - up, c - cz) for a, b, c in p.P]; p.done(rig).save(str(L.out / name / f'{k}.bin')); d.setdefault('states', {})[k] = {'models': [f'{k}.bin'], 'clips': {'idle': f'clips/{clip}'}}; d_.write_text(json.dumps(d))


# the stream and the milk come in the same change of the room as the pot and the jug and wait within their own clips: a live client builds the table anew at every change and throws away the one it was at
SX, SZ = TIP[0], TIP[2]; G = Rig('stream'); G.joint('tea', None, (SX + 8, TIP[1], SZ))
G.clip('run', 150, {t: {'tea.scale': (key(t, (0, .01), (27, .01), (30, 1), (93, 1), (108, .01)), key(t, (0, .01), (27, .01), (42, 1)), key(t, (0, .01), (27, .01), (30, 1), (93, 1), (108, .01)))} for t in range(0, 150, 3)}, hold=3, ease='hold', loop_frames=1)
p = L.flow(); p.part('tea', 'tea'); lathe(p, PX + 288 * Q, SH + 200 * Q, PZ, [(0, 1), (8, 7), (18, 5), (26, 1)], [TEAL, TEAL, TEA], n=5); L.put(p, 'stream', 'Tea', box=(9, 13, 1, 1), rig=G, idle=None, random_start=False, ambient=40, contrast=20, solid=False)
p = L.flow(); p.part('tea', 'tea'); top = TIP[1]; lathe(p, SX + 8, 0, SZ, [(254, 24), (272, 17), (316, 13), (top - 40, 15), (top + 2, 18)], [TEAL, TEA, TEAL, TEA], n=7); moved('stream', 'on', p, G, 'run')

# ---------------------------------------------------------------- the milk jug: tall, blue at the lip, and it can be tipped
JX, JZ = at(20.9, 18.3); TURN = math.radians(225)          # its lip looks south-west
def jug_mesh(p):
    p.part('jug', 'jug'); n = 14; lip = lambda k, r, u: 1 + (.34 * max(0, C_(tau * (k + .5) / n - TURN)) ** 6 if u > 250 else 0)
    rows = [(0, 60), (0, 92), (16, 98), (80, 122), (140, 120), (200, 92), (240, 82), (262, 88), (292, 104), (292, 92), (250, 72)]; cols = [CHINA3, CHINA3, CHINA2, CHINA, CHINA, CHINA, LINE, CHINA, CHINA, CHINA3]
    V = [[p.v(JX + r * lip(k, r, u) * C_(tau * (k + .5) / n), 5 + u + (14 * max(0, C_(tau * (k + .5) / n - TURN)) ** 6 if u > 280 else 0), JZ + r * lip(k, r, u) * S(tau * (k + .5) / n)) for k in range(n)] for u, r in rows]
    for j in range(len(V) - 1):
        for k in range(n): l = (k + 1) % n; p.quad(V[j][l], V[j][k], V[j + 1][k], V[j + 1][l], cols[j])
    m = p.v(JX, 255, JZ)
    for k in range(n): p.tri(V[-1][(k + 1) % n], V[-1][k], m, MILK)
    d = (-C_(TURN), -S(TURN)); p.rope([(JX + d[0] * a, 5 + u, JZ + d[1] * a) for a, u in ((88, 262), (140, 274), (176, 226), (172, 158), (112, 108))], 16, CHINA2, n=6)


p = L.flow(); jug_mesh(p); G = Rig('jug'); G.joint('jug', None, (JX + 90 * C_(TURN), 5, JZ + 90 * S(TURN))); G.sampled('still', lambda t: {}, 60, 30)
def lean(d):          # over toward its lip: a turn about the level line across it, whichever way the kit counts
    best = None
    for a in (d, -d):
        for b in (d, -d):
            q = {'jug': (a * abs(S(TURN)), 0, b * abs(C_(TURN)))}; w = G.world(q, 'jug', (JX, 297, JZ)); r = (w[0] - JX) * C_(TURN) + (w[2] - JZ) * S(TURN); best = max(best or (r, q), (r, q), key=lambda v: v[0])
    return best[1]
G.clip('tip', 120, {t: lean(key(t, (0, .01), (24, 62), (80, 66), (112, .01)) + (2 * S(t * .7) if 24 < t < 80 else 0)) for t in range(0, 120, 3)}, hold=3, ease='hold', loop_frames=1)
G.sampled('call', lambda t: lean(max(0, S(tau * t / 60)) * 9 * (1 if t < 120 else 0) + .01), 180, 3)          # it rocks on its foot and waits, and rocks again: he has asked for milk
L.put(p, 'jug', 'Milk jug', box=(20, 17, 2, 2), rig=G, idle='still', states={'pouring': 'tip', 'calling': 'call'}, random_start=False, ambient=30, contrast=30, solid=True)
MX, MZ = JX + 330 * C_(TURN), JZ + 330 * S(TURN)
def puddle(p, x, z, r, c, seed, y=6.5, n=16):
    q = random.Random(seed); m = p.v(x, y, z); V = [p.v(x + r * q.uniform(.72, 1.16) * C_(tau * k / n), y, z + r * q.uniform(.72, 1.16) * S(tau * k / n)) for k in range(n)]
    for k in range(n): p.tri(V[(k + 1) % n], V[k], m, c)
G = Rig('spill'); G.joint('milk', None, (MX, 6, MZ)); G.clip('spread', 120, {t: {'milk.scale': (key(t, (0, .05), (30, .05), (54, .8), (90, 1)), 1, key(t, (0, .05), (30, .05), (54, .8), (90, 1)))} for t in range(0, 120, 3)}, hold=3, ease='hold', loop_frames=1)
p = L.flow(); p.part('milk', 'milk'); puddle(p, MX, MZ, 14, MILK2, 3); L.put(p, 'spill', 'Milk', box=(18, 15, 2, 2), rig=G, idle=None, random_start=False, ambient=40, contrast=20, solid=False)
p = L.flow(); p.part('milk', 'milk'); puddle(p, MX, MZ, 170, MILK2, 4); puddle(p, MX, MZ, 140, MILK, 5, 7.5)
for a, d, r in ((3.6, 230, 28), (4.3, 260, 20), (2.9, 215, 18), (5.2, 220, 24)): puddle(p, MX + d * C_(a), MZ + d * S(a), r, MILK, int(d), n=8)
moved('spill', 'wet', p, G, 'spread')

# ---------------------------------------------------------------- the bowl of sugar, the lumps that fell beside it; a spoon; a plate with what is left of a biscuit
def lump(p, x, y, z, s, a): p.board((x, y, z), (s, s * .92, s), h(8, 1, 108), chamfer=6, turn=a, top=h(8, 0, 118))
p = L.piece(); BX, BZ = at(14.6, 19.3); lathe(p, BX, 5, BZ, [(0, 66), (12, 72), (60, 116), (120, 128), (138, 122), (150, 130), (150, 118), (118, 112)], [CHINA3, CHINA2, CHINA, LINE, CHINA, CHINA, CHINA3])
for x, y, z, a in ((-50, 96, -20, 20), (34, 100, -38, 50), (0, 104, 40, 10), (-8, 150, -4, 35), (62, 118, 30, 70), (-62, 118, 44, 5)): lump(p, BX + x, y, BZ + z, 62, a)
L.put(p, 'sugar', 'Sugar bowl', box=(13, 18, 3, 3), ambient=30, contrast=30, solid=True)
for i, (tx, ty, a) in enumerate(((11.5, 18.5, 24), (17.5, 19.5, 60), (22.4, 5.6, 12), (4.5, 5.5, 33))): p = L.piece(); lump(p, *[v for v in (at(tx, ty)[0], 5, at(tx, ty)[1])], 70, a); L.put(p, f'lump{i}', 'Sugar lump', box=(int(tx), int(ty), 1, 1), ambient=30, contrast=30, solid=True)
p = L.piece(); SIL, SIL2, SIL3 = h(34, 1, 62), h(34, 1, 48), h(34, 1, 78)
def spoon(p, tx, ty, deg, l=560):
    x, z = at(tx, ty); a = math.radians(deg); f = lambda u, v, y: p.v(x + u * C_(a) - v * S(a), y, z + u * S(a) + v * C_(a)); prof = [(0, 4, 26), (30, 15, 27), (120, 9, 26), (300, 10, 30), (l - 190, 12, 26), (l - 160, 34, 20), (l - 100, 62, 14), (l - 40, 50, 14), (l, 6, 22)]
    A = [[f(u, -w, y), f(u, 0, y + (9 if i < 5 else -8 if i < 8 else 0)), f(u, w, y), f(u, 0, 5 if i > 4 else y - 14)] for i, (u, w, y) in enumerate(prof)]
    for i in range(len(A) - 1):
        for k in range(4): m = (k + 1) % 4; p.quad(A[i][k], A[i][m], A[i + 1][m], A[i + 1][k], (SIL3, SIL, SIL2, SIL2)[k] if i < 5 else (SIL2, SIL3, SIL2, SIL2)[k])
spoon(p, 16.2, 3.7, 3); L.put(p, 'spoon', 'Teaspoon', box=(16, 3, 5, 1), ambient=30, contrast=40, solid=True)
p = L.piece(); DX, DZ = at(21.8, 13.0); lathe(p, DX, 5, DZ, [(0, 70), (6, 88), (18, 124), (30, 158), (34, 158), (24, 124), (16, 92)], [CHINA3, CHINA2, CHINA2, LINE, CHINA, CHINA2], n=18); m = p.v(DX, 20, DZ)
V = [p.v(DX + 92 * C_(tau * (k + .5) / 18), 21, DZ + 92 * S(tau * (k + .5) / 18)) for k in range(18)]
for k in range(18): p.tri(V[(k + 1) % 18], V[k], m, CHINA)
B, B2 = h(6, 5, 40), h(6, 5, 52); n = 13; O = [(DX - 8 + 92 * C_(a), DZ + 92 * S(a)) for a in [tau * (.12 + .74 * i / n) for i in range(n + 1)]] + [(DX + 26, DZ - 34), (DX + 6, DZ - 8), (DX + 30, DZ + 18)]
lo, hi = [p.v(x, 24, z) for x, z in O], [p.v(x, 48, z) for x, z in O]; m = p.v(DX - 24, 52, DZ)
for k in range(len(O)): l_ = (k + 1) % len(O); p.quad(lo[l_], lo[k], hi[k], hi[l_], B); p.tri(hi[l_], hi[k], m, B2)
for a, r in ((2.2, 52), (3.1, 60), (4., 50), (3.2, 24), (2.6, 78), (3.7, 80)): p.board((DX - 16 + r * C_(a), 48, DZ + r * S(a)), (11, 3, 11), h(5, 5, 28), turn=40 * a)
L.put(p, 'plate', 'Biscuit', box=(21, 12, 2, 2), ambient=30, contrast=30, solid=True)

# ---------------------------------------------------------------- a card, folded to stand: how he asked
FONT = {'T': ('#####', '..#..', '..#..', '..#..', '..#..', '..#..', '..#..'), 'E': ('#####', '#....', '#....', '####.', '#....', '#....', '#####'), 'A': ('.###.', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'), 'P': ('####.', '#...#', '#...#', '####.', '#....', '#....', '#....'),
        'L': ('#....', '#....', '#....', '#....', '#....', '#....', '#####'), 'S': ('.####', '#....', '#....', '.###.', '....#', '....#', '####.'), ',': ('.....', '.....', '.....', '.....', '..##.', '...#.', '..#..')}
p = L.piece(); KX, KZ = at(5.7, 8.6); CARD, CARD2, YEL, INK = h(8, 1, 106), h(8, 1, 84), h(8, 3, 88), h(4, 3, 14); kw, kh, sl = 178, 232, .34          # half width, height, how far each leaf leans
face = lambda u, v, o=0: (KX + u, 5 + v * math.cos(sl), KZ - (kh - v) * S(sl) - o)          # v up the front leaf
for sg in (-1, 1): p.plate([(KX - kw, 5, KZ + sg * kh * S(sl)), (KX + kw, 5, KZ + sg * kh * S(sl)), (KX + kw, 5 + kh * C_(sl), KZ), (KX - kw, 5 + kh * C_(sl), KZ)], 5, CARD if sg < 0 else CARD2, edge=5, side=YEL, out=(0, .3, sg))
def write(word, v0, px):          # letters of little squares, joined along each row
    W_ = sum((3 if ch == ',' else 6) * px for ch in word) - px; u = -W_ / 2
    for ch in word:
        for r_, line in enumerate(FONT[ch]):
            c0 = None
            for c in range(6):
                on = c < 5 and line[c] == '#'
                if on and c0 is None: c0 = c
                if not on and c0 is not None:
                    a, b, lo_, hi_ = u + c0 * px, u + c * px, v0 + (6 - r_) * px, v0 + (7 - r_) * px + .6; v = [p.v(*face(*q, 9)) for q in ((a, lo_), (b, lo_), (b, hi_), (a, hi_))]; p.quad(v[0], v[1], v[2], v[3], INK); p.quad(v[3], v[2], v[1], v[0], INK); c0 = None
        u += (3 if ch == ',' else 6) * px
write('TEA,', 128, 11); write('PLEASE', 36, 9)
L.put(p, 'card', 'Card', box=(4, 8, 3, 1), ambient=40, contrast=20, solid=True)

# ---------------------------------------------------------------- the cloth the pot stands on, white with two blue lines, hanging over the edge
p = L.piece(); c0, c1, r0, r1 = 3, 9, 10.6, 17.2
def cl(tx, ty):
    x, z = at(tx, ty); over = max(0, land.X0 - .32 - tx); return (at(land.X0 - .34 - .12 * over, ty)[0] if over else x, 6.5 + 1.6 * S(tx * 2.1 + ty) - over * 128 * (1 + .12 * S(ty * 2.4)), z)
nx, ny = 11, 13; V = [[p.v(*cl(-.4 + (c1 + .4) * i / nx - 0, r0 + (r1 - r0) * j / ny)) for j in range(ny + 1)] for i in range(nx + 1)]
for i in range(nx):
    for j in range(ny): c = BLUE if j in (1, ny - 2) or i == nx - 1 and False else CLOTH if i not in (3, 7) else CLOTH2; p.quad(V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j], c)
L.put(p, 'cloth', 'Tablecloth', box=(3, 10, 6, 7), ambient=30, contrast=20, solid=False)

# ---------------------------------------------------------------- a chair is drawn up to it, on the far side. Nobody sits there
p = L.piece(); CW, CW2, CW3 = h(5, 4, 25), h(5, 4, 19), h(5, 4, 31); (cx, cz) = at(13.4, 23.4); wd = 560
for sg in (-1, 1):
    p.beam((cx + sg * wd, -420, cz - 40), (cx + sg * wd, 330, cz), 84, 84, CW, chamfer=14); p.beam((cx + sg * wd, 330, cz), (cx + sg * (wd - 26), 900, cz + 70), 80, 74, CW, chamfer=14, taper=.86)
    p.turned((cx + sg * (wd - 26), 896, cz + 70), [(0, 40), (16, 52), (46, 60), (78, 44), (92, 12)], CW3, n=8)
for y_, k, hh in ((250, 0, 92), (520, 24, 84), (800, 56, 150)):          # rails, the top one bowed
    n = 6
    for i in range(n):
        q = lambda s_: (cx + (wd - 20) * (2 * s_ - 1), y_ + (46 * math.sin(math.pi * s_) if y_ > 700 else 0), cz + k + 26 * math.sin(math.pi * s_)); p.beam(q(i / n), q((i + 1) / n), 44, hh, CW if (i + (y_ > 700)) % 2 else CW3, chamfer=8)
for i in range(5): x_ = cx + (i - 2) * 190; p.beam((x_, 270, cz + 20), (x_, 800, cz + 74), 88, 30, CW2 if i % 2 else CW, chamfer=5)
L.put(p, 'chair', 'Chair', box=(13, 20, 1, 1), ambient=30, contrast=30, solid=False)

# ---------------------------------------------------------------- how one comes up: a ladder of people's size against the south edge
p = L.piece(); x, z = at(13.5, 3.0)
for sx in (-1, 1): p.beam((x + sx * 34, -420, z - 170), (x + sx * 30, 78, z - 14), 11, 11, h(6, 4, 34), chamfer=2)
for i in range(11): u = i / 10.5; p.beam((x - 36, -400 + 470 * u, z - 164 + 148 * u), (x + 36, -400 + 470 * u, z - 164 + 148 * u), 8, 8, h(6, 4, 40))
L.put(p, 'ladder', 'Ladder', box=(13, 3, 1, 1), ambient=30, contrast=30, solid=False)

# ---------------------------------------------------------------- the hill: tea in rows along the steps, as it is planted. Ours: a clipped cushion, a tile long
def bush(seed):          # drawn on the room's middle tile, and only the rows below stand
    q = random.Random(seed); p = L.piece(); G1, G2, G3, YG = h(18, 5, 22), h(18, 5, 28), h(19, 5, 17), h(16, 5, 38); n = 6; prof = [(-58, 6), (-60, 44), (-36, 74), (0, 82), (36, 74), (60, 44), (58, 6)]
    V = [[p.v(-66 + 132 * i / 4 + q.uniform(-5, 5) * (0 < i < 4), u + q.uniform(-7, 7) * (0 < k < 6), z + q.uniform(-6, 6)) for k, (z, u) in enumerate(prof)] for i in range(5)]
    for i in range(4):
        for k in range(n): c = (G3, G1, G2, G2, G1, G3)[k] if q.random() < .78 else (G1, G2, YG, YG, G2, G1)[k]; p.quad(V[i][k], V[i][k + 1], V[i + 1][k + 1], V[i + 1][k], c)
    for i in (0, 4): m = p.v(V and p.P[V[i][3]][0], 40, 0); [p.tri(V[i][k], V[i][k + 1], m, G3) if i else p.tri(V[i][k + 1], V[i][k], m, G3) for k in range(n)]
    return p
for k in range(3): L.put(bush(k), f'bush{k}', 'Tea bush', box=(13, 13, 1, 1), ambient=20, contrast=30)
rows0 = [r for r in L.rows if 'bush' in r['use']]; L.rows[:] = [r for r in L.rows if 'bush' not in r['use']]; more = []
for x in range(-13, 40):
    for y_ in range(-13, 40):
        d = land.off(x + .5, y_ + .5); f = (d - 2.2) % 3.
        if d < 2.2 or d > 15.5: continue
        if 1.0 <= f < 2.0 and R.random() < .97 and not (abs(x - 13) <= 1 and y_ < 3): cx = max(land.X0 - x - .5, x + .5 - land.X1, 0); cy = max(land.Y0 - y_ - .5, y_ + .5 - land.Y1, 0); more.append(dict(use=f'pieces/bush{R.randrange(3)}', at=[x, y_], rot=1 if cx > cy else 0))
print(len(more), 'bushes')

# ---------------------------------------------------------------- mist lying between the rows
p = L.flow(); q = random.Random(4)
for i in range(18):
    a = q.uniform(0, tau); r = q.uniform(17, 22); x, z = at(13.5 + r * C_(a), 12 + r * S(a)); y = q.uniform(60, 130); n = 11; w, k = q.uniform(330, 600), q.uniform(120, 230); m = p.v(x, y + 34, z)
    for f_, al in ((.55, 206), (.8, 222), (1, 236)):          # three thin veils, each a little wider: no edge to be seen
        V = [p.v(x + w * f_ * C_(tau * j / n) * q.uniform(.85, 1.1), y + 34 * (1 - f_), z + k * f_ * S(tau * j / n) * q.uniform(.85, 1.1)) for j in range(n)]
        for j in range(n): n0 = len(p.F); p.tri(V[(j + 1) % n], V[j], m, h(20, 0, 112)); p.alpha[n0:] = [al] * (len(p.F) - n0)
        m = p.v(x, y + 34 - 8 * f_, z)
L.scatter(p, 'mist', 'Mist', cell=12, ambient=60, contrast=10, solid=False)
own = {tuple(r['at']) for r in L.rows}; more = [r for r in more if tuple(r['at']) not in own]          # two that begin on one tile: a server keeps one of them

WHEN = {'wake': [[0, 'pieces/pot', 'pouring'], [0, 'pieces/stream', 'on']],
        'ask': [[0, 'pieces/jug', 'calling']],
        'milk': [[0, 'pieces/jug', 'pouring'], [0, 'pieces/spill', 'wet']]}
L.save('The Long Steep', land='land.py', when=WHEN, more=more + land.tufts, floor_tiles=9, look_at=[13.5, 12.5], actors=[{'use': '../boss/cold', 'at': [11, 11], 'angle': 512}], players=[{'at': [12, 5], 'angle': 1024}])
