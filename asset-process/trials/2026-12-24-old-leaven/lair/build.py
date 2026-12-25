"""The Old Bakehouse, second round: the yard of a bakery laid the game's way, and an oven that breathes. osrs.py run build.py writes pieces/ and ensemble.json."""
import shutil, math, random, sys, pathlib, os, json
os.chdir(pathlib.Path(__file__).resolve().parent); sys.path.insert(0, '.')
import numpy as np
from osrskit.lair import Lair
from osrskit.rig import Rig, key
from osrskit.colour import hsl as h
from osrskit import ground
from yard import paved, MID, KEEP

shutil.rmtree('pieces', ignore_errors=True)
L = Lair(27, light=(30, 30)); R = random.Random(5); T = 128; tau = math.tau; S = math.sin; C_ = math.cos
BRICK = (h(3, 4, 30), h(3, 4, 34), h(4, 4, 27), h(3, 3, 37), h(4, 3, 32)); MORTAR, SOOT, STONE, STONE2, ASH = h(5, 2, 18), h(4, 2, 7), h(7, 1, 44), h(7, 1, 36), h(7, 1, 54)
WOOD, WOOD2, WOOD3, IRON, IRON2 = h(5, 4, 28), h(5, 4, 20), h(6, 4, 36), h(34, 1, 18), h(34, 1, 28)
FLAME, FLAME2, FLAME3, EMBER, EMBER2 = h(4, 7, 48), h(7, 7, 60), h(10, 7, 80), h(2, 6, 30), h(3, 7, 40)
at = lambda tx, ty: ((tx - 13.5) * T, (ty - 13.5) * T)          # tiles from the south-west corner -> units from the middle
OX, ZF = at(13.0, 21.0); W, M0, M1 = 158, 96, 232          # the oven's middle and front; its mouth: half width, sill, spring of the arch
arch = lambda w, top, n=8, flat=.8: [(-w * C_(math.pi * i / n), top + w * flat * S(math.pi * i / n)) for i in range(n + 1)]


def forms(name, k, p, rig=None, clip=None):
    """another state of a piece: another mesh, another clip, or both"""
    f = pathlib.Path(L.out) / name; d = json.loads((f / 'asset.json').read_text()); q = d.setdefault('states', {}).setdefault(k, {})
    if p is not None:
        cx, up, cz = L.moved[name]; p.P = [(a - cx, b - up, c - cz) for a, b, c in p.P]
        m = p.done(rig) if rig else p.finish(quiet=True); m.save(str(f / f'{k}.bin')); q['models'] = [f'{k}.bin']
    if clip: q['clips'] = {'idle': f'clips/{clip}'}
    (f / 'asset.json').write_text(json.dumps(d))


# ================================================================ the oven. A brick front with a mouth and two flues above it, a dome behind that rises and sinks
def loaf(p, x, y, z, r, seed=0):
    """one of the day's: round, brown, with the rings of the basket in flour. He is one of these that never went in"""
    C = (h(5, 6, 30), h(6, 6, 42), h(8, 2, 86), h(5, 6, 34), h(8, 2, 92)); rows = [(0, .82), (.28, 1.), (.55, .88), (.74, .6), (.86, .3)]
    V = [[p.v(x + r * q * C_(tau * k / 8 + seed), y + u * r, z + r * q * S(tau * k / 8 + seed)) for k in range(8)] for u, q in rows]
    for j in range(4):
        for k in range(8): l = (k + 1) % 8; p.quad(V[j][l], V[j][k], V[j + 1][k], V[j + 1][l], C[j])
    t = p.v(x, y + .9 * r, z)
    for k in range(8): p.tri(V[4][(k + 1) % 8], V[4][k], t, C[4])


def long_loaf(p, x, y, z, r, seed=0):
    """a bloomer: golden, three slanting cuts"""
    G1, G2, CUT = h(6, 6, 46), h(5, 6, 34), h(8, 3, 88); rows = [(-1.75, .35), (-1.35, .8), (-.5, 1.), (.5, 1.), (1.35, .8), (1.75, .35)]; V = [[p.v(x + a * r, y + r * .75 * q * (1 + C_(tau * k / 7)) * .62, z + r * .8 * q * S(tau * k / 7)) for k in range(7)] for a, q in rows]
    for j in range(5):
        for k in range(7): l = (k + 1) % 7; p.quad(V[j][k], V[j][l], V[j + 1][l], V[j + 1][k], G1 if k in (0, 6) else G2)
    for a in (-.85, 0, .85): p.pane([(x + (a - .28) * r, y + r * .95, z + .5 * r), (x + (a - .06) * r, y + r * .97, z + .5 * r), (x + (a + .3) * r, y + r * .97, z - .5 * r), (x + (a + .08) * r, y + r * .95, z - .5 * r)], CUT)


