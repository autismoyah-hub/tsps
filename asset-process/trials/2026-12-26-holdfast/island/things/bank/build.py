"""Turf the wind has piled against the west foot of a dry wall (the wall stands on the east edge of its two tiles, +x). After paint/wind-bank.png. One tile wide, two long."""
import random, math
from osrskit.mass import Mass
from osrskit.colour import hsl as h
R = random.Random(2); G = [h(12, 5, 21), h(12, 5, 24), h(11, 5, 19), h(12, 4, 26)]; D = [h(9, 4, 15), h(9, 4, 18)]
p = Mass(2); p.part('bank'); p.apart = True; Z = [-206, -150, -84, -14, 58, 128, 196]; T = [0, 40, 66, 78, 58, 42, 0]; W = [22, 80, 100, 122, 92, 88, 20]; L = []
for z, t, w in zip(Z, T, W):
    x1 = 62; L.append(p.pts([(x1 - w + R.uniform(-6, 6), -3, z + R.uniform(-8, 8)), (x1 - w * .78, t * .30 + R.uniform(-3, 3), z + R.uniform(-9, 9)), (x1 - w * .38, t * .74 + R.uniform(-5, 5), z + R.uniform(-9, 9)), (x1 - 4, t, z), (x1 + 10, t * .9, z)]))
p.apart = False
for a, b in zip(L, L[1:]):
    for k in range(4): p.quad(a[k], b[k], b[k + 1], a[k + 1], R.choice(D) if k == 0 else h(6, 3, 26) if (a is L[4] and k == 1) else R.choice(G))
p.lump((-6, 26, 34), (11, 12, 9), 6, h(0, 0, 44)); p.lump((-46, 0, -34), (13, 13, 11), 6, h(0, 0, 38))
m = p.finish(); m.save('model.bin'); print(len(m.F), 'faces')
