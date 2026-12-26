"""Long pale grass combed flat one way (+x, east), two tiles by two, after paint/wind-grass.png. Clips: `lie` the sign and the blow (as things/tuft), `stand` the minute without wind."""
import math, random
from osrskit.mass import Mass
from osrskit.rig import Rig
from osrskit.colour import hsl as h
R = random.Random(5); TOP = [h(8, 3, 66), h(8, 3, 58), h(9, 3, 52), h(9, 3, 60)]; SIDE = [h(9, 3, 44), h(9, 3, 38), h(10, 3, 34)]
p = Mass(5); g = Rig('sward'); g.joint('root', None, (0, 0, 0)); ROW = [-104, -62, -20, 22, 62]
for i, x in enumerate(ROW): g.joint(f'r{i}', 'root', (x, 0, 0))
for i, x in enumerate(ROW):
    p.part(f'r{i}', f'r{i}'); n = (4, 5, 5, 5, 4)[i]
    for k in range(n):
        z = (k - (n - 1) / 2) * (190 / 4.6) + R.uniform(-13, 13) + (12 if i % 2 else -8); a = x + R.uniform(-14, 14); f = 1 - .32 * abs(z) / 105; L = R.uniform(100, 150) * (.8 + .2 * f); H = R.uniform(27, 44) * f * (.8 if i in (0, 4) else 1); w = R.uniform(13, 19); s = R.uniform(-14, 14); t, u = R.choice(TOP), R.choice(SIDE)
        q = [(0, 0, w * .5, 3), (L * .2, H * .72, w, 6), (L * .55, H * 1.0, w * .8, 6), (L, H * R.uniform(.55, .85), 1.2, 1)]
        p.solid([[(a + d, up - 1, z + s * d / L - b), (a + d, up + r, z + s * d / L), (a + d, up - 1, z + s * d / L + b)] for d, up, b, r in q], lambda b, sd, t=t, u=u: h(10, 3, 30) if b == 0 and sd == 2 else u if sd == 2 or b == 0 else t, bottom=False, top=False)
g.pins(p); m = p.finish(g.numbers()); m.save('model.bin'); print(len(m.F), 'faces')
def lie(t):
    out = {}
    for i in range(len(ROW)):
        d = i * 4; u = max(0, t - d); a = 9 * min(1, u / 14) if u < 90 else 9 + 9 * min(1, (u - 90) / 8) if u < 135 else 18 * max(0, 1 - (u - 135) / 45) ** 1.5
        a += 3.5 * math.sin(u * .9 + i) if 12 < u < 90 else 4.5 * math.sin(u * 1.7 + i * 2) if 90 <= u < 135 else 2 * math.sin(u * .25) * max(0, 1 - (u - 175) / 60) if 175 < u < 235 else 0
        out[f'r{i}'] = (0, 0, a)
    return out
g.sampled('lie', lie, 240, 5, loop=False)
g.sampled('stand', lambda t: {f'r{i}': (0, 0, -46 * min(1, t / 80)) for i in range(len(ROW))}, 120, 6, loop=False, loop_frames=1)
g.write('clips')
