"""THE SLAP. A hand as big as a cart comes down where you stand: the sod jumps, to one side more than the other. Answer: protect from melee (four ticks)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
GR = 7; rnd = random.Random(14)
f, g = new('impact', ('dust', (0, 6, 0)), ('sod', (0, 0, 0)), ('sod2', (0, 0, 0)), *[(f'd{i}', (0, 10, 0)) for i in range(GR)])
f.part('dust', 'dust').glow('dust', 60)
for k in range(11): a = tau * k / 11 + rnd.uniform(-.3, .3); r = rnd.uniform(56, 104); puff(f, (sin(a) * r, rnd.uniform(8, 26), cos(a) * r), rnd.uniform(13, 28), rnd.choice((DUST2, SOIL3, DUST2)), rnd)
for name, n in (('sod', 9), ('sod2', 7)):
    f.part(name, name).glow('sod')
    for k in range(n): a = tau * k / n + rnd.uniform(-.3, .3); r = rnd.uniform(46, 96); drop(f, (sin(a) * r, 0, cos(a) * r), rnd.uniform(12, 24), rnd.choice((SOIL, SOIL2, h(13, 4, 26))), (sin(a) * 22, rnd.uniform(14, 40), cos(a) * 22))
V = []
for i in range(GR):
    f.part(f'd{i}', f'd{i}').glow('bits'); a = tau * (i + rnd.random() * .7) / GR; V.append((sin(a) * rnd.uniform(1.8, 4.4) + .8, rnd.uniform(4, 9), cos(a) * rnd.uniform(1.8, 4.4)))
    for k in range(5): drop(f, (sin(a) * rnd.uniform(40, 80), rnd.uniform(4, 34), cos(a) * rnd.uniform(40, 80)), rnd.uniform(4, 11), rnd.choice((SOIL, SOIL2, SOIL2, STONE2)), (rnd.uniform(-5, 5), rnd.uniform(0, 9), rnd.uniform(-5, 5)))


def pose(t):
    s = curve((0, .6), (6, 1.05), (18, 1.3), (44, 1.55))(t); p = {'dust.scale': (s, curve((0, .4), (8, 1.1), (44, 1.5))(t), s), 'dust.fade': curve((0, 0), (10, 0), (40, 1))(t), 'sod.scale': (1, curve((0, .3), (4, 1.4), (10, .8), (44, .4))(t), 1), 'sod2.scale': (1.15, curve((0, .02), (3, .3), (8, 1.5), (15, .7), (44, .3))(t), 1.15), 'sod.fade': curve((0, 0), (28, 0), (44, 1))(t), 'bits.fade': curve((0, 0), (24, 0), (40, 1))(t)}
    for i, v in enumerate(V): p[f'd{i}.move'] = (v[0] * t, max(-20, v[1] * t - .42 * t * t), v[2] * t)
    return p


finish(f, g, 'impact', pose, 46, 2)
