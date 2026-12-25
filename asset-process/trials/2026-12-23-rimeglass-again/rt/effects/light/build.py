"""The light of Rimeglass: it breaks out of his windows. `ray`, a torn rag of it that flies to you (loop 24), and `flare`, where it strikes: a flash that falls to frost (44). LOW = 1 in params.py: the second form's, red."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
tau, S, C = math.tau, math.sin, math.cos
# ---------------------------------------------------------------- ray: in flight (loop 24). A torn rag of light, thickest behind its nose, every lick of it one tone, all of it flickering
try: from params import LOW
except ImportError: LOW = 0
W0, W1, W2, W3 = h(35,6,46), h(34,6,60), h(33,5,76), h(32,2,96)
if LOW: W0, W1, W2, W3 = h(1,7,36), h(3,7,48), h(5,7,60), h(8,6,80)
f, g = Fx(), Rig('ray'); g.joint('mid', None, (0,0,0)); R = random.Random(12); N = 8; Zs = [(-78, 5), (-58, 24), (-30, 33), (4, 25), (40, 15)]
for i in range(len(Zs)): g.joint(f'k{i}', 'mid', (0, 0, Zs[i][0]))
rr = [[R.uniform(.7, 1.2) for _ in range(N)] for _ in Zs]; f.apart = True; ring = []
for i, (z, rad) in enumerate(Zs): f.part('skin', f'k{i}').glow('skin', 24); ring.append([f.v(rad * rr[i][k] * C(tau*k/N), rad * .8 * rr[i][k] * S(tau*k/N), z) for k in range(N)])
f.apart = False
tone = [(W1, W2, W3, W1, W2, W0, W2, W1)[k] for k in range(N)]
for a, b in zip(ring, ring[1:]): f.between(a, b, lambda k: tone[k], both=False)
f.fan(ring[0], f.v(0, 0, -96), W3)
for k in range(N):
    a = tau * (k + .5) / N; L = R.uniform(44, 128); j = f'l{k}'; g.joint(j, 'mid', (0, 0, 40)); f.part('lick', j).glow('skin', 24); f.tongue((13*C(a), 11*S(a), 34), (R.uniform(16,34)*C(a), R.uniform(12,26)*S(a) , 40 + L), R.uniform(8, 13), [tone[k]]*3, n=3, bend=(6*S(a*3), 5*C(a*2), 0), belly=.25)
def pose(t):
    p = {}
    for i in range(len(Zs)): q = 1 + .13 * S(tau * t / 24 + i * 1.5) + .07 * S(tau * t / 12 + i); p[f'k{i}.scale'] = (q, 2 - q, 1); p[f'k{i}.move'] = (3 * S(tau * t / 24 + i), 3 * C(tau * t / 12 + i), 0)
    for k in range(N): q = 1 + .32 * S(tau * t / 12 + k * 2.2) + .12 * S(tau * t / 24 + k); p[f'l{k}.scale'] = (1, 1, q); p[f'l{k}'] = (6 * S(tau * t / 24 + k * 1.3), 7 * C(tau * t / 12 + k), 0)
    return p
g.sampled('ray', pose, 24, 2, loop=True); m = f.done(g); m.save('ray.bin'); g.write('clips/ray')
# ---------------------------------------------------------------- flare: it strikes. One mass of light on the near side that stands up, curls over and comes apart into frost; 44 cycles
f, g = Fx(), Rig('flare'); g.joint('floor', None, (0,0,0)); R = random.Random(31); TG, FR = [], []
for i in range(9):
    a = -math.pi / 2 + R.uniform(-1.5, 1.5) if i < 6 else R.uniform(0, tau); r = R.uniform(10, 48); x, z = r * C(a), r * S(a) - 18; j = f't{i}'; g.joint(j, 'floor', (x, 40, z)); hh = R.uniform(110, 176) if i < 6 else R.uniform(60, 100); f.part('light', j).glow('light', 10); f.tongue((x, 24, z), (x + 26 * C(a) + R.uniform(-14,14), 40 + hh, z + 30 * S(a)), R.uniform(22, 34), [(W1, W2, W3), (W0, W1, W2), (W2, W3, W3)][i % 3], n=5, bend=(R.uniform(-14,14), 0, -16), belly=.3); TG.append((j, R.uniform(0, 4), R.uniform(-26, 26), R.uniform(-24, 24)))
for i in range(26):
    a = R.uniform(0, tau); j = f'f{i // 2}'
    if i % 2 == 0: g.joint(j, 'floor', (0, 90, -10)); FR.append((j, a, R.uniform(.9, 3.1), R.uniform(1.2, 5.4), R.uniform(-15, 15)))
    f.part('frost', j).glow('frost', 16); x, y, z = R.uniform(-16,16), 90 + R.uniform(-18,18), -10 + R.uniform(-16,16); f.tongue((x, y, z), (x + R.uniform(-12,12), y + R.uniform(10,20), z + R.uniform(-12,12)), R.uniform(4, 7), [W1, W2, W3], n=3)
def pose(t):
    p = {'light.fade': curve((14, 0), (30, 1))(t), 'frost.fade': curve((26, 0), (43, 1))(t)}; up = curve((0, .55), (4, 1.12), (9, 1.), (16, .74), (30, .2))
    for j, d, a, b in TG: u = max(0, t - d); k = curve((8, 0), (30, 1))(t); p[j + '.scale'] = (curve((0, .7), (5, 1.1), (30, .5))(u), max(.04, up(u)), curve((0, .7), (5, 1.1), (30, .5))(u)); p[j] = (a * k, 0, b * k)
    for j, a, v, w, s in FR: p[j + '.move'] = (v * t * C(a), max(-84, w * t - .16 * t * t), v * t * S(a)); p[j] = (t * s, 0, t * s * .7)
    return p
g.sampled('flare', pose, 44, 2, loop=False); m = f.done(g); m.save('flare.bin'); g.write('clips/flare')
