"""Hanks of wick on a peg rail, on the wall plane x = -64, front toward +x."""
import math, sys
sys.path.insert(0, '..')
from palette import *
from osrskit.scenery import Piece
p = Piece(); p.part('rail'); p.board((-60, 150, 0), (8, 12, 108), OAK, chamfer=2, top=OAKL)
for k, (z, l, c) in enumerate(((-38, 62, WICK), (-13, 48, TALLOW2), (13, 70, WICK), (38, 40, h(4,5,40)))):
    p.part('pegs'); p.beam((-58, 157, z), (-42, 161, z), 5, 5, OAKL, ends=END)
    p.part('hanks')                                               # a skein folded over its peg: two strands, tied below, ends hanging uneven
    for d, k2 in ((-1, 1), (1, .86)): p.solid([[(-50 + a, u, z + d * o + b) for a, b in ((-3.5, -w), (3.5, -w), (3.5, w), (-3.5, w))] for u, o, w in ((160 - l * k2, 7, 4), (160 - l * .6, 6.5, 4.5), (160 - l * .3, 4, 3), (164, 5, 3.5))], c)
    p.board((-50, 160 - l * .36, z), (10, 7, 15), OAKD)
p.finish().save('model.bin')
