"""GORE. One picture: he swings both teeth to one side and scythes the ground before him. While he holds them back the ground there darkens and is scored, from the side they are on;
then the earth is torn out along the arc. Made ON him (it turns with him): ahead of him is toward -back. Answer: get to his side or behind."""
import sys, pathlib, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *

# the ground that is struck, tiles from his middle, from his toes (1.8) to 4.8 ahead: the tooth starts before him, a tile and a half toward the side it is cocked to (+x), and ends three and a half
# tiles out on the other. So the patch is drawn about its own middle (X half its width) and moved over by SHIFT before it is saved.
X = 320.; SHIFT = -128.; NEAR, FARZ = 232., 610.


def over(f, g):
    f.P = [(p[0] + SHIFT, p[1], p[2]) for p in f.P]
    for n, j in g.J.items():
        if n != 'floor': q = j['pivot']; j['pivot'] = (q[0] + SHIFT, q[1], q[2])
GR = 7


def strip(f, x0, x1, col, seed, y=3, over=0.):
    """one patch of the struck ground between x0 and x1, torn at its edges"""
    r = random.Random(seed); n = 6
    near = [(x0 + (x1 - x0) * i / n + r.uniform(-12, 12), -(NEAR + r.uniform(-22, 16) + 30 * ((x0 + (x1 - x0) * i / n) / X) ** 2)) for i in range(n + 1)]
    far = [(x0 + (x1 - x0) * i / n + r.uniform(-12, 12), -(FARZ + over + r.uniform(-26, 30) - 70 * ((x0 + (x1 - x0) * i / n) / X) ** 2)) for i in range(n + 1)]
    a = [f.v(x, y, z) for x, z in near]; b = [f.v(x, y, z) for x, z in far]; m = [f.v((near[i][0] + far[i][0]) / 2 + r.uniform(-18, 18), y, (near[i][1] + far[i][1]) / 2 + r.uniform(-24, 24)) for i in range(n + 1)]
    for i in range(n):
        for p, q in ((a, m), (m, b)): f.tri(p[i], q[i + 1], q[i], col); f.tri(p[i], p[i + 1], q[i + 1], col)


# ---------------------------------------------------------------- the warning: it comes across from the side where the teeth are (+x), strip by strip
f, g = new('warning', *[(f's{i}', (X - (i + .5) * 2 * X / GR, 0, -(NEAR + FARZ) / 2)) for i in range(GR)], ('scores', (X, 0, -430)), ('bits', (0, 0, -430)))
rnd = random.Random(21)
for i in range(GR):
    f.part(f's{i}', f's{i}').glow(f's{i}', 130)
    x0, x1 = X - (i + 1) * 2 * X / GR, X - i * 2 * X / GR
    cx = (x0 + x1) / 2
    blot(f, (cx + rnd.uniform(-16, 16), -(NEAR + FARZ) / 2 - 70 * (1 - (cx / X) ** 2) + 40 + rnd.uniform(-40, 40)), rnd.uniform(105, 140), SMUDGE, 40 + i, y=3 + (i % 3), n=13, rough=.34)
    blot(f, (cx + rnd.uniform(-30, 30), -rnd.uniform(NEAR + 70, FARZ - 70)), rnd.uniform(60, 90), SMUDGE, 60 + i, y=4 + (i % 2), n=11, rough=.45)
f.part('scores', 'scores').glow('scores')
for k, z in enumerate((330, 500, 610)):                                # three furrows, no two alike
    x = X * rnd.uniform(.82, .98); pts = []
    for j in range(5):
        t_ = j / 4; xx = x - (2 * X * rnd.uniform(.7, .96)) * t_; pts.append((xx, -(z + 46 * sin(math.pi * t_) - 60 * (xx / X) ** 2 + rnd.uniform(-34, 34))))
    crack(f, pts, 9 + 4 * (k % 2), CRACK, 8)
f.part('bits', 'bits').glow('bits')
for k in range(34):
    x = rnd.uniform(-X * .95, X * .95); z = -rnd.uniform(NEAR + 30, FARZ - 30)
    drop(f, (x, 7, z), rnd.uniform(7, 15), rnd.choice((SOIL2, STONE, STONE2)))
T = 188


