import sys; sys.path.insert(0, '../..')
from parts import *; from osrskit.scenery import Piece
# slumped on a stool, empty, the arms on the floor
p = Piece(); p.part('stool'); p.board((0, 46, 20), (80, 12, 60), WOOD, chamfer=2)
for s in (-1, 1):
    for t in (-1, 1): p.beam((s * 34, 0, 20 + t * 24), (s * 30, 46, 20 + t * 20), 10, 10, WOOD2, level=True)
p.part('body'); tube(p, [(0, 58, 10, 36, 24), (0, 80, 16, 30, 20), (0, 112, 14, 44, 22), (0, 140, 0, 52, 22), (0, 160, -8, 30, 14)], [HIDE2, HIDE, HIDE, HIDE], n=10, top=LINING)
for s in (-1, 1):
    p.part('leg%d' % s); tube(p, [(s * 34, 10, -54, 22, 16), (s * 28, 40, -44, 14, 12), (s * 20, 62, -4, 18, 16)], [HIDE2, HIDE], n=8, bottom=LINING)
    p.part('arm%d' % s); tube(p, [(s * 66, 26, -26, 16, 14), (s * 70, 80, -4, 13, 12), (s * 46, 134, 0, 17, 15)], [HIDE2, HIDE], n=8); hand(p, s * 68, 24, -30, s * 3)
p.part('ruff')
for k in range(9):
    a = math.tau * k / 9; c, d = math.cos(a), math.sin(a); tuft(p, (c * 22, 160, -8 + d * 12), (c * 44, 142, -12 + d * 30), 16, HIDE if k % 2 else HIDE2)
p.finish().save('model.bin')
