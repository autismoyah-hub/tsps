import json, math, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D))
from world import FIGHT, RAD, H
T = {(x, y): t for x, y, t in json.loads((D / 'ground.json').read_text())}; U = {(x, y): t for x, y, t in json.loads((D / 'upper.json').read_text())}
tile = lambda x, y: dict(T[x, y], high=T[x, y].get('high') or 0) if (x, y) in T else None
upper = lambda x, y: U.get((x, y))
def floor(x, y): return (x, y) in T and math.hypot(x + .5 - FIGHT[0], y + .5 - FIGHT[1]) < RAD
walk = floor
