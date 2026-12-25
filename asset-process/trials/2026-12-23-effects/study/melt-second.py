"""THE FLOOR MELTS (second form). He strikes the floor, and the flagstone under you is loose: a cracked slab on every tile that will be struck says HERE, as many slabs as tiles say HOW FAR. With each tick that passes it gives a jolt
and is in another state: cracked; apart, with fire in the joints; afloat and tilting on the melt. That says WHEN, without a clock. Then glass comes up."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.fxstock import *
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
STONE, SIDE, MID, HOT = h(7, 1, 27), h(6, 2, 13), h(5, 7, 52), h(8, 7, 72)
T = 90          # three ticks


def save(f, g, name, pose, T, hold, loop=False): g.sampled(name, pose, T, hold, loop=loop); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


f, g = Fx(), Rig('warning'); rnd = random.Random(9); g.joint('floor', None, (0, 0, 0)); g.joint('melt', 'floor', (0, 0, 0)); plates = []
f.part('melt', 'melt', priority=1); w = [rnd.uniform(.86, 1.06) for _ in range(14)]; f.disc(0, 50, HOT, 14, y=2, wobble=lambda k: w[k] * .74); f.disc(50, 54, MID, 14, y=2, wobble=lambda k: w[k]); f.disc(37, 50, MID, 14, y=2, wobble=lambda k: w[k])
def plate(n, pts):
    c = [sum(q[i] for q in pts) / len(pts) for i in (0, 1)]; g.joint(n, 'floor', (c[0], 4, c[1])); f.part('slab', n, priority=2); top = rnd.uniform(9, 14); f.apart = True
    L = [[f.v(c[0] + (x - c[0]) * k, y, c[1] + (z - c[1]) * k) for x, z in pts] for y, k in ((1, .96), (top - 2.5, .96), (top, .86))]; f.apart = False
    f.between(L[0], L[1], SIDE, both=False); f.between(L[1], L[2], STONE, both=False); f.cap(L[2], STONE); plates.append((n, c, [rnd.uniform(-1, 1) for _ in range(3)], rnd.uniform(0, tau)))
A = sorted(tau * (k + rnd.uniform(-.22, .22)) / 5 for k in range(5)); I = [(rnd.uniform(15, 27) * sin(a), rnd.uniform(15, 27) * cos(a)) for a in A]; plate('p0', I)
for k in range(5):          # five round the middle one, their outer edge broken
    a, b = A[k], A[(k + 1) % 5] + (tau if k == 4 else 0); o = [(r * sin(q), r * cos(q)) for q, r in ((b, rnd.uniform(50, 60)), (b * .66 + a * .34, rnd.uniform(54, 63)), (b * .3 + a * .7, rnd.uniform(52, 62)), (a, rnd.uniform(50, 60)))]
    plate(f'p{k + 1}', [I[k], I[(k + 1) % 5], *o])
C = []
for k in range(7): a = tau * k / 7 + rnd.uniform(-.3, .3); r = rnd.uniform(28, 52); n = f'c{k}'; g.joint(n, 'floor', (r * sin(a), 6, r * cos(a))); f.part('chips', n, priority=3); chip(f, (r * sin(a), 6, r * cos(a)), rnd.uniform(9, 15), STONE if k % 2 else SIDE, seed=k); C.append((n, sin(a), cos(a), rnd.uniform(2.2, 3.4), k % 3))
STEP = (0, 30, 60)
def warn(t):
    s = [curve((a, 0), (a + 5, 1))(t) for a in STEP]; gap = .09 * s[0] + .09 * s[1] + .15 * s[2]; tilt = 2 * s[0] + 6 * s[1] + 9 * s[2]; k = sum(t >= a for a in STEP) - 1; q = t - STEP[k]; hop = max(0, 2.6 * q - .42 * q * q) * (.6 + .3 * k); m = .6 + .3 * s[1] + .12 * s[2]
    p = {'melt.scale': (m, 1, m)}
    for n, c, (a, b, d), ph in plates:
        bob = 3 * sin(t * .28 + ph) * s[2]; p[n + '.move'] = (c[0] * gap, hop * (.7 + .3 * abs(a)) + bob - 8 * (1 - curve((0, .2), (4, 1))(t)), c[1] * gap); p[n] = (tilt * a + bob * 1.4, 0, tilt * d - bob)
    for n, x, z, v, w_ in C:
        on = w_ == k and q < 16; p[n + '.scale'] = (1, 1, 1) if on else (.02,) * 3; p[n + '.move'] = (x * q * 1.5, max(0, v * q - .24 * q * q), z * q * 1.5) if on else (0, 0, 0); p[n] = (q * 17, 0, q * 11) if on else (0, 0, 0)
    return p
save(f, g, 'warning', warn, T, 3)
