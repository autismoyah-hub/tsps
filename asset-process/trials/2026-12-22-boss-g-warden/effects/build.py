"""LOCKUP's two effects (craft/effect.md): a keyhole is marked on your tile and a square closes on it (4 ticks); then a cell drops over it."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
DARK, RIM, GOLD, GOLD2, HOT = h(3,4,10), h(6,7,40), h(7,7,56), h(8,7,72), h(5,7,48)
IR, IR1, IR2, IR3 = h(0,0,13), h(6,1,20), h(6,1,30), h(8,1,50)
SAND, SAND1, SAND2 = h(7,3,62), h(7,3,48), h(7,3,34)
W = 72


def finish(f, g, name, pose, T, hold=2):
    g.sampled(name, pose, T, hold, loop=False); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


def frame(f, out, inn, col, y):
    for a, b in (((-out, -out), (out, -out)), ((out, -out), (out, out)), ((out, out), (-out, out)), ((-out, out), (-out, -out))):
        k = inn / out; f.mark([a, b, (b[0] * k, b[1] * k), (a[0] * k, a[1] * k)], col, y=y)


# ---------------------------------------------------------------- mark: the warning, 120 cycles
f, g = Fx(), Rig('mark'); g.joint('floor', None, (0, 0, 0)); g.joint('close', 'floor', (0, 0, 0)); g.joint('key', 'floor', (0, 0, 0))
f.part('field', 'floor').glow('field', 110); f.mark([(-W, -W), (W, -W), (W, W), (-W, W)], DARK, y=2)
f.part('rim', 'floor').glow('rim', 0); frame(f, W + 8, W - 8, RIM, 4)
for x in (-1, 1):
    for z in (-1, 1): f.mark([(x * (W + 8), z * (W + 8)), (x * (W + 32), z * (W + 15)), (x * (W + 15), z * (W + 32))], GOLD, y=5)
f.part('close', 'close').glow('close', 0); frame(f, W + 10, W - 2, GOLD2, 7)
# the keyhole: the mark on his back, and on your tile
f.part('keyrim', 'key').glow('key', 0)
def hole(r, cz, w0, w1, z1, col, y):
    f.mark([(r * sin(tau * k / 10), cz + r * cos(tau * k / 10)) for k in range(10)], col, y=y); f.mark([(-w0, cz), (w0, cz), (w1, z1), (-w1, z1)], col, y=y + 1)
hole(29, 13, 16, 29, -48, DARK, 5); hole(22, 13, 9, 20, -42, GOLD, 8)
T = 120
def pose(t):
    s = curve((0, 2.3), (100, 1.0), (120, 1.0), ease='linear')(t); beat = 1 + .09 * max(0, sin(t * tau / curve((0, 40), (80, 16), (120, 12))(t)))
    return {'field.fade': curve((0, 1), (10, 0))(t), 'rim.fade': curve((0, 1), (6, 0))(t), 'close.fade': curve((0, 1), (8, 0), (118, 0))(t), 'key.fade': curve((0, 1), (16, 0))(t),
            'close.scale': (s, 1, s), 'key.scale': (beat, 1, beat)}
finish(f, g, 'mark', pose, T, 3)

# ---------------------------------------------------------------- cell: the hit. It drops over the tile, throws sand, stands, and goes
f, g = Fx(), Rig('cell'); g.joint('floor', None, (0, 0, 0)); g.joint('cage', 'floor', (0, 0, 0))
f.part('cage', 'cage').glow('iron', 0)
for x in (-W, W):
    for z in (-W, W):
        f.bar([(x, 4, z), (x, 232, z)], 8, IR2, 4); f.tongue((x, 232, z), (x * 1.36, 282, z * 1.36), 10, [IR3, IR3, IR2], n=4)
for y, c in ((10, IR1), (232, IR2)):
    for a, b in (((-W, -W), (W, -W)), ((W, -W), (W, W)), ((W, W), (-W, W)), ((-W, W), (-W, -W))): f.bar([(a[0], y, a[1]), (b[0], y, b[1])], 7, c, 4)
for k in (-.38, .38):
    for x, z in ((k, -1), (k, 1), (-1, k), (1, k)): f.bar([(x * W, 10, z * W), (x * W, 232, z * W)], 4, IR3, 4, ends=False)
for a, b in (((-W, 0), (W, 0)), ((0, -W), (0, W))): f.bar([(a[0], 234, a[1]), (b[0], 234, b[1])], 5, IR1, 4)
f.bar([(-20, 236, 0), (-17, 260, 0), (0, 272, 0), (17, 260, 0), (20, 236, 0)], 6, IR3, 4)
f.part('ring', 'floor').glow('ring', 40); g.joint('ring', 'floor', (0, 0, 0)); f.part('ring', 'ring'); f.disc(70, 108, SAND, 16, y=3, wobble=lambda k: 1 + .12 * sin(k * 2.7)); f.disc(108, 124, SAND2, 16, y=2, wobble=lambda k: 1 + .14 * sin(k * 2.7 + .6))
for k in range(12):
    a = tau * (k + .3) / 12; j = f'd{k}'; g.joint(j, 'floor', (84 * sin(a), 12, 84 * cos(a))); f.part('sand', j).glow('sand', 0); f.blob((84 * sin(a), 12, 84 * cos(a)), 11 if k % 3 else 17, [SAND2, SAND1, SAND], n=4)
for k in range(8):                                                       # embers jet up round the feet of the bars
    a = tau * (k + .5) / 8; j = f'e{k}'; p = (90 * sin(a), 0, 90 * cos(a)); g.joint(j, 'floor', p); f.part('fire', j).glow('fire', 0)
    f.tongue(p, (106 * sin(a), 60 + 24 * (k % 3), 106 * cos(a)), 11, [GOLD2, HOT, h(2,7,38)], n=4, bend=(14 * cos(a), 0, -14 * sin(a)))
T = 54
def pose(t):
    y = curve((0, 250), (4, 0), (7, 34), (11, 0), (54, 0), ease='linear')(t)
    p = {'cage.move': (0, y, 0), 'iron.fade': curve((42, 0), (53, 1))(t), 'ring.fade': curve((0, 1), (3, 1), (5, 0), (20, 0), (38, 1))(t), 'sand.fade': curve((0, 1), (4, 0), (24, 0), (34, 1))(t),
         'fire.fade': curve((0, 1), (4, 0), (16, 0), (26, 1))(t)}
    s = curve((0, .5), (4, .8), (14, 1.2), (38, 1.42), ease='out')(t); p['ring.scale'] = (s, 1, s)
    for k in range(12):
        a = tau * (k + .3) / 12; u = max(0, t - 4); d = (2.4 + k % 3 * .7) * u; up = (6 + k * 5 % 4 * 1.1) * u - .26 * u * u; p[f'd{k}.move'] = (d * sin(a), max(-10, up), d * cos(a))
    for k in range(8): v = curve((0, .1), (4, .1), (8, 1.2), (14, .8), (19, 1.0), (27, .2))(t); p[f'e{k}.scale'] = (min(1, v + .2), max(.05, v), min(1, v + .2))
    return p
finish(f, g, 'cell', pose, T)
