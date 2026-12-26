"""The Toothwalker's headland. python osrs.py run build.py  writes pieces/ (three blowholes, two states) and ensemble.json; the rest is the game's own ground, rocks, grass and trees."""
import shutil, math, random, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from osrskit.lair import Lair
from osrskit.effects import curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
from world import *
import land

shutil.rmtree('pieces', ignore_errors=True)
L = Lair(27, land.ground, light=(30, 40)); R = random.Random(11); T = 128
ROCK, ROCK2, ROCK3, WET, DEEP = h(5, 1, 30), h(5, 1, 22), h(6, 1, 38), h(33, 2, 16), h(36, 3, 5)
FOAM, SPRAY, SEA = h(32, 2, 104), h(33, 3, 84), h(34, 4, 56)
Y = UP


def rim(p, g, cx, cz, seed):
    """A blowhole: broken wet rock round a dark throat, about a tile and a half across. Nothing of it is taller than a boot."""
    rr = random.Random(seed); n = 11
    ang = [math.tau * (i + rr.uniform(-.35, .35)) / n for i in range(n)]
    out = [rr.uniform(78, 150) for _ in range(n)]; inn = [rr.uniform(40, 66) for _ in range(n)]; up = [rr.uniform(10, 34) for _ in range(n)]
    one = rr.uniform(0, math.tau)
    p.part('rock', 'still')
    o = [p.v(cx + math.cos(a) * r, Y + 2, cz + math.sin(a) * r) for a, r in zip(ang, out)]
    m = [p.v(cx + math.cos(a + .1) * (r + 20), Y + u, cz + math.sin(a + .1) * (r + 20)) for a, r, u in zip(ang, inn, up)]
    i_ = [p.v(cx + math.cos(a) * r, Y + 8, cz + math.sin(a) * r) for a, r in zip(ang, inn)]
    for k in range(n):
        j = (k + 1) % n
        p.quad(o[k], m[k], m[j], o[j], rr.choice((ROCK, ROCK, ROCK3))); p.quad(m[k], i_[k], i_[j], m[j], rr.choice((ROCK2, WET)))
    mid = p.v(cx, Y + 6, cz)
    for k in range(n): p.tri(i_[k], mid, i_[(k + 1) % n], DEEP)
    for k in range(5):                                                                   # a few standing lumps on one side, where the rock broke
        a = one + rr.uniform(-.9, .9); r = rr.uniform(82, 140); w_ = rr.uniform(20, 38); hh = rr.uniform(22, 66) if k < 3 else rr.uniform(10, 20)
        x_, z_ = cx + math.cos(a) * r, cz + math.sin(a) * r
        base = [p.v(x_ + math.cos(t) * w_ * rr.uniform(.8, 1.2), Y + 2, z_ + math.sin(t) * w_ * rr.uniform(.8, 1.2)) for t in (0, 1.3, 2.5, 3.8, 5.0)]
        top = p.v(x_ + rr.uniform(-12, 12), Y + hh, z_ + rr.uniform(-12, 12))
        for m_ in range(5): p.tri(base[m_], top, base[(m_ + 1) % 5], rr.choice((ROCK, ROCK2, ROCK3)))


