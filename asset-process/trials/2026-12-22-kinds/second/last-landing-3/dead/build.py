"""Those who wait to be ferried. Until his special the far bank is empty; then they stand up out of it, one after another, hooded, nothing under the hoods. At his death they go down again: they have been let off."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
R = random.Random(4); tau = math.tau; HOOD = [h(14, 1, 34), h(15, 1, 27), h(16, 1, 20), h(17, 1, 13)]; HOLLOW = h(0, 0, 2)
f, g = Fx(), Rig('dead'); g.joint('all', None, (0, 0, 0)); f.glow(None)
def one(k, x, b, high, face):
    """hood, sloping shoulders, a hem in folds: his own outline"""
    s, c = math.sin(math.radians(face)), math.cos(math.radians(face)); wide = high * .27; ph = R.uniform(0, 6); bow = R.uniform(.10, .19); n = 10; j = f'd{k}'; g.joint(j, 'all', (x, 0, b))
    W = lambda a, u, q: (x + a * c + q * s, u, b - a * s + q * c)          # face 180: toward the landing (-b)
    rows = [(0, 1.05, 1.0, 0), (.14, .84, .80, .01), (.36, .74, .66, .04), (.58, .70, .53, .09), (.70, .48, .44, .15), (.80, .40, .46, .21), (.90, .34, .42, .25), (.985, .10, .13, .25)]; L = []
    for u, a, d, q in rows: e = .15 * max(0, 1 - u * 1.35); L.append([W(wide * a * math.sin(tau * i / n) * (1 + e * math.sin(i * 2.7 + ph)), high * u, wide * d * math.cos(tau * i / n) * (1 + e * math.sin(i * 2.7 + ph)) + high * q * bow * 7) for i in range(n)])
    lit = lambda i: math.sin(i * 2.7 + ph) > .1; f.part('robe', j); f.solid(L, lambda m, i: HOOD[3] if m < 1 else (HOOD[1] if lit(i) else HOOD[2]) if m < 4 else HOOD[0] if m in (5, 6) else HOOD[1], bottom=False, top=HOOD[1])
    f.part('face', j, priority=1); z = lambda u, q, d: high * q * bow * 7 + wide * d; O = [(-.17, .75, .175, .33), (-.22, .815, .215, .36), (-.15, .89, .25, .335), (0, .94, .26, .29), (.15, .89, .25, .335), (.22, .815, .215, .36), (.17, .75, .175, .33), (0, .705, .155, .36)]; f.apart = True; v = [f.v(*W(wide * a, high * u, z(u, q, d) + wide * .20)) for a, u, q, d in O]; f.apart = False
    for i in range(1, 7): f.tri(v[0], v[i], v[i + 1], HOLLOW); f.tri(v[0], v[i + 1], v[i], HOLLOW)
P = [(-250, -330, 330, 142), (-130, -170, 400, 150), (-290, -60, 290, 148), (10, 20, 350, 152), (-120, 130, 420, 158), (150, 190, 380, 160), (60, 330, 310, 165)]
for k, q in enumerate(P): one(k, *q)
def pose(t, way=1):
    p = {}
    for k in range(len(P)):
        up = curve((0, 0), (10, .16), (18, .20), (44, 1.03), (52, 1))((t - 9 * ((k * 3) % 7)) if way > 0 else 52) if way > 0 else curve((0, 1), (30, .9), (90, .05), (100, 0))(max(0, t - 14 * ((k * 3) % 7)))
        p[f'd{k}.scale'] = (max(.02, min(1, .5 + .5 * up)), up, max(.02, min(1, .5 + .5 * up))) if up > .03 else (.02, .02, .02); p[f'd{k}.move'] = (0, 0 if up > .03 else -30, 0)
    return p
g.clip('asleep', 400, {0: pose(-1)}, True, [400], 'hold')
g.clip('stand', 240, {t: pose(t) for t in range(0, 112, 3)}, False, [3] * 37 + [129], 'hold', loop_frames=1)
g.clip('down', 320, {t: pose(t, -1) for t in range(0, 190, 5)}, False, [5] * 37 + [135], 'hold', loop_frames=1)
if __name__ == '__main__': m = f.done(g); m.save('model.bin'); g.write('clips')
