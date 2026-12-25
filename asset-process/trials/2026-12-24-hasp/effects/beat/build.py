"""BEAT: what leans on the doors beats on them three times, and the roof gives: grit runs down first, then the shadows of the stones, then the stones. Three tiles by three."""
import sys; sys.path.insert(0, '..')
from lib import *
r = random.Random(6); SPOT = [(r.uniform(-44, 44) + 118 * i, r.uniform(-44, 44) + 118 * j, r.uniform(34, 62)) for i in (-1, 0, 1) for j in (-1, 0, 1)]
f, g = new('warning', *[(f'd{k}', (x, 0, z)) for k, (x, z, _) in enumerate(SPOT)], *[(f'g{k}', (0, 0, 0)) for k in range(6)])
for k, (x, z, w) in enumerate(SPOT): f.part('shade', f'd{k}'); soft(f, 'shade', w * 1.35, DARK, y=3, n=12, alphas=(110, 116, 126, 150, 206), at=(x, z))
fall = [(r.uniform(-170, 170), r.uniform(-170, 170), k % 6, r.uniform(4, 9)) for k in range(54)]
for i, (x, z, k, w) in enumerate(fall): f.part(f'g{k}', f'g{k}').glow('grit', 0); chip(f, (x, 300 + 90 * ((i * 7) % 5), z), (w, w * 1.3, w), GRIT[i % 3], i)
f.glow()
def pose(t):
    p = {'shade.fade': curve((0, .8), (12, .4), (96, .15), (180, -.3))(t)}
    for k, (x, z, w) in enumerate(SPOT): s = curve((0, .3), (24, .62), (120, .85), (180, 1.08))(t); p[f'd{k}.scale'] = (s, 1, s)
    for k in range(6): u = ((t + k * 9) % 54) / 54; p[f'g{k}.move'] = (0, -760 * u * u, 0)
    return p
finish(f, g, 'warning', pose, 180, 3)
f, g = new('impact', *[(f'r{k}', (x, w * .5, z)) for k, (x, z, w) in enumerate(SPOT)])
for k, (x, z, w) in enumerate(SPOT): f.part(f'r{k}', f'r{k}').glow('stones'); chip(f, (x, w * .5, z), (w * 1.5, w * 1.15, w * 1.35), GRIT[k % 3], k + 3, n=7)
f.glow(); C = [puff(f, g, f'p{k}', (x, 14, z), 46, DUST, n=4, alpha=170, seed=k) for k, (x, z, w) in enumerate(SPOT)]; B = [burst(f, g, 13, (0, 12, 0), 40, (10, 24), (1.5, 6.), (4., 10.)), burst(f, g, 9, (70, 12, 40), 41, (9, 20), (1., 5.), (4., 9.))]
def pose(t):
    p = {'stones.fade': curve((62, 0), (82, 1))(t)}
    for k in range(9): t0 = k % 3 * 2; u = max(0, 1 - t / (6 + t0)); p[f'r{k}.move'] = (0, 900 * u * (2 - u) if u else 9 * abs(math.sin((t - 6) * .3)) * math.exp(-(t - 6) / 7), 0); p[f'r{k}'] = (40 * min(1, t / 20), 0, 25 * min(1, t / 14) * (-1) ** k)
    [p.update(q(t, 6 + k % 3 * 2, 38)) for k, q in enumerate(C)]; [p.update(b(t, 6)) for b in B]; return p
finish(f, g, 'impact', pose, 88, 2)
