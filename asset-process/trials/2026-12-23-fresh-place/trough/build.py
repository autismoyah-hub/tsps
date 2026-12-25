"""Where the founder treads his loam: a plank trough of wet clay with a spade stood in it."""
import math
from osrskit.mass import Mass
from osrskit.colour import hsl as h
OAK, OAK2, END, CLAY, CLAY2, IRON = h(5, 3, 26), h(5, 3, 20), h(6, 3, 34), h(5, 2, 40), h(5, 2, 31), h(5, 1, 24)
p = Mass(9)
p.part('box', 'box')
for b in (-40, 40):
    p.beam((-104, 20, b), (104, 20, b), 10, 40, OAK, chamfer=2, ends=END)
for x in (-102, 102):
    p.beam((x, 22, -40), (x, 22, 40), 12, 44, OAK2, chamfer=2, ends=END)
p.part('loam', 'box')
p.board((0, 0, 0), (196, 27, 72), CLAY2)
p.lump((-44, 24, 0), (54, 20, 32), 12, CLAY2)                     # the heap he has trodden together at one end
p.part('spade', 'box')
p.beam((60, 18, 2), (74, 126, -6), 8, 8, END)
p.beam((66, 126, -6), (84, 126, -6), 8, 8, OAK2)
p.beam((57, 14, 2), (61, 46, 0), 30, 5, IRON, chamfer=1)
m = p.finish({'box': 0}); m.save('model.bin'); print(len(m.F))
