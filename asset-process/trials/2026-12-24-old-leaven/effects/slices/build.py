"""SLICES: as the loaf goes over, crumbs jump and steam comes off the crumb, a wisp for every slice (on the ground under his middle, with the death)."""
import sys, math, random; sys.path.insert(0, '..')
from lib import *

rnd = random.Random(5); CR, CR2, CB = h(8, 3, 86), h(7, 3, 66), h(4, 5, 22); NC = 26
f, g = new('crumbs', *[(f'w{k}', (0, 0, 0)) for k in range(6)], *[(f'c{k}', (0, 0, 0)) for k in range(NC)])
for k in range(6):
    f.part(f'w{k}', f'w{k}').glow(f'w{k}', 130); z = -120 + 50 * k; x = (-50, 44, -20, 66, -70, 20)[k]
    for j in range(5): f.blob((x + 16 * sin(j * 1.4 + k), 40 + 46 * j, z + 10 * cos(j)), 34 - 3 * j, [STEAM, STEAM2, STEAM], n=5)
for k in range(NC):
    f.part(f'c{k}', f'c{k}').glow('bits'); lump(f, (0, 10, 0), rnd.uniform(7, 17), [CB] if k % 3 == 0 else [CR2, CR, CR], k, n=5)
v = [(rnd.uniform(0, tau), rnd.uniform(.7, 1.3), rnd.uniform(.7, 1.3), 66 + 8 * (k % 6)) for k in range(NC)]


def pose(t):
    p = {}
    for k in range(6):
        t0 = 72 + 8 * k; u = max(0., (t - t0) / 120); p[f'w{k}.scale'] = (.7 + .5 * u, max(.03, min(1.3, u * 2.2)), .7 + .5 * u); p[f'w{k}.move'] = (24 * u, 110 * u, 0); p[f'w{k}.fade'] = curve((0, 1), (t0, 1), (t0 + 16, 0), (t0 + 60, .3), (t0 + 118, 1))(t)
    for k, (a, r, up, t0) in enumerate(v):
        s = max(0., t - t0); y = 9 * up * s - .3 * s * s; land = 30 * up; q = min(s, land); p[f'c{k}.move'] = (sin(a) * (90 + 4.6 * r * q), max(0, y) + 6, cos(a) * (90 + 4.6 * r * q)); z = 0.02 if s <= 0 else 1; p[f'c{k}.scale'] = (z, z, z); p[f'c{k}'] = (q * 14, 0, q * 9)
    p['bits.fade'] = curve((200, 0), (236, 1))(t); return p


finish(f, g, 'crumbs', pose, 240, 4)
