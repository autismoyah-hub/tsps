"""Everybody's jar: water for whoever comes by, for longer than anybody remembers. So many have drunk from the one side that the lip is worn down there, and there it runs over. One form, one thing told; half a gourd to drink from."""
import math
from osrskit.mass import Mass
from osrskit.colour import hsl as h
C, C2, C3, IN = h(5, 3, 36), h(5, 3, 31), h(5, 3, 42), h(4, 2, 15)
WATER, WATER2 = h(34, 3, 38), h(33, 2, 54); GO, GO2 = h(7, 4, 46), h(6, 4, 28)
p = Mass(9); N = 12
p.part('jar'); rows = [(0, 44), (8, 50), (34, 58), (66, 58), (92, 52), (108, 45), (118, 50), (128, 54), (132, 48), (124, 41), (100, 40)]
worn = {0: 1., 1: .8, 11: .55, 2: .25}                                          # how far the lip is gone, by side
def low(j, k): return -worn.get(k, 0) * {6: 7, 7: 17, 8: 21, 9: 14}.get(j, 0) + (2 * math.sin(k * 2.1) if j in (6, 7, 8) else 0)
def clay(j, k):
    if j >= 8: return IN if j > 8 else C2
    return (C2, C2, C, C, C, C3, C3, C3)[j]
p.body((0, 0, 0), rows, N, clay, 2.2, lambda j, k: 1 + .05 * math.sin(k * 1.9 + j * .5) * (j < 6) + .05 * worn.get(k, 0) * (j in (7, 8)), lean=(5, 6), rise=low, bottom=False, top=IN)
p.part('water'); p.body((4, 104, 5), [(0, 40), (6, 41)], N, WATER, .5, bottom=False, top=WATER)
p.part('gourd'); p.body((10, 105, 12), [(0, 11), (8, 17), (15, 17), (13, 12)], 8, lambda j, k: GO if j < 2 else GO2, 1, bottom=False, top=GO2)
p.beam((20, 118, 16), (56, 147, 33), 10, 8, GO, taper=.65, chamfer=2, ends=GO2)
m = p.finish(); m.save('model.bin'); print(len(m.F), 'faces')
