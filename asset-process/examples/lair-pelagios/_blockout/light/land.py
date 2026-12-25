import math
def tile(x, y):
    dx, dy = x - 9.5, y - 9.5; r = math.hypot(dx, dy); t = {'rgb': '24363c' if r > 9.5 else '3a4548', 'high': 80}
    if r > 10: t['high'] = 60 + 70 * math.sin(x * .5) * math.cos(y * .43) + max(0, r - 14) * 16
    return t
