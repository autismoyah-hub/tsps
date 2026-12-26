"""Holdfast, a slice of the lee side: poor grass over rock, worn to earth where people go, the sea on the east. The wind comes from the west (small x)."""
import math
W, H = 26, 22
def n(x, y): return math.sin(x * .73 + y * .41) + math.sin(x * .29 - y * .83 + 2) + .6 * math.sin(x * 1.7 + y * 1.3)
def shore(y): return 23.2 + 1.3 * math.sin(y * .33 + 1) + .5 * math.sin(y * .9)
PATH = [[(15, -8), (15.4, 0), (14.6, 5.5), (15, 9), (14, 13), (15.2, 17.5), (15, 21)], [(15, 9), (18.3, 9.8), (21.5, 9.2), (24, 9)], [(14.4, 5.4), (13, 5.4)], [(14.1, 13.2), (12.2, 13.4)]]
def off(x, y):
    b = 99
    for L in PATH:
        for (a, c), (d, e) in zip(L, L[1:]):
            t = max(0, min(1, ((x + .5 - a) * (d - a) + (y + .5 - c) * (e - c)) / ((d - a) ** 2 + (e - c) ** 2 + 1e-9))); b = min(b, math.hypot(x + .5 - a - t * (d - a), y + .5 - c - t * (e - c)))
    return b
def high(x, y):
    s = shore(y)
    if x > s + .2: return -40
    if x > s - 2: return max(0, int((s - x) * 14) // 8 * 8)
    v = 30 + max(0, 5 - x) * 13 + 7 * n(x * .4, y * .4) + max(0, y - 19) * 6
    for (a, b, c, d) in FLAT:
        if a <= x <= c and b <= y <= d: return 32
    return max(8, int(v) // 8 * 8)
FLAT = []
def tile(x, y):
    s = shore(y); h = high(x, y)
    if x >= s: return {'rgb': '3a3a2c', 'over': 5, 'high': -40 if x > s + 1 else 0}
    if x > s - 1.6: return {'rgb': '4a463c', 'high': h}
    p = off(x, y)
    if p < .95: return {'rgb': '4a4030', 'over': '4e432c', 'high': h}
    v = n(x * .5, y * .5); bare = x < 4 and v < .2
    c = '4a4a3c' if bare else '3c4524' if v < -.8 else '474f2a' if v < .4 else '525630'
    return {'rgb': c, 'high': h}
