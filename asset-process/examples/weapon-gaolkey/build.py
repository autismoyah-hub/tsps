"""Gaolkey: a prison key the size of a great axe, with the last prisoner's soul still locked in its bit. Authored whole, up the shaft from the hand
(up 0), the bit's teeth toward the front; then held exactly as the real Soulreaper axe is held."""
import math
import numpy as np
from osrskit.gear import bind_like, decal, ladder, lay_flat, plate
from osrskit.sculpt import Skin
from osrskit.colour import hsl

REF = 28338
IRON = ladder(42, 1, (12, 22, 32, 43, 53, 62, 74)); BRASS = ladder(6, 3, (22, 34, 46, 58)); WRAP = ladder(4, 3, (11, 17))
SOUL, CORE, PIT = hsl(22, 6, 54), hsl(20, 5, 92), hsl(30, 3, 4)

s = Skin(); s.part('shaft', 50)
rows = [(-29, 3), (-26, 5), (-22, 5), (-20, 3.2), (-14, 3.2), (-7, 3.4), (0, 3.4), (7, 3.4), (14, 3.2), (30, 3.2), (32, 5), (37, 5.6), (40, 4), (46, 4), (107, 4), (109, 5.6), (114, 5.6), (116, 4.6), (122, 4.2)]
cols = [BRASS[1], BRASS[2], BRASS[1], IRON[2], WRAP[0], WRAP[1], WRAP[0], WRAP[1], IRON[2], BRASS[1], BRASS[3], BRASS[1], IRON[3], IRON[3], BRASS[1], BRASS[3], BRASS[1], IRON[4]]
R = [s.ring((0, u, 0), r, r, 6) for u, r in rows]; s.cap(R[0], BRASS[0]); s.tube(R, cols, None)
hole = s.ring((0, 122, 0), 2.4, 2.4, 6); s.between(R[-1], hole, IRON[5], both=False); s.fan(hole, (0, 117, 0), PIT)         # the barrel is hollow

# the bit: a plain gaol key's, three square teeth, a ward cut deep into each side. Square and parallel: splayed teeth read as a hand
s.part('bit', 50)
O = [(47, -3), (44, -11), (61, -11), (61, -21), (43, -21), (43, -57), (57, -57), (57, -40), (69, -40), (69, -62), (83, -62), (83, -40), (95, -40), (95, -52), (108, -52), (108, -21), (93, -21), (93, -11), (107, -11), (104, -3)]
top = (5, 9, 13); rim = lambda k: IRON[6] if k in top else IRON[5] if k in (0, 3, 4, 8, 12, 16) else IRON[3]
plate(s, O, 4, lambda u, b: IRON[3] if b > -20 else IRON[4] if b > -41 else IRON[5], rim, 1.6, edge=1)
# the lock plate, and the soul behind the keyhole; upright when the key is on the shoulder
s.part('lock', 50); plate(s, [(61, -22), (62, -38), (69, -41), (69, -51), (83, -51), (83, -41), (90, -38), (91, -22)], 5, PIT, BRASS[3], 2, edge=4)
s.part('soul', 50, priority=11); K = [(69, -25), (73, -33), (71, -36), (71, -43), (74, -47), (78, -47), (81, -43), (81, -36), (79, -33), (83, -25)]
decal(s, K, 6, lambda u, b: CORE if b < -34 else SOUL)
# a tally scratched into the first tooth: four days and a slash
s.part('tally', 50, priority=11); T = -30
for k in range(4): decal(s, [(45 + 3 * k, T), (46 + 3 * k, T), (46 + 3 * k, T - 10), (45 + 3 * k, T - 10)], 5, IRON[6])
decal(s, [(44, T - 2), (44, T - 3), (57, T - 8), (57, T - 7)], 5, IRON[6])

# the bow: a pierced ring, heavier at the far end
s.part('bow', 50); n = 10; R = []
for j in range(n):
    a = math.tau * j / n; w = 3.2 + 1.3 * (1 - math.cos(a)) / 2; R.append(s.ring((0, -42 + 12 * math.cos(a), 14 * math.sin(a)), 3, w, 4, axis=(0, -12 * math.sin(a), 14 * math.cos(a)), turn=45))
for j in range(n): s.bridge(R[j], R[(j + 1) % n], [IRON[5], IRON[3], IRON[2], IRON[4]])
s.part('stud', 50); plate(s, [(-66, 0), (-60, -4), (-54, 0), (-60, 4)], 5, BRASS[2], BRASS[3], 2, edge=1)

m = s.finish()
for x in 'mf':
    w = bind_like(m, REF, (0, 0, 0), x, axes=((0, 1, 0), (0, 0, -1))); w.save(f'weapon-{x}.bin')
    if x == 'm': lay_flat(m).save('weapon-i.bin')
