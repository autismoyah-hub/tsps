import json
from pathlib import Path
T = {(x, y): t for x, y, t in json.loads((Path(__file__).resolve().parent / 'ground.json').read_text())}
tile = lambda x, y: dict(T[x, y], high=T[x, y].get('high') or 0) if (x, y) in T else None
WET = {q for q, t in T.items() if t.get('over') == 155 and not t.get('shape')}
def walk(x, y): return (x, y) in T and (x, y) not in WET and T[x, y].get('over') not in (41, 36) and (x - 13) ** 2 + (y - 13) ** 2 < 100
U = {(x, y): t for x, y, t in json.loads((Path(__file__).resolve().parent / 'upper.json').read_text())}
upper = lambda x, y: U.get((x, y))
