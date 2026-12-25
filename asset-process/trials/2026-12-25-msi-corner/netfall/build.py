"""Snig's net: flung wide, it comes down on everything but what is close under his chin. The mark is the net's own
shadow, a mesh that begins one tile out from him with a pale cord round the inside edge; then the net itself falls."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h

sin, cos, tau = math.sin, math.cos, math.tau
SHADE, EDGE, CORD, CORD2, WEIGHT = h(8, 4, 40), h(9, 5, 72), h(8, 4, 36), h(8, 4, 48), h(40, 1, 50)
R0, R1 = 362, 1400                                             # inside R0 is safe: the tiles beside him


def pieces(p, q):
    """The parts of the segment p-q that lie in the ring, no longer than a tile each."""
    n = max(1, int(math.dist(p, q) // 118) + 1); pts = [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        if R0 < math.hypot(*a) < R1 and R0 < math.hypot(*b) < R1: yield a, b


def mesh(f, col, y, w, step=164):
    for k in range(-8, 9):
        o = k * step + 40
        for p, q in (((o - R1, -R1), (o + R1, R1)), ((o - R1, R1), (o + R1, -R1))):
            for a, b in pieces(p, q):
                dx, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dz); nx, nz = -dz / L * w, dx / L * w
                f.mark([(a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)], col, y=y)


def new(name, *joints):
    f, g = Fx(), Rig(name); g.joint('floor', None, (0, 0, 0))
    for j, p in joints: g.joint(j, 'floor', p)
    return f, g


def finish(f, g, name, pose, T, hold=2):
    g.sampled(name, pose, T, hold, loop=False); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name); print(name, len(f.F), 'faces')


f, g = new('warning', ('mesh', (0, 0, 0)), ('edge', (0, 0, 0)))
f.part('mesh', 'mesh', priority=1).glow('mesh', 140); mesh(f, SHADE, 3, 9)
f.part('edge', 'edge', priority=3).glow('edge', 40)
R = random.Random(11)
rim = [((R0 + R.uniform(-9, 9)) * sin(tau * k / 30), (R0 + R.uniform(-9, 9)) * cos(tau * k / 30)) for k in range(30)]
for k in range(30):                                            # the head-rope, sagging and uneven, with its leads knotted on
    a, b = rim[k], rim[(k + 1) % 30]; L = math.dist(a, b); nx, nz = -(b[1] - a[1]) / L * 9, (b[0] - a[0]) / L * 9
    f.mark([(a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)], EDGE if k % 3 else CORD2, y=5)
    if k % 3 == 0: f.blob((a[0], 9, a[1]), 17, WEIGHT, n=5, squash=.55)
f.glow()
T = 260


def mark(t):
    tick = min(7, int(t // 30))
    q = {'mesh.fade': max(0., .6 - tick * .1), 'mesh.scale': (1.06 - .008 * tick, 1, 1.06 - .008 * tick), 'edge.scale': (1.08 - .011 * tick, 1, 1.08 - .011 * tick)}
    if t > 248: q['mesh.scale'] = q['edge.scale'] = (.02, .02, .02)
    return q


finish(f, g, 'warning', mark, T, 3)

f, g = new('impact', ('net', (0, 0, 0)))
f.part('net', 'net', priority=2).glow('net'); mesh(f, CORD, 6, 7); f.disc(R1 - 36, R1 - 8, CORD2, n=56, y=8)
for k in range(30):
    a = tau * k / 30; f.blob(((R1 - 16) * sin(a), 14, (R1 - 16) * cos(a)), 16, WEIGHT, n=5, squash=.6)
f.glow()


def fall(t):
    u = min(1., t / 12); y = 260 * (1 - u * u)
    s = .55 + .45 * min(1., t / 10)
    return {'net.move': (0, y, 0), 'net.scale': (s, 1, s), 'net.fade': curve((48, 0), (64, 1))(t)}


finish(f, g, 'impact', fall, 66, 2)
