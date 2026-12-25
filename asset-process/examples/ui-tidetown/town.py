"""The town in section: five houses on a quay that steps down into the sea, and the water over it. Every mark is a well or a rectangle."""
from osrskit.ui import *

W, H, LOT, HW, HH = 468, 142, 93, 74, 42
GROUND = [56, 74, 92, 110, 128]                      # where each house stands; the water drops one step a house
NAMES = ['Fish stall', 'Alehouse', 'Smithy', 'Chapel', 'Counting house']


def R(x, y, w, h, c, **k): return (x, y, Rect(w, h, c, **k))


def wall(x, y, w, h, kind): return [(x + 1, y + 1, w - 2, h - 2, Well(kind)), R(x, y, w, h, 'frame', filled=False)]


def gable(cx, top, half, h, fill, ridge):
    """A roof as stepped rows, outlined black: the game's stone lining under a see-through colour, so it has grain; courses every 4; a lit left slope."""
    rows = h // 2; out = []; grain = []; tint = []
    for r in range(rows):
        a = max(3, round(half * (r + 1) / rows)); y = top + 2 * r
        out.append(R(cx - a - 1, y - (r == 0), 2 * a + 2, 2 + (r == 0), 'frame')); grain.append((cx - a, y, 2 * a, 2, Well('light'))); tint += [R(cx - a, y, 2 * a, 2, fill, see=75), R(cx - a, y, 2, 2, ridge)]
        if r % 2: tint.append(R(cx - a + 2, y + 1, 2 * a - 2, 1, 'frame', see=150))
    return out + grain + tint + [R(cx - half - 1, top + 2 * rows, 2 * half + 2, 1, 'frame')]


