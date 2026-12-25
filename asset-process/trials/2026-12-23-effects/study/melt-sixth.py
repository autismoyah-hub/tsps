"""THE MELT COMES UP (fourth form). One thing, one paint: under every tile that will be struck, molten glass comes up through the floor. Drops of it, on the tile at once: HERE. With the next tick they have run together; with the third the pool
has filled the tile and swells: WHEN, by what it is and not by a clock. As many pools as tiles: HOW FAR. And out of it, when the time is over, stands the glass."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.fxstock import *
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
MELT, WARM = h(3, 7, 42), h(5, 7, 55); COOL = [h(2, 6, 27), h(3, 7, 38), h(4, 7, 45), h(5, 7, 52), h(6, 7, 58), h(7, 7, 66)]          # cold at the rim, hot in the middle: one fire, six steps
T = 90; STEP = (0, 30, 60)          # three ticks


def save(f, g, name, pose, T, hold, loop=False): g.sampled(name, pose, T, hold, loop=loop); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


f, g = Fx(), Rig('warning'); rnd = random.Random(17); g.joint('floor', None, (0, 0, 0)); g.joint('pool', 'floor', (0, 0, 0))
def dome(at, r, high, n, rag, seed):
    """a flat drop of glass on the floor: steep at the rim, flat on its back, its outline run out here and there"""
    R = random.Random(seed); ph = [R.uniform(0, tau) for _ in range(3)]; w = [1 + rag * (.5 * sin(2 * tau * k / n + ph[0]) + .38 * sin(3 * tau * k / n + ph[1]) + .3 * sin(5 * tau * k / n + ph[2])) for k in range(n)]; f.apart = True
    L = [[f.v(at[0] + r * s * (w[k] * s + 1 - s) * sin(tau * k / n), y * high + .5, at[1] + r * s * (w[k] * s + 1 - s) * cos(tau * k / n)) for k in range(n)] for s, y in ((1, 0), (.96, .5), (.84, .8), (.66, .92), (.46, .97), (.24, 1))]; top = f.v(at[0], high, at[1]); f.apart = False
    [f.between(p, q, COOL[i], both=False) for i, (p, q) in enumerate(zip(L, L[1:]))]; f.fan(L[-1], top, COOL[5])
f.part('pool', 'pool', priority=1); dome((0, 0), 60, 9, 22, .13, 5)
B = []
for i, (x, z, r, t0) in enumerate(((-30, 20, 19, 0), (24, 32, 15, 3), (34, -14, 21, 1), (-8, -36, 17, 5), (-40, -18, 12, 8), (2, 4, 16, 2), (10, -12, 9, 11), (-14, 44, 10, 13))): g.joint(f'd{i}', 'floor', (x, 0, z)); f.part('drops', f'd{i}', priority=2); dome((x, z), r, 8, 11, .12, i); B.append((f'd{i}', x, z, t0, rnd.uniform(0, tau)))
def warn(t):
    s2, s3 = curve((26, 0), (46, 1))(t), curve((58, 0), (72, 1))(t); shake = sin(t * 1.1) * .012 * (1 + 3 * s3)
    w = .02 + .80 * s2 + .22 * s3 + shake * (s2 > 0); p = {'pool.scale': (w, .25 + .75 * s2 + 1.1 * s3 + shake * 6, w)}
    for n, x, z, t0, ph in B:
        a = curve((t0, .1), (t0 + 6, 1.12), (t0 + 11, 1))(t) * (1 + .05 * sin(t * .5 + ph)); q = a * (1 + .5 * s2 * (1 - s2) * 2) * (1 - s3 * .75); p[n + '.scale'] = (q, max(.05, a * (1 - .3 * s2) * (1 - .9 * s3)), q); p[n + '.move'] = (-x * .22 * s2, 0, -z * .22 * s2)
    return p
save(f, g, 'warning', warn, T, 3)

# ---- the blow: the same melt is thrown up, stands a moment as it came, and falls back
f, g = Fx(), Rig('impact'); rnd = random.Random(8); g.joint('floor', None, (0, 0, 0)); g.joint('pool', 'floor', (0, 0, 0)); f.part('pool', 'pool', priority=1).glow('pool'); dome((0, 0), 60, 9, 22, .13, 5); K = []
for k, (a, r, high, w) in enumerate(((.3, 8, 190, 17), (1.6, 26, 120, 14), (2.9, 30, 150, 15), (4.1, 24, 96, 12), (5.3, 32, 132, 14), (.9, 40, 70, 10), (3.6, 44, 62, 9))):
    x, z = r * sin(a), r * cos(a); n = f'k{k}'; g.joint(n, 'floor', (x, 0, z)); f.part('melt', n, priority=2).glow('melt'); f.tongue((x, -4, z), (x + high * .22 * sin(a), high, z + high * .22 * cos(a)), w, [MELT, WARM, WARM], n=7, bend=(rnd.uniform(-12, 12), 0, rnd.uniform(-12, 12)), belly=.22); K.append((n, k * .7, high))
D = []
for k in range(9): a = tau * k / 9 + rnd.uniform(-.3, .3); n = f'b{k}'; g.joint(n, 'floor', (20 * sin(a), 60, 20 * cos(a))); f.part('drops', n, priority=3).glow('melt'); ball(f, (20 * sin(a), 60, 20 * cos(a)), rnd.uniform(5, 9), WARM, n=6, rows=3); D.append((n, sin(a), cos(a), rnd.uniform(1.2, 3.2), rnd.uniform(4, 7.5)))
def blow(t):
    p = {'pool.scale': (s := curve((0, 1), (6, 1.08), (40, .62))(t), curve((0, 1.6), (8, .7), (40, .3))(t), s), 'pool.fade': curve((30, 0), (43, 1))(t), 'melt.fade': curve((26, 0), (36, 1))(t)}
    for n, d, high in K: u = curve((d - 1, .25), (d + 4, 1.06), (d + 9, 1), (d + 28, .06))(t); w = curve((0, 1), (d + 9, .9), (d + 28, 1.5))(t); p[n + '.scale'] = (w, max(.04, u), w)
    for n, x, z, v, up in D: y = up * t - .3 * t * t; p[n + '.move'] = (x * v * t, max(y, -56), z * v * t); s = 1 if y > -56 else .02; p[n + '.scale'] = (s, s, s)
    return p
save(f, g, 'impact', blow, 44, 2)
