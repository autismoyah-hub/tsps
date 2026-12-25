"""THE MELT COMES UP (seventh form). One thing, one paint: under every tile that will be struck, molten glass comes up through the floor. Drops of it all over the tile at once: HERE. With the next tick they have run together to a pool; with the third
the pools fill their tiles to the edge and close to one sheet, so that nine of them have one clear border: HOW FAR. From then on it whitens from the middle and boils: WHEN, by what it is and not by a clock."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.fxstock import *
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
MELT, WARM = h(3, 7, 42), h(5, 7, 55); COOL = [h(2, 6, 27), h(3, 7, 38), h(4, 7, 45), h(5, 7, 52), h(6, 7, 58), h(7, 7, 66)]          # cold at the rim, hot in the middle: one fire, six steps
T = 90; STEP = (0, 30, 60)          # three ticks


def save(f, g, name, pose, T, hold, loop=False, long=None): g.sampled(name, pose, T, hold, loop=loop); long and g.longer(name, long); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


f, g = Fx(), Rig('warning'); rnd = random.Random(17); g.joint('floor', None, (0, 0, 0)); g.joint('pool', 'floor', (0, 0, 0))
def dome(at, r, high, n, rag, seed, square=0):
    """a flat drop of glass on the floor: steep at the rim, flat on its back, its outline run out here and there"""
    R = random.Random(seed); ph = [R.uniform(0, tau) for _ in range(3)]; w = [1 + rag * (.5 * sin(2 * tau * k / n + ph[0]) + .38 * sin(3 * tau * k / n + ph[1]) + .3 * sin(5 * tau * k / n + ph[2])) for k in range(n)]; f.apart = True
    if square: w = [w[k] * (1 - square + square * min(1.32, 1 / max(abs(sin(tau * k / n)), abs(cos(tau * k / n))))) for k in range(n)]          # toward the corners of its tile
    L = [[f.v(at[0] + r * s * (w[k] * s + 1 - s) * sin(tau * k / n), y * high + .5, at[1] + r * s * (w[k] * s + 1 - s) * cos(tau * k / n)) for k in range(n)] for s, y in ((1, 0), (.96, .5), (.84, .8), (.66, .92), (.46, .97), (.24, 1))]; top = f.v(at[0], high, at[1]); f.apart = False
    [f.between(p, q, COOL[i], both=False) for i, (p, q) in enumerate(zip(L, L[1:]))]; f.fan(L[-1], top, COOL[5])
f.part('pool', 'pool', priority=1); dome((0, 0), 64, 9, 24, .05, 5, .68)
W0 = len(f.F); g.joint('white', 'floor', (0, 0, 0)); f.part('white', 'white', priority=3); COOL_ = COOL; COOL = [h(6, 7, 58), h(7, 7, 66), h(8, 7, 74), h(9, 6, 82), h(9, 5, 90), h(10, 4, 98)]; dome((0, 0), 50, 11, 18, .10, 7, .6); COOL = COOL_
B = []
for i, (x, z, r, t0) in enumerate(((-38, 36, 19, 0), (38, 40, 17, 2), (42, -32, 20, 1), (-36, -40, 18, 3), (-2, -46, 12, 7), (2, 2, 17, 2), (-44, -4, 11, 9), (6, 46, 11, 8))): g.joint(f'd{i}', 'floor', (x, 0, z)); f.part('drops', f'd{i}', priority=2); dome((x, z), r, 8, 11, .12, i); B.append((f'd{i}', x, z, t0, rnd.uniform(0, tau)))
g.joint('boil0', 'floor', (-24, 8, 14)); g.joint('boil1', 'floor', (22, 8, -18)); g.joint('boil2', 'floor', (14, 8, 26)); g.joint('boil3', 'floor', (-14, 8, -26)); O = []
for i, (x, z, r) in enumerate(((-24, 14, 13), (22, -18, 15), (14, 26, 11), (-14, -26, 12))): f.part('boil', f'boil{i}', priority=4); ball(f, (x, 8, z), r, h(8, 7, 72), n=8, rows=4); O.append((f'boil{i}', i * 4))
def warn(t):
    s2, s3 = curve((26, 0), (40, 1))(t), curve((54, 0), (64, 1))(t); hot = curve((60, 0), (88, 1), ease='linear')(t); shake = sin(t * 1.1) * .012 * (1 + 2 * hot)
    w = .02 + .64 * s2 + .34 * s3 + shake * (s2 > 0) * (1 - s3); p = {'pool.scale': (w, .25 + .75 * s2 + .5 * s3, w), 'white.scale': (max(.02, hot * 1.12), (.05 if hot <= 0 else 1.45 + .25 * hot + shake * 6), max(.02, hot * 1.12))}
    for n, x, z, t0, ph in B:
        a = curve((t0, .1), (t0 + 6, 1.12), (t0 + 11, 1))(t) * (1 + .05 * sin(t * .5 + ph)); q = a * (1 + .5 * s2 * (1 - s2) * 2) * (1 - s3 * .75) * (1 - .35 * s2); p[n + '.scale'] = (q, max(.05, a * (1 - .3 * s2) * (1 - .9 * s3)), q); p[n + '.move'] = (-x * .4 * s2, 0, -z * .4 * s2)
    for n, d in O: u = ((t - 66 - d) % 12) / 12; s = .02 if t < 66 + d else (.35 + .75 * u) * (1 if u < .9 else .3); p[n + '.scale'] = (s, s, s); p[n + '.move'] = (0, 0 if t < 66 + d else -4 + 12 * u, 0)
    return p
save(f, g, 'warning', warn, T, 3, long=149)          # with slam_warn: five ticks, played since 22 December

# ---- the blow: the same melt is thrown up, stands a moment as it came, and falls back
f, g = Fx(), Rig('impact'); rnd = random.Random(8); g.joint('floor', None, (0, 0, 0)); g.joint('pool', 'floor', (0, 0, 0)); f.part('pool', 'pool', priority=1).glow('pool'); dome((0, 0), 64, 9, 24, .05, 5, .68); K = []
for k, (a, r, high, w) in enumerate(((.3, 8, 190, 17), (1.6, 26, 120, 14), (2.9, 30, 150, 15), (4.1, 24, 96, 12), (5.3, 32, 132, 14), (.9, 40, 70, 10), (3.6, 44, 62, 9))):
    x, z = r * sin(a), r * cos(a); n = f'k{k}'; g.joint(n, 'floor', (x, 0, z)); f.part('melt', n, priority=2).glow('melt'); f.tongue((x, -4, z), (x + high * .22 * sin(a), high, z + high * .22 * cos(a)), w, [MELT, WARM, WARM], n=7, bend=(rnd.uniform(-12, 12), 0, rnd.uniform(-12, 12)), belly=.22); K.append((n, k * .7, high))
D = []
for k in range(9): a = tau * k / 9 + rnd.uniform(-.3, .3); n = f'b{k}'; g.joint(n, 'floor', (20 * sin(a), 60, 20 * cos(a))); f.part('drops', n, priority=3).glow('melt'); ball(f, (20 * sin(a), 60, 20 * cos(a)), rnd.uniform(5, 9), WARM, n=6, rows=3); D.append((n, sin(a), cos(a), rnd.uniform(1.2, 3.2), rnd.uniform(4, 7.5)))
def blow(t):
    p = {'pool.scale': (s := curve((0, 1), (6, 1.08), (40, .62))(t), curve((0, 1.6), (8, .7), (40, .3))(t), s), 'pool.fade': curve((30, 0), (42, 1))(t), 'melt.fade': curve((26, 0), (36, 1))(t)}
    for n, d, high in K: u = curve((d - 1, .25), (d + 4, 1.06), (d + 9, 1), (d + 28, .06))(t); w = curve((0, 1), (d + 9, .9), (d + 28, 1.5))(t); p[n + '.scale'] = (w, max(.04, u), w)
    for n, x, z, v, up in D: y = up * t - .3 * t * t; p[n + '.move'] = (x * v * t, max(y, -56), z * v * t); s = 1 if y > -56 else .02; p[n + '.scale'] = (s, s, s)
    return p
save(f, g, 'impact', blow, 44, 2)
