"""The ground: the salt stands 128 over the brine; the hall is a round pit in the dark. Bare (unpainted) under our own floor and water."""
import math

MID = 10.5; U = 76


def ground(a, b):
    d = math.hypot(a, b)
    if d < 9.3 or (abs(a) < 1.7 and -30 < b < 0): return U
    if d < 17.6: return 0
    return 560 + 24 * math.sin(a * .7 + b * .3) + 20 * math.sin(b * .9 - a * .2)


def tile(x, y):
    a, b = x - MID, y - MID; d = max(math.hypot(a + i, b + j) for i in (0, 1) for j in (0, 1)); t = {'high': ground(a, b)}
    if d > 17.2: t['rgb'] = '070a0a'
    return t