def window(x, y, lit, name, w=7, h=8):
    """A window that is dark until the house is dry."""
    return [R(x, y, w, h, 'frame'), R(x + 1, y + 1, w - 2, h - 2, 'gold', name=name, hidden=not lit), R(x + w // 2, y + 1, 1, h - 2, 'frame')]


def door(x, y, w=9, h=13): return [R(x, y, w, h, 'frame'), R(x + 1, y + 1, w - 2, h - 1, 'umber'), R(x + w - 3, y + h // 2, 1, 2, 'khaki')]


def sign(x, y, icon): return [(x, y, Icon(icon))]


def stall(lit):
    p = [R(13, 21, 3, 21, 'brown'), R(58, 21, 3, 21, 'brown'), R(16, 24, 42, 10, 'near_black')]
    p += wall(10, 30, 54, 12, 'plain') + [R(11, 31, 52, 1, 'khaki')]
    for i in range(7): p += [R(9 + 8 * i, 17, 8, 7, 'parchment' if i % 2 else 'maroon'), R(10 + 8 * i, 24, 6, 2, 'parchment' if i % 2 else 'maroon')]
    p += [R(9, 16, 56, 1, 'frame'), R(9, 20, 56, 4, 'frame', see=200)] + [R(64, 22, 2, 20, 'brown'), R(60, 21, 9, 1, 'frame')] + sign(57, 20, 1474)
    p += [R(20, 27, 6, 3, 'light_grey', name='catch0', hidden=not lit), R(29, 28, 6, 2, 'sky', name='catch1', hidden=not lit), R(46, 26, 3, 4, 'gold', name='lit0', hidden=not lit)]
    return p


def alehouse(lit):
    p = wall(12, 19, 50, 23, 'beige') + [R(13, 29, 48, 2, 'brown'), R(36, 20, 2, 9, 'brown')] + gable(37, 3, 32, 16, 'dark_brown', 'khaki') + [R(13, 20, 48, 2, 'frame', see=130)]
    p += [R(50, 4, 7, 9, 'frame'), R(51, 5, 5, 8, 'khaki')] + door(32, 29) + window(18, 32, lit, 'lit1a', 9, 7) + window(48, 32, lit, 'lit1b', 9, 7) + window(20, 21, lit, 'lit1c') + window(47, 21, lit, 'lit1d')
    p += [R(52, 1, 4, 3, 'light_grey', name='ale0', hidden=not lit), R(56, 0, 5, 2, 'grey', name='ale1', hidden=not lit)]
    p += [R(62, 23, 4, 1, 'frame')] + sign(59, 24, 1479)
    return p


def smithy(lit):
    p = [R(46, 10, 14, 16, 'frame'), R(47, 11, 12, 14, 'maroon'), R(45, 7, 16, 4, 'frame'), R(46, 8, 14, 2, 'khaki')]
    for n, y in enumerate((15, 20)): p += [R(47, y, 12, 1, 'umber'), R(51 + 4 * (n % 2), y - 4, 1, 4, 'umber')]
    p += wall(10, 24, 54, 18, 'beige') + [R(11, 25, 52, 2, 'frame', see=130)] + gable(34, 14, 29, 10, 'maroon', 'dark_red')
    p += [R(14, 28, 26, 14, 'frame'), R(16, 34, 22, 8, 'deep_orange', name='forge', hidden=not lit), R(21, 31, 6, 5, 'gold', name='flame', hidden=not lit), R(31, 32, 4, 4, 'deep_orange', name='flame2', hidden=not lit),
          R(21, 36, 13, 2, 'near_black'), R(25, 38, 5, 4, 'near_black')] + sign(45, 27, 1458)
    p += [R(x, y, w, h, c, name=f'smoke{i}', hidden=not lit) for i, (x, y, w, h, c) in enumerate(((52, 3, 4, 3, 'light_grey'), (56, 1, 5, 3, 'grey'), (62, 0, 6, 2, 'mid_grey')))]
    return p


def chapel(lit):
    p = wall(25, 24, 41, 18, 'light') + gable(46, 14, 23, 10, 'mid_grey', 'silver') + [R(26, 25, 39, 2, 'frame', see=130)]
    p += wall(8, 17, 19, 25, 'light') + gable(17, 4, 11, 14, 'mid_grey', 'silver') + [R(9, 19, 17, 2, 'frame', see=130)] + [R(16, -1, 2, 6, 'khaki'), R(14, 1, 6, 2, 'khaki')]
    p += window(14, 21, lit, 'lit3a', 7, 10) + window(33, 28, lit, 'lit3b', 7, 10) + window(52, 28, lit, 'lit3c', 7, 10) + door(13, 32, 9, 10) + sign(39, 25, 1472)
    return p


def counting(lit):
    p = wall(10, 22, 54, 17, 'beige') + gable(37, 6, 32, 14, 'olive', 'khaki') + [R(6, 20, 62, 3, 'frame'), R(7, 21, 60, 1, 'khaki')]
    for x in (13, 24, 46, 57): p += [R(x, 23, 5, 16, 'frame'), R(x + 1, 23, 3, 16, 'parchment')]
    p += [R(30, 25, 14, 14, 'frame'), R(31, 26, 12, 13, 'dark_brown'), R(37, 26, 1, 13, 'frame'), R(34, 32, 2, 2, 'gold', name='lit4', hidden=not lit)]
    p += wall(6, 38, 62, 4, 'plain') + sign(30, 8, 1453)
    return p


HOUSES = [stall, alehouse, smithy, chapel, counting]


def quay(i):
    """The stone the house stands on, down to the sea bed."""
    x, g = LOT * i, GROUND[i]; w = LOT + 3 * (i == 4); h = H - g
    p = [(x, g, w, h, Well('plain')), R(x, g, w, 1, 'frame'), R(x, g + 1, w, 3, 'khaki'), R(x, g + 4, w, 1, 'frame')]
    for n, y in enumerate(range(g + 11, H, 9)):
        p += [R(x + 1, y, w - 1, 1, 'dark_rule')] + [R(x + q, y - 8, 1, 8, 'dark_rule') for q in range(14 + 16 * (n % 2), w - 4, 32)]
    if i: p += [R(x, GROUND[i - 1], 1, H - GROUND[i - 1], 'frame'), R(x - 1, GROUND[i - 1] + 3, 1, g - GROUND[i - 1] - 3, 'khaki')]
    return p


def weed(x, base, tall):
    """A strand of weed standing on a ledge: short steps left and right."""
    return [R(x + (k // 2) % 2, base - 3 * k - 3, 2, 3, 'olive' if k % 2 else 'green', see=120) for k in range(tall)] + [R(x - 3 + 6 * (k % 2), base - 3 * k - 5, 3, 2, 'green', see=150) for k in range(1, tall - 1)]


def fish(x, y, left=True):
    """A small fish, seven by five."""
    a = lambda q, w: x + q if left else x + 9 - q - w
    return [R(a(0, 2), y + 1, 2, 2, 'light_grey', see=110), R(a(2, 4), y, 4, 4, 'light_grey', see=110), R(a(6, 1), y + 1, 1, 2, 'light_grey', see=110), R(a(7, 2), y, 2, 4, 'light_grey', see=130), R(a(1, 1), y + 1, 1, 1, 'frame')]


def level(n, f):
    """Where the water stands with n houses dry and the part f of the next one's goods in."""
    a = GROUND[n - 1]; b = GROUND[n] if n < 5 else H - 4
    return a + round((b - a) * f)


def town(n, f, count='', preview=None, was=None, cheer=False):
    """n houses dry; f of the next house's goods are in; count: the words under its name; preview: the line drawn at another part: where the water would fall to, or where it stood."""
    y = level(n, f); parts = [(0, 0, W, H, Well('dark')), R(0, 0, W, H, 'deep_teal', see=200), R(0, 0, W, H, 'deep_teal', see=200), R(0, 0, W, H, 'teal', see=225)]
    for gx, gy, k in ((318, 36, 1), (333, 29, 0), (424, 44, 1)):          # gulls: two arched wings, the far one smaller
        for q, up, w in (((0, 1, 1), (1, 0, 2), (3, 1, 1), (4, 2, 1), (5, 1, 1), (6, 0, 2), (8, 1, 1)) if k else ((0, 1, 1), (1, 0, 1), (2, 1, 1), (3, 0, 1), (4, 1, 1))): parts.append(R(gx + q, gy + up, w, 1, 'light_grey'))
    for i in range(5): parts += quay(i)
    for x, i, t in ((9, 0, 9), (84, 0, 6), (101, 1, 5), (178, 1, 4), (196, 2, 4), (270, 2, 3), (288, 3, 3), (452, 4, 3)): parts += weed(x, H if i < 3 else H - 1, t)
    for i in range(5): parts.append((LOT * i + (LOT - HW) // 2, GROUND[i] - HH, Place(HW, HH, HOUSES[i](i < n))))
    water = [R(0, 0, W, H, 'teal', see=200), R(0, 9, W, H, 'teal', see=210), R(0, 30, W, H, 'deep_teal', see=200)]
    water += [R(x, (x // 13) % 2, 13, 1, 'sky', see=60) for x in range(0, W, 13)] + [R(x + 3, (x // 13) % 2 - 1, 5, 1, 'ice') for x in range(26, W, 65)]
    water += [R(x, q, w, 1, 'ice', see=130) for x, q, w in ((20, 4, 9), (78, 9, 6), (131, 3, 7), (186, 12, 10), (240, 6, 8), (297, 15, 6), (331, 4, 11), (389, 9, 7), (432, 5, 9), (55, 24, 7), (210, 30, 9), (360, 27, 8), (110, 40, 6), (440, 36, 10))]
    water += fish(38, 44) + fish(52, 52) + fish(150, 34, False) + fish(336, 56) + fish(352, 34, False)
    parts.append((0, y, Place(W, H, water, name='tide')))
    at = level(n, preview) if preview is not None else y
    parts.append((LOT * n + 3 if n < 5 else 0, at, Place(LOT - 6, 1, [R(x, 0, 5, 1, 'yellow') for x in range(0, LOT - 6, 9)], name='mark', hidden=preview is None or abs(at - y) < 2)))
    old = level(n, was) if was is not None else y
    parts.append((LOT * n + 3 if n < 5 else 0, old, Place(LOT - 6, 1, [R(x, 0, 3, 1, 'light_grey') for x in range(0, LOT - 6, 6)], name='was', hidden=was is None or abs(old - y) < 2)))
    for i, t in enumerate(NAMES):
        x = LOT * i; kind = 'dry' if i < n else 'next' if i == n else 'deep'
        parts.append((x, 1, LOT, 13, Swap(f'name{i}', {k: Label(t, 'p11', c) for k, c in (('dry', 'white'), ('next', 'orange'), ('deep', 'grey'))}, kind)))
        if i: parts.append((x, 14, LOT, 13, Label(count if i == n else '', 'p11', 'yellow', room='66 of 66 in', name=f'count{i}', hidden=i != n)))
    stars = []                                      # round the house that has just come up
    for x, y, c in ((2, 8, 'yellow'), (14, -2, 'white'), (68, 1, 'yellow'), (78, 17, 'white'), (0, 29, 'white')):
        stars += [R(x + 3, y, 1, 7, c), R(x, y + 3, 7, 1, c), R(x + 2, y + 2, 3, 3, c)]
    parts.append((LOT * 2 + 3, GROUND[2] - HH - 3, Place(86, 40, stars, name='cheer', hidden=not cheer)))
    parts += [R(0, 0, W, H, 'bevel_dark', filled=False), R(1, 1, W - 2, H - 2, 'bevel_light', filled=False)]
    return Place(W, H, parts)
