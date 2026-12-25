"""Tannin's effects: tea, black leaves, steam, milk. Times in client cycles (30 a tick), a tile is 128. Front (before him) is minus z."""
import json, math, os, random, shutil
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
STEEP = dict(dark=h(3, 7, 17), mid=h(3, 7, 26), lit=h(4, 7, 38), thin=h(5, 7, 54), leaf=h(4, 2, 7), leaf2=h(8, 2, 13), steam=h(8, 0, 108))
MILKY = dict(dark=h(5, 4, 44), mid=h(6, 4, 58), lit=h(7, 3, 76), thin=h(8, 1, 104), leaf=h(4, 2, 12), leaf2=h(4, 3, 20), steam=h(8, 0, 116))


def new(name, *joints):
    f, g = Fx(), Rig(name); g.joint('floor', None, (0, 0, 0))
    for j, p in joints: g.joint(j, 'floor', p)
    return f, g


def finish(f, g, name, pose, T, hold=2, loop=False, **seq):
    g.sampled(name, pose, T, hold, loop=loop, **seq); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name); print(name, len(m.F), 'faces')


def up(f, a, b, c, col):
    A, B, C = (f.P[i] for i in (a, b, c)); f.tri(a, b, c, col) if (B[2] - A[2]) * (C[0] - A[0]) - (B[0] - A[0]) * (C[2] - A[2]) > 0 else f.tri(a, c, b, col)


def pool(f, x, z, r, cols, rnd, n=9, y=4):
    """a spill: a dark wet edge and a brighter middle"""
    W = [r * rnd.uniform(.8, 1.12) for _ in range(n)]; at = lambda k, q, yy: f.v(x + W[k] * q * sin(tau * k / n), yy, z + W[k] * q * cos(tau * k / n)); m = f.v(x, y + 2, z); a, b = [at(k, .72, y + 2) for k in range(n)], [at(k, 1, y) for k in range(n)]
    for k in range(n): j = (k + 1) % n; up(f, m, a[k], a[j], cols[0]); up(f, a[k], b[k], b[j], cols[1]); up(f, a[k], b[j], a[j], cols[1])


def curl(f, at, l, w, deg, cols, lift=8):
    """one wet leaf, rolled and bent"""
    x, y, z = at; a = math.radians(deg); c, s = cos(a), sin(a); g = lambda u, v, e: f.v(x + u * c - v * s, y + e, z + u * s + v * c)
    A = [g(-l / 2, 0, 0), g(-l * .1, -w, 1), g(-l * .05, 0, lift), g(-l * .1, w, 1), g(l * .3, -w * .7, 2 + lift * .4), g(l * .3, 0, lift * 1.5), g(l * .3, w * .7, 2 + lift * .4), g(l / 2, 0, lift * .7)]
    for q, k in (((0, 1, 2), 0), ((0, 2, 3), 1), ((1, 4, 5), 0), ((1, 5, 2), 0), ((2, 5, 6), 1), ((2, 6, 3), 1), ((4, 7, 5), 0), ((5, 7, 6), 1)): f.tri(A[q[0]], A[q[1]], A[q[2]], cols[k]); f.tri(A[q[0]], A[q[2]], A[q[1]], cols[k])


def blob(f, at, r, cols, rnd, n=6, tall=1.):
    x, y, z = at; R = [[f.v(x + sin(tau * k / n + u) * r * q * rnd.uniform(.85, 1.15), y + u * r * tall, z + cos(tau * k / n + u) * r * q * rnd.uniform(.85, 1.15)) for k in range(n)] for u, q in ((-.6, .7), (0, 1.), (.6, .68))]
    lo, hi = f.v(x, y - r * tall, z), f.v(x, y + r * tall * 1.15, z)
    for k in range(n):
        j = (k + 1) % n; f.tri(R[0][j], R[0][k], lo, cols[0]); f.tri(R[2][k], R[2][j], hi, cols[-1]); f.quad(R[0][k], R[0][j], R[1][j], R[1][k], cols[min(1, len(cols) - 1)]); f.quad(R[1][k], R[1][j], R[2][j], R[2][k], cols[-1])


def spout(f, at, r, tall, cols, rnd, n=7, lean=(0, 0)):
    """a jet thrown up: narrow at the foot, a crown of points"""
    x, y, z = at; rows = [(0, .75), (.35, .5), (.68, .72)]; V = [[f.v(x + lean[0] * u + r * q * sin(tau * k / n), y + tall * u, z + lean[1] * u + r * q * cos(tau * k / n)) for k in range(n)] for u, q in rows]; m = f.v(x + lean[0] * .75, y + tall * .6, z + lean[1] * .75)
    for j in (0, 1):
        for k in range(n): l = (k + 1) % n; f.quad(V[j][k], V[j][l], V[j + 1][l], V[j + 1][k], cols[j + (k % 3 == 0)])
    for k in range(n):
        l = (k + 1) % n; a = tau * (k + .5) / n; t = f.v(x + lean[0] + r * 1.15 * sin(a), y + tall * rnd.uniform(.8, 1.1), z + lean[1] + r * 1.15 * cos(a)); f.tri(V[2][k], V[2][l], t, cols[2]); f.tri(V[2][l], V[2][k], t, cols[2]); f.tri(V[2][l], V[2][k], m, cols[1])
