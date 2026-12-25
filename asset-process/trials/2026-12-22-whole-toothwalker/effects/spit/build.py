"""BRINE. One picture: he has drunk the sea and spits a mouthful of it, one torn gob with its own tail; it bursts on you to one side. Answer: protect from missiles."""
import sys, pathlib, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *

# ---------------------------------------------------------------- the gob: small, one skin torn into ragged ends; two of them that take turns, so it boils as it flies
f, g = new('projectile', ('a', (0, 0, 0)), ('b', (0, 0, 0)))
for name, seed in (('a', 8), ('b', 27)):
    rnd = random.Random(seed); n = 7
    f.part(name, name).glow(name, 70)
    ROWS = [(-21, 10), (-11, 22), (3, 25), (18, 17), (28, 10)]
    R = [[f.v(sin(tau * (k + i * .37) / n) * r * rnd.uniform(.55, 1.45), cos(tau * (k + i * .37) / n) * r * rnd.uniform(.55, 1.45), z + rnd.uniform(-9, 9)) for k in range(n)] for i, (z, r) in enumerate(ROWS)]
    nose = f.v(rnd.uniform(-6, 6), rnd.uniform(-6, 6), -38)
    for k in range(n): f.tri(R[0][(k + 1) % n], R[0][k], nose, rnd.choice((FOAM, SPRAY)))
    for i in range(len(R) - 1):
        for k in range(n):
            j = (k + 1) % n
            f.tri(R[i][k], R[i][j], R[i + 1][j], rnd.choice((SPRAY, SEA, SEA, FOAM) if i < 2 else (SEA, DEEP, SEA)))
            f.tri(R[i + 1][j], R[i + 1][k], R[i][k], rnd.choice((SPRAY, SEA, DEEP)))
    for k in range(n):
        j = (k + 1) % n; z = 34 + rnd.uniform(12, 92) * (1 if k % 2 else .45)
        tipv = f.v(sin(tau * (k + .5) / n) * rnd.uniform(4, 30), cos(tau * (k + .5) / n) * rnd.uniform(4, 30), z)
        f.tri(R[-1][k], R[-1][j], tipv, rnd.choice((SEA, SPRAY, DEEP)))
T = 24


def pose(t):
    first = (t // 6) % 2 == 0
    u = tau * t / T
    return {'a.fade': 0 if first else 1, 'b.fade': 1 if first else 0, 'a': (0, 0, 40 * sin(u)), 'b': (0, 0, -40 * sin(u) + 50), 'a.scale': (1, 1, 1 + .2 * sin(2 * u)) if first else (.02, .02, .02),
            'b.scale': (.02, .02, .02) if first else (1, 1, 1 - .2 * sin(2 * u))}


finish(f, g, 'projectile', pose, T, 3, loop=True)

# ---------------------------------------------------------------- the burst: one mass thrown on past you (toward +back), that opens to one side and falls as rags
GR = 6
f, g = new('impact', ('crown', (0, 0, 0)), ('lip', (0, 0, 0)), *[(f'd{i}', (0, 90, 0)) for i in range(GR)], ('wet', (0, 0, 0)))
rnd = random.Random(19); n = 16
f.part('crown', 'crown').glow('crown', 48)
base = [f.v(sin(tau * k / n) * rnd.uniform(36, 56), 40 + rnd.uniform(-20, 20), cos(tau * k / n) * rnd.uniform(36, 56)) for k in range(n)]
hts = []
mid = []
for k in range(n):
    side = .5 + .5 * cos(tau * k / n - .6)                               # high on the far side, a low ragged lip on the near one
    hh = 60 + 230 * side * rnd.uniform(.45, 1.25); hts.append(hh)
    rr = 62 + 50 * side
    mid.append(f.v(sin(tau * k / n) * rr * rnd.uniform(.8, 1.15), 40 + hh * .55, cos(tau * k / n) * rr * rnd.uniform(.8, 1.15) + 34 * side))
for k in range(n):
    j = (k + 1) % n; c_ = SEA if k % 3 else DEEP; f.quad(base[k], base[j], mid[j], mid[k], c_); f.quad(mid[k], mid[j], base[j], base[k], c_)
for k in range(n):
    j = (k + 1) % n; side = .5 + .5 * cos(tau * k / n - .6)
    x, y, z = f.P[mid[k]]; tipv = f.v(x * 1.35 + rnd.uniform(-16, 16), y + hts[k] * rnd.uniform(.25, .7), z * 1.35 + 30 * side)
    f.tri(mid[k], mid[j], tipv, SPRAY if k % 2 else FOAM); f.tri(mid[j], mid[k], tipv, SPRAY if k % 2 else FOAM)
for i in range(GR):
    f.part(f'd{i}', f'd{i}').glow('drops', 0)
    for k in range(7):
        a = tau * (i + rnd.random()) / GR; r = rnd.uniform(40, 90)
        drop(f, (sin(a) * r, 80 + rnd.uniform(-30, 70), cos(a) * r), rnd.uniform(6, 12), rnd.choice((FOAM, FOAM, SPRAY, SEA)), (sin(a) * 8, rnd.uniform(2, 14), cos(a) * 8))
f.part('wet', 'wet').glow('wet', 130)
blot(f, (8, 34), 112, WETD, 5, y=3, rough=.5)
T = 54


def pose(t):
    s = curve((0, .5), (5, 1.05), (10, 1.0), (22, 1.2), (40, 1.55))(t)
    y = curve((0, .5), (6, 1.15), (11, 1.0), (24, .72), (38, .15), (54, .05))(t)
    p = {'crown.scale': (s, y, s), 'crown': (curve((0, 0), (30, -14))(t), curve((0, 0), (30, 9))(t), 0), 'crown.fade': curve((0, 0), (18, 0), (40, 1), (54, 1))(t), 'wet.fade': curve((0, 0), (30, 0), (52, 1))(t),
         'wet.scale': (curve((0, .3), (8, 1), (54, 1.1))(t), 1, curve((0, .3), (8, 1), (54, 1.1))(t)), 'drops.fade': curve((0, 0), (34, 0), (50, 1))(t)}
    for i in range(GR):
        a = tau * (i + .5) / GR; sp = 3.6 + (i % 3) * 1.2; up = 7.5 + (i * 7 % 5); tt = t
        x, z = sin(a) * sp * tt, cos(a) * sp * tt + 1.6 * tt
        y_ = max(-70, up * tt - .34 * tt * tt)
        p[f'd{i}.move'] = (x, y_, z)
    return p


finish(f, g, 'impact', pose, T)
