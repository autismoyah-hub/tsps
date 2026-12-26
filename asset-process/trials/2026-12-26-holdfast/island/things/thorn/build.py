"""A thorn that has grown up in the wind: trunk in its tile, the crown streams two tiles east (+x). After paint/wind-thorn.png. Solid: one shelters behind it."""
import math
from osrskit.mass import Mass
from osrskit.colour import hsl as h
B1, B2, B3 = h(6, 1, 34), h(6, 1, 27), h(6, 1, 42); L1, L2, L3 = h(13, 2, 42), h(12, 2, 31), h(11, 2, 23)
p = Mass(4); p.part('thorn')
def limb(P, n=5):          # P: (x, up, z, radius)
    L = []
    for i, (x, u, z, r) in enumerate(P):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; d = [b[k] - a[k] for k in range(3)]; q = math.sqrt(sum(v * v for v in d)); d = [v / q for v in d]; s = math.hypot(d[0], d[2]); side = (-d[2] / s, 0, d[0] / s) if s > .15 else (0, 0, 1); up = (side[1] * d[2] - side[2] * d[1], side[2] * d[0] - side[0] * d[2], side[0] * d[1] - side[1] * d[0])
        L.append([(x + r * (math.cos(w) * side[0] + math.sin(w) * up[0]), u + r * (math.cos(w) * side[1] + math.sin(w) * up[1]), z + r * (math.cos(w) * side[2] + math.sin(w) * up[2])) for w in (math.tau * k / n + .4 for k in range(n))])
    p.solid(L, lambda b, k: (B2, B1, B3, B1, B2)[k % 5], bottom=False)
limb([(-34, 0, 0, 21), (-32, 34, 2, 18), (-18, 66, 4, 16), (22, 88, 4, 13)], 6)
limb([(10, 82, 4, 11), (46, 118, 10, 8), (80, 126, 14, 6), (124, 142, 18, 4), (176, 150, 20, 2.5)])
limb([(14, 84, 0, 11), (70, 92, -16, 8), (112, 104, -22, 7), (170, 104, -34, 4), (232, 112, -40, 2)])
limb([(-8, 72, 6, 10), (42, 66, 34, 7), (92, 56, 46, 5), (150, 66, 54, 3.5), (196, 64, 60, 2)])
limb([(104, 102, -20, 5), (136, 124, -4, 4), (180, 132, 0, 2.5)])
def pad(at, L, up, wide): p.body(at, [(0, 2, 5), (L * .2, up, wide * .8), (L * .48, up * 1.1, wide), (L * .75, up * .7, wide * .66), (L, 1, 2)], 7, lambda j, k: L3 if k in (3, 4) else L2 if k in (2, 5) else L1, 3, axis='x')
pad((62, 142, 14), 190, 17, 36); pad((118, 108, -40), 156, 14, 30); pad((112, 66, 58), 128, 11, 25); pad((140, 134, -6), 142, 11, 24)
m = p.finish(); m.save('model.bin'); print(len(m.F), 'faces')
