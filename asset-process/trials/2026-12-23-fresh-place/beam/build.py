"""Finished bells hung to be tried: two oak posts, one beam, three bells of three sizes."""
from osrskit.mass import Mass
from osrskit.colour import hsl as h
OAK, OAK2, END, BRONZE, BRONZE2, LIP, IRON = h(5, 3, 26), h(5, 3, 20), h(6, 3, 34), h(6, 4, 36), h(6, 4, 29), h(7, 4, 48), h(5, 1, 12)
p = Mass(3)
p.part('frame', 'frame')
for s in (-1, 1):
    p.beam((s * 108, 0, 0), (s * 108, 176, 0), 18, 20, OAK, chamfer=3, ends=END)
    p.beam((s * 108, 7, -36), (s * 108, 7, 36), 20, 14, OAK2, chamfer=2, ends=END)
    p.beam((s * 108, 8, 24), (s * 108, 56, 0), 10, 10, OAK2, chamfer=2)
p.beam((-126, 172, 0), (126, 172, 0), 22, 22, OAK, chamfer=4, ends=END)
for x, k in ((-62, 1.0), (2, .82), (58, .66)):
    p.part('bell', 'frame')
    top = 150
    p.body((x, top - 62 * k, 0), [(0, 32 * k), (6 * k, 33 * k), (14 * k, 25 * k), (34 * k, 20 * k), (50 * k, 18 * k), (60 * k, 10 * k)], 10,
           lambda j, i: LIP if j == 0 else BRONZE if j < 3 else BRONZE2 if j == 3 else BRONZE, 0.0, top=BRONZE2, bottom=h(5, 3, 12))
    p.part('strap', 'frame'); p.beam((x, top - 4 * k, 0), (x, 163, 0), 10, 8, IRON)
    p.part('clapper', 'frame'); p.lump((x, top - 66 * k, 0), (6 * k, 6 * k, 6 * k), 6, IRON)
m = p.finish({'frame': 0}); m.save('model.bin'); print(len(m.F))
