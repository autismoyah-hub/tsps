"""A CLOD OF THE FIELD, kicked at you: earth below, turf on top, roots behind. It breaks on you. Answer: protect from missiles (four ticks)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
rnd = random.Random(3)
f, g = new('projectile', ('body', (0, 0, 0)), ('c0', (0, 0, 0)), ('c1', (0, 0, 0)))
f.part('body', 'body').glow('body'); lump(f, (0, -8, 0), 52, [EARTH, EARTH2, EARTH2, EARTH3], rnd, n=7, squash=.7)
top = [f.v(sin(tau * k / 7) * 50 * rnd.uniform(.9, 1.15), 22 + rnd.uniform(-5, 7), cos(tau * k / 7) * 50 * rnd.uniform(.9, 1.15)) for k in range(7)]; m = f.v(2, 44, 0); lo = [f.v(sin(tau * k / 7) * 54, 4 + rnd.uniform(-8, 4), cos(tau * k / 7) * 54) for k in range(7)]
for k in range(7): j = (k + 1) % 7; f.tri(top[k], top[j], m, SOD if k % 2 else SOD2); f.quad(lo[k], lo[j], top[j], top[k], SOD2); f.quad(top[k], top[j], lo[j], lo[k], SOD2)
for q in range(4): drop(f, (rnd.uniform(-26, 26), rnd.uniform(-40, -20), 40), 11, EARTH, (rnd.uniform(-6, 6), -8, 26))
for i in range(2):
    f.part(f'c{i}', f'c{i}').glow(f'c{i}')
    for k in range(5): drop(f, (rnd.uniform(-26, 26), rnd.uniform(-26, 22), 48 + rnd.uniform(0, 34)), rnd.uniform(4, 9), rnd.choice((EARTH, EARTH2, SOD)), (rnd.uniform(-5, 5), 0, 9))
def pose(t):
    u = tau * t / 40; p = {'body': (22 * sin(u), 26 * sin(u + 1), 18 * cos(u))}
    for i in range(2): q = ((t + 20 * i) % 40) / 40; p[f'c{i}.move'] = (0, -60 * q * q, 70 * q); p[f'c{i}.fade'] = max(0, (q - .55) / .45)
    return p
finish(f, g, 'projectile', pose, 40, 4, loop=True)
GR = 7; rnd = random.Random(8)
f, g = new('impact', ('big', (18, 40, 20)), ('sod', (-20, 70, 10)), ('dust', (10, 10, 20)), *[(f'd{i}', (0, 60, 0)) for i in range(GR)])
f.part('big', 'big').glow('big'); lump(f, (18, 52, 20), 32, [EARTH, EARTH2, EARTH3], rnd, n=6)
f.part('sod', 'sod').glow('big'); lump(f, (-22, 72, 4), 26, [EARTH, SOD2, SOD], rnd, n=5, squash=.45)
f.part('dust', 'dust').glow('dust', 40); [puff(f, (rnd.uniform(-60, 60), rnd.uniform(14, 70), rnd.uniform(-40, 60)), rnd.uniform(17, 32), rnd.choice((EARTH3, DUST2, EARTH2)), rnd) for _ in range(8)]
V = []
for i in range(GR):
    f.part(f'd{i}', f'd{i}').glow('bits'); a = tau * (i + rnd.random() * .7) / GR; V.append((sin(a) * rnd.uniform(1.6, 4.2), rnd.uniform(5, 11), cos(a) * rnd.uniform(1.6, 4.2) + 1.2))
    for k in range(6): drop(f, (sin(a) * rnd.uniform(6, 50), 50 + rnd.uniform(-30, 40), cos(a) * rnd.uniform(6, 50)), rnd.uniform(5, 13), rnd.choice((EARTH, EARTH2, EARTH2, SOD, SOD2)), (rnd.uniform(-7, 7), rnd.uniform(-2, 10), rnd.uniform(-7, 7)))
def pose(t):
    fly = lambda v, t: (v[0] * t, max(-46, v[1] * t - .4 * t * t), v[2] * t); s = curve((0, .5), (5, 1.0), (16, 1.35), (44, 1.8))(t)
    p = {'big.move': fly((1.7, 3.0, 2.2), t), 'big': (9 * min(t, 20), 0, -5 * min(t, 20)), 'sod.move': fly((-2.6, 6.0, .8), t), 'sod': (-10 * min(t, 24), 0, 12 * min(t, 24)), 'big.fade': curve((0, 0), (30, 0), (46, 1))(t), 'bits.fade': curve((0, 0), (28, 0), (44, 1))(t), 'dust.scale': (s, s * curve((0, .7), (10, 1), (44, .8))(t), s), 'dust.move': (0, .7 * t, .5 * t), 'dust.fade': curve((0, 0), (12, 0), (42, 1))(t)}
    for i, v in enumerate(V): p[f'd{i}.move'] = fly(v, t)
    return p
finish(f, g, 'impact', pose, 48, 2)
