"""The headland: an uneven tongue of grass above the sea, joined to the land by a neck to the south. Tile units from the middle (a east, b north)."""
import math
MID = 13.5
UP = 400
# the edge of the top, clockwise from the neck: crooked, nowhere two sides alike
EDGE = [(-2.6, -9.2), (-6.1, -8.1), (-6.9, -5.4), (-9.6, -4.2), (-9.9, -0.6), (-8.4, 1.6), (-9.2, 4.9), (-6.6, 6.7), (-6.9, 8.9), (-3.4, 10.2), (-0.8, 9.0), (2.1, 10.6), (5.6, 9.3), (6.2, 6.6), (9.4, 5.4),
        (10.3, 1.9), (8.6, -0.4), (9.3, -3.6), (7.0, -5.2), (6.6, -7.9), (2.9, -9.0)]
NECK = [(-2.6, -9.2), (2.9, -9.0), (2.3, -14.0), (4.4, -22.0), (-3.9, -22.0), (-2.1, -14.0)]
HOLES = [(-7.2, 3.6), (6.9, 3.0), (5.0, 7.4)]                  # where the sea comes up through him: unevenly, two close


def inside(a, b, P):
    c = False
    for (x1, y1), (x2, y2) in zip(P, P[1:] + P[:1]):
        if (y1 > b) != (y2 > b) and a < (x2 - x1) * (b - y1) / (y2 - y1) + x1: c = not c
    return c


def dist(a, b, P):
    d = 1e9
    for (x1, y1), (x2, y2) in zip(P, P[1:] + P[:1]):
        dx, dy = x2 - x1, y2 - y1; t = max(0, min(1, ((a - x1) * dx + (b - y1) * dy) / (dx * dx + dy * dy)))
        d = min(d, math.hypot(a - x1 - t * dx, b - y1 - t * dy))
    return d


def on_top(a, b): return inside(a, b, EDGE) or inside(a, b, NECK)
def other_land(a, b): return 'main' if inside(a, b, MAINLAND) else 'stack' if inside(a, b, STACK) else 'skerry' if inside(a, b, SKERRY) else None
def fbm(a, b): return noise(a, b, .42) + .5 * noise(b + 11, a - 5, 1.05)
def noise(a, b, k=1.): return math.sin(a * 1.7 * k + b * .9 * k) * .5 + math.sin(b * 2.3 * k - a * .6 * k) * .35 + math.sin((a + b) * 3.9 * k) * .15

# land beyond the fight: the coast he hangs from (south), a broken stack north-west, a low skerry east
MAINLAND = [(-24.0, -22.0), (-15.0, -16.5), (-7.5, -18.0), (-3.9, -22.0), (4.4, -22.0), (8.0, -17.0), (13.0, -19.5), (19.0, -14.0), (27.0, -17.0), (30.0, -40.0), (-30.0, -40.0)]
STACK = [(-19.0, 8.5), (-16.6, 11.8), (-13.6, 12.6), (-13.0, 9.6), (-15.6, 7.6), (-17.4, 6.6)]
SKERRY = [(14.6, -4.2), (17.8, -2.4), (21.6, -4.6), (20.2, -8.0), (16.4, -7.6)]
