import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from world import *


def ground(a, b):
    """height at a corner"""
    if on_top(a, b):
        h = UP                                                      # FLAT where he fights: a ground mark is one flat model at his height, and any rise buries it
        if b < -11: h = UP - min(64, (-11 - b) * 8) + 18 * fbm(a, b)
        return h
    o = other_land(a, b)
    if o == 'main': return UP - 30 + 90 * fbm(a * .7, b * .7) + min(200, max(0, -22 - b) * 22)
    if o == 'stack': return int(UP * .86 + 50 * noise(a, b, 1.3))
    if o == 'skerry': return int(UP * .2 + 30 * noise(a, b, 1.5))
    d = min(dist(a, b, EDGE), dist(a, b, NECK))
    if d < .75: return int(UP * .46 + 70 * noise(a, b, 1.6))      # a ledge half way down
    return 0


GRASS = ('46601c', '4e6a1e', '587022', '3c5418', '5c6828', '667030')


def tile(x, y):
    a, b = x - MID, y - MID
    t = dict(high=8 * max(0, round(ground(a, b) / 8)))
    ca, cb = a + .5, b + .5
    corners = [ground(a + i, b + j) for i in (0, 1) for j in (0, 1)]
    if max(corners) < 8:                                             # one sea: the game's own water, darker only far out
        d = min(dist(ca, cb, EDGE), dist(ca, cb, NECK)) + 4.0 * fbm(ca * .6, cb * .6)
        t['over'] = 474 if d < 13 else 444
        t['rgb'] = '4a4a32'                                          # under the water, unseen: a blue here bled into the grass beside it
        return t
    n = fbm(ca * 1.1 + 3, cb * 1.1 - 2)
    if other_land(ca, cb) in ('stack', 'skerry'):
        t['rgb'] = '6a6450' if noise(ca, cb, 1.7) > .2 else '58523e' if noise(cb, ca, 1.2) > -.2 else '4a5424'
        return t
    if max(corners) - min(corners) > 120:                            # the face of the cliff
        t['rgb'] = '6a6050' if noise(ca, cb, 1.4) > .25 else '544c3e' if noise(cb, ca, 1.9) > -.2 else '403a30'
        return t
    edge = dist(ca, cb, EDGE) if inside(ca, cb, EDGE) else 9
    g = GRASS[int(max(0, min(5.99, 3 + 3.2 * fbm(ca * .9, cb * .9) + 1.2 * noise(ca, cb, 2.3))))]
    if edge < .7 + 1.0 * noise(ca, cb, 1.1): g = '746c4c' if noise(ca, cb, 2.0) > 0 else '625a40'          # salt-burnt rock at the lip
    if noise(ca + 7, cb - 3, .8) > .5: g = '6e5a32' if noise(ca, cb, 2.6) > 0 else '5c4c2c'          # bare earth in patches
    trail = abs(ca - (1.6 * math.sin(cb * .28) - .3 * cb * (cb < -4) * .1))
    if cb < 1.5 + 2 * noise(ca, cb, 1.7) and trail < .9 + .5 * noise(cb, ca, 2.2): g = '6a5834'            # the way visitors have worn, up the neck and dying out
    if math.hypot(ca + 1.5, cb - 3.5) < 2.6 + 1.3 * noise(ca, cb, 1.6): g = '5e5230' if noise(ca, cb, 2.9) > -.1 else '54482a'     # the one mark: where he has lain for an age
    t['rgb'] = g
    return t


def walk(x, y):
    a, b = x + .5 - MID, y + .5 - MID
    return on_top(a, b) and all(math.hypot(a - p, b - q) > 1.1 for p, q in HOLES)
