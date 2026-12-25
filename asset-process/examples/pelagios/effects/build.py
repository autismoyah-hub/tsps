"""The attacks of Pelagios. Special: its two lamps lay two lights on the floor; they slide together on your tile, and where they meet a mouth closes
through the ground. Slam: a ring of sea water runs out from the fists. Times in client cycles."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
LIGHT, GOLD, AMBER, DUSK = h(8,6,92), h(7,7,72), h(6,7,52), h(5,6,30)                                  # the lamps
IV, IV2, IV3, GUM, GUM2, PIT = h(8,2,82), h(8,2,62), h(7,3,40), h(0,6,26), h(0,6,14), h(35,4,5)      # the mouth
FOAM, SEA, SEA2, DEEP = h(32,2,84), h(32,4,56), h(33,5,36), h(34,5,20)                               # the water
def finish(f, g, name, pose, T, hold=2, **seq): g.sampled(name, pose, T, hold, loop=False, **seq); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)

# ---------------------------------------------------------------- lamps: the warning, 120 cycles = the four ticks of the call
f, g = Fx(), Rig('lamps'); g.joint('floor', None, (0, 0, 0)); g.joint('pit', 'floor', (0, 0, 0)); f.part('pit', 'pit').glow('pit', 250); f.disc(0, 58, PIT, 16, y=2, wobble=lambda k: 1 + .06 * sin(k * 2.4)); f.disc(58, 66, GUM2, 16, y=2, wobble=lambda k: 1 + .06 * sin(k * 2.4))
for q in (-1, 1):
    j = f'l{q}'; g.joint(j, 'floor', (0, 0, 0)); f.part('light', j).glow('light', 150); f.disc(0, 40, GOLD, 14, y=4 + q); f.glow('light', 60); f.disc(40, 58, AMBER, 14, y=4 + q); f.glow('rim', 0); f.disc(58, 67, LIGHT, 14, y=5 + q); f.disc(67, 71, DUSK, 14, y=5 + q)
for k in range(12):                                          # the points of the teeth show just before they close
    a = tau * (k + .5) / 12; j = f't{k}'; g.joint(j, 'floor', (60 * sin(a), 0, 60 * cos(a))); f.part('points', j).glow('points', 0); f.tongue((60 * sin(a), 0, 60 * cos(a)), (55 * sin(a), 26, 55 * cos(a)), 6, [IV3, IV2, IV], n=3)
T = 120; out = curve((0, 190), (34, 104), (60, 120), (98, 0)); side = curve((0, 60), (40, -46), (70, 34), (98, 0)); size = curve((0, .2), (10, .86), (60, .92), (98, 1), (112, 1.05), (120, .9)); up = curve((92, .02), (108, .8), (120, 1.25))
def pose(t):
    p = {'light.fade': curve((0, 1), (8, 0), (112, 0), (120, .6))(t), 'rim.fade': curve((0, 1), (6, 0), (112, 0), (120, 1))(t), 'pit.fade': curve((56, 0), (92, -1))(t), 'pit.scale': (curve((56, .5), (100, 1))(t), 1, curve((56, .5), (100, 1))(t))}
    for q in (-1, 1): p[f'l{q}.move'] = (q * out(t), 0, q * side(t)); s = size(t) * (1 + .03 * sin(t * .5 + q)); p[f'l{q}.scale'] = (s, 1, s)
    for k in range(12): y = up(t); p[f't{k}.scale'] = (min(1, y * 3), y, min(1, y * 3))
    return p
finish(f, g, 'lamps', pose, T, 3)

# ---------------------------------------------------------------- jaws: the hit. Two halves of a mouth shut over the tile on the fifth cycle, hold, grind, and sink
f, g = Fx(), Rig('jaws'); g.joint('floor', None, (0, 0, 0))
for q, n in ((-1, 'near'), (1, 'far')):
    g.joint(n, 'floor', (0, 0, q * 66)); f.part('gum', n).glow('mouth'); at = lambda a, r, y, q=q: (r * sin(a), y, q * r * cos(a)); K = [math.radians(x) for x in range(-84, 85, 21)]; R = []
    for a in K: R.append([f.v(*at(a, 80, -6)), f.v(*at(a, 76, 20)), f.v(*at(a, 60, 22)), f.v(*at(a, 56, -6))])
    for A, B in zip(R, R[1:]):
        for i, c in ((0, GUM2), (1, GUM), (2, GUM2)): (f.quad(A[i], A[i + 1], B[i + 1], B[i], c) if q > 0 else f.quad(B[i], B[i + 1], A[i + 1], A[i], c))
    f.part('teeth', n).glow('mouth')
    for i, l in enumerate((62, 96, 74, 124, 70, 104, 58) if q > 0 else (58, 90, 118, 78, 112, 84, 60)):
        a = math.radians(-72 + 24 * i + (0 if q > 0 else 6)); f.tongue(at(a, 68, 8), at(a, 64, 10 + l), 11 if l < 80 else 14, [IV3, IV2, IV], n=4, bend=tuple(x * .13 for x in at(a, 68, 0)), belly=.25)
f.part('pit', 'floor').glow('pit', 30); f.disc(0, 74, PIT, 14, y=2, wobble=lambda k: 1 + .06 * sin(k * 2.4))
for k in range(9): a = tau * k / 9 + .3; g.joint(f'd{k}', 'floor', (60 * sin(a), 10, 60 * cos(a))); f.part('spray', f'd{k}').glow('spray'); f.blob((60 * sin(a), 10, 60 * cos(a)), 9 if k % 3 else 13, [SEA2, SEA, FOAM], n=4)
T = 48; shut = curve((0, 14), (2, 26), (5, -47), (8, -41), (20, -42), (23, -47), (27, -42), (48, -30), ease='linear'); rise = curve((0, .62), (3, 1.08), (6, 1), (26, 1), (46, .1))
def pose(t):
    p = {'mouth.fade': curve((38, 0), (47, 1))(t), 'pit.fade': curve((30, 0), (47, 1))(t), 'spray.fade': curve((24, 0), (36, 1))(t)}
    for q, n in ((-1, 'near'), (1, 'far')): p[n] = (q * shut(t), 0, 0); y = rise(t); p[n + '.scale'] = (1, y, 1)
    for k in range(9): a = tau * k / 9 + .3; u = max(0, t - 3); d, y = (1.6 + k % 3 * .7) * u, (6.4 + k * 5 % 4 * .8) * u - .24 * u * u; s = 1 if 3 < t < 34 else .02; p[f'd{k}.move'] = (d * sin(a), max(-14, y), d * cos(a)); p[f'd{k}.scale'] = (s,) * 3
    return p
finish(f, g, 'jaws', pose, T)

# ---------------------------------------------------------------- wave: the slam. Half its height on the first cycle, three tiles wide in twenty, then foam on the floor
f, g = Fx(), Rig('wave'); g.joint('floor', None, (0, 0, 0)); [g.joint(j, 'floor', (0, 0, 0)) for j in ('foot', 'crest', 'back', 'wet')]
n = 24; rag = [1 + .05 * sin(k * 2.1) + .05 * sin(k * 3.7 + 1) for k in range(n)]; top = [1 + .34 * sin(k * 1.9) + .26 * sin(k * 3.1 + 2) for k in range(n)]; ring = lambda r, y, w=False: [(r * rag[k] * sin(tau * k / n), y * (top[k] if w else 1), r * rag[k] * cos(tau * k / n)) for k in range(n)]
f.part('wall', 'foot').glow('water'); R = f.solid([ring(100, 0), ring(106, 22), ring(110, 60, True), ring(92, 50, True), ring(70, 14), ring(56, 0)], lambda b, k: [SEA2, SEA if k % 3 else FOAM, FOAM, SEA if k % 2 else SEA2, SEA2][b], bottom=False, top=False)
for i, j in enumerate(('foot', 'foot', 'crest', 'back', 'back', 'back')): f.relabel(R[i], j)
f.part('wet', 'wet').glow('wet', 170)
for k in range(n): f.disc(0, 9 + 5 * (k * 7 % 3), FOAM, 5, y=3, at=((40 + k * 13 % 50) * sin(tau * k / n), (40 + k * 13 % 50) * cos(tau * k / n)), wobble=lambda i: 1 + .3 * sin(i * 2.3))          # flecks of foam left behind it
for k in range(12): a = tau * k / 12; r = 96; g.joint(f'd{k}', 'floor', (r * sin(a), 50, r * cos(a))); f.part('spray', f'd{k}').glow('spray'); f.blob((r * sin(a), 50, r * cos(a)), 9 if k % 2 else 14, [SEA2, SEA, FOAM], n=4)
T = 40; go = curve((0, .7), (24, 2.35), (40, 2.75), ease='out'); hi = curve((0, .6), (3, 1.15), (10, 1), (26, .42), (40, .05))
def pose(t):
    s = go(t); p = {'water.fade': curve((26, 0), (37, 1))(t), 'wet.fade': curve((0, .3), (8, 0), (26, 0), (39, 1))(t), 'spray.fade': curve((24, 0), (32, 1))(t), 'wet.scale': (s * .92, 1, s * .92)}
    for j, k in (('foot', s), ('crest', s * 1.03), ('back', (100 * s - 34) / 70)): p[j + '.scale'] = (k, max(.02, hi(t)), k)                      # the crest keeps its thickness while the ring opens
    for k in range(12): a = tau * k / 12; d = 96 * (s - 1) + 1.0 * t; y = (3.0 + k * 5 % 3 * .9) * t - .22 * t * t; p[f'd{k}.move'] = (d * sin(a), max(-48, y), d * cos(a))
    return p
finish(f, g, 'wave', pose, T)
