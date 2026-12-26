"""Snig's Weir: a nameless stretch of Mort Myre (3470, 3390, plane 0) as it lies, its middle cleared and trodden level.
Ours in it: his catch basket by where he squats, and a line of weir stakes with traps standing in the pool behind."""
import json, math, random, sys
from pathlib import Path
import numpy as np
from osrskit import ground
D = Path(__file__).resolve().parent; AT = (3470, 3390, 0); C = 13
T, U, L = ground.place(AT, 27)
FX, FY0, FY1 = 7, -7, 3                                        # the floor one fights on, in tiles from the middle
inside = lambda x, y: abs(x) <= FX and FY0 <= y <= FY1
rows = [dict(use=i, at=[x + C, y + C], rot=r, shape=sh) for i, x, y, sh, r, k in L if not k and not (inside(x, y) and sh in (9, 10, 11)) and abs(x) <= 26 and abs(y) <= 26]
void = {k for k, t in T.items() if t.get('high') is None}
while void:
    done = set()
    for k in sorted(void):
        n = [T[k[0] + i, k[1] + j]['high'] for i in (-1, 0, 1) for j in (-1, 0, 1) if (k[0] + i, k[1] + j) in T and (k[0] + i, k[1] + j) not in void]
        if n: T[k]['high'] = round(sum(n) / len(n) / 8) * 8; done.add(k)
    if not done: break
    void -= done
level = [(x, y) for x in range(-FX, FX + 2) for y in range(FY0, FY1 + 2) if (x, y) in T]
H = round(np.median([T[k]['high'] for k in level if not T[k].get('over')]) / 8) * 8
H0 = {k: t['high'] for k, t in T.items()}
for k in T:
    d = max(0, abs(k[0]) - FX - .5) ** 2 + max(0, FY0 - k[1], k[1] - FY1 - 1) ** 2; w = min(1., math.sqrt(d) / 4)
    T[k]['high'] = round((H * (1 - w) + H0[k] * w) / 8) * 8
    if inside(*k) and T[k].get('over'): T[k] = {'under': 53, 'high': T[k]['high']}          # no water under his feet
# trodden mud and silt in patches, so the floor is not one green sheet; litter of the fen in clumps round its edge
R = random.Random(7)
for (cx, cy), r, u in (((-1, -2), 2.4, 62), ((1, 0), 1.8, 62), ((-5, 2), 2.0, 93), ((5, -4), 2.6, 93), ((4, 2), 1.5, 62), ((-4, -6), 1.8, 93), ((2, -6), 1.3, 62), ((-7, -2), 1.6, 62)):
    for k, t in T.items():
        if math.hypot(k[0] - cx, k[1] - cy) < r + R.uniform(-.7, .7) and not t.get('over'): t['under'] = u
# his staging: old boards from the weir stakes down to where the catch basket stands (mud patches alone blend away into the green)
for x in range(-2, 0):
    for y in range(-4, 5):
        if (x, y) in T and not (x == -3 and y in (-4, 4)) and not (x == 0 and y == -4): T[x, y] = dict(T[x, y], over=26, shape=0, turn=0)
rows = [q for q in rows if not (tuple(q['at']) in ((3, 8), (22, 14), (5, 15)))]
taken = {tuple(q['at']) for q in rows} | {(3, 8), (22, 14), (5, 15)}
for cx, cy, n in ((-6, -5, 7), (-7, 2, 6), (6, 2, 7), (7, -3, 5), (-3, 3, 4), (4, -7, 5), (-2, -6, 3), (2, 4, 4)):
    for j in range(n):
        x, y = cx + R.choice((-1, 0, 0, 1)), cy + R.choice((-1, 0, 0, 1))
        u, turn = R.choice((3549, 1272, 3548, 3549, 1273)), R.randrange(4)
        if (x + C, y + C) not in taken: taken.add((x + C, y + C)); rows.append(dict(use=u, at=[x + C, y + C], rot=turn, shape=22))
json.dump([[x + C, y + C, t] for (x, y), t in T.items()], open(D / 'ground.json', 'w'))
(D / 'land.py').write_text("""import json
from pathlib import Path
T = {(x, y): t for x, y, t in json.loads((Path(__file__).resolve().parent / 'ground.json').read_text())}
tile = lambda x, y: dict(T[x, y], high=T[x, y].get('high') or 0) if (x, y) in T else None
""")

