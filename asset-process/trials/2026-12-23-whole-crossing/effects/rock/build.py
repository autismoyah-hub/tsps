"""THE TORN-UP BANK. One picture: a lump of river bank, stone and sod, comes over; it breaks on you to one side. Answer: protect from missiles (four ticks)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
rnd = random.Random(3)
f, g = new('projectile', ('body', (0, 0, 0)), ('c0', (0, 0, 0)), ('c1', (0, 0, 0)))
f.part('body', 'body').glow('body'); lump(f, (0, 0, 0), 58, [SOIL, SOIL2, STONE2, STONE], rnd, n=7); lump(f, (28, 20, 22), 30, [SOIL2, STONE2, STONE3], rnd, n=5); drop(f, (-20, 22, 26), 18, h(14, 4, 26), (-14, 16, 18)); drop(f, (8, -24, 26), 15, SOIL, (4, -20, 22))
for i in range(2):
    f.part(f'c{i}', f'c{i}').glow(f'c{i}')
    for k in range(5): drop(f, (rnd.uniform(-26, 26), rnd.uniform(-26, 22), 52 + rnd.uniform(0, 34)), rnd.uniform(4, 9), rnd.choice((SOIL, SOIL2, STONE2)), (rnd.uniform(-5, 5), 0, 9))


def pose(t):
    u = tau * t / 40; p = {'body': (18 * sin(u), 22 * sin(u + 1), 16 * cos(u))}
    for i in range(2): q = ((t + 20 * i) % 40) / 40; p[f'c{i}.move'] = (0, -60 * q * q, 70 * q); p[f'c{i}.fade'] = max(0, (q - .55) / .45)
    return p


finish(f, g, 'projectile', pose, 40, 4, loop=True)
GR = 7; rnd = random.Random(8)
f, g = new('impact', ('big', (18, 40, 20)), ('half', (-30, 40, 10)), ('dust', (10, 10, 20)), ('dust2', (-20, 10, 0)), *[(f'd{i}', (0, 60, 0)) for i in range(GR)])
f.part('big', 'big').glow('big'); lump(f, (18, 52, 20), 36, [SOIL, STONE2, STONE], rnd, n=6); f.part('half', 'half').glow('big'); lump(f, (-26, 48, 4), 25, [SOIL2, STONE2, STONE3], rnd, n=5)
f.part('dust', 'dust').glow('dust', 40); [puff(f, (rnd.uniform(-20, 80), rnd.uniform(16, 70), rnd.uniform(-10, 70)), rnd.uniform(20, 38), rnd.choice((DUST, DUST2, SOIL3)), rnd) for _ in range(6)]
f.part('dust2', 'dust2').glow('dust', 40); [puff(f, (rnd.uniform(-70, 10), rnd.uniform(8, 36), rnd.uniform(-40, 40)), rnd.uniform(14, 26), rnd.choice((DUST2, SOIL3)), rnd) for _ in range(5)]
V = []
for i in range(GR):
    f.part(f'd{i}', f'd{i}').glow('bits'); a = tau * (i + rnd.random() * .7) / GR; V.append((sin(a) * rnd.uniform(1.6, 4.2) + .9, rnd.uniform(5, 11), cos(a) * rnd.uniform(1.6, 4.2) + 1.2))
    for k in range(6): drop(f, (sin(a) * rnd.uniform(6, 50), 50 + rnd.uniform(-30, 40), cos(a) * rnd.uniform(6, 50)), rnd.uniform(5, 14), rnd.choice((SOIL, SOIL2, SOIL2, STONE2, STONE)), (rnd.uniform(-7, 7), rnd.uniform(-2, 10), rnd.uniform(-7, 7)))


def pose(t):
    fly = lambda v, t: (v[0] * t, max(-46, v[1] * t - .4 * t * t), v[2] * t); s = curve((0, .5), (5, 1.0), (16, 1.35), (44, 1.9))(t)
    p = {'big.move': fly((1.7, 3.0, 2.2), t), 'big': (9 * min(t, 20), 0, -5 * min(t, 20)), 'half.move': fly((-2.6, 4.6, .8), t), 'half': (-8 * min(t, 24), 0, 9 * min(t, 24)), 'big.fade': curve((0, 0), (30, 0), (46, 1))(t), 'bits.fade': curve((0, 0), (28, 0), (44, 1))(t), 'dust.scale': (s, s * curve((0, .7), (10, 1), (44, .8))(t), s), 'dust.move': (.5 * t, .7 * t, .8 * t), 'dust2.scale': (s, s * .8, s), 'dust2.move': (-.9 * t, .3 * t, 0), 'dust.fade': curve((0, 0), (12, 0), (42, 1))(t)}
    for i, v in enumerate(V): p[f'd{i}.move'] = fly(v, t)
    return p


finish(f, g, 'impact', pose, 48, 2)
