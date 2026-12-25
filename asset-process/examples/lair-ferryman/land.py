"""The ground: his greater kin lies 128 over the water; black water round it to the foot of the cave wall; rock above."""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from world import outline, offset, inside, UP
MID = 13.5; O = [tuple(q) for q in offset(outline(2), -.85)]; FAR = 21.4
def ground(a, b): return UP if inside(a, b, O) or abs(a) < 1.2 and -30 < b < -8 else 0 if math.hypot(a, b) < FAR or abs(a) < 7.2 and -31 < b < 0 else 660 + 26 * math.sin(a * .7 + b * .3) + 20 * math.sin(b * .9 - a * .2)
def tile(x, y):
    a, b = x - MID, y - MID; t = dict(high=ground(a, b)); d = math.hypot(a + .5, b + .5)
    t['rgb'] = '070907' if d > FAR - 1 else '0a0c0b'
    return t
def walk(x, y):
    """where a player may go: the hide up to its hem, not into the two mounds, and the tail"""
    a, b = x + .5 - MID, y + .5 - MID; return inside(a, b, O) and all(math.hypot(a - s * 3.75, b - 7.95) > 2.3 for s in (1, -1)) and all(math.hypot(a - x_, b - y_) > .7 for x_, y_ in ((2.75, -7.9), (-2.85, -7.3), (-2.35, -9.1), (2.3, -9.3))) or abs(a) < 1.2 and -28 < b < -8
