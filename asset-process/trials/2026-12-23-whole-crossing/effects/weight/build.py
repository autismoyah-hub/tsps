"""THE WHOLE WEIGHT. He stands the road on end; under so much stone the river comes up through the meadow, one torn puddle on every tile that will be struck and on no other; he falls and it is thrown up.
Answer: get back out of the wet ground (seven ticks). On him, seven to eleven tiles across; his middle is the middle of a tile."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
REACH = 5.2
TILES = [(i, j) for i in range(-6, 7) for j in range(-6, 7) if math.hypot(i, j) <= REACH]          # under him too: when he rears the ground there is seen
MUD, MUD2, WET, WET2 = h(8, 3, 17), h(8, 3, 15), h(37, 2, 28), h(37, 2, 30)
if __name__ == '__main__':
    print(len(TILES), 'tiles'); rnd = random.Random(77)
    f, g = new('warning', *[(f'b{i}', (0, 0, 0)) for i in range(5)])
    # a frame base holds 255 groups, so a tile has no joint of its own: two sheets a tile in five families that come up each in its own time
    fam = {i: min(4, max(0, int((math.hypot(*TILES[i]) + rnd.uniform(-1.1, 1.1)) / 1.15))) for i in range(len(TILES))}; inn = set(TILES); cor = {}
    def corner(i, j):          # the corners are shared, so the wet ground is ONE sheet with a torn edge that keeps to the tiles
        if (i, j) not in cor: out = sum((i - a, j - b) not in inn for a in (0, 1) for b in (0, 1)); q = rnd.uniform(-9, 9) if not out else rnd.uniform(-15, 3); d = math.hypot(i - .5, j - .5); cor[i, j] = ((i - .5) * 128 + (q if not out else q * (i - .5) / d) , (j - .5) * 128 + (rnd.uniform(-9, 9) if not out else q * (j - .5) / d))
        return cor[i, j]
    for i, (x, z) in enumerate(TILES):
        c = [corner(x + a, z + b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]; mx, mz = x * 128 + rnd.uniform(-26, 26), z * 128 + rnd.uniform(-26, 26); side = [(x, z - 1) in inn, (x + 1, z) in inn, (x, z + 1) in inn, (x - 1, z) in inn]
        pts = []
        for k in range(4):
            (a, b), (e, h_) = c[k], c[(k + 1) % 4]; u = rnd.uniform(.35, .65); q = 0 if side[k] else rnd.uniform(4, 20); px, pz = a + (e - a) * u, b + (h_ - b) * u; L = math.hypot(px - x * 128, pz - z * 128); pts += [(a, b, side[k] and side[k - 1]), (px - (px - x * 128) / L * q, pz - (pz - z * 128) / L * q, side[k])]
        for name, y, cols, k_ in (('a', 3, (MUD, MUD, MUD2), 1.), ('c', 7, (WET, WET, WET, WET, WET2), 1.)):
            f.part('pool', 'floor').glow(f'{name}{fam[i]}', 250); m = f.v(mx, y, mz); o = [f.v(mx + (a - mx) * k_, y, mz + (b - mz) * k_) for a, b, _ in pts]
            for q in range(8): up(f, m, o[q], o[(q + 1) % 8], cols[(q // 2 + i * 7) % len(cols)])
        for k in range(8):          # a thread of light where the wet ends
            if not (pts[k][2] or pts[(k + 1) % 8][2]) or (k % 2 == 0 and not side[k // 2]) or (k % 2 and not side[k // 2]):
                (a, b, _), (e, h_, _) = pts[k], pts[(k + 1) % 8]; w = rnd.uniform(.80, .9); f.part('pool', 'floor').glow(f'c{fam[i]}', 250); q = [f.v(a, 10, b), f.v(e, 10, h_), f.v(mx + (e - mx) * w, 10, mz + (h_ - mz) * w), f.v(mx + (a - mx) * w, 10, mz + (b - mz) * w)]; col = WATERL if rnd.random() < .7 else WATER; up(f, q[0], q[1], q[2], col); up(f, q[0], q[2], q[3], col)
    B = []
    for i in range(5):          # it boils up in a few places, not everywhere at once
        f.part('boil', f'b{i}').glow(f'b{i}', 20); B.append(128 + 14 * i)
        for x, z in rnd.sample(TILES, 9): X, Z = x * 128 + rnd.uniform(-34, 34), z * 128 + rnd.uniform(-34, 34); f.tongue((X, 0, Z), (X + rnd.uniform(-9, 9), rnd.uniform(26, 58), Z + rnd.uniform(-9, 9)), rnd.uniform(7, 13), [WATER, WATERL, FOAM], n=4, belly=.3)

    def pose(t):
        p = {}
        for k in range(5): p[f'a{k}.fade'] = curve((0, 0), (4 * k, 0), (4 * k + 9, -1), (213, -1), (222, 0))(t); q = 32 + 11 * k; p[f'c{k}.fade'] = curve((0, 0), (q, 0), (q + 6, -.75), (q + 34, -.8), (q + 40, -1), (213, -1), (222, 0))(t)
        for i, a in enumerate(B): u = max(0, min(1, (t - a) / 14)); s = u * (1 + .25 * sin((t - a) * .5)); p[f'b{i}.scale'] = (1, max(.02, s), 1); p[f'b{i}.fade'] = .9 if u == 0 else curve((210, 0), (222, .8))(t); p[f'b{i}.move'] = (0, -8 if u == 0 else 0, 0)
        return p
    finish(f, g, 'warning', pose, 222, 3)
    rnd = random.Random(9); GR = 9
    ring = sorted(range(len(TILES)), key=lambda i: math.hypot(*TILES[i]) + rnd.uniform(-.7, .7)); part = {i: k * GR // len(ring) for k, i in enumerate(ring)}
    f, g = new('impact', *[(f'w{i}', (0, 0, 0)) for i in range(GR)], *[(f'd{i}', (0, 0, 0)) for i in range(GR)], ('mud', (0, 0, 0)))
    f.part('mud', 'mud').glow('mud', 40); inn = set(TILES)
    for x, z in TILES:          # the churned ground, one sheet; what was wet is thrown up from it
        o = []
        for k in range(8): a = tau * k / 8 + tau / 8; e = 64 / max(abs(sin(a)), abs(cos(a))) + (0 if (x + round(sin(a)), z + round(cos(a))) in inn else rnd.uniform(-20, 6)); o.append(f.v(x * 128 + sin(a) * e, 3, z * 128 + cos(a) * e))
        m = f.v(x * 128 + rnd.uniform(-20, 20), 3, z * 128 + rnd.uniform(-20, 20)); c = rnd.choice((MUD, MUD, MUD2)); [up(f, m, o[k], o[(k + 1) % 8], c) for k in range(8)]
    V = []; spots = []
    while len(spots) < 58:          # more where his hands and chest come down, before him, than behind
        a = rnd.uniform(0, tau); r = 128 * REACH * rnd.random() ** .5; x, z = sin(a) * r, cos(a) * r - 60
        if max(abs(x), abs(z)) > 300 and (z < 120 or rnd.random() < .5) and all(math.hypot(x - p, z - q) > 54 for p, q in spots): spots.append((x, z))
    spots.sort(key=lambda q: math.hypot(*q) + rnd.uniform(-70, 70))
    for k in range(GR):
        f.part('wave', f'w{k}').glow(f'w{k}', 16); V.append((rnd.uniform(5, 9.5), rnd.uniform(.6, 1.6))); S_ = spots[k * len(spots) // GR:(k + 1) * len(spots) // GR]
        for x, z in S_:
            r = math.hypot(x, z); big = rnd.random() < .34; hh = rnd.uniform(150, 270) if big else rnd.uniform(46, 120); w = rnd.uniform(40, 62) if big else rnd.uniform(18, 34); f.tongue((x, 0, z), (x + x / r * hh * .5 + rnd.uniform(-20, 20), hh, z + z / r * hh * .5 + rnd.uniform(-20, 20)), w, rnd.choice(([SOIL, SOIL2, SOIL2], [SOIL, WATERD, WATER], [SOIL, SOIL2, WATERD], [WATERD, WATER, WATERL])), n=5, belly=.4)
            if big: f.tongue((x + 20, 0, z - 14), (x + x / r * hh * .8 + rnd.uniform(-40, 40), hh * .6, z + z / r * hh * .8 + rnd.uniform(-40, 40)), w * .6, [SOIL, SOIL2, WATER], n=4, belly=.4)
        f.part('drops', f'd{k}').glow(f'd{k}')
        for x, z in S_:
            for q in range(4): drop(f, (x + rnd.uniform(-70, 70), 20, z + rnd.uniform(-70, 70)), rnd.uniform(5, 15), rnd.choice((SOIL, SOIL2, WATER, WATERL, FOAM, STONE2)), (rnd.uniform(-6, 6), rnd.uniform(0, 14), rnd.uniform(-6, 6)))

    def pose(t):
        p = {'mud.fade': curve((0, 0), (36, 0), (60, 1))(t)}
        for k in range(GR):
            a = 1.6 * k; u = t - a; y = curve((0, .3), (4, 1.12), (9, .95), (16, .7), (26, .15), (30, .02))(u) if u > 0 else .02; p[f'w{k}.scale'] = (1, y, 1); p[f'w{k}.fade'] = curve((0, 0), (14, 0), (27, 1))(u) if u > 0 else .85
            v, w = V[k]; p[f'd{k}.move'] = (0, max(-16, v * u - .4 * u * u) if u > 0 else -4, 0); s = 1 + .010 * w * max(0, u); p[f'd{k}.scale'] = (s, 1, s); p[f'd{k}.fade'] = curve((0, 0), (22, 0), (34, 1))(u) if u > 0 else .85
        return p
    finish(f, g, 'impact', pose, 60, 2)
