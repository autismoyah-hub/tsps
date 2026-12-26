"""KNEAD: flour is thrown over the struck square (3 by 3), dough swells up through it, and a great paw of dough bursts out and clutches."""
import sys, math, random; sys.path.insert(0, '..')
from lib import *

# warning, 150 cycles
f, g = new('warning', *[(f't{i}', (128 * (i % 3 - 1), 0, 128 * (i // 3 - 1))) for i in range(9)], *[(f'd{i}', (128 * (i % 3 - 1), 0, 128 * (i // 3 - 1))) for i in range(9)])
rnd = random.Random(3)
f.part('t4', 't4').glow('flour')
E = 186; edge = [(-E + 2 * E * k / 8, -E) for k in range(8)] + [(E, -E + 2 * E * k / 8) for k in range(8)] + [(E - 2 * E * k / 8, E) for k in range(8)] + [(-E, E - 2 * E * k / 8) for k in range(8)]
for q, col, y in ((1., FLOUR3, 3), (.86, FLOUR2, 4)):
    m = f.v(0, y, 0); v = [f.v(x * q + (rnd.uniform(-9, 9) if k % 8 else 0), y, z * q + (rnd.uniform(-9, 9) if k % 8 else 0)) for k, (x, z) in enumerate(edge)]
    for k in range(32): f.tri(m, v[(k + 1) % 32], v[k], col)
for i in range(9):
    x, z = 128 * (i % 3 - 1), 128 * (i // 3 - 1)
    f.part(f't{i}', f't{i}').glow('flour'); blot(f, (x + rnd.uniform(-14, 14), z + rnd.uniform(-14, 14)), 40, FLOUR, 30 + i, y=5)
    f.part(f'd{i}', f'd{i}').glow('dough')
    dome(f, (x + rnd.uniform(-16, 16), z + rnd.uniform(-16, 16)), 56, 52 if i != 4 else 78, [DOUGH2, DOUGH, DOUGH3], seed=i)
    for k in range(2): lump(f, (x + rnd.uniform(-44, 44), 12, z + rnd.uniform(-44, 44)), rnd.uniform(9, 16), [DOUGH2, DOUGH, DOUGH3], i * 7 + k)
T = 150


def pose(t):
    p = {}
    for i in range(9):
        d = math.hypot(i % 3 - 1, i // 3 - 1); s = curve((0, .3), (10 + d * 8, 1.0), (150, 1.05))(t); p[f't{i}.scale'] = (s, 1, s)
        t0 = 30 + d * 18
        u = curve((0, .03), (t0, .05), (t0 + 30, .55), (100, .65), (112, 1.0), (124, .85), (138, 1.25), (150, 1.35))(t)
        wob = 1 + (.12 * sin(t * .55 + i * 1.9) if t > t0 + 10 else 0)
        p[f'd{i}.scale'] = (min(1.1, .5 + u * .5), max(.03, u * wob), min(1.1, .5 + u * .5))
    p['flour.fade'] = curve((0, .3), (14, 0), (150, 0))(t); p['dough.fade'] = curve((0, 1), (28, 1), (34, 0), (150, 0))(t)
    return p


finish(f, g, 'warning', lambda t: pose(t * T / 180), 180, 3)

# impact, 66 cycles: the paw
f, g = new('impact', ('palm', (0, 0, 0)), *[(f'f{k}', (0, 0, 0)) for k in range(5)], *[(f'c{k}', (0, 0, 0)) for k in range(14)], ('dust', (0, 0, 0)), ('mat', (0, 0, 0)))
rnd = random.Random(8)
f.part('mat', 'mat').glow('mat')
for i in range(9): blot(f, (128 * (i % 3 - 1), 128 * (i // 3 - 1)), 74, DOUGH2, 50 + i, y=3, rough=.15)
f.part('palm', 'palm').glow('paw')
rows = [(0, 118), (80, 82), (160, 96), (225, 112), (262, 84)]
V = [[f.v(sin(tau * k / 10) * r, y, cos(tau * k / 10) * r * .7) for k in range(10)] for y, r in rows]
for j in range(4):
    for k in range(10):
        l = (k + 1) % 10; c = DOUGH2 if j == 0 else (DOUGH if j < 3 else DOUGH3)
        f.tri(V[j][k], V[j][l], V[j + 1][k], c); f.tri(V[j][l], V[j + 1][l], V[j + 1][k], c)
top = f.v(0, 275, 0)
for k in range(10): f.tri(V[4][k], V[4][(k + 1) % 10], top, DOUGH3)
for k, (x, ht, lean) in enumerate(((-92, 130, -26), (-34, 175, -8), (32, 180, 8), (90, 140, 28), (-140, 70, -80))):
    f.part(f'f{k}', f'f{k}').glow('paw')
    base = (x, 230 if k < 4 else 120, 0)
    for j, (u, r) in enumerate(((0, 40), (.55, 36), (1.0, 26))):
        lump(f, (base[0] + lean * u, base[1] + ht * u, -8 * u * u * 6 + 0), r, [DOUGH2, DOUGH, DOUGH3], k * 5 + j, squash=1.35)
for k in range(14):
    f.part(f'c{k}', f'c{k}').glow('bits')
    lump(f, (0, 24, 0), rnd.uniform(18, 34), [DOUGH2, DOUGH, DOUGH3], k)
f.part('dust', 'dust').glow('dust', 110)
for k in range(18):
    a = tau * k / 18 + rnd.uniform(-.1, .1); r = rnd.uniform(140, 210); f.blob((sin(a) * r, 22, cos(a) * r), rnd.uniform(30, 50), [FLOUR, FLOUR2, FLOUR3], n=5, squash=.7)
T = 66
v = [(rnd.uniform(.6, 1.1), rnd.uniform(.8, 1.4)) for _ in range(14)]


def pose(t):
    p = {}
    up = curve((0, .1), (6, 1.18), (12, .96), (18, 1.02), (38, 1.0), (58, .1), (66, .03))(t)
    p['palm.scale'] = (curve((0, .8), (6, .95), (12, 1.05), (38, 1), (60, 1.4))(t), up, curve((0, .8), (12, 1.05), (60, 1.4))(t))
    for k in range(5):
        close = curve((0, 0.), (10, 0.), (18, 1.), (40, 1.))(t)
        p[f'f{k}.move'] = (-(k - 1.5) * 8 * close if k < 4 else 40 * close, -(1 - up) * 230, -46 * close)
        s = 1 if t < 40 else max(.03, 1 - (t - 40) / 22); p[f'f{k}.scale'] = (s, s, s)
    for k in range(14):
        a = tau * k / 14; rr, vv = v[k]
        d = 60 + 6.5 * rr * t; y = max(0, 14 * vv * t - .36 * t * t)
        p[f'c{k}.move'] = (sin(a) * d, y, cos(a) * d); s = 1 if t < 44 else max(.02, 1 - (t - 44) / 18); p[f'c{k}.scale'] = (s, s * (1 if y > 2 else .4), s)
    s = curve((0, .5), (12, 1.0), (50, 1.3), ease='out')(t); p['dust.scale'] = (s, curve((0, .4), (8, 1.4), (30, .8), (60, .5))(t), s)
    p['dust.fade'] = curve((24, 0), (56, 1))(t); p['mat.fade'] = curve((46, 0), (65, 1))(t); p['bits.fade'] = curve((50, 0), (65, 1))(t); p['paw.fade'] = curve((48, 0), (64, 1))(t)
    return p


finish(f, g, 'impact', pose, T)
