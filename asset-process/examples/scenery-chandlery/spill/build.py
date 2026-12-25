"""Years of dripped tallow on the boards round the wheel: flat, 2 to 4 high, ragged. Floor piece, shape 22."""
import math, sys
sys.path.insert(0, '..')
from palette import *
from osrskit.scenery import Piece
p = Piece(); p.part('spill')
for x, z, r, seed in ((-20, 10, 19, 1), (22, -22, 11, 2), (30, 24, 7, 3), (-40, -34, 7, 4), (4, 44, 5, 2)):
    n = 9 if r > 15 else 5; f = [1 + .28 * math.sin(k * 2.4 + seed * 1.7) for k in range(n)]
    p.solid([[(x + r * s * g * math.sin(math.tau * k / n), u, z + r * s * g * math.cos(math.tau * k / n)) for k, g in enumerate(f)] for u, s in ((0, 1), (3, .8))], h(7,2,50), top=h(7,2,60), bottom=False)
p.finish().save('model.bin')
