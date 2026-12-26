"""The smoke hearth: a long low stone hearth of red embers with an ash-pole frame over it, and the night's eels hung head-down
in the smoke, no two the same length. They turn a little in the draught."""
import math
import numpy as np
from osrskit.mass import Mass
from osrskit.rig import Rig
from osrskit.colour import hsl as h

ST = [h(9, 1, 30), h(9, 1, 38), h(8, 1, 24)]
EMB, EMB2, ASH = h(3, 7, 46), h(5, 7, 60), h(5, 1, 14)
WOOD = [h(5, 3, 24), h(5, 3, 32)]
SKIN = [h(7, 4, 22), h(6, 4, 30), h(9, 3, 16)]
CORD = h(7, 2, 50)

p = Mass(9)
p.part('hearth', 'stand')
def stone(j, k):
    return ASH if j >= 5 else ST[(k + j // 2) % 3 if j < 3 else 1]
p.body((0, 0, 0), [(0, 118, 46), (12, 122, 50), (30, 112, 44), (36, 116, 47), (40, 108, 40), (36, 100, 33), (22, 96, 30)], 14, stone, .9,
       lambda j, k: 1 + .07 * math.sin(k * 2.2 + j * .7), bottom=False, top=ASH)
rng = np.random.default_rng(5)
p.part('embers', 'stand', priority=2)
for i, (x, z) in enumerate([(-64, -2), (-38, 8), (-16, -10), (6, 6), (30, -6), (52, 10), (70, -4), (-4, -2)]):
    p.lump((x, 26, z), (15, 10, 13), 7, EMB if i % 3 else EMB2, .2)
p.part('frame', 'stand')
for sx in (-1, 1):
    p.beam((sx * 104, 30, 0), (sx * 100, 190, 0), 15, 15, WOOD[0], chamfer=2, ends=WOOD[1])
p.beam((-124, 184, 0), (124, 184, 0), 12, 12, WOOD[1], chamfer=2, ends=h(6, 3, 42))
EELS = [(-80, 86), (-52, 104), (-25, 78), (2, 112), (30, 90), (57, 100), (82, 72)]
for i, (x, L) in enumerate(EELS):
    p.part(f'eel{i}', f'eel{i}', priority=1)
    z = -3 if i % 2 else 3; top = 180
    p.rope([(x, 184, z), (x, top - 8, z)], 2.2, CORD, n=3)
    w = 6 * math.sin(i * 1.7)
    path = [(x, top - 6, z), (x + w * .3, top - L * .28, z - 1), (x + w, top - L * .56, z - 1), (x + w * .5, top - L * .8, z), (x - w * .4, top - L, z)]
    col = SKIN[i % 3]
    p.rope(path[:3], 6.5, col, n=5); p.rope(path[2:4], 5.2, col, n=5); p.rope(path[3:], 3, col, n=4)
    p.lump((path[-1][0], path[-1][1] - 2, z), (6, 7, 5), 6, SKIN[(i + 1) % 3], .05)           # the head, hanging lowest

g = Rig('smokerack'); g.joint('stand', None, (0, 0, 0))
for i, (x, L) in enumerate(EELS): g.joint(f'eel{i}', 'stand', (x, 182, -3 if i % 2 else 3))
g.pins(p); m = p.finish(g.numbers()); m.save('model.bin'); print(len(m.F), 'faces')
T = 360
def sway(t):
    a = math.tau * t / T
    return {f'eel{i}': (4 * math.sin(2 * a + i * 1.3), 0, 5 * math.sin(a * 3 + i * 2.1)) for i in range(len(EELS))}
g.sampled('idle', sway, T, 12); g.write('clips')
