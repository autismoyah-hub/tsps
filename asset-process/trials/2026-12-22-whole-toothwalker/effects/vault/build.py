"""THE VAULT. One picture: he stands on his two teeth over you, and the sea he has drunk for an age is forced up through the headland everywhere but under him. The ground outside a ragged
line three and a half tiles from his middle darkens with water that spreads outward; then it bursts. Made on him. Answer: get in under him (eight ticks)."""
import sys, pathlib, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *

SAFE, OUT = 472., 1190.
N = 14
rnd = random.Random(5)
EDGE = [SAFE + rnd.uniform(-12, 22) for _ in range(48)]                       # the wet line: the one edge that has to be exact, the inside stays dry
FARR = [OUT + 90 * sin(k * .52 + .7) + 60 * sin(k * 1.31) + rnd.uniform(-60, 40) for k in range(48)]


def wedge(f, k0, k1, r0, r1, col, y, seed):
    r = random.Random(seed)
    for k in range(k0, k1):
        a0, a1 = tau * k / 48, tau * (k + 1) / 48
        e0, e1 = r0(k % 48), r0((k + 1) % 48); o0, o1 = r1(k % 48), r1((k + 1) % 48)
        m0, m1 = (e0 + o0) / 2 + r.uniform(-30, 30), (e1 + o1) / 2 + r.uniform(-30, 30)
        P = lambda a, d: f.v(sin(a) * d, y, cos(a) * d)
        for i0, i1, j0, j1 in ((e0, e1, m0, m1), (m0, m1, o0, o1)):
            f.tri(P(a0, i0), P(a0, j0), P(a1, j1), col); f.tri(P(a0, i0), P(a1, j1), P(a1, i1), col)


# ---------------------------------------------------------------- the warning
f, g = new('warning', ('line', (0, 0, 0)), *[(f's{i}', (0, 0, 0)) for i in range(6)], ('cracks', (0, 0, 0)), ('foam', (0, 0, 0)), ('foam2', (0, 0, 0)))
f.part('line', 'line').glow('line', 40)
wedge(f, 0, 48, lambda k: EDGE[k], lambda k: EDGE[k] + 46 + 20 * sin(k * 2.3), WETD, 5, 2)
for i in range(6):                                                            # the water creeps out from the line in six tongues that are not the same size
    k0, k1 = i * 8, (i + 1) * 8
    f.part(f's{i}', f's{i}').glow('seep', 112)
    wedge(f, k0, k1, lambda k: EDGE[k] + 30, lambda k: FARR[k], WETD, 3, 10 + i)
f.part('cracks', 'cracks').glow('cracks')
for k in range(23):
    a = tau * k / 23 + rnd.uniform(-.1, .1); r0 = EDGE[int(k * 48 / 23) % 48] + rnd.uniform(0, 60); r1 = r0 + rnd.uniform(150, 420)
    pts = []
    for j in range(4):
        d = r0 + (r1 - r0) * j / 3; off = rnd.uniform(-40, 40) * (j in (1, 2)); pts.append((sin(a) * d + cos(a) * off, cos(a) * d - sin(a) * off))
    crack(f, pts, 16, CRACK, 7)
for name in ('foam', 'foam2'):
    f.part(name, name).glow(name)
    for k in range(56):                                                       # spittle of foam coming up through the splits
        a = rnd.uniform(0, tau); d = rnd.uniform(SAFE + 40, OUT - 80)
        drop(f, (sin(a) * d, 6, cos(a) * d), rnd.uniform(8, 17), rnd.choice((FOAM, SPRAY, SEA)), (0, rnd.uniform(4, 16), 0))
T = 252


def pose(t):
    p = {'line.fade': curve((0, 1), (30, 0), (240, -.14))(t), 'line.scale': (curve((0, .9), (30, 1.0))(t), 1, curve((0, .9), (30, 1.0))(t))}
    for i in range(6):
        t0 = 26 + (i * 5 % 6) * 14
        s = curve((0, .55), (t0, .55), (t0 + 110, 1.0), (240, 1.02))(t)
        p[f's{i}.scale'] = (s, 1, s)
    p['seep.fade'] = curve((0, .6), (40, .15), (130, -.05), (240, -.3))(t)
    p['cracks.fade'] = curve((0, 1), (60, 0), (240, 0))(t); p['cracks.scale'] = (curve((0, .6), (60, .8), (200, 1.0))(t), 1, curve((0, .6), (60, .8), (200, 1.0))(t))
    for name, t0, ph in (('foam', 100, 0), ('foam2', 160, 2.2)):
        p[name + '.fade'] = curve((0, 1), (t0, 1), (t0 + 20, 0), (240, 0))(t)
        p[name + '.move'] = (0, 26 * abs(sin(t / 11 + ph)) * curve((0, 0), (t0, 0), (240, 1.4))(t), 0)
    return p


