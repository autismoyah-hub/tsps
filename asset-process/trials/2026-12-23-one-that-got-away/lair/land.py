import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from world import *
def tile(x, y):
    """the boards of the inn a step above the sea; the sea dark, darker the farther off, and heaving"""
    if inn(x, y): return dict(rgb='4a3a28', over=305 if min(x-X0, X1-x, y-Y0, Y1-y) < 2 else BOARDS, high=UP)          # a border of other boards, two wide, along the walls
    d = out_of(x+.5, y+.5); h = UP if X0 <= x <= X1+1 and Y0 <= y <= Y1+1 else int(round(swell(x, y)/8))*8
    return dict(rgb='16242e', over=618 if d < 5 else 621 if d < 19 else 624, high=h)
