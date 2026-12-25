"""The stock that the game's effects are put together from (counted 23 December 2026: four of five hits and marks have a closed piece that lies in other effects too). Each call adds ONE piece to an Fx, under the joint
and the fade that `part` and `glow` have named. One paint to a piece; two or three for a whole effect.

    from osrskit.fxstock import *
    ball(f, at, r, col)                      48 faces. Several of them in one paint, growing and fading, are all the dust and smoke there is: puff()
    soft(f, 'glow', r, col, dark=0)          a flat disc on the floor, a perfect circle whose rim dissolves in rings: shadow, pool, light. A mark on the ground is one of these to a tile, r 60
    drop(f, tail, head, r, col)              46 faces, round in front, pointed behind
    chip(f, at, size, col, seed)             a splinter of stone, 20 faces; eight of them
    star(f, at, r, col)                      a flash: 60 faces, seen for ten cycles
    shell(f, profile, a0, a1, col)           a piece of something turned that has broken: outside, inside and edge
puff(f, g, 'smoke', at, r, col) makes the balls with their joints and gives back pose(t, start, T)."""
import math
import numpy as np

SOFT = (0, 0, 20, 60, 110, 175)          # how the rim of a disc dissolves, from the middle out


def _to(a, b):
    z = np.array(b, float) - np.array(a, float); L = np.linalg.norm(z); z /= L; x = np.cross(z, (0, 1, 0) if abs(z[1]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x); return z, x, np.cross(z, x), L


def ball(f, at, r, col, n=8, rows=4, squash=1.):
    """48 faces round `at`; squash .5: half as high. Several in one paint, growing and fading, are dust and smoke (`puff`)."""
    x, u, b = at; f.apart = True; R = [[f.v(x + r * math.sin(math.pi * j / rows) * math.sin(math.tau * k / n), u + r * squash * math.cos(math.pi * j / rows), b + r * math.sin(math.pi * j / rows) * math.cos(math.tau * k / n)) for k in range(n)] for j in range(1, rows)]
    top, low = f.v(x, u + r * squash, b), f.v(x, u - r * squash, b); f.apart = False; c = (lambda j: col[min(j, len(col) - 1)]) if isinstance(col, (list, tuple)) else (lambda j: col)
    f.fan(R[0], top, c(0)); [f.between(p, q, c(j + 1), both=False) for j, (p, q) in enumerate(zip(R, R[1:]))]; f.fan(R[-1], low, c(rows - 1)); return R


def soft(f, name, r, col, y=3, n=16, alphas=SOFT, at=(0, 0), more=0):
    """A flat disc on the floor whose rim dissolves in rings: shadow, pool, light. more: added to every ring (250 for a disc that is to be faded in)."""
    m = len(alphas)
    for i, a in enumerate(alphas): f.glow(name, min(250, a + more)); f.disc(r * i / m, r * (i + 1) / m, col, n, y=y, at=at)
    f.glow(name)


def drop(f, tail, head, r, col, n=6):
    """46 faces from its point (tail) to its round front (head), both (x, up, back)."""
    z, x, y, L = _to(tail, head); a = np.array(tail, float); f.apart = True; R = [[f.v(*(a + z * L * t + r * w * (x * math.cos(math.tau * k / n) + y * math.sin(math.tau * k / n)))) for k in range(n)] for t, w in ((.42, .55), (.7, 1), (.9, .72))]
    p, q = f.v(*tail), f.v(*head); f.apart = False; f.fan(R[0], p, col); [f.between(i, j, col, both=False) for i, j in zip(R, R[1:])]; f.fan(R[-1], q, col)


def chip(f, at, size, col, seed=0, n=5):
    """A splinter of stone or clay, 20 faces. size: how wide, or (wide, high, deep). Another seed is another splinter."""
    import random
    R = random.Random(seed); x, u, b = at; w, h, d = (size, size * .5, size * .8) if not isinstance(size, (tuple, list)) else size; f.apart = True; t = R.uniform(0, math.tau)
    L = [[f.v(x + w / 2 * k0 * R.uniform(.75, 1.15) * math.sin(t + math.tau * k / n), u + h * e, b + d / 2 * k0 * R.uniform(.75, 1.15) * math.cos(t + math.tau * k / n)) for k in range(n)] for e, k0 in ((-.25, .9), (.2, 1.))]
    lo, hi = f.v(x, u - h / 2, b), f.v(x + w * R.uniform(-.2, .2), u + h / 2, b); f.apart = False; f.fan(L[0], lo, col); f.between(L[0], L[1], col, both=False); f.fan(L[1], hi, col)


def star(f, at, r, col, core=.3, tip=None):
    """A flash of 60 faces, r from its middle to its points: seen for ten cycles."""
    g = (1 + 5 ** .5) / 2; V = np.array([(a, b * g, 0) for a in (-1, 1) for b in (-1, 1)] + [(0, a, b * g) for a in (-1, 1) for b in (-1, 1)] + [(b * g, 0, a) for a in (-1, 1) for b in (-1, 1)], float); V /= np.linalg.norm(V[0]); at = np.array(at, float); f.apart = True
    I = [f.v(*(at + v * r * core)) for v in V]; T = [(i, j, k) for i in range(12) for j in range(i) for k in range(j) if max(np.linalg.norm(V[i] - V[j]), np.linalg.norm(V[j] - V[k]), np.linalg.norm(V[i] - V[k])) < 1.1]
    for n, (i, j, k) in enumerate(T):
        c = V[i] + V[j] + V[k]; p = f.v(*(at + c / np.linalg.norm(c) * r * (1 if n % 2 else .62)))
        for a, b in ((i, j), (j, k), (k, i)): f.tri(I[a], I[b], p, col)
    f.apart = False


def shell(f, profile, a0, a1, col, at=(0, 0, 0), axis='up', n=3, thick=5, inner=None, edge=None):
    """profile [(along, radius), ..]; a0..a1 in parts of a circle. Closed, so that it may tumble."""
    o = {'up': lambda h, x, z: (x, h, z), 'back': lambda h, x, z: (x, z, h)}[axis]; P = lambda h, r, k: tuple(np.add(at, o(h, max(r, .5) * math.sin(math.tau * (a0 + (a1 - a0) * k / n)), max(r, .5) * math.cos(math.tau * (a0 + (a1 - a0) * k / n))))); f.apart = True
    A = [[f.v(*P(h, r, k)) for k in range(n + 1)] for h, r in profile]; B = [[f.v(*P(h, r - thick, k)) for k in range(n + 1)] for h, r in profile]; f.apart = False; inner, edge = inner or col, edge or col; m = len(profile) - 1; pick = lambda c, j: c[min(j, len(c) - 1)] if isinstance(c, (list, tuple)) else c
    for j in range(m):
        for k in range(n): f.quad(A[j][k], A[j][k + 1], A[j + 1][k + 1], A[j + 1][k], pick(col, j)); f.quad(B[j][k], B[j + 1][k], B[j + 1][k + 1], B[j][k + 1], pick(inner, j))
        for k in (0, n): f.quad(A[j][k], A[j + 1][k], B[j + 1][k], B[j][k], edge)
    for j in (0, m):
        for k in range(n): f.quad(A[j][k], A[j][k + 1], B[j][k + 1], B[j][k], edge)


def puff(f, g, name, at, r, col, n=5, parent='floor', alpha=0, seed=1):
    """A cloud of n balls. pose(t, start=0, T=30) -> keys: it grows by three quarters, is solid for a third of its time and dissolves; the balls drift apart a little."""
    import random
    R = random.Random(seed); C = []
    for k in range(n):
        a = math.tau * k / n + R.uniform(-.3, .3); q = .62 * r if k else 0; c = (at[0] + q * math.sin(a), at[1] + r * R.uniform(-.12, .3), at[2] + q * math.cos(a)); s = r * R.uniform(.5, .68); g.joint(f'{name}{k}', parent, c); f.part(name, f'{name}{k}').glow(name, alpha); ball(f, c, s, col); C.append((math.sin(a), math.cos(a)))
    f.glow()
    def pose(t, start=0, T=30, spread=.45):
        u = (t - start) / T; p = {}
        for k, (x, z) in enumerate(C):
            s = .02 if not 0 <= u < 1 else .58 + .5 * (1 - (1 - u) ** 2); p[f'{name}{k}.scale'] = (s, s, s); p[f'{name}{k}.move'] = (0, 0, 0) if not 0 <= u < 1 else (x * r * spread * u * (k > 0), r * .35 * u, z * r * spread * u * (k > 0))
        p[f'{name}.fade'] = 0 if u < .33 else min(1, (u - .33) / .6); return p
    return pose
