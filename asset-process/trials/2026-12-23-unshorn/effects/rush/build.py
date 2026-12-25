"""SHORN, HE RUNS. A lane three tiles wide before him, ruled in chalk, with the marks of his hoofs in it, lies on every tile he will run over. Answer: step out of the lane (four ticks and a half).
Four of each: lying south, west, north and east of him; on the tile of his middle."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
AHEAD = 7; LANE = {(i, -j) for i in (-1, 0, 1) for j in range(1, AHEAD + 1)}
if __name__ == '__main__':
    for d in range(4):
        rnd = random.Random(31); rot = [lambda x, z: (x, z), lambda x, z: (z, -x), lambda x, z: (-x, -z), lambda x, z: (-z, x)][d]; f, g = new(f'lane{d}', ('b', (0, 0, 0)))
        def P(x, z, y): X, Z = rot(x, z); return f.v(X, y, Z)
        def flat(q, y, col): v = [P(x, z, y) for x, z in q]; [up(f, v[0], v[k], v[k + 1], col) for k in range(1, len(v) - 1)]
        edge = 192 - 9; Z0, Z1 = -64, -(AHEAD + .5) * 128 + 8
        for j in range(AHEAD):          # the lane, a slab a tile, scuffed
            f.part('lane', 'floor').glow(f'a{j}', 250); z0, z1 = Z0 - 128 * j, Z0 - 128 * (j + 1); flat([(-edge, z0), (edge, z0), (edge, z1 + (10 if j == AHEAD - 1 else 0)), (-edge, z1 + (10 if j == AHEAD - 1 else 0))], 4, SHADE2 if j % 2 else SHADE)
            f.part('rim', 'floor').glow(f'r{j}', 250)
            for s in (1, -1): w = rnd.uniform(15, 21); m = (z0 + z1) / 2 + rnd.uniform(-20, 20); u = rnd.uniform(-4, 4); flat([(s * edge, z0), (s * (edge - w), z0), (s * (edge - w + u), m), (s * edge, m)], 9, CHALK); flat([(s * edge, m), (s * (edge - w + u), m), (s * (edge - w), z1), (s * edge, z1)], 9, CHALK if rnd.random() < .7 else CHALK2)
            f.part('hoof', 'floor').glow(f'h{j}', 250)
            for s, dz in ((1, 30), (-1, 86)):          # cloven, two and two
                for e in (1, -1): x = s * 62 + e * 13; z = z0 - dz; flat([(x - 8, z + 18), (x + 8, z + 18), (x + 9, z - 4), (x + 2 + e * 3, z - 24), (x - 9, z - 4)], 9, CHALK2)
        f.part('rim', 'floor').glow(f'r{AHEAD - 1}', 250); flat([(-edge, Z1), (edge, Z1), (edge, Z1 + 18), (-edge, Z1 + 18)], 9, CHALK)
        def pose(t):
            p = {}
            for j in range(AHEAD): p[f'a{j}.fade'] = curve((0, 0), (3 * j, 0), (3 * j + 10, -.6), (148, -.75), (160, 0))(t); p[f'r{j}.fade'] = curve((0, 0), (2 + 3 * j, 0), (8 + 3 * j, -1), (154, -1), (162, 0))(t); q = (t - 24 - 5 * j) % 45; p[f'h{j}.fade'] = 0 if t < 20 + 4 * j or t > 156 else -1 if q < 24 else -.45
            return p
        finish(f, g, f'lane{d}', pose, 162, 3, long=192)
        rnd = random.Random(12); GR = 7; f, g = new(f'dust{d}', *[(f'w{i}', (*(lambda q: (q[0], 0, q[1]))(rot(0, -128 * (i + 1))),)) for i in range(GR)])
        for i in range(GR):
            f.part('dust', f'w{i}').glow(f'w{i}', 20)
            for q in range(7):
                x = (1 if q % 2 else -1) * rnd.uniform(70, 170); z = -128 * (i + 1) + rnd.uniform(-60, 60); hh = rnd.uniform(60, 150); X, Z = rot(x, z); X2, Z2 = rot(x * 1.35, z + hh * .4)
                f.tongue((X, 0, Z), (X2, hh, Z2), rnd.uniform(20, 38), rnd.choice(([EARTH, EARTH2, EARTH3], [EARTH, EARTH3, DUST], [EARTH2, DUST2, DUST])), n=5, belly=.4)
            for q in range(5): X, Z = rot(rnd.uniform(-150, 150), -128 * (i + 1) + rnd.uniform(-60, 60)); drop(f, (X, rnd.uniform(20, 90), Z), rnd.uniform(6, 14), rnd.choice((EARTH, EARTH2, CHALK2, SOD)), (0, 9, 0))
        def pose(t):
            p = {}
            for i in range(GR): u = t - 1.8 * i; p[f'w{i}.scale'] = (1, curve((0, .3), (5, 1.1), (12, .95), (26, .5), (34, .1))(u) if u > 0 else .02, 1); p[f'w{i}.fade'] = curve((0, 0), (16, 0), (34, 1))(u) if u > 0 else 1
            return p
        finish(f, g, f'dust{d}', pose, 48, 2)
