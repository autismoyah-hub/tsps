"""A sea-horse in ship red and gold."""
import sys
sys.path.insert(0, '../..')
from palette import *
from heads import Frame, seahorse
from osrskit.scenery import Piece
p = Piece(); p.part('seahorse')
seahorse(Frame(p, (-41, 138, -20), 90, 1.12), RED, REDD, GOLD2, GOLD)
p.part('pegs')
for z, u in ((-14, 140), (-4, 104)): p.beam((-64, u, z), (-46, u, z), 8, 8, OAKL, ends=END)
from parts import grow
grow(p, 1.28, (-64, 150, 0))
from parts import seat
seat(p)
p.finish().save("model.bin")
