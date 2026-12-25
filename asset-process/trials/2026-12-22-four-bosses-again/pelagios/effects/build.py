"""The attacks of Pelagios. Special: its two lamps lay two lights on the floor; they slide together on your tile, and where they meet his own
two shells come up through the ground and shut. Slam: a ring of sea water runs out from the fists. Times in client cycles."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
LIGHT, GOLD, AMBER, DUSK = h(8,6,92), h(7,7,72), h(6,7,52), h(5,6,30)                                  # the lamps
IV, IV2, IV3, GUM, GUM2, PIT = h(8,2,82), h(8,2,62), h(7,3,40), h(0,6,26), h(0,6,14), h(35,4,5)      # the mouth
FOAM, SEA, SEA2, DEEP = h(32,2,84), h(32,4,56), h(33,5,36), h(34,5,20)                               # the water
def finish(f, g, name, pose, T, hold=2, **seq): g.sampled(name, pose, T, hold, loop=False, **seq); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)

SH, SHL, SHD, SHX, WO = h(62,2,36), h(62,2,46), h(62,2,25), h(62,2,16), h(5,1,52)                      # his own shell and the bleached beak of it
LIP, LIPL, FLE = h(31,5,36), h(31,5,48), h(33,5,20)                                                # his own mantle
FOLD = 5
def wave(a): return cos(a * FOLD * 1.02)                                                              # 1 on the crest of a fold; a from -75 to 75 degrees
def face(f, P, col, look):
    """a quad that is seen from the side `look` points to"""
    u = [P[1][k] - P[0][k] for k in range(3)]; v = [P[2][k] - P[0][k] for k in range(3)]; n = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]); Q = [f.v(*p) for p in P]
    f.quad(*(Q if sum(a*b for a, b in zip(n, look)) * FLIP > 0 else Q[::-1]), col)
FLIP = 1
# ---------------------------------------------------------------- lamps: the warning, 120 cycles = the four ticks of the call. Where the two lights meet the ground opens and his lip shows in it
f, g = Fx(), Rig('lamps'); g.joint('floor', None, (0, 0, 0)); g.joint('pit', 'floor', (0, 0, 0)); fold = lambda k: 1 + .13 * cos(k * tau * 10 / 20); f.part('pit', 'pit').glow('pit', 250); f.disc(0, 74, PIT, 20, y=2, wobble=fold); f.disc(74, 92, FLE, 20, y=2, wobble=fold); f.disc(92, 104, LIP, 20, y=3, wobble=fold)
for q in (-1, 1):
    j = f'l{q}'; g.joint(j, 'floor', (0, 0, 0)); f.part('light', j).glow('light', 150); f.disc(0, 40, GOLD, 14, y=6 + q); f.glow('light', 60); f.disc(40, 58, AMBER, 14, y=6 + q); f.glow('rim', 0); f.disc(58, 67, LIGHT, 14, y=7 + q); f.disc(67, 71, DUSK, 14, y=7 + q)
for k in range(10):                                          # the crests of the two lips show just before they close
    a = tau * k / 10; j = f't{k}'; g.joint(j, 'floor', (98 * sin(a), 0, 98 * cos(a))); f.part('points', j).glow('points', 0); f.tongue((98 * sin(a), 0, 98 * cos(a)), (92 * sin(a), 34, 92 * cos(a)), 17, [SH, SHL, LIPL], n=4, belly=.2)
T = 120; out = curve((0, 190), (34, 104), (60, 120), (98, 0)); side = curve((0, 60), (40, -46), (70, 34), (98, 0)); size = curve((0, .2), (10, .86), (60, .92), (98, 1), (112, 1.05), (120, .9)); up = curve((92, .02), (108, .8), (120, 1.25))
def pose(t):
    p = {'light.fade': curve((0, 1), (8, 0), (112, 0), (120, .6))(t), 'rim.fade': curve((0, 1), (6, 0), (112, 0), (120, 1))(t), 'pit.fade': curve((56, 0), (92, -1))(t), 'pit.scale': (curve((56, .4), (104, 1))(t), 1, curve((56, .4), (104, 1))(t))}
    for q in (-1, 1): p[f'l{q}.move'] = (q * out(t), 0, q * side(t)); s = size(t) * (1 + .03 * sin(t * .5 + q)); p[f'l{q}.scale'] = (s, 1, s)
    for k in range(10): y = up(t + (k * 7 % 4)); p[f't{k}.scale'] = (min(1, y * 3), y, min(1, y * 3))
    return p
finish(f, g, 'lamps', pose, T, 3)

# ---------------------------------------------------------------- jaws: the hit. His own two shells come up through the ground and shut over the tile on the fifth cycle, hold, grind, and sink
f, g = Fx(), Rig('jaws'); g.joint('floor', None, (0, 0, 0)); W, HT, B = 128, 196, 74
for q, n in ((-1, 'near'), (1, 'far')):
    g.joint(n, 'floor', (0, 0, q * 34)); g.joint('b' + n, n, (0, -8, q * 34)); A = [math.radians(x) for x in range(-80, 81, 10)]; RR = (.10, .34, .62, .86, 1.)
    def at(a, r, inn=0., q=q):
        w = wave(a) * (1 if q > 0 else -1); amp = r ** 1.1; y = -8 + HT * cos(a * .80) * r * (1 - .10 * inn) + (24 * w if r == 1. else 0); x = W * sin(a) * r ** .7 * (1 - .10 * inn) * 1.05; z = 34 * 0 + q * (B * sin(math.pi * min(1, r) ** .75) * (1 - .22 * inn) * cos(a * .55) + 13 * w * amp * (1 - .5 * inn) + 4)
        return (x, y, z)
    for r0, r1 in zip(RR, RR[1:]):
        for a0, a1 in zip(A, A[1:]):
            m = (a0 + a1) / 2; w = (wave(a0) + wave(a1)) / 2 * (1 if q > 0 else -1); c = WO if r1 <= .34 and w > .2 else SHL if w > .45 else SHD if w < -.35 else SH
            f.part('shell', 'b' + n).glow('mouth'); face(f, [at(a0, r0), at(a1, r0), at(a1, r1), at(a0, r1)], c, (sin(m), .4, q))
            face(f, [at(a0, r0, 1), at(a1, r0, 1), at(a1, r1, 1), at(a0, r1, 1)], FLE if r1 < .9 else LIP, (-sin(m), -.1, -q))
    f.part('lip', 'b' + n).glow('mouth')
    for a0, a1 in zip(A, A[1:]): face(f, [at(a0, 1.), at(a1, 1.), at(a1, 1., 1), at(a0, 1., 1)], LIPL if wave((a0 + a1) / 2) * (1 if q > 0 else -1) > 0 else LIP, (0, 1, -q * .3))
f.part('pit', 'floor').glow('pit', 30); f.disc(0, 118, PIT, 20, y=2, wobble=fold); f.disc(118, 134, SHX, 20, y=2, wobble=fold)
for k in range(11): a = tau * k / 11 + .3; g.joint(f'd{k}', 'floor', (96 * sin(a), 10, 96 * cos(a))); f.part('spray', f'd{k}').glow('spray'); f.blob((96 * sin(a), 10, 96 * cos(a)), 11 if k % 3 else 17, [SEA2, SEA, FOAM], n=4)
T = 48; shut = curve((0, 58), (2, 44), (5, -9), (8, -1), (12, -8), (21, -8), (24, 2), (28, -9), (48, -10), ease='linear'); rise = curve((0, .55), (3, 1.05), (6, 1), (28, 1), (46, .12))
def pose(t):
    p = {'mouth.fade': curve((38, 0), (46, 1))(t), 'pit.fade': curve((30, 0), (46, 1))(t), 'spray.fade': curve((24, 0), (36, 1))(t)}
    for q, n in ((-1, 'near'), (1, 'far')): p['b' + n] = (q * OPEN * shut(t), 0, 0); y = rise(t); p[n + '.scale'] = (1, y, 1)
    for k in range(11): a = tau * k / 11 + .3; u = max(0, t - 3); d, y = (1.9 + k % 3 * .8) * u, (7.2 + k * 5 % 4 * .9) * u - .24 * u * u; s = 1 if 3 < t < 34 else .02; p[f'd{k}.move'] = (d * sin(a), max(-14, y), d * cos(a)); p[f'd{k}.scale'] = (s,) * 3
    return p
OPEN = 1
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
