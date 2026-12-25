"""BLOWN. His breath catches you, and you are what he blows: glass closes round you from the feet up, one bubble with you in it, swells, trembles, and bursts. On the body of whoever was struck."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.fxstock import *
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
GLASS, PALE, GLINT = h(32, 4, 62), h(31, 3, 84), h(32, 1, 112)
Y, RX, RY, POP, T = 104, 82, 116, 40, 62


def save(f, g, name, pose, T, hold, loop=False): g.sampled(name, pose, T, hold, loop=loop); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


f, g = Fx(), Rig('burst'); rnd = random.Random(3); g.joint('floor', None, (0, 0, 0)); g.joint('bubble', 'floor', (0, 0, 0)); g.joint('flash', 'floor', (0, Y, 0))
f.part('bubble', 'bubble', priority=6).glow('bubble', 150); n, rows = 14, 8; f.apart = True
R = [[f.v(RX * sin(math.pi * j / rows) * sin(tau * k / n), Y - RY * cos(math.pi * j / rows), RX * sin(math.pi * j / rows) * cos(tau * k / n)) for k in range(n)] for j in range(1, rows)]; lo, hi = f.v(0, Y - RY, 0), f.v(0, Y + RY, 0); f.apart = False
f.fan(R[0], lo, GLASS); [f.between(p, q, GLASS if j < 4 else PALE, both=False) for j, (p, q) in enumerate(zip(R, R[1:]))]; f.fan(R[-1], hi, PALE)
def on(a, u, r=1.02): return (RX * r * sin(u * math.pi) * sin(a), Y - RY * r * cos(u * math.pi), RX * r * sin(u * math.pi) * cos(a))          # a place on the bubble: a round the player, u from the feet up
f.part('glint', 'bubble', priority=8).glow('glint', 30)          # the light of a window in it, on the upper left, toward every camera
for a0 in (0, tau / 3, 2 * tau / 3):
    for u0, u1, w in ((.60, .70, .34), (.72, .80, .30)):
        q = [f.v(*on(a0 + d * w - .25, u, 1.03), new=True) for d, u in ((-.5, u0), (.5, u0), (.5, u1), (-.5, u1))]; f.quad(*q, GLINT); f.quad(*q[::-1], GLINT)
bits = []; k = 0
for u0, u1, m in ((.12, .36, 4), (.38, .62, 5), (.64, .88, 4)):          # what it breaks into: pieces of itself
    for i in range(m):
        a = tau * (i + .3 * rnd.random()) / m; w = tau / m * rnd.uniform(.30, .44); nm = f's{k}'; c = on(a, (u0 + u1) / 2, 1); g.joint(nm, 'floor', c); f.part('shards', nm, priority=7).glow('shards', 40); k += 1
        P = [on(a - w * .5, u0, 1), on(a + w * .45, u0 + .03, 1), on(a + w * .2, u1, 1), on(a, (u0 + u1) / 2, 1.05)]; f.apart = True; v = [f.v(*p, new=True) for p in P]; o = [f.v(*(np.array(p) * [.95, 1, .95] + [0, 2, 0]), new=True) for p in P[:3]]; f.apart = False
        for x, y in ((0, 1), (1, 2), (2, 0)): f.tri(v[x], v[y], v[3], PALE if x else GLINT); f.quad(v[x], o[x], o[y], v[y], GLINT)
        f.tri(o[0], o[2], o[1], GLASS); s = rnd.uniform(1.8, 4.6); bits.append((nm, (s * sin(a), rnd.uniform(0, 3.4) + (u0 - .3) * 4, s * cos(a)), [rnd.uniform(-12, 12) for _ in range(3)], c[1]))
f.part('flash', 'flash', priority=9).glow('flash', 40); star(f, (0, Y, 0), 96, GLINT, core=.24)
def pose(t):
    if t < POP:
        up = curve((0, .12), (12, .92), (18, 1.03), (24, .98), (POP, 1.10))(t); wd = curve((0, .75), (10, .9), (18, .98), (POP, 1.12))(t); w = .03 * sin(t * .8) * (t > 14) * (1 + t / POP); p = {'bubble.scale': (wd + w, up - w, wd + w), 'bubble.fade': curve((0, -.1), (12, -.12), (POP - 8, 0), (POP, .12))(t), 'glint.fade': curve((0, .8), (12, 0))(t)}
    else: p = {'bubble.scale': (.02,) * 3, 'bubble.fade': 0, 'glint.fade': 1}
    q = t - POP
    for nm, (vx, vy, vz), (a, b, c), y in bits:
        if q < 0: p[nm + '.scale'] = (.02,) * 3; continue
        d = max(vy * q - .17 * q * q, 6 - y); p[nm + '.scale'] = (1, 1, 1); p[nm + '.move'] = (vx * q, d, vz * q); p[nm] = (a * q, b * q, c * q)
    s = curve((0, .5), (5, 1.05), (10, 1.15))(q); p['flash.scale'] = (s, s, s) if 0 <= q < 11 else (.02,) * 3; p['flash.fade'] = curve((2, 0), (10, .8))(q) if q >= 0 else 0; p['shards.fade'] = curve((10, 0), (T - POP - 2, 1))(q) if q >= 0 else 0; return p
save(f, g, 'burst', pose, T, 2)
