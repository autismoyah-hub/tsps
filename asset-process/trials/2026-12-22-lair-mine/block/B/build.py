"""B: the works that lift his tears."""
import sys; sys.path.insert(0, '..')
from lib import *
import shutil; shutil.rmtree('pieces', ignore_errors=True); L = Lair(21, ground)
p = L.piece(); floor(p); finish(L, p, 'floor')
p = L.piece(); rim(p); way(p); finish(L, p, 'rim')
p = L.piece(); wall(p, 15.2, 520); finish(L, p, 'wall', contrast=50)
p = L.piece(); cx, _, cz = at(0, 11.9); wheel(p, (cx, 330, cz), 330, 180, 130, 14); finish(L, p, 'great', cell=8)
for a in (90, 270):
    p = L.piece(); cx, _, cz = at(a, 11.4); wheel(p, (cx, 220, cz), 215, a + 180, 90, 10); finish(L, p, f'wheel{a}', cell=7)
p = L.piece(); p.part('trough')
for a in range(0, 360, 12):
    if 150 < a < 210: continue
    p.beam(at(a, 10.3, U + 44), at(a + 12, 10.3, U + 44), 70, 30, WOOD[1], chamfer=4)
    p.beam(at(a, 10.3, -20), at(a, 10.3, U + 30), 22, 22, WOOD[0])
for a in (45, 135, 225, 315):
    cx, _, cz = at(a, 12.2); p.turned((cx, 0, cz), [(0, 190), (90, 160), (230, 40)], [CRY[0], CRY[1]], n=7)
    lantern(p, (cx, 370, cz), 90); p.beam((cx + 110, 0, cz), (cx + 110, 450, cz), 30, 30, WOOD[0]); p.beam((cx + 130, 450, cz), (cx, 440, cz), 22, 22, WOOD[0])
finish(L, p, 'works', cell=5)
save(L, 'B wheel')
