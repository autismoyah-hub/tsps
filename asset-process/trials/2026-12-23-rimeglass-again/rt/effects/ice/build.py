"""The ice of Rimeglass: he drops, and the ground freezes and breaks: on EVERY tile that will be struck, and on no other, the ground takes on ice: one torn patch, two forms laid by turns (frost, frost2). It grows a jerk a tick
for five ticks (150 cycles) and at the last splits. Then `burst`: the ice of all nine goes up in slabs, rather to one side, and falls (54). LOW = 1 in params.py: the second form's, red."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
tau, S, C = math.tau, math.sin, math.cos
I0, I1, I2, I3, I4 = h(37,4,15), h(37,4,26), h(36,4,38), h(35,4,54), h(34,1,84)
try: from params import LOW
except ImportError: LOW = 0
if LOW: I0, I1, I2, I3, I4 = h(0,5,14), h(0,6,24), h(2,6,36), h(4,6,50), h(7,5,74)
def up_tri(f, a, b, c, col):
    A, B, D = (f.P[i] for i in (a, b, c)); f.tri(a, b, c, col) if (B[2]-A[2])*(D[0]-A[0]) - (B[0]-A[0])*(D[2]-A[2]) > 0 else f.tri(a, c, b, col)
def frost(name, seed):
    """a tile taking on ice: plates that shoot out from a seam, each to the tile's edge, one after another; dark cracks between them; needles stand up in the last tick"""
    R = random.Random(seed); f, g = Fx(), Rig(name); g.joint('floor', None, (0,0,0)); N = 9; a0 = R.random(); A = [tau * (k + a0 + R.uniform(-.24, .24)) / N for k in range(N)]; far = [min(66 / max(abs(S(a)), abs(C(a))), 80) * R.uniform(.72, 1.05) for a in A]; cx, cz = R.uniform(-12,12), R.uniform(-12,12)
    lag = [R.uniform(0, 26) for _ in range(N)]
    for k in range(N): g.joint(f'r{k}', 'floor', (cx, 0, cz))
    P = lambda a, r: (cx + (r * S(a) - cx) * 1., cz + (r * C(a) - cz) * 1.)
    f.apart = True
    for k in range(N):
        a, b = A[k], A[(k+1) % N] + (tau if k == N-1 else 0); m = (a + b) / 2; r1, r2 = far[k], far[(k+1) % N]; f.part('plate', f'r{k}').glow('plate', 16); c = [I2, I1, I3, I1, I2][R.randrange(5)]
        o = f.v(cx, 5, cz); p1 = f.v(*(lambda q: (q[0], 4, q[1]))(P(a + .05, r1 * .62))); p2 = f.v(*(lambda q: (q[0], 7, q[1]))(P(m, (r1 + r2) * .30))); p3 = f.v(*(lambda q: (q[0], 4, q[1]))(P(b - .05, r2 * .62))); q1 = f.v(*(lambda q: (q[0], 2, q[1]))(P(a + .08, r1))); q2 = f.v(*(lambda q: (q[0], 3, q[1]))(P(m, (r1 + r2) * .53))); q3 = f.v(*(lambda q: (q[0], 2, q[1]))(P(b - .08, r2 * .96)))
        for t, col in (((o, p1, p2), c), ((o, p2, p3), I1 if c != I1 else I0), ((p1, q1, q2), I3 if R.random() < .5 else I2), ((p1, q2, p2), I2), ((p2, q2, q3), I4 if R.random() < .45 else I3), ((p2, q3, p3), I2 if c != I2 else I1)): up_tri(f, *t, col)
    f.apart = False; T = []
    for i in range(6):
        a, q = tau * (i + R.random() * .7) / 6, R.uniform(14, 48); x, z = cx + q * S(a), cz + q * C(a); g.joint(f't{i}', 'floor', (x, 0, z)); f.part('needle', f't{i}').glow('needle', 30); f.tongue((x, 0, z), (x + R.uniform(-16,16), R.uniform(24, 46), z + R.uniform(-16,16)), R.uniform(6, 10), [I1, I3, I4], n=3, belly=.2); T.append(R.uniform(112, 132))
    step = curve((0, .08), (10, .44), (30, .48), (40, .66), (60, .70), (70, .84), (90, .87), (100, .96), (120, .98), (132, 1.03), (150, 1.05))
    def pose(t):
        p = {'plate.fade': curve((0, .8), (8, .08), (30, .05), (60, 0), (143, 0), (150, .5))(t)}
        for k in range(N): s = step(max(0, t - lag[k] * (1 if t < 120 else .3))); p[f'r{k}.scale'] = (s, 1, s); p[f'r{k}'] = (2.5 * S(t * 1.7 + k) if t > 124 else 0, 0, 2.5 * S(t * 1.9 + 2 * k) if t > 124 else 0); p[f'r{k}.move'] = (0, 3 + 2 * S(t * 2 + k) if t > 124 else 0, 0)
        for i, t0 in enumerate(T): u = max(0., min(1., (t - t0) / 10)); p[f't{i}.scale'] = (max(.02, u), max(.02, u), max(.02, u)); p[f't{i}.move'] = (0, 0 if u else -14, 0)
        p['needle.fade'] = curve((110, .8), (120, 0), (143, 0), (150, .5))(t); return p
    g.sampled(name, pose, 150, 3, loop=False); g.longer(name, 180); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)
