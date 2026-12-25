"""STAKE. One picture: he drives one tooth into the ground where he stands, and it comes up under you. The ground sickens in a ragged patch, three tiles a side, and then
his ivory bursts through it, all leaning one way. Answer: step off the patch (five ticks)."""
import sys, pathlib, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *

HALF = 196


def ragged(f, grow, col, seed, y, n=26, rough=.13):
    """a patch that fills the three tiles a side: square at heart, torn at every edge"""
    r = random.Random(seed); A = [tau * (k + r.uniform(-.3, .3)) / n for k in range(n)]
    pts = []
    for a in A:
        d = HALF * grow / max(abs(sin(a)), abs(cos(a))) ** .82 * (1 + r.uniform(-rough, rough * .5))
        pts.append((sin(a) * d, cos(a) * d))
    mid = f.v(0, y, 0); o = [f.v(x, y, z) for x, z in pts]
    for k in range(n): f.tri(mid, o[k], o[(k + 1) % n], col)


# ---------------------------------------------------------------- the warning: ONE tile goes bad. A small dirty swelling that splits and heaves; it changes, it does not merely grow
rnd = random.Random(6)
f, g = new('warning', ('a', (0, 0, 0)), ('b', (0, 0, 0)), ('c', (0, 0, 0)), *[(f'h{i}', (0, 0, 0)) for i in range(4)])
# three states of the same patch of ground, one after the other: a stain, a split stain, a broken one
for name, seed, rad, col in (('a', 2, 60, SMUDGE), ('b', 5, 72, SMUDGE), ('c', 9, 80, CRACK)):
    f.part(name, name).glow(name, 40)
    blot(f, (rnd.uniform(-8, 8), rnd.uniform(-8, 8)), rad, col, seed, y=3, n=13, rough=.3)
    nk = {'a': 2, 'b': 4, 'c': 6}[name]
    for k in range(nk):
        a = tau * k / nk + rnd.uniform(-.5, .5); pts = [(rnd.uniform(-10, 10), rnd.uniform(-10, 10))]
        for q in range(3):
            a += rnd.uniform(-.6, .6); step = rnd.uniform(16, 34 if name != 'c' else 40); pts.append((pts[-1][0] + sin(a) * step, pts[-1][1] + cos(a) * step))
        crack(f, pts, 9 if name == 'c' else 6, CRACK, 7)
    for k in range(9):                                                   # pale chips thrown round its edge: a dark mark alone was lost on brown earth
        a = tau * k / 9 + rnd.uniform(-.3, .3); r_ = rad * rnd.uniform(.8, 1.08)
        drop(f, (sin(a) * r_, 6, cos(a) * r_), rnd.uniform(6, 10), STONE if k % 3 else IVORY2)
    if name == 'c':                                                      # and at the last, the point of the tooth showing through
        drop(f, (4, 6, -2), 15, IVORY, (8, 34, -4))
for i in range(4):
    f.part(f'h{i}', f'h{i}').glow(f'h{i}')
    a0 = tau * i / 4 + rnd.uniform(-.6, .6); r0 = rnd.uniform(8, 44)
    for k in range(4):
        drop(f, (sin(a0) * r0 + rnd.uniform(-16, 16), 6, cos(a0) * r0 + rnd.uniform(-16, 16)), rnd.uniform(7, 17), rnd.choice((SOIL, SOIL2, STONE2)), (rnd.uniform(-6, 6), rnd.uniform(-2, 12), rnd.uniform(-6, 6)))
T = 159


def pose(t):
    p = {}
    p['a.fade'] = 0 if t < 56 else 1
    p['b.fade'] = 0 if 56 <= t < 108 else 1
    p['c.fade'] = 0 if t >= 108 else 1
    for name, t0, t1 in (('a', 0, 56), ('b', 56, 108), ('c', 108, 200)):
        k_ = curve((t0, .7 if t0 else .4), (t0 + 6, 1.06), (t0 + 12, .97), (t1, 1.04))(t) if t0 <= t <= t1 else .02
        p[f'{name}.scale'] = (k_, 1, k_)
    for i, t0 in enumerate((40, 76, 104, 128)):
        if t < t0: p[f'h{i}.scale'] = (.02, .02, .02); p[f'h{i}.fade'] = 1
        else: p[f'h{i}.scale'] = (1, curve((t0, .3), (t0 + 4, 1.5), (t0 + 9, .6), (150, 1.3))(t), 1); p[f'h{i}.fade'] = 0
    return p


finish(f, g, 'warning', pose, T, 3)

# ---------------------------------------------------------------- the burst: his teeth through the ground, every one leaning the same way, clods thrown that way too
GR = 5
f, g = new('impact', ('fangs', (0, -10, 0)), ('late', (60, -10, -60)), ('hole', (0, 0, 0)), ('mound', (0, 0, 0)), *[(f'd{i}', (0, 20, 0)) for i in range(GR)])
rnd = random.Random(12)


