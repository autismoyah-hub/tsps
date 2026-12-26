"""The wind, seen: `blow` long pale streaks of dust and grass that race east over five tiles; `stir` the same, low and thin, before it comes; `snuff` what is left of a flame when it is blown out: smoke torn off to the east. East is +x; an effect on the ground is never turned."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.fxstock import ball
from osrskit.rig import Rig
from osrskit.colour import hsl as h
DUST, PALE, STRAW, SMOKE = h(8, 1, 70), h(9, 1, 84), h(9, 3, 58), h(6, 0, 62)
def save(f, g, name, pose, T, hold): g.sampled(name, pose, T, hold, loop=False); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name); print(name, len(m.F), 'faces')
def streaks(name, n, T, high, long, far, thick, alpha, seed):
    R = random.Random(seed); f, g = Fx(), Rig(name); g.joint('floor', None, (0, 0, 0)); S = []
    for i in range(n):
        b = (i + .5) / n * 384 - 192 + R.uniform(-20, 20); u = R.uniform(*high); l = long * R.uniform(.6, 1.15); j = f's{i}'; g.joint(j, 'floor', (-300, u, b)); f.part('s', j, priority=8).glow(f'g{i % 3}', alpha)
        c = STRAW if i % 5 == 2 else PALE if i % 2 else DUST; w = thick * R.uniform(.7, 1.3); sag = R.uniform(-10, 14)
        for up in (0, 1):          # a thin blade standing and one lying: seen from the side and from above
            a = [f.v(*p, new=True) for p in ((-300 - l / 2, u, b), (-300 - l * .1, u + (w if up else 0) + sag * .4, b + (0 if up else w)), (-300 + l / 2, u + sag, b), (-300 - l * .1, u - (w if up else 0) + sag * .4, b - (0 if up else w)))]
            f.quad(*a, c); f.quad(*a[::-1], c)
        S.append((j, R.uniform(0, T * .3), R.uniform(.9, 1.15)))
    def pose(t):
        o = {}
        for j, s, v in S: k = max(0, min(1, (t - s) / (T * .68))); o[j + '.move'] = (far * v * k, 0, 0)
        for q in range(3): o[f'g{q}.fade'] = int(250 * min(1, max(0, 1 - t / (T * .16)) + max(0, (t - T * .72) / (T * .27))) * 1) if False else int(max(alpha, 250 - 250 * min(1, t / (T * .15))) if t < T * .3 else min(250, alpha + 250 * max(0, (t - T * .7) / (T * .28)))) - alpha
        return o
    save(f, g, name, pose, T, 2)
streaks('blow', 16, 44, (14, 170), 300, 660, 5, 120, 2)
streaks('stir', 7, 80, (5, 34), 130, 560, 3, 130, 5)
f, g = Fx(), Rig('snuff'); g.joint('floor', None, (0, 0, 0)); R = random.Random(4); B = []
for i in range(5): at = (R.uniform(-5, 5), 118 + R.uniform(-5, 5), R.uniform(-5, 5)); j = f'p{i}'; g.joint(j, 'floor', at); f.part('p', j, priority=10).glow(f'k{i}', 60); ball(f, at, R.uniform(6, 10), SMOKE, n=6, rows=3); B.append((j, i, R.uniform(.8, 1.3), R.uniform(-18, 18)))
def pose(t):
    o = {}
    for j, i, v, s in B: k = max(0, t - i * 3) / 60; o[j + '.move'] = (190 * v * k ** .8, 26 * k, s * k); q = 1 + 1.3 * k; o[j + '.scale'] = (q, q, q); o[f'k{i}.fade'] = int(190 * min(1, max(0, k * 1.3 - .2)))
    return o
save(f, g, 'snuff', pose, 60, 3)
