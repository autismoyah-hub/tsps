"""The ground: a stone quay in a harbour town, the sea beyond it to the north and east, a path up to the door."""
import math

W, H = 8, 8
QUAY, SEA_N, SEA_E = 32, 12, 13          # height of the land; the first water tile to the north and to the east


def noise(x, y):
    return (math.sin(x * 2.3 + y * 1.7) + math.sin(x * .9 - y * 2.9)) / 2


def tile(x, y):
    if 0 <= x < W and 0 <= y < H:
        return {'over': 4, 'rgb': '4a3a28', 'high': QUAY}
    if y >= SEA_N or x >= SEA_E:
        return {'over': 447, 'high': 0}
    if y == SEA_N - 1 or x == SEA_E - 1:                      # the quay's edge, dropping to the water
        return {'over': '3c3a34', 'rgb': '4a463c', 'high': QUAY}
    out = {'high': QUAY, 'rgb': '3f5a1c' if noise(x, y) > -.35 else '4a5a20'}
    if y >= H + 1 or x >= W + 1:
        out['over'] = 337                                     # the quay is laid in great stones
    elif (x == 4 and -6 <= y < 0) or (-7 <= y <= -6 and -30 <= x <= SEA_E - 2):
        out['over'] = 11                                      # cobbles: the path from the door and the street
    elif -1 <= x <= W and -1 <= y <= H:
        out['rgb'] = '5c5446' if noise(x, y) > -.2 else '544c3e'          # trodden grit round the shed
    return out
