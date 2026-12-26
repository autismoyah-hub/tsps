"""Nan's eel wheel: the fen's own trap that works while you sleep. A wheel of three wicker scoops turns in a stone-lined
water box, lifting whatever swims in; this morning one scoop has brought up an eel, and it does not care to stay."""
import math
import numpy as np
from osrskit.mass import Mass
from osrskit.rig import Rig, rot, euler
from osrskit.colour import hsl as h

ST = [h(9, 1, 30), h(9, 1, 40)]                       # fen stone
WATER, WATER2 = h(32, 3, 30), h(32, 2, 40)
WOOD = [h(5, 3, 22), h(5, 3, 30), h(6, 3, 38)]
WICK = [h(8, 4, 34), h(8, 4, 46), h(7, 4, 26)]
EEL, EELB = h(10, 2, 14), h(9, 3, 50)
C = np.array((0., 158, 0)); R = 114                     # the axle, and how far out the scoops ride


def turned_about(deg):                                # about the axle (which points front to back)
    return rot(0, 0, deg)


p = Mass(8)
p.part('box', 'stand')                                # the water box: one heavy stone trough
def stone(j, k): return ST[1] if j == 4 else ST[0] if (k + (j > 1)) % 3 else h(9, 1, 34)
p.body((0, 0, 0), [(0, 108, 52), (10, 114, 57), (32, 108, 52), (38, 111, 55), (43, 103, 49), (39, 93, 42), (28, 90, 40)], 16, stone, .7,
       lambda j, k: 1 + .06 * math.sin(k * 2.6 + j), bottom=False, top=False)
p.part('water', 'stand', priority=1)
p.body((0, 0, 0), [(29, 92, 42), (30, 56, 26)], 16, lambda j, k: WATER if k % 4 else WATER2, 0, bottom=False, top=WATER)
p.part('post', 'stand')                               # one leaning baulk behind the wheel carries the axle
p.beam((10, 0, 92), (1, int(C[1]) + 12, 54), 36, 30, WOOD[1], chamfer=4, taper=.78, ends=WOOD[2])
p.beam((0, int(C[1]), 58), (0, int(C[1]), -46), 18, 18, WOOD[0], chamfer=3, ends=WOOD[2])

# the wheel: two rims on three pairs of arms, a scoop slung between the rims at the head of each
p.part('wheel', 'wheel')
p.turned((C[0], C[1], 0), [(-40, 14), (-35, 24), (35, 24), (40, 14)], [WOOD[0], WOOD[2], WOOD[0]], n=8, axis='back')
for k in range(3):
    p.part(f'arm{k}', 'wheel'); n0 = len(p.P)
    for z in (-30, 30):
        p.beam((0, 14, z), (0, R - 4, z), 15, 11, WOOD[1], chamfer=2.5)
        a0, a1 = math.radians(0), math.radians(120)                                                  # this arm's third of the rim
        p.rope([(float((R - 14) * math.sin(a0 + (a1 - a0) * j / 4)), float((R - 14) * math.cos(a0 + (a1 - a0) * j / 4)), z) for j in range(5)], 7.5, WOOD[2], n=4)
    for i in range(n0, len(p.P)):
        p.P[i] = tuple(C + turned_about(120 * k) @ np.array(p.P[i], float))
    p.part(f'scoop{k}', f'scoop{k}'); n0 = len(p.P)
    rows = [(-40, 7), (-32, 14), (-12, 22), (14, 31), (32, 37), (34, 31), (10, 23), (-14, 14)]          # a wicker cone, open mouth leading
    cols = [WICK[2], WICK[0], WICK[1], WICK[0], WICK[1], h(7, 3, 12), h(7, 3, 9)]
    p.turned((0, R, 0), rows, cols, n=10, axis='x', close=(True, True))
    for i in range(n0, len(p.P)):
        p.P[i] = tuple(C + turned_about(120 * k) @ np.array(p.P[i], float))
# the eel, hanging out of the first scoop
p.part('eel', 'eel', priority=2)
path = [(14, R + 4, -12), (36, R + 14, -30), (56, R + 8, -40), (64, R - 18, -44), (56, R - 46, -44), (70, R - 68, -46), (82, R - 62, -46)]
path = [tuple(C + np.array(q, float)) for q in path]
p.rope(path[:3], 10.5, EEL, n=5); p.rope(path[2:5], 8.5, EEL, n=5); p.rope(path[4:], 5, EEL, n=4)
p.lump(tuple(path[0]), (15, 12, 12), 7, EEL, .05)
p.lump((path[0][0] + 4, path[0][1] + 8, path[0][2] - 9), (4, 4, 4), 5, EELB, 0)

g = Rig('eelwheel'); g.joint('stand', None, (0, 0, 0)); g.joint('wheel', 'stand', tuple(int(v) for v in C))
for k in range(3):
    at = C + turned_about(120 * k) @ np.array((0, R, 0.)); g.joint(f'scoop{k}', 'wheel', tuple(int(round(v)) for v in at))
g.joint('eel', 'scoop0', tuple(int(round(v)) for v in path[1]))
g.pins(p); m = p.finish(g.numbers()); m.save('model.bin'); print(len(m.F), 'faces')
T = 320


def turn(t):
    a = 360 * t / T
    q = {'wheel': (0, 0, a)}
    for k in range(3): q[f'scoop{k}'] = (0, 0, 0)
    q['eel'] = (0, 9 * math.sin(math.tau * 9 * t / T), -a + 16 * math.sin(math.tau * 6 * t / T))        # it hangs, whatever the wheel does, and lashes
    return q


g.sampled('idle', turn, T, 5); g.write('clips')
