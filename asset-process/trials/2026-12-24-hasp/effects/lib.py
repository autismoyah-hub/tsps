"""Shared by the effects: the stones of this floor, its dust, and the cold that comes through the doors. Cycles, 30 a tick; a tile is 128."""
import math, random, sys
from osrskit.effects import Fx, curve
from osrskit.fxstock import *
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
GRIT = (h(6, 3, 22), h(6, 2, 36), h(5, 3, 29)); DUST, DUST2, DARK = h(6, 2, 34), h(6, 2, 42), h(6, 1, 6)
COLD, COLD2, COLD3 = h(28, 1, 74), h(28, 1, 60), h(28, 1, 48)


def new(name, *joints):
    f, g = Fx(), Rig(name); g.joint('floor', None, (0, 0, 0)); [g.joint(j, 'floor', p) for j, p in joints]; return f, g


def finish(f, g, name, pose, T, hold=2, loop=False, **seq):
    g.sampled(name, pose, T, hold, loop=loop, **seq); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name); print(name, len(f.F), 'faces')


def burst(f, g, n, at, seed, sizes=(12, 34), out=(2.2, 6.), up=(5, 11), spread=0.):
    """stones thrown out of one place (or along a rim of radius `spread`): they fly, fall, lie; -> pose(t, start) keys, and the times they lie"""
    r = random.Random(seed); S = []
    for k in range(n):
        a = tau * k / n + r.uniform(-.2, .2); w = r.uniform(*sizes) * (1.5 if k % 5 == 0 else 1); p = (at[0] + spread * sin(a), at[1], at[2] + spread * cos(a)); j = f'b{seed}_{k}'; g.joint(j, 'floor', p); f.part(j, j).glow('stones'); chip(f, p, (w, w * .7, w * .85), GRIT[k % 3], k + seed); v = r.uniform(*out); S.append((j, a, v, r.uniform(*up), p[1] - w * .25, r.uniform(8, 21), k % 2 * 2 - 1))
    f.glow()
    def pose(t, start=0):
        q = {}; u = max(0, t - start)
        for j, a, v, y, h0, sp, sg in S:
            land = (y + math.sqrt(y * y + 4 * .34 * h0)) / (2 * .34); e = min(u, land); q[j + '.move'] = (sin(a) * v * e, y * e - .34 * e * e, cos(a) * v * e); q[j] = (sg * sp * e, 0, sp * .6 * e)
        return q
    return pose
