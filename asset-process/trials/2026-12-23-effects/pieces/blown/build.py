"""BLOWN (second form). His breath catches you, and you are what he blows: glass closes round you from the feet up, one bubble with you in it, swells, trembles, and breaks into itself. One thing, one paint, one glass from beginning to end.
On the body of whoever was struck."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
GLASS, GLINT = h(32, 3, 70), h(31, 2, 100)
Y, RX, RY, POP, T, N, M, SEE = 106, 80, 112, 38, 66, 16, 9, 168          # N round, M from the feet up; how much one sees through it
rnd = random.Random(4)


def save(f, g, name, pose, T, hold, loop=False): g.sampled(name, pose, T, hold, loop=loop); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


def at(k, j): u = math.pi * j / M; r = RX * sin(u) ** .92 * (1 + .05 * cos(u)); a = tau * k / N; return (r * sin(a), Y - RY * cos(u), r * cos(a))
def tone(k, j): return GLINT if j in (5, 6) and k % N in (1, 6, 7, 12) or j == 6 and k % N in (2, 13) else GLASS          # the light of a window, wherever one stands
SKIN = {}          # corners shared inside one skin only: the outside and the inside each have their own light
def cell(f, k, j, who):
    for side in (0, 1):
        q = []
        for x, y in ((k, j), (k + 1, j), (k + 1, j + 1), (k, j + 1)):
            key = (who, side, x % N if 0 < y < M else 0, y)
            if key not in SKIN: SKIN[key] = f.v(*at(x % N, y), new=True)
            q.append(SKIN[key])
        c = tone(k, j); q = q[1:] if j == 0 else q[:3] if j == M - 1 else q; q = q[::-1] if side else q; n = len(f.F); f.tri(*q[:3], c); len(q) == 4 and f.tri(q[2], q[3], q[0], c)
        f.__dict__.setdefault('_up', set()).update(range(n, len(f.F)))          # wound as written: each side is meant


f, g = Fx(), Rig('burst'); g.joint('floor', None, (0, 0, 0)); g.joint('bubble', 'floor', (0, 0, 0)); f.part('bubble', 'bubble', priority=6).glow('bubble', SEE)
for k in range(N):
    for j in range(M): cell(f, k, j, 'bubble')
free = {(k, j) for k in range(N) for j in range(M)}; bits = []          # it breaks into itself: every piece is some cells of it
while free:
    a = rnd.choice(sorted(free)); free.discard(a); P = [a]
    for _ in range(rnd.choice((2, 4, 6, 9))):
        n_ = [((k + d) % N, j + e) for k, j in P for d, e in ((1, 0), (-1, 0), (0, 1), (0, -1)) if ((k + d) % N, j + e) in free]
        if n_: b = rnd.choice(sorted(n_)); free.discard(b); P.append(b)
    c = [sum(at(k + .5, j + .5)[i] for k, j in P) / len(P) for i in range(3)]; n = f's{len(bits)}'; g.joint(n, 'floor', c); f.part('pieces', n, priority=6).glow('a' if len(bits) % 2 else 'b', SEE)
    for k, j in P: cell(f, k, j, n)
    L = math.hypot(c[0], c[2]) or 1; s = rnd.uniform(1.4, 3.6) * (1.2 if len(P) < 4 else .85); bits.append((n, (s * c[0] / L, rnd.uniform(-.2, 2.2) + (c[1] - Y) * .018, s * c[2] / L), [rnd.uniform(-7, 7) for _ in range(3)], c))
print(len(bits), 'pieces')
def shape(t):
    up = curve((0, .10), (12, .93), (18, 1.03), (24, .97), (POP, 1.08))(t); wd = curve((0, .8), (10, .92), (18, .97), (POP, 1.10))(t); w = .03 * sin(t * .8) * (t > 14) * (1 + t / POP); return wd + w, up - w
def pose(t):
    a, b = shape(min(t, POP)); p = {'bubble.scale': (a, b, a) if t < POP else (.02,) * 3, 'bubble.fade': curve((0, .15), (10, 0))(t)}; q = t - POP + 1
    for n, (vx, vy, vz), (x, y, z), c in bits:
        if t < POP: p[n + '.scale'] = (.02,) * 3; continue
        k = 1.9 * (1 - math.exp(-q / 9)) * 5; d = vy * q - .10 * q * q; p[n + '.scale'] = (a, b, a); p[n + '.move'] = (c[0] * (a - 1) + vx * k, max(c[1] * (b - 1) + d, 8 - c[1]), c[2] * (a - 1) + vz * k); p[n] = (x * q, y * q, z * q)
    p['a.fade'] = curve((POP + 5, 0), (T - 8, 1))(t); p['b.fade'] = curve((POP + 10, 0), (T - 2, 1))(t); return p
save(f, g, 'burst', pose, T, 2)
