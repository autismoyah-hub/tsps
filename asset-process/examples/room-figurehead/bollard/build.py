"""A mooring post on the quay with its line."""
import math, sys
sys.path.insert(0, '..')
from palette import *
from osrskit.scenery import Piece
p = Piece(); p.part('post')
p.turned((0, 0, 0), [(0, 20), (14, 17), (52, 14), (60, 19), (70, 19), (78, 10)], [TAR2, OAKD, OAKD, OAK, OAKL], n=8)
for k, u in enumerate((24, 31, 38)):
    p.rope([((17.5 - k * .6) * math.sin(math.tau * i / 8), u, (17.5 - k * .6) * math.cos(math.tau * i / 8)) for i in range(9)], 4, ROPE if k % 2 == 0 else ROPE2)
p.rope([(12, 34, 12), (30, 10, 26), (52, 3, 30)], 3.5, ROPE)
p.finish().save('model.bin')
