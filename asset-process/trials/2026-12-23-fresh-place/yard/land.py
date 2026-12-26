"""The ground round the yard: mottled grass, a trodden floor of loam inside the fence, a worn path out of the gate, loam dark round the mould."""
import math
W, H = 9, 8
def n(x, y): return math.sin(x * .73 + y * .41) + math.sin(x * .29 - y * .83 + 2) + .6 * math.sin(x * 1.7 + y * 1.3)
def tile(x, y):
    path = y < 0 and abs(x - (4.5 + 1.3 * math.sin(y * .28)) ) <= 1.1
    if 0 <= x < W and 0 <= y < H:
        near = math.hypot(x - 4.6, y - 3.6)
        c = '49361f' if near < 2.2 else '57431f' if n(x * 1.7, y * 1.7) > .5 else '513c22'
        if x < 3 and y >= 5: return {'rgb': c, 'over': 31, 'high': 0}          # flags under the furnace
        if x in (4, 5) and y < 2: return {'rgb': c, 'over': '5a4526', 'high': 0}          # the way in, trodden bare
        return {'rgb': c, 'high': 0}
    if path: return {'rgb': '6b5530', 'over': '5f4b29', 'high': 0}
    v = n(x * .55, y * .55)
    c = '3a5418' if v < -.7 else '47641c' if v < .2 else '52701f' if v < 1.1 else '5f6b24'
    far = max(0, max(-x - 5, x - W - 5, y - H - 4, -y - 9))
    return {'rgb': c, 'high': max(0, int(far * 9 + 10 * n(x * .3, y * .3) * min(1, far)) // 8 * 8)}
