"""The splash of Coronation, made again. Molten gold lands at a slant and is thrown up in ONE wave: it stands half round you as high as your head, its lip torn into the points of a crown;
the lip curls over and lets go, the wave goes dark from the foot as it cools and falls in, and a breath of smoke and a few sparks are what is left. One mass with a worked skin that changes
its form three times, and small torn things only where it breaks."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
WHITE, HOT, GOLD, AMBER, DEEP, DARK, SLAG = h(9, 6, 100), h(8, 7, 86), h(7, 7, 68), h(6, 7, 54), h(5, 7, 40), h(4, 6, 26), h(4, 3, 14)
SMOKE, SMOKEL = h(5, 2, 22), h(5, 2, 34); sin, cos, tau, rad = math.sin, math.cos, math.tau, math.radians
THROWN, SPAN = 236, 236          # degrees: 180 is toward the camera, 270 to the left; how far round the wave stands
COLS, ROWS, CUTS = 22, 7, (0, 5, 9, 14, 18, 21)          # the wave: columns along it, rows up it, the stretches that fall apart later
rnd = random.Random(23)


def impact():
    f, g = Fx(), Rig('impact'); g.joint('floor', None, (0, 0, 0)); part = lambda j: next(k for k in range(len(CUTS) - 1) if j <= CUTS[k + 1])
    ang = [THROWN - SPAN / 2 + SPAN * j / (COLS - 1) + rnd.uniform(-3.5, 3.5) for j in range(COLS)]; crest = [math.exp(-((j / (COLS - 1) - .52) / .36) ** 2) for j in range(COLS)]
    lip = [rnd.uniform(.62, .8) if j % 3 == 1 else rnd.uniform(.9, 1.22) for j in range(COLS)]; high = [(26 + 142 * c) * t for c, t in zip(crest, lip)]; mid = [(26 + 142 * c) * .62 for c in crest]
    for k in range(len(CUTS) - 1):
        a = rad(sum(ang[CUTS[k]:CUTS[k + 1] + 1]) / (CUTS[k + 1] - CUTS[k] + 1)); y = 64 * max(crest[CUTS[k]:CUTS[k + 1] + 1]) + 12; g.joint(f'w{k}', 'floor', (34 * sin(a), 0, 34 * cos(a))); g.joint(f'l{k}', f'w{k}', (48 * sin(a), y, 48 * cos(a)))
    P = []
    for i in range(ROWS):
        v = i / (ROWS - 1); row = []
        for j in range(COLS): r = 31 + 9 * v + 34 * v ** 2.4 * (.4 + crest[j]) + rnd.uniform(-4.5, 4.5) * (0 < i); u = (mid[j] * v / .62 if v <= .62 else mid[j] + (high[j] - mid[j]) * (v - .62) / .38) + (rnd.uniform(-5, 5) if 0 < i < ROWS - 1 else 0); a = rad(ang[j] + (rnd.uniform(-3, 3) if 0 < i else 0)); row.append((r * sin(a), max(0, u), r * cos(a), a))
        P.append(row)
    # two skins, 6 to 13 apart; every stretch its own, the lower rows on its foot, the upper ones on its lip
    paint = lambda i, j, inside: [[DEEP, AMBER, DEEP], [AMBER, DEEP, AMBER], [AMBER, GOLD, AMBER], [GOLD, AMBER, GOLD], [GOLD, HOT, GOLD], [HOT, HOT, GOLD]][i][(j * 2 + i) % 3] if not inside else [DARK, DEEP, AMBER, AMBER, GOLD, HOT][i]
    for k in range(len(CUTS) - 1):
        J = range(CUTS[k], CUTS[k + 1] + 1); f.part('wave', f'w{k}').glow(f'w{k}'); f.apart = True; S = []
        for side in (1, -1):
            G = []
            for i in range(ROWS): t = (13, 12, 10, 8, 7, 5, 3)[i] / 2; f.part('wave', f'l{k}' if i >= 4 else f'w{k}'); G.append([f.v(P[i][j][0] + side * t * sin(P[i][j][3]), P[i][j][1], P[i][j][2] + side * t * cos(P[i][j][3])) for j in J])
            S.append(G)
        f.apart = False; O, I = S; n = len(O[0])
        for i in range(ROWS - 1):
            for j in range(n - 1): q = j + CUTS[k]; f.quad(O[i][j], O[i + 1][j], O[i + 1][j + 1], O[i][j + 1], paint(i, q, 0), (i + j) % 2); f.quad(I[i][j], I[i][j + 1], I[i + 1][j + 1], I[i + 1][j], paint(i, q, 1), (i + j) % 2)
        for j in range(n - 1): f.quad(O[-1][j], I[-1][j], I[-1][j + 1], O[-1][j + 1], WHITE)
        for j, w in ((0, 1), (n - 1, 0)):
            for i in range(ROWS - 1): q = (O[i][j], I[i][j], I[i + 1][j], O[i + 1][j]); f.quad(*(q if w else q[::-1]), AMBER)
    # what tears off the lip: drops with a tail, and grains
    FLY = []
    for k in range(9):
        j = rnd.choice(range(3, COLS - 3)); a = rad(ang[j] + rnd.uniform(-6, 6)); d, u = 78 * (.6 + .4 * crest[j]), high[j] * .97; g.joint(f'd{k}', 'floor', (d * sin(a), u, d * cos(a))); f.part('drops', f'd{k}').glow(f'd{k}')
        r = rnd.uniform(3.5, 9); f.tongue((d * sin(a), u - r, d * cos(a)), (d * sin(a) - r * .8 * sin(a), u + 2.4 * r, d * cos(a) - r * .8 * cos(a)), r, rnd.choice(([AMBER, GOLD, HOT], [DEEP, AMBER, GOLD])), n=4, belly=.25)
        for _ in range(rnd.choice((2, 3, 5))): x, y, z = d * sin(a) + rnd.uniform(-15, 15), u + rnd.uniform(-6, 22), d * cos(a) + rnd.uniform(-15, 15); s = rnd.uniform(1.8, 3.4); f.tongue((x, y - s, z), (x + rnd.uniform(-3, 3), y + s * 1.6, z), s, [rnd.choice((HOT, GOLD, WHITE))] * 3, n=3)
        FLY.append((a, u, rnd.uniform(9, 15), rnd.uniform(1.4, 4.2), rnd.uniform(.7, 2.3), rnd.uniform(-7, 7), rnd.uniform(34, 50)))
    # the breath of smoke that is left
    for k, (x, y, z, r) in enumerate(((-34, 26, -18, 19), (-12, 40, -34, 24), (14, 20, -26, 15), (-44, 52, -8, 14))): g.joint(f's{k}', 'floor', (x, y, z)); f.part('smoke', f's{k}').glow(f's{k}', 250); f.blob((x, y, z), r, [SMOKE, SMOKE, SMOKEL], n=6, squash=.85)
    T = 58

    def pose(t):
        p = {}; up = curve((0, .24), (5, .8), (9, 1.05), (12, 1))(t)
        for k in range(len(CUTS) - 1):
            a = rad(sum(ang[CUTS[k]:CUTS[k + 1] + 1]) / (CUTS[k + 1] - CUTS[k] + 1)); e = 16 + (3, 0, 2, 5, 1)[k]; fall = curve((e, 0), (e + 13, 1), ease='in')(t); o = curve((0, -9), (9, 0), (e, 3), (e + 14, 15))(t); y = max(.05, up * (1 - .93 * fall))
            p[f'w{k}.scale'] = (1 + .12 * fall, y, 1 + .12 * fall); p[f'w{k}.move'] = (o * sin(a), 0, o * cos(a)); c = 46 * curve((7, 0), (e + 9, 1), ease='in')(t); p[f'l{k}'] = (-c * cos(a), 0, c * sin(a)); p[f'w{k}.fade'] = curve((e + 9 + k % 3 * 2, 0), (e + 17 + k % 2 * 4, 1))(t)
        for k, (a, u, e, vu, vo, turn, gone) in enumerate(FLY):
            z = max(0, t - e); land = (vu + math.sqrt(vu * vu + max(0, u - 3))) / .5; y = max(vu * z - .25 * z * z, 3 - u); z2 = min(z, land); s = .04 if t < e - 1 else 1; p[f'd{k}.move'] = (vo * z2 * sin(a), y, vo * z2 * cos(a)); p[f'd{k}'] = (0, turn * z2, 0)
            p[f'd{k}.scale'] = (s * (1.5 if z >= land else 1), s * (.35 if z >= land else 1), s * (1.5 if z >= land else 1)); p[f'd{k}.fade'] = curve((gone - 6, 0), (gone + 4, 1))(t)
        for k in range(4): b = 17 + 4 * k; w = curve((b, .35), (b + 12, 1), (56, 1.5), ease='out')(t); p[f's{k}.scale'] = (w, w, w); p[f's{k}.move'] = ((-1) ** k * .15 * max(0, t - b), .75 * max(0, t - b), 0); p[f's{k}.fade'] = curve((b, 0), (b + 6, -.5), (b + 14, -.42), (min(57, b + 28), 0))(t)
        return p
    g.sampled('impact', pose, T, 2, loop=False); m = f.done(g); m.save('impact.bin'); g.write('clips/impact')


if __name__ == '__main__': impact()
