"""A tuft of island grass, always bent a little to the east (+x). Clip `lie`: the sign of the gust, 330 cycles: down in half a second, trembling for three ticks, flat in the blow, up again."""
import math
from osrskit.mass import Mass
from osrskit.rig import Rig
from osrskit.colour import hsl as h
G1, G2, G3 = h(11, 3, 40), h(10, 3, 50), h(12, 3, 31)
p = Mass(3); B = [(-14, 6, 52, 7, G1), (8, -10, 60, 7, G2), (22, 10, 44, 6, G1), (-2, 18, 38, 6, G3), (-24, -12, 36, 6, G3), (4, 4, 66, 7, G2)]
g = Rig('tuft'); g.joint('root', None, (0, 0, 0))
for i, (x, b, hi, w, c) in enumerate(B):
    n = f'b{i}'; g.joint(n, 'root', (x, 0, b)); p.part(n, n); lean = 10
    p.body((x, 0, b), [(0, w, w * .8), (hi * .45, w * .8, w * .6), (hi * .8, w * .5, w * .4), (hi, 1.2, 1.2)], 4, c, 0, lean=(lean, 0), bottom=False, top=c)
g.pins(p); m = p.finish(g.numbers()); m.save('model.bin'); print(len(m.F), 'faces')
def lie(t):
    out = {}
    for i in range(len(B)):
        d = i * 2.3; u = max(0, t - d)
        a = 48 * min(1, u / 14) ** .8 if u < 90 else 48 + 30 * min(1, (u - 90) / 8) if u < 135 else 78 * max(0, 1 - (u - 135) / 40) ** 1.5
        a += (5 * math.sin(u * .9 + i) if 12 < u < 90 else 7 * math.sin(u * 1.7 + i * 2) if 90 <= u < 135 else 3 * math.sin(u * .25) * max(0, 1 - (u - 175) / 60) if 175 < u < 235 else 0)
        out[f'b{i}'] = (0, 0, a)
    return out
g.sampled('lie', lie, 240, 5, loop=False) if 'loop' in g.sampled.__code__.co_varnames else g.sampled('lie', lie, 240, 5)
def rise(t):          # the minute without wind: every blade stands up straight, and then hardly moves
    k = min(1, t / 60); return {f'b{i}': (0, 0, -10 * k + 0) for i in range(len(B))}
g.sampled('stand', rise, 120, 6, loop=False, loop_frames=1)
g.write('clips')
