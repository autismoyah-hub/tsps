"""A ram's head for a wool trader's ship."""
import sys
sys.path.insert(0, '../..')
from palette import *
from heads import Frame, ram_head, plaque
from osrskit.scenery import Piece
from osrskit.colour import hsl as h
p = Piece(); p.part('plaque')
plaque(Frame(p, (-64, 140, 0), 0), RED, GOLDD, r=34)
p.part('neck')
Frame(p, (-64, 130, 0), 0).tube([(0, -4, 6), (0, 6, 22), (0, 24, 30)], [21, 19, 15], lambda b, k: BONE2 if b else BONE, n=8)
p.part('head')
ram_head(Frame(p, (-30, 156, 3), 58, 1.0), BONE, BONE2, h(7, 2, 60), GOLD, GOLD2)
from parts import grow
grow(p, 1.28, (-64, 150, 0))
from parts import seat
seat(p)
p.finish().save("model.bin")
