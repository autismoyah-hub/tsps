import sys; sys.path.insert(0, '../..')
from parts import *; from osrskit.scenery import Piece
p = Piece(); frame(p); hide(p); p.finish().save('model.bin')
