"""The Toothwalker's effects: sea water, torn earth, and his ivory. Times in client cycles (30 a tick), a tile is 128.
Made after the judges' word on 22 December: a projectile is ONE torn skin, a warning is a smudge that grows (no rings, no frames), a splash is one mass that leans and changes its shape."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h

sin, cos, tau = math.sin, math.cos, math.tau
FOAM, SPRAY, SEA, DEEP = h(32, 2, 108), h(33, 3, 86), h(34, 4, 58), h(34, 4, 36)
SOIL, SOIL2, STONE, STONE2 = h(6, 3, 24), h(6, 3, 36), h(6, 1, 52), h(5, 1, 36)
SMUDGE, CRACK, WETD = h(6, 2, 14), h(5, 2, 5), h(33, 3, 22)
IVORY, IVORY2, BLOOD = h(8, 1, 94), h(7, 2, 72), h(1, 5, 30)


def new(name, *joints):
    f, g = Fx(), Rig(name)
    g.joint('floor', None, (0, 0, 0))
    for j, p in joints: g.joint(j, 'floor', p)
    return f, g


def finish(f, g, name, pose, T, hold=2, loop=False, **seq):
    g.sampled(name, pose, T, hold, loop=loop, **seq)
    m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


def blot(f, at, radius, col, seed, y=3, n=17, rough=.34):
    """a ragged patch on the ground: no two points as far out as each other"""
    r = random.Random(seed); x0, z0 = at; R = [radius * (1 + r.uniform(-rough, rough * .7)) for _ in range(n)]
    A = [tau * (k + r.uniform(-.3, .3)) / n for k in range(n)]
    pts = [(x0 + sin(a) * q, z0 + cos(a) * q) for a, q in zip(A, R)]
    mid = f.v(x0, y, z0); o = [f.v(x, y, z) for x, z in pts]
    for k in range(n): f.tri(mid, o[k], o[(k + 1) % n], col)


def crack(f, pts, wide, col, y=7):
    """a split in the ground along points, thick at its root and gone to nothing at its end"""
    for i in range(len(pts) - 1):
        (x1, z1), (x2, z2) = pts[i], pts[i + 1]; dx, dz = x2 - x1, z2 - z1; L = math.hypot(dx, dz) or 1; nx, nz = -dz / L, dx / L
        w1 = wide * (1 - i / (len(pts) - 1)); w2 = wide * (1 - (i + 1) / (len(pts) - 1))
        f.mark([(x1 + nx * w1, z1 + nz * w1), (x2 + nx * w2, z2 + nz * w2), (x2 - nx * w2, z2 - nz * w2), (x1 - nx * w1, z1 - nz * w1)] if w2 > .5 else [(x1 + nx * w1, z1 + nz * w1), (x2, z2), (x1 - nx * w1, z1 - nz * w1)], col, y)


def drop(f, at, r, col, stretch=(0, 0, 0)):
    """one torn drop or clod: a small lopsided four-sided thing, drawn out along `stretch`"""
    x, y, z = at; sx, sy, sz = stretch
    a = f.v(x - r, y, z - r * .5); b = f.v(x + r * .9, y - r * .2, z - r * .2); c = f.v(x, y + r * .2, z + r); d = f.v(x + sx, y + r * 1.1 + sy, z + sz)
    for p, q, s in ((a, b, d), (b, c, d), (c, a, d), (a, c, b)): f.tri(p, q, s, col)


class Spray:
    """drops and clods thrown from a point: each group is one joint that flies and falls"""
    def __init__(self, f, g_name, groups, rnd):
        self.f, self.groups, self.rnd = f, groups, rnd
        self.v = [(rnd.uniform(-1, 1), rnd.uniform(.6, 1.4), rnd.uniform(-1, 1)) for _ in range(groups)]
