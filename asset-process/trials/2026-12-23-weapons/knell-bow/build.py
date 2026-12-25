"""The Knell's bow: a piece out of its hoop. Drawn new, one skin for each limb, cut away under the fist, but built like a bow: a bound grip, a thick riser, a hard ELBOW whose corner runs out into the one great bone
spine of the hoop, a slimmer limb that bends back, a knuckle, and a horn that curves forward again. The hide darkens toward the horn through three steps, and the horn begins uneven.
(First one even tube with equal fins: found 3 of 4. Then the dark bow's own mesh bent and painted over: its clawed hands made small loose slivers; not judged. Then this drawing with a pale strip and pale horns set hard on the teal, a tenth larger: 3 of 6, "stuck on".)"""
import math
import numpy as np
from osrskit.gear import Held, lay_flat
from osrskit.model import Model
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
# one hide that darkens evenly from the riser to the knuckle; the horn comes out of the dark, tone by tone; no strip, no hard border
H1, H2, H3, H4 = h(34,3,28), h(34,3,25), h(34,3,21), h(34,3,17); BO, BD, BR = h(6,2,66), h(6,2,50), h(6,2,34); PA = h(34,3,20); GR, GL = h(4,3,14), h(4,3,19); DK = h(34,2,14)
s = Skin()
#        along out  half x, half depth
ROWS = [(3, 2, 3.0, 3.0), (10, 4, 3.4, 3.6), (15, 7, 4.6, 5.2), (22, 13, 5.4, 6.8), (29, 17.5, 5.0, 6.0), (37, 15.5, 3.8, 4.4), (47, 9.5, 3.3, 3.8), (57, 2, 3.4, 4.0), (65, -4.5, 4.4, 5.0), (71, -9, 5.4, 6.2), (77, -12, 4.0, 4.4), (86, -13.5, 3.0, 3.4), (95, -10, 2.0, 2.2)]
PAINT = [GR, GL, H1, H1, H1, H1, H2, H2, H3, H4, DK, BR]
def limb(name, sg, f):
    s.part(name, 50); P = np.array([(o, a) for a, o, *_ in ROWS], float); R = []
    for k, (a, o, x, d) in enumerate(ROWS):
        t = P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]; t /= np.linalg.norm(t); n = np.array([t[1], -t[0]]); at = lambda q, r: (q, sg * f * (a + n[1] * r), (o + n[0] * r) * .95)
        R.append([s.v(*at(0, d)), s.v(*at(x, d * .2)), s.v(*at(x * .6, -d * .85)), s.v(*at(-x * .6, -d * .85)), s.v(*at(-x, d * .2))])
    s.cap(R[0], GR)
    for k, (a, b) in enumerate(zip(R, R[1:])):
        if k == 3: continue
        for i in range(5):
            j = (i + 1) % 5; c = PAINT[k]
            if i == 2 and 2 <= k <= 7: c = PA                                  # the string side a tone darker
            if k == 10 and i in (0, 4): c = BR                                # the horn begins uneven: along the back first
            s.quad(a[i], a[j], b[j], b[i], c, turn=(i in (0, 1)) ^ (k % 2))
    # the elbow: its corner is drawn out into the great spine, in the same skin
    a, b = R[3], R[4]; tip = s.v(0, sg * f * 36, 37); w1, w2 = s.v(3.0, sg * f * 27, 25), s.v(-3.0, sg * f * 27, 25)
    for q, w, e in ((1, w1, 0), (4, w2, 1)):
        s.tri(a[0], a[q], w, H1); s.tri(a[q], b[q], w, H1); s.tri(b[q], b[0], w, H2); s.tri(a[0], w, tip, BD); s.tri(w, b[0], tip, BR)
    s.quad(a[1], a[2], b[2], b[1], H1); s.quad(a[2], a[3], b[3], b[2], PA); s.quad(a[3], a[4], b[4], b[3], H1)
    s.fan(R[-1], (0, sg * f * 106, 0), lambda i: BO if i % 2 else BD)
limb('upper', 1, .86); limb('lower', -1, .83)
m = s.finish(); w = Held(28794)
for x in 'mf': w.put(m, x).save(f'weapon-{x}.bin')
g = Skin(); g.part('grip', 50); r = [g.ring((0, u, 1.9), 3.0, 2.9, 5) for u in (-4, 4)]; g.cap(r[0], GR); g.tube(r, GR)          # on the ground and in the inventory no hand hides the cut (none of 31 real ones has it there)
lay_flat(Model.combine([m, g.finish(quiet=True)])).save('weapon-i.bin')
