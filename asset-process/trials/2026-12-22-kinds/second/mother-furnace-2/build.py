"""The Mother Furnace on a real place: a nameless cave of red rock with lava along one wall (map 2668, 8867, plane 0) is the donor of ground, cliff and dressing. Ours, ONE piece, from the old lair: the fire that has a face. Until he takes his breath nothing of ours is to be seen: she sleeps under the lava. Then she stands up out of it and roars;
when he dies she comes once more, sinks and goes out."""
import json
from pathlib import Path
from osrskit import ground
from osrskit.asset import game
D = Path(__file__).resolve().parent; AT = (2668, 8867, 0); C = 13; LAVA = 18; STEP = 72
T, U, L = ground.place(AT, 27, ('egg', 'corpse', 'exit', 'rubium')); nm = game().names('obj')
solid = lambda q: q[3] in (10, 11) and not q[5]
M = (8, 5)          # where in the lava she stands up, from his middle
def near(q): a, b = game().obj(q[0])['size']; return min(((q[1] + p) ** 2 + (q[2] + r) ** 2) ** .5 for p in range(a) for r in range(b))
gone = [q for q in L if solid(q) and (near(q) < 7)]
ground.bank(T, LAVA, STEP, humps=0)
rows = [dict(use=q[0], at=[q[1] + C, q[2] + C], rot=q[4], shape=q[3], **({'plane': 1} if q[5] else {})) for q in L if q not in gone]
OURS = [dict(use='fire', at=[M[0] + C, M[1] + C], rot=0, shape=10)]; own = {tuple(p['at']) for p in OURS}; rows = [p for p in rows if p.get('plane') or p['shape'] not in (10, 11) or tuple(p['at']) not in own] + OURS
print(len(L), 'pieces of the donor;', len(gone), 'cleared:', sorted({nm[g[0]] for g in gone}))
WHEN = {'special': [[0, 'fire', 'roar'], [180, 'fire', None]], 'death': [[0, 'fire', 'dying'], [240, 'fire', None]]}
out = lambda n, S: json.dump([[x + C, y + C, t] for (x, y), t in S.items()], open(D / n, 'w'))
out('ground.json', T); out('upper.json', U); json.dump(dict(name='The Mother Furnace', room=[27, 27], land='land.py', floor_tiles=9, look_at=[13.5, 13.5], pieces=rows, when=WHEN, actors=[dict(use='D:/work/asset-unified/projects/osrs-assets/unified/trials/2026-12-22-whole-gaffer/boss', at=[11, 11], angle=0)], players=[dict(at=[13, 8], angle=1024)]), open(D / 'ensemble.json', 'w'))
