"""The bar of the doors, the shorter half: a squared beam with an iron shoe, splintered where it broke. Held as the real elder maul is held."""
import math, random
import numpy as np
from osrskit.gear import bind_like, lay_flat
from osrskit.scenery import Piece
from osrskit.colour import hsl as h
REF = 21003; WOOD, WOOD2, WOOD3, IRON, IRON2, CORD = h(6, 3, 30), h(6, 3, 23), h(7, 3, 42), h(10, 0, 40), h(10, 0, 30), h(6, 3, 18); r = random.Random(2)
s = Piece(); s.part('bar', 50); s.beam((0, -22, 0), (0, 112, 0), 9, 11, WOOD, chamfer=2, taper=1.5, ends=WOOD2)
for u, k, c in ((-6, 9, CORD), (8, 7, CORD)): s.beam((0, u, 0), (0, u + k, 0), 10.5, 12.5, c)
for u, w in ((60, 14.5), (92, 17)): s.beam((0, u, 0), (0, u + 9, 0), w - 1.5, w + 1, IRON, chamfer=1)
s.beam((0, 104, 0), (0, 120, 0), 16, 19, IRON2, chamfer=3, ends=IRON)
s.beam((0, 96, -15), (0, 96, 15), 6, 6, IRON, chamfer=1)          # the staple that held it to the leaf
for k in range(4): x, z = (-3, 3, -2, 3)[k], (-4, -2, 3, 5)[k]; s.beam((x, -20, z), (x * 1.2, -29 - 5 * (k % 3), z * 1.2), 4, 4, WOOD3, taper=.3)
m = s.finish(quiet=True)
for x in 'mf':
    w = bind_like(m, REF, (0, 0, 0), x, axes=((0, 1, 0), (0, 0, -1))); w.save(f'weapon-{x}.bin')
    if x == 'm': lay_flat(m).save('weapon-i.bin')
