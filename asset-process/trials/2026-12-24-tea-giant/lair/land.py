"""The hill under the table: grass, falling away in steps on three sides and climbing to the north. The table's top is level; its legs are far below."""
import math, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from osrskit import ground
X0, X1, Y0, Y1 = 3, 24, 3, 21          # the table's top: its corners
H0 = 720


def off(x, y): return max(X0 - x, x - X1, Y0 - y, y - Y1, 0) if (X0 <= x <= X1 or Y0 <= y <= Y1) else math.hypot(max(X0 - x, x - X1, 0), max(Y0 - y, y - Y1, 0))


def step(d): return max(0, math.ceil((d - 2.2) / 3.))          # which terrace


def high(x, y):
    d = off(x, y)
    if d <= 0: return H0
    n = step(d); north = max(0, min(1, (y - 14) / 12.)); k = -56 * n * (1 - north) + 44 * n * north
    return max(0, int(round((H0 - 330 + k) / 8)) * 8)


tile, tufts = ground.yard(lambda x, y: False, 'grey', 'green', tufted=.25, high=high, keep=lambda x, y: off(x + .5, y + .5) > 1.2)
_tile = tile


def tile(x, y):          # in the shadow of the table nothing grows
    t = _tile(x, y)
    if t and any(0 < off(x + a, y + b) < 1.6 for a in (0, 1) for b in (0, 1)): t = {k: v for k, v in t.items() if k in ('high',)} | {'under': 34, 'over': 89, 'shape': 0, 'turn': 0}
    return t
