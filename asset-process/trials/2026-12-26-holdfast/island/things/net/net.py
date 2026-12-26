"""The drift net on the east shore: everything the wind takes ends here. Posts and a net bellied out to sea (+x). It runs along `back`, three tiles."""
import math, random
from osrskit.mass import Mass
from osrskit.colour import hsl as h
POST, POST2, NET, FELT, FELT2, BAND, BOOT, SOLE, RED, STRAW, STRAW2 = h(5, 2, 27), h(5, 2, 34), h(8, 1, 52), h(5, 1, 24), h(5, 1, 31), h(2, 3, 26), h(5, 3, 20), h(5, 1, 12), h(1, 6, 36), h(8, 4, 52), h(7, 4, 40)
def bulge(t, u): return 8 + 34 * math.sin(math.pi * min(1, max(0, t))) * math.sin(math.pi * min(1, max(0, (u - 4) / 118))) ** .7
def make(things, seed):
    p = Mass(seed); r = random.Random(seed)
    for s in (-1, 1): p.part('post'); p.beam((r.uniform(-3, 3), -8, s * 184), (6, 142 + 10 * s, s * 186), 13, 13, POST if s < 0 else POST2, chamfer=2, taper=.8)
    p.part('net'); W = lambda t, u: (bulge(t, u), u, -180 + 360 * t)
    for u in (8, 38, 68, 98, 126):          # ropes along
        P = [W(k / 8, u + (6 * math.sin(k * 1.3 + u) if 0 < k < 8 else 0)) for k in range(9)]
        for a, b in zip(P, P[1:]): p.beam(a, b, 3.4, 3.4, NET)
    for k in range(1, 12):
        t = k / 12; P = [W(t, u) for u in (8, 38, 68, 98, 126)]
        for a, b in zip(P, P[1:]): p.beam(a, b, 2.8, 2.8, NET)
    for kind, t, u in things:
        x, y, z = W(t, u); x -= 7; p.part(kind)
        if kind == 'hat': p.body((x - 2, y, z), [(-3, 20), (0, 21), (2, 12), (9, 11), (15, 9), (16, 4)], 10, [FELT, FELT, BAND, FELT2, FELT2], .6, axis='x', bottom=FELT, top=FELT2)
        if kind == 'straw': p.body((x - 2, y, z), [(-3, 23), (0, 24), (2, 12), (10, 11), (13, 5)], 10, [STRAW2, STRAW2, STRAW, STRAW], .6, axis='x', bottom=STRAW2, top=STRAW)
        if kind == 'boot': p.beam((x, y + 14, z), (x, y - 12, z + 2), 13, 12, BOOT, chamfer=2); p.beam((x, y - 12, z + 4), (x, y - 13, z - 20), 11, 12, BOOT, chamfer=2, ends=SOLE)
        if kind == 'scarf':
            q = [(x, y, z), (x + 30, y + 5, z + 5), (x + 62, y - 2, z + 1), (x + 96, y + 7, z + 8)]
            for i, (a, b) in enumerate(zip(q, q[1:])): p.beam(a, b, 14 - 2 * i, 4, RED, chamfer=0)
            p.beam((x, y + 8, z), (x + 3, y - 16, z), 9, 9, RED, chamfer=1)
    m = p.finish(); m.save('model.bin'); print(len(m.F), 'faces')
