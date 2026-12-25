"""C: the hall cut in the same benches as his back."""
import sys; sys.path.insert(0, '..')
from lib import *
import shutil; shutil.rmtree('pieces', ignore_errors=True)
L = Lair(21, ground)
p = L.piece(); floor(p); finish(L, p, 'floor')
p = L.piece(); rim(p); way(p); finish(L, p, 'rim')
p = L.piece(); p.part('bench')
for j, (r, u0, u1) in enumerate(((11.0, -20, 190), (12.6, 190, 340), (14.2, 340, 500))):
    for k in range(40):
        a, b = 9 * k, 9 * k + 9
        if j == 0 and abs(a + 4.5 - 180) < 12: continue
        o = R.uniform(-.15, .15); mid = u0 + (u1 - u0) * .6
        p.plate([at(a, r + o, u0), at(b, r + o, u0), at(b, r + o, mid), at(a, r + o, mid)], 16, ROCK[1], joint=3, edge=8, out=np.array(at((a + b) / 2, -1)), side=ROCK[0])
        p.plate([at(a, r + o, mid), at(b, r + o, mid), at(b, r + o + .05, u1), at(a, r + o + .05, u1)], 16, CRY[2], joint=3, edge=8, out=np.array(at((a + b) / 2, -1)), side=ROCK[0])
        p.plate([at(a, r + o, u1), at(b, r + o, u1), at(b, r + 1.7, u1), at(a, r + 1.7, u1)], 8, CRY[0], joint=3, edge=6, side=ROCK[1])
finish(L, p, 'bench', cell=5, contrast=50)
p = L.piece()
for j, (r, u, aa) in enumerate(((10.85, 0, (30, 90, 150, 210, 270, 330)), (12.45, 190, (0, 60, 120, 240, 300)))):
    for a in aa:
        p.part('adit'); F = np.array(at(a, -1), float) / T; X = np.cross((0, 1, 0), F); c = np.array(at(a, r, u), float)
        p.pane([tuple(c + X * sx * 70 + np.array((0, yy, 0)) + F * 34) for sx, yy in ((-1, 0), (1, 0), (1, 150), (-1, 150))], AMB, look=tuple(F))
        for sx in (-1, 1): p.beam(tuple(c + X * sx * 85 + F * 40), tuple(c + X * sx * 75 + F * 40 + np.array((0, 165, 0))), 30, 30, WOOD[1])
        p.beam(tuple(c + X * -115 + F * 44 + np.array((0, 168, 0))), tuple(c + X * 115 + F * 44 + np.array((0, 168, 0))), 34, 34, WOOD[2])
finish(L, p, 'adits', cell=5, ambient=40)
p = L.piece()
cx, _, cz = at(0, 12.0); p.part('head')
for sx in (-1, 1):
    for sz in (-1, 1): p.beam((cx + sx * 220, -20, cz + sz * 130), (cx + sx * 80, 700, cz + sz * 20), 48, 48, WOOD[0], chamfer=8)
finish(L, p, 'head', cell=8)
p = L.piece(); wheel(p, (cx, 700, cz), 170, 180, 60, 8); p.part('lamp'); p.beam((cx, 560, cz), (cx, 450, cz), 12, 12, ROCK[0]); lantern(p, (cx, 320, cz), 170); finish(L, p, 'great', cell=8)
save(L, 'C benches')
