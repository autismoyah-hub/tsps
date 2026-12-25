"""The far end of the prison corridor in the Troll Stronghold: the game's own place (2834, 10101, plane 0) as it lies. The donor is taken with all that stands on it; nothing is cleared and nothing of ours stands in it but his ring of keys."""
import json, math, sys
from pathlib import Path
from osrskit import ground
D = Path(__file__).resolve().parent; AT = (2835, 10100, 0); C = 13
T, U, L = ground.place(AT, 27)
IN = lambda x, y: -23 <= x <= 13 and -27 <= y <= 11          # beyond the rock lies another cave of the map, not ours to see
low = (AT[0], AT[1])
def mine(x, y):
    X, Y = x + AT[0], y + AT[1]; return X <= 2847 and Y <= 10111 and not (Y > 10093 and X > 2848)
rows = [dict(use=i, at=[x + C, y + C], rot=r, shape=sh, **({'plane': 1} if k else {})) for i, x, y, sh, r, k in L if mine(x, y) and not k]
T = {k: t for k, t in T.items() if mine(*k)}
void = {k for k, t in T.items() if t.get('high') is None}          # where the map says no height the client invents one: here it is what lies round it
while void:
    for k in sorted(void):
        n = [T[k[0] + i, k[1] + j]['high'] for i in (-1, 0, 1) for j in (-1, 0, 1) if (k[0] + i, k[1] + j) in T and (k[0] + i, k[1] + j) not in void]
        if n: T[k]['high'] = round(sum(n) / len(n) / 8) * 8
    void = {k for k in void if T[k].get('high') is None}
# the floor one fights on is level, or the marks on it are cut: the slope begins at its edge
walls = {(p['at'][0] - C, p['at'][1] - C) for p in rows if p['shape'] in (0, 1, 2, 3, 9)}; solid = {k for k in T if k in walls}
F, edge = {(0, -5)}, [(0, -5)]
while edge:
    x, y = edge.pop(); new = {(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + a, y + b) in T and (x + a, y + b) not in walls and -7 <= y + b <= 6} - F; F |= new; edge += new
level = {(x + a, y + b) for x, y in F for a in (0, 1) for b in (0, 1)}; H0 = {k: t['high'] for k, t in T.items()}
for k in T:
    d = min((math.hypot(k[0] - a, k[1] - b) for a, b in level if abs(k[0] - a) < 5 and abs(k[1] - b) < 5), default=5); w = min(1, d / 3.5); T[k]['high'] = round((152 * (1 - w) + H0[k] * w) / 8) * 8
json.dump([[x + C, y + C, t] for (x, y), t in T.items()], open(D / 'ground.json', 'w'))
import os; os.chdir(D); from osrskit.lair import Lair; from osrskit.colour import hsl as h
IRON, IRON2 = h(10, 0, 62), h(10, 0, 46); L_ = Lair(27, light=(20, 20)); p = L_.piece(); X, Z = (12.4 - 13.5) * 128, (10.75 - 13.5) * 128          # his keys, on the floor before him; big ones: a troll's
import math; tau = math.tau
def bar(p, a, b, w, col, up=3): p.beam((a[0], up, a[1]), (b[0], up, b[1]), w, w * .8, col)
ring = [(X + 26 * math.sin(tau * k / 9), Z + 26 * math.cos(tau * k / 9)) for k in range(9)]
for k in range(9): bar(p, ring[k], ring[(k + 1) % 9], 6, IRON2 if k % 2 else IRON, 4)
for a, le in ((.4, 78), (1.15, 92), (1.8, 70), (3.6, 84)):
    d = (math.sin(a), math.cos(a)); n = (d[1], -d[0]); s0 = (X + d[0] * 22, Z + d[1] * 22); e = (X + d[0] * (22 + le), Z + d[1] * (22 + le)); bar(p, s0, e, 7, IRON, 5)
    for q in (6, 20): b = (e[0] - d[0] * q, e[1] - d[1] * q); bar(p, b, (b[0] + n[0] * 17, b[1] + n[1] * 17), 7, IRON2, 5)
L_.put(p, 'keys', "Night guard's keys", box=(12, 10, 1, 1)); none = L_.piece(); none.tri(none.v(X, 1, Z), none.v(X + 1, 1, Z), none.v(X, 1, Z + 1), IRON); L_.state('keys', 'taken', none)
L_.save("The night guard's corner", land='land.py', look_at=[13.5, 13.5], more=rows, when={'wake': [[0, 'pieces/keys', 'taken']]}, floor_tiles=8, actors=[dict(use='../boss', at=[12, 12], angle=0)], players=[dict(at=[13, 8], angle=1024)])
print(len(rows), 'pieces,', len(T), 'tiles')
