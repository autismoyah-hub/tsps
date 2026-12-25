import json, math, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D))
from world import FIGHT, RAD, WATER, X, Y0, Y1
T = {(x, y): t for x, y, t in json.loads((D / 'ground.json').read_text())}; U = {(x, y): t for x, y, t in json.loads((D / 'upper.json').read_text())}
tile = lambda x, y: dict(T[x, y], high=T[x, y].get('high') or 0) if (x, y) in T else None
upper = lambda x, y: U.get((x, y))
def floor(x, y): return (x, y) in T and T[x, y].get('over') != WATER and math.hypot(x + .5 - FIGHT[0], y + .5 - FIGHT[1]) < RAD and all((T.get((x + i, y + j), {}).get('high') or 0) == 176 for i in (0, 1) for j in (0, 1))
def walk(x, y): return floor(x, y) or x in X and 14 < y < 32
