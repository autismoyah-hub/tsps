import json, random, sys; sys.path.insert(0, '.')
from world import *
r = random.Random(7); P = []; used = set()
STAND = [(x['at'][0] + 1, x['at'][1] + 1) for x in json.load(open('actors.json'))] if len(sys.argv) > 1 else []
def ok(x, y, s=1, d=1.4, free=True): return all(shore(x + i - MX, y + j - MY) > d for i in (0, s) for j in (0, s)) and all((x + i, y + j) not in used for i in range(s) for j in range(s)) and not (free and keep(x, y))
def keep(x, y): return any(abs(x + .5 - a) < rx and abs(y + .5 - b) < ry for a, b, rx, ry in KEEP)
KEEP = json.load(open('keep.json')) if len(sys.argv) > 1 else [(17, 11, 7, 4)]
def put(i, x, y, s=1, rot=0, shape=None): P.append({'use': i, 'at': [x, y], 'rot': rot, **({'shape': shape} if shape is not None else {})}); used.update((x + a, y + b) for a in range(s) for b in range(s))
for x, y in ((6, 15), (24, 19), (-3, 6), (31, 6), (12, 21)):                 # the game's own windswept tree, all turned alike
    if ok(x, y, 2): put(18137, x, y, 2, 1)
for k in range(400):
    x, y = r.randrange(-8, W + 9), r.randrange(-3, H + 3); a, b = x - MX, y - MY; q = fbm(a * .12, b * .9, 4)
    if not ok(x, y, 2, 1.2): continue
    if q < -.3 and r.random() < .5: put(4606, x, y, 2, r.randrange(4))
for x in range(-9, W + 9):
    for y in range(-4, H + 4):
        a, b = x - MX, y - MY; q = fbm(a * .12, b * .9, 4) + .25 * fbm(a * .5, b * .9, 9)
        if not ok(x, y, 1, 1.0, False) or any(abs(x + .5 - a_) < 2 and abs(y + .5 - b_) < 1.6 for a_, b_ in STAND): continue
        if q > .02 and r.random() < .42: put(r.choice(('tuft-a', 'tuft-b', 'tuft-c')), x, y)
        elif q < -.2 and r.random() < .22: put(4607 if r.random() < .4 else 4340, x, y, 1, r.randrange(4), 22)
        elif r.random() < .07: put(4340, x, y, 1, r.randrange(4), 22)
json.dump(dict(name='Holdfast', kind='outdoors', room=[W, H], land='land.py', pieces=P, actors=json.load(open('actors.json')) if len(sys.argv) > 1 else [], players=[], look_at=[MX, MY], real=[2530, 3755, 0], real_name='Waterbirth Island'), open('ensemble.json', 'w')); print(len(P), 'pieces')
