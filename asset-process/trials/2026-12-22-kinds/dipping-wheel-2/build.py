"""The dipping wheel, made again. It has dipped so long that its own tallow has swallowed it: a hill of wax, run down on every side, holds a dark plank wheel by the axle and has a pool
of melt in its lap; the wheel turns in it and brings the candles up. One mass and one thing stuck through it."""
import math
from osrskit.colour import hsl as h
from osrskit.scenery import Piece
from osrskit.rig import Rig
PLANK, PLANKL, PLANKD, CUT = h(5, 3, 27), h(5, 3, 33), h(4, 3, 18), h(6, 3, 42)
WAX, WAXL, WAXD, WAXF, MELT, IRON = h(8, 1, 76), h(8, 1, 92), h(7, 1, 58), h(6, 2, 40), h(8, 4, 62), h(0, 0, 18)
HUB = 122; rad = math.radians; p = Piece()

# ---- the hill: what ran down stands out in ribs, no two as wide; k = 0 is the back, 7 the front
p.part('hill', 'stand'); K = 14
RIB = [1, .84, 1.05, .9, 1.1, .82, .98, 1.12, .86, 1.04, .8, 1.07, .92, 1.02]; TOP = [0, -9, 4, -14, 2, -6, -12, -3, -16, 3, -8, 5, -11, -2]; ARM = {3: 30, 4: 46, 10: 24, 11: 50}          # the arms rise left and right
def ring(rx, rz, y, dip=0., arm=0., rib=1.): return [(rx * (1 + (RIB[k] - 1) * rib) * math.sin(math.tau * k / K), y + dip * TOP[k] + arm * ARM.get(k, 0), rz * (1 + (RIB[(k + 5) % K] - 1) * rib) * math.cos(math.tau * k / K)) for k in range(K)]
def paint(b, k):
    return ([WAXF, WAXD, WAX, WAXL, WAXD] if RIB[k] > .95 else [WAXF, WAXF, WAXD, WAX, WAXD])[b]
p.solid([ring(92, 98, 0), ring(80, 86, 22), ring(68, 76, 48, .5, .3), ring(56, 68, 62, 1, 1, .7), ring(42, 60, 60, 1, .9, .3), ring(40, 58, 46, 0, 0, .3)], paint, bottom=False, top=MELT)
# ---- the arms: two stumps of wax grown up round the axle, one higher
for s, y, w in ((-1, 26, 19), (1, 13, 23)):
    p.solid([[(s * 58 + a * w * (1.25, 1, .8, .55)[i] + (0, 3, -2, 1)[i], u, b * w * (1.35, 1.05, .95, .5)[i] + (0, -3, 4, 1)[i]) for a, b in ((-.9, -.5), (-.2, -1), (.8, -.7), (1, .3), (.2, 1), (-.8, .7))] for i, u in enumerate((48, 88, HUB + 4, HUB + y))], [WAXD, WAX, WAXL], bottom=False, top=WAXL)
p.part('axle', 'stand'); p.turned((-86, HUB, 0), [(0, 7), (168, 8)], IRON, n=6, axis='x')

# ---- the wheel: three planks of unequal width, sawn round by eye, a batten on either side
p.part('wheel', 'wheel'); TILT = rad(17); TC, TS = math.cos(TILT), math.sin(TILT)
def on(q, v, x): return (x, HUB + q * TS + v * TC, q * TC - v * TS)
def edge(v, side, k): r = 82 + (3, -4, 1, 4, -3, 2, -2)[k % 7]; return side * math.sqrt(max(16, r * r - v * v))
for k, (lo, hi, c, x0, x1) in enumerate(((-78, -28, PLANK, -11, 11), (-26, 30, PLANKL, -13, 10), (33, 79, PLANK, -10, 12))):
    mid = (lo + hi) / 2 + (5 if k % 2 else -4); face = [(edge(lo, 1, k), lo), (edge(mid, 1, k + 2), mid), (edge(hi, 1, k + 4), hi), (edge(hi, -1, k + 1), hi), (edge(mid, -1, k + 3), mid), (edge(lo, -1, k + 5), lo)]
    p.solid([[on(q * .96, v, x0) for q, v in face], [on(q, v, x0 + 5) for q, v in face], [on(q, v, x1 - 4) for q, v in face], [on(q * .96, v, x1) for q, v in face]],
            lambda b, q, c=c: WAX if b == 1 and q in (0, 1, 3, 4) else WAXD if q in (0, 1, 3, 4) else PLANKD, bottom=c, top=c)          # its rim goes through the melt at every turn
p.beam(on(-30, -60, 14), on(-26, 62, 14), 21, 8, PLANKD, ends=CUT, up=(1, 0, 0), taper=.85); p.beam(on(33, -57, -15), on(37, 60, -15), 22, 8, PLANKD, ends=CUT, up=(1, 0, 0), taper=.9)

# ---- what it brings up: four pegs through the rim, a fat dip on each, two on one
PEG = [(22, 72, [(27, 60, 15)]), (104, 74, [(-26, 46, 17), (25, 58, 13)]), (196, 71, [(26, 50, 16)]), (287, 75, [(-27, 62, 14)])]
for k, (a, r, dips) in enumerate(PEG):
    u, b = round(HUB + r * math.cos(rad(a))), round(r * math.sin(rad(a))); lo, hi = min(-15, *(x - 9 for x, *_ in dips)), max(15, *(x + 9 for x, *_ in dips))
    p.part('pegs', f'peg{k}'); p.beam((lo, u + 1, b), (hi, u - 1, b + 1), 10, 10, CUT); p.part('dips', f'peg{k}')
    for j, (x, l, w) in enumerate(dips): p.turned((x, u - l, b), [(0, w * .5), (7, w), (l * .5, w * .8), (l + 3, w * .45)], [WAXD, WAXL, WAX], n=5, turn=31 * j + 17 * k)

g = Rig('wheel'); g.joint('stand', None, (0, 0, 0)); g.joint('wheel', 'stand', (0, HUB, 0))
for k, (a, r, _) in enumerate(PEG): g.joint(f'peg{k}', 'wheel', (0, round(HUB + r * math.cos(rad(a))), round(r * math.sin(rad(a)))))
g.pins(p); m = p.finish(g.numbers()); m.save('model.bin')
C = 576          # a whole turn: nothing repeats, so the loop is the whole turn


def turn(t):
    a = 360 * t / C; sway = lambda k: (4 + k % 3) * math.sin(math.tau * (3 + k % 2) * t / C + k * 1.7)
    return {'wheel': (a, 0, 0), **{f'peg{k}': (-a + sway(k), 0, 0) for k in range(len(PEG))}}


g.sampled('idle', turn, C, 6); g.write('clips')
