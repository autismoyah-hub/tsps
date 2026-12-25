"""The dipping wheel, ninth design. The wheel is the workman: a cartwheel laid aslant on a slanting trunk, candles tied to its rim, a stone vat of tallow over a fire under the low side. It never stops, and each candle in its turn goes in."""
import math
import numpy as np
from osrskit.mass import Mass
from osrskit.rig import Rig, rot, euler
from osrskit.colour import hsl as h
B = [h(5, 2, 24), h(5, 2, 30)]; CUT, CUT2 = h(6, 3, 48), h(6, 3, 40); RIM, RIM2, SPOKE, HUBC = h(6, 3, 40), h(6, 3, 31), h(5, 3, 31), h(5, 3, 26)
ST, ST2, ST3, SOOT, EMB, EMB2 = h(9, 1, 30), h(9, 1, 24), h(9, 1, 37), h(5, 1, 9), h(3, 7, 48), h(5, 7, 60)
TAL, TAL2, WICK = h(9, 2, 88), h(9, 2, 74), h(6, 2, 24)
C0, TILT, R, N = np.array((0., 150, 20)), 42, 64, 6
T = rot(TILT, 0, 0); T = T if (T @ (0, 0, -1.))[1] < 0 else rot(-TILT, 0, 0)          # the front goes down
at = lambda k: C0 + T @ (R * math.sin(math.tau * k / N), 0, -R * math.cos(math.tau * k / N))
p = Mass(6)
p.part('trunk', 'stand'); foot, head = np.array((3., 0, 80)), C0 - T @ (0., 4, 0)
p.body(tuple(foot), [(0, 30, 28), (10, 24, 22), (44, 18, 17), (92, 16, 15), (head[1] - 4, 18, 16)], 9, lambda j, k: B[0] if k % 4 == 1 else B[1], .8, lambda j, k: 1 + .16 * math.sin(k * 2.2 + 1) * (j < 2), lean=(head[0] - foot[0], head[2] - foot[2]), top=CUT2)
p.part('vat', 'stand'); M = 14; MOUTH = (13, 0)                                 # one stone, hollowed, with a mouth for the fire
def stone(j, k):
    if j >= 6: return TAL2
    if k in MOUTH and j < 3: return (EMB2, EMB, SOOT)[j]
    return (ST2, ST2, ST, ST, ST3, ST3)[j]
p.body((-2, 0, -40), [(0, 66, 42), (8, 70, 45), (28, 67, 43), (44, 64, 40), (56, 67, 42), (62, 62, 38), (58, 53, 30), (51, 51, 28)], M, stone, .6, lambda j, k: (.58 if k in (13, 0, 1) and j in (1, 2) else 1) * (1 + .05 * math.sin(k * 2.3 + j) * (j < 5)), bottom=False, top=TAL)
p.part('wheel', 'wheel'); n0 = len(p.P)
p.body((0, 0, 0), [(-6, 54), (-7, 73), (5, 75), (7, 56), (-6, 54)], 16, (RIM2, RIM2, RIM, RIM2), .5, bottom=False, top=False)
for a in (15, 75, 135): x, z = 62 * math.cos(math.radians(a)), 62 * math.sin(math.radians(a)); p.beam((-x, -1, -z), (x, -1, z), 12, 8, SPOKE, up=(0, 1, 0), chamfer=2)
p.body((0, 0, 0), [(-9, 17), (9, 19), (17, 14), (24, 11)], 9, lambda j, k: HUBC, .5, top=CUT)          # the hub, and the end of the trunk come through it
for i in range(n0, len(p.P)): p.P[i] = tuple(C0 + T @ np.array(p.P[i], float))
SHAPE = [(66, 10), (60, 9), (70, 10), (44, 10), (64, 9), (56, 10)]              # no two alike, and one that has broken
for k in range(N):
    x, y, z = at(k); l, r = SHAPE[k]; p.part('candles', f'c{k}')
    p.body((x, y - l - 4, z), [(0, r * .5), (4, r), (l - 16, r * .8), (l - 12, 2.5), (l + 2, 2.5)], 6, lambda j, i: TAL if j < 2 else TAL2 if j == 2 else WICK, 0, top=WICK, turn=k * 25)
g = Rig('wheel9'); g.joint('stand', None, (0, 0, 0)); g.joint('wheel', 'stand', tuple(int(round(v)) for v in C0))
for k in range(N): g.joint(f'c{k}', 'wheel', tuple(int(round(v)) for v in at(k)))
g.pins(p); m = p.finish(g.numbers()); m.save('model.bin'); print(len(m.F), 'faces')
C = 480                                                                       # once round in ten seconds
def turn(t):
    a = 360 * t / C; W = T @ rot(0, a, 0) @ T.T; q = {'wheel': tuple(float(v) for v in euler(W))}
    for k in range(N): s = 5 * math.sin(math.tau * (5 * t / C + k / N)); q[f'c{k}'] = tuple(float(v) for v in euler(W.T @ rot(0, 0, s)))
    return q
g.sampled('idle', turn, C, 6); g.write('clips')
