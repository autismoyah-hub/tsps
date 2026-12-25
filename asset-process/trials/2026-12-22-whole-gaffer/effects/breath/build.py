"""THE FULL BREATH. One picture: the bulb he has blown bursts, and its glass goes out over the whole floor in a star; only under it is there none.
The floor says so for the four ticks he takes to fill it: everything farther than SAFE from his middle cracks outward from a bright ring, and a second ring
comes IN to it once a tick. Answer: run in under him.   SAFE = 4.7 tiles (600)."""
import sys, pathlib, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *

SAFE, FAR = 600, 1550
rnd = random.Random(21)


def ring(f, r0, r1, col, n, y, wob=0.):
    """a flat ring of n small pieces (one big disc would cut holes in what lies over it)"""
    for k in range(n):
        a, b = tau * k / n, tau * (k + 1) / n
        f.mark([(r0 * sin(a), r0 * cos(a)), (r1 * sin(a), r1 * cos(a)), (r1 * sin(b), r1 * cos(b)), (r0 * sin(b), r0 * cos(b))], col, y)


# ---------------------------------------------------------------- the warning, 150 cycles (five ticks), under his middle
f, g = new('warning', ('wash', (0, 0, 0)), ('edge', (0, 0, 0)), ('come', (0, 0, 0)), ('cracks', (0, 0, 0)))
f.part('wash', 'wash').glow('wash', 168)
ring(f, SAFE + 40, 900, G_DEEP, 36, 3); ring(f, 900, 1200, G_DARK, 44, 3); ring(f, 1200, 1500, G_DARK, 52, 3)
f.part('edge', 'edge').glow('edge')
ring(f, SAFE - 6, SAFE + 12, G_DARK, 48, 6); ring(f, SAFE + 12, SAFE + 60, G_PALE, 48, 8)
f.part('cracks', 'cracks').glow('cracks')
for k in range(20):
    a = tau * k / 20 + rnd.uniform(-.05, .05); L = FAR * (1.0 if k % 2 == 0 else .76)
    pts = [(r * sin(a + o), r * cos(a + o)) for r, o in ((SAFE + 40, 0), (SAFE + (L - SAFE) * .34, rnd.uniform(-.05, .05)), (SAFE + (L - SAFE) * .66, rnd.uniform(-.04, .04)), (L, 0))]
    crack(f, pts, 34 if k % 2 == 0 else 24, G_MID if k % 2 == 0 else G_PALE, 11)
f.part('come', 'come').glow('come')
ring(f, 1090, 1150, G_GLINT, 52, 13)
T = 150


def pose(t):
    u = t / T; w = (t % 30) / 30
    q = 1 - (1 - (SAFE + 60) / 1150) * min(1, w * 1.15)
    reach = curve((0, .5), (36, .66), (75, .8), (110, .92), (146, 1.0))(t)
    return {'come.scale': (q, 1, q), 'come.fade': curve((0, .5), (4, 0), (22, 0), (29, .8))(t % 30) if t < 148 else 1,
            'cracks.scale': (reach, 1, reach), 'cracks.fade': curve((0, 0), (147, 0), (149, .8))(t),
            'wash.fade': curve((0, 1), (14, 0), (75, -.1), (147, -.25), (149, .7))(t), 'edge.fade': curve((0, 1), (6, 0), (147, 0), (149, 1))(t),
            'edge.scale': (1 + .012 * sin(tau * t / 15), 1, 1 + .012 * sin(tau * t / 15))}


# he is four tiles a side, so his middle is a tile CORNER; a spot is drawn at a tile's middle. Both parts are built half a tile off (west and south)
def shift(f, g):
    f.P = [(q[0] - 64, q[1], q[2] - 64) for q in f.P]
    for j in g.J.values(): j['pivot'] = (j['pivot'][0] - 64, j['pivot'][1], j['pivot'][2] - 64)


shift(f, g)
finish(f, g, 'warning', pose, T, 3, long=209)          # with breath_warn: seven ticks

# ---------------------------------------------------------------- the burst: thrown from the bulb, each shard falls on its own arc and stands in the floor
HEAD, BACK = 752, 170                           # where the bulb is over the tile: height, and toward him (the film's caster faces -back)
N = 56
SH = []
for k in range(N):
    a = tau * (k % 20) / 20 + rnd.uniform(-.09, .09) + (tau / 40 if 20 <= k < 40 else tau / 80 if k >= 40 else 0)
    r = rnd.uniform(720, 880) if 20 <= k < 40 else rnd.uniform(1180, 1450) if k < 20 else rnd.uniform(940, 1130)
    SH.append((a, r, rnd.uniform(20, 26) + (14 if k < 20 else 8 if k >= 40 else 2)))
