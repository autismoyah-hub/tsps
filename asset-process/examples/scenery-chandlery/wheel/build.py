"""The dipping wheel. Two rims carry six rods that hang level; the lowest passes through the tallow trough. One loop = one sixth of a turn."""
import math, sys
sys.path.insert(0, '..')
from palette import *; from parts import candle
from osrskit.scenery import Piece
from osrskit.rig import Rig
HUB, R, N, W = 138, 74, 6, 42                       # height of the axle, radius to the rods, rods, half the distance between the rims
at = lambda k, r=R, n=N: (HUB + r * math.sin(math.tau * k / n), r * math.cos(math.tau * k / n))
p = Piece()
# ---- the stand: two splayed trestles, tied low by a rail, the axle in a block on top
p.part('stand', 'stand')
for s in (-1, 1):
    for t in (-1, 1): p.beam((s * 70, 0, t * 66), (s * 60, HUB + 4, t * 5), 14, 16, OAK2, chamfer=2, taper=.8, ends=END, level=True)
    p.beam((s * 67, 26, -60), (s * 67, 26, 60), 8, 12, OAKD, ends=END)
    p.board((s * 60, HUB - 2, 0), (16, 16, 26), OAK2, chamfer=2, top=OAK)
# ---- the hearth under the trough, embers in its mouth
p.part('hearth', 'stand')
p.board((0, 0, 0), (64, 16, 112), BRICK, chamfer=0, taper=.96)
for t in (-1, 1): p.board((0, 0, t * 55), (30, 11, 6), EMBER, top=EMBER)
# ---- the trough: flared staves, an iron band, tallow inside
p.part('trough', 'stand')
def tub(y, f): return [(x * f, y, z * f) for x, z in ((-34, -60), (-22, -70), (22, -70), (34, -60), (34, 60), (22, 70), (-22, 70), (-34, 60))]
p.solid([tub(16, .9), tub(28, .95), tub(35, .98), tub(52, 1.05), tub(52, .95), tub(44, .92)], [OAK2, IRON, OAK, OAKL, OAKD], top=MELT)
# ---- the wheel
p.part('wheel', 'wheel'); M = 12
for s in (-1, 1):
    x = s * W; o = [(x, *at(k, R + 8, M)) for k in range(M)]; i = [(x, *at(k, R - 6, M)) for k in range(M)]
    p.apart = True; T = 5; ring = [[p.v(q[0] + d, q[1], q[2]) for q in l] for l, d in ((o, -T), (o, T), (i, T), (i, -T))]; p.apart = False
    for a, b, c in ((0, 1, END), (1, 2, OAKL), (2, 3, OAK), (3, 0, OAKL)): p.between(ring[a], ring[b], c, both=False, turn=0)
    for k in range(3): p.beam((x, *at(k + .5, R - 5)), (x, *at(k + 3.5, R - 5)), 7, 9, OAK, up=(1, 0, 0))
p.turned((-74, HUB, 0), [(0, 6), (148, 6)], IRON, n=6, axis='x'); p.turned((-54, HUB, 0), [(0, 13), (108, 13)], OAK, n=8, axis='x')
# ---- rods with their candles
for k in range(N):
    y, z = at(k); y, z = round(y), round(z); p.part('rods', f'rod{k}'); p.beam((-W - 10, y, z), (W + 10, y, z), 7, 7, OAKL, ends=END)
    p.part('candles', f'rod{k}')
    for j in range(4):
        candle(p, -27 + 18 * j, y - 2, z)
g = Rig('wheel'); g.joint('stand', None, (0, 0, 0)); g.joint('wheel', 'stand', (0, HUB, 0))
for k in range(N): y, z = at(k); g.joint(f'rod{k}', 'wheel', (0, round(y), round(z)))
g.pins(p); m = p.finish(g.numbers()); m.save('model.bin')
C = 96                                               # cycles for a sixth of a turn: a slow, heavy wheel
def turn(t):
    a = 60 * t / C; b = 4 * math.sin(math.tau * t / C)
    return {'wheel': (a, 0, 0), **{f'rod{k}': (-a + b, 0, 0) for k in range(N)}}
g.sampled('idle', turn, C, 3); g.write('clips')
