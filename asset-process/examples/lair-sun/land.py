"""The ground: the disc stands 128 over the water; the water lies in a round shaft; the jungle goes on above it. Bare (unpainted) where our own floor and water lie."""
import math
MID = 10.5; UP = 128; TOP = 704
def ground(a, b):
    d = math.hypot(a, b); return UP if d < 8.7 or abs(a) < 1.7 and -18 < b < 0 else 0 if d < 17.4 else TOP + 26 * math.sin(a * .7 + b * .3) + 20 * math.sin(b * .9 - a * .2)
def tile(x, y):
    a, b = x - MID, y - MID; d = max(math.hypot(a + i, b + j) for i in (0, 1) for j in (0, 1)); t = {'high': ground(a, b)}
    if d > 16.9: t['rgb'] = '0c1a0e'
    return t