joints = [(f's{k}', (0, HEAD, 0)) for k in range(N)]
f, g = new('burst', ('flash', (0, HEAD, 0)), ('wave', (0, 0, 0)), ('debris', (0, 0, 0)), *joints)
for k, (a, land, t_) in enumerate(SH):
    f.part('shards', f's{k}').glow('shards')
    if k >= 40: n_ = 3
    l = 250 if k < 20 else 190
    # drawn nose up and out; the clip turns it over to strike point first
    sliver(f, (0 - l * .5 * sin(a), HEAD, -l * .5 * cos(a)), (l * .5 * sin(a), HEAD, l * .5 * cos(a)), 76 if k < 20 else 56, AMBERG if k % 3 else GREENG,
           up=(cos(a) * .7, .7, -sin(a) * .7), curve_=.14, hook=.12 if k % 2 else -.12)
f.part('flash', 'flash').glow('flash', 30)
for k in range(14):
    a = tau * k / 14; l = 560 if k % 2 == 0 else 380; el = .5 * sin(k * 2.2)
    f.tongue((0, HEAD, 0), (l * sin(a), HEAD + l * el, l * cos(a)), 42, [G_GLINT, G_PALE, G_MID], n=3)
f.part('wave', 'wave').glow('wave', 40)
ring(f, SAFE + 10, SAFE + 110, G_PALE, 48, 5)
f.part('debris', 'debris').glow('debris', 250)
for k, (a, land, tl) in enumerate(SH):
    if k % 3 == 1: lying(f, land * sin(a), land * cos(a), rnd.uniform(70, 140), rnd.uniform(28, 46), rnd.uniform(0, tau), AMBERG if k % 3 else GREENG, y=6)
T = 150


def pose(t):
    p = {}
    fl = curve((0, .3), (5, 1.2), (14, 1.5))(t); p['flash.scale'] = (fl, fl, fl); p['flash.fade'] = curve((5, 0), (15, 1))(t)
    w = curve((0, 1.0), (30, 2.3))(t); p['wave.scale'] = (w, 1, w); p['wave.fade'] = curve((10, 0), (30, 1))(t)
    for k, (a, land, tl) in enumerate(SH):
        u = min(1, t / tl); d = 40 + (land - 40) * u
        vy = 7 + (k % 5); y = vy * min(t, tl) - ((HEAD + vy * tl - 34) / tl ** 2) * min(t, tl) ** 2
        # the point leads: nose up as it leaves, nose down as it strikes. pitch turns about the joint, across the flight
        dip = -62 * u ** 1.4 + 20 * (1 - u)
        p[f's{k}.move'] = (d * sin(a), y, d * cos(a))
        p[f's{k}'] = (-dip * cos(a), 0, dip * sin(a))
    p['shards.fade'] = curve((46, 0), (64, 1))(t)
    p['debris.fade'] = curve((0, 0), (36, 0), (48, -1), (108, -1), (146, 0))(t)
    if p['debris.fade'] >= -.001: p['debris.scale'] = (.02, .02, .02); p['debris.fade'] = .04      # unseen is not there
    else: p['debris.scale'] = (1, 1, 1)
    return p


shift(f, g)
finish(f, g, 'burst', pose, T, 2)

# ---------------------------------------------------------------- struck: what somebody outside gets (on the player): splinters stand up round their feet, no square
f, g = new('struck', ('a', (0, -4, 0)), ('b', (0, -4, 0)))
for k in range(9):
    a = tau * k / 9 + rnd.uniform(-.2, .2); r = 44 + (k % 3) * 12; hh = 70 + (k % 3) * 42
    f.part('shards', 'a' if k % 2 else 'b').glow('shards')
    sliver(f, (r * .7 * sin(a), -4, r * .7 * cos(a)), (r * 1.7 * sin(a), hh, r * 1.7 * cos(a)), 30, AMBERG if k % 3 else GREENG, up=(sin(a), .2, cos(a)), curve_=.16, hook=.1)
T = 45


def pose(t):
    p = {'shards.fade': curve((28, 0), (43, 1))(t)}
    for j, d in (('a', 0), ('b', 2)):
        up = curve((0, .3), (4 + d, 1.25), (9 + d, 1), (45, .8))(t); p[j + '.scale'] = (1, max(.02, up), 1)
    return p


finish(f, g, 'struck', pose, T)