def front():
    p = L.piece(); rr = random.Random(3); steps = ((0, 400, 400), (400, 540, 300), (540, 640, 170))          # from, to, half width: a stepped gable
    wide = lambda y: next((w for a, b, w in steps if a <= y < b), 170)
    def hole(x, y):
        if abs(x) < W + 34 and y < M1 + 10 or math.hypot(x, (y - M1) / .8) < W + 36 and y >= M1: return True
        return min(math.hypot(x - 172, y - 452), math.hypot(x + 172, y - 452)) < 54
    for a, b, w in steps:          # the wall behind the bricks: the joints
        for sx in (-1, 1): p.board((OX + sx * (w + (W if a < 400 else 0)) / 2, a, ZF + 34), (w - W if a < 400 else w, b - a, 58), MORTAR)
    p.board((OX, M1 + W * .8, ZF + 40), (2 * W, 400 - M1 - W * .8, 50), MORTAR)
    y, j = 0, 0
    while y < 632:
        H = 40; w = wide(y + 20); n = round(2 * w / 88); off = .5 * (j % 2)
        for i in range(-1, n + 1):
            x0, x1 = max(-w, -w + (i + off) * 2 * w / n), min(w, -w + (i + 1 + off) * 2 * w / n); xm, ym = (x0 + x1) / 2, y + H / 2
            if x1 - x0 < 16 or hole(xm, ym): continue
            c = STONE2 if y < 80 else BRICK[(i * 3 + j * 2 + rr.randrange(2)) % 5]
            if y > M1 + 60 and abs(xm) < 120 or min(math.hypot(xm - 172, ym - 520), math.hypot(xm + 172, ym - 520)) < 80 and rr.random() < .8: c = (h(4, 2, 17), h(4, 3, 21), h(4, 2, 14))[rr.randrange(3)]          # a hundred years of soot
            p.plate([(OX + x0, y, ZF + 5), (OX + x1, y, ZF + 5), (OX + x1, y + H, ZF + 5), (OX + x0, y + H, ZF + 5)], 8 + rr.uniform(-2, 3), c, joint=2.5, edge=3, out=(0, 0, -1))
        y += H; j += 1
    for a, b, w in steps:          # a coping on each step
        inner = {400: 300, 540: 170, 640: 0}[b]
        for sx in (-1, 1): m = (w + inner) / 2; p.board((OX + sx * m, b, ZF + 30), (w - inner + 22, 22, 92), STONE, chamfer=6)
    A = arch(W + 4, M1, 9); B = arch(W + 46, M1, 9)          # the arch of long stones, a keystone, its two jambs
    for i in range(9):
        q = [(OX + x, y_, ZF - 6) for x, y_ in (A[i], A[i + 1], B[i + 1], B[i])]; p.plate(q, 26 if i != 4 else 38, STONE if i % 2 else STONE2, joint=3, edge=6, out=(0, 0, -1))
    for sx in (-1, 1):
        for i, (lo, hi) in enumerate(((0, 60), (60, 118), (118, 176), (176, 232))):
            x0, x1 = sorted((OX + sx * (W + 4), OX + sx * (W + 46 + 10 * (i % 2)))); p.plate([(x0, lo, ZF - 6), (x1, lo, ZF - 6), (x1, hi, ZF - 6), (x0, hi, ZF - 6)], 26, STONE2 if i % 2 else STONE, joint=3, edge=6, out=(0, 0, -1))
        ring = [(OX + sx * 172 + r * C_(tau * k / 10), 452 + r * S(tau * k / 10)) for r in (36, 60) for k in range(10)]          # a flue, ringed with stone
        for k in range(10):
            l = (k + 1) % 10; p.plate([(*ring[k], ZF - 2), (*ring[l], ZF - 2), (*ring[10 + l], ZF - 2), (*ring[10 + k], ZF - 2)], 12, STONE if k % 2 else STONE2, joint=2, edge=3, out=(0, 0, -1))
        c = p.v(OX + sx * 172, 452, ZF + 2); v = [p.v(*ring[k], ZF + 2) for k in range(10)]
        for k in range(10): p.tri(c, v[k], v[(k + 1) % 10], SOOT); p.tri(c, v[(k + 1) % 10], v[k], SOOT)
        for i in range(3): p.board((OX + sx * 428, i * 118, ZF + 60), (84 - i * 14, 116, 150 - i * 34), STONE2 if i % 2 else STONE, chamfer=8)          # buttresses
    p.board((OX, 70, ZF - 40), (2 * W + 110, 26, 88), STONE, chamfer=8, top=ASH); p.board((OX, 0, ZF - 30), (2 * W + 60, 70, 60), STONE2, chamfer=4)
    # the throat
    P0 = [(-W + 2, M0), *arch(W - 2, M1, 8), (W - 2, M0)]; f, b = [p.v(OX + x, y_, ZF + 8) for x, y_ in P0], [p.v(OX + x * .8, y_ * .96, ZF + 170) for x, y_ in P0]; m = p.v(OX, 200, ZF + 172)
    for i in range(len(f) - 1): p.quad(f[i], f[i + 1], b[i + 1], b[i], SOOT); p.quad(f[i], b[i], b[i + 1], f[i + 1], SOOT); p.tri(m, b[i + 1], b[i], EMBER); p.tri(m, b[i], b[i + 1], EMBER)
    p.board((OX, M0 - 12, ZF + 80), (2 * W, 12, 170), SOOT)
    # the shelf of the day's first loaves over the arch
    p.board((OX, 384, ZF - 26), (300, 12, 66), WOOD3, chamfer=3)
    for x in (-104, 104): loaf(p, OX + x, 396, ZF - 28, 40, x)
    long_loaf(p, OX, 396, ZF - 28, 34)
    K_ = [((3.3 - .4 * t_ * t_) * S(t_) * 21, 566 - (2.5 - .3 * t_ * t_) * C_(t_) * 21) for t_ in [-4 + 8 * i / 30 for i in range(31)]]; p.rope([(OX + x, y, ZF - 14) for x, y in K_], 9, h(6, 6, 46), n=5)          # a pretzel on the gable: a baker's sign
    return p


RX, RZ, HY, DZ = 390, 300, 640, ZF + 330


def dome(joints):
    p = L.flow(); p.part('dome', 'dome'); rows, n = 10, 20
    def D(a, t, g=0.): r = C_(t * math.pi / 2 * .88); return OX + (RX + g) * r * S(a), 40 + (HY - 40) * S(t * math.pi / 2) ** .9 + g * .5, DZ - (RZ + g) * r * C_(a)
    core = [[p.v(*D(tau * k / n, j / rows, -3)) for k in range(n)] for j in range(rows + 1)]; tip = p.v(OX, HY + 4, DZ)
    for j in range(rows):
        for k in range(n):
            if min(k, n - 1 - k) >= 3 or j > 5: p.quad(core[j][k], core[j][(k + 1) % n], core[j + 1][(k + 1) % n], core[j + 1][k], joints)          # open behind the mouth
    for k in range(n): p.tri(core[rows][k], core[rows][(k + 1) % n], tip, BRICK[k % 5])
    for j in range(rows):
        m = max(9, int(24 * C_(j / rows * math.pi / 2 * .8)))
        for k in range(m):
            a0, a1 = tau * (k + .5 * (j % 2)) / m, tau * (k + 1 + .5 * (j % 2)) / m
            if j <= 5 and C_((a0 + a1) / 2) > .6: continue
            p.plate([D(a0, j / rows, 2), D(a1, j / rows, 2), D(a1, (j + 1) / rows, 2), D(a0, (j + 1) / rows, 2)], 9, BRICK[(k * 3 + j) % 5], joint=4.5, edge=3)
    for t0, t1 in ((.30, .36), (.64, .71)):          # two iron bands that hold it together
        A, B = [[p.v(*D(tau * k / 28, t, 17)) for k in range(28)] for t in (t0, t1)]
        for k in range(28):
            if C_(tau * (k + .5) / 28) < .55: p.quad(A[k], A[(k + 1) % 28], B[(k + 1) % 28], B[k], IRON2)
    return p


L.put(front(), 'oven', 'Great oven', box=(10, 21, 6, 2), ambient=30, contrast=30, solid=True)
G = Rig('dome'); G.joint('dome', None, (OX, 0, DZ)); breath = lambda a, b, q: {'dome.scale': (1 + a * q, 1 + b * q, 1 + a * q)}
G.sampled('breathe', lambda t: breath(.012, .03, S(tau * t / 240)), 240, 8); G.sampled('pant', lambda t: breath(.02, .045, S(tau * t / 120)), 120, 6)
heave = lambda t: key(t, (0, -.3), (24, -.9), (42, 1.2), (60, .8), (150, .9), (209, .1)) + (.22 * S(t * 1.1) if 40 < t < 160 else 0)
G.clip('roar', 210, {t: breath(.06, .11, heave(t)) for t in range(0, 210, 3)}, hold=[3] * 70, ease='hold')
L.put(dome(MORTAR), 'dome', 'Great oven', box=(10, 23, 6, 3), rig=G, idle='breathe', random_start=False, ambient=30, contrast=30, solid=True)
forms('dome', 'roaring', dome(EMBER2), G, 'roar'); forms('dome', 'hot', dome(EMBER), G, 'pant')


