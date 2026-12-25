"""The ground: a flat bed 12 tiles round, a causeway that comes down to it from the south, and the sea standing 352 units high round both."""
import math
SEA, R, HALF, MID = 352, 12., 2., 9.5
def ground(y):
    """The causeway (y in tiles from the middle, north up): level at the hole, up to the sea's own height 12 tiles further south."""
    return max(0., min(1., (-13 - y) / 12)) * SEA
def out(x, y):
    """How many tiles outside the dry part: below 0 is dry."""
    return min(math.hypot(x, y) - R, max(abs(x) - HALF, y + 8, -25.6 - y))
def swell(a, b):
    """The open sea is never flat: long slow hills, higher away from the hole."""
    return 13 * math.sin(a * .55 + b * .21) + 9 * math.sin(b * .8 - a * .33 + 1.3) + 6 * math.sin(a * 1.3 + b * 1.1)
def tile(x, y):
    a, b = x - MID, y - MID; d = out(a, b); c = out(a + .5, b + .5)
    t = {'rgb': '76675d', 'high': SEA + (swell(a, b) - 6) * min(1, max(0, d - 2.4) / 3) if d >= 1.4 else ground(b) if b < -12.5 else 0}
    if c > .5 or b < -25.4 or (b < -24.2 and abs(a + .5) > 1.8): t['over'] = 180
    if max(math.hypot(a + i, b + k) for i in (0, 1) for k in (0, 1)) < 11.6: del t['rgb']                # our own bed lies here: painted ground under it shows through at a low angle
    return t
