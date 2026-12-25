"""The Heartwood's effects. The split: amber light wells up in a lane on the floor, arrows close in from both sides as the
halves stand off, and where they meet stone splinters burst up. The amber shot: a gob of its heart, and crystals where it lands."""
import math, os
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
HERE = os.path.dirname(os.path.abspath(__file__))
sin, cos, tau = math.sin, math.cos, math.tau
L88, L68, L54, L42, L27 = h(9,7,88), h(8,7,68), h(6,7,54), h(5,7,42), h(4,6,24)          # one amber family
PIT, ST, ST2, ST3 = h(4,3,9), h(7,1,56), h(6,1,38), h(0,0,24)                            # dark floor, the stone of its hide


def finish(f, g, name, pose, T, hold=2, loop=False):
    g.sampled(name, pose, T, hold, loop=loop); m = f.done(g); m.save(os.path.join(HERE, name + '.bin')); g.write(os.path.join(HERE, 'clips', name))


# ---------------------------------------------------------------- lane: the warning, 150 cycles = the five ticks of the split
W, D = 224, 160                                              # half the lane: sideways, and along the way out
f, g = Fx(), Rig('lane'); g.joint('floor', None, (0, 0, 0))
for j in ('l', 'r', 'seam', 'edge'): g.joint(j, 'floor', (0, 0, 0))
f.part('field', 'floor').glow('field', 118)
nx, nz = 8, 6
for i in range(nx):
    for k in range(nz):
        x0, x1 = -W + 2 * W * i / nx, -W + 2 * W * (i + 1) / nx; z0, z1 = -D + 2 * D * k / nz, -D + 2 * D * (k + 1) / nz
        f.mark([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], L27 if i in (0, nx - 1) else PIT, y=2)
f.part('edge', 'edge').glow('edge', 6)
def bar(a, b, w, col, y):
    dx, dz = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dz); ox, oz = -dz / n * w / 2, dx / n * w / 2
    f.mark([(a[0] + ox, a[1] + oz), (b[0] + ox, b[1] + oz), (b[0] - ox, b[1] - oz), (a[0] - ox, a[1] - oz)], col, y=y)
for sx in (-1, 1):                                            # the two sides it comes from: thick and ragged, like bark
    zs = [-D + 2 * D * k / 6 for k in range(7)]
    for k, (z0, z1) in enumerate(zip(zs, zs[1:])):
        bar((sx * (W + (10 if k % 2 else 0)), z0), (sx * (W + (0 if k % 2 else 10)), z1), 22, L68 if k % 2 else L54, 12)
for sz in (-1, 1):                                            # the two ways out: a thin broken line
    for k in range(5):
        x0 = -W + 2 * W * k / 5 + 14; bar((x0, sz * D), (x0 + 2 * W / 5 - 28, sz * D), 9, L42, 11)
for side, j in ((-1, 'l'), (1, 'r')):
    f.part('arrows', j).glow('arrows' + j, 6)
    for z in (-100, 0, 100):
        x = side * 196
        f.mark([(x - side * 46, z), (x, z - 42), (x + side * 2, z - 16)], L88, y=18)
        f.mark([(x - side * 46, z), (x + side * 2, z + 16), (x, z + 42)], L68, y=18)
        f.mark([(x - side * 46, z), (x + side * 2, z - 16), (x + side * 2, z + 16)], L88, y=18)
f.part('seam', 'seam').glow('seam', 250)
pts = [(0, -D - 6), (18, -110), (-14, -52), (16, 4), (-18, 62), (12, 118), (-4, D + 6)]
for k, (a, b) in enumerate(zip(pts, pts[1:])):
    bar(a, b, 16, L88 if k % 2 else L68, 22)
