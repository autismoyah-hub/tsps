"""Curls of fresh oak off the gouge. Floor pieces (shape 22): drifts of them, thickest under the work."""
import math, random, sys
sys.path.insert(0, '..')
from palette import *
from osrskit.scenery import Piece
from osrskit.colour import hsl as h
CURL = (h(7, 3, 50), h(7, 3, 46), h(7, 2, 56), h(7, 3, 40))


def curls(seed, heaps):
    R = random.Random(seed); p = Piece(); p.part('curls')
    for hx, hz, n, spread in heaps:
        for k in range(n):
            cx, cz = hx + R.gauss(0, spread), hz + R.gauss(0, spread); cx, cz = max(-56, min(56, cx)), max(-56, min(56, cz))
            a0 = R.uniform(0, math.tau); r = R.uniform(3.5, 6.5); turn = R.choice((-1, 1)); col = R.choice(CURL); y = 2 + (k % 3)
            pts = [(cx + r * (1 - i * .1) * math.cos(a0 + turn * i * 1.3), cz + r * (1 - i * .1) * math.sin(a0 + turn * i * 1.3)) for i in range(4)]
            for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
                dx, dz = x1 - x0, z1 - z0; L = math.hypot(dx, dz) or 1; nx, nz = -dz / L * 1.8, dx / L * 1.8
                p.solid([[(x0 - nx, y, z0 - nz), (x0 + nx, y, z0 + nz), (x1 + nx, y, z1 + nz), (x1 - nx, y, z1 - nz)],
                         [(x0 - nx, y + 2, z0 - nz), (x0 + nx, y + 2, z0 + nz), (x1 + nx, y + 2, z1 + nz), (x1 - nx, y + 2, z1 - nz)]], col, bottom=False)
    return p.finish(quiet=True)


curls(3, ((-10, 6, 16, 14), (32, -30, 6, 8), (-36, 36, 4, 8))).save('a.bin')
curls(11, ((8, -8, 7, 11), (-30, 22, 3, 6))).save('b.bin')
