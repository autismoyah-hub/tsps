"""The cell the Gaolkey locks round its target. One picture: a keyhole of soul light opens in the floor when the key goes in; the floor's lock turns with the key; the bars of a cell leap up and the door is shut.
Cycle 0 is the blow (cycle 36 of clips/special), 18 to 26 the turn, 26 the lock falls (cycle 62), when the damage shows."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
CORE, HOT, SOUL, MID, DEEP, DARK = h(20, 4, 94), h(21, 5, 72), h(22, 6, 52), h(23, 5, 36), h(24, 4, 23), h(26, 3, 11)          # the soul's own greens
IRON = [h(42, 1, l) for l in (14, 24, 36, 50, 64)]; tau, sin, cos = math.tau, math.sin, math.cos; T, SHUT, N = 74, 26, 8; RAD, TALL = 52, 176

f, g = Fx(), Rig('cell'); g.joint('floor', None, (0, 0, 0))
for j in ('plate', 'hole'): g.joint(j, 'floor', (0, 0, 0))
g.joint('low', 'floor', (0, 46, 0)); g.joint('top', 'floor', (0, 150, 0))
# the lock let into the floor: a dark plate with a bright edge, wards cut in it that show how it turns, and the keyhole
f.part('plate', 'plate', priority=1).glow('plate', 250); f.disc(30, 60, DARK, 16, y=3); f.disc(0, 30, DARK, 16, y=3)
f.part('edge', 'plate', priority=2).glow('plate', 250); f.disc(60, 66, SOUL, 16, y=4)
for k in range(4):
    a = tau * k / 4; w = lambda r, t, a=a: (r * sin(a) + t * cos(a), r * cos(a) - t * sin(a)); f.mark([w(42, -7), w(42, 7), w(60, 7), w(60, -7)], MID, 5)
f.part('hole', 'plate', priority=3).glow('hole', 250); f.disc(0, 17, HOT, 10, y=7, at=(0, -8)); f.mark([(-7, 4), (7, 4), (13, 36), (-13, 36)], HOT, 7); f.disc(0, 9, CORE, 8, y=9, at=(0, -8)); f.mark([(-3, 4), (3, 4), (6, 30), (-6, 30)], CORE, 9)
# eight bars, square, iron with the soul running up one face, a spear head on each
for k in range(N):
    a = tau * (k + .5) / N; x, z = RAD * sin(a), RAD * cos(a); g.joint(f'b{k}', 'floor', (x, 0, z)); f.part('bars', f'b{k}', priority=6).glow('bars')
    f.turned((x, 0, z), [(0, 7), (8, 4.6), (60, 4.5), (118, 4.4), (TALL - 26, 4.4), (TALL - 24, 8), (TALL - 14, 7), (TALL, 0.6)], lambda b, i: ((DEEP, DARK, DARK, DARK), (MID, DEEP, DARK, DEEP), (SOUL, MID, DEEP, MID), (SOUL, SOUL, MID, SOUL))[b][(i + 1) % 4] if b < 4 else HOT if b < 6 else CORE, n=4)
# two hoops, that fall shut with the turn: iron outside, light inside
for j, u, hi in (('low', 46, 9), ('top', 140, 11)):
    f.part('hoops', j, priority=7).glow('hoops', 250); a, b, o, q = u - hi / 2, u + hi / 2, RAD + 6, RAD + 1; f.turned((0, 0, 0), [(a, o), (b, o), (b, q), (a, q), (a, o)], [MID, HOT, DEEP, DEEP], n=12, close=(False, False))
# the lock itself, on the side toward the wielder
g.joint('lock', 'low', (0, 46, -RAD - 9)); f.part('lock', 'lock', priority=8).glow('hoops', 250); f.beam((-10, 48, -RAD - 9), (10, 48, -RAD - 9), 8, 26, [DEEP], ends=MID); f.part('ward', 'lock', priority=9).glow('hoops', 250); f.beam((-3, 48, -RAD - 14), (3, 48, -RAD - 14), 3, 12, [CORE])

up = [curve((SHUT - 6 + (k * 3 % 4), .02), (SHUT + (k * 3 % 4) // 2, 1.12), (SHUT + 5, 1.), (56, 1.), (70, .35), ease='out') for k in range(N)]
seen = curve((0, 0), (3, -1)); gone = curve((60, 0), (72, 1)); hoop = lambda t: 1 if t < SHUT - 2 or t > 67 else curve((SHUT - 2, -.3), (SHUT, -1), (58, -1), (66, 0))(t)
def pose(t):
    s = curve((0, .3), (5, 1.08), (9, 1.), (60, 1.), (73, .55))(t); turn = curve((18, 0), (26, -90))(t); throb = 1 + .10 * sin(tau * t / 13) if t < SHUT else 1.25 - .25 * min(1, (t - SHUT) / 8)
    p = {'plate.scale': (s, 1, s), 'plate': (0, turn, 0), 'plate.fade': curve((0, -.4), (4, -.86), (56, -.86), (71, 0))(t), 'hole.fade': curve((0, -.5), (2, -1), (62, -1), (72, 0))(t), 'bars.fade': gone(t) if t >= SHUT - 6 else 1, 'hoops.fade': hoop(t)}
    for k in range(N): y = up[k](t); p[f'b{k}.scale'] = (min(1, .4 + y), y, min(1, .4 + y))
    drop = curve((SHUT - 2, 46), (SHUT + 2, -3), (SHUT + 5, 0))(t); sink = curve((58, 0), (70, -40))(t); p['top.move'] = (0, drop + 2 * sink, 0); p['low.move'] = (0, drop * .5 + .5 * sink, 0); p['top'] = (0, turn * .5, 0)
    j = 3 * math.exp(-(t - SHUT) / 4) * cos(t * 2.2) if t >= SHUT else 0; p['floor.move'] = (j, 0, 0); return p
g.sampled('cell', pose, T, 2, loop=False); m = f.done(g); m.save('cell.bin'); g.write('clips')