T = 150
travel = curve((0, 0), (40, 0), (70, 30), (110, 78), (136, 122), (146, 150), (150, 154), ease='linear')
def pose(t):
    p = {'field.fade': curve((0, 1), (14, 0))(t)}
    p['edge.fade'] = curve((0, 1), (10, 0))(t) + (.35 if t > 100 and (int(t) // (6 if t < 126 else 3)) % 2 else 0)
    for side, j in ((-1, 'l'), (1, 'r')):
        p[j + '.move'] = (-side * travel(t), 0, 0); p[f'arrows{j}.fade'] = curve((0, 1), (30, 1), (42, 0))(t)
    p['seam.fade'] = -curve((64, 0), (96, .55), (138, 1))(t)
    p['seam.scale'] = (curve((64, .6), (140, 1.6), (150, 2.4))(t), 1, 1)
    return p
finish(f, g, 'lane', pose, T, 3)

# ---------------------------------------------------------------- shut: the two halves meet. A ridge of stone splinters bursts up from the seam
f, g = Fx(), Rig('shut'); g.joint('floor', None, (0, 0, 0))
f.part('flash', 'floor').glow('flash', 30)
for k in range(10):
    z0, z1 = -D - 20 + (2 * D + 40) * k / 10, -D - 20 + (2 * D + 40) * (k + 1) / 10; a, b = 70 + 26 * (k % 3), 60 + 30 * ((k + 1) % 3)
    f.mark([(-a, z0), (a * .9, z0), (b, z1), (-b * .9, z1)], L68 if k % 2 else L54, y=4)
SPIKES = [(-236, 14, 190, 30, 24), (228, -12, 116, -24, 18), (-214, -46, 150, -84, 20), (-200, 52, 140, 90, 18), (-160, -26, 150, -46, 20), (-118, 34, 250, 40, 30), (-72, -18, 190, -70, 24), (-30, 22, 300, 24, 36), (14, -30, 214, -34, 28), (56, 26, 282, 62, 34),
          (100, -20, 180, -40, 26), (148, 18, 240, 36, 30), (182, -30, 130, -30, 20), (-190, 10, 110, 20, 18), (80, 50, 140, 90, 20), (-52, -48, 150, -96, 20)]
for k, (z, x, up, lean, r) in enumerate(SPIKES):
    j = f's{k}'; g.joint(j, 'floor', (x, 0, z)); f.part('splinter', j).glow('splinter')
    f.tongue((x, 0, z), (x + lean, up, z + (k % 3 - 1) * 22), r, [ST2, ST, ST] if k % 2 else [ST3, ST2, ST], n=4, belly=.28)
    f.part('tip', j).glow('splinter')
    f.tongue((x + lean * .72, up * .72, z + (k % 3 - 1) * 16), (x + lean * 1.05, up * 1.06, z + (k % 3 - 1) * 24), r * .34, [L54, L68, L88], n=4)
g.joint('dust', 'floor', (0, 0, 0)); f.part('dust', 'dust').glow('dust', 70)
rag = [1 + .16 * sin(k * 2.3) + .1 * sin(k * 3.9 + 1) for k in range(18)]
f.disc(96, 150, ST2, 18, y=8, wobble=lambda k: rag[k]); f.disc(150, 176, ST, 18, y=9, wobble=lambda k: rag[k])
for k in range(10):
    a = tau * k / 10 + .4; g.joint(f'd{k}', 'floor', (20 * sin(a), 30, 120 * cos(a))); f.part('chunk', f'd{k}').glow('chunk')
    f.blob((20 * sin(a), 30, 120 * cos(a)), 26 if k % 3 == 0 else 17, [ST3, ST2, ST] if k % 2 else [L42, L54, L68], n=4)
T = 48
def pose(t):
    p = {'flash.fade': curve((0, 0), (8, 0), (24, 1))(t), 'splinter.fade': curve((30, 0), (46, 1))(t), 'chunk.fade': curve((22, 0), (34, 1))(t)}
    p['dust.fade'] = curve((0, 0), (10, 0), (34, 1))(t); w = curve((0, .8), (6, 1.6), (34, 2.3), ease='out')(t); p['dust.scale'] = (w, 1, w)
    for k, sp in enumerate(SPIKES):
        y = curve((0, .5), (3, 1.15), (7, 1), (28, .96), (47, .12))(t - (k % 3)); y = max(.05, y)
        p[f's{k}.scale'] = (min(1.1, .5 + y * .6), y, min(1.1, .5 + y * .6))
    for k in range(10):
        a = tau * k / 10 + .4; v, up = 5.0 + (k % 3) * 1.6, 8.5 + (k * 7 % 4) * 1.3
        p[f'd{k}.move'] = (v * sin(a) * t, max(-24, up * t - .24 * t * t), v * .6 * cos(a) * t)
        p[f'd{k}.scale'] = (1,) * 3 if t < 34 else (.4,) * 3
    return p
finish(f, g, 'shut', pose, T)

# ---------------------------------------------------------------- glob: a gob of the heart in flight, nose toward minus back
f, g = Fx(), Rig('glob'); g.joint('floor', None, (0, 0, 0)); g.joint('head', 'floor', (0, 0, 0))
f.part('gem', 'head').glow('gem')
f.tongue((0, 0, -4), (0, 0, -66), 40, [L68, L88, L88], n=6, belly=.25)
f.tongue((0, 0, -4), (0, 6, 92), 40, [L54, L42, L27], n=6, belly=.2)
for k, (x, y, z, r) in enumerate([(26, 14, 80, 15), (-24, -10, 112, 12), (6, 26, 146, 9)]):
    j = f'b{k}'; g.joint(j, 'floor', (x, y, z)); f.part('drop', j).glow('drop'); f.blob((x, y, z), r, [L42, L54, L68], n=4)
T = 30
def pose(t):
    p = {'head.scale': (1 + .08 * sin(tau * t / 10), 1 - .06 * sin(tau * t / 10), 1)}
    for k in range(3):
        u = (t / T + k / 3) % 1; p[f'b{k}.move'] = (0, -10 * u, 60 * u - 20); p[f'b{k}.scale'] = (1.1 - .7 * u,) * 3
    return p
finish(f, g, 'projectile', pose, T, loop=True)

# ---------------------------------------------------------------- burst: where it lands, amber shoots up as crystals round the feet
f, g = Fx(), Rig('burst'); g.joint('floor', None, (0, 0, 0))
f.part('pool', 'floor').glow('pool', 46)
f.disc(0, 64, L42, 12, y=3, wobble=lambda k: 1 + .14 * sin(k * 2.3)); f.disc(64, 92, L27, 12, y=3, wobble=lambda k: 1 + .14 * sin(k * 2.3))
CR = [(0, 64, 176, 20), (1, 76, 112, 15), (2, 62, 148, 18), (3, 78, 96, 13), (4, 66, 164, 19), (5, 76, 122, 15), (6, 26, 72, 12)]
for k, r, up, w in CR:
    a = tau * k / 6 + .5; j = f'c{k}'; base = (r * .5 * sin(a), 0, r * .5 * cos(a)); g.joint(j, 'floor', base); f.part('crystal', j).glow('crystal')
    f.tongue(base, (r * 1.35 * sin(a), up, r * 1.35 * cos(a)), w, [L42, L54, L88], n=4, belly=.3)
for k in range(8):
    a = tau * k / 8; g.joint(f'd{k}', 'floor', (30 * sin(a), 60, 30 * cos(a))); f.part('spray', f'd{k}').glow('spray'); f.blob((30 * sin(a), 60, 30 * cos(a)), 13, [L54, L68, L88], n=4)
T = 40
def pose(t):
    p = {'pool.fade': curve((22, 0), (36, 1))(t), 'crystal.fade': curve((24, 0), (38, 1))(t), 'spray.fade': curve((14, 0), (26, 1))(t)}
    for k, *_ in CR:
        y = curve((0, .55), (4, 1.14), (8, 1), (24, .96), (39, .3))(t); p[f'c{k}.scale'] = (min(1.08, .55 + y * .5), y, min(1.08, .55 + y * .5))
    for k in range(8):
        a = tau * k / 8; v, up = 5.5, 8 + (k % 3) * 1.8; p[f'd{k}.move'] = (v * sin(a) * t, max(-50, up * t - .24 * t * t), v * cos(a) * t)
    return p
finish(f, g, 'impact', pose, T)
