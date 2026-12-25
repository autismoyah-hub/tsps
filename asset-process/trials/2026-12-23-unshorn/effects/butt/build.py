"""THE BUTT lands: a crown of earth thrown up from under your feet, away from his horns, and wool in it. Answer: protect from melee."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
rnd = random.Random(5); GR = 6
f, g = new('impact', ('ring', (0, 0, 0)), *[(f'w{i}', (0, 0, 0)) for i in range(GR)], *[(f'd{i}', (0, 40, 0)) for i in range(GR)])
f.part('ring', 'ring').glow('ring', 60)
for k in range(11): a = tau * k / 11 + rnd.uniform(-.1, .1); strip(f, (sin(a) * 34, cos(a) * 34), (sin(a) * rnd.uniform(66, 104), cos(a) * rnd.uniform(66, 104)), rnd.uniform(9, 15), 3, 4, rnd.choice((CHALK3, EARTH3, DUST)))
V = []
for i in range(GR):
    f.part(f'w{i}', f'w{i}').glow('w', 10); a = tau * (i + .5) / GR + rnd.uniform(-.2, .2); hh = rnd.uniform(80, 150)
    for q in range(2): b = a + rnd.uniform(-.4, .4); r = rnd.uniform(24, 40); k = hh * (1 if q == 0 else .6); f.tongue((sin(b) * r, 0, cos(b) * r), (sin(b) * (r + k * .55), k, cos(b) * (r + k * .55)), rnd.uniform(14, 24), rnd.choice(([EARTH, EARTH2, EARTH3], [EARTH, EARTH2, DUST])), n=5, belly=.4)
    f.part(f'd{i}', f'd{i}').glow('bits'); V.append((sin(a) * rnd.uniform(2, 4.4), rnd.uniform(5, 10), cos(a) * rnd.uniform(2, 4.4)))
    for q in range(5): drop(f, (sin(a) * rnd.uniform(8, 40), 40 + rnd.uniform(-24, 40), cos(a) * rnd.uniform(8, 40)), rnd.uniform(5, 12), (EARTH, EARTH2, WOOL2, EARTH2, WOOL)[q], (rnd.uniform(-7, 7), rnd.uniform(-2, 9), rnd.uniform(-7, 7)))
def pose(t):
    r = curve((0, .4), (6, 1.05), (30, 1.35))(t); p = {'ring.scale': (r, 1, r), 'ring.fade': curve((0, 0), (12, 0), (34, 1))(t), 'w.fade': curve((0, 0), (12, 0), (26, 1))(t), 'bits.fade': curve((0, 0), (22, 0), (36, 1))(t)}
    for i in range(GR): y = curve((0, .3), (4, 1.12), (10, .9), (20, .35), (26, .04))(max(0, t - i % 2)); p[f'w{i}.scale'] = (1, y, 1); v = V[i]; p[f'd{i}.move'] = (v[0] * t, max(-34, v[1] * t - .42 * t * t), v[2] * t)
    return p
finish(f, g, 'impact', pose, 38, 2)
