import json
from pathlib import Path
D = Path(__file__).resolve().parent
T = {(x, y): t for x, y, t in json.loads((D / 'ground.json').read_text())}; U = {(x, y): t for x, y, t in json.loads((D / 'upper.json').read_text())}
tile = lambda x, y: dict(T[x, y], high=T[x, y].get('high') or 0) if (x, y) in T else None
upper = lambda x, y: U.get((x, y))
def walk(x, y):
    """the yard inside the walls: from x 4 to 17, y 5 to 12, and the arms before and behind"""
    return (4 <= x <= 17 and 5 <= y <= 12) or (6 <= x <= 15 and 4 <= y <= 15 and not (x in (6,15) and y > 13)) or (7 <= x <= 14 and 1 <= y <= 15)
