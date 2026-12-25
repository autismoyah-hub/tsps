"""The painting table: the four ship paints in their tubs, brushes in a jar, a small trial head half painted."""
import math, sys
sys.path.insert(0, '..')
from palette import *
from heads import Frame, ram_head
from osrskit.scenery import Piece
p = Piece(); TOP = 80
p.part('legs')
for s in (-1, 1):
    for t in (-1, 1): p.beam((s * 104, 0, t * 34), (s * 92, TOP - 6, t * 24), 12, 12, OAKD, chamfer=2, level=True)
p.board((0, 26, 0), (200, 6, 50), OAKD, chamfer=2)
p.part('top'); p.board((0, TOP - 8, 0), (226, 12, 72), OAK, chamfer=3, top=OAKL)
p.part('tubs')
for x, z, col, r, hh in ((-90, 6, RED, 17, 26), (-54, -12, GOLD, 15, 22), (-22, 10, SEAL, 16, 28), (8, -14, BONE, 13, 20)):
    p.turned((x, TOP + 4, z), [(0, r * .86), (hh * .5, r), (hh, r * .92), (hh, r * .72), (hh - 5, r * .7)], [OAKD, TAR2, IRONL, col, col], n=8)
    p.turned((x, TOP + hh - 2, z), [(0, r * .72), (2, r * .7)], col, n=8)
p.part('spill')                                              # paint run over the edge
for x, col, l in ((-90, RED, 30), (-22, SEAL, 20)):
    p.board((x + 6, TOP - l + 4, -37), (8, l, 2), col); p.board((x + 4, TOP + 4, -30), (16, 2, 14), col)
p.part('jar'); p.turned((44, TOP + 4, 12), [(0, 10), (18, 12), (24, 9)], [h_ for h_ in (SEAD, SEA)], n=8)
for dx, dz, col, l in ((-9, -4, RED, 58), (0, 6, GOLD, 66), (9, -2, BONE, 54), (3, -9, SEAL, 48)):
    p.beam((44, TOP + 22, 12), (44 + dx * 2, TOP + l, 12 + dz * 2), 4, 4, OAKL)
    p.beam((44 + dx * 2, TOP + l, 12 + dz * 2), (44 + dx * 2.4, TOP + l + 12, 12 + dz * 2.4), 7, 7, col, taper=.4)
p.part('stand'); p.board((86, TOP + 4, 0), (34, 7, 34), OAKD, chamfer=2)
p.turned((86, TOP + 10, 0), [(0, 9), (16, 7)], PALE2, n=8)
p.part('trial')
ram_head(Frame(p, (86, TOP + 42, 4), -90, .9), PALE, PALE2, RED, GOLD, GOLD2, fine=False)
from parts import clean
clean(p.finish()).save('model.bin')
