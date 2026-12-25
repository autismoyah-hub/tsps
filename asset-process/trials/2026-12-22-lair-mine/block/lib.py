"""Rough pieces for the three blockouts: three or four paints each. Lair space: units from the middle, x east, up, z north."""
import sys, math, random
from pathlib import Path
import numpy as np
from osrskit.lair import Lair, Big, at, T
from osrskit.colour import hsl as h

U = 128                                            # the floor stands this high over the brine
SALT = [h(27, 1, 40), h(27, 1, 43), h(28, 1, 38)]
ROCK = [h(31, 1, 14), h(31, 1, 19), h(31, 1, 24)]
CRY = [h(28, 1, 62), h(29, 1, 78), h(30, 2, 52)]
WOOD = [h(6, 3, 16), h(6, 3, 24), h(6, 3, 32)]
AMB, AMBL = h(8, 6, 60), h(10, 7, 84)
R = random.Random(3)


def ground(a, b):
    d = math.hypot(a, b)
    return U if d < 9.2 or (abs(a) < 1.6 and -18 < b < 0) else 0 if d < 16.5 else 320


def land(x, y):
    a, b = x - 10.5, y - 10.5; d = max(math.hypot(a + i, b + j) for i in (0, 1) for j in (0, 1)); t = {'high': ground(a, b)}
    if d > 9.6 and d < 16.5 and not (abs(a) < 2 and b < 0): t['over'] = 465
    elif d >= 16.5: t['rgb'] = '141a1a'
    return t


def floor(p):
    p.part('floor')
    for r0, r1, n in ((0, 2.4, 1), (2.4, 4.2, 18), (4.2, 6.0, 26), (6.0, 7.6, 32), (7.6, 9.1, 40)):
        if n == 1:
            p.plate([at(a, r1, U - 2) for a in range(0, 360, 30)], 2, SALT[0], edge=2); continue
        for k in range(n):
            a, b = 360 * k / n, 360 * (k + 1) / n
            p.plate([at(a, r0, U - 2), at(b, r0, U - 2), at(b, r1, U - 2), at(a, r1, U - 2)], 2, SALT[R.choice((0, 0, 1, 2))], joint=3, edge=2, side=ROCK[2])


def rim(p, gap=True):
    p.part('rim')
    for k in range(48):
        a, b = 7.5 * k, 7.5 * k + 7.5
        if gap and abs(a + 3.75 - 180) < 9: continue
        p.plate([at(a, 9.0, U - 8), at(b, 9.0, U - 8), at(b, 9.75, U - 8), at(a, 9.75, U - 8)], 22, ROCK[2], joint=3, edge=6, side=ROCK[1])
        p.plate([at(a, 9.75, -10), at(b, 9.75, -10), at(b, 9.65, U - 8), at(a, 9.65, U - 8)], 6, ROCK[R.choice((0, 1))], joint=3, edge=4, out=at((a + b) / 2, 1), side=ROCK[0])


def way(p):
    p.part('way'); z = -9.0
    while z > -16.5:
        for x0, x1 in ((-1.5, -.45), (-.45, .6), (.6, 1.5)):
            p.board(((x0 + x1) / 2 * T, U - 20, (z - .5) * T), ((x1 - x0) * T - 8, 20, T - 8), WOOD[R.choice((0, 1, 1))], chamfer=2)
        z -= 1
    for s in (-1.5, 1.5):
        for z in (-10, -12, -14, -16):
            p.beam((s * T, -20, z * T), (s * T, U + 50, z * T), 20, 20, WOOD[0])


def wall(p, r, height, a0=0, a1=360, step=7.5):
    p.part('wall'); n = int((a1 - a0) / step)
    for k in range(n):
        a, b = a0 + step * k, a0 + step * (k + 1); u = 0; o = R.uniform(-.25, .25)
        for j, dh in enumerate((90, 40, 110, 40, height - 280)):
            r2 = r + o + j * .12 + R.uniform(-.06, .06)
            p.plate([at(a, r2, u), at(b, r2, u), at(b, r2 + .1, u + dh), at(a, r2 + .1, u + dh)], 14, (ROCK[0], CRY[2], ROCK[1], ROCK[0], ROCK[1])[j], joint=2, edge=8, out=np.array(at((a + b) / 2, -1)), side=ROCK[0])
            u += dh


