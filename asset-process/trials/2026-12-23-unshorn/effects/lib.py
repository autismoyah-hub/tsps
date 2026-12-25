"""The Unshorn's effects: earth, turf, chalk and wool. Times in client cycles (30 a tick), a tile is 128."""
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


def finish(f, g, name, pose, T, hold=2, loop=False, long=None, **seq):
    g.sampled(name, pose, T, hold, loop=loop, **seq); long and g.longer(name, long); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name); print(name, len(m.F), 'faces')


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

# ---------------------------------------------------------------- the Unshorn's own colours, and his marks
EARTH, EARTH2, EARTH3 = h(6, 4, 24), h(6, 4, 31), h(7, 4, 38)
SOD, SOD2 = h(14, 6, 26), h(14, 6, 21)
CHALK, CHALK2, CHALK3 = h(8, 1, 88), h(8, 1, 74), h(8, 1, 58)
WOOL, WOOL2, WOOL3 = h(7, 1, 80), h(7, 1, 70), h(7, 1, 58)
ZAP, ZAP2, ZAP3 = h(33, 5, 78), h(34, 3, 100), h(36, 6, 58)


def corners(inn, rnd, torn=15):
    """shared corners of a set of tiles: one sheet with a torn edge that keeps to the tiles"""
    cor = {}
    def corner(i, j):
        if (i, j) not in cor:
            out = sum((i - a, j - b) not in inn for a in (0, 1) for b in (0, 1)); d = math.hypot(i - .5, j - .5) or 1; q = rnd.uniform(-torn, 2) if out else 0
            cor[i, j] = ((i - .5) * 128 + (rnd.uniform(-9, 9) if not out else q * (i - .5) / d), (j - .5) * 128 + (rnd.uniform(-9, 9) if not out else q * (j - .5) / d))
        return cor[i, j]
    return corner


def strip(f, a, b, wa, wb, y, col):
    """a flat line on the ground from a to b (x, z), so wide at each end"""
    dx, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dz) or 1; nx, nz = -dz / L, dx / L; q = [f.v(a[0] + nx * wa, y, a[1] + nz * wa), f.v(b[0] + nx * wb, y, b[1] + nz * wb), f.v(b[0] - nx * wb, y, b[1] - nz * wb), f.v(a[0] - nx * wa, y, a[1] - nz * wa)]; up(f, q[0], q[1], q[2], col); up(f, q[0], q[2], q[3], col)


def rim(f, inn, corner, rnd, y=10, w=(13, 21), cols=(CHALK, CHALK2), glow=None, inside=True):
    """the edge of a set of tiles, drawn once: a line of chalk that lies just within it"""
    for x, z in sorted(inn):
        for (dx, dz), (a, b), (c, d) in (((0, -1), (0, 0), (1, 0)), ((1, 0), (1, 0), (1, 1)), ((0, 1), (1, 1), (0, 1)), ((-1, 0), (0, 1), (0, 0))):
            if (x + dx, z + dz) in inn: continue
            p, q = corner(x + a, z + b), corner(x + c, z + d); k = rnd.uniform(*w); s = -1 if inside else 1; m = ((p[0] + q[0]) / 2 + s * dx * k * .5 + rnd.uniform(-6, 6) * abs(dz), (p[1] + q[1]) / 2 + s * dz * k * .5 + rnd.uniform(-6, 6) * abs(dx)); col = cols[rnd.random() > .7]
            if glow: glow(x, z)
            for u, v in ((p, m), (m, q)): u2, v2 = (u[0] + s * dx * k * .5, u[1] + s * dz * k * .5), (v[0] + s * dx * k * .5, v[1] + s * dz * k * .5); strip(f, u2, v2, k * .5, k * .5, y, col)


def fork(f, a, b, r, cols, kinks=3, seed=0, spread=22):
    rnd = random.Random(seed); A = [list(a)]
    for k in range(1, kinks + 1):
        t = k / kinks; p = [a[m] + (b[m] - a[m]) * t + (rnd.uniform(-spread, spread) if k < kinks else 0) for m in range(3)]; f.tongue(tuple(A[-1]), tuple(p), r * (1 - .6 * (k - 1) / kinks), [cols[k % len(cols)]] * 3, n=3); A.append(p)
NIGHT, NIGHT2 = h(38, 4, 34), h(38, 4, 29)
