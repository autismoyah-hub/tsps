"""The fall of the Downcast. While he sinks and strains the floor already shows what will come down: two soles, small and faint, that grow and darken for five ticks until they are as large as the
ground he will strike. Then he lands, and the dust goes up in the shape of two feet. Lies on the tile under his middle; he looks to negative back."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
S, C, TAU = math.sin, math.cos, math.tau
SOOT, DARK, RIM, HOT = h(5,3,6), h(5,3,12), h(6,6,44), h(7,7,66)
D1, D2, D3, D4, STONE, STONE2 = h(6,2,74), h(6,2,58), h(6,3,42), h(5,3,28), h(6,1,40), h(6,1,26)
def finish(f, g, name, pose, T, hold=2): g.sampled(name, pose, T, hold, loop=False); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)
# one sole, his +x foot, toes to negative back: outline from the heel round the outside; units as on him, times BIG for the ground it strikes
SOLE = [(-26, 78), (6, 92), (34, 78), (42, 40), (46, 0), (56, -44), (60, -78), (30, -96), (-6, -100), (-40, -92), (-46, -56), (-34, -16), (-32, 34)]
TOES = [(-32, -128, 23), (-3, -136, 18), (24, -132, 16), (48, -116, 14)]
BIG = 1.75; X = 150
def sole(q, k=1., grow=0.):
    c = (4, 0); return [(q * (X + ((x - c[0]) * k + math.copysign(grow, x - c[0])) * BIG), (z * k + math.copysign(grow, z)) * BIG) for x, z in SOLE]

# ---- shadow: the warning, 150 cycles = five ticks. Dark field, bright edge; the edge comes in from outside and meets the sole on the last cycle: that is the clock
f, g = Fx(), Rig('shadow'); g.joint('floor', None, (0, 0, 0))
for q, n in ((1, 'l'), (-1, 'r')):
    g.joint('s' + n, 'floor', (q * X, 0, 0)); g.joint('e' + n, 'floor', (q * X, 0, 0))
    f.part('dark', 's' + n).glow('dark', 250); f.mark(sole(q), SOOT, 4)
    for x, z, r in TOES: f.disc(0, r * BIG, SOOT, 9, y=4, at=(q * (X + x * BIG), z * BIG))
    f.part('edge', 'e' + n).glow('edge', 250); a, b, c_ = sole(q, 1., 3), sole(q, 1., 11), sole(q, 1., 15)
    for i in range(len(a)):
        j = (i + 1) % len(a); f.mark([a[i], a[j], b[j], b[i]], RIM, 7); f.mark([b[i], b[j], c_[j], c_[i]], DARK, 7)
    for x, z, r in TOES: f.disc(r * BIG + 3, r * BIG + 15, RIM, 9, y=7, at=(q * (X + x * BIG), z * BIG))
T = 150; size = curve((0, .34), (30, .46), (110, .74), (150, 1.), ease='linear'); edge = curve((0, 1.5), (150, 1.), ease='linear'); dark = curve((0, 0), (14, .42), (110, .7), (150, .95))
def pose(t):
    s = size(t); e = max(s, edge(t)) ; beat = 1 + .035 * max(0, S(TAU * t / 30)); p = {'dark.fade': -dark(t), 'edge.fade': -min(1, t / 9)}
    for n in 'lr': p['s' + n + '.scale'] = (s, 1, s); p['e' + n + '.scale'] = (e * beat, 1, e * beat)
    return p
finish(f, g, 'shadow', pose, T, 3)

# ---- feet: the landing, 48 cycles. The print stays dark in the floor; from its whole edge dust stands up and leans out; stones fly; a low ring of dust runs on
f, g = Fx(), Rig('feet'); g.joint('floor', None, (0, 0, 0)); g.joint('ring', 'floor', (0, 0, 0)); puffs, stones = [], []
f.part('print', 'floor').glow('print', 30)
for q in (1, -1):
    f.mark(sole(q), SOOT, 4)
    for x, z, r in TOES: f.disc(0, r * BIG, SOOT, 9, y=4, at=(q * (X + x * BIG), z * BIG))
f.part('ring', 'ring').glow('ring', 60); f.disc(300, 352, D2, 26, y=9, wobble=lambda k: 1 + .06 * S(k * 2.3)); f.disc(352, 392, D1, 26, y=13, wobble=lambda k: 1 + .06 * S(k * 2.3))
for q in (1, -1):
    O = sole(q, 1., 4) + [(q * (X + x * BIG), z * BIG - r * BIG) for x, z, r in TOES]
    for i, (x, z) in enumerate(O):
        dx, dz = x - q * X, z; l = math.hypot(dx, dz) or 1; dx, dz = dx / l, dz / l; j = f'p{len(puffs)}'; hi = (150, 205, 118, 240, 170)[(i * 3 + (q > 0)) % 5] * (.55 if q * dx < -.3 else 1.)
        g.joint(j, 'floor', (x, 0, z)); f.part('dust', j).glow('dust'); f.tongue((x, 0, z), (x + dx * hi * .42, hi, z + dz * hi * .42), 44, [D4, D3, D1], n=4, bend=(-dx * 22, 20, -dz * 22), belly=.45)
        if i % 2: f.blob((x + dx * hi * .46, hi * .96, z + dz * hi * .46), 32, [D3, D2, D1], n=4)
        puffs.append((j, i))
for k in range(12):
    a = TAU * k / 12 + .2; r = 250; j = f'b{k}'; g.joint(j, 'floor', (r * S(a), 14, r * C(a))); f.part('stone', j).glow('stone'); f.blob((r * S(a), 14, r * C(a)), 24 if k % 3 == 0 else 14, [STONE2, STONE, STONE], n=4); stones.append((j, a, 5. + k * 7 % 5 * 1.1, 6.4 + k * 5 % 4 * 1.2))
T = 48; up = curve((0, .6), (3, 1.08), (9, 1.16), (20, .8), (34, .3), (48, .06)); wide = curve((0, .85), (6, 1.), (48, 1.5)); run = curve((0, .8), (20, 1.5), (34, 1.8), ease='out')
def pose(t):
    p = {'print.fade': curve((34, 0), (46, 1))(t), 'ring.fade': curve((6, 0), (28, 1))(t), 'ring.scale': (run(t), 1, run(t)), 'dust.fade': curve((14, 0), (38, 1))(t), 'stone.fade': curve((30, 0), (42, 1))(t)}
    for j, i in puffs: u = max(0, t - i % 3); p[j + '.scale'] = (wide(u), max(.05, up(u)), wide(u))
    for j, a, v, w in stones: p[j + '.move'] = (v * t * S(a), max(-8, w * t - .24 * t * t), v * t * C(a)); p[j] = (t * 11, 0, t * 7)
    return p
finish(f, g, 'feet', pose, T, 2)
