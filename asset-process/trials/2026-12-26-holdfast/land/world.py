"""Holdfast: a bare back of rock and turf in the northern sea. The wind comes from the WEST (minus x) and has combed everything toward the east. Tiles; (0, 0) is the middle of the room."""
import math
W, H = 34, 24; MX, MY = W / 2, H / 2
def n1(x, y, s=0): return math.sin(x * 1.27 + s) * math.cos(y * 1.61 - s * .7) * .5 + math.sin(x * .53 - y * .71 + s * 1.9) * .5
def fbm(x, y, s=0): return .6 * n1(x, y, s) + .3 * n1(x * 2.1, y * 2.1, s + 3) + .1 * n1(x * 4.3, y * 4.3, s + 7)
def shore(a, b):
    """> 0 on land: how many tiles inside the coast"""
    r = math.hypot(a / 25., (b - .8 * math.sin(a * .16)) / 13.5); return (1 - r) * 13 + 1.6 * fbm(a * .35, b * .35, 2)
def skerry(a, b): return max((2.1 - math.hypot(a - x, (b - y) * 1.3) + .6 * n1(a, b, 5)) for x, y in ((-30, 7), (29, -9), (33, -5), (-26, -13)))
def high(a, b):
    d = shore(a, b)
    if d <= 0: return int(40 + 40 * n1(a * 2, b * 2)) if skerry(a, b) > .3 else 0
    up = 88 + 26 * min(6, d) * (.55 + .45 * max(0, -a / 16)) + 60 * math.exp(-((a + 17) / 7.) ** 2 - ((b - 4) / 7.) ** 2)
    up += 80 * fbm(a * .16, b * .42, 11) * min(1, d / 4)          # furrows along the wind
    flat = min(1, max(0, (math.hypot(a / 13, b / 8) - .75) * 2)); up += flat * 46 * fbm(a * .3, b * .5, 1)
    k = min(1, max(0, (math.hypot((a - 1.5) / 6.5, (b - 2) / 3.6) - .75) * 1.6)); k = k * k * (3 - 2 * k)      # where the Cowherd stands the ground is level: a shadow lies flat
    return int(up * k + 250 * (1 - k))
