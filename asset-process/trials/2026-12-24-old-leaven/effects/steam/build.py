"""STEAM: the baked loaf is as hot as the oven: the flags under and round him glow in cracks, then the steam bursts out of them."""
import sys, math, random; sys.path.insert(0, '..')
from lib import *

RAD = 580
rnd = random.Random(12)


def crack(f, pts, wide, col, y):
    for i in range(len(pts) - 1):
        (x1, z1), (x2, z2) = pts[i], pts[i + 1]; dx, dz = x2 - x1, z2 - z1; L = math.hypot(dx, dz) or 1; nx, nz = -dz / L, dx / L
        w1 = wide * (1 - .75 * i / (len(pts) - 1)); w2 = wide * (1 - .75 * (i + 1) / (len(pts) - 1))
        f.mark([(x1 + nx * w1, z1 + nz * w1), (x2 + nx * w2, z2 + nz * w2), (x2 - nx * w2, z2 - nz * w2), (x1 - nx * w1, z1 - nz * w1)], col, y)


f, g = new('warning', ('glow', (0, 0, 0)), *[(f'c{j}', (0, 0, 0)) for j in range(3)], ('rim', (0, 0, 0)), ('puff', (0, 0, 0)))
f.part('glow', 'glow').glow('bed', 150)
f.disc(0, RAD, h(3, 5, 22), n=28, y=2)
f.part('rim', 'rim').glow('rim', 0)
for k in range(44):
    a = tau * k / 44 + rnd.uniform(-.04, .04); r = RAD - 20 - rnd.uniform(0, 44); blot(f, (sin(a) * r, cos(a) * r), rnd.uniform(30, 52), (HOT, HOT, HOT2)[k % 3], k, y=7, n=7, rough=.45)
spokes = []
for k in range(11):
    a = tau * k / 11 + rnd.uniform(-.15, .15); pts = [(sin(a) * 40, cos(a) * 40)]; d = 40
    for j in range(5): d += (RAD - 70) / 5; b = a + rnd.uniform(-.17, .17); pts.append((sin(b) * d, cos(b) * d))
    spokes.append(pts)
for j in range(3):
    f.part(f'c{j}', f'c{j}').glow(f'cr{j}', 0)
    for pts in spokes: crack(f, pts, (30, 17, 7)[j], (HOT, HOT2, HOT3)[j], 9 + j * 2)
f.part('puff', 'puff').glow('puff', 130)
for k in range(22):
    a, r = rnd.uniform(0, tau), rnd.uniform(140, RAD - 40); f.blob((sin(a) * r, 40, cos(a) * r), rnd.uniform(18, 30), [STEAM2, STEAM, STEAM], n=5, squash=.8)


def pose(t):
    p = {}
    s = curve((0, .5), (26, 1.0), (180, 1.0))(t); p['glow.scale'] = (s, 1, s); p['rim.scale'] = (s, 1, s)
    p['bed.fade'] = curve((0, .4), (20, 0), (100, 0), (180, -.45))(t)
    for j, t0 in enumerate((10, 60, 110)):
        p[f'cr{j}.fade'] = curve((0, 1), (t0, 1), (t0 + 12, 0), (180, 0))(t)
        u = curve((0, .2), (t0 + 30, 1.0), (180, 1.0))(t); p[f'c{j}.scale'] = (u, 1, u)
    p['puff.fade'] = curve((0, 1), (80, 1), (100, 0), (180, 0))(t)
    p['puff.move'] = (0, ((t * 2.2) % 44) if t > 80 else 0, 0)
    u = curve((80, .3), (180, 1.3))(t); p['puff.scale'] = (1, u, 1)
    return p


finish(f, g, 'warning', lambda t: pose(t * 180 / 210), 210, 3)

f, g = new('impact', *[(f'j{k}', (0, 0, 0)) for k in range(4)], *[(f'u{k}', (0, 0, 0)) for k in range(4)], ('flash', (0, 0, 0)))
spots = [(sin(a) * r, cos(a) * r) for r, n in ((190, 7), (340, 11), (490, 15)) for a in (tau * (k + r * .01) / n for k in range(n))]
f.part('flash', 'flash').glow('flash', 205)
f.disc(0, RAD, h(8, 5, 70), n=28, y=4)
for j in range(4):
    f.part(f'j{j}', f'j{j}').glow(f'st{j}', 90)
    for i, (x, z) in enumerate(spots):
        if i % 4 == j:
            f.tongue((x, 0, z), (x + rnd.uniform(-20, 20), rnd.uniform(120, 200), z + rnd.uniform(-20, 20)), 30, [HOT2, STEAM, STEAM], n=4)
    f.part(f'u{j}', f'u{j}').glow(f'pf{j}', 120)
    for i, (x, z) in enumerate(spots):
        if i % 4 == j:
            f.blob((x, rnd.uniform(130, 190), z), rnd.uniform(44, 64), [STEAM2, STEAM, STEAM], n=6, squash=.85)
            f.blob((x + rnd.uniform(-40, 40), rnd.uniform(220, 310), z + rnd.uniform(-40, 40)), rnd.uniform(30, 46), [STEAM2, STEAM, STEAM], n=6, squash=.85)


def pose(t):
    p = {}
    for j in range(4):
        t0 = j * 3
        p[f'j{j}.scale'] = (1, max(.03, curve((0, .05), (t0 + 1, .15), (t0 + 7, 1.2), (t0 + 20, .8), (40, .05))(t)), 1); p[f'st{j}.fade'] = curve((20, 0), (36, 1))(t)
        u = curve((0, .15), (t0 + 2, .3), (t0 + 14, 1.0), (64, 1.5), ease='out')(t)
        p[f'u{j}.scale'] = (u, u, u); p[f'u{j}.move'] = (0, t * 2.4, 0); p[f'pf{j}.fade'] = curve((0, 1), (t0 + 2, 1), (t0 + 6, 0), (28, 0), (62, 1))(t)
    p['flash.fade'] = curve((6, 0), (30, 1))(t)
    return p


finish(f, g, 'impact', pose, 64, 2)
