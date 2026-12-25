"""The seep: the warning of the Ferryman's fall. The river comes up through the ground where he will lie: a puddle on EVERY tile that will be struck and on no other, so the edge is a tile's edge.
WHERE is said within a quarter of the first tick, when it has more than half its tile; WHEN by its creeping on, a jerk a tick (30 cycles), and by the tongues of water that stand up in the last. Four forms."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
tau = math.tau; WET, WET2, DEEP, EYE, GLINT = h(9, 2, 17), h(9, 2, 12), h(30, 2, 8), h(31, 2, 20), h(32, 1, 60)
COLD, COLDL, COLDD, FOAM = h(30, 5, 38), h(30, 4, 56), h(31, 5, 22), h(29, 3, 88)
def one(name, seed, late):
    """River water comes up through the ground: one torn puddle in the river's own colour. It creeps out over the tile in jerks, one a tick; its lip is pale and broken; at the last tick it stands up in five tongues."""
    R = random.Random(seed); f, g = Fx(), Rig(name); g.joint('floor', None, (0, 0, 0)); N = 11; w = [R.uniform(.62, 1.06) for _ in range(N)]; far = [min(66 / max(abs(math.sin(tau * k / N)), abs(math.cos(tau * k / N))), 78) * w[k] for k in range(N)]; cx, cz = R.uniform(-9, 9), R.uniform(-9, 9); at = lambda k, q: (cx * (1 - q) + q * far[k % N] * math.sin(tau * k / N), cz * (1 - q) + q * far[k % N] * math.cos(tau * k / N))
    # each side of the puddle has a joint of its own: they do not go out together
    for k in range(N): g.joint(f'r{k}', 'floor', (cx, 0, cz))
    f.glow('pool', 20); f.apart = True; mid = {}; rim = {}; lip = {}
    f.part('pool', 'floor'); m0 = f.v(cx, 4, cz)
    for k in range(N): f.part('pool', f'r{k}'); mid[k] = f.v(*[(x, 5, z) for x, z in [at(k, .5)]][0]); rim[k] = f.v(*[(x, 4, z) for x, z in [at(k, .86)]][0]); lip[k] = f.v(*[(x, 2, z) for x, z in [at(k, 1.0)]][0])
    f.apart = False; up = lambda a, b, c, col: f.tri(a, b, c, col) if (lambda A, B, C: (B[2] - A[2]) * (C[0] - A[0]) - (B[0] - A[0]) * (C[2] - A[2]) > 0)(*(f.P[i] for i in (a, b, c))) else f.tri(a, c, b, col)
    for k in range(N):
        j = (k + 1) % N; up(m0, mid[k], mid[j], COLDD); c = COLD if k % 3 else COLDL; up(mid[k], rim[k], rim[j], c); up(mid[k], rim[j], mid[j], COLD if k % 2 else COLDD); e = FOAM if R.random() < .5 else COLDL; up(rim[k], lip[k], lip[j], e); up(rim[k], lip[j], rim[j], e if R.random() < .6 else COLD)
    T = []
    for i in range(5):
        a, q = tau * (i + R.random() * .8) / 5, R.uniform(.25, .7); x, z = cx + q * 52 * math.sin(a), cz + q * 52 * math.cos(a); g.joint(f't{i}', 'floor', (x, 0, z)); f.part('tongue', f't{i}').glow(f't{i}', 30); H = R.uniform(26, 52); f.tongue((x, 0, z), (x + R.uniform(-9, 9), H, z + R.uniform(-9, 9)), R.uniform(7, 12), [COLD, COLDL, FOAM], n=4, belly=.3); T.append((R.uniform(82, 96), R.uniform(9, 14)))
    lag = [R.uniform(0, 9) for _ in range(N)]; step = curve((0, .1), (12, .60), (30, .64), (42, .80), (60, .83), (72, .95), (90, .97), (100, 1.0), (120, 1.04))
    def pose(t):
        p = {'pool.fade': curve((0, .8), (8, .1), (30, .08), (60, 0), (112, 0), (120, .6))(t)}
        for k in range(N): s = step(max(0, t - lag[k])) + .025 * math.sin(t * .35 + k * 2.1); p[f'r{k}.scale'] = (s, 1, s)
        for i, (t0, per) in enumerate(T): u = max(0, min(1, (t - t0) / 16)); s = u * (1 + .2 * math.sin(tau * (t - t0) / per)); p[f't{i}.scale'] = (max(.02, .5 + .5 * u) if u else .02, max(.02, s), max(.02, .5 + .5 * u) if u else .02); p[f't{i}.fade'] = .9 if u == 0 else curve((112, 0), (120, .7))(t); p[f't{i}.move'] = (0, -12 if u == 0 else 0, 0)
        return p
    g.sampled(name, pose, 120, 3, loop=False); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)
one('seep', 5, 0); one('seep2', 11, 7); one('seep3', 17, 3); one('seep4', 29, 10)
