"""Shared by the three attacks' effects. Two families: molten (what he throws), and cold glass (what the floor and the bulb give back).
Times in client cycles (50 a second, 30 a tick); a tile is 128."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h

sin, cos, tau = math.sin, math.cos, math.tau
# molten glass, cool to white-hot
M_DARK, M_DEEP, M_MID, M_GOLD, M_HOT = h(2, 6, 28), h(3, 7, 42), h(5, 7, 54), h(8, 7, 66), h(10, 6, 88)
# cold glass, dark to glint
G_DARK, G_DEEP, G_MID, G_PALE, G_GLINT = h(32, 4, 22), h(32, 5, 40), h(32, 5, 58), h(31, 3, 80), h(32, 1, 108)


def finish(f, g, name, pose, T, hold=2, loop=False, long=None, **seq):
    g.sampled(name, pose, T, hold, loop=loop, **seq)
    if long: g.longer(name, long)
    m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


def new(name, *joints):
    f, g = Fx(), Rig(name)
    g.joint('floor', None, (0, 0, 0))
    for j, p in joints: g.joint(j, 'floor', p)
    return f, g


def rect(x0, x1, z0, z1): return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def frame(f, half, wide, col, y):
    """a square band, outer half-side `half`"""
    a, b = half, half - wide
    for pts in (rect(-a, a, -a, -b), rect(-a, a, b, a), rect(-a, -b, -b, b), rect(b, a, -b, b)): f.mark(pts, col, y)


def shard(f, base, tip, r, cols, n=3, bend=(0, 0, 0), belly=.3):
    """a long sharp piece of glass from base to tip, dark at the root and pale at the point"""
    f.tongue(base, tip, r, cols, n=n, bend=bend, belly=belly)


def crack(f, pts, wide, col, y):
    """a zigzag line on the floor through pts [(x, z)], tapering"""
    n = len(pts) - 1
    for i, ((x0, z0), (x1, z1)) in enumerate(zip(pts, pts[1:])):
        dx, dz = x1 - x0, z1 - z0; L = math.hypot(dx, dz) or 1; px, pz = -dz / L, dx / L
        w0, w1 = wide * (1 - i / (n + .4)), wide * (1 - (i + 1) / (n + .4))
        f.mark([(x0 + px * w0, z0 + pz * w0), (x1 + px * w1, z1 + pz * w1), (x1 - px * w1, z1 - pz * w1), (x0 - px * w0, z0 - pz * w0)], col, y)


# ---------------------------------------------------------------- broken glass (second round): thin curved slivers, two tones and a bright edge, two bottles' worth
AMBERG = (h(5, 7, 34), h(7, 7, 50), h(9, 6, 98))        # shade, body, edge
GREENG = (h(23, 5, 22), h(24, 5, 38), h(26, 4, 92))


def sliver(f, a, b, wide, cols, up=(0, 1, 0), curve_=0.12, hook=0.10, see=72):
    """a piece of a broken vessel from its broken foot `a` to its point `b`: a curved plate, one half lit and one in shade, a bright edge down one side,
    seen from both sides. up: the side the curve bellies toward. see: how much one sees through it"""
    import numpy as np
    a, b, up = (np.array(q, float) for q in (a, b, up)); d = b - a; L = np.linalg.norm(d); d /= L
    n = up - d * (up @ d)
    if np.linalg.norm(n) < .2: n = np.cross(d, (1., 0, 0))
    n /= np.linalg.norm(n); s = np.cross(n, d)
    shade, body, edge = cols
    T = (0, .34, .7, 1.0); W = (.55, 1.0, .62, 0.0)
    f.apart = True
    mid = [a + d * L * t + n * L * curve_ * math.sin(math.pi * t) + s * L * hook * math.sin(math.pi * t) for t in T]
    l = [m - s * wide * w / 2 for m, w in zip(mid, W)]; r = [m + s * wide * w / 2 for m, w in zip(mid, W)]
    ridge = [m + n * wide * w * .1 for m, w in zip(mid, W)]
    lit = [m - s * (wide * .2 * w + 2.5 * (w > 0)) + n * 1.5 for m, w in zip(l, W)]

    def face(p, q, o, col, out, alpha):
        if np.linalg.norm(np.cross(q - p, o - p)) < 1: return
        if np.cross(q - p, o - p) @ out < 0: q, o = o, q
        v = [f.v(*x, new=True) for x in (p, q, o)]
        k = len(f.F); f.tri(*v, col, f._alpha if f._alpha >= 240 else alpha)          # a group that starts unseen stays unseen
        f.__dict__.setdefault('_up', set()).update(range(k, len(f.F)))

    for i in range(3):
        for (x, y, col) in ((l, ridge, body), (ridge, r, shade)):
            face(x[i], y[i], y[i + 1], col, n, see); face(x[i], y[i + 1], x[i + 1], col, n, see)
        face(l[i], r[i], r[i + 1], shade, -n, see); face(l[i], r[i + 1], l[i + 1], shade, -n, see)
        for out in (n, -n):
            face(lit[i], l[i], l[i + 1], edge, out, 0); face(lit[i], l[i + 1], lit[i + 1], edge, out, 0)
    f.apart = False


def lying(f, x, z, length, wide, turn, cols, y=4):
    """a sliver flat on the floor"""
    sliver(f, (x, y, z), (x + length * sin(turn), y + 3, z + length * cos(turn)), wide, cols, up=(0, 1, 0), curve_=.07, hook=.16, see=40)
