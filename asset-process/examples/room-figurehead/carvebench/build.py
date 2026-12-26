"""The carving bench: a thick scarred top, a wooden screw vise holding a small maiden still pale from the gouge,
gouges standing in a rack at the back, the mallet, a drawing pinned flat."""
import math, sys
sys.path.insert(0, '..')
from palette import *
from parts import lady, join, swept
from osrskit.scenery import Piece
from osrskit.colour import hsl as h
PAPER, INK = h(8, 2, 80), h(40, 2, 36)
p = Piece(); TOP = 84
p.part('legs')
for s in (-1, 1):
    for t in (-1, 1): p.beam((s * 108, 0, t * 38), (s * 94, TOP - 10, t * 26), 17, 17, OAKD, chamfer=3, level=True)
    p.beam((s * 102, 28, -32), (s * 102, 28, 32), 9, 12, TAR2)
p.beam((-104, 28, 0), (104, 28, 0), 9, 12, TAR2, ends=END)
p.part('top'); p.board((0, TOP - 12, -4), (236, 18, 78), OAK, chamfer=3, top=OAKL)
p.part('rack'); p.board((0, TOP + 6, 40), (200, 8, 8), OAKD, chamfer=2)
for s in (-1, 1): p.beam((s * 96, TOP, 40), (s * 96, TOP + 40, 40), 9, 9, OAKD)
p.board((0, TOP + 40, 40), (206, 9, 10), OAK, chamfer=2, top=OAKL)
for k, (x, tip) in enumerate(((-72, 7), (-44, 4), (-16, 8), (14, 5), (44, 9))):
    p.part('gouge'); p.beam((x, TOP + 12, 40), (x, TOP + 46, 40), 5, 5, IRONL, ends=IRON)
    p.beam((x, TOP + 46, 40), (x, TOP + 50, 40), 9, 9, BONE2)
    p.turned((x, TOP + 50, 40), [(0, 6), (8, 8), (18 + k % 3 * 3, 5.5)], GOLD2 if k == 4 else OAKL, n=5)
p.part('vise')
p.board((64, TOP + 6, -6), (14, 30, 44), OAKL, chamfer=3); p.board((100, TOP + 6, -6), (14, 30, 44), OAKL, chamfer=3)
p.turned((106, TOP + 20, -6), [(0, 7), (20, 7)], OAKD, n=6, axis='x'); p.beam((124, TOP + 38, -6), (124, TOP + 4, -6), 6, 6, END)
p.part('paper'); p.board((-66, TOP + 6, -12), (62, 1.5, 44), PAPER, turn=8)
for x0, z0, x1, z1 in ((-86, -20, -74, -4), (-74, -4, -58, -10), (-58, -10, -48, -22), (-70, -24, -62, -14), (-84, -2, -66, 4)):
    p.beam((x0, TOP + 8.6, z0), (x1, TOP + 8.6, z1), 2.6, 2, INK)
p.part('mallet'); p.turned((-4, TOP + 6 + 12, -22), [(0, 11), (10, 13), (24, 13), (30, 11)], OAK, n=8, axis=(.94, 0, .34))
p.beam((8, TOP + 18, -18), (26, TOP + 11, -46), 8, 8, OAKL, ends=END)
p.part('curls')
for x, z, c in ((40, -30, PALE), (48, -20, PALE2), (30, -26, PALE2), (112, -30, PALE), (22, 8, PALE)):
    p.rope([(x, TOP + 8, z), (x + 7, TOP + 14, z + 3), (x + 12, TOP + 9, z + 9), (x + 6, TOP + 7, z + 11)], 3, c)
m = p.finish()
paint = {k: {4550: PALE, 6798: PALE2, 8741: PALE, 8078: PALED, 43072: PALED} for k in ('head', 'brows', 'body', 'arms', 'hands')}
p2 = Piece(); p2.part('block'); p2.turned((82, TOP + 6, -6), [(0, 17), (12, 16), (24, 11), (34, 13)], [PALE2, PALE2, PALE], n=8)
from parts import clean
m = clean(join(m, p2.finish(quiet=True), *lady(0, at=(82, TOP + 38, -6), lean=6, scale=.9, sweep=10, paint=paint, nod=8)))
m.save('model.bin')
