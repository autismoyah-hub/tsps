"""A finished dragon figurehead on its board, waiting for its ship: the head turned along the wall."""
import sys
sys.path.insert(0, '../..')
from palette import *
from heads import Frame, dragon_head, dragon_neck, plaque
from osrskit.scenery import Piece
p = Piece(); p.part('plaque')
plaque(Frame(p, (-64, 128, 0), 0), OAK, OAKD, r=36)
p.part('neck')
dragon_neck(Frame(p, (-64, 110, 0), 0), [(0, 6, 6), (0, 14, 26), (0, 38, 38), (0, 62, 36), (0, 78, 40)], [18, 16, 13, 12, 12], SEA, SEAD, GOLD2, crest=RED)
p.part('head')
dragon_head(Frame(p, (-24, 190, 4), 72, .92), SEA, SEAD, GOLD2, BONE)
from parts import grow
grow(p, 1.28, (-64, 150, 0))
from parts import seat
seat(p)
p.finish().save("model.bin")
