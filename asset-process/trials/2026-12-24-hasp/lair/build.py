"""The great doors in the cave of the sea slugs (2351, 5093, plane 0), as they lie, with the floor before them. The donor is taken with all that stands on it. Ours: the bar of the doors, broken, on the floor; and the same doors once more, made to move."""
import json, math, sys, os
from pathlib import Path
import numpy as np
from osrskit import ground, scenery
from osrskit.rig import Rig, key
from osrskit.colour import hsl as h
D = Path(__file__).resolve().parent; AT = (2351, 5085, 0); C = 13; LEVEL = 176; DOORS = 18413
T, U, L = ground.place(AT, 27)
mine = lambda x, y: 2322 <= x + AT[0] <= 2378 and 5062 <= y + AT[1] <= 5110
rows = [dict(use=i, at=[x + C, y + C], rot=r, shape=sh) for i, x, y, sh, r, k in L if mine(x, y) and not k and i != DOORS]; T = {k: t for k, t in T.items() if mine(*k)}
void = {k for k, t in T.items() if t.get('high') is None}
while void:
    for k in sorted(void):
        n = [T[k[0] + i, k[1] + j]['high'] for i in (-1, 0, 1) for j in (-1, 0, 1) if (k[0] + i, k[1] + j) in T and (k[0] + i, k[1] + j) not in void]
        if n: T[k]['high'] = round(sum(n) / len(n) / 8) * 8
    void = {k for k in void if T[k].get('high') is None}
# the floor one fights on is level
walls = {(p['at'][0] - C, p['at'][1] - C) for p in rows if p['shape'] in (0, 1, 2, 3, 9) or p['use'] == 1434}; F, edge = {(0, 1)}, [(0, 1)]
while edge:
    x, y = edge.pop(); new = {(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + a, y + b) in T and (x + a, y + b) not in walls and -9 <= y + b <= 7} - F; F |= new; edge += new
level = {(x + a, y + b) for x, y in F for a in (0, 1) for b in (0, 1)}; H0 = {k: t['high'] for k, t in T.items()}
for k in T:
    d = min((math.hypot(k[0] - a, k[1] - b) for a, b in level if abs(k[0] - a) < 7 and abs(k[1] - b) < 7), default=7); w = min(1, d / 5.5); T[k]['high'] = round((LEVEL * (1 - w) + H0[k] * w) / 8) * 8
json.dump([[x + C, y + C, t] for (x, y), t in T.items()], open(D / 'ground.json', 'w')); json.dump(sorted([x + C, y + C] for x, y in F), open(D / 'floor.json', 'w'))
os.chdir(D); from osrskit.lair import Lair; import shutil; shutil.rmtree('pieces', ignore_errors=True)
L_ = Lair(27, light=(20, 20)); X0, Z0 = 0 * 128 - 0, 0
u = lambda tx, ty: ((tx - 13.5) * 128, (ty - 13.5) * 128)
WOOD, WOOD2, WOOD3, IRON = h(6, 3, 30), h(6, 3, 23), h(7, 3, 40), h(10, 0, 40)
def bar():
    p = L_.piece(); x, z = u(15.0, 13.4)
    for (a, b, le, r) in ((x - 60, z - 10, 232, .22), (x + 96, z - 74, 112, 1.0)):
        d = np.array((math.cos(r), math.sin(r))); q = np.array((a, b)); e = q + d * le; p.beam((q[0], 13, q[1]), (e[0], 13, e[1]), 30, 26, WOOD, chamfer=5, ends=WOOD3)
        for s in (.18, .8): m = q + d * le * s; m2 = m + d * 14; p.beam((m[0], 13.5, m[1]), (m2[0], 13.5, m2[1]), 34, 30, IRON)
        for k in range(3): n = np.array((-d[1], d[0])); w = q + n * (k - 1) * 9; t = w - d * (16 + 9 * (k == 1)); p.beam((w[0], 10 + 5 * k, w[1]), (t[0], 12 + 4 * k, t[1]), 7, 7, WOOD3)
    return p
