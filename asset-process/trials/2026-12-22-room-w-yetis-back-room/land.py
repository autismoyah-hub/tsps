"""The showing's world: snow about the house, a trodden way from the door, the mountain rising behind. The line-up replaces all of it by its one field."""
import math
W, H = 8, 7


def tile(x, y):
    if 0 <= x < W and 0 <= y < H: return {'rgb': 'c9ced6', 'over': 4, 'high': 0}
    far = max(0, y - (H + 3)) * 1.0 + max(0, -4 - x) * .9 + max(0, x - (W + 8)) * .5
    rise = int(far * 46 + 26 * math.sin(x * .9 + y * .4) * min(1, far))
    rise = max(0, min(1500, rise // 8 * 8))
    if rise > 560: rgb = 'e4e8ee'
    elif rise > 260: rgb = '77706a'
    else: rgb = 'c9ced6'
    if x in (3, 4) and y < 0: rgb = '8a8478'
    return {'rgb': rgb, 'high': rise}
