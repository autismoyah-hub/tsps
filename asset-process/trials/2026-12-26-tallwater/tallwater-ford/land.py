"""The same rule as on the hog, the boat and the landing: the banks are dark up to the height of the water, grass above. The bed is pale silt with a cut edge; one pool is left."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from world import *
from osrskit.ground import coast
from osrskit.scenery import overlay_like
GRASS, GRASS2, OCHRE, WETBANK = 47, 49, 64, 62                          # the game's own ground paints, as along the Lum
SILT, LAST, PALE = overlay_like('84724f'), 5, '968470'                            # PALE: what shows beside the pool; blended with the banks it comes out as the silt
def corners(f, a, b): return max(f(a + i, b + j) for i in (0, 1) for j in (0, 1))
def bed(a, b): return corners(shore, a, b) <= .1
def wet(a, b): return corners(pool, a, b) <= .12
AROUND = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
def cut(f, x, y, near=.5): return coast(lambda i, j: f(x + i, y + j), near) if any(f(x + i, y + j) for i, j in AROUND) else None
def tile(x, y):
    low = 24 if min(pool(x + i, y + j) for i, j in AROUND) < .1 else 0
    t = dict(high=8*round((BED - 16 if low else high(x, y))/8)); d = shore(x + .5, y + .5); f = fbm(x*.2, y*.24, 4)
    if wet(x, y): t.update(over=LAST, rgb=PALE); return t
    k = cut(wet, x, y, .2)
    if k: t.update(over=LAST, shape=k[0], turn=k[1], rgb=PALE); return t
    if bed(x, y): t.update(over=SILT, rgb=PALE); return t
    k = cut(bed, x, y)
    if k: t.update(over=SILT, shape=k[0], turn=k[1])
    h = high(x + .5, y + .5)
    t['under'] = WETBANK if h < WATER - 8 else OCHRE if d < 2.9 and f > -.1 else GRASS2 if f > .18 else GRASS
    return t
