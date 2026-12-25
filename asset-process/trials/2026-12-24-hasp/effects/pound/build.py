"""POUND: his back against the doors, both fists up; the stones begin to dance on the floor as far as the blow will reach."""
import sys; sys.path.insert(0, '..')
from lib import *
R0 = 3.4 * 128
f, g = new('warning', ('dark', (0, 0, 0))); r = random.Random(8); S = []; f.part('dark', 'dark'); soft(f, 'dark', R0 + 46, DARK, y=3, n=24, alphas=(196, 190, 184, 178, 172, 176, 232))
for k in range(74):
    a = tau * k / 74 * 5.03 + r.uniform(-.1, .1); d = R0 - abs(r.gauss(0, 60)) if k % 3 else r.uniform(200, R0 - 30); w = r.uniform(9, 26); j = f's{k % 16}'; p = (sin(a) * d, w * .3, cos(a) * d)
    if k < 16: g.joint(j, 'floor', (0, 0, 0)); S.append((j, r.uniform(9, 15), r.uniform(0, 15), r.uniform(.6, 1.3)))
    f.part(j, j).glow('stones', 250); chip(f, p, (w, w * .7, w), GRIT[k % 3], k)
f.glow()
def pose(t):
    p = {'stones.fade': -curve((0, 0), (12, 1), (210, 1))(t), 'dark.fade': curve((0, .3), (30, 0), (210, -.18))(t), 'dark.scale': (curve((0, .5), (30, 1.))(t), 1, curve((0, .5), (30, 1.))(t))}; hi = curve((0, 2), (90, 9), (210, 34))(t)
    for j, T, ph, q in S: u = ((t + ph) % T) / T; p[j + '.move'] = (0, hi * q * 4 * u * (1 - u), 0)
    return p
finish(f, g, 'warning', pose, 210, 3)
f, g = new('impact'); C = [puff(f, g, f'd{i}', (sin(tau * i / 9) * R0 * .82, 16, cos(tau * i / 9) * R0 * .82), 70, DUST, n=4, alpha=178, seed=i) for i in range(9)]; B = [burst(f, g, 14, (0, 8, 0), 30, (14, 32), (.4, 2.4), (6., 12.), spread=R0 * .9), burst(f, g, 12, (0, 8, 0), 31, (14, 34), (.4, 2.), (7., 13.), spread=R0 * .6)]
def pose(t):
    p = {'stones.fade': curve((56, 0), (74, 1))(t)}; [p.update(q(t, i % 3, 42)) for i, q in enumerate(C)]; [p.update(b(t, 0)) for b in B]; return p
finish(f, g, 'impact', pose, 78, 2)
