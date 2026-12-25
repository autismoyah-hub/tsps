"""HURL (awake): one stone off the floor, as big as a head, end over end; it breaks."""
import sys; sys.path.insert(0, '..')
from lib import *
f, g = new('projectile', ('rock', (0, 0, 0))); f.part('rock', 'rock'); chip(f, (0, 0, 0), (74, 62, 64), GRIT[2], 4, n=7); chip(f, (14, 16, -8), (48, 40, 44), GRIT[1], 9, n=6)
finish(f, g, 'projectile', lambda t: {'rock': (t * 12, 0, t * 4)}, 30, 2, loop=True)
f, g = new('impact'); a_ = burst(f, g, 14, (0, 104, 0), 11, (18, 38), (1.4, 5.), (1., 7.)); p_ = puff(f, g, 'dust', (0, 96, 0), 40, DUST2, n=4, alpha=110)
finish(f, g, 'impact', lambda t: {**a_(t), **p_(t, 0, 26), 'stones.fade': curve((36, 0), (48, 1))(t)}, 52, 2)
