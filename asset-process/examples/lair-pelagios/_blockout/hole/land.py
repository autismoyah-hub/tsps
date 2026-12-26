import math
def tile(x, y):
    dx, dy = x - 9.5, y - 9.5; r = math.hypot(dx, dy); t = {'rgb': '4a3a30', 'high': 0}
    if r > 13.2: t['high'] = 400
    if math.hypot(dx + .5, dy + .5) > 13: t['over'] = 576
    return t
