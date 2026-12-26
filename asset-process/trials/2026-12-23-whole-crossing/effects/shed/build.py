"""THE ROAD COMES LOOSE. He shakes the old slabs off his back and they come down round you. Where one will land its shadow lies, one to a tile and nearly the tile's size from the first tick; it darkens in jerks
while grit patters down on it. Answer: stand on a tile without one (five ticks). The nine tiles are the same whichever way he looks (knight's moves about you), so nothing need be turned."""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
TILES = [(0, 0), (2, 1), (-1, 2), (-2, -1), (1, -2), (3, -1), (1, 3), (-3, 1), (-1, -3)]
rnd = random.Random(31); RIM, RIM2 = h(7, 2, 46), h(7, 2, 41)
f, g = new('warning', *[(f's{i}', (x * 128, 0, z * 128)) for i, (x, z) in enumerate(TILES)], *[(f'k{i}', (x * 128, 0, z * 128)) for i, (x, z) in enumerate(TILES)], *[(f'g{i}', (0, 0, 0)) for i in range(6)])
for i, (x, z) in enumerate(TILES):
    f.part('shade', f's{i}').glow('shade', 40); patch(f, x * 128, z * 128, 1.12, [SHADE2, SHADE2, SHADE], rnd, n=11, y=5, lip=[RIM, RIM, RIM2], thin=.82)          # a rim of dust blown out from under it: dark alone was lost from the play camera, on grass and on mud
    f.part('core', f'k{i}').glow('core', 20); patch(f, x * 128 + 4, z * 128 - 3, .66, [SHADE, SHADE, h(8, 2, 5)], rnd, n=8, y=9)
V = []
for i in range(6):
    f.part('grit', f'g{i}').glow(f'g{i}', 0); V.append(26 + 18 * i)
    for x, z in rnd.sample(TILES, 5): drop(f, (x * 128 + rnd.uniform(-44, 44), 6, z * 128 + rnd.uniform(-44, 44)), rnd.uniform(5, 10), rnd.choice((STONE, STONE2, SOIL3)), (rnd.uniform(-4, 4), rnd.uniform(0, 7), 0))
lag = [rnd.uniform(0, 14) for _ in TILES]


def pose(t):
    p = {'shade.fade': curve((0, .7), (8, .1), (30, .1), (36, 0), (150, 0))(t), 'core.fade': curve((0, 1), (40, 1), (52, .5), (84, .35), (92, 0), (150, 0))(t)}
    for i in range(len(TILES)):
        u = max(0, t - lag[i]); s = curve((0, .4), (8, .92), (30, .94), (40, .98), (70, .98), (80, 1.03), (150, 1.04))(u); k = curve((0, .4), (45, .4), (56, .8), (84, .85), (94, 1.1), (118, 1.14), (128, 1.35), (150, 1.4))(u); p[f's{i}.scale'] = (s, 1, s); p[f'k{i}.scale'] = (k, 1, k)
    for i, a in enumerate(V):          # small stones fall first, hop once and lie
        u = t - a; y = 420 - 3.2 * (max(0, u) + 4) ** 1.7 if u < 13 else 22 * abs(sin((u - 13) * .3)) * max(0, 1 - (u - 13) / 14)
        p[f'g{i}.move'] = (0, max(0, y), 0); p[f'g{i}.fade'] = 1 if u < 0 or t > 147 else 0
        if u < 0: p[f'g{i}.scale'] = (.02, .02, .02)
    return p


finish(f, g, 'warning', pose, 150, 3)
rnd = random.Random(5)
f, g = new('impact', *[(f's{i}', (x * 128, 10, z * 128)) for i, (x, z) in enumerate(TILES)], *[(f'u{i}', (x * 128, 0, z * 128)) for i, (x, z) in enumerate(TILES)], *[(f'd{i}', (0, 0, 0)) for i in range(6)])
tilt = []
for i, (x, z) in enumerate(TILES):
    f.part('stone', f's{i}').glow('stone'); w, d, hh = rnd.uniform(38, 54), rnd.uniform(28, 42), rnd.uniform(16, 24); X, Z = x * 128 + rnd.uniform(-8, 8), z * 128 + rnd.uniform(-8, 8); a = rnd.uniform(0, tau); c = rnd.choice((STONE, STONE3, h(7, 1, 47)))
    o = [(sin(a + tau * (k + rnd.uniform(-.12, .12)) / 6) * w * rnd.uniform(.85, 1.1), cos(a + tau * (k + rnd.uniform(-.12, .12)) / 6) * d * rnd.uniform(.85, 1.1)) for k in range(6)]
    B, M, T_ = ([f.v(X + p * q, y, Z + r * q) for p, r in o] for y, q in ((0, .96), (hh - 3, 1.), (hh, .9)))
    for k in range(6): j = (k + 1) % 6; f.quad(B[k], B[j], M[j], M[k], h(6, 2, 24)); f.quad(M[k], M[j], T_[j], T_[k], c)
    m = f.v(X, hh, Z); [up(f, m, T_[k], T_[(k + 1) % 6], c) for k in range(6)]; tilt.append((rnd.uniform(-22, 22), rnd.uniform(-20, 20), rnd.uniform(-22, 22), rnd.uniform(0, 5)))
    f.part('dust', f'u{i}').glow('dust', 50); [puff(f, (x * 128 + sin(b) * 44, rnd.uniform(8, 24), z * 128 + cos(b) * 44), rnd.uniform(13, 25), rnd.choice((DUST2, SOIL3)), rnd) for b in [tau * (q + rnd.random()) / 4 for q in range(4)]]
VV = []
for i in range(6):
    f.part('bits', f'd{i}').glow('bits'); VV.append((rnd.uniform(-2.5, 2.5), rnd.uniform(6, 10), rnd.uniform(-2.5, 2.5)))
    for x, z in rnd.sample(TILES, 6): drop(f, (x * 128 + rnd.uniform(-40, 40), 10, z * 128 + rnd.uniform(-40, 40)), rnd.uniform(5, 12), rnd.choice((STONE, STONE2, SOIL2, SOIL2)), (rnd.uniform(-6, 6), rnd.uniform(0, 9), 0))


def pose(t):
    p = {'stone.fade': curve((0, 0), (44, 0), (60, 1))(t), 'dust.fade': curve((0, 0), (14, 0), (42, 1))(t), 'bits.fade': curve((0, 0), (30, 0), (46, 1))(t)}
    for i, (a, b, c, l) in enumerate(tilt):
        u = t - l; y = max(0, -150 * min(0, u) / 5) if u < 0 else 26 * abs(sin(u * .24)) * max(0, 1 - u / 22); k = min(1, max(0, u / 13)); q = 1.8 * (1 - k)
        p[f's{i}.move'] = (0, y, 0); p[f's{i}'] = (a * (q + .35), b * k, c * (q + .35)); s = curve((0, .5), (6, 1.), (20, 1.35), (44, 1.7))(max(0, u)); p[f'u{i}.scale'] = (s, s * .9, s) if u > 0 else (.02, .02, .02)
    for i, v in enumerate(VV): p[f'd{i}.move'] = (v[0] * t, max(-8, v[1] * t - .42 * t * t), v[2] * t)
    return p


finish(f, g, 'impact', pose, 60, 2)
