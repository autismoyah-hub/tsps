import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from world import *
from osrskit.ground import coast
TURF, OCHRE, RUST, ROCK = 97, 49, 64, 96
def wet(a, b): return max(shore(a + i, b + j) for i in (0, 1) for j in (0, 1)) <= 0 and skerry(a + .5, b + .5) <= .3
def tile(x, y):
    a, b = x - MX, y - MY; t = dict(high=8 * round(high(a, b) / 8))
    if wet(a, b):
        d = -shore(a, b); t['over'] = 441 if d < 9 else 444 if d < 14 else 447; t['under'] = TURF; return t
    k = coast(lambda i, j: wet(a + i, b + j), 1) if any(wet(a + i, b + j) for i in (-1, 0, 1) for j in (-1, 0, 1)) else None
    if k: t.update(over=441, shape=k[0], turn=k[1])
    s = fbm(a * .09, b * .55, 4) + .22 * fbm(a * .4, b * .8, 9)          # long along the wind, narrow across it
    d = shore(a, b); w = -a / 25.                                                  # windward (west) the rock is bare, in the lee turf holds
    t['under'] = ROCK if d < 1.6 or s < -.12 - .0 + .30 * max(0, w) else OCHRE if s > .27 else RUST if s > .2 else TURF
    return t
