"""The Toothwalker's tusk: one of his small under-teeth, as long as a man's arm, gripped at its root. One object, one idea: a great curved tooth with the gum still on it.
Authored up the shaft from the hand (up 0), the point curving to the front (-back); held exactly as the real Soulreaper axe is held."""
import math
import numpy as np
from osrskit.gear import bind_like, lay_flat
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h

REF = 28338
IVORY = (h(6, 3, 62), h(7, 3, 76), h(8, 2, 94), h(8, 1, 106), h(8, 1, 116))
GUM, GUM2 = h(1, 5, 50), h(1, 4, 36)
HIDE, WRAP, WRAP2 = h(33, 2, 30), h(6, 2, 30), h(6, 2, 46)

s = Skin(); s.part('tooth', 50)
# (up, back, half width, half depth): the root below the hand, the neck, then the curve: up, and over to the front
path = [(-44, 8, 3.4, 3.8), (-32, 5, 5.0, 5.6), (-18, 1, 3.8, 4.2), (26, -2, 3.8, 4.2), (44, -3, 4.4, 5.0), (54, -3, 6.2, 8.2), (72, -1, 7.2, 11.0), (91, -3, 7.0, 11.4), (108, -10, 6.2, 10.4), (122, -22, 4.8, 8.4), (132, -38, 3.4, 5.8), (137, -55, 2.0, 3.4)]
n = 6; R = []
for i, (u, b, rx, rz) in enumerate(path):
    a = path[max(0, i - 1)]; z = path[min(len(path) - 1, i + 1)]
    R.append(s.ring((0, u, b), rx, rz, n, axis=(0, z[0] - a[0], z[1] - a[1]), across=(1, 0, 0), turn=30))
# paint: the broken root yellowed, the grip bound with strips of his hide, the tooth paling to the point; the front face a tone paler than the back
tones = [IVORY[0], None, None, None, None, IVORY[1], IVORY[2], IVORY[2], IVORY[3], IVORY[3], IVORY[4]]
for i, (a, b) in enumerate(zip(R, R[1:])):
    if 1 <= i <= 3: col = [WRAP, WRAP2, WRAP][i - 1]
    else: col = tones[i]
    if col is None: col = HIDE
    for k in range(n):
        j = (k + 1) % n; c = col
        if i >= 6 and k in (1, 2): c = tones[min(10, i - 1)] or col
        s.quad(a[k], a[j], b[j], b[k], c, k % 2)
s.cap(R[0], IVORY[0]); s.fan(R[-1], (0, 137, -70), IVORY[4])
# the gum he left on it: one ragged collar, high on one side
s.part('gum', 50, priority=11)
g0 = s.ring((0, 46, -3), 5.2, 6.0, 7, axis=(0, 1, 0)); g1 = s.ring((0, 54, -3), 8.4, 10.6, 7, axis=(0, 1, -.12), shape=lambda k, a: (1.0 + .14 * (k % 2), 1.0 + .18 * (k % 3 == 0)))
g2 = s.ring((0, 62, -1), 6.8, 10.2, 7, axis=(0, 1, -.1), shape=lambda k, a: (1.0, 1.0 + .2 * (k % 2)))
s.between(g0, g1, GUM2, both=False); s.between(g1, g2, GUM, both=False)

m = s.finish()
for x in 'mf':
    w = bind_like(m, REF, (0, 0, 0), x, axes=((0, 1, 0), (0, 0, -1))); w.save(f'weapon-{x}.bin')
    if x == 'm': lay_flat(m).save('weapon-i.bin')
