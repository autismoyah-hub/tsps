"""The suit's head: a hollow mask with square eye holes and a gaping mouth, stood tipped back on a wooden block on the viking table (the game's
table 4372, imported whole), with the thread and shears it is mended with. Tipped so that the camera, which looks down, meets the face."""
import sys; sys.path.insert(0, '..')
from parts import *
import numpy as np
from osrskit.scenery import Piece, real_body
from osrskit.model import Model
TABLE, TOP, TIP = 84, 100, 36
m = Piece()                                                                      # the head, about the foot of its neck
m.part('mane')
ring = lambda y, rx, rz, z: [(rx * math.cos(math.tau * (k + .5) / 10), y, z + rz * math.sin(math.tau * (k + .5) / 10)) for k in range(10)]
m.solid([ring(0, 34, 25, 8), ring(30, 43, 31, 6), ring(58, 37, 27, 6), ring(76, 17, 14, 8)], [HIDE, HIDE, HIDE], bottom=LINING)
for x, y, z, tx, ty, tz, w in ((-16, 68, -4, -40, 86, 8, 30), (0, 72, -4, 2, 98, 18, 34), (16, 68, -4, 42, 84, 8, 30), (-34, 46, -6, -64, 52, 6, 30), (34, 46, -6, 64, 48, 6, 30),
                              (-35, 22, -8, -58, 4, -8, 28), (35, 22, -8, 58, 6, -8, 28)):
    tuft(m, (x, y, z), (tx * .9, ty, tz), w + 6, HIDE if y > 40 else HIDE2)
m.part('face')                                                                   # bare and broad, proud of the hair
face = lambda y, w, z: [(-w, y, z), (w, y, z), (w + 3, y, -16), (-w - 3, y, -16)]
m.solid([face(4, 22, -31), face(34, 31, -35), face(58, 27, -34), face(68, 16, -28)], SKIN)
m.part('brow'); m.beam((-30, 56, -35), (0, 47, -39), 11, 9, SKIN2); m.beam((0, 47, -39), (30, 56, -35), 11, 9, SKIN2)
m.part('eyes')
for s in (-1, 1): m.board((s * 14, 36, -36), (15, 11, 4), DARK)                  # holes, for the man to see through
m.part('nose'); m.beam((0, 42, -37), (0, 27, -43), 11, 9, SKIN2, taper=1.35)
m.part('mouth'); m.board((0, 6, -34), (38, 17, 4), DARK)
m.part('fangs')
for x in (-12, 12): m.beam((x, 6, -37), (x, 21, -39), 9, 6, HIDE, taper=.4)
head = m.finish()
V = head.V.copy(); a = math.radians(TIP); up, back = -V[:, 1], V[:, 2]           # game axes: up is minus, the face is at minus z
up, back = up * math.cos(a) - back * math.sin(a), back * math.cos(a) + up * math.sin(a)
up += TOP - up.min() - 6
head.d['vertices'] = type(head.d['vertices'])(type(head.d['vertices'][0])(int(round(c)) for c in q) for q in np.stack([V[:, 0], -up, back - 11], 1))
p = Piece()
p.part('block'); p.turned((0, TABLE, -1), [(0, 20), (6, 17), (8, 11), (22, 11)], [WOOD2, WOOD2, WOOD3], n=6)
p.part('work')
p.turned((40, TABLE, -32), [(0, 9), (3, 9), (3, 5), (14, 5), (14, 9), (17, 9)], [WOOD, WOOD, LACE, WOOD, WOOD], n=6)
p.beam((-50, TABLE + 1.5, -28), (-30, TABLE + 1.5, -42), 4, 3, IRON, taper=.4); p.beam((-50, TABLE + 1.5, -40), (-30, TABLE + 1.5, -30), 4, 3, IRON, taper=.4)
table, _ = real_body(4372)
Model.combine([table, p.finish(), head]).save('model.bin')
