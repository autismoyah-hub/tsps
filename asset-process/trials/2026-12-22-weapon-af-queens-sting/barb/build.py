"""What the special leaves behind: her barb, stuck in the target from the wielder's side, with a small sac of its own that keeps pumping. A splash of venom at the
stab, and as he tears free the sac is left behind: three pumps, a drop from each, then it goes dark and falls. Cycle 0 is the stab (cycle 32 of clips/special). Amber and near-black only, as the weapon."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
CORE, HOT, AMB, MID, DEEP, DARK, BAND = h(9, 5, 92), h(8, 7, 72), h(6, 7, 58), h(6, 6, 42), h(5, 6, 30), h(2, 4, 16), h(3, 3, 9)
tau, sin, cos = math.tau, math.sin, math.cos; T = 70; Z = -24

f, g = Fx(), Rig('barb'); g.joint('floor', None, (0, 0, 0))
g.joint('burst', 'floor', (0, 108, Z + 6)); g.joint('sting', 'floor', (0, 108, Z + 14)); g.joint('sac', 'sting', (0, 110, Z))
for i in range(3): g.joint(f'd{i}', 'floor', (0, 100, Z))
# the splash: eight points of venom flung out square to the blow
f.part('burst', 'burst', priority=9).glow('burst', 250)
for k in range(8):
    a = tau * k / 8 + .2; r = 52 if k % 2 == 0 else 33; d = (r * sin(a), r * cos(a))
    f.tongue((d[0] * .18, 108 + d[1] * .18, Z - 4), (d[0], 108 + d[1], Z - 8), 8 if k % 2 == 0 else 6, [HOT, AMB, MID], n=4)
f.blob((0, 108, Z - 8), 15, [HOT, CORE, CORE], n=6)
# the barb: her sac stands out behind, the needle goes down into them
f.part('needle', 'sting', priority=8).glow('barb', 250)
f.tongue((0, 112, Z - 2), (0, 90, Z + 46), 7, [DARK, DEEP, MID], n=5, belly=.15)
f.tongue((0, 101, Z + 18), (0, 122, Z + 6), 4, [MID, AMB, HOT], n=3, belly=.2)
f.part('sac', 'sac', priority=10).glow('barb', 250)
f.turned((0, 0, Z - 4), [(106, 4), (112, 13), (118, 16), (125, 17), (131, 15), (138, 11), (146, 2)], lambda b, i: (BAND if b in (2, 4) else HOT if (i in (3, 4, 5)) else MID if i == 0 else AMB), n=8)
# drops and the puddle they make
for i in range(3): f.part(f'drop{i}', f'd{i}', priority=8).glow(f'drop{i}', 250); f.blob((0, 100, Z - 6), 8, [MID, AMB, HOT], n=5, squash=1.5, top=17)
PUMP = (24, 36, 48)
def pose(t):
    p = {}
    # the splash: half its size at once, full by 6, gone by 18
    s = curve((0, .55), (4, 1.), (8, 1.08), (14, 1.2))(t); p['burst.scale'] = (s, s, 1); p['burst.fade'] = 0 if t > 13 else -1
    p['barb.fade'] = 0 if t < 16 else curve((16, -1), (58, -1), (69, 0))(t)          # it shows as his own is torn away: what stays
    j = 6 * math.exp(-max(0, t - 16) / 5) * cos((t - 16) * 1.7) if t >= 16 else 0; p['sting.move'] = (0, j * .4, j); p['sting'] = (curve((0, -26), (58, -26), (69, -60), ease='in')(t), 0, 0); 
    if t > 56: p['sting.move'] = (0, curve((56, 0), (69, -55), ease='in')(t), 0)
    q = 1.
    for c in PUMP:
        d = t - c
        if 0 <= d < 10: q = curve((0, 1.), (3, 1.42), (7, .84), (10, 1.))(d)
    p['sac.scale'] = (q, 2 - q if q < 1 else 1 + (q - 1) * .55, q)
    for i, c in enumerate(PUMP):
        d = t - c - 3; y = -.24 * max(0, d) ** 2 * .9
        p[f'd{i}.move'] = (8 * (i - 1), max(-94, y), -2 * min(10, max(0, d))); p[f'drop{i}.fade'] = -1 if 0 <= d < 22 else 0
    return p
g.sampled('barb', pose, T, 2, loop=False); m = f.done(g); m.save('barb.bin'); g.write('clips')
