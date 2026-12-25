"""THE FLOOR MELTS. He strikes the floor, and under every tile that will be struck it melts: a scorched round, there at once, says HERE; the melt in it grows from the middle to the rim in as long as you have, and says WHEN;
as many rounds as there are tiles say HOW FAR. At the rim: glass stands up out of it."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.fxstock import *
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
SCORCH, DEEP, MID, HOT = h(2, 3, 9), h(3, 7, 40), h(5, 7, 54), h(9, 6, 88)
T = 90          # three ticks


def save(f, g, name, pose, T, hold, loop=False): g.sampled(name, pose, T, hold, loop=loop); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


f, g = Fx(), Rig('warning'); g.joint('floor', None, (0, 0, 0)); g.joint('scorch', 'floor', (0, 0, 0)); g.joint('melt', 'floor', (0, 0, 0)); g.joint('core', 'floor', (0, 0, 0))
f.part('scorch', 'scorch', priority=1); soft(f, 'scorch', 68, SCORCH, y=2, n=18, alphas=(0, 0, 0, 0, 20, 90, 170))
f.part('melt', 'melt', priority=2); soft(f, 'melt', 56, MID, y=5, n=16, alphas=(0, 0, 0, 40, 110)); f.glow('melt', 0); f.disc(50, 57, DEEP, 16, y=6)
f.part('core', 'core', priority=3); soft(f, 'core', 34, HOT, y=8, n=12, alphas=(0, 0, 60, 140))
B = [(-22, 10, 9, 20), (17, -20, 11, 42), (12, 24, 8, 58), (-10, -12, 12, 70)]          # it seethes: a bubble swells and goes, sooner and sooner
for i, (x, z, r, t0) in enumerate(B): g.joint(f'b{i}', 'floor', (x, 4, z)); f.part('bubbles', f'b{i}', priority=4).glow('bubbles'); ball(f, (x, 4, z), r, HOT if i % 2 else MID, n=7, rows=4)
def warn(t):
    a = curve((0, .55), (5, 1.04), (9, 1))(t); w = .14 + .86 * min(1, max(0, t - 2) / 82); c = max(.05, (t - 24) / 60) if t > 24 else .02; c = min(c, 1.05); jit = 1 + .02 * sin(t * 1.3)
    p = {'scorch.scale': (a, 1, a), 'melt.scale': (w * jit, 1, w * jit), 'core.scale': (c, 1, c), 'core.fade': 0}
    for i, (x, z, r, t0) in enumerate(B): u = (t - t0) / 14; s = curve((0, .15), (.75, 1), (1, 1.25))(u) if 0 <= u <= 1 else .02; p[f'b{i}.scale'] = (s, s, s)
    return p
save(f, g, 'warning', warn, T, 3)
