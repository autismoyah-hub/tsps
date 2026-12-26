"""Five lamps set afloat for the dead, drifted together: no two alike. They ride; burn low when he stands up (`low`); when he is dead they go out over the water (`away`)."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
R = random.Random(8); WAX, DISH, DISHD = h(8, 2, 66), h(5, 3, 26), h(5, 3, 15); FLAME = [h(4, 7, 46), h(6, 7, 60), h(8, 7, 88)]
f, g = Fx(), Rig('lamps'); G = 3; g.joint('all', None, (0, 4, 0))
for i in range(G): g.joint(f'r{i}', 'all', (0, 4, 0)); g.joint(f'r{i}f', f'r{i}', (0, 30, 0))
for i, (x, y, r) in enumerate(((-24, 6, 34), (42, 26, 25), (18, -44, 28), (-62, 60, 26), (96, -14, 22))):
    s = R.uniform(0, 6); ring = lambda u, q, n=6: [(x + q * math.sin(math.tau * k / n + s), u, y + q * math.cos(math.tau * k / n + s)) for k in range(n)]; t = f'r{i % G}'
    f.part('dish', t); f.glow('wood', 0); f.solid([ring(3, r * .55), ring(13, r), ring(9, r * .8)], [DISHD, DISH], bottom=False, top=DISHD); f.solid([ring(8, r * .36, 5), ring(8 + r * (.5 + .5 * (i % 3)), r * .30, 5)], [WAX], bottom=False, top=WAX)
    u = 8 + r * (.5 + .5 * (i % 3)); f.part('flame', t + 'f'); f.glow('fire', 0); i == 4 or f.tongue((x, u, y), (x, u + r * .85, y), r * .30, FLAME, n=4, belly=.3)
bob = lambda t, i: (0, 2 * math.sin(math.tau * (t / 128 + i / G)), 0); fl = lambda t, i: 1 + .16 * math.sin(math.tau * (t * 4 / 128 + i * .31)) + .1 * math.sin(math.tau * (t * 7 / 128 + i * .47))
def pose(t, k=1., mv=None):
    q = {}
    for i in range(G): q[f'r{i}.move'] = tuple(a + b for a, b in zip(bob(t, i), mv(i) if mv else (0, 0, 0))); q[f'r{i}f.scale'] = (1, max(.05, k * fl(t, i)), 1)
    return q
g.sampled('idle', pose, 128, 4); lo = curve((0, 1), (10, .45), (24, .1)); g.clip('low', 200, {t: pose(t, lo(t)) for t in range(0, 28, 2)}, False, [2] * 13 + [174], 'hold', loop_frames=1)
go = curve((0, 0), (60, .02), (520, 1)); fa = curve((330, 0), (520, .996))
g.clip('away', 600, {t: {**pose(t, 1, lambda i: (go(t) * (-60 + 90 * i), 0, go(t) * (420 + 70 * i))), 'wood.fade': fa(t), 'fire.fade': fa(t)} for t in range(0, 525, 5)}, False, [5] * 104 + [80], 'hold', loop_frames=1)
if __name__ == '__main__': m = f.done(g); m.save('model.bin'); g.write('clips')
