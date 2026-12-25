import math
def tile(x, y):
    dx, dy = x - 9.5, y - 9.5; r = math.hypot(dx, dy); t = {'rgb': '3c3436' if r < 10 else '26302e', 'high': 24}
    if r > 12: t['high'] = 24 + (r - 12) * 30 + 40 * math.sin(x * .7 + y * .4)
    return t
