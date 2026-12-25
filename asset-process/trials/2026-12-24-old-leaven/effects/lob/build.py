"""LOB: a pinch of himself with the currants still in it, end over end; it goes flat on whoever it meets."""
import sys, math, random; sys.path.insert(0, '..')
from lib import *

f, g = new('projectile', ('ball', (0, 0, 0)))
f.part('ball', 'ball')
lump(f, (0, 0, 0), 68, [DOUGH2, DOUGH, DOUGH3], 4, n=8)
rnd = random.Random(2)
for k in range(6):
    a, b = rnd.uniform(0, tau), rnd.uniform(-.7, .8)
    lump(f, (sin(a) * cos(b) * 66, sin(b) * 66, cos(a) * cos(b) * 66), 14, [CURRANT], k, n=5)
for k in range(4):                                   # strings it drags
    x = (-28, 22, -6, 14)[k]; y = (-10, 6, 26, -30)[k]
    f.tongue((x, y, 34), (x * 1.5, y * 1.3, 92 + 12 * k), 15, [DOUGH, DOUGH, DOUGH3], n=4)
T = 30
finish(f, g, 'projectile', lambda t: {'ball': (t * 12, 0, t * 6)}, T, 2, loop=True)

f, g = new('impact', ('flat', (0, 0, 0)), *[(f'c{k}', (0, 90, 0)) for k in range(12)], ('dust', (0, 90, 0)))
rnd = random.Random(9)
f.part('flat', 'flat').glow('flat')
for k in range(7):
    a = tau * k / 7; lump(f, (sin(a) * 34, 100 + cos(a) * 34, -26), 30, [DOUGH2, DOUGH, DOUGH3], k, squash=.8)
for k in range(12):
    f.part(f'c{k}', f'c{k}').glow('bits')
    lump(f, (0, 100, 0), rnd.uniform(10, 24), [CURRANT] if k % 4 == 0 else [DOUGH2, DOUGH, DOUGH3], k)
f.part('dust', 'dust').glow('dust', 120)
for k in range(9):
    a = tau * k / 9; f.blob((sin(a) * 46, 100 + cos(a) * 40, -10), rnd.uniform(24, 36), [FLOUR, FLOUR2, FLOUR3], n=5)


def pose(t):
    p = {'flat.scale': (curve((0, .8), (5, 1.35), (20, 1.25), (40, .6))(t), curve((0, .9), (5, 1.1), (20, .8), (40, .3))(t), curve((0, 1), (6, .5), (40, .3))(t)), 'flat.move': (0, -max(0, t - 12) * 2.2, 0)}
    for k in range(12):
        a = tau * k / 12 + .2
        p[f'c{k}.move'] = (sin(a) * 5 * t, cos(a) * 4 * t + 4 * t - .3 * t * t, 0); s = max(.02, 1 - max(0, t - 18) / 20); p[f'c{k}.scale'] = (s, s, s)
    s = curve((0, .4), (10, 1.2), (36, 1.6))(t); p['dust.scale'] = (s, s, s); p['dust.fade'] = curve((10, 0), (36, 1))(t)
    p['flat.fade'] = curve((28, 0), (40, 1))(t); p['bits.fade'] = curve((24, 0), (38, 1))(t)
    return p


finish(f, g, 'impact', pose, 42)
