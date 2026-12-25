"""Where Snig's eel trap will come down: its shadow on the wet ground, three tiles across, with the trap's
mouth drawn in it, darker every tick. When it lands the mud and the broken withies go up."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.fxstock import chip
from osrskit.rig import Rig
from osrskit.colour import hsl as h

sin, cos, tau = math.sin, math.cos, math.tau
SHADE, SHADE2 = h(6, 3, 6), h(7, 3, 10)
WICK, WICK2 = h(8, 4, 46), h(7, 4, 32)
MUD, MUD2 = h(7, 4, 20), h(7, 3, 30)


def new(name, *joints):
    f, g = Fx(), Rig(name); g.joint('floor', None, (0, 0, 0))
    for j, p in joints: g.joint(j, 'floor', p)
    return f, g


def finish(f, g, name, pose, T, hold=2):
    g.sampled(name, pose, T, hold, loop=False); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name); print(name, len(f.F), 'faces')


# ---- the mark: the trap's own shadow, ragged and round, three tiles across, growing darker; the shadow of its mouth in it
f, g = new('warning', ('sq', (0, 0, 0)), ('mouth', (0, 0, 0)))
R = random.Random(5)


def blob(r, n, y, col, jitter):
    """A ragged round patch: a fan of triangles from the middle out to an uneven rim."""
    P = [((r + R.uniform(-jitter, jitter)) * sin(tau * k / n), (r + R.uniform(-jitter, jitter)) * cos(tau * k / n)) for k in range(n)]
    for k in range(n): f.mark([(0, 0), P[k], P[(k + 1) % n]], col, y=y)


f.part('sq', 'floor', priority=1).glow('shade', 110)
blob(226, 18, 3, SHADE2, 20); blob(176, 15, 4, SHADE, 22)          # reaches the middle of every tile of the nine
f.part('mouth', 'mouth', priority=3).glow('mouth', 60)
for k in range(7):                                              # the rim of the mouth, broken, in wet straw
    a0, a1 = tau * (k + .06) / 7, tau * (k + .8) / 7; am = (a0 + a1) / 2; r0, r1 = 146, 170
    for u, v in ((a0, am), (am, a1)): f.mark([(r0 * sin(u), r0 * cos(u)), (r1 * sin(u), r1 * cos(u)), (r1 * sin(v), r1 * cos(v)), (r0 * sin(v), r0 * cos(v))], WICK, y=5)
for k in range(9):                                              # its ribs, running in
    a = tau * (k + .5) / 9 + R.uniform(-.08, .08)
    f.mark([(52 * sin(a - .09), 52 * cos(a - .09)), (140 * sin(a - .035), 140 * cos(a - .035)), (140 * sin(a + .035), 140 * cos(a + .035)), (52 * sin(a + .09), 52 * cos(a + .09))], WICK2, y=6)
f.disc(40, 52, WICK2, n=9, y=6)
f.glow()
T = 200


def mark(t):
    tick = min(5, int(t // 30))
    q = {'shade.fade': max(0., .52 - tick * .12), 'sq.scale': (.8 + .04 * tick, 1, .8 + .04 * tick), 'mouth.scale': (1.2 - .04 * tick, 1, 1.2 - .04 * tick)}
    q['mouth.fade'] = max(0., .45 - tick * .11)
    if t > 188:
        q['mouth.scale'] = q['sq.scale'] = (.02, .02, .02)
    return q


finish(f, g, 'warning', mark, T, 2)

# ---- the hit
f, g = new('impact', ('crown', (0, 0, 0)))
f.part('crown', 'crown').glow('mud')
for k in range(16):
    a = tau * k / 16; r = 120; L = 130 if k % 2 else 84
    f.tongue((r * sin(a), 0, r * cos(a)), ((r + 70) * sin(a), L, (r + 70) * cos(a)), 30 if k % 2 else 24, [MUD, MUD2, MUD2], n=4, bend=(14 * sin(a), 26, 14 * cos(a)), belly=.25)
R = random.Random(8); S = []
for k in range(14):
    a = tau * k / 14 + R.uniform(-.2, .2); r = R.uniform(20, 130); p = (r * sin(a), 10, r * cos(a)); j = f'c{k}'; g.joint(j, 'floor', p)
    f.part(j, j).glow('sticks'); w = R.uniform(60, 96); chip(f, p, (w, 9, 11), WICK if k % 3 else WICK2, k + 4); S.append((j, a, R.uniform(3, 7), R.uniform(8, 15), R.choice((-1, 1)) * R.uniform(8, 20)))
f.glow()


def hit(t):
    u = min(1., t / 12); down = max(0., (t - 18) / 20.)
    q = {'crown.scale': (.5 + .6 * u, max(.05, (.3 + .8 * u) * (1 - down * .92)), .5 + .6 * u)}
    for j, a, v, y, sp in S:
        land = 2 * y / .68; e = min(t, land)
        q[j + '.move'] = (sin(a) * v * e, y * e - .34 * e * e, cos(a) * v * e); q[j] = (sp * e, sp * e * .4, sp * .5 * e) if t < land else (0, sp * 17, 0)
    q['mud.fade'] = curve((28, 0), (40, 1))(t); q['sticks.fade'] = curve((50, 0), (62, 1))(t)
    return q


finish(f, g, 'impact', hit, 64, 2)
