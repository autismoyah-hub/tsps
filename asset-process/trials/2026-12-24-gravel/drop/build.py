"""Gravel's bolster: a stone rolled in a goat's hide and tied twice to the end of a young tree. He slept on it. Held as the real elder maul is held."""
import math, random
import numpy as np
from osrskit.gear import bind_like, ladder, lay_flat
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
REF = 21003; tau = math.tau; rnd = random.Random(3)
WOOD, WOOD2, WOOL, WOOL2, WOOL3, ROPE, ROPE2 = h(5, 4, 26), h(5, 4, 19), h(8, 1, 60), h(8, 1, 49), h(8, 1, 38), h(6, 3, 27), h(6, 3, 34)
s = Skin(); s.part('shaft', 50); R = [s.ring((x, u, z), r, r, 6) for u, r, x, z in ((-27, 3.0, 0, 0), (-24, 4.4, 0, 0), (-10, 3.4, .5, 0), (30, 3.6, -.5, .5), (76, 4.6, 0, 0), (110, 5.0, 0, 0))]
s.cap(R[0], WOOD2); s.tube(R, [WOOD2, WOOD, WOOD2, WOOD, WOOD2], None); s.cap(R[-1], WOOD)
for u in (-8, 4): a, b = s.ring((0, u, 0), 4.9, 4.9, 6), s.ring((0, u + 7, 0), 4.7, 4.7, 6); s.tube([a, b], ROPE2, None); s.cap(a, ROPE); s.cap(b, ROPE)
s.part('wool', 50); RR = []          # along back: across the shaft, as the maul's head
for d, r in ((-34, 9), (-29, 16), (-16, 15), (-11, 14), (4, 18), (17, 14.5), (22, 15), (35, 11)):
    RR.append([s.v(math.cos(tau * k / 8) * r * .92 * (1 if d in (-16, -11, 17, 22) else rnd.uniform(.9, 1.1)), 108 + math.sin(tau * k / 8) * r * (1 if d in (-16, -11, 17, 22) else rnd.uniform(.9, 1.1)), d) for k in range(8)])
for i, (a, b) in enumerate(zip(RR, RR[1:])):
    for k in range(8): j = (k + 1) % 8; c = ROPE if i in (2, 5) else (WOOL, WOOL2, WOOL3)[(i * 2 + k) % 3]; s.tri(a[k], a[j], b[j], c); s.tri(a[k], b[j], b[k], c)
s.cap(RR[-1], WOOL2); s.cap(list(reversed(RR[0])), WOOL2)
m = s.finish()
for x in 'mf':
    w = bind_like(m, REF, (0, 0, 0), x, axes=((0, 1, 0), (0, 0, -1))); w.save(f'weapon-{x}.bin')
    if x == 'm': lay_flat(m).save('weapon-i.bin')
