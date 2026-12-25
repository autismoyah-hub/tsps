"""Rimeglass's place, a sketch on the game's own ground: the inner yard of the snow-bound fortress (map 2920, 3946, plane 0), walls, snow, windows and all as the game has them. Ours: him. Two ice-covered boulders of the game's own by the north wall, where he slept.
python build.py -> ground.json, upper.json, ensemble.json. The tiles count from the yard's south-west: x = dx + 14, y = dy + 14 for (dx, dy) from the donor's middle."""
import json; from pathlib import Path
from osrskit import ground
D = Path(__file__).resolve().parent; AT = (2920, 3946, 0); CX, CY = 14, 14
T, U, L = ground.place(AT, 31)
rows = [dict(use=q[0], at=[q[1] + CX, q[2] + CY], rot=q[4], shape=q[3], **({'plane': 1} if q[5] else {})) for q in L]
rows += [dict(use=5038, at=[15, 12], rot=1, shape=10), dict(use=5039, at=[6, 11], rot=0, shape=10)]
json.dump([[x + CX, y + CY, t] for (x, y), t in T.items()], open(D / 'ground.json', 'w')); json.dump([[x + CX, y + CY, t] for (x, y), t in U.items()], open(D / 'upper.json', 'w'))
json.dump(dict(name="Rimeglass's yard", room=[27, 27], land='land.py', floor_tiles=9, look_at=[10.5, 9.5], pieces=rows, actors=[dict(use='../rt', at=[8, 8], angle=0)], players=[dict(at=[10, 5], angle=1024)], real=[2920, 3946, 0]), open(D / 'ensemble.json', 'w'), indent=0)
print(len(L), 'pieces of the donor')