def crystal(p, base, r, hgt, lean=(0, 0), cols=CRY):
    x, y, z = base; t = R.uniform(0, 6.3)
    def ring(f, rr): return [(x + lean[0] * f + rr * math.cos(t + i * math.tau / 5), y + hgt * f, z + lean[1] * f + rr * math.sin(t + i * math.tau / 5)) for i in range(5)]
    p.solid([ring(0, r), ring(.72, r * .9), ring(1, r * .08)], lambda b, k: cols[(k + b) % len(cols)] if b else cols[k % 2])


def cluster(p, a, r, y, s, n=5):
    p.part('salt'); cx, _, cz = at(a, r)
    for i in range(n):
        dx, dz = R.uniform(-s, s), R.uniform(-s, s); hh = s * R.uniform(1.0, 2.4) * (1.6 if i == 0 else 1)
        crystal(p, (cx + dx, y - 20, cz + dz), s * R.uniform(.28, .45), hh, (dx * .7, dz * .7))


def lantern(p, c, s, lit=True):
    """A miners' lantern s wide hung with its middle of the glass at c."""
    x, y, z = c; p.part('lamp'); w = s / 2
    p.board((x, y - .72 * s, z), (s * 1.08, .16 * s, s * 1.08), WOOD[0], chamfer=4)
    p.board((x, y - .56 * s, z), (s * .74, 1.1 * s, s * .74), AMBL if lit else ROCK[0], top=AMB if lit else ROCK[0])
    for i in (-1, 1):
        for j in (-1, 1): p.beam((x + i * .44 * s, y - .6 * s, z + j * .44 * s), (x + i * .44 * s, y + .56 * s, z + j * .44 * s), .11 * s, .11 * s, WOOD[0])
    p.solid([[(x + u * w * 1.3, y + .52 * s, z + v * w * 1.3) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(x + u * w * .3, y + .96 * s, z + v * w * .3) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], WOOD[1])


def crane(p, a, r_post=11.0, r_hang=9.7, height=520, s=110, lit=True):
    p.part('crane'); foot = at(a, r_post, -20); top = at(a, r_post, height); tip = at(a, r_hang, height - 20)
    p.beam(foot, top, 46, 46, WOOD[0], chamfer=8, taper=.8)
    p.beam(at(a, r_post + .25, height - 6), at(a, r_hang - .2, height - 24), 30, 34, WOOD[1], chamfer=5)
    p.beam(at(a, r_post, height - 190), at(a, (r_post + r_hang) / 2, height - 28), 24, 24, WOOD[0], chamfer=4)
    for t in (a - 4.5, a + 4.5): p.beam(at(t, r_post + .7, -20), at(a, r_post, height * .55), 22, 22, WOOD[0])
    p.beam(tip, (tip[0], height - 90, tip[2]), 9, 9, ROCK[0]); lantern(p, (tip[0], height - 90 - s, tip[2]), s, lit)


def wheel(p, centre, radius, a, width=80, n=12):
    """A bucket wheel whose face looks to compass angle a."""
    p.part('wheel'); c = np.array(centre, float); f = np.array(at(a, 1), float) / T; x = np.cross((0, 1, 0), f); up = np.array((0, 1, 0.))
    P = lambda t, rr, w: tuple(c + x * rr * math.sin(t) + up * rr * math.cos(t) + f * w)
    for k in range(2 * n):
        t0, t1 = math.tau * k / (2 * n), math.tau * (k + 1) / (2 * n)
        for w in (-width / 2, width / 2): p.beam(P(t0, radius, w), P(t1, radius, w), 24, 34, WOOD[1], up=tuple(f))
    for k in range(n):
        t = math.tau * k / n
        for w in (-width / 2, width / 2): p.beam(P(0, 0, w), P(t, radius, w), 18, 18, WOOD[0], up=tuple(f))
        p.beam(P(t, radius + 18, -width / 2 - 14), P(t, radius + 18, width / 2 + 14), 56, 40, WOOD[2 if k % 2 else 1], chamfer=6)
    p.beam(P(0, 0, -width), P(0, 0, width), 50, 50, ROCK[0], chamfer=10)
    for w in (-width, width):
        for s in (-1, 1): p.beam(tuple(c + x * s * radius * .62 + f * w + up * (-c[1] - 20)), P(0, 0, w), 40, 40, WOOD[0], chamfer=6)


def finish(L, p, name, cell=4, **kw):
    kw.setdefault('ambient', 20); kw.setdefault('contrast', 30); L.scatter(p, name, name, cell=cell, **kw)


def save(L, name):
    boss = '../../boss'
    L.save(name, floor_tiles=9.0, look_at=[10.5, 10.5], actors=[{'use': boss, 'at': [8, 8], 'angle': 0}], players=[{'at': [10, 3], 'angle': 1024}])
