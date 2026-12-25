"""SCOOP: a handful of the floor, thrown from below: it comes as one clot and opens on whoever it meets."""
import sys; sys.path.insert(0, '..')
from lib import *
# the mouthful: one clot of stones, turning, loose at the back
f, g = new('projectile', ('clot', (0, 0, 0)), ('tail', (0, 0, 0))); r = random.Random(5)
for k in range(15):
    a, b, q = r.uniform(0, tau), r.uniform(-1.2, 1.2), r.uniform(6, 30); w = r.uniform(12, 26); f.part('clot', 'clot'); chip(f, (sin(a) * cos(b) * q, sin(b) * q, cos(a) * cos(b) * q), (w, w * .75, w * .9), GRIT[k % 3], k)
for k in range(9): f.part('tail', 'tail'); w = r.uniform(7, 13); chip(f, (r.uniform(-26, 26), r.uniform(-24, 24), r.uniform(44, 118)), (w, w * .75, w), GRIT[k % 3], 40 + k)
finish(f, g, 'projectile', lambda t: {'clot': (t * 12, 0, t * 6), 'tail': (0, 0, t * 12)}, 30, 2, loop=True)
# on whoever it meets: the same stones go on, and lie
f, g = new('impact'); a_ = burst(f, g, 20, (0, 110, 0), 7, (11, 26), (1.2, 4.6), (1., 7.)); p_ = puff(f, g, 'dust', (0, 96, 0), 44, DUST2, n=5, alpha=110)
finish(f, g, 'impact', lambda t: {**a_(t), **p_(t, 0, 28), 'stones.fade': curve((38, 0), (50, 1))(t)}, 54, 2)
