"""The special of the Ferryman, in one picture: its shadow lies on the water-black floor before it does. `shade` (120 cycles, the four ticks of `warn`): the
outline of a ray, dark, with a pale edge that closes in on it once a tick. `wash` (48): what is under it is thrown out along that same outline."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
PIT, PIT2, EDGE, PALE = h(42, 2, 5), h(42, 2, 12), h(8, 2, 60), h(8, 1, 84)
FOAM, SEA, SEA2, DEEP = h(32, 1, 80), h(32, 2, 50), h(33, 3, 32), h(34, 3, 18)
N = 28; Z = 128                                                   # the mark lies a tile nearer to him than the tile he aims at
OUT = [(0, -250), (84, -232), (170, -196), (300, -128), (352, -50), (318, 30), (190, 78), (86, 128), (36, 190), (0, 210)]          # half of it: x, back
OUT = OUT + [(-x, b) for x, b in OUT[-2:0:-1]]


def far(a):
    """how far the outline lies from the middle in this direction (0 = back)"""
    dx, db = sin(a), cos(a); best = 0
    for (x1, b1), (x2, b2) in zip(OUT, OUT[1:] + OUT[:1]):
        ex, eb = x2 - x1, b2 - b1; det = dx * -eb + ex * db
        if abs(det) < 1e-9: continue
        t = (x1 * -eb + ex * b1) / det; u = (dx * b1 - db * x1) / det
        if t > 0 and -1e-6 <= u <= 1 + 1e-6: best = max(best, t)
    return best


W = [far(tau * k / N) for k in range(N)]


def finish(f, g, name, pose, T, hold=2):
    g.sampled(name, pose, T, hold, loop=False); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


# ---------------------------------------------------------------- the shadow
f, g = Fx(), Rig('shade'); g.joint('floor', None, (0, 0, 0)); g.joint('dark', 'floor', (0, 0, Z)); g.joint('rim', 'floor', (0, 0, Z))
f.part('dark', 'dark').glow('dark', 60)
for a, b, c in ((0, .34, PIT), (.34, .66, PIT), (.66, .9, PIT2)): f.disc(a, b, c, N, at=(0, Z), y=2, wobble=lambda k: W[k])
f.glow('edge', 0); f.disc(.9, .96, EDGE, N, at=(0, Z), y=14, wobble=lambda k: W[k])
f.part('rim', 'rim').glow('rim', 40); f.disc(.955, 1.0, PALE, N, at=(0, Z), y=15, wobble=lambda k: W[k])
grow = curve((0, .3), (24, .8), (60, .92), (108, .97), (120, 1.02))


def pose(t):
    u = (t % 30) / 30; k = [1.55, 1.40, 1.25, 1.12][min(3, int(t // 30))]; r = k + (1.0 - k) * min(1, u / .8) ** 1.6; s = grow(t)
    return {'dark.scale': (s, 1, s), 'rim.scale': (r, 1, r), 'rim.fade': .75 if u < .08 or u > .9 else 0, 'dark.fade': curve((0, .7), (10, 0), (114, 0), (120, .5))(t), 'edge.fade': curve((0, 1), (14, 0), (114, 0), (120, 1))(t)}


finish(f, g, 'shade', pose, 120, 3)

# ---------------------------------------------------------------- the wash: torn walls of water run out along the outline, then drops, then a wet print
f, g = Fx(), Rig('wash'); g.joint('floor', None, (0, 0, 0)); g.joint('wet', 'floor', (0, 0, Z)); K = 26
f.part('wet', 'wet').glow('wet', 120); f.disc(.86, 1.0, SEA2, N, at=(0, Z), y=3, wobble=lambda k: W[k] * (1 + .05 * sin(k * 2.7))); f.glow('wet2', 60); f.disc(1.0, 1.07, FOAM, N, at=(0, Z), y=4, wobble=lambda k: W[k] * (1 + .05 * sin(k * 2.7)))
# one wall of water, torn along its crest, that leaves the outline and falls over outwards
g.joint('wall', 'floor', (0, 0, Z)); g.joint('crest', 'floor', (0, 0, Z)); top = [1 + .42 * sin(k * 1.9) + .30 * sin(k * 3.7 + 2) for k in range(N)]
ring = lambda q, y, w=False: [(q * W[k] * sin(tau * k / N), y * (top[k] if w else 1), q * W[k] * cos(tau * k / N) + Z) for k in range(N)]
f.part('wall', 'wall').glow('wall'); R = f.solid([ring(.90, 0), ring(.97, 40), ring(1.02, 92, True), ring(1.10, 104, True), ring(1.08, 64), ring(1.05, 0)], lambda b, k: [SEA2, SEA if k % 3 else SEA2, FOAM, SEA if k % 2 else FOAM, SEA2][b], bottom=False, top=False)
f.relabel(R[2], 'crest'); f.relabel(R[3], 'crest')
for k in range(12):
    a = tau * (k + .2) / 12; r = far(a); g.joint(f'd{k}', 'floor', (r * sin(a), 30, r * cos(a) + Z)); f.part('drop', f'd{k}').glow('drop'); f.blob((r * sin(a), 30, r * cos(a) + Z), 10 if k % 3 else 15, [SEA2, SEA, FOAM], n=4)
rise = curve((0, .55), (4, 1.1), (10, 1), (22, .55), (36, .08), (48, .03)); run = curve((0, 0), (30, 62), (48, 74), ease='out')


def pose(t):
    p = {'wall.fade': curve((22, 0), (34, 1))(t), 'drop.fade': curve((28, 0), (38, 1))(t), 'wet.fade': curve((30, 0), (46, 1))(t), 'wet2.fade': curve((26, 0), (42, 1))(t), 'wet.scale': (1 + t * .0035, 1, 1 + t * .0035)}
    q = 1 + run(t) / 330; y = rise(t); p['wall.scale'] = (q, max(.03, y), q); p['crest.scale'] = (q * (1 + .10 * run(t) / 74), max(.03, y * .96), q * (1 + .14 * run(t) / 74))
    for k in range(12): a = tau * (k + .2) / 12; d = (2.2 + k % 3 * .6) * t; y = (4.6 + k * 5 % 4 * .8) * t - .24 * t * t; p[f'd{k}.move'] = (d * sin(a), max(-22, y), d * cos(a))
    return p


finish(f, g, 'wash', pose, 48)
