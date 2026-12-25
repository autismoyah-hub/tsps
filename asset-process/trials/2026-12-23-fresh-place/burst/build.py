"""The clay coming off the bell: plates of the coat break away where the blow lands, fall to the floor, lie and go; a breath of clay dust with them.
One stuff, fired loam. Drawn for a graphic on the tile SOUTH-WEST of the mould's middle: the blow is at x +64, back -16 (the mould's front face)."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.fxstock import *
from osrskit.rig import Rig
from osrskit.colour import hsl as h
CLAY, CLAY2, DUST = h(5, 2, 46), h(5, 2, 32), h(6, 1, 62)
T = 46

def make(name, Y, seed, spread):
    rnd = random.Random(seed); f, g = Fx(), Rig(name); g.joint('floor', None, (0, 0, 0)); bits = []
    for k in range(19):
        big = k < 6; size = rnd.uniform(40, 56) if big else rnd.uniform(15, 26)
        x = 64 + rnd.uniform(-spread, spread); y = Y + rnd.uniform(-20, 20); back = -16 + rnd.uniform(-6, 8) + abs(x - 64) * .45
        n = f'c{k}'; g.joint(n, 'floor', (x, y, back)); f.part(n, n).glow('soon' if k % 2 else 'late')
        chip(f, (x, y, back), (size, size * .28, size * .9), CLAY if k % 3 else CLAY2, seed=k + seed)
        v = ((x - 64) * .055 + rnd.uniform(-1, 1), rnd.uniform(.5, 3.4), -rnd.uniform(1.2, 3.6))
        bits.append((n, v, [rnd.uniform(-14, 14) for _ in range(3)], y, size * .2))
    f.glow()
    dust = puff(f, g, 'dust', (64, Y, -30), 36, DUST, n=7, alpha=150, seed=seed)
    def pose(t):
        p = {'soon.fade': curve((30, 0), (42, 1))(t), 'late.fade': curve((32, 0), (43, 1))(t)}
        for n, (vx, vy, vz), rot, y, low in bits:
            end = (vy + math.sqrt(vy * vy + 4 * .3 * (y - low))) / .6; q = min(t + 2, end)
            p[n + '.move'] = (vx * q, vy * q - .3 * q * q, vz * q)
            flat = min(1, q / end); p[n] = tuple(a * q * (1 - flat ** 4) for a in rot)
        p.update(dust(t, 0, 34)); return p
    g.sampled(name, pose, T, 2, loop=False); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name); print(name, len(m.F))

make('crown', 182, 3, 40); make('waist', 108, 7, 66); make('lip', 56, 12, 80)
