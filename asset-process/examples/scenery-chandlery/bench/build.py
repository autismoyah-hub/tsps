"""The trimming bench: a thick worn top on splayed legs; blocks of tallow with the knife beside them, a box of finished candles, a tall spool of wick."""
import math, sys
sys.path.insert(0, '..')
from palette import *; from parts import candle
from osrskit.scenery import Piece
p = Piece(); TOP = 88
p.part('legs')
for s in (-1, 1):
    for t in (-1, 1): p.beam((s * 96, 0, t * 34), (s * 80, TOP - 6, t * 22), 14, 14, OAK if t < 0 else OAK2, chamfer=2, taper=.9, level=True)
    p.beam((s * 91, 26, -27), (s * 91, 26, 27), 8, 11, OAKD)
p.beam((-94, 26, 0), (94, 26, 0), 8, 11, OAKD, ends=END)
p.part('top')
for z, w, c in ((-20, 38, OAKL), (20, 38, OAK)): p.board((0, TOP - 8, z), (216, 10, w), OAK2, chamfer=2, top=c)
y = TOP + 2
p.part('blocks')                                                   # squared tallow, two and one across, the front one started on
p.board((-80, y, 8), (30, 15, 38), TALLOW2, chamfer=3, top=TALLOW, turn=4); p.board((-47, y, 2), (28, 15, 36), TALLOW2, chamfer=3, top=TALLOW, turn=-5)
p.board((-64, y + 15, 7), (44, 14, 26), TALLOW2, chamfer=3, top=TALLOW, turn=12)
p.part('knife'); p.beam((-60, y + 1, -29), (-34, y + 1, -25), 7, 3, IRON, taper=.4); p.beam((-76, y + 2, -31), (-60, y + 2, -29), 6, 5, OAKD)
p.part('box'); p.apart = True
def q(w, d, h): return [(18 + x * w, y + h, z * d) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
p.apart = False; p.solid([q(34, 23, 0), q(36, 25, 20), q(32, 21, 20), q(31, 20, 8)], [OAK2, OAKL, OAKD], top=OAKD)
for k in range(5): p.turned((18 - 28, y + 15 + (k % 2) * 5, -15 + 7.5 * k), [(0, 6), (52, 5), (56, 2)], TALLOW, n=4, axis='x', turn=0)
p.part('spool'); p.turned((82, y, 4), [(0, 17), (5, 17), (5, 6), (8, 12), (18, 14), (30, 12), (33, 6), (33, 14), (38, 14)], [OAK, OAK, OAKD, WICK, TALLOW2, WICK, OAKD, OAK], n=8)
p.finish().save('model.bin')