frost('frost', 5); frost('frost2', 23)
# ---------------------------------------------------------------- burst: nine tiles of ice break and go up. One mass, heaviest toward him; slabs that stand, lean and fall; splinters and rime-smoke
R = random.Random(8); f, g = Fx(), Rig('burst'); g.joint('floor', None, (0,0,0)); SL, SP, SM = [], [], []
def slab(name, j, x, z, w, hh, yaw, lean, col):
    y = math.radians(yaw); ux, uz, vx, vz = C(y), S(y), -S(y), C(y); d = w * .34; pts = lambda k, u, ox=0, oz=0: [(x + ux*a*w*k + vx*b*d*k + ox, u, z + uz*a*w*k + vz*b*d*k + oz) for a, b in ((-1,-.6),(.2,-1),(1,-.3),(.8,.8),(-.7,1))]
    ox, oz = lean * vx * hh * .5, lean * vz * hh * .5; f.part('slab', j).glow('slab'); f.solid([pts(1., -10), pts(.96, hh*.45, ox*.4, oz*.4), pts(.42, hh, ox, oz)], [col, I3 if col != I3 else I2], bottom=False)
for i in range(18):                                                            # two slabs a tile, so that all nine are seen to break; the ones on his side stand tallest
    cx, cz = (i % 9 % 3 - 1) * 128, (i % 9 // 3 - 1) * 128; x, z = cx + R.uniform(-38, 38), cz + R.uniform(-38, 38); j = f's{i}'; g.joint(j, 'floor', (x, 0, z)); hh = R.uniform(98, 142) * (1.55 if cz > 60 else 1.1 if cz > -60 else .8) * (1.15 if i < 9 else .7); slab('s', j, x, z, R.uniform(42, 60) * (1 if i < 9 else .7), hh, R.uniform(0, 180), R.uniform(-.7, .7), (I1, I2, I0, I2)[i % 4]); SL.append((j, R.uniform(0, 5), R.uniform(-32, 32), R.uniform(-32, 32), R.uniform(18, 28)))
for i in range(26):
    a, r = R.uniform(0, tau), R.uniform(20, 160); x, z = r * S(a), r * C(a); j = f'p{i // 2}' if i % 2 else f'p{i // 2}'
    if i % 2 == 0: g.joint(j, 'floor', (x, 8, z)); SP.append((j, a, R.uniform(1.4, 4.4), R.uniform(5.0, 9.6), R.uniform(-14, 14)))
    f.part('splinter', j).glow('splinter'); f.tongue((x + (i % 2) * 14, 0, z), (x + (i % 2) * 14 + R.uniform(-9, 9), R.uniform(20, 40), z + R.uniform(-9, 9)), R.uniform(5, 9), [I2, I3, I4], n=3)
rise = curve((0, .5), (3, 1.02), (8, 1.1), (13, 1.0), (22, .92), (34, .42), (46, .06), (54, .03))
def pose(t):
    p = {'slab.fade': curve((34, 0), (50, 1))(t), 'splinter.fade': curve((26, 0), (40, 1))(t)}
    for j, d, px, rz, t1 in SL: u = max(0, t - d); k = curve((t1, 0), (t1 + 20, 1))(t); w = curve((0, .7), (6, 1.))(u); p[j + '.scale'] = (w, max(.03, rise(u)), w); p[j] = (px * k, 0, rz * k)
    for j, a, v, w, s in SP: p[j + '.move'] = (v * t * S(a), max(-6, w * t - .24 * t * t), v * t * C(a)); p[j] = (t * s, 0, t * s * .6)
    return p
g.sampled('burst', pose, 54, 2, loop=False); m = f.done(g); m.save('burst.bin'); g.write('clips/burst')