def fang(f, base, height, r, lean, bend):
    """a curved point of ivory: five sides, three joints, gone to nothing"""
    x, z = base; n = 5; R = []
    for i, (t_, rr) in enumerate(((0, 1.0), (.38, .82), (.72, .52))):
        o = (x + lean[0] * t_ ** 1.6 + bend[0] * sin(math.pi * t_), -10 + height * t_, z + lean[1] * t_ ** 1.6 + bend[1] * sin(math.pi * t_))
        R.append([f.v(o[0] + sin(tau * k / n) * r * rr, o[1], o[2] + cos(tau * k / n) * r * rr) for k in range(n)])
    tip = f.v(x + lean[0] * 1.15, -10 + height * .96, z + lean[1] * 1.15)
    for i in range(2):
        for k in range(n): j = (k + 1) % n; f.quad(R[i][k], R[i][j], R[i + 1][j], R[i + 1][k], (IVORY2, IVORY)[i] if k % 4 else IVORY2)
    for k in range(n): f.tri(R[2][k], R[2][(k + 1) % n], tip, IVORY)


f.part('fangs', 'fangs').glow('fangs')
for base, hh, r, lean in (((-20, 10), 300, 44, (110, -40)), ((70, -70), 200, 30, (90, -10)), ((-110, -50), 150, 24, (60, -55))): fang(f, base, hh, r, lean, (-26, 8))
f.part('late', 'late').glow('fangs')
for base, hh, r, lean in (((60, 100), 170, 28, (95, -5)), ((-90, 90), 110, 20, (48, -30))): fang(f, base, hh, r, lean, (-18, 0))
f.part('mound', 'mound').glow('mound')
for k in range(22):
    a = tau * k / 22 + rnd.uniform(-.2, .2); r = rnd.uniform(60, 165)
    drop(f, (sin(a) * r + 14, 4, cos(a) * r - 8), rnd.uniform(18, 36), rnd.choice((SOIL, SOIL2, SOIL, STONE2)), (sin(a) * 16, rnd.uniform(0, 24), cos(a) * 16))
f.part('hole', 'hole').glow('hole', 72); ragged(f, .86, CRACK, 31, 3, n=19, rough=.34)
for i in range(GR):
    f.part(f'd{i}', f'd{i}').glow('clods', 0)
    for k in range(8):
        a = tau * (i + rnd.random()) / GR; r = rnd.uniform(20, 90)
        drop(f, (sin(a) * r, 24 + rnd.uniform(-12, 40), cos(a) * r), rnd.uniform(6, 17), rnd.choice((SOIL, SOIL2, SOIL2, STONE, STONE2)), (sin(a) * 7, rnd.uniform(0, 10), cos(a) * 7))
T = 78


def pose(t):
    up = curve((0, .5), (4, 1.14), (8, .93), (13, 1.02), (36, 1.0), (50, .1), (78, .02))(t)
    late = curve((0, .02), (3, .02), (9, 1.2), (14, .92), (19, 1.0), (40, 1.0), (54, .08), (78, .02))(t)
    p = {'fangs.scale': (curve((0, .8), (8, 1))(t), max(.02, up), curve((0, .8), (8, 1))(t)), 'late.scale': (1, max(.02, late), 1), 'fangs.fade': curve((0, 0), (40, 0), (52, 1), (78, 1))(t),
         'mound.scale': (curve((0, .4), (5, 1.0), (20, 1.14), (78, 1.2))(t), curve((0, .5), (5, 1.2), (14, .9), (60, .5), (78, .2))(t), curve((0, .4), (5, 1.0), (20, 1.14), (78, 1.2))(t)), 'mound.fade': curve((0, 0), (58, 0), (76, 1))(t),
         'hole.fade': curve((0, 0), (52, 0), (76, 1))(t), 'clods.fade': curve((0, 0), (36, 0), (48, 1))(t)}
    for i in range(GR):
        a = tau * (i + .5) / GR; sp = 4.2 + (i * 3 % 4); up_ = 11 + (i * 5 % 6)
        p[f'd{i}.move'] = (sin(a) * sp * t + 2.0 * t, max(-30, up_ * t - .42 * t * t), cos(a) * sp * t - .6 * t)
    return p


def small(t):
    p = pose(t)
    for j_ in ('fangs', 'late', 'mound', 'hole', 'd0', 'd1', 'd2', 'd3', 'd4'):
        a_, b_, c_ = p.get(j_ + '.scale', (1, 1, 1)); p[j_ + '.scale'] = (a_ * .56, b_ * .7, c_ * .56)
        if j_ + '.move' in p: x_, y_, z_ = p[j_ + '.move']; p[j_ + '.move'] = (x_ * .6, y_ * .75, z_ * .6)
    return p


finish(f, g, 'impact', small, T)
