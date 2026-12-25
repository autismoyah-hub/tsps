"""TOPPLE: his own shadow, lying where he will lie: it runs out from his feet, head and arms and all, and is black when he comes. Then the dust and the gravel leap up along the sides of him."""
import sys; sys.path.insert(0, '..')
from lib import *
# the man of him flat on the floor, half an outline (x, forward from the edge of his own ground)
OUT = [(0, 388), (44, 380), (66, 350), (64, 318), (96, 306), (134, 318), (164, 340), (184, 330), (182, 296), (160, 262), (166, 220), (176, 170), (170, 100), (168, 30), (150, -20)]
f, g = new('warning', ('man', (0, 0, -150)))
for i, (k0, k1, al) in enumerate(((0, .82, 60), (.82, .92, 120), (.92, 1., 185))):
    f.part('man', 'man').glow('man', al); c = np.array((0, 180.)); P = [np.array(p, float) for p in OUT] + [np.array((-x, z), float) for x, z in reversed(OUT[1:])]
    A = [c + (p - c) * k0 for p in P]; B = [c + (p - c) * k1 for p in P]
    for k in range(len(P)):
        j = (k + 1) % len(P); q = [f.v(x, 4, -170 - z) for x, z in (A[k], A[j], B[j], B[k])]
        for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
            if len(set(t)) == 3: a, b, c_ = (np.array(f.P[i], float) for i in t); f.tri(*(t if np.cross(b - a, c_ - a)[1] * 1 > 0 else t[::-1]), DARK)
f.glow()
def pose(t): s = curve((0, .12), (30, .45), (66, .4), (102, .72), (140, .66), (180, 1.))(t); return {'man.scale': (.55 + .45 * s, 1, s), 'man.fade': curve((0, .8), (24, .45), (100, .3), (180, -.1))(t)}
finish(f, g, 'warning', pose, 180, 3)
f, g = new('impact'); r = random.Random(4); C = []
for i, (x, z) in enumerate(((-170, -300), (-180, -420), (-70, -548), (70, -548), (180, -420), (170, -300))): C.append(puff(f, g, f'd{i}', (x, 14, z), 60, DUST, n=5, alpha=178, seed=i))
B = [burst(f, g, 9, (x, 10, z), 20 + i, (12, 30), (1., 4.4), (4., 10.)) for i, (x, z) in enumerate(((-150, -330), (150, -330), (0, -520)))]
def pose(t):
    p = {'stones.fade': curve((60, 0), (76, 1))(t)}; [p.update(q(t, i % 2, 44)) for i, q in enumerate(C)]; [p.update(b(t, 0)) for b in B]; return p
finish(f, g, 'impact', pose, 80, 2)
