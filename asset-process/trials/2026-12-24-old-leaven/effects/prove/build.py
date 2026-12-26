"""PROVE: the yard goes to dough from three tiles and a half out; only the floor right at his sides stays stone. Then it all heaves and bursts."""
import sys, math, random; sys.path.insert(0, '..')
from lib import *

IN, OUT, N = 588, 1330, 5
STEP = (OUT - IN) / (N - 1)
rnd = random.Random(5)
spots = []
for j in range(N):
    r = IN + j * STEP + 24; n = int(tau * r / 215)
    for k in range(n):
        a = tau * (k + .5 * (j % 2)) / n + rnd.uniform(-.05, .05); q = r + rnd.uniform(-30, 30); spots.append((j, a, sin(a) * q, cos(a) * q))
bub = [(j, x + rnd.uniform(-50, 50), z + rnd.uniform(-50, 50), rnd.uniform(30, 62), i) for i, (j, a, x, z) in enumerate(spots) if i % 2 == 0]


def tongue(f, a, r0, r1, wide, col, y):
    """a run of dough reaching outward: narrow where it starts, so the edge toward him is ragged and never a drawn ring"""
    o = sin(a), cos(a); s = o[1], -o[0]
    P = [(o[0] * r + s[0] * w, o[1] * r + s[1] * w) for r, w in ((r0, 0), (r0 + 46, wide * .45), (r1, wide), (r1 + 40, 0), (r1, -wide), (r0 + 46, -wide * .45))]
    f.mark(P, col, y)


f, g = new('warning', *[(f'r{j}', (0, 0, 0)) for j in range(N)], *[(f'd{j}', (0, 0, 0)) for j in range(N)])
for j in range(N):
    f.part(f'r{j}', f'r{j}').glow(f'fl{j}', 0)
    for i, (jj, a, x, z) in enumerate(spots):
        if jj == j:
            blot(f, (x, z), 100, DOUGH2, i, y=3, n=8, rough=.18)
            if j == 0: tongue(f, a + rnd.uniform(-.06, .06), IN - 108 + rnd.uniform(0, 24), IN - 10, 40, DOUGH2, 6)
    if j == 0: blot(f, (-462, -330), 74, DOUGH2, 77, y=3, n=8, rough=.1); blot(f, (-462, 330), 74, DOUGH2, 78, y=3, n=8, rough=.1)
    f.part(f'd{j}', f'd{j}').glow(f'do{j}', 0)
    for i, (jj, a, x, z) in enumerate(spots):
        if jj == j: dome(f, (x, z), 128 + 18 * ((i * 5) % 3) - (30 if j == 0 else 0), 84 + 16 * (i % 3), RISEN, n=7, rows=4, seed=i)


def pose(t):
    p = {}
    for j in range(N):
        t0 = 6 + j * 14
        p[f'fl{j}.fade'] = curve((0, 1), (t0, 1), (t0 + 6, 0), (180, 0))(t)
        p[f'do{j}.fade'] = curve((0, 1), (t0 + 6, 1), (t0 + 8, 0), (180, 0))(t)
        u = curve((0, .05), (t0 + 6, .1), (t0 + 36, .75), (128, .85), (146, 1.25), (160, 1.05), (180, 2.0))(t)
        u *= 1 + (.2 * sin(t * .42 + j * 1.6) if t > t0 + 30 else 0)
        p[f'd{j}.scale'] = (1, max(.05, u), 1)
    return p


finish(f, g, 'warning', lambda t: pose(t * .75), 240, 4)

f, g = new('impact', ('mat', (0, 0, 0)), *[(f'r{j}', (0, 0, 0)) for j in range(N)], *[(f's{j}', (0, 0, 0)) for j in range(N)])
f.part('mat', 'mat').glow('mat', 90)
for i, (j, a, x, z) in enumerate(spots): blot(f, (x, z), 72, DOUGH2, i, y=3, n=7, rough=.4)
for j in range(N):
    f.part(f'r{j}', f'r{j}').glow(f'do{j}')
    for jj, x, z, r, i in bub:
        if jj == j:
            lump(f, (x + rnd.uniform(-50, 50), 60 + rnd.uniform(0, 90), z + rnd.uniform(-50, 50)), rnd.uniform(26, 52), [DOUGH2, DOUGH, DOUGH3], i * 3, n=5)
            f.tongue((x, 0, z), (x + rnd.uniform(-30, 30), rnd.uniform(130, 230), z + rnd.uniform(-30, 30)), 44, [DOUGH2, DOUGH, DOUGH3], n=4)
    f.part(f's{j}', f's{j}').glow(f'du{j}', 120)
    for jj, x, z, r, i in bub:
        if jj == j and i % 4 == 0: f.blob((x, 100, z), 66, [FLOUR, FLOUR2, FLOUR3], n=5, squash=.8)


def pose(t):
    p = {}
    for j in range(N):
        t0 = j * 3
        u = curve((0, .05), (t0 + 1, .1), (t0 + 7, 1.25), (t0 + 14, .95), (32, .7), (58, .05))(t)
        p[f'r{j}.scale'] = (1, max(.03, u), 1); p[f'do{j}.fade'] = curve((44, 0), (62, 1))(t)
        p[f's{j}.scale'] = (1, curve((0, .2), (t0 + 10, 1.3), (66, 2.0))(t), 1); p[f'du{j}.fade'] = curve((t0, 1), (t0 + 2, 0), (28, 0), (62, 1))(t)
    p['mat.fade'] = curve((14, 0), (44, 1))(t)
    return p


finish(f, g, 'impact', pose, 66, 3)
