"""The ground: a flat floor in a ring of wall, high in the mountains: snow outside, climbing into rock."""
import math

ROOM = 31
MID = ROOM / 2
FLOOR_R = 9.45                       # where a player may go, in tiles from the middle


def ground(a, b):
    """height at (a east, b north) tiles from the middle"""
    d = math.hypot(a, b)
    if d < 13.6 or (abs(a) < 2.2 and b < 0 and d < 30): return 0
    h = min(1.0, (d - 13.6) / 9) * 330 + 34 * math.sin(a * .55 + b * .23) + 24 * math.sin(b * .8 - a * .31)
    return max(0, h)


def tile(x, y):
    a, b = x - MID, y - MID; d = math.hypot(a + .5, b + .5)
    t = dict(high=ground(a, b))
    if d < 9.8: t['rgb'] = '1b1917'
    elif d < 12.6: t['rgb'] = '100d0b'
    elif abs(a + .5) < 2 and b < 0: t['rgb'] = '22242a'                      # trodden snow on the way up
    elif d < 14.2: t['rgb'] = '15181e'
    elif d < 19: t['rgb'] = '141820' if (int(a * 3.1) + int(b * 1.7)) % 5 else '0f1116'
    else: t['rgb'] = '0b0d11'
    return t


def walk(x, y):
    a, b = x + .5 - MID, y + .5 - MID
    return math.hypot(a, b) < FLOOR_R or (abs(a) < 1.3 and -22 < b < -8)
