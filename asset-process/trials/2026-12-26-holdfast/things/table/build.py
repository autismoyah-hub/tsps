"""Windbound table: on a bare windy island nothing on it can be blown away. A plank top with a high rim all round, two slab legs, a stone bowl and a clay jug standing in it. After picture.png."""
from osrskit.mass import Mass
from osrskit.colour import hsl as h
RIM, TOP, PLANK, IN, LEG = h(5, 2, 19), h(5, 2, 32), h(5, 2, 31), h(5, 2, 17), h(5, 2, 31)
STONE, LIP, HOLLOW = h(6, 0, 35), h(6, 0, 43), h(6, 0, 21)
CLAY, MOUTH, THROAT = h(2, 4, 27), h(2, 4, 38), h(2, 4, 13)
W, D, T = 118, 60, 13                                                            # half the length, half the depth, how thick the rim is
UNDER, FLOOR, RIMTOP = 57, 66, 80
p = Mass(4)

def ring(up, inset, n=3, m=1):
    """The rectangle at a height, its long sides in n and its short ones in m, so that no face is a long sliver."""
    w, d = W - inset, D - inset; q = [(-w + 2 * w * i / n, -d) for i in range(n)] + [(w, -d + 2 * d * i / m) for i in range(m)]
    return [(x, up, b) for x, b in q + [(-x, -b) for x, b in q]]

p.part('tray')
p.solid([ring(UNDER, 2), ring(UNDER + 2, 0), ring(RIMTOP - 2, 0), ring(RIMTOP, 2), ring(RIMTOP, T - 2), ring(RIMTOP - 2, T), ring(FLOOR + 1, T), ring(FLOOR, T + 3)], [RIM, RIM, TOP, TOP, IN, IN, PLANK], bottom=RIM, top=PLANK)
for s in (-1, 1):                                                                # two slabs, as deep as the top; their upright edges cut, to stay crisp
    p.part(f'leg {s}'); p.beam((s * (W - 17), 0, 0), (s * (W - 17), UNDER + 1, 0), 30, 2 * D - 6, LEG, chamfer=2)
p.part('bowl')
p.body((-46, FLOOR, 1), [(0, 31), (15, 45), (18, 47), (38, 47), (40, 45), (40, 39), (37, 37), (17, 32), (8, 21)], 10, [STONE, STONE, STONE, LIP, LIP, LIP, HOLLOW, HOLLOW], .4, turn=18, bottom=False, top=HOLLOW)
p.part('jug')
p.body((60, FLOOR, 0), [(0, 32), (23, 35), (26, 33), (41, 21), (44, 20), (56, 22), (59, 21), (59, 13), (38, 12)], 10, [CLAY] * 5 + [MOUTH, MOUTH, THROAT], 0, turn=18, bottom=False, top=THROAT)
m = p.finish(); m.save('model.bin'); print(len(m.F), 'faces')
