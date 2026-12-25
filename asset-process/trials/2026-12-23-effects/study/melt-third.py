"""THE FLOOR GIVES (third form). He strikes the floor, and under every tile that will be struck it cracks: a dark round with dust over it says HERE, as many as there are tiles say HOW FAR. With each tick it jolts and is in another state:
cracked and dark; fire in the cracks; wide open, stones of it in the air. That says WHEN, without a clock. Then glass comes up."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.fxstock import *
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
DARK, STONE, DUST, MID, HOT = h(5, 2, 8), h(6, 1, 24), h(3, 2, 25), h(4, 7, 48), h(8, 7, 70)
T = 90; STEP = (0, 30, 60)          # three ticks


def save(f, g, name, pose, T, hold, loop=False): g.sampled(name, pose, T, hold, loop=loop); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


f, g = Fx(), Rig('warning'); rnd = random.Random(21); g.joint('floor', None, (0, 0, 0)); g.joint('round', 'floor', (0, 0, 0)); g.joint('light', 'floor', (0, 0, 0))
f.part('round', 'round', priority=1); soft(f, 'round', 66, DARK, y=2, n=16, alphas=(80, 80, 95, 120, 160, 210)); f.part('light', 'light', priority=2); soft(f, 'light', 60, MID, y=3, n=14, alphas=(250,) * 5)
# the cracks: crooked branches from a little beside the middle, each with a fork; the same web three times, dark, burning, wide open
W = []
for k in range(5):
    a = tau * k / 5 + rnd.uniform(-.35, .35); p = [(-5, 4)]; r = 0
    for j in range(4): r += rnd.uniform(11, 18); a += rnd.uniform(-.38, .38); p.append((-5 + r * sin(a), 4 + r * cos(a)))
    W.append((p, 1.)); i = rnd.choice((2, 3)); b = a + rnd.choice((-1, 1)) * rnd.uniform(.7, 1.1); q = [p[i]]
    for j in range(2): q.append((q[-1][0] + rnd.uniform(10, 16) * sin(b), q[-1][1] + rnd.uniform(10, 16) * cos(b))); b += rnd.uniform(-.4, .4)
    W.append((q, .6))
def web(name, wide, col, y, pri, alpha):
    f.part(name, 'round', priority=pri).glow(name, alpha)
    for p, s in W:
        n = len(p) - 1; w = [wide * s * (1 - (i / (n + .15)) ** 1.5) for i in range(n + 1)]
        for i in range(n):
            (x0, z0), (x1, z1) = p[i], p[i + 1]; L = math.hypot(x1 - x0, z1 - z0); u, v = -(z1 - z0) / L, (x1 - x0) / L; f.mark([(x0 + u * w[i], z0 + v * w[i]), (x1 + u * w[i + 1], z1 + v * w[i + 1]), (x1 - u * w[i + 1], z1 - v * w[i + 1]), (x0 - u * w[i], z0 - v * w[i])], col, y)
web('cracks', 5, DARK, 5, 3, 0); web('fire', 4, HOT, 7, 4, 250); web('open', 8, MID, 6, 4, 250); web('white', 4, HOT, 8, 5, 250)
C = []          # stones of the floor: they jump with every jolt, at the last they stay in the air
for k in range(9): a = tau * k / 9 + rnd.uniform(-.3, .3); r = rnd.uniform(16, 50); n = f'c{k}'; g.joint(n, 'floor', (r * sin(a), 4, r * cos(a))); f.part('stones', n, priority=6).glow('stones'); chip(f, (r * sin(a), 4, r * cos(a)), rnd.uniform(9, 21), STONE, seed=k); C.append((n, sin(a), cos(a), rnd.uniform(1.8, 3.2), k % 3, rnd.uniform(10, 26), rnd.uniform(0, tau)))
D = [puff(f, g, f'dust{i}', (0, 10, 0), r, DUST, n=n, alpha=60, seed=i + 3) for i, (r, n) in enumerate(((46, 5), (38, 4), (54, 5)))]          # dust with every jolt
f.part('hole', 'light', priority=5).glow('white', 250); w_ = [rnd.uniform(.7, 1.25) for _ in range(11)]; f.disc(0, 21, HOT, 11, y=8, at=(-5, 4), wobble=lambda k: w_[k])
def warn(t):
    k = sum(t >= a for a in STEP) - 1; q = t - STEP[k]; jolt = max(0, 1 - q / 7) * sin(q * 2.2) * .05; a = curve((0, .7), (4, 1))(t) + jolt; up = curve((60, 0), (68, 1))(t)
    p = {'round.scale': (a, 1, a), 'round.fade': curve((0, .6), (5, 0))(t), 'light.fade': -curve((30, 0), (34, .3), (60, .36), (64, .8))(t) * (.94 + .06 * sin(t * .9)), 'fire.fade': -curve((30, 0), (34, 1), (60, 1), (62, 0))(t), 'open.fade': -curve((59, 0), (62, 1))(t), 'white.fade': -curve((62, 0), (68, 1))(t), 'cracks.fade': 0}
    for n, x, z, v, w, high, ph in C:
        d = max(0, v * q * (.7 + .25 * k) - .2 * q * q); on = k > 0 or w == 0; f_ = high * up + 3 * sin(t * .22 + ph) * up; p[n + '.scale'] = (1, 1, 1) if on else (.02,) * 3; p[n + '.move'] = (x * 4 * k, d * (1 - up) + f_, z * 4 * k); p[n] = (40 * k + q * 3 * (d > 0) + 60 * up, 0, 25 * k + t * 1.6 * up)
    for i, pf in enumerate(D): p.update(pf(t, STEP[i], 26, spread=.9))
    return p
save(f, g, 'warning', warn, T, 3)