import os; os.chdir(D)
from osrskit.lair import Lair
from osrskit.colour import hsl as h
tau = math.tau
L_ = Lair(27, light=(20, 20))
WICK = [h(7, 4, 30), h(8, 4, 44), h(7, 4, 52)]; EEL, EELB = h(10, 2, 14), h(9, 3, 46); WOOD = [h(5, 3, 20), h(5, 3, 28)]


def centre(tx, ty): return (tx + .5 - 13.5) * 128, (ty + .5 - 13.5) * 128          # the lair's own space: from the middle of the room


def basket(eels):
    p = L_.piece(); x, z = centre(12, 10)
    p.turned((x, 0, z), [(0, 30), (8, 38), (44, 46), (58, 44), (52, 38), (40, 34)], [WICK[0], WICK[1], WICK[2], WICK[0], h(6, 3, 10)], n=10)
    for k in range(eels):
        a = tau * k / eels + .4; r = 26
        path = [(x + 6 * math.cos(a), 44, z + 6 * math.sin(a)), (x + r * math.cos(a + .5), 66 + 4 * (k % 2), z + r * math.sin(a + .5)),
                (x + 52 * math.cos(a + .9), 46, z + 52 * math.sin(a + .9)), (x + 56 * math.cos(a + 1.3), 16, z + 56 * math.sin(a + 1.3))]
        p.rope(path[:3], 8, EEL, n=5); p.rope(path[2:], 5, EEL, n=4); p.turned((path[0][0], path[0][1] - 8, path[0][2]), [(0, 4), (6, 10), (12, 8), (16, 2)], EELB, n=6)
    return p


L_.put(basket(5), 'catch', "Snig's catch", box=(12, 10, 1, 1))
L_.state('catch', 'taken', basket(4))
# the weir: stakes across the pool behind him, two traps lashed to them
p = L_.piece()
for k in range(9):
    x, z = centre(8 + k, 18); z += 18 * math.sin(k * 1.7); hh = 110 + 30 * math.sin(k * 2.9)
    p.turned((x, -30, z), [(0, 11), (hh + 30, 8), (hh + 38, 2)], WOOD[k % 2], n=6)
for k, (tx, ang) in enumerate(((10, .4), (15, -.5))):
    x, z = centre(tx, 17); ax, az = math.cos(ang), math.sin(ang)
    R = [(-60, 6), (-44, 14), (-14, 22), (14, 30), (44, 36), (60, 40)]
    ring = [p.ring((x + ax * a, 34, z + az * a), r, r, 8, axis=(ax, 0, az)) for a, r in R]
    p.cap(ring[0], WICK[0])
    for i, (a_, b_) in enumerate(zip(ring, ring[1:])): p.between(a_, b_, WICK[i % 2 + (i > 2)], both=True)
L_.put(p, 'weir', 'Eel stakes', box=(8, 17, 9, 2))
# old traps thrown down and stakes knocked in along the two sides of the floor, outside where one walks


def heap(tx, ty, turn, name):
    p = L_.piece(); x, z = centre(tx, ty)
    for k, (dx, dz, a, y) in enumerate(((0, 0, turn, 22), (46, 40, turn + 1.3, 20), (8, 16, turn + .5, 52))):
        ax, az = math.cos(a), math.sin(a)
        ring = [p.ring((x + dx + ax * q, y, z + dz + az * q), r, r, 8, axis=(ax, 0, az)) for q, r in ((-48, 5), (-34, 13), (-8, 20), (20, 27), (44, 31))]
        p.cap(ring[0], WICK[0])
        for i, (a_, b_) in enumerate(zip(ring, ring[1:])): p.between(a_, b_, WICK[(i + k) % 3], both=True)
    for k in range(3):
        sx, sz = x - 70 + 62 * k, z + 60 * math.sin(k * 2.3 + turn); hh = 74 + 26 * math.sin(k * 3.7 + turn)
        p.turned((sx, -20, sz), [(0, 9), (hh + 20, 7), (hh + 28, 2)], WOOD[k % 2], n=6)
    L_.put(p, name, 'Old eel traps', box=(tx, ty, 1, 1))


heap(3, 8, .7, 'heapa'); heap(22, 14, 2.4, 'heapb'); heap(5, 15, 4.0, 'heapc')
L_.save("Snig's Weir", land='land.py', look_at=[13.5, 13.0], more=rows, when={'wake': [[0, 'pieces/catch', 'taken']]}, floor_tiles=9,
        actors=[dict(use='../boss', at=[12, 12], angle=0)], players=[dict(at=[13, 7], angle=1024)])
print(len(rows), 'pieces,', len(T), 'tiles, floor height', H)
