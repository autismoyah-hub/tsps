"""The Baker's peel: the oven paddle that was left in him. Long ash shaft, a broad square blade, iron at the neck, one corner scorched and a smear of him still on it.
Held as the real dragon halberd is held."""
import math
from osrskit.gear import bind_like, ladder, lay_flat, plate
from osrskit.sculpt import Skin
from osrskit.colour import hsl

REF = 11804
ASH = ladder(6, 4, (20, 26, 33, 40, 48)); IRON = ladder(34, 1, (16, 26, 38, 52)); CHAR = hsl(4, 3, 9); DOUGH, DOUGH2 = hsl(7, 2, 62), hsl(6, 2, 48)

s = Skin(); s.part('shaft', 50)
rows = [(-52, 3.0), (-49, 5.4), (-44, 3.6), (-14, 3.6), (-12, 4.4), (12, 4.4), (14, 3.6), (86, 3.6), (88, 5.6), (100, 5.6), (102, 4.2), (112, 5.0)]
cols = [ASH[1], ASH[1], ASH[3], IRON[1], ASH[0], IRON[1], ASH[3], IRON[1], IRON[2], IRON[1], ASH[3]]
R = [s.ring((0, u, 0), r, r, 6) for u, r in rows]; s.cap(R[0], ASH[1]); s.tube(R, cols, None); s.cap(R[-1], ASH[3])
s.part('blade', 50, flat=True)
# outline: (back, up): a paddle, its corners cut; thick at the neck
O = [(-4, 104), (-18, 111), (-24, 119), (-25, 150), (-26, 172), (-23, 182), (-15, 187), (15, 187), (23, 182), (26, 172), (25, 150), (24, 119), (18, 111), (4, 104)]
plate(s, [(u, b) for b, u in O], 4, lambda u, b: ASH[3], lambda k: ASH[2], 1.6, edge=2)
s.part('flour', 50, priority=11)
for q in (1, -1):
    for a, b, c in (((-24, 160), (-22, 181), (-14, 185)), ((-24, 160), (-14, 185), (15, 185)), ((-24, 160), (15, 185), (24, 164)), ((15, 185), (22, 181), (24, 164))): v = s.pts([(q * 2.7, u, z) for z, u in (a, b, c)]); s.tri(*(v if q > 0 else v[::-1]), hsl(8, 1, 78))
s.part('scorch', 50, priority=11)
for q in (1, -1):
    for tri in ([(-25, 158), (-23, 181), (-14, 186)], [(-25, 158), (-14, 186), (-4, 186)], [(24, 172), (15, 186), (22, 181)]):
        v = s.pts([(q * 2.9, u, b) for b, u in tri]); s.tri(*(v if q > 0 else v[::-1]), CHAR)
    for tri, c in (([(6, 146), (20, 154), (16, 138)], DOUGH), ([(6, 146), (16, 138), (8, 130)], DOUGH2), ([(16, 138), (20, 154), (25, 141)], DOUGH2)):
        v = s.pts([(q * 3.2, u, b) for b, u in tri]); s.tri(*(v if q > 0 else v[::-1]), c)

m = s.finish()
for x in 'mf':
    w = bind_like(m, REF, (0, 0, 0), x, axes=((0, 1, 0), (0, 0, -1))); w.save(f'weapon-{x}.bin')
    if x == 'm': lay_flat(m).save('weapon-i.bin')
