import json
from pathlib import Path
T = {(x, y): t for x, y, t in json.loads((Path(__file__).resolve().parent / 'ground.json').read_text())}
tile = lambda x, y: dict(T[x, y], high=T[x, y].get('high') or 0) if (x, y) in T else None
