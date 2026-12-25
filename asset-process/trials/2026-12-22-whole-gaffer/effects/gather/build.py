"""GATHER. One picture: he throws the gob he gathered; it flies dragging a thread of glass, and it splashes on you into a crown that runs and dies.
The warning is the gob itself, growing in front of the bulb (in his own clip). Answer: protect from missiles."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *

# ---------------------------------------------------------------- in flight: a heavy drop nose first, the thread it was pulled off by, three beads
f, g = new('projectile', ('drop', (0, 0, 0)), ('head', (0, 0, 0)), ('t', (0, 0, 20)), ('b0', (13, 8, 180)), ('b1', (-16, -5, 236)), ('b2', (3, -16, 290)))
f.part('head', 'head')
f.turned((0, 0, 0), [(-72, 19), (-50, 52), (-14, 68), (30, 54), (70, 24)], [M_HOT, M_GOLD, M_MID, M_DEEP], n=8, axis='back', close=(M_HOT, True))
f.part('thread', 't')
f.tongue((0, 0, 52), (8, 5, 260), 32, [M_MID, M_DEEP, M_DARK], n=4, bend=(8, 8, 0))
for i, (x, y) in enumerate(((24, -10), (-26, 8))):
    f.tongue((x * .7, y * .7, 28), (x * 1.8, y * 1.8, 172), 20, [M_GOLD, M_MID, M_DEEP], n=4)
for i, (x, y, z, r) in enumerate(((13, 8, 180, 18), (-16, -5, 236, 14), (3, -16, 290, 11))):
    f.part('beads', f'b{i}'); f.blob((x, y, z), r, [M_DEEP, M_MID, M_GOLD], n=4)


def pose(t):
    u = t / 24
    p = {'drop': (0, 0, 8 * sin(tau * u)), 'head.scale': (1 + .08 * sin(tau * u * 2), 1 - .08 * sin(tau * u * 2), 1 + .06 * cos(tau * u * 2)),
         't.scale': (1, 1, 1 + .2 * sin(tau * u * 2 + 1)), 't': (0, 0, -16 * sin(tau * u))}
    for i in range(3):
        w = (u * 2 + i / 3) % 1; s = 1.2 - .8 * w; p[f'b{i}.move'] = (0, 0, -40 + 66 * w); p[f'b{i}.scale'] = (s, s, s)
    return p


f.P = [tuple(round(c * .84) for c in q) for q in f.P]
for j in g.J.values(): j['pivot'] = tuple(c * .84 for c in j['pivot'])
finish(f, g, 'projectile', lambda t: {k: (tuple(c * .84 for c in v) if k.endswith('.move') else v) for k, v in pose(t).items()}, 24, 2, loop=True)

# ---------------------------------------------------------------- the splash on the player: a crown of molten glass stands up round them, beads fly, it slumps
N = 8
f, g = new('impact', ('wall', (0, 0, 0)), ('flash', (0, 100, 0)), *[(f'd{k}', (84 * sin(tau * k / N), 130, 84 * cos(tau * k / N))) for k in range(N)])
f.part('crown', 'wall').glow('crown')
for k in range(12):
    a = tau * k / 12; l = 250 if k % 2 == 0 else 160; r0, r1 = 84, 124 if k % 2 == 0 else 110
    f.tongue((r0 * sin(a), 0, r0 * cos(a)), (r1 * sin(a), l, r1 * cos(a)), 38, [M_DEEP, M_MID, M_GOLD, M_HOT], n=4, bend=(-12 * sin(a), 0, -12 * cos(a)))
f.part('flash', 'flash').glow('flash', 60)
for k in range(8):
    a = tau * k / 8 + .2; l = 176 if k % 2 else 120
    f.tongue((0, 100, 0), (l * sin(a), 100 + l * .35 * cos(k * 2.1), l * cos(a)), 24, [M_HOT, M_GOLD, M_MID], n=3)
for k in range(N):
    a = tau * k / N
    f.part('drops', f'd{k}').glow('drops'); f.blob((84 * sin(a), 130, 84 * cos(a)), 18 if k % 2 else 13, [M_MID, M_GOLD, M_HOT], n=4)
T = 48


def pose(t):
    rise = curve((0, .5), (6, 1.12), (16, 1), (30, .8), (46, .12))(t); wide = curve((0, .6), (8, 1.0), (46, 1.5))(t)
    fl = curve((0, .5), (4, 1.25), (12, 1.5))(t)
    p = {'wall.scale': (wide, max(.02, rise), wide), 'crown.fade': curve((26, 0), (44, 1))(t), 'flash.scale': (fl, fl, fl), 'flash.fade': curve((4, 0), (14, 1))(t)}
    for k in range(N):
        a = tau * k / N; v = 6.4 + (k * 3 % 4); d = 3.4 * t + (k % 3) * .4 * t; y = v * t - .24 * t * t; s = 1
        if y < -126: y, s = -126, max(.02, 1 - (t - 30) / 12)
        p[f'd{k}.move'] = (d * sin(a), y, d * cos(a)); p[f'd{k}.scale'] = (s, s, s)
    p['drops.fade'] = curve((34, 0), (46, 1))(t)
    return p


f.P = [tuple(round(c * .56) for c in q) for q in f.P]
for j in g.J.values(): j['pivot'] = tuple(c * .56 for c in j['pivot'])
finish(f, g, 'impact', lambda t: {k: (tuple(c * .56 for c in v) if k.endswith('.move') else v) for k, v in pose(t).items()}, T)

# ---------------------------------------------------------------- what is left on the floor where it splashed (on the TILE, not the player): drops that cool and go
import random
rnd = random.Random(8)
f, g = new('spill', ('a', (0, 0, 0)), ('cool', (0, 0, 0)))
f.part('hot', 'a').glow('hot', 250)
for k in range(11):
    a = rnd.uniform(0, tau); r = rnd.uniform(26, 118); s_ = rnd.uniform(11, 24)
    f.disc(0, s_, M_MID, 6, y=3, at=(r * sin(a), r * cos(a)), wobble=lambda i, k=k: 1 + .35 * sin(i * 2.1 + k))
    f.disc(0, s_ * .5, M_HOT, 5, y=6, at=(r * sin(a) - 2, r * cos(a) - 2))
f.part('glass', 'cool').glow('glass', 250)
for k in range(9):
    a = rnd.uniform(0, tau); r = rnd.uniform(30, 120)
    lying(f, r * sin(a), r * cos(a), rnd.uniform(30, 58), rnd.uniform(13, 21), rnd.uniform(0, tau), AMBERG if k % 3 else GREENG, y=4)
T = 150


def pose(t):
    w = curve((0, .4), (10, 1), (150, 1.04))(t)
    p = {'a.scale': (w, 1, w), 'cool.scale': (w, 1, w), 'hot.fade': curve((0, -.4), (4, -1), (46, -1), (80, 0), (150, 0))(t), 'glass.fade': curve((0, 0), (50, 0), (76, -1), (112, -1), (146, 0))(t)}
    for part, joint in (('hot', 'a'), ('glass', 'cool')):              # unseen is not there
        if p[part + '.fade'] >= -.001: p[joint + '.scale'] = (.02, .02, .02); p[part + '.fade'] = .04
    return p


finish(f, g, 'spill', pose, T, 3)