def blowhole(name, cx, cz, seed):
    g = Rig(name); p = L.flow()
    g.joint('still', None, (cx, Y, cz))
    g.joint('ring', None, (cx, Y + 10, cz)); g.joint('jet', None, (cx, Y + 8, cz)); g.joint('head', None, (cx, Y + 8, cz)); g.joint('drops', None, (cx, Y + 8, cz)); g.joint('drops2', None, (cx, Y + 8, cz))
    rim(p, g, cx, cz, seed)
    rr = random.Random(seed + 5)
    # the slow swell that shows in the throat
    p.part('swell', 'ring'); p.disc(10, 34, h(34, 3, 30), n=8, y=Y + 9, at=(cx + 6, cz - 4), wobble=lambda k: .6 + .8 * rr.random())
    # the jet: unequal tongues, one tall, standing hidden in the throat until the clip lifts them
    p.part('jet', 'jet'); p.glow('jet', 250)
    for k, (a, r, hh, c) in enumerate(((0, 0, 520, SPRAY), (.9, 20, 360, FOAM), (2.6, 24, 300, SEA), (4.1, 18, 420, FOAM), (5.3, 26, 230, SPRAY))):
        base = (cx + math.cos(a) * r, Y + 6, cz + math.sin(a) * r); top = (cx + math.cos(a) * r * 2.2, Y + hh, cz + math.sin(a) * r * 2.2)
        p.tongue(base, top, 40 - 3 * k, c, n=4, bend=(rr.uniform(-20, 20), 0, rr.uniform(-20, 20)), belly=.55)
    p.part('head', 'head'); p.glow('head', 250)
    for k in range(9):
        a = math.tau * k / 9 + rr.random(); r = rr.uniform(20, 90)
        p.blob((cx + math.cos(a) * r, Y + 470 + rr.uniform(-90, 60), cz + math.sin(a) * r), rr.uniform(10, 26), rr.choice((FOAM, SPRAY)), n=4, squash=.7)
    for part_, num, lo, hi in (('drops', 12, 90, 190), ('drops2', 9, 40, 130)):
        p.part(part_, part_); p.glow(part_, 250)
        for k in range(num):
            a = math.tau * k / num + rr.random(); r = rr.uniform(lo, hi)
            p.blob((cx + math.cos(a) * r, Y + rr.uniform(14, 60), cz + math.sin(a) * r), rr.uniform(6, 13), rr.choice((FOAM, SPRAY, SEA)), n=4)
    p.glow(None)

    def calm(t):
        s = .85 + .2 * math.sin(math.tau * t / 120)
        return {'ring.scale': (s, 1, s), 'jet.scale': (.02, .02, .02), 'head.scale': (.02, .02, .02), 'drops.scale': (.02, .02, .02), 'drops2.scale': (.02, .02, .02)}

    def burst(t, height=1., late=0):
        t = t - late
        up = curve((0, .02), (8, .02), (14, 1.15), (22, .92), (34, 1.05), (52, .8), (70, .35), (86, .02), (200, .02))(max(0, t))
        fade = curve((0, 0), (46, 0), (86, 1), (200, 1))(max(0, t))
        d = curve((0, .02), (18, .02), (40, 1.0), (60, 1.35), (80, 1.5), (200, 1.5))(max(0, t))
        fall = curve((0, 0), (40, 0), (66, -30), (80, -60), (200, -60))(max(0, t))
        pose = {'ring.scale': (1.4 if 0 < t < 90 else 1, 1, 1.4 if 0 < t < 90 else 1), 'jet.scale': (.5 + .5 * min(1, up), max(.02, up * height), .5 + .5 * min(1, up)), 'jet.fade': -1 if 8 <= t < 46 else -1 + fade,
                'head.scale': (up, max(.02, up * height), up), 'head.fade': -1 if 14 <= t < 46 else -1 + fade,
                'drops.scale': (d, max(.02, d), d), 'drops.move': (0, 160 * math.sin(math.pi * min(1, max(0, t - 18) / 60)) + fall * 0, 0), 'drops.fade': -1 if 20 <= t < 62 else 0,
                'drops2.scale': (d * 1.2, max(.02, d), d * 1.2), 'drops2.move': (0, 90 * math.sin(math.pi * min(1, max(0, t - 26) / 56)), 0), 'drops2.fade': -1 if 28 <= t < 70 else 0}
        for k in ('jet', 'head'):
            if t < 8 or t >= 88: pose[k + '.fade'] = 0; pose[k + '.scale'] = (.02, .02, .02)
        for k, a_, b_ in (('drops', 18, 80), ('drops2', 26, 84)):
            if t < a_ or t >= b_: pose[k + '.scale'] = (.02, .02, .02); pose[k + '.fade'] = 0
        return pose

    # (Fx.done sets the fades up by glow name)
    g.sampled('calm', calm, 120, 6)
    g.sampled('spout', lambda t: burst(t, 1., seed % 3 * 4), 120, 3, loop=False, loop_frames=1)
    # his death: the sea throws everything it has, twice, and then lies still
    g.sampled('last', lambda t: burst(t, 1.25, seed % 3 * 6) if t < 110 else burst(t - 110, .7, seed % 3 * 4), 240, 4, loop=False, loop_frames=1)
    L.put(p, name, 'Blowhole', most=2, rig=g, idle='calm', random_start=False, states={'spout': 'spout', 'last': 'last'}, ambient=40, contrast=30, solid=True)


for i, (a, b) in enumerate(HOLES):
    blowhole(f'hole{i}', a * T, b * T, 3 + i)

# ---------------------------------------------------------------- the game's own things
def tile_of(a, b): return [int(math.floor(a + 13.5)), int(math.floor(b + 13.5))]


taken = set()


