"""GAP: the doors are pressed open a hand's breadth. First a line of cold light on the floor, from the crack toward whoever stands there, widening to the whole passage; then what blows through it: long pale streaks close over the ground, and the small stones go with them."""
import sys; sys.path.insert(0, '..')
from lib import *
X, FAR, W = 64, 1720, 250; r = random.Random(12)
f, g = new('warning', ('light', (X, 0, 190)), ('edge', (X, 0, 190)))
for part, k0, k1, al, col in (('light', 0., .5, 190, COLD2), ('light', .5, .86, 206, COLD3), ('edge', .86, 1., 140, COLD)):
    f.part(part, part).glow(part, al)
    for i in range(12):
        a, b = 190 - FAR * i / 12, 190 - FAR * (i + 1) / 12; wa, wb = [W * min(1, .52 + 2.2 * q) * (1 + .03 * math.sin(q * 40)) for q in (i / 12, (i + 1) / 12)]
        for s in (1, -1): f.mark([(X + s * wa * k0, a), (X + s * wa * k1, a), (X + s * wb * k1, b), (X + s * wb * k0, b)], col, 4)
f.glow()
def pose(t): s = curve((0, .02), (30, .10), (90, .42), (150, .86), (180, 1.))(t); q = curve((0, .5), (40, 1.), (180, 1.))(t); return {'light.scale': (s, 1, q), 'edge.scale': (s, 1, q), 'light.fade': curve((0, .8), (24, 0), (110, -.1), (180, -.5))(t), 'edge.fade': curve((0, .8), (24, 0), (180, -.5))(t)}
finish(f, g, 'warning', pose, 180, 3)
f, g = new('impact', *[(f's{k}', (0, 0, 0)) for k in range(8)], ('bed', (X, 0, 190)))
f.part('bed', 'bed').glow('bed', 214); f.mark([(X - W * .5, 190), (X + W * .5, 190), (X + W, -400), (X - W, -400)], COLD2, 4); f.mark([(X - W, -400), (X + W, -400), (X + W, 190 - FAR), (X - W, 190 - FAR)], COLD2, 4)
for i in range(64):
    k = i % 8; x = X + r.uniform(-W + 16, W - 16); u = r.uniform(14, 150) ** 1; z = r.uniform(-700, 190); le = r.uniform(150, 330); f.part(f's{k}', f's{k}').glow('streak', (120, 170, 200)[i % 3]); f.tongue((x, u, z), (x + r.uniform(-14, 14), u + r.uniform(-8, 8), z - le), r.uniform(5, 12), [COLD, COLD2, COLD3], n=4)
for i in range(30): k = i % 8; f.part(f's{k}', f's{k}').glow('stones', 0); w = r.uniform(7, 17); chip(f, (X + r.uniform(-W, W), r.uniform(8, 60), r.uniform(-500, 150)), (w, w * .7, w), GRIT[i % 3], i)
f.glow()
def pose(t):
    e = curve((66, 0), (82, 1))(t); p = {'streak.fade': e, 'stones.fade': e, 'bed.fade': curve((0, .2), (6, 0), (66, 0), (84, 1))(t)}
    for k in range(8): u = ((t * 2.6 + k * 21) % 84) / 84; p[f's{k}.move'] = (8 * math.sin(t * .4 + k), 0, 420 - 1500 * u)
    return p
finish(f, g, 'impact', pose, 88, 2)
