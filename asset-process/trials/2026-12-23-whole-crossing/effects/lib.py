"""The Old Crossing's effects: earth, stone and river water. Times in client cycles (30 a tick), a tile is 128."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
SOIL, SOIL2, SOIL3 = h(6, 3, 22), h(6, 3, 30), h(7, 3, 38)
STONE, STONE2, STONE3 = h(8, 1, 52), h(9, 1, 40), h(8, 1, 62)
DUST, DUST2 = h(7, 2, 50), h(7, 2, 40)
WATER, WATERD, WATERL, FOAM = h(37, 2, 44), h(37, 3, 30), h(36, 2, 62), h(36, 1, 92)
SHADE, SHADE2 = h(8, 2, 9), h(7, 2, 14)


def new(name, *joints):
    f, g = Fx(), Rig(name); g.joint('floor', None, (0, 0, 0))
    for j, p in joints: g.joint(j, 'floor', p)
    return f, g


def finish(f, g, name, pose, T, hold=2, loop=False, **seq):
    g.sampled(name, pose, T, hold, loop=loop, **seq); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name); print(name, len(m.F), 'faces')


def drop(f, at, r, col, stretch=(0, 0, 0)):
    """one torn drop or clod: a small lopsided four-sided thing, drawn out along `stretch`"""
    x, y, z = at; sx, sy, sz = stretch
    a = f.v(x - r, y, z - r * .5); b = f.v(x + r * .9, y - r * .2, z - r * .2); c = f.v(x, y + r * .2, z + r); d = f.v(x + sx, y + r * 1.1 + sy, z + sz)
    for p, q, s in ((a, b, d), (b, c, d), (c, a, d), (a, c, b)): f.tri(p, q, s, col)


def lump(f, at, r, cols, rnd, n=6, squash=.85, flat=False):
    """a broken stone: rings of unequal points, three tones by which side it is"""
    x, y, z = at; R = []
    for u, q in ((-.7, .62), (-.05, 1.), (.55, .74)): R.append([f.v(x + sin(tau * k / n + u) * r * q * rnd.uniform(.8, 1.18), y + u * r * squash, z + cos(tau * k / n + u) * r * q * rnd.uniform(.8, 1.18)) for k in range(n)])
    lo, hi = f.v(x + rnd.uniform(-.2, .2) * r, y - r * squash, z), f.v(x + rnd.uniform(-.3, .3) * r, y + r * squash * rnd.uniform(.85, 1.1), z + rnd.uniform(-.2, .2) * r); c = lambda i, k: cols[(i + (k * 5 + i) % 3) % len(cols)]
    for k in range(n): f.tri(R[0][(k + 1) % n], R[0][k], lo, cols[0]); f.tri(R[2][k], R[2][(k + 1) % n], hi, cols[-1] if k % 2 else c(2, k))
    for i in range(2):
        for k in range(n): j = (k + 1) % n; f.quad(R[i][k], R[i][j], R[i + 1][j], R[i + 1][k], c(i, k))


def up(f, a, b, c, col):
    """a face that looks up whatever its order"""
    A, B, C = (f.P[i] for i in (a, b, c)); f.tri(a, b, c, col) if (B[2] - A[2]) * (C[0] - A[0]) - (B[0] - A[0]) * (C[2] - A[2]) > 0 else f.tri(a, c, b, col)


def patch(f, x0, z0, R, cols, rnd, n=9, y=3, lip=None, tile=62, thin=.72):
    """one torn patch that fills a tile: `cols` inside, `lip` its broken edge"""
    W = [min(tile / max(abs(sin(tau * k / n)), abs(cos(tau * k / n))), tile * 1.22) * rnd.uniform(.66, 1.04) * R for k in range(n)]; cx, cz = x0 + rnd.uniform(-7, 7), z0 + rnd.uniform(-7, 7)
    at = lambda k, q, yy: f.v(cx * (1 - q) + q * x0 + (W[k] * q) * sin(tau * k / n), yy, cz * (1 - q) + q * z0 + (W[k] * q) * cos(tau * k / n)); m = f.v(cx, y + 1, cz); mid = [at(k, thin if lip is not None else 1., y + 1) for k in range(n)]
    for k in range(n): up(f, m, mid[k], mid[(k + 1) % n], cols[(k * 3 + k // 2) % len(cols)])
    if lip is None: return
    rim = [at(k, 1., y - 1) for k in range(n)]
    for k in range(n): j = (k + 1) % n; c = lip[(k * 2 + k // 3) % len(lip)]; up(f, mid[k], rim[k], rim[j], c); up(f, mid[k], rim[j], mid[j], c)


def puff(f, at, r, col, rnd, n=5):
    """one rag of dust: a crooked flat-sided bag"""
    lump(f, at, r, [col], rnd, n=n, squash=.7)
