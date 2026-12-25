"""One print of the great foot, pressed in the snow: sole and three toes, a step darker and bluer than the snow."""
import sys; sys.path.insert(0, '..')
from palette import *
from osrskit.scenery import Piece
SHADE, SHADE2 = h(38, 1, 78), h(38, 1, 70)
p = Piece(); p.part('print')
def pad(at, w, d, col, n=8):
    x, z = at; import math
    pts = [(x + w * math.cos(math.tau * k / n), z + d * math.sin(math.tau * k / n)) for k in range(n)]
    p.solid([[(a, 2, b) for a, b in pts], [(x + (a - x) * .8, 4, z + (b - z) * .8) for a, b in pts]], col)
pad((0, 2), 21, 36, SHADE)
for x, z in ((-17, -27), (-1, -36), (16, -29)): pad((x, z), 9, 14, SHADE2, 6)
p.finish().save('model.bin')