def place(use, a, b, rot=0, w=1, hh=1, out=None):
    x, y = tile_of(a, b)
    hh = max(hh, w if w > 1 else 1)
    cells = {(x + i, y + j) for i in range(w) for j in range(hh)}
    if cells & taken: return False
    taken.update(cells); more.append({'use': use, 'at': [x, y], 'rot': rot}); return True


more = []
for a, b in HOLES:
    x, y = tile_of(a, b); taken.update((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
# rocks in three heaps where the lip has broken, and not round it
for use, a, b, r, w in ((10790, -8.6, 2.6, 1, 2), (5842, -9.3, 4.6, 0, 2), (3636, -7.4, 2.0, 2, 1), (10792, -8.0, 6.2, 1, 1), (3753, -6.2, 6.6, 0, 1),
                        (10791, 7.4, -5.2, 3, 2), (3636, 8.6, -3.4, 0, 1), (10792, 6.4, -6.8, 2, 1), (3753, -1.2, 8.8, 1, 1), (10790, 0.0, 8.6, 2, 2),
                        (10792, -3.4, -12.2, 2, 1), (3636, 3.2, -15.4, 0, 1), (10792, 9.1, 1.6, 1, 1)):
    place(use, a, b, r, w, w)
# rocks at the foot of the cliffs and standing off in the sea, in clusters of unequal size
for use, a, b, r in ((5842, -11.8, -2.4, 0), (10791, -12.6, -0.4, 2), (10790, -10.9, -4.6, 1), (5842, -11.4, 9.2, 1), (10791, -9.0, 11.6, 3), (10790, 12.0, 8.6, 3), (10791, 13.4, 6.8, 0),
                     (5842, 7.4, 11.8, 2), (10790, -15.0, 6.0, 1), (10791, 11.6, -10.4, 2), (10790, 13.6, -12.0, 0), (5842, -13.0, -12.0, 1), (10790, 17.0, 2.0, 2), (10791, -21.0, 2.0, 0)):
    place(use, a, b, r, 2, 2)
# on the stack and the coast behind: stone, scrub and a few trees bent off the sea
for use, a, b, r, w in ((10790, -16.6, 9.6, 1, 2), (3636, -14.6, 10.8, 0, 1), (10791, 17.2, -6.0, 2, 2), (1365, -15.0, -20.0, 0, 1), (51762, -9.0, -22.0, 0, 2), (51762, -12.5, -19.5, 1, 2),
                        (51764, 9.5, -20.5, 0, 2), (51762, 13.0, -23.0, 2, 2), (51764, -5.5, -25.0, 1, 2), (51819, -6.0, -20.0, 0, 1), (51819, 6.2, -21.0, 1, 1), (10790, 6.5, -23.0, 0, 2),
                        (5842, -18.0, -22.0, 1, 2), (10790, 18.0, -18.0, 3, 2), (51762, 3.6, -23.5, 0, 2), (51764, -20.0, -25.0, 0, 2), (51762, 21.0, -21.0, 1, 2)):
    place(use, a, b, r, w, w)
# grass in thick drifts at a few places and thin elsewhere; none where he has lain
for cx_, cz_, rad, num in ((-6.5, -2.0, 2.8, 26), (5.6, 5.6, 2.4, 20), (3.4, -7.0, 2.6, 18), (-3.0, -15.0, 2.0, 10), (-12.0, -22.0, 6.0, 40), (11.0, -24.0, 6.0, 34), (-16.0, 9.6, 2.0, 6), (-1.0, 8.0, 1.6, 8)):
    got = 0
    for k in range(num * 3):
        a, b = R.gauss(cx_, rad / 2), R.gauss(cz_, rad / 2)
        if (not on_top(a, b) and not other_land(a, b)) or math.hypot(a + 1.5, b - 3.5) < 3.4: continue
        got += bool(place(51816 if R.random() < .85 else 51819, a, b, R.randrange(4)))
        if got >= num: break
for k in range(60):
    a, b = R.uniform(-9, 9), R.uniform(-9, 9.5)
    if on_top(a, b) and math.hypot(a + 1.5, b - 3.5) > 3.4: place(816, a, b, R.randrange(4))
WHEN = {'vault': [[0, 'pieces/hole*', 'spout'], [120, 'pieces/hole*', None]], 'death': [[60, 'pieces/hole*', 'last'], [300, 'pieces/hole*', None]]}
L.save('The Toothwalker headland', more=more, when=WHEN, floor_tiles=9.5, look_at=[13.5, 13.5], actors=[{'use': '../boss', 'at': [12, 12], 'angle': 0}], players=[{'at': [13, 5], 'angle': 1024}])
