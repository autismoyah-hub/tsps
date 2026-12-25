import sys; sys.path.insert(0, '../..')
from parts import *; from osrskit.scenery import Piece
p = Piece(); p.part('pole')
p.beam((0, 0, 14), (0, 240, 14), 14, 14, WOOD2, chamfer=2); p.beam((-150, 206, 10), (150, 206, 10), 10, 10, WOOD, chamfer=2); p.board((0, 0, 14), (80, 10, 80), WOOD3, chamfer=2)
hide(p, spread=1); p.finish().save('model.bin')
