"""Which faces look INTO their own skin? python osrs.py run src/inside.py common|old"""
import sys, os
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body
s = body.build(sys.argv[1]); F = s._oriented(); P = np.array(s.P, float)
E = defaultdict(list)
for i, f in enumerate(F):
    for k in range(3): E[frozenset((f[k], f[(k + 1) % 3]))].append(i)
seen = {}
for i0 in range(len(F)):
    if i0 in seen: continue
    todo, g = [i0], [i0]; seen[i0] = i0
    while todo:
        i = todo.pop()
        for k in range(3):
            near = E[frozenset((F[i][k], F[i][(k + 1) % 3]))]
            if len(near) == 2:
                for j in near:
                    if j not in seen: seen[j] = i0; todo.append(j); g.append(j)
    T = P[[list(F[i]) for i in g]]; wrong = defaultdict(int); total = defaultdict(int)
    for i in g:
        a, b, c = P[list(F[i])]; n = np.cross(b - a, c - a); n /= max(1e-9, np.linalg.norm(n)); x = (a + b + c) / 3 + n * .4
        u, v, w = T[:, 0] - x, T[:, 1] - x, T[:, 2] - x; lu, lv, lw = (np.linalg.norm(y, axis=1) for y in (u, v, w))
        wn = np.arctan2((u * np.cross(v, w)).sum(1), lu * lv * lw + (u * v).sum(1) * lw + (v * w).sum(1) * lu + (w * u).sum(1) * lv).sum() / (2 * np.pi)
        total[s.part_of[i]] += 1; wrong[s.part_of[i]] += abs(wn) > .5
    bad = {p: f'{wrong[p]}/{total[p]}' for p in total if wrong[p] > max(1, total[p] * .08)}
    if bad: print('faces looking inward:', bad)
