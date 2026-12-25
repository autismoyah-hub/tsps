"""A swan for a ferry: the white neck bent like a shepherd's crook, gold bill, a half-spread wing."""
import sys
sys.path.insert(0, '../..')
from palette import *
from heads import Frame, plaque
from parts import grow
from osrskit.scenery import Piece
p = Piece(); p.part('plaque')
plaque(Frame(p, (-64, 130, 0), 0), SEA, GOLDD, r=34)
F = Frame(p, (-52, 130, 0), 90)                            # in profile along the wall: across is depth
p.part('breast')
F.tube([(0, -26, -30), (0, -18, -14), (0, -6, 4), (0, 2, 18)], [(6, 6), (13, 17), (14, 18), (10, 12)], lambda b, k: BONE if k not in (1, 2) else BONE2, n=8)
p.part('neck')
F.tube([(0, 0, 14), (0, 24, 28), (0, 52, 22), (0, 70, 6), (0, 82, 8), (0, 84, 22)], [(13, 15), (11, 12), (9.5, 10.5), (9, 10), (10, 11), (11, 12)], lambda b, k: BONE, n=8)
p.part('head')
F.tube([(0, 84, 20), (0, 82, 34), (0, 78, 40)], [(11.5, 13), (10, 11), (6.5, 6.5)], lambda b, k: BONE, n=8)
F.tube([(0, 79, 39), (0, 71, 49), (0, 64, 52)], [(6.5, 6.5), (4.5, 4), (2.4, 2.4)], lambda b, k: GOLD2, n=6)
p.part('mask')
for s in (-1, 1):
    F.solid([[(s * 9, 78, 33), (s * 12.5, 78, 34), (s * 11.5, 87, 34), (s * 8, 87, 33)], [(s * 7, 78, 41), (s * 10, 78, 41), (s * 9, 86, 40), (s * 6, 86, 40)]], BLACK)
p.part('wing')
for i, (up, fwd, l) in enumerate(((6, 0, 80), (-6, -2, 72), (-18, -4, 58))):
    for s in (1,):
        F.solid([[(s * 12, up - 6, fwd + 4), (s * 18, up - 6, fwd + 4), (s * 18, up + 7, fwd), (s * 12, up + 7, fwd)],
                 [(s * 12, up + l * .50 - 4, fwd - l * .72), (s * 16, up + l * .50 - 4, fwd - l * .72), (s * 16, up + l * .50 + 2, fwd - l * .72 + 3), (s * 12, up + l * .50 + 2, fwd - l * .72 + 3)]],
                BONE if i != 1 else BONE2)
p.part('gold'); F.tube([(0, -28, -32), (0, -32, -40), (0, -24, -44), (0, -20, -38)], [(6, 6), (5, 5), (4, 4), (2.2, 2.2)], lambda b, k: GOLD, n=6)
grow(p, 1.12, (-64, 140, 0))
from parts import seat
seat(p)
p.finish().save('model.bin')
