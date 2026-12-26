"""Coronation, a second way. A drop of molten gold is thrown at a tile; the splash stands up on the far side as half a crown, curls and falls (impact.py); the points stay, frozen in the pool.
Warning, projectile and hazard are those of the first one, unchanged.
Four parts, one family of golds. Times in client cycles (50 to a second, 30 to a tick)."""
import math, random, sys; sys.path.insert(0, '.')
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
WHITE, HOT, GOLD, AMBER, DEEP, DARK, SOOT = h(9,6,104), h(8,7,88), h(7,7,68), h(6,7,54), h(5,7,42), h(4,7,27), h(3,4,12)
N = 10; sin, cos, tau = math.sin, math.cos, math.tau
def zig(low, high, n=2 * N, off=0.):
    """A ring whose even points are the crown's tips and odd points the dips between them. low, high = (radius, up)."""
    return [((low if k % 2 else high)[0] * sin(tau * (k + off) / n), (low if k % 2 else high)[1], (low if k % 2 else high)[0] * cos(tau * (k + off) / n)) for k in range(n)]
def flat(r, y): return zig((r, y), (r, y))
def finish(f, g, name, pose, T, hold=2, loop=False, **seq):
    g.sampled(name, pose, T, hold, loop=loop, **seq); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)

# ================================================================ the warning: a crown seen from above closes on the tile, 90 cycles = 3 ticks
f, g = Fx(), Rig('warning'); g.joint('floor', None, (0, 0, 0)); g.joint('scorch', 'floor', (0, 0, 0)); g.joint('band', 'floor', (0, 0, 0))
f.part('scorch', 'scorch')
for i, (a, b, al) in enumerate(((0, 40, 70), (40, 56, 105), (56, 68, 150), (68, 78, 200))): f.glow('scorch', al); f.disc(a, b, SOOT, 20, y=2)
f.part('band', 'band').glow('band', 250); f.disc(63, 72, DEEP, 20, y=3); f.disc(65, 69, GOLD, 20, y=4)
for k in range(N):
    a = tau * k / N; j = f'p{k}'; g.joint(j, 'floor', (68 * sin(a), 0, 68 * cos(a))); f.part('points', j)
    def P(r, t): return (r * sin(a) + t * cos(a), r * cos(a) - t * sin(a))
    for s, y, c in ((1.4, 3, DARK), (1, 4, GOLD)):
        f.glow('points', 250); f.mark([P(70 - 3 * s, -10 * s), P(70 - 3 * s, 10 * s), P(80 + 20 * s, 0)], c, y)
T = 90; sc, tw, up, out = curve((0, .12), (20, .72), (90, 1), ease='out'), curve((0, 30), (90, 0), ease='out'), curve((0, 0), (10, -1), (84, -1), (90, 0)), curve((0, 52), (60, 14), (84, 0), ease='out')
bandf = curve((40, 0), (76, -1), (86, -1), (90, 0))
def pose(t):
    p = {'scorch.scale': (sc(t), 1, sc(t)), 'floor': (0, tw(t), 0), 'points.fade': up(t), 'band.fade': bandf(t), 'scorch.fade': curve((0, .5), (12, 0), (86, 0), (90, .3))(t)}
    for k in range(N): a = tau * k / N; d = out(t) + (5 * sin(tau * t / 15) if t < 80 else 0); p[f'p{k}.move'] = (d * sin(a), 0, d * cos(a))
    return p
finish(f, g, 'warning', pose, T, 3)

# ================================================================ the projectile: a heavy drop, nose toward -back, tongues torn off behind. A loop of 24
f, g = Fx(), Rig('projectile'); g.joint('drop', None, (0, 0, 0)); g.joint('head', 'drop', (0, 0, 0)); f.part('head', 'head')
f.turned((0, 0, 0), [(-34, 8), (-24, 22), (-6, 28), (14, 22), (34, 10)], [HOT, HOT, GOLD, AMBER], n=8, axis='back', close=(WHITE, True))
tails = [(0, 20, 0, 92, 15), (17, -8, 0, 76, 12), (-17, -8, 0, 84, 12), (0, -18, 0, 58, 9), (14, 13, 0, 60, 9), (-14, 13, 0, 66, 9)]
for i, (x, y, _, l, r) in enumerate(tails):
    g.joint(f't{i}', 'drop', (x * .6, y * .6, 8)); f.part('tails', f't{i}'); f.tongue((x * .7, y * .7, 4), (x * 1.1, y * 1.1, 10 + l), r, [GOLD, AMBER, DEEP], n=4, bend=(x * .5, y * .5, 0))
