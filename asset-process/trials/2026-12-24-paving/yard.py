"""Old Leaven's yard laid the game's way (compare.png, above in the middle). In a lair of your own: these lines in build.py, the last two in land.py."""
import math
from osrskit import ground
MID = 13


def paved(x, y):
    """a court with a crooked edge and three roads out of it, three tiles wide: grass comes in between them, inside the wall, so that the cut edge runs through the picture"""
    a, b = x - MID, y - MID; return max(abs(a), abs(b), .72 * (abs(a) + abs(b))) <= 6.4 + 1.1 * math.sin(a * .9 + b * .7) or abs(a) <= 1 and b < 0 or abs(b + 1) <= 1 or abs(a) <= 5 and 0 < b < 10


STANDS = set()          # the south-west tiles of your own things: no worn earth under them
tile, rows = ground.yard(paved, 'falador', 'green', keep=lambda x, y: (x, y) not in STANDS)
if __name__ == '__main__': print(len(rows), 'pieces for L.save(more=rows); tile goes into land.py')