L_.put(bar(), 'bar', 'Broken bar', box=(15, 13, 1, 1)); none = L_.piece(); x, z = u(15.5, 13.5); none.tri(none.v(x, 1, z), none.v(x + 1, 1, z), none.v(x, 1, z + 1), IRON); L_.state('bar', 'taken', none)
# the doors: the game's own, in two leaves that can be shaken and pressed open
M = scenery.real_body(DOORS)[0]; V = np.array(M.d['vertices'], float); FA = M.d['faces']; COL = M.d['colors']
def doors():
    p = L_.flow(); cx, cz = u(13., 21.5); ids = {}          # the row of tiles north of him: 10..15, 21
    for n, side in (('left', -1), ('right', 1)):
        p.part(n, n)
        for f, c in zip(FA, COL):
            m = V[list(f)].mean(0)[0]
            if (m < 0) != (side < 0): continue
            t = [p.v(cx - V[i][0], -V[i][1], cz - V[i][2], n) for i in f]; p.tri(*t, int(c))
    return p

cx, cz = u(13., 21.5); R = Rig('doors'); R.joint('left', None, (cx - 372, 0, cz)); R.joint('right', None, (cx + 372, 0, cz))
def leaves(a, b=None, y=0): b = a if b is None else b; return {'left': (0, SIGN * a, 0), 'right': (0, -SIGN * b, 0), 'left.move': (0, y, 0), 'right.move': (0, y, 0)}
SIGN = -1; TREM = lambda t, k: k * (math.sin(t * 1.7) + .6 * math.sin(t * 2.9))
R.clip('still', 60, {0: leaves(0)}, hold=60, ease='hold')
R.clip('shake', 45, {t: leaves(2.6 * math.exp(-t / 8) * abs(math.sin(t * .55 + .4)), 2.1 * math.exp(-t / 9) * abs(math.sin(t * .6 + .2)), 0) for t in range(0, 45, 2)}, hold=2, ease='hold', loop_frames=1)
R.clip('press', 180, {t: leaves(max(0, 9.5 * (t / 180) ** 1.6 + TREM(t, .35 * t / 180)), max(0, 8 * (t / 180) ** 1.6 + TREM(t + 5, .35 * t / 180))) for t in range(0, 180, 3)}, hold=3, ease='hold', loop_frames=1)
R.clip('gape', 120, {t: leaves(*((lambda q: (q * 9.5, q * 8))(key(t, (0, 1.), (12, 1.35), (76, 1.45), (86, 0.), (90, .12), (96, 0.), (120, 0.)) + (TREM(t, .04) if t < 76 else 0)))) for t in range(0, 120, 2)}, hold=2, ease='hold', loop_frames=1)
L_.put(doors(), 'doors', 'Imposing Doors', rig=R, box=(10, 21, 6, 1), idle=None, states={'shake': 'shake', 'press': 'press', 'gape': 'gape', 'burst': 'burst'}, ambient=30, contrast=0) if 0 else None
R.clip('burst', 120, {t: leaves(*((lambda q: (q * 13, q * 11))(key(t, (0, 0.), (8, 1.), (20, .8), (40, .95), (74, .5), (84, 0.), (90, .08), (96, 0.), (120, 0.)))) ) for t in range(0, 120, 2)}, hold=2, ease='hold', loop_frames=1)
L_.put(doors(), 'doors', 'Imposing Doors', rig=R, box=(10, 21, 6, 1), idle='still', states={'shake': 'shake', 'press': 'press', 'gape': 'gape', 'burst': 'burst'}, ambient=30, contrast=0)
WHEN = {'wake': [[0, 'pieces/bar', 'taken']], 'beat': [[c, 'pieces/doors', 'shake'] for c in (12, 72, 132)] + [[c, 'pieces/doors', None] for c in (62, 122)] + [[180, 'pieces/doors', 'shake'], [230, 'pieces/doors', None]],
        'gap': [[0, 'pieces/doors', 'press'], [180, 'pieces/doors', 'gape'], [300, 'pieces/doors', None]], 'give': [[12, 'pieces/doors', 'burst'], [130, 'pieces/doors', None]]}
L_.save('The doors that are held', land='land.py', look_at=[13., 19.], more=rows, when=WHEN, floor_tiles=8, actors=[dict(use='../boss', at=[11, 18], angle=0)], players=[dict(at=[12, 14], angle=1024)])
print(len(rows), 'pieces,', len(T), 'tiles,', len(F), 'floor')
