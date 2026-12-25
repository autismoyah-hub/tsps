"""The change: the oven breathes on him: a sheet of fire from below and a cloud of flour and steam (on the boss, as he sinks)."""
import sys, math, random; sys.path.insert(0, '..')
from lib import *

rnd = random.Random(21)
f, g = new('burst', ('fire', (0, 0, 0)), ('smoke', (0, 0, 0)), ('bits', (0, 0, 0)))
f.part('fire', 'fire').glow('fire', 40)
for k in range(22):
    a = tau * k / 22; r = 300 + rnd.uniform(-30, 30); x, z = sin(a) * r, cos(a) * r
    f.tongue((x, 0, z), (x * .85, rnd.uniform(170, 340), z * .85), 38, [HOT, HOT2, HOT3], n=4)
f.part('smoke', 'smoke').glow('smoke', 90)
for k in range(30):
    a = tau * k / 30 + rnd.uniform(-.1, .1); r = rnd.uniform(200, 320); f.blob((sin(a) * r, rnd.uniform(60, 320), cos(a) * r), rnd.uniform(40, 70), [FLOUR, STEAM, STEAM2], n=5)
f.part('bits', 'bits').glow('bits')
for k in range(24):
    a = tau * k / 24; lump(f, (sin(a) * 330, rnd.uniform(40, 260), cos(a) * 330), rnd.uniform(10, 22), [FLOUR2, FLOUR], k)


def pose(t):
    u = curve((0, .05), (30, 1.0), (70, 1.25), (100, .2), (120, .05))(t)
    s = curve((0, .8), (120, 1.3))(t)
    return {'fire.scale': (curve((0, 1.1), (60, .9), (120, .8))(t), max(.04, u), curve((0, 1.1), (60, .9), (120, .8))(t)), 'fire.fade': curve((70, 0), (104, 1))(t),
            'smoke.scale': (s, curve((0, .2), (44, 1.0), (120, 1.5))(t), s), 'smoke.fade': curve((0, 1), (20, 1), (34, 0), (76, 0), (118, 1))(t),
            'bits': (0, t * 2, 0), 'bits.scale': (s, curve((0, .2), (50, 1.2), (120, 1.3))(t), s), 'bits.fade': curve((80, 0), (118, 1))(t)}


finish(f, g, 'burst', pose, 120, 3)
