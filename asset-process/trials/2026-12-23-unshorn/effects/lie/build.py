"""HE LIES DOWN AGAIN. He stands up on all four, as tall as he gets, and the chalk under the field cracks where he will come down: pale cracks run out from him, and a line of chalk stands round every tile that will be struck. Then he is flat.
Answer: get out of the line (seven ticks). On him, his middle is the middle of a tile."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
REACH = 4.6
TILES = [(i, j) for i in range(-5, 6) for j in range(-5, 6) if math.hypot(i, j) <= REACH]
SHADE_, SHADE2_ = h(7, 2, 44), h(7, 2, 40)
if __name__ == '__main__':
    rnd = random.Random(77); inn = set(TILES); print(len(TILES), 'tiles'); corner = corners(inn, rnd); FAM = 5
    fam = lambda x, z: min(FAM - 1, max(0, int((math.hypot(x, z) - .4) / .95)))
    f, g = new('warning', *[(f'k{i}', (0, 0, 0)) for i in range(FAM)])
    for i, (x, z) in enumerate(TILES):          # the ground goes pale where the chalk comes up: one sheet that keeps to the tiles
        f.part('shade', 'floor').glow(f'a{fam(x, z)}', 250); c = [corner(x + a, z + b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]; m = f.v(x * 128 + rnd.uniform(-20, 20), 4, z * 128 + rnd.uniform(-20, 20)); o = [f.v(a, 4, b) for a, b in c]; [up(f, m, o[k], o[(k + 1) % 4], SHADE_ if (k + i) % 3 else SHADE2_) for k in range(4)]
    N = 11
    for n in range(N):          # the chalk cracks from under him outward
        a = tau * n / N + rnd.uniform(-.14, .14); p, w = (sin(a) * 60, cos(a) * 60), 17; r = 60; turn = a
        while True:
            turn = a + (turn - a) * .4 + rnd.uniform(-.55, .55); L = rnd.uniform(70, 105); q = (p[0] + sin(turn) * L, p[1] + cos(turn) * L); r = math.hypot(*q)
            if (round(q[0] / 128), round(q[1] / 128)) not in inn: break
            w2 = max(4, w * .84); f.part('crack', 'floor').glow(f'c{fam(q[0] / 128, q[1] / 128)}', 250); strip(f, p, q, w * .5, w2 * .5, 8, CHALK if rnd.random() < .6 else CHALK2)
            if rnd.random() < .5: b = turn + rnd.choice((-1, 1)) * rnd.uniform(.7, 1.1); e = (q[0] + sin(b) * rnd.uniform(40, 70), q[1] + cos(b) * rnd.uniform(40, 70)); strip(f, q, e, w2 * .4, 2, 8, CHALK2) if (round(e[0] / 128), round(e[1] / 128)) in inn else None
            p, w = q, w2
    f.part('rim', 'floor'); rim(f, inn, corner, rnd, glow=lambda x, z: f.glow(f'r{(x * 3 + z) % 3}', 250))
    def pose(t):
        p = {}
        for k in range(FAM): p[f'a{k}.fade'] = curve((0, 0), (6 * k, 0), (6 * k + 14, -.40), (150, -.44), (214, -.62), (222, 0))(t); p[f'c{k}.fade'] = curve((0, 0), (14 + 12 * k, 0), (20 + 12 * k, -1), (214, -1), (222, 0))(t)
        for k in range(3): p[f'r{k}.fade'] = curve((0, 0), (8 + 6 * k, 0), (16 + 6 * k, -1), (214, -1), (222, 0))(t)
        return p
    finish(f, g, 'warning', pose, 222, 3)
    rnd = random.Random(9); GR = 8; ring = [(x * 128, z * 128) for x, z in TILES if math.hypot(x, z) > 2.1]
    f, g = new('impact', ('mud', (0, 0, 0)), *[(f'w{i}', (0, 0, 0)) for i in range(GR)], *[(f'd{i}', (0, 0, 0)) for i in range(GR)])
    f.part('mud', 'mud').glow('mud', 60)
    for x, z in TILES:
        c = [corner(x + a, z + b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]; m = f.v(x * 128 + rnd.uniform(-20, 20), 3, z * 128 + rnd.uniform(-20, 20)); o = [f.v(a, 3, b) for a, b in c]; col = rnd.choice((EARTH3, DUST2, EARTH3)); [up(f, m, o[k], o[(k + 1) % 4], col) for k in range(4)]
    S = [(x + rnd.uniform(-40, 40), z + rnd.uniform(-40, 40)) for x, z in ring for _ in range(2)]; rnd.shuffle(S); S = sorted(S[:64], key=lambda q: math.hypot(*q) + rnd.uniform(-60, 60)); V = []
    for k in range(GR):
        f.part('wave', f'w{k}').glow(f'w{k}', 24); T_ = S[k * 8:(k + 1) * 8]; V.append((rnd.uniform(4, 8), rnd.uniform(.8, 1.8)))
        for i, (x, z) in enumerate(T_):
            r = math.hypot(x, z)
            if i % 4 == 0: lump(f, (x, 26, z), rnd.uniform(36, 58), [WOOL3, WOOL2, WOOL], rnd, n=5, squash=.6)          # wool pressed out on every side
            else: hh = rnd.uniform(90, 190); w = rnd.uniform(26, 46); f.tongue((x, 0, z), (x + x / r * hh * .7, hh, z + z / r * hh * .7), w, rnd.choice(([EARTH, EARTH2, EARTH3], [EARTH, EARTH3, DUST], [CHALK3, CHALK2, CHALK])), n=5, belly=.4)
        f.part('bits', f'd{k}').glow(f'd{k}')
        for x, z in T_:
            for q in range(3): drop(f, (x + rnd.uniform(-60, 60), 20, z + rnd.uniform(-60, 60)), rnd.uniform(6, 15), rnd.choice((EARTH, EARTH2, CHALK, CHALK2, WOOL)), (rnd.uniform(-6, 6), rnd.uniform(0, 12), rnd.uniform(-6, 6)))
    def pose(t):
        p = {'mud.fade': curve((0, 0), (30, 0), (54, 1))(t)}
        for k in range(GR):
            u = t - 1.5 * k; y = curve((0, .3), (4, 1.12), (10, .9), (18, .6), (28, .12), (32, .02))(u) if u > 0 else .02; s = 1 + .008 * max(0, u); p[f'w{k}.scale'] = (s, y, s); p[f'w{k}.fade'] = curve((0, 0), (16, 0), (30, 1))(u) if u > 0 else .85
            v, w = V[k]; p[f'd{k}.move'] = (0, max(-16, v * u - .4 * u * u) if u > 0 else -4, 0); s = 1 + .012 * w * max(0, u); p[f'd{k}.scale'] = (s, 1, s); p[f'd{k}.fade'] = curve((0, 0), (22, 0), (34, 1))(u) if u > 0 else .85
        return p
    finish(f, g, 'impact', pose, 56, 2)
