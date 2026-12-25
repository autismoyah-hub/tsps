"""CULLET. One picture: his fists strike, and broken glass stands up out of the floor under you. A SQUARE, three tiles a side, cracks into being at your feet
and shuts inward for as long as you have (90 cycles, three ticks); then the shards. Answer: step out of the square."""
import sys, pathlib, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *

HALF = 192                                   # three tiles
rnd = random.Random(4)
SPOKES = []
for k in range(8):
    a = tau * k / 8 + rnd.uniform(-.2, .2); end = HALF * (1.02 if k % 2 == 0 else .86) / max(abs(sin(a)), abs(cos(a)))
    pts = [(0, 0)]
    for j, f_ in enumerate((.36, .68, 1.0)):
        off = rnd.uniform(-22, 22) * (j < 2); pts.append((end * f_ * sin(a) + off * cos(a), end * f_ * cos(a) - off * sin(a)))
    SPOKES.append(pts)

# ---------------------------------------------------------------- the warning
f, g = new('warning', ('field', (0, 0, 0)), ('edge', (0, 0, 0)), ('shut', (0, 0, 0)), ('cracks', (0, 0, 0)))
f.part('field', 'field').glow('field', 96)
for i in (-1, 0, 1):
    for j in (-1, 0, 1): f.mark(rect(i * 128 - 62, i * 128 + 62, j * 128 - 62, j * 128 + 62), G_DARK, 3)
f.part('edge', 'edge').glow('edge')
frame(f, HALF + 10, 10, G_DARK, 6); frame(f, HALF, 20, G_MID, 8)
for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    f.mark(rect(x * HALF - 30, x * HALF + 30, z * HALF - 30, z * HALF + 30), G_PALE, 10)
f.part('shut', 'shut').glow('shut')
frame(f, HALF - 22, 14, G_PALE, 11)
f.part('cracks', 'cracks').glow('cracks')
for pts in SPOKES: crack(f, pts, 13, G_PALE, 13)
T = 90


def pose(t):
    u = t / T
    s = curve((0, .1), (18, .55), (60, .85), (84, 1.0), (90, 1.0))(t); q = 1 - .86 * u ** 1.3; beat = curve((0, 0), (4, 1), (14, 0))(t % 30)
    return {'field.scale': (curve((0, .4), (10, 1), (90, 1))(t), 1, curve((0, .4), (10, 1), (90, 1))(t)), 'edge.scale': (1 + .03 * beat, 1, 1 + .03 * beat), 'shut.scale': (q, 1, q), 'cracks.scale': (s, 1, s),
            'edge.fade': curve((0, .6), (6, 0), (84, 0), (89, 1))(t), 'field.fade': curve((0, 1), (8, 0), (84, 0), (89, 1))(t), 'shut.fade': curve((0, 1), (6, 0), (86, 0), (89, 1))(t),
            'cracks.fade': curve((0, 0), (84, 0), (89, .4))(t)}


finish(f, g, 'warning', pose, T, 3)

# ---------------------------------------------------------------- the glass: up in four cycles, stands, breaks down; a few pieces lie and fade
GROUPS = 4
f, g = new('impact', ('ring', (0, 0, 0)), ('debris', (0, 0, 0)), *[(f'g{i}', (0, -8, 0)) for i in range(GROUPS)])
rnd = random.Random(11)
SPOTS = [(0, 0, 350), (-128, -128, 230), (128, -128, 200), (128, 128, 260), (-128, 128, 190), (0, -136, 160), (136, 0, 180), (0, 130, 140), (-132, 8, 160),
         (-64, -58, 130), (70, 62, 150), (66, -70, 110), (-70, 66, 115)]
for i, (x, z, hh) in enumerate(SPOTS):
    gi = i % GROUPS; f.part('shards', f'g{gi}').glow('shards')
    lx, lz = x * .3 + rnd.uniform(-44, 44), z * .3 + rnd.uniform(-44, 44)
    cols = AMBERG if i % 3 else GREENG
    face_ = (sin(i * 2.4), .3, cos(i * 2.4))
    sliver(f, (x, -8, z), (x + lx, hh, z + lz), 34 + hh * .11, cols, up=face_, curve_=.13, hook=.09)
    for k in range(2):
        a = rnd.uniform(0, tau); l = hh * rnd.uniform(.34, .56)
        sliver(f, (x + 26 * sin(a), -8, z + 26 * cos(a)), (x + 26 * sin(a) + l * .6 * sin(a), l, z + 26 * cos(a) + l * .6 * cos(a)), 26, GREENG if k == i % 2 else AMBERG,
               up=(cos(a), .2, -sin(a)), curve_=.16, hook=.12)
f.part('ring', 'ring').glow('ring')
frame(f, HALF + 8, 26, G_PALE, 5)
f.part('debris', 'debris').glow('debris', 250)
for i in range(16):
    lying(f, rnd.uniform(-170, 150), rnd.uniform(-170, 150), rnd.uniform(46, 92), rnd.uniform(18, 30), rnd.uniform(0, tau), AMBERG if i % 3 else GREENG)
T = 150


def pose(t):
    p = {'ring.scale': (curve((0, .8), (12, 1.25), (30, 1.4))(t), 1, curve((0, .8), (12, 1.25), (30, 1.4))(t)), 'ring.fade': curve((6, 0), (24, 1))(t)}
    for i in range(GROUPS):
        d = i * 1.5
        up = curve((0, .45), (3 + d, 1.18), (7 + d, .96), (10 + d, 1), (30, 1), (48, .12))(t); wide = curve((0, .8), (4, 1.05), (10, 1), (30, 1), (48, 1.25))(t)
        p[f'g{i}.scale'] = (wide, max(.02, up), wide)
    p['shards.fade'] = curve((34, 0), (48, 1))(t)
    p['debris.fade'] = curve((0, 0), (32, 0), (40, -1), (106, -1), (146, 0))(t)
    if p['debris.fade'] >= -.001: p['debris.scale'] = (.02, .02, .02); p['debris.fade'] = .04      # unseen is not there
    else: p['debris.scale'] = (1, 1, 1)
    return p


finish(f, g, 'impact', pose, T)
