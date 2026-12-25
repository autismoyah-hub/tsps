"""The next commission, drawn full size in chalk on the boards (shipwrights call it lofting): a sea-horse in outline,
with the measuring lines. One drawing over 2 x 2 tiles, cut into four floor pieces (shape 22)."""
import math, sys
sys.path.insert(0, '..')
import numpy as np
from osrskit.scenery import Piece
from osrskit.colour import hsl as h
CHALK, FAINT = h(7, 1, 60), h(7, 1, 45)


def spline(pts, step=13):
    out = []
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, z1 - z0) // step))
        out += [(x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n) for i in range(n)]
    return out + [pts[-1]]


lines = []                                                  # (points, colour, half width) in the 2 x 2 frame, x across, back
# the outline of the sea-horse, head to the west, tail curling at the front
lines.append(([(-104, 58), (-72, 66), (-52, 82), (-30, 92), (-8, 88), (6, 74), (30, 66), (52, 44), (58, 16), (46, -12), (26, -28), (20, -46), (28, -62), (44, -66), (58, -58), (60, -44), (50, -38), (42, -46)], CHALK, 2.6))
lines.append(([(-104, 58), (-106, 46), (-92, 42), (-62, 50), (-38, 48), (-22, 58), (-16, 44), (-26, 22), (-24, -2), (-10, -22), (-2, -40), (-4, -62), (10, -82), (36, -90), (62, -82), (78, -62), (78, -40), (64, -26), (48, -24), (40, -34)], CHALK, 2.6))
lines.append(([(-44, 70), (-38, 74), (-36, 67), (-42, 64), (-44, 70)], CHALK, 2.2))        # the eye
for x, z, dx, dz in ((14, 82, 6, 18), (40, 68, 16, 14), (60, 42, 22, 6), (68, 14, 22, -2), (58, -14, 20, -10)):       # the fin spines
    lines.append(([(x - 8, z - 2), (x + dx, z + dz), (x + 6, z - 10)], CHALK, 2.0))
# the measuring lines
for z in (-96, 0, 100): lines.append(([(-116, z), (104, z)], FAINT, 1.6))
for x in (-112, 0, 100): lines.append(([(x, -108), (x, 112)], FAINT, 1.6))
lines.append(([(-96 + 26 * math.cos(math.tau * i / 14), -56 + 26 * math.sin(math.tau * i / 14)) for i in range(15)], FAINT, 1.6))

tiles = {(i, j): Piece() for i in (0, 1) for j in (0, 1)}
for p in tiles.values(): p.part('chalk')
for k, (pts, col, w) in enumerate(lines):
    P = spline(pts)
    for n, ((x0, z0), (x1, z1)) in enumerate(zip(P, P[1:])):
        mx, mz = (x0 + x1) / 2, (z0 + z1) / 2; i, j = int(mx >= 0), int(mz >= 0); ox, oz = -64 + 128 * i, -64 + 128 * j
        dx, dz = x1 - x0, z1 - z0; L = math.hypot(dx, dz)
        if L < 1: continue
        ux, uz = dx / L, dz / L; nx, nz = -uz * w, ux * w; y = 2 + (n + k) % 2
        a = lambda x, z, s, u: (max(-64, min(64, x - ox + s * nx)), u, max(-64, min(64, z - oz + s * nz)))
        tiles[i, j].solid([[a(x0 - ux, z0 - uz, -1, y), a(x0 - ux, z0 - uz, 1, y), a(x1 + ux, z1 + uz, 1, y), a(x1 + ux, z1 + uz, -1, y)],
                           [a(x0 - ux, z0 - uz, -1, y + 1), a(x0 - ux, z0 - uz, 1, y + 1), a(x1 + ux, z1 + uz, 1, y + 1), a(x1 + ux, z1 + uz, -1, y + 1)]], col, bottom=False)
for (i, j), p in tiles.items(): p.finish(quiet=True).save(f't{i}{j}.bin')