def stacks():
    p = L.piece()
    for sx, top in ((-1, 900), (1, 820)):
        x, z = OX + sx * 318, ZF + 420; y = 0; i = 0
        while y < top: w = 124 - 26 * y / top; p.board((x + (i % 2) * 3, y, z), (w, 58, w), BRICK[(i * 2 + (sx > 0)) % 5] if y > 130 else STONE2, chamfer=4); y += 60; i += 1
        p.board((x, y, z), (128, 24, 128), STONE, chamfer=8, top=SOOT); p.turned((x, y + 24, z), [(0, 40), (12, 46), (60, 36), (64, 30)], h(4, 4, 26), n=8)
    return p


L.put(stacks(), 'stacks', 'Chimneys', box=(9, 24, 8, 1), ambient=30, contrast=30, solid=True)


# ---------------------------------------------------------------- its two iron doors: ajar, so that the glow breathes between them; thrown open when somebody turns the wheel
def doors():
    p = L.flow(); n = 6
    for sx, lb in ((-1, 'L'), (1, 'R')):
        p.part('door' + lb, lb); rim = [(sx * 5, M0 - 2)] + [(sx * max(5, W * S(math.pi / 2 * i / n)), M1 + W * .8 * C_(math.pi / 2 * i / n)) for i in range(n + 1)] + [(sx * W, M0 - 2)]
        q = [(OX + x, y, ZF - 16) for x, y in rim]; q = q if sx < 0 else q[::-1]; p.plate(q, 12, IRON, joint=2, edge=4, side=IRON2, out=(0, 0, -1)); p.pane([(x, y, ZF - 14) for x, y, _ in q], IRON, look=(0, 0, 1))
        for y in (128, 236):
            x0, x1 = sorted((OX + sx * 16, OX + sx * (W - 6))); p.plate([(x0, y, ZF - 28), (x1, y, ZF - 28), (x1, y + 22, ZF - 28), (x0, y + 22, ZF - 28)], 7, IRON2, edge=3, out=(0, 0, -1))
        p.rope([(OX + sx * 34 + 15 * C_(tau * i / 8), 196 + 18 * S(tau * i / 8), ZF - 42) for i in range(9)], 4, h(6, 4, 40), n=4)
    return p


D_ = Rig('doors'); D_.joint('L', None, (OX - W, 0, ZF - 8)); D_.joint('R', None, (OX + W, 0, ZF - 8))
SG = 1          # which way the leaves turn
rt = lambda t, u: 9 + 9 * max(0, S(tau * t / 16 + u)) * (1 if t % 48 < 32 else .25)          # somebody behind them wants out: two knocks and a breath
D_.sampled('rattle', lambda t: {'L': (0, SG * rt(t, 0), 0), 'R': (0, -SG * rt(t, 1.4), 0)}, 48, 2)
D_.sampled('stood', lambda t: {'L': (0, 115, 0), 'R': (0, -115, 0)}, 60, 60); D_.sampled('ajar', lambda t: {'L': (0, SG * (6 + 4 * S(tau * t / 240)), 0), 'R': (0, -SG * (6 + 4 * S(tau * t / 240 + .3)), 0)}, 240, 8)
sw = lambda t: key(t, (0, 5), (9, 0), (24, 124), (33, 108), (42, 118), (60, 115))
D_.clip('swing', 60, {t: {'L': (0, SG * sw(t), 0), 'R': (0, -SG * sw(max(0, t - 3)), 0)} for t in range(0, 60, 3)}, hold=[3] * 20, ease='hold', loop_frames=1)
L.put(doors(), 'doors', 'Oven doors', box=(12, 20, 2, 1), rig=D_, idle='ajar', states={'open': 'swing', 'wide': 'stood', 'rattle': 'rattle'}, random_start=False, ambient=30, contrast=20, solid=False)