for i, (x, y, z, r) in enumerate(((10, 6, 84, 7), (-12, -4, 104, 6), (2, -14, 122, 5))): g.joint(f'd{i}', 'drop', (x, y, z)); f.part('drops', f'd{i}').glow(f'd{i}', 0); f.blob((x, y, z), r, [DEEP, AMBER, GOLD], n=4)
def pose(t):
    u = t / 24; p = {'drop': (0, 0, 9 * sin(tau * u)), 'head.scale': (1 + .07 * sin(tau * u * 2), 1 - .07 * sin(tau * u * 2), 1 + .05 * cos(tau * u * 2))}
    for i in range(6): p[f't{i}.scale'] = (1, 1, 1 + .28 * sin(tau * (u * 2 + i / 6)))
    for i in range(3): w = (u * 2 + i / 3) % 1; p[f'd{i}.move'] = (0, 0, -34 + 56 * w); s = 1.2 - .9 * w; p[f'd{i}.scale'] = (s, s, s)
    return p
finish(f, g, 'projectile', pose, 24, 2, loop=True)

# ================================================================ the impact: made again, impact.py
from impact import impact
impact()

# ================================================================ the hazard: the pool with the crown's points frozen in it, 240 cycles = 8 ticks
f, g = Fx(), Rig('hazard'); g.joint('floor', None, (0, 0, 0)); g.joint('pool', 'floor', (0, 0, 0)); rnd = random.Random(7)
edge = [1 + .10 * sin(k * 2.6) + .07 * sin(k * 1.1 + 2) for k in range(20)]; wob = lambda k: edge[k]
f.part('pool', 'pool').glow('pool'); f.disc(66, 78, DEEP, 20, y=2, wobble=wob); f.disc(34, 66, AMBER, 20, y=3, wobble=wob); f.disc(0, 34, GOLD, 20, y=3, wobble=wob)
f.part('crust', 'pool').glow('crust', 250)
for k in range(9):
    a = tau * k / 9 + rnd.uniform(-.15, .15); r = 58 if k % 2 else 52; n = 6; o = rnd.uniform(0, 6); f.disc(0, 19 if k % 2 else 15, DARK, n, y=5, at=(r * sin(a), r * cos(a)), wobble=lambda i, o=o: 1 + .3 * sin(i * 2.3 + o))
for k in range(8):
    a = tau * (k + .5) / 8; l = (74, 44, 60, 40)[k % 4]; j = f's{k}'; g.joint(j, 'floor', (62 * sin(a), 0, 62 * cos(a))); f.part('spikes', j).glow('spikes'); f.tongue((60 * sin(a), -6, 60 * cos(a)), ((72 + l * .3) * sin(a), l * 1.12, (72 + l * .3) * cos(a)), 14, [DARK, AMBER, HOT], n=4)
for k, (x, z) in enumerate(((-20, -14), (22, 12), (2, -40), (-8, 30))): g.joint(f'b{k}', 'floor', (x, 2, z)); f.part('bubbles', f'b{k}').glow('pool'); f.blob((x, 4, z), 11, [AMBER, GOLD, HOT], n=6)
T = 240
def pose(t):
    s = curve((0, .3), (14, 1), (200, 1.04), (240, .9), ease='out')(t); end = curve((214, 0), (238, 1))(t)
    p = {'pool.scale': (s, 1, s), 'pool.fade': end, 'spikes.fade': end, 'crust.fade': curve((60, 0), (170, -1), (214, -1), (238, 0))(t)}
    for k in range(8): y = curve((0, .05), (6 + k % 3 * 2, 1.15), (16 + k % 3 * 2, 1), (212, 1), (238, .2))(t); p[f's{k}.scale'] = (1, y, 1)
    for k in range(4): w = ((t + k * 17) % 60) / 60; q = (curve((0, .02), (.45, 1), (.55, 1.25), (.6, .02))(w)) * (1 if t < 170 else max(.02, 1 - (t - 170) / 30)); p[f'b{k}.scale'] = (max(.02, q),) * 3
    return p
finish(f, g, 'hazard', pose, T, 4)
