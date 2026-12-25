"""BELOW HALF HE IS SHORN. The whole fleece, the field on its back, slides off him where he stands, sinks into a heap and is gone: the boss's own coat (boss/fleece.npz), falling from the rump forward."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
import numpy as np
Z = np.load(pathlib.Path(__file__).resolve().parents[2] / 'boss/fleece.npz'); V, F, C, J = Z['P'] * 100 / 128, Z['F'], Z['C'], Z['J']; rnd = random.Random(2)
f, g = new('fleece', *[(k, (0, 0, z * 100 / 128)) for k, z in (('C', -170), ('M', -40), ('L', 70), ('P', 200))], *[(f'd{i}', (0, 200, 0)) for i in range(6)]); at = {}
for face, c in zip(F, C):
    for v in face:
        if int(v) not in at: j = str(J[int(v)]); f.part('coat', j).glow('coat', 0); at[int(v)] = f.v(*[float(q) for q in V[int(v)]])
    f.part('coat', str(J[int(face[0])])).glow('coat', 0); f.tri(*[at[int(v)] for v in face], int(c))
W = []
for i in range(6):
    f.part(f'd{i}', f'd{i}').glow('bits', 0); a = tau * i / 6; W.append((sin(a) * rnd.uniform(3, 6), rnd.uniform(4, 9), cos(a) * rnd.uniform(3, 6)))
    for q in range(4): lump(f, (sin(a) * 200 + rnd.uniform(-60, 60), rnd.uniform(180, 380), cos(a) * 200 + rnd.uniform(-60, 60)), rnd.uniform(14, 28), rnd.choice(([WOOL3, WOOL2, WOOL], [WOOL2, WOOL, WOOL], [SOD2, SOD, SOD])), rnd, n=5, squash=.6)
def pose(t):
    p = {'coat.fade': curve((0, 0), (96, 0), (126, 1))(t), 'bits.fade': curve((0, 0), (36, 0), (56, 1))(t)}
    for k, lag in (('P', 0), ('L', 3), ('M', 6), ('C', 9)):
        u = max(0, t - 6 - lag); y = curve((0, 1), (5, 1.04), (22, .30), (28, .22), (34, .27), (44, .24), (126, .20))(u); w = curve((0, 1), (6, 1.06), (22, 1.24), (30, 1.34), (44, 1.30), (126, 1.32))(u); p[k + '.scale'] = (w, y, 1 + (w - 1) * .6)
        p[k + '.move'] = (0, 0, 8 * sin(min(u, 40) * .5) if u < 40 else 0)
    for i, v in enumerate(W): p[f'd{i}.move'] = (v[0] * t, max(-190, v[1] * t - .3 * t * t), v[2] * t)
    return p
finish(f, g, 'fleece', pose, 126, 3)
