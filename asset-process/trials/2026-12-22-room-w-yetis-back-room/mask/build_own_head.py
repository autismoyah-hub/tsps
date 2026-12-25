"""The head of the suit, set down on the viking table (the game's own table 4372, imported whole) with the thread and the shears it is mended with."""
import sys; sys.path.insert(0, '..')
from parts import *
from osrskit.scenery import Piece, real_body
from osrskit.model import Model
TOP = 84
p = Piece()
TABLE, TOP = TOP, TOP + 17                                                       # stood on a wooden block, so that it is plainly empty
p.part('block'); p.turned((0, TABLE, 6), [(0, 17), (6, 14), (8, 9), (19, 9)], [WOOD2, WOOD2, WOOD3], n=6)
p.part('mane')                                                                   # the game's yeti: a low skull with the hair swept up and back in thick locks
ring = lambda y, rx, rz, z: [(rx * math.cos(math.tau * (k + .5) / 10), TOP + y, z + rz * math.sin(math.tau * (k + .5) / 10)) for k in range(10)]
p.solid([ring(0, 34, 27, 8), ring(26, 41, 31, 7), ring(50, 35, 27, 7), ring(64, 18, 15, 8)], HIDE, bottom=LINING)
for x, y, z, tx, ty, tz, w in ((-8, 46, -20, -38, 72, 8, 42), (8, 46, -20, 38, 70, 10, 42), (0, 52, -12, 6, 78, 32, 46), (-20, 38, -6, -54, 40, 26, 40), (20, 38, -6, 54, 36, 26, 40),
                              (-26, 30, -12, -50, -2, -6, 34), (26, 30, -12, 50, 0, -6, 34), (0, 36, 24, 0, 30, 52, 46)):
    tuft(p, (x, TOP + y, z), (tx, TOP + ty, tz), w, HIDE2 if abs(tx) > 45 else HIDE)
p.part('face')                                                                   # the bare face, proud of the hair
p.solid([[(-18, TOP + 8, -26), (18, TOP + 8, -26), (20, TOP + 8, -12), (-20, TOP + 8, -12)], [(-25, TOP + 32, -31), (25, TOP + 32, -31), (27, TOP + 32, -12), (-27, TOP + 32, -12)],
         [(-22, TOP + 50, -30), (22, TOP + 50, -30), (24, TOP + 50, -12), (-24, TOP + 50, -12)]], SKIN)
p.part('brow'); p.beam((-24, TOP + 46, -31), (0, TOP + 40, -35), 9, 8, SKIN2); p.beam((0, TOP + 40, -35), (24, TOP + 46, -31), 9, 8, SKIN2)
p.part('eyes')
for s in (-1, 1): p.board((s * 11, TOP + 30, -32), (11, 7, 3), DARK)
p.part('nose'); p.beam((0, TOP + 36, -32), (0, TOP + 20, -38), 10, 8, SKIN2, taper=1.3)
p.part('mouth'); p.board((0, TOP + 5, -30), (32, 15, 4), DARK)                   # gaping, as no living thing on a block would
p.part('fangs')
for x in (-11, 11): p.beam((x, TOP + 4, -33), (x, TOP + 17, -35), 8, 6, HIDE, taper=.4)
p.part('chin')
for x, ex, ey, w in ((-10, -15, -16, 17), (10, 16, -15, 17), (-24, -36, -2, 15), (24, 36, 0, 15)):
    tuft(p, (x, TOP + 6, -28), (ex, TOP + ey, -42), w, HIDE2)
p.part('work'); TOP = TABLE
p.turned((38, TOP, -30), [(0, 9), (3, 9), (3, 5), (14, 5), (14, 9), (17, 9)], [WOOD, WOOD, LACE, WOOD, WOOD], n=6)
p.beam((-48, TOP + 1.5, -26), (-28, TOP + 1.5, -40), 4, 3, IRON, taper=.4); p.beam((-48, TOP + 1.5, -38), (-28, TOP + 1.5, -28), 4, 3, IRON, taper=.4)
m = p.finish()
table, _ = real_body(4372)
Model.combine([table, m]).save('model.bin')