def pose(t):
    p = {}
    for i in range(GR):
        t0 = 8 + i * 13
        k_ = curve((0, .05), (t0, .05), (t0 + 34, 1.0), (180, 1.0))(t)
        p[f's{i}.scale'] = (k_, 1, k_); p[f's{i}.fade'] = curve((0, 0), (t0, 0), (t0 + 30, -.15), (150, -.3), (180, -.4))(t)
        if t < t0: p[f's{i}.fade'] = .12
    p['scores.scale'] = (curve((0, .04), (40, .2), (120, .9), (160, 1.0))(t), 1, 1); p['scores.fade'] = curve((0, 1), (36, 0), (180, 0))(t)
    hop = max(0, sin(t / 9)) * curve((0, 0), (90, 0), (140, 1), (180, 1))(t)
    p['bits.move'] = (0, 16 * hop, 0); p['bits.fade'] = curve((0, 1), (60, 0), (180, 0))(t)
    return p


over(f, g)
finish(f, g, 'warning', pose, T, 3)

# ---------------------------------------------------------------- the scythe: earth torn out along the arc, from +x to -x in ten cycles, all thrown the way the teeth go
N = 9
f, g = new('impact', *[(f'e{i}', (X - (i + .5) * 2 * X / N, -10, -440)) for i in range(N)], *[(f'd{i}', (X - (i + .5) * 2 * X / N, 30, -440)) for i in range(N)], ('gash', (X, 0, -440)))
rnd = random.Random(33)
for i in range(N):
    x = X - (i + .5) * 2 * X / N; z = -(NEAR + FARZ) / 2 - 90 * (1 - (x / X) ** 2) + 40
    f.part(f'e{i}', f'e{i}').glow('earth', 0)
    big = 1 + .6 * sin(math.pi * (i + 1) / (N + 1))
    for k in range(11):                                                 # torn earth, leaning the way it was thrown
        xx = x + rnd.uniform(-60, 60); zz = z + rnd.uniform(-140, 140)
        drop(f, (xx, 2, zz), rnd.uniform(11, 26) * big, rnd.choice((SOIL, SOIL, SOIL2, SOIL2, STONE2, STONE)), (-rnd.uniform(20, 70) * big, rnd.uniform(20, 100) * big, rnd.uniform(-24, 24)))
    f.part(f'd{i}', f'd{i}').glow('clods', 0)
    for k in range(9):
        drop(f, (x + rnd.uniform(-60, 60), rnd.uniform(20, 100), z + rnd.uniform(-130, 130)), rnd.uniform(6, 15), rnd.choice((SOIL, SOIL2, SOIL2, STONE, IVORY2)), (-rnd.uniform(6, 22), rnd.uniform(0, 12), rnd.uniform(-6, 6)))
f.part('gash', 'gash').glow('gash', 60)
for k, z in enumerate((360, 470, 590)):
    pts = [(X * (.95 - .475 * j), -(z + 50 * sin(math.pi * j / 4) - 60 * (.95 - .475 * j) ** 2)) for j in range(5)]
    crack(f, pts, 30 - 4 * k, CRACK, 4)
T = 78


def pose(t):
    p = {'gash.scale': (curve((0, .06), (12, 1.0))(t), 1, 1), 'gash.fade': curve((0, 0), (52, 0), (76, 1))(t), 'earth.fade': curve((0, 0), (30, 0), (48, 1))(t), 'clods.fade': curve((0, 0), (36, 0), (52, 1))(t)}
    for i in range(N):
        d = 2 + i * 1.6; tt = max(0, t - d)
        up = curve((0, .02), (4, 1.2), (8, .95), (16, .9), (30, .3), (60, .1))(tt) if t >= d else .02
        p[f'e{i}.scale'] = (curve((0, .3), (5, 1.0), (30, 1.3))(tt), max(.02, up), curve((0, .3), (5, 1.0))(tt)) if t >= d else (.02, .02, .02)
        p[f'd{i}.move'] = (-(7 + i % 3 * 2) * tt, max(-30, (9 + i % 4 * 2.5) * tt - .45 * tt * tt), ((i % 3) - 1) * 1.6 * tt) if t >= d else (0, 0, 0)
        if t < d: p[f'd{i}.scale'] = (.02, .02, .02)
        else: p[f'd{i}.scale'] = (1, 1, 1)
    return p


over(f, g)
finish(f, g, 'impact', pose, T)
