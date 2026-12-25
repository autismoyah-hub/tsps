"""A: the lamps that hold his hands to his face."""
import sys; sys.path.insert(0, '..')
from lib import *
import shutil; shutil.rmtree('pieces', ignore_errors=True); L = Lair(21, ground)
p = L.piece(); floor(p); finish(L, p, 'floor')
p = L.piece(); rim(p); way(p); finish(L, p, 'rim')
p = L.piece(); wall(p, 15.2, 520); finish(L, p, 'wall', contrast=50)
p = L.piece()
for k in range(8): crane(p, 22.5 + 45 * k, 11.2, 9.8, 470, 120)
finish(L, p, 'cranes', cell=5)
p = L.piece()                                                                  # the great lamp: a salt plinth at the far end, four legs over it, a lantern the size of a man's house
p.part('plinth')
for r_, h_ in ((2.2, 70), (1.6, 150)):
    cx, _, cz = at(0, 12.6); p.turned((cx, 0, cz), [(0, r_ * T), (h_, r_ * T * .86)], CRY[2], n=8)
cx, _, cz = at(0, 12.6); lantern(p, (cx, 400, cz), 280)
for sx in (-1, 1):
    for sz in (-1, 1): p.beam((cx + sx * 270, -20, cz + sz * 200), (cx + sx * 60, 730, cz), 52, 52, WOOD[0], chamfer=10)
p.beam((cx, 730, cz), (cx, 660, cz), 20, 20, ROCK[0])
finish(L, p, 'great', cell=6)
p = L.piece()
for a in (10, 33, 56, 80, 103, 127, 150, 215, 235, 258, 280, 303, 327, 350): cluster(p, a, R.uniform(13.2, 14.6), 0, R.uniform(50, 90))
finish(L, p, 'salt', cell=5)
save(L, 'A lamps')
