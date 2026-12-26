"""Lays the pieces and writes ensemble.json. Few kinds, in clumps, the south-east of the meadow and the middle of the bed left bare."""
import json, random
from world import *
r = random.Random(11); P, used = [], set()
def put(i, x, y, rot=0, shape=None, w=1, h=1):
    P.append({'use': i, 'at': [x, y], 'rot': rot, **({'shape': shape} if shape is not None else {})})
    if shape != 22: used.update((x + a, y + b) for a in range(w) for b in range(h))
FERRY, LAND = (11, 9), (13, 2)
put('../patient-ferry', *FERRY, w=3, h=2)
put('landing', *LAND, rot=0, w=2, h=5)
HOGS = [((7, 11), 1700, 'idle', 0), ((15, 7), 420, 'walk', 10), ((4, 13), 900, 'idle', 60)]
stand = {(x + i, y + j) for (x, y), *_ in HOGS for i in range(2) for j in range(2)} | {(x, y) for x in range(9, 16) for y in range(6, 9)}
# willows that lost their river: a clump on the north bank, one alone, one cut by the edge
for x, y in ((15, 14), (17, 13), (18, 15), (3, 5), (-3, 19), (25, 11)): put(10819, x, y, r.randrange(4), w=2, h=2)
put(1286, 21, 11, 1, w=1, h=1)
# reeds, still in the two lines where the edge of the water was, thick in three places
RE = (5539, 5540, 5541, 5541)
for x in range(-8, 36):
    for y in range(-8, 30):
        d = shore(x + .5, y + .5); q = n1(x*.55, y*.55, 3)
        if (-1.0 < d < .5 or .05 < pool(x + .5, y + .5) < .5 and x > 20) and q > (.12 if d > -1 else -.3) and r.random() < .75 and (x, y) not in used | stand: put(r.choice(RE), x, y, r.randrange(4))
# stones where the river dropped them
for x, y in ((1, 13), (24, 4), (25, 4)):
    if (x, y) not in used | stand: put(r.choice((10790, 10791)), x, y, r.randrange(4))
# a field's fence on the south bank, cut by the edge
for x in range(-6, 6): put(23849, x, 1, 1, 0) if x != 1 else None
# what lies on the ground: gravel in the bed, tufts and leaves in the grass, in patches
for x in range(-8, 36):
    for y in range(-8, 30):
        d = shore(x + .5, y + .5); q = fbm(x*.3, y*.3, 8)
        if (x, y) in used or pool(x + .5, y + .5) < .3: continue
        if d < 0 and q > .12 and r.random() < .5: put(r.choice((325, 325, 4734, 4733)), x, y, r.randrange(4), 22)
        elif 0 <= d < 2 and r.random() < .3: put(r.choice((325, 326)), x, y, r.randrange(4), 22)
        elif d >= 2 and q > .12 and r.random() < .55: put(r.choice((4735, 4736, 4737, 4738)), x, y, r.randrange(4), 22)
A = [{'use': '../wading-hog', 'at': list(at), 'angle': an, 'clip': c, 'start': st} for at, an, c, st in HOGS]
json.dump(dict(name='Tallwater Ford', kind='outdoors', room=[W, H], land='land.py', pieces=P, actors=A, players=[{'at': [14, 9], 'angle': 1100}], look_at=[12.5, 9.5], real=[3239, 3252, 0], real_name='River Lum'), open('ensemble.json', 'w')); print(len(P), 'pieces')