finish(f, g, 'warning', pose, T, 4)

# ---------------------------------------------------------------- the burst: jets through the ground, unequal, the heavy ones to one side; then the rain of it
jets = []
r = random.Random(17)
for k in range(17):
    a = tau * k / 17 + r.uniform(-.17, .17); d = r.uniform(SAFE + 90, OUT - 100); side = .5 + .5 * cos(a - 2.2)
    jets.append((a, d, (150 + 430 * side) * r.uniform(.6, 1.15), 18 + 24 * side * r.uniform(.6, 1.2), k % 4))
f, g = new('impact', *[(f'j{k}', (sin(a) * d, 0, cos(a) * d)) for k, (a, d, hh, w, grp) in enumerate(jets)], ('ring', (0, 0, 0)), *[(f'r{i}', (0, 0, 0)) for i in range(4)])
for k, (a, d, hh, w, grp) in enumerate(jets):
    x, z = sin(a) * d, cos(a) * d; ox, oz = sin(a), cos(a)
    f.part(f'j{k}', f'j{k}').glow('jets', 88)
    f.tongue((x, 0, z), (x + ox * hh * .22, hh, z + oz * hh * .22), w, (SEA, SPRAY, FOAM), n=4, bend=(r.uniform(-30, 30), 0, r.uniform(-30, 30)), belly=.3)
    for m in range(5): drop(f, (x + ox * hh * .22 + r.uniform(-w, w) * 1.6, hh * r.uniform(.75, 1.15), z + oz * hh * .22 + r.uniform(-w, w) * 1.6), r.uniform(9, 17), r.choice((FOAM, FOAM, SPRAY)), (0, r.uniform(10, 36), 0))
    for m in range(2):
        aa = r.uniform(0, tau); f.tongue((x + sin(aa) * w, 0, z + cos(aa) * w), (x + sin(aa) * w * 3, hh * r.uniform(.3, .6), z + cos(aa) * w * 3), w * .6, (DEEP, SEA, SPRAY), n=3, belly=.4)
for i in range(4):
    f.part(f'r{i}', f'r{i}').glow('rain', 0)
    for m in range(34):
        a = r.uniform(0, tau); d = r.uniform(SAFE + 40, OUT)
        drop(f, (sin(a) * d, r.uniform(60, 240), cos(a) * d), r.uniform(7, 14), r.choice((FOAM, SPRAY, SPRAY, SEA)), (0, r.uniform(8, 30), 0))
f.part('ring', 'ring').glow('pools', 110)
wedge(f, 0, 48, lambda k: EDGE[k] + 10, lambda k: FARR[k] - 40, WETD, 3, 77)
T = 90


def pose(t):
    p = {'jets.fade': curve((0, 0), (30, 0), (54, 1), (90, 1))(t), 'pools.fade': curve((0, -.2), (50, 0), (88, 1))(t), 'rain.fade': curve((0, 0), (50, 0), (66, 1))(t)}
    for k, (a, d, hh, w, grp) in enumerate(jets):
        t0 = grp * 2.5
        tt = t - t0
        up = curve((0, .02), (5, 1.15), (10, .93), (18, 1.0), (30, .7), (46, .15), (80, .02))(tt) if tt > 0 else .02
        wide = curve((0, .4), (6, 1.0), (30, 1.15), (46, .7))(tt) if tt > 0 else .02
        p[f'j{k}.scale'] = (wide, max(.02, up), wide)
    for i in range(4):
        tt = max(0, t - 8 - i * 3)
        p[f'r{i}.scale'] = (1, 1, 1) if t > 8 + i * 3 else (.02, .02, .02)
        p[f'r{i}.move'] = (0, max(-240, (12 - i) * tt - .42 * tt * tt), 0)
    return p


finish(f, g, 'impact', pose, T)