# ---------------------------------------------------------------- its fire, the two flues that light up, the breath out of the chimneys, the tongue it puts out
def fire(big):
    p = L.flow(); zf = ZF + 70; rr = random.Random(9); p.part('bed', 'bed')
    for i in range(30):
        x = OX - 138 + (i % 15) * 19 + rr.uniform(-7, 7); z = zf + (i // 15) * 34 + rr.uniform(-8, 8); a, b, c, d = p.v(x - 17, M0, z), p.v(x + 17, M0, z), p.v(x, M0, z + 18), p.v(x + rr.uniform(-5, 5), M0 + 14 + rr.uniform(0, 12), z + 4)
        col = (EMBER, FLAME, EMBER2, FLAME2)[i % 4]; p.tri(a, b, d, col); p.tri(b, c, d, col); p.tri(c, a, d, EMBER); p.tri(a, d, b, col)
    for i in range(9):
        p.part(f'f{i}', f'f{i % 3}'); x = OX - 118 + 236 * i / 8 + rr.uniform(-8, 8); ht = rr.uniform(150, 235) if big else rr.uniform(80, 130)
        p.tongue((x, M0 + 2, zf + 20), (x + rr.uniform(-26, 26), M0 + ht, zf - (30 if big else 0)), 34 if big else 24, [FLAME, FLAME2, FLAME3], n=5, bend=(rr.uniform(-18, 18), 0, 0))
    return p


F = Rig('fire'); F.joint('bed', None, (OX, M0, ZF + 70))
for i in range(3): F.joint(f'f{i}', None, (OX, M0, ZF + 90))
F.sampled('burn', lambda t: {f'f{i}.scale': (1, 1 + .22 * S(tau * t / 40 + i * 2.1) + .12 * S(tau * t / 20 + i), 1) for i in range(3)}, 40, 4)
L.put(fire(False), 'fire', 'Oven fire', box=(13, 21, 1, 1), rig=F, idle='burn', ambient=70, contrast=10, solid=False); forms('fire', 'hot', fire(True), F, 'burn')


def eyes():
    p = L.flow(); p.part('eyes', 'eyes')
    for sx in (-1, 1):
        for r, c, z in ((35, FLAME, ZF - 4), (22, FLAME2, ZF - 8), (10, FLAME3, ZF - 12)):
            m = p.v(OX + sx * 172, 452, z); v = [p.v(OX + sx * 172 + r * C_(tau * k / 10), 452 + r * S(tau * k / 10), z) for k in range(10)]
            for k in range(10): p.tri(m, v[(k + 1) % 10], v[k], c); p.tri(m, v[k], v[(k + 1) % 10], c)
        for k in range(3): p.tongue((OX + sx * 172 + (k - 1) * 16, 462, ZF - 6), (OX + sx * 186 + (k - 1) * 26, 540 + 18 * (k == 1), ZF - 22), 13, [FLAME, FLAME2, FLAME3], n=4)
    return p


def hidden(name, key_, p, box, rig, clip, glows=(), **spec):
    """a piece that is not there until its moment"""
    b = L.flow()
    for i, (j, g) in enumerate(zip(rig.J, glows or [None] * len(rig.J))):
        b.part('n', j)
        if g: b.glow(g, 254)
        b.tri(b.v(OX + i, 0, ZF), b.v(OX + 2 + i, 0, ZF), b.v(OX + i, 0, ZF + 2), SOOT, 254)
    L.put(b, name, name, box=box, rig=rig, idle=None, solid=False, **spec); forms(name, key_, p, rig, clip)


Y = Rig('eyes'); Y.joint('eyes', None, (OX, 452, ZF)); Y.sampled('lit', lambda t: {'eyes.scale': (1, 1 + .06 * S(tau * t / 30), 1)}, 30, 3)
hidden('eyes', 'lit', eyes(), (11, 22, 1, 1), Y, 'lit', ambient=70, contrast=10)

PU, POTS = 5, ((OX - 318, 960), (OX + 318, 900))


def smoke(cols):
    p = L.flow()
    for q, (x, y) in enumerate(POTS):
        for i in range(PU):
            p.part(f's{q}{i}', f's{q}{i}').glow(f's{q}{i}', 120)
            for dx, dy, dz, r in ((0, 0, 0, 44), (34, 14, 10, 32), (-28, 20, -8, 30)): p.blob((x + dx, y + dy, ZF + 420 + dz), r, list(cols), n=6, squash=.85)
    return p


K = Rig('smoke')
for q, (x, y) in enumerate(POTS):
    for i in range(PU): K.joint(f's{q}{i}', None, (x, y, ZF + 420))


def puff(T_, high):
    def f(t):
        d = {}
        for q in range(2):
            for i in range(PU):
                u = (t / T_ + i / PU + .13 * q) % 1; s = .35 + 1.5 * u; d[f's{q}{i}.scale'] = (s, s, s); d[f's{q}{i}.move'] = (110 * u * u + 14 * S(u * 9 + i), high * u, 40 * u); d[f's{q}{i}.fade'] = key(u, (0, 1), (.08, 0), (.45, .3), (1, 1))
        return d
    return f


K.sampled('drift', puff(480, 380), 480, 8); K.sampled('belch', puff(180, 560), 180, 5)
L.put(smoke((h(6, 1, 58), h(6, 1, 48), h(6, 1, 40))), 'smoke', 'Smoke', box=(9, 25, 1, 1), rig=K, idle='drift', random_start=False, ambient=50, contrast=10, solid=False)
forms('smoke', 'black', smoke((h(4, 1, 22), h(4, 1, 16), h(2, 4, 24))), K, 'belch')


def lick():
    p = L.flow(); rr = random.Random(2)
    for i in range(15):
        p.part(f'j{i}', f'j{i % 5}').glow(f'j{i % 5}', 20); x = OX + rr.uniform(-110, 110); long = rr.uniform(620, 1010) if i % 3 else rr.uniform(300, 520); w = rr.uniform(34, 60)
        p.tongue((x, 180 + rr.uniform(-50, 70), ZF + 30), (OX + (x - OX) * 1.7 + rr.uniform(-60, 60), 150 + rr.uniform(-40, 130), ZF - long), w, [EMBER2, FLAME, FLAME2, FLAME3][i % 2:i % 2 + 3], n=6, bend=(rr.uniform(-60, 60), rr.uniform(20, 110), 0))
    return p


J = Rig('lick')
for i in range(5): J.joint(f'j{i}', None, (OX, 190, ZF))


def licks(t):
    d = {}
    for i in range(5):
        u = key(t, (0, .04), (15 + 2 * i, .06), (33 + 3 * i, 1.08), (96, 1.), (120, .5), (141, .05)); w = 1 + .12 * S(t * .5 + i * 1.7)
        d[f'j{i}.scale'] = (min(1.1, .5 + u * .6) * w, min(1.1, .4 + u * .7) * (2 - w), max(.03, u * (1 + .07 * S(t * .7 + i)))); d[f'j{i}.fade'] = key(t, (0, 1), (15 + 2 * i, 1), (20 + 2 * i, 0), (108, .1), (141, 1))
    return d


J.clip('lick', 144, {t: licks(t) for t in range(0, 144, 3)}, hold=[3] * 48, ease='hold', loop_frames=1)
hidden('lick', 'out', lick(), (13, 20, 1, 1), J, 'lick', [f'j{i}' for i in range(5)], ambient=70, contrast=10)


# ---------------------------------------------------------------- the wheel that opens it. When the dough has closed it is what the fight wants next: it glows and jerks to and fro on its hub, the doors rattle
def wheel(hot=False):
    RIM, SPOKE = (h(5, 7, 58), h(8, 7, 72)) if hot else (h(3, 5, 34), IRON2)
    p = L.flow(); p.part('post', 'post'); x, z = at(17.5, 20.5); p.board((x, 0, z), (56, 16, 56), STONE2, chamfer=5); p.beam((x, 10, z), (x, 176, z), 24, 24, WOOD2, chamfer=4); c = (x, 160, z - 22)
    p.part('rim', 'rim'); p.rope([(c[0] + 52 * C_(tau * k / 12), c[1] + 52 * S(tau * k / 12), c[2]) for k in range(13)], 8 if hot else 7, RIM, n=5)
    for k in range(3): a = math.pi * k / 3; p.beam((c[0] - 50 * C_(a), c[1] - 50 * S(a), c[2]), (c[0] + 50 * C_(a), c[1] + 50 * S(a), c[2]), 9, 9, SPOKE)
    p.part('post', 'post')
    p.beam((x, 160, z - 34), (x, 160, z + 10), 16, 16, IRON); a, b = np.array((x - 6, 178., z + 8)), np.array((OX + W + 30, 330., ZF - 14))          # the chain to the doors
    pt = lambda u: tuple(a + (b - a) * u + (0, -52 * S(math.pi * u), 0))
    for i in range(11): p.beam(pt(i / 11), pt((i + .8) / 11), 11 if i % 2 else 5, 5 if i % 2 else 11, IRON2)
    return p


x_, z_ = at(17.5, 20.5); W_ = Rig('wheel'); W_.joint('post', None, (x_, 0, z_)); W_.joint('rim', 'post', (x_, 160, z_ - 22))
W_.sampled('jerk', lambda t: {'rim': (0, 0, 26 * S(tau * t / 24) * (1 if t % 72 < 48 else .15))}, 72, 3)
L.put(wheel(), 'wheel', 'Oven wheel', box=(17, 20, 1, 1), rig=W_, idle=None, ambient=30, contrast=30, solid=True)
forms('wheel', 'hot', wheel(True), W_, 'jerk')

# ================================================================ the proving trough (his; with the towel over it): full of risen dough, and empty
TX, TZ = at(13.0, 18.0); TW, TD = 540, 250
DOUGH, DOUGH2, DOUGH3 = h(7, 2, 70), h(6, 2, 50), h(8, 1, 88)


def trough(full):
    p = L.piece(); plank = lambda a, b, w, hh, col: p.beam(a, b, w, hh, col, chamfer=4)
    for j, (y, out) in enumerate(((22, 0), (62, 12), (102, 24))):
        for sz in (-1, 1): plank((TX - TW / 2 - out, y, TZ + sz * (TD / 2 + out)), (TX + TW / 2 + out, y, TZ + sz * (TD / 2 + out)), 18, 40, (WOOD, WOOD3, WOOD)[j])
        for sx in (-1, 1): plank((TX + sx * (TW / 2 + out - 6), y, TZ - TD / 2 - out), (TX + sx * (TW / 2 + out - 6), y, TZ + TD / 2 + out), 18, 40, (WOOD2, WOOD, WOOD2)[j])
    for x in (-TW / 2 + 60, 0, TW / 2 - 60):
        for sz in (-1, 1): p.beam((TX + x, 0, TZ + sz * (TD / 2 + 8)), (TX + x, 126, TZ + sz * (TD / 2 + 36)), 22, 12, IRON2)
    for sx in (-1, 1):
        for sz in (-1, 1): p.beam((TX + sx * (TW / 2 + 10), 0, TZ + sz * (TD / 2 + 10)), (TX + sx * (TW / 2 + 34), 150, TZ + sz * (TD / 2 + 34)), 34, 34, WOOD2)
    p.board((TX, 4, TZ), (TW, 8, TD), WOOD2)
    if full:
        def heap(u, v): e = max(0., 1 - abs(u) ** 2.4) ** .5 * max(0., 1 - abs(v) ** 2.4) ** .5; return 104 + e * (120 + 14 * S(u * 5.1 + 1) * S(v * 3.3) + 34 * math.exp(-((u - .1) ** 2 + v ** 2) * 5))
        nu, nv = 14, 8
        def sheet(up, a=-1., b=1.): return [[(TX + u * (TW / 2 + 12), heap(u, v) + up, TZ + v * (TD / 2 + 12)) for u in [a + (b - a) * i / nu for i in range(nu + 1)]] for v in [-1 + 2 * j / nv for j in range(nv + 1)]]
        p.skin(sheet(0)[::-1], lambda r, k: DOUGH)
        LI, LI2, BL = h(8, 1, 98), h(8, 1, 82), h(39, 4, 36); C = sheet(10, -.62, .7)          # the tea towel over it, its blue border; it hangs over the front board
        zz = TZ - TD / 2 - 46; C = [[(x, 50 + 9 * (i % 3), zz) for i, (x, _, _) in enumerate(C[0])], [(x, 134, zz) for x, _, _ in C[0]]] + C[1:]
        p.skin(C[::-1], lambda r, k: BL if k in (0, 2, nu - 3, nu - 1) or r in (nv - 2,) else (LI2 if (r + k) % 5 == 0 else LI))
        for x, l in ((-232, 74), (246, 88)):
            zz = TZ - TD / 2 - 40; a, b, c, d = p.v(TX + x - 34, 128, zz + 12), p.v(TX + x + 34, 128, zz + 12), p.v(TX + x + 6, 128 - l, zz - 6), p.v(TX + x, 140, zz - 14); p.tri(a, d, b, DOUGH); p.tri(a, c, d, DOUGH2); p.tri(d, c, b, DOUGH)
    else:
        for i in range(14):
            x = TX + R.uniform(-TW / 2 + 40, TW / 2 - 40); z = TZ + R.uniform(-TD / 2 + 30, TD / 2 - 30); r = R.uniform(16, 44); v = [p.v(x + r * C_(k * 1.26), 10, z + r * .7 * S(k * 1.26)) for k in range(5)]; m = p.v(x, 16 + r * .4, z)
            for k in range(5): p.tri(v[(k + 1) % 5], v[k], m, DOUGH2 if i % 3 else DOUGH)
    return p


L.put(trough(True), 'trough', 'Proving trough', box=(11, 17, 4, 2), ambient=30, contrast=30, solid=True); L.state('trough', 'empty', trough(False))


# ================================================================ a millstone lies in the yard: the old one, as wide as the court, its furrows cut in eight fields as a miller dresses a stone. One sheet, tones close together
MX, MZ, MR = at(13.5, 0)[0], at(0, 12.3)[1], 4.75 * T


def millstone():
    p = L.piece(); rr = random.Random(11); p.part('dust', priority=0)
    for i in range(0): a = tau * i / 74 + rr.uniform(-.03, .03); r = MR * rr.uniform(.985, 1.045); s_ = rr.uniform(22, 52); x, z = MX + r * S(a), MZ + r * C_(a); p.pane([(x + s_ * S(tau * k / 6) * rr.uniform(.6, 1.1), 1., z + s_ * C_(tau * k / 6) * rr.uniform(.6, 1.1)) for k in range(6)], (h(0, 0, 25), h(0, 0, 28), h(5, 1, 26))[i % 3])          # earth heaped against its edge: it has sunk in
    LAND, LAND2, FUR, RIM, FL = h(0, 0, 45), h(0, 0, 42), h(0, 0, 34), h(0, 0, 38), h(8, 1, 56); y = 3.; p.part('stone', priority=0)
    P = lambda a, r: (MX + r * S(a), y, MZ + r * C_(a)); inside_ = lambda a, a0, a1: a0 <= a <= a1
    n = 64; out = [P(tau * k / n, MR * (1 + rr.uniform(-.006, .006) - (.05 if k in (7, 8, 29, 30, 31, 50) else 0))) for k in range(n)]; inn = [P(tau * k / n, MR * .9) for k in range(n)]
    for k in range(n): l = (k + 1) % n; p.pane([out[k], out[l], inn[l], inn[k]], RIM if k % 5 else LAND2)          # the rim, chipped
    # the face: eight fields; in each the furrows run beside the field's leading edge
    for f_ in range(8):
        a0 = tau * f_ / 8; a1 = a0 + tau / 8; u = np.array((S(a0), C_(a0))); v = np.array((C_(a0), -S(a0))); wide = MR * .9 * S(tau / 8); N_ = 9
        edge = lambda d: (d / math.tan(tau / 8), math.sqrt(max(0, (MR * .9) ** 2 - d * d)))          # along the leading edge, at the distance d from it: where the field begins, where it ends
        cuts = []
        for i in range(N_):
            d0 = wide * i / N_; d1 = d0 + wide / N_ * (.64 + rr.uniform(-.03, .03)); d2 = wide * (i + 1) / N_; cuts += [(d0, d1, LAND if (i + f_) % 2 else LAND2), (d1, d2, FL if rr.random() < .16 else FUR)]
        for d0, d1, c in cuts:
            (s0, e0), (s1, e1) = edge(d0), edge(min(d1, wide * .9999)); s0, s1 = max(s0, 70 if d0 < 70 else 0), max(s1, 70 if d1 < 70 else 0)
            if e1 - s1 < 4: e1 = s1 + 4
            m = max(1, round((e0 - s0) / 230)); q = lambda d, t_: (MX + u[0] * t_ + v[0] * d, y, MZ + u[1] * t_ + v[1] * d)
            for j in range(m): A = lambda t_: s0 + (e0 - s0) * t_; B = lambda t_: s1 + (e1 - s1) * t_; p.pane([q(d0, A(j / m)), q(d0, A((j + 1) / m)), q(d1, B((j + 1) / m)), q(d1, B(j / m))], c)
    p.part('eye', priority=1); p.pane([(MX + 84 * S(tau * k / 12), y + .8, MZ + 84 * C_(tau * k / 12)) for k in range(12)], h(6, 2, 16)); p.pane([(MX + 62 * S(tau * k / 12), y + 1.4, MZ + 62 * C_(tau * k / 12)) for k in range(12)], h(5, 2, 10))
    # one crack across it, mended with two iron cramps
    way = [(MX - 520, MZ + 250), (MX - 400, MZ + 262), (MX - 300, MZ + 214), (MX - 190, MZ + 240), (MX - 96, MZ + 180)]
    for (x0, z0), (x1, z1) in zip(way, way[1:]): p.pane([(x0, y + 1, z0 - 7), (x1, y + 1, z1 - 6), (x1, y + 1, z1 + 4), (x0, y + 1, z0 + 5)], h(6, 1, 14))
    for x, z in ((MX - 350, MZ + 238), (MX - 170, MZ + 230)): p.board((x, 1.5, z), (16, 5, 74), IRON2, chamfer=2)
    # what is trodden into the ground round it: soot before the oven, flour from the store to the trough
    p.part('dust', priority=0)
    def blots(cx, cz, rx, rz, col, m, size, lift):
        for i in range(m):
            a, r = rr.uniform(0, tau), math.sqrt(rr.random()); x, z = cx + rx * r * S(a), cz + rz * r * C_(a); s_ = size * rr.uniform(.5, 1.2) * (1.1 - .5 * r); p.pane([(x + s_ * S(tau * k / 7) * rr.uniform(.7, 1.1), y + lift, z + s_ * C_(tau * k / 7) * rr.uniform(.7, 1.1)) for k in range(7)], col)
    # the ground round it: trodden earth in broad patches, the ruts of the flour cart from the gate, cobbles where they still show
    free = lambda x, z: math.hypot(x - MX, z - MZ) > 8.0 * T and paved(int(x / T + 13.5), int(z / T + 13.5))
    for i in range(150):
        a, r = rr.uniform(0, tau), rr.uniform(1.7, 2.1) * MR; x, z = MX + r * S(a), MZ + r * C_(a); s_ = rr.uniform(38, 105)
        if free(x, z): p.pane([(x + s_ * S(tau * k / 8) * rr.uniform(.55, 1.15), .3 + i * .003, z + s_ * C_(tau * k / 8) * rr.uniform(.55, 1.15)) for k in range(8)], (h(6, 1, 28), h(5, 1, 27), h(6, 1, 32), h(7, 1, 34))[rr.randrange(4)])
    for side in (-1, 1):
        way = [(at(13.5, 0)[0] - 150 + side * 52 - 520 * max(0, (t_ - .3) / .7) ** 1.4, at(0, 3.2)[1] + 1450 * t_) for t_ in [i / 16 for i in range(17)]]
        for (x0, z0), (x1, z1) in zip(way, way[1:]):
            if rr.random() < .12 or not free((x0 + x1) / 2, (z0 + z1) / 2): continue
            w0, w1 = rr.uniform(9, 17), rr.uniform(9, 17); p.pane([(x0 - w0, .9, z0), (x0 + w0, .9, z0), (x1 + w1, .9, z1), (x1 - w1, .9, z1)], h(5, 1, 21))
    for cx, cz, m in ((19.2, 9.5, 26), (8.0, 6.2, 22), (18.6, 15.6, 22), (7.6, 18.6, 18)):
        X0, Z0 = at(cx, cz)
        for i in range(m):
            x, z = X0 + (i % 6 - 2.5) * 52 + (i // 6 % 2) * 26 + rr.uniform(-6, 6), Z0 + (i // 6 - 1.5) * 46 + rr.uniform(-6, 6); s_ = rr.uniform(17, 25)
            if free(x, z) and rr.random() < .85: p.pane([(x + s_ * S(tau * k / 6 + i), 1.2, z + s_ * .85 * C_(tau * k / 6 + i)) for k in range(6)], (h(0, 0, 41), h(0, 0, 37), h(7, 1, 40), h(0, 0, 45))[rr.randrange(4)])
    X, Z = at(13, 19.7); blots(X, Z, 420, 90, h(5, 2, 13), 26, 62, .2); X, Z = at(8.2, 16.2); blots(X, Z, 300, 110, h(8, 1, 50), 22, 46, .2); blots(X - 60, Z, 200, 70, h(8, 1, 66), 14, 26, .5)
    return p


CR = 7.62 * T


def court():
    """bricks laid on edge in rings round the stone, and a kerb of upright stones that closes it: this is the threshing floor the bakery grew up round (the first maker's thought: a ring that fills the yard, a rim of brick)"""
    p = L.piece(); rr = random.Random(21); p.part('bed', priority=0); y = 2.; BR = (h(4, 2, 31), h(4, 2, 28), h(5, 1, 32), h(4, 2, 34), h(5, 2, 30)); n = 72; P = lambda a, r, dy=0.: (MX + r * S(a), y + dy, MZ + r * C_(a))
    for j in range(2): r0, r1 = MR * .97 + (CR - MR * .97) * j / 2, MR * .97 + (CR - MR * .97) * (j + 1) / 2; [p.pane([P(tau * k / n, r0, -2), P(tau * (k + 1) / n, r0, -2), P(tau * (k + 1) / n, r1, -2), P(tau * k / n, r1, -2)], h(5, 1, 18)) for k in range(n)]          # the joints
    rows = 8; p.part('court', priority=1)
    for j in range(rows):
        r0, r1 = MR * 1.02 + (CR - MR * 1.02) * j / rows, MR * 1.02 + (CR - MR * 1.02) * (j + 1) / rows; m = round(tau * (r0 + r1) / 2 / 104); off = rr.uniform(0, 1)
        for k in range(m):
            if rr.random() < .035: continue          # one lost, the earth looks out
            a0, a1 = tau * (k + off) / m, tau * (k + 1 + off) / m; g = 2.6 / r1; j_ = lambda: rr.uniform(-1.6, 1.6); p.pane([P(a0 + g, r0 + 2.4 + j_()), P(a1 - g, r0 + 2.4 + j_()), P(a1 - g, r1 - 2.4 + j_()), P(a0 + g, r1 - 2.4 + j_())], BR[(k * 3 + j * 2 + rr.randrange(2)) % 5])
    p.part('kerb', priority=2)
    for k in range(66):
        a0, a1 = tau * k / 66, tau * (k + 1) / 66; am = (a0 + a1) / 2; x, z = CR * S(am) / T, CR * C_(am) / T
        if abs(x) < 1.65 and z < 0 or rr.random() < .06: continue          # open to the gate
        hi = rr.uniform(16, 27) if z < 6.2 else 9; q = [(MX + r * S(a), hi, MZ + r * C_(a)) for a, r in ((a0 + .004, CR - 4), (a1 - .004, CR - 4), (a1 - .004, CR + 36), (a0 + .004, CR + 36))]; p.plate(q, hi + 3, (STONE2, STONE, h(7, 1, 40))[rr.randrange(3)], joint=2, edge=4, out=(0, 1, 0))
    return p


L.put(court(), 'court', 'Threshing floor', box=(13, 11, 1, 1), shape=22, ambient=30, contrast=50, solid=False)
L.put(millstone(), 'millstone', 'Old millstone', box=(13, 12, 1, 1), shape=22, ambient=30, contrast=60, solid=False)


# ================================================================ the sheds: a roof of shingles on posts, against the west wall for the flour, against the east for the wood
def shed(side, y0, y1, seed):
    """side -1: the west wall. Its low edge to the wall, so that one looks in under it"""
    p = L.piece(); rr = random.Random(seed); xw, xf = (at(3.3, 0)[0], at(5.75, 0)[0]) if side < 0 else (at(23.7, 0)[0], at(21.25, 0)[0]); z0, z1 = at(0, y0)[1], at(0, y1)[1]; hw, hf = 215, 300; n = max(2, round((y1 - y0) / 2.4))
    for i in range(n + 1):
        z = z0 + 22 + (z1 - z0 - 44) * i / n; p.beam((xf, 0, z), (xf, hf - 18, z), 24, 24, WOOD2, chamfer=4); p.beam((xw, 0, z), (xw, hw - 12, z), 22, 22, WOOD2); p.beam((xw, hw - 12, z), (xf, hf - 14, z), 18, 18, WOOD); p.board((xf, 0, z), (40, 14, 40), STONE2, chamfer=4)
    p.beam((xf, hf - 26, z0), (xf, hf - 26, z1), 20, 26, WOOD); X = [xw + (xf - xw) * q for q in (-.12, .2, .5, .8, 1.14)]; Yy = lambda x: hw + (hf - hw) * (x - xw) / (xf - xw) + 4; m = int((z1 - z0 + 40) / 46)
    for j in range(4):
        for i in range(m):
            a, b = z0 - 20 + (z1 - z0 + 40) * i / m, z0 - 20 + (z1 - z0 + 40) * (i + 1) / m; x0, x1 = X[j], X[j + 1] + (X[j + 1] - X[j]) * (.16 + rr.uniform(0, .07)); lift = 5 + 5 * (3 - j)
            q = [(x0, Yy(x0) + lift, a), (x0, Yy(x0) + lift, b), (x1, Yy(x1) + lift - 8, b), (x1, Yy(x1) + lift - 8, a)]; q = q if side < 0 else q[::-1]
            if rr.random() > .035: p.plate(q, 7, (h(6, 2, 24), h(6, 2, 28), h(5, 3, 22), h(6, 1, 31))[rr.randrange(4)], joint=1.5, edge=2, out=(0, 1, 0))
            p.pane(q, h(5, 3, 14), look=(0, -1, 0))
    return p


L.put(shed(-1, 11.2, 18.2, 1), 'flourshed', 'Flour store', box=(3, 13, 2, 3), ambient=25, contrast=30, solid=False)
L.put(shed(1, 9.2, 16.4, 2), 'woodshed', 'Wood store', box=(22, 11, 2, 3), ambient=25, contrast=30, solid=False)


def cords(xf, y0, y1, rows, seed):
    """split logs stacked with their cut ends to the yard (to the west)"""
    p = L.piece(); rr = random.Random(seed); r = 21; END, END2, BARK = h(6, 4, 46), h(6, 4, 40), h(5, 3, 17); n = int((y1 - y0) * T / (2 * r))
    for j in range(rows):
        for i in range(n - (j % 2)):
            if j == rows - 1 and rr.random() < .3: continue
            u = (y0 - 13.5) * T + r + (i + .5 * (j % 2)) * 2 * r; y = r + j * r * 1.72; q = r * rr.uniform(.86, 1.02); x0 = (xf - 13.5) * T + rr.uniform(-9, 9); t = rr.uniform(0, 1); P = lambda dd, k: (x0 + dd, y + q * S(tau * k / 6 + t), u + q * C_(tau * k / 6 + t))
            f = [p.v(*P(0, k)) for k in range(6)]; b = [p.v(*P(92, k)) for k in range(6)]; c = END if rr.random() < .6 else END2
            for k in range(1, 5): p.tri(f[0], f[k], f[k + 1], c); p.tri(f[0], f[k + 1], f[k], c)
            for k in range(6): p.quad(f[k], f[(k + 1) % 6], b[(k + 1) % 6], b[k], BARK); p.quad(f[k], b[k], b[(k + 1) % 6], f[(k + 1) % 6], BARK)
    return p


L.put(cords(22.05, 9.6, 12.9, 6, 3), 'cords1', 'Cordwood', box=(22, 10, 1, 1), ambient=25, contrast=30, solid=True); L.put(cords(22.05, 13.3, 16.1, 4, 4), 'cords2', 'Cordwood', box=(22, 14, 1, 1), ambient=25, contrast=30, solid=True)


def rack(seed, full, tx, ty, deg):
    """the loaves of the day, on four sloping shelves"""
    p = L.piece(); rr = random.Random(seed); w = 224
    for sx in (-1, 1): p.beam((sx * w / 2, 0, -34), (sx * w / 2, 268, 26), 16, 16, WOOD2, chamfer=3); p.beam((sx * w / 2, 0, 40), (sx * w / 2, 262, 30), 14, 14, WOOD2)
    for j in range(4):
        y = 40 + j * 66; p.board((0, y, 2 + j * 7), (w, 8, 78 - j * 6), WOOD3 if j % 2 else WOOD, chamfer=2); p.beam((-w / 2, y + 12, -34 + j * 9), (w / 2, y + 12, -34 + j * 9), 6, 12, WOOD)
        for i in range(4):
            if j % 2 == 0 and rr.random() < (.94 if full else .4): loaf(p, -w / 2 + 34 + i * 52 + rr.uniform(-4, 4), y + 8, 2 + j * 7 + rr.uniform(-4, 4), 28, rr.uniform(0, 1))
            elif j % 2 and i < 2 and rr.random() < (1 if full else .5): long_loaf(p, -w / 2 + 62 + i * 102 + rr.uniform(-4, 4), y + 8, 2 + j * 7, 28)
    x, z = at(tx, ty); a = math.radians(deg); p.P = [(x + q[0] * C_(a) + q[2] * S(a), q[1], z - q[0] * S(a) + q[2] * C_(a)) for q in p.P]; return p


for n, (tx, ty, dg, bx, sd) in enumerate(((7.1, 20.6, -8, (6, 20, 2, 1), 1), (9.0, 21.2, -3, (8, 21, 1, 1), 2), (18.9, 21.5, 6, (18, 21, 2, 1), 5))): L.put(rack(sd, n < 2, tx, ty, dg), f'rack{n}', 'Bread rack', box=bx, ambient=30, contrast=30, solid=True)

# ================================================================ the rest is the game's
more, taken = [], set()


def place(use, x, y, rot=0, w=1, hh=1, shape=None):
    cells = {(x + i, y + j) for i in range(w) for j in range(hh)}
    if cells & taken: return False
    taken.update(cells); d = {'use': use, 'at': [x, y], 'rot': rot}
    if shape is not None: d['shape'] = shape
    more.append(d); return True


lo, hi = 3, 23; taken.update({(x, y) for x in range(9, 18) for y in range(19, 27)}); TALL = 1902; wall = lambda x, y, rot, shape=0, use=979: more.append(dict(use=use, at=[x, y], rot=rot, shape=shape))          # as high as a house to the north, west and east; low to the south, where one looks over it
for v in range(6, 21):
    if not 12 <= v <= 14: wall(v, lo, 3)
    if not 10 <= v <= 16: wall(v, hi + 1, 1, 0, TALL)
    wall(lo, v, 0, 0, TALL)
    if not 6 <= v <= 8: wall(hi, v, 2, 0, TALL)
for i in range(1, 3):
    for x, y, rot in ((6 - i, lo + i, 0), (20 + i, lo + i, 1), (6 - i, hi + 1 - i, 1), (20 + i, hi + 1 - i, 0)): wall(x, y, rot, 9, TALL if y > 13 else 979)
# under the west roof: flour, in sacks and barrels, and what has been spilt of it
for use, x, y, r in ((26122, 4, 12, 0), (26122, 4, 13, 1), (35954, 5, 12, 2), (365, 4, 14, 1), (365, 4, 15, 0), (35954, 5, 15, 0), (26122, 4, 16, 2), (35954, 4, 17, 3), (365, 5, 17, 2)): place(use, x, y, r)
for x, y, r in ((6, 13, 1), (6, 16, 0), (9, 16, 2), (16, 15, 3)): more.append(dict(use=20851, at=[x, y], rot=r))
# by the wood: what is left to split
for use, x, y, r in ((5581, 20, 15, 1), (309, 21, 17, 0), (309, 21, 8, 1), (3209, 20, 18, 0)): place(use, x, y, r)
# in the grass: the well in the south-west, the stall that goes to market in the south-east
place(884, 6, 5, 0, 2, 2); place(362, 8, 5, 0); place(630, 18, 4, 0, 2, 2); place(357, 20, 5, 1); place(1276, 21, 20, 0, 2, 2); place(1276, 4, 20, 1, 2, 2)
# beyond the wall: a farm track, wheat on both sides, trees behind it
for x in range(-7, 35):
    for y in range(-8, 32):
        if 1 <= x <= 25 and 1 <= y <= 25 or abs(x - 13) <= 2 or 5 <= y <= 9 and x > 20: continue
        near = -5 <= x <= 31 and -6 <= y <= 29; field = x > 25 and 3 <= y <= 12 or abs(x - 13) in (3, 4) and y < 1
        if near and field: place(R.choice((15506, 15506, 313, 5583)), x, y, R.randrange(4))
        elif R.random() < .42: place(R.choice((1276, 1276, 1276, 1278)), x, y, R.randrange(4), 2, 2)
for x, y in ((1, 1), (7, 26), (4, 27), (20, 27), (23, 26), (1, 26), (25, 25), (9, 0), (17, 0), (22, 1), (5, 1)): place(1276, x, y, R.randrange(4), 2, 2)

for i in range(46):          # weeds in the joints, thickest along the walls
    x, y = R.randrange(4, 23), R.randrange(4, 20)
    if paved(x, y) and math.hypot(x - 13, y - 11.8) > 7.9 and (x, y) not in taken: more.append(dict(use=R.choice((4736, 4737, 4735)), at=[x, y], rot=R.randrange(4), shape=22)); taken.add((x, y))
mine = {tuple(r_['at']) for r_ in L.rows}
tile, rows = ground.yard(paved, 'grey', 'dark', worn=.3, fringe=.8, keep=lambda x, y: (x, y) not in KEEP and math.hypot(x - 13, y - 11.8) > 8.1 and (x, y) not in taken and (x, y) not in mine)
WHEN = {'wake': [[0, 'pieces/trough', 'empty']],
        'closed': [[0, 'pieces/wheel', 'hot'], [0, 'pieces/doors', 'rattle']],
        'bake': [[0, 'pieces/wheel', None], [0, 'pieces/doors', 'open'], [0, 'pieces/dome', 'roaring'], [0, 'pieces/fire', 'hot'], [0, 'pieces/eyes', 'lit'], [0, 'pieces/lick', 'out'], [0, 'pieces/smoke', 'black'],
                 [240, 'pieces/doors', 'wide'], [240, 'pieces/lick', None], [240, 'pieces/dome', 'hot']],          # everything in one change, the order lies in the clips: a live client builds the yard anew at each and throws away the one it was at (seven changes showed the fire two seconds late, after he was brown)
        'rest': [[60, 'pieces/dome', None], [60, 'pieces/eyes', None], [60, 'pieces/fire', None], [60, 'pieces/smoke', None]]}
L.save('The Old Bakehouse', land='land.py', when=WHEN, more=more + rows, floor_tiles=9, look_at=[13.5, 13.5], actors=[{'use': '../boss', 'at': [11, 10], 'angle': 0}], players=[{'at': [13, 6], 'angle': 1024}])
