"""Snig's sinker: a fist of lead with its hook still on, slung off the end of the gaff. Where it will land the wet ground
shivers in rings; it lands, and the fen mud stands up and falls back."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.fxstock import chip, drop
from osrskit.rig import Rig
from osrskit.colour import hsl as h

sin, cos, tau = math.sin, math.cos, math.tau
LEAD, LEAD2 = h(40, 1, 34), h(40, 1, 56)
IRON = h(5, 3, 30)
MUD, MUD2, MUD3 = h(7, 4, 20), h(7, 3, 30), h(8, 2, 44)
WATER = h(36, 2, 84)


def new(name, *joints):
    f, g = Fx(), Rig(name); g.joint('floor', None, (0, 0, 0))
    for j, p in joints: g.joint(j, 'floor', p)
    return f, g


def finish(f, g, name, pose, T, hold=2, loop=False):
    g.sampled(name, pose, T, hold, loop=loop); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name); print(name, len(f.F), 'faces')


# ---- in flight: the weight, its hook, a yard of line; end over end
f, g = new('projectile', ('lead', (0, 0, 0)), ('spray', (0, 0, 0))); f.part('lead', 'lead')
drop(f, (0, 0, 60), (0, 0, -32), 36, LEAD, n=7)
f.blob((0, 14, -30), 12, LEAD2, n=5, squash=.5)
for a, b, r in (((0, 0, 52), (0, -6, 86), 6), ((0, -6, 86), (0, -38, 82), 5.4), ((0, -38, 82), (0, -35, 58), 4.5)):
    f.tongue(a, b, r, IRON, n=4, belly=.5)
f.tongue((0, 0, 54), (20, 26, 132), 3.2, MUD2, n=3, bend=(-14, 18, 0), belly=.2)
R = random.Random(9)
f.part('spray', 'spray').glow('spray', 90)                      # fen water flung off it, trailing
for k in range(12):
    b = 92 + k * 14; w = max(3.5, 13 - k * .75); sx = 1 - k * .03                     # behind it: the throw goes toward -z, the line and the water trail to +z
    x, y = R.uniform(-34, 34) * sx, R.uniform(-28, 28) * sx; drop(f, (x, y, b + 22), (x * .8, y * .8, b + R.uniform(-8, 8)), w, WATER if k % 4 else MUD3, n=4)
f.glow()
finish(f, g, 'projectile', lambda t: {'lead': (t * 12, t * 3, 0), 'spray.scale': (1 + .12 * sin(t * tau / 10), 1 + .12 * sin(t * tau / 10 + 2), 1)}, 30, 2, loop=True)

# ---- the hit: the wet ground opens, mud stands up unevenly and drops back, a dark slop spreads and lies there
f, g = new('impact', ('slop', (0, 0, 0)), ('t0', (0, 0, 0)), ('t1', (0, 0, 0)), ('t2', (0, 0, 0)))
f.part('slop', 'slop', priority=1).glow('slop', 40); f.disc(0, 62, h(7, 3, 14), n=15, y=2, wobble=lambda k: 1 + .3 * sin(k * 2.3) + .15 * sin(k * 4.1))
R = random.Random(21)
#        angle  length width  group: the tall ones leave first and fall last, on one side more than the other
for a, L, w, gr in ((0.2, 126, 20, 0), (0.9, 58, 13, 1), (1.7, 96, 15, 2), (2.3, 40, 12, 0), (3.1, 112, 17, 1), (3.9, 52, 11, 2), (4.4, 74, 16, 0), (5.3, 34, 11, 1), (5.8, 88, 13, 2)):
    f.part(f't{gr}', f't{gr}').glow('mud'); r = 16 + R.uniform(-6, 10); out = 26 + L * .28
    base = (r * sin(a), 0, r * cos(a)); tip = ((r + out) * sin(a), L, (r + out) * cos(a))
    f.tongue(base, tip, w, [MUD, MUD2, MUD3 if L > 80 else MUD], n=4, bend=(16 * sin(a), 24, 16 * cos(a)), belly=.3)
    f.blob(((r + out + 8) * sin(a), L + 14, (r + out + 8) * cos(a)), w * .42, MUD2 if L > 60 else WATER, n=4, squash=1.2)      # the gob that leaves its tip
S = []
for k in range(12):
    a = R.uniform(0, tau); p = (14 * sin(a), 8, 14 * cos(a)); j = f'c{k}'; g.joint(j, 'floor', p)
    f.part(j, j).glow('clods'); w = R.uniform(8, 27); chip(f, p, (w, w * .6, w * R.uniform(.7, 1.3)), (MUD, MUD2, MUD)[k % 3], k + 4); S.append((j, a, R.uniform(1.8, 6), R.uniform(5, 13), R.choice((-1, 1)) * R.uniform(9, 24)))
f.glow()


def hit(t):
    q = {}
    for i, (start, rise, hang) in enumerate(((0, 9, 9), (2, 8, 5), (1, 13, 4))):
        u = max(0., min(1., (t - start) / rise)); u = 1 - (1 - u) ** 2; down = max(0., min(1., (t - start - rise - hang) / 15.)); down *= down
        wide = .25 + .75 * u + .35 * down
        q[f't{i}.scale'] = (wide, max(.04, (.12 + .88 * u) * (1 - down)), wide)
    for j, a, v, y, sp in S:
        land = 2 * y / .68; e = min(t, land)
        q[j + '.move'] = (sin(a) * v * e, y * e - .34 * e * e, cos(a) * v * e); q[j] = (sp * e, 0, sp * .5 * e)
    grow = min(1., t / 16.); q['slop.scale'] = (.3 + 1.0 * grow, 1, .3 + 1.0 * grow)
    q['slop.fade'] = curve((0, .15), (34, .35), (46, 1))(t)
    q['mud.fade'] = curve((30, 0), (40, 1))(t); q['clods.fade'] = curve((36, 0), (48, 1))(t)
    return q


finish(f, g, 'impact', hit, 50, 2)

# ---- the mark: the shadow of the weight growing on the ground, with broken ripples running in to it
f, g = new('warning', ('r0', (0, 0, 0)), ('r1', (0, 0, 0)), ('spot', (0, 0, 0)))
f.part('spot', 'spot', priority=1).glow('spot', 40); f.disc(0, 46, h(7, 2, 8), n=13, y=2, wobble=lambda k: 1 + .16 * sin(k * 2.7) + .08 * sin(k * 5.3))


def arc(r0, r1, from_, to, col, y, steps):
    for k in range(steps):
        a, b = from_ + (to - from_) * k / steps, from_ + (to - from_) * (k + 1) / steps
        thin = lambda u: .25 + .75 * sin(math.pi * min(.97, max(.03, u)))       # thick in the middle, gone to a point at its ends
        wa, wb = (r1 - r0) / 2 * thin(k / steps), (r1 - r0) / 2 * thin((k + 1) / steps); m = (r0 + r1) / 2
        P = [f.v((m - wa) * sin(a), y, (m - wa) * cos(a)), f.v((m + wa) * sin(a), y, (m + wa) * cos(a)), f.v((m + wb) * sin(b), y, (m + wb) * cos(b)), f.v((m - wb) * sin(b), y, (m - wb) * cos(b))]
        f.tri(P[0], P[1], P[2], col); f.tri(P[0], P[2], P[3], col)


for i, (j, arcs) in enumerate((('r0', ((.1, 1.9), (2.6, 3.7), (4.3, 5.9))), ('r1', ((.9, 2.9), (3.6, 4.6), (5.3, 6.6))))):
    f.part(j, j, priority=2).glow(f'ring{i}', 20)
    for a, b in arcs: arc(48, 66, a, b, h(36, 2, 66) if i == 0 else h(36, 2, 52), 3 + i, 6)
f.glow()


def mark(t):
    q = {'spot.scale': (.25 + 1.05 * (t / 90) ** 1.3,) * 3, 'spot.fade': .4 - .3 * min(1., t / 80)}
    for i, j in enumerate(('r0', 'r1')):
        u = ((t + 16 * i) % 32) / 32
        q[j + '.scale'] = (1.5 - .95 * u, 1, 1.5 - .95 * u); q[j] = (0, (40 if i else -40) * u, 0); q[f'ring{i}.fade'] = max(0., 1 - u / .2) if u < .2 else max(0., (u - .75) * 3)
    return q


finish(f, g, 'warning', mark, 90, 3)
