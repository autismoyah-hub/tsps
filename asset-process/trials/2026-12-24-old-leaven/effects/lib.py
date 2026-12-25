"""Shared by the effects: flour, dough, currants, embers. Times in client cycles (30 a tick), a tile is 128."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h

sin, cos, tau = math.sin, math.cos, math.tau
FLOUR, FLOUR2, FLOUR3 = h(8, 1, 96), h(8, 1, 82), h(7, 1, 68)
DOUGH, DOUGH2, DOUGH3 = h(7, 2, 70), h(6, 2, 50), h(8, 1, 88)          # his own (boss/build.py)
RISEN = [h(6, 2, 52), h(7, 2, 64), h(7, 2, 74), h(8, 1, 88)]          # dough that has run together: dark in the creases, pale where it swells
CURRANT = h(2, 4, 8)
HOT, HOT2, HOT3, CHAR = h(3, 7, 44), h(7, 7, 60), h(10, 7, 82), h(3, 5, 12)
STEAM, STEAM2 = h(34, 1, 112), h(34, 1, 92)


def new(name, *joints):
    f, g = Fx(), Rig(name); g.joint('floor', None, (0, 0, 0))
    for j, p in joints: g.joint(j, 'floor', p)
    return f, g


def finish(f, g, name, pose, T, hold=2, loop=False, **seq):
    g.sampled(name, pose, T, hold, loop=loop, **seq)
    m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)
    print(name, len(f.F), 'faces')


def blot(f, at, radius, col, seed, y=3, n=11, rough=.34):
    r = random.Random(seed); x0, z0 = at
    A = [tau * (k + r.uniform(-.3, .3)) / n for k in range(n)]; R = [radius * (1 + r.uniform(-rough, rough * .7)) for _ in range(n)]
    mid = f.v(x0, y, z0); o = [f.v(x0 + sin(a) * q, y, z0 + cos(a) * q) for a, q in zip(A, R)]
    for k in range(n): f.tri(mid, o[k], o[(k + 1) % n], col)


def dome(f, at, r, high, cols, n=7, rows=3, seed=0):
    """a swelling of dough: half a lumpy ball on the floor"""
    rr = random.Random(seed); x, z = at; V = []
    for j in range(rows):
        a = j / rows * math.pi / 2
        V.append([f.v(x + sin(tau * (k + .5 * j) / n) * r * cos(a) * rr.uniform(.9, 1.1), high * sin(a) + 2, z + cos(tau * (k + .5 * j) / n) * r * cos(a) * rr.uniform(.9, 1.1)) for k in range(n)])
    top = f.v(x, high + 2, z)
    for j in range(rows - 1):
        for k in range(n):
            l = (k + 1) % n; c = cols[min(j, len(cols) - 1)]
            f.tri(V[j][k], V[j][l], V[j + 1][k], c); f.tri(V[j][l], V[j + 1][l], V[j + 1][k], c)
    for k in range(n): f.tri(V[-1][k], V[-1][(k + 1) % n], top, cols[-1])


def lump(f, at, r, cols, seed=0, n=6, squash=1.0):
    """a closed lumpy ball"""
    rr = random.Random(seed); x, y, z = at; R = []
    for j, a in enumerate((-.6, 0., .65)):
        R.append([f.v(x + sin(tau * (k + .5 * j) / n) * r * cos(a) * rr.uniform(.82, 1.18), y + r * sin(a) * squash, z + cos(tau * (k + .5 * j) / n) * r * cos(a) * rr.uniform(.82, 1.18)) for k in range(n)])
    lo, hi = f.v(x, y - r * squash, z), f.v(x, y + r * squash, z)
    for k in range(n):
        l = (k + 1) % n
        f.tri(lo, R[0][l], R[0][k], cols[0]); f.tri(R[2][k], R[2][l], hi, cols[-1])
        for j in (0, 1):
            f.tri(R[j][k], R[j][l], R[j + 1][k], cols[1 if len(cols) > 1 else 0]); f.tri(R[j][l], R[j + 1][l], R[j + 1][k], cols[1 if len(cols) > 1 else 0])
