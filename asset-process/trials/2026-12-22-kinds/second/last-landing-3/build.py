"""The last landing on a real place: a nameless river cave of the game (map 1256, 9502, plane 0) is the donor of ground, cliff and dressing, as a real set is of armour. Ours: what is cleared, the lamps, the boat, the eyes, what happens."""
import json, math, sys, random
from pathlib import Path
from osrskit import ground
from osrskit.asset import game
RIVER, MUD, BANK = 290, 214, 104; D = Path(__file__).resolve().parent; AT = (1256, 9502, 0); C = 13
T, U, L = ground.place(AT, 27, ('egg', 'bloodsplatter', 'waterlily', 'fungus')); nm = game().names('obj')
solid = lambda i, sh: sh in (10, 11)
size = lambda i, r: (lambda s: s if r % 2 == 0 else s[::-1])(game().obj(i)['size'])
def near(i, x, y, sh, r, k):          # how near to the middle does it stand
    a, b = size(i, r) if solid(i, sh) else (1, 1); return min(((x + p) ** 2 + (y + q) ** 2) ** .5 for p in range(a) for q in range(b))
gone = [q for q in L if not q[5] and solid(q[0], q[3]) and near(*q) < 7.5]; rows = [dict(use=q[0], at=[q[1] + C, q[2] + C], rot=q[4], shape=q[3], **({'plane': 1} if q[5] else {})) for q in L if q not in gone]
bare = lambda q: 'stalagmite' in nm[q[0]] and not q[5] and ((q[1] > 5 and -2.5 < q[2] < 7.5) or (-3 < q[1] < 3 and q[2] > 8) or (q[1] < -10 and -2 < q[2] < 8))          # dripstone in groves with bare cliff between them, not a fringe
rows = [p for q, p in zip([q for q in L if q not in gone], rows) if not bare(q)]
for k, t in T.items():
    if t.get('over') == 155: t['over'] = RIVER          # darker than the ground: what floats on it is the light
    elif any(T.get((k[0] + i, k[1] + j), {}).get('over') in (155, RIVER) for i in (-1, 0, 1) for j in (-1, 0, 1)) and 'over' not in t: t['under'] = MUD
ground.bank(T, RIVER, BANK)          # the land stands a step above the water
print(len(L), 'pieces of the donor;', len(gone), 'cleared from the middle:', sorted({nm[g[0]] for g in gone}))
OURS = json.loads((D / 'ours.json').read_text()); own = {tuple(p['at']) for p in OURS}; rows = [p for p in rows if p.get('plane') or p['shape'] not in (10, 11) or tuple(p['at']) not in own] + OURS          # two that start on one tile share a clip
WHEN = {'special': [[0, 'lamps', 'low'], [20, 'dead', 'stand'], [30, 'eyes', 'open'], [150, 'eyes', 'shut'], [180, 'dead', 'down'], [210, 'lamps', None], [560, 'eyes', None], [560, 'dead', None]], 'death': [[0, 'lamps', None], [0, 'dead', 'stand'], [0, 'eyes', 'open'], [120, 'eyes', 'shut'], [210, 'lamps', 'away'], [240, 'dead', 'down']]}
json.dump([[x + C, y + C, t] for (x, y), t in T.items()], open(D / 'ground.json', 'w')); json.dump([[x + C, y + C, t] for (x, y), t in U.items()], open(D / 'upper.json', 'w')); json.dump(dict(name='The last landing', room=[27, 27], land='land.py', floor_tiles=9, look_at=[13.5, 13.5], pieces=rows, when=WHEN, actors=[dict(use='../../../../../frozen/v33/examples/ferryman', at=[11, 11], angle=0)], players=[dict(at=[13, 8], angle=1024)]), open(D / 'ensemble.json', 'w'))
if 'map' in sys.argv:
    for y in range(26, -27, -1): print(f'{y:4d} ' + ''.join('W' if (t := T.get((x, y), {})).get('over') == 155 and not t.get('shape') else '#' if t.get('over') in (41, 36) and not t.get('shape') else ' ' if not t else '.' for x in range(-26, 27)))
