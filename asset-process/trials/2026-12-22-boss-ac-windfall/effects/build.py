"""Windfall, the special. shade (120 cycles, under the boss, with its warn clip): a shadow spreads and a gold ring closes onto the
rim of where it will burst. splat (48 cycles, from the landing): cider and pulp thrown out to that rim."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
DARK, DARK2 = h(5, 4, 12), h(5, 4, 20)
GOLD, GOLD2, LIGHT = h(8, 7, 54), h(7, 7, 40), h(9, 7, 70)
CIDER, CIDER2, FOAM = h(7, 6, 44), h(6, 6, 30), h(9, 4, 76)
PULP, PULP2, SKIN = h(9, 3, 90), h(8, 4, 68), h(0, 6, 36)
R0 = 300                                                        # the rim: the boss's three tiles and one round them


def finish(f, g, name, pose, T, hold=3):
    g.sampled(name, pose, T, hold, loop=False)
    m = f.done(g)
    m.save(name + '.bin')
    g.write('clips/' + name)


f, g = Fx(), Rig('shade')
g.joint('floor', None, (0, 0, 0))
g.joint('pit', 'floor', (0, 0, 0))
g.joint('close', 'floor', (0, 0, 0))
g.joint('rim', 'floor', (0, 0, 0))
f.part('pit', 'pit').glow('pit', 150)
for a, b in ((0, 90), (90, 160), (160, 220)):
    f.disc(a, b, DARK, 20, y=3)
f.part('rim', 'rim').glow('rim', 6)
f.disc(R0 - 8, R0 + 6, DARK2, 32, y=14)
f.disc(R0 + 6, R0 + 30, GOLD, 32, y=15, wobble=lambda k: 1 + .025 * (k % 2))
f.part('close', 'close').glow('close', 22)
f.disc(R0 - 4, R0 + 18, LIGHT, 32, y=18)
f.disc(R0 + 18, R0 + 30, GOLD2, 32, y=18)


def shade(t):
    a = curve((0, .15), (40, .45), (108, 1.25), (120, 1.3))(t)
    c = curve((0, 1.75), (108, 1.06), (120, 1.0), ease='linear')(t)
    beat = 1 + .012 * sin(t * .55) * min(1, t / 90)
    return {'pit.scale': (a, 1, a), 'close.scale': (c, 1, c), 'rim.scale': (beat, 1, beat),
            'pit.fade': curve((0, .4), (100, -.25), (120, -.3))(t), 'rim.fade': curve((0, .9), (14, 0))(t)}


finish(f, g, 'shade', shade, 120)

f, g = Fx(), Rig('splat')
g.joint('floor', None, (0, 0, 0))
g.joint('wall', 'floor', (0, 0, 0))
g.joint('pool', 'floor', (0, 0, 0))
f.part('pool', 'pool').glow('pool', 118)
for a, b in ((120, 180), (180, 240), (240, 292)):
    f.disc(a, b, CIDER2 if a > 200 else CIDER, 24, y=4 + a // 60, wobble=lambda k: 1 + .09 * sin(k * 1.9) + .05 * sin(k * 4.1))
f.part('wall', 'wall').glow('wall', 0)
n = 22
for k in range(n):
    a = tau * k / n
    r = 232 + 26 * sin(k * 2.3)
    tall = 64 + 40 * (k % 3 == 0) + 16 * sin(k * 3.7)
    f.tongue((r * sin(a), 0, r * cos(a)), ((r + 52) * sin(a), tall, (r + 52) * cos(a)), 30, [CIDER2, CIDER, FOAM], n=4)
chunks = []
for k in range(16):
    a = tau * (k + .37) / 16
    j = f'c{k}'
    g.joint(j, 'floor', (160 * sin(a), 30, 160 * cos(a)))
    f.part(j, j).glow('bits', 0)
    big = 1.4 if k % 4 == 0 else 1.
    f.blob((160 * sin(a), 30, 160 * cos(a)), 17 * big, [SKIN, SKIN, SKIN] if k % 3 == 0 else [PULP, PULP2, PULP2], n=5)
    chunks.append((j, a, 3.6 + 1.6 * ((k * 7) % 5) / 4, 5.0 + 2.4 * ((k * 3) % 4) / 3))


def splat(t):
    w = curve((0, .7), (7, 1.06), (16, 1.18), (48, 1.24))(t)
    up = curve((0, .8), (6, 1.25), (16, .9), (30, .2), (48, .05))(t)
    p = {'wall.scale': (w, max(.02, up), w), 'pool.scale': (curve((0, .6), (12, 1.0), (48, 1.04))(t), 1, curve((0, .6), (12, 1.0), (48, 1.04))(t)),
         'wall.fade': curve((18, 0), (32, 1))(t), 'pool.fade': curve((26, 0), (44, 1))(t), 'bits.fade': curve((28, 0), (40, 1))(t)}
    for j, a, out, rise in chunks:
        y = max(-24, rise * t - .24 * t * t)
        d = out * min(t, 30)
        p[j + '.move'] = (d * sin(a), y, d * cos(a))
        p[j] = (t * 9, t * 5, 0)
    return p


finish(f, g, 'splat', splat, 48, 2)
