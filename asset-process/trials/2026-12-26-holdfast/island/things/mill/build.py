"""A small wind mill that lies flat: a squat drum of field stones, a short axle, a level cross of two beams with a half barrel on each end,
a spout with a trough of flour at its foot. After picture.png. One object, 3 x 3 tiles, 270 high. The wheel turns for ever, the base is still.
x across, up, back (minus back is the front). An angle w goes from the front (0) toward +x."""
import math, random
import numpy as np
from osrskit.mass import Mass
from osrskit.rig import Rig, rot, euler
from osrskit.colour import hsl as h

RED, REDTOP, RIM, IN, INLOW = h(2, 4, 35), h(2, 4, 39), h(2, 4, 26), h(2, 4, 10), h(2, 4, 15)
WOOD, WOODTOP = h(5, 3, 33), h(5, 3, 40)
STONE_UP, STONE_LOW, CAP, GAP, SPOUT, TUB, TUBTOP = h(7, 1, 42), h(7, 1, 35), h(7, 1, 47), h(7, 1, 23), h(7, 1, 46), h(7, 1, 37), h(7, 1, 54)
FLOUR = h(8, 3, 92)
TURN = -1                   # 1: the open mouths go first, as asked and as painted; -1: the round backs go first, as wind would drive it
CYCLES = 240

rnd = random.Random(4)
p = Mass(4)
at = lambda w, r, y: (math.sin(w) * r, y, -math.cos(w) * r)
sub = lambda i: np.array(p.P[i], float)


TONE = {}                   # faces that the light's correction (at the end) treats as one: a whole stave, a whole side


def face(I, col, out, one=None):
    """A face whose front looks along `out`, whatever the order its corners come in."""
    n = np.cross(sub(I[1]) - sub(I[0]), sub(I[2]) - sub(I[0]))
    if n @ np.array(out, float) < 0: I = I[::-1]
    k = len(p.F); (p.quad if len(I) == 4 else p.tri)(*I, col)
    p.__dict__.setdefault('_up', set()).update(range(k, len(p.F))); TONE.update({i: one or ('q', k) for i in range(k, len(p.F))})        # these keep the way they face


def own(pts):
    """Corners of their own: what is made of them has a crisp edge against its neighbour."""
    p.apart = True; r = [p.v(*q) for q in pts]; p.apart = False; return r


# ---------------------------------------------------------------- the drum: a dark core, two courses of field stones proud of it, one flat stone on top
p.part('core', 'stand'); N = 11
p.body((0, 0, 0), [(0, 98), (62, 86), (66, 92), (118, 77)], N, GAP, 0, bottom=False, top=False)


def course(y0, y1, r0, r1, n, col, start):
    """n field stones side by side, no two as wide or as high, each bulging in the middle and worn at its corners."""
    w = [1 + rnd.uniform(-.2, .2) for _ in range(n)]; s = math.tau / sum(w); a = start
    for i in range(n):
        b = a + w[i] * s; g = .8 / r0; e = 8. / r0; out = rnd.uniform(-1, 2.5); mid = a + (b - a) * rnd.uniform(.4, .6); top = y1 + rnd.uniform(-3, 3); o = np.array(at(mid, 1, 0))
        r = lambda y: r0 + (r1 - r0) * (y - y0) / (y1 - y0)
        lo, hi = y0 + (3 if y0 else 0), top - 4; c = [rnd.uniform(2, 8) for _ in range(4)]
        back = own([at(x, r(y) - 9, y) for x, y in ((a + g, y0), (mid, y0), (b - g, y0), (b - g, top), (mid, top), (a + g, top))])
        ring = own([at(x, r(y) + out + k, y) for x, y, k in ((a + e, lo + c[0] * (y0 > 0), 0), (mid, lo, 2.5), (b - e, lo + c[1] * (y0 > 0), 0), (b - e, hi - c[2], 0), (mid, hi, 2.5), (a + e, hi - c[3], 0))])
        face([ring[0], ring[1], ring[4], ring[5]], col, o); face([ring[1], ring[2], ring[3], ring[4]], col, o); m = sum(sub(x) for x in ring) / 6
        for k in range(6):
            j = (k + 1) % 6
            if not (k < 2 and y0 == 0): face([back[k], back[j], ring[j], ring[k]], col, (sub(ring[k]) + sub(ring[j])) / 2 - m + o * 5)
        a = b


p.part('low', 'stand'); course(0, 62, 105, 91, 8, STONE_LOW, -.62)
p.part('high', 'stand'); course(61, 120, 102, 82, 7, STONE_UP, -.45)
p.part('cap', 'stand')
p.body((0, 0, 0), [(114, 80), (121, 85), (125, 81)], N, CAP, .6, bottom=False, top=CAP, turn=8)

# ---------------------------------------------------------------- the spout and the trough
p.part('spout', 'stand')
def cut(y, z, wide, thick): return [(-wide, y - thick, z), (wide, y - thick, z), (wide - 1, y, z + 4), (-wide + 1, y, z + 4)]
A, B = cut(92, -78, 21, 26), cut(56, -140, 19, 22)
q = own(A) + own(B); mid = np.mean([sub(i) for i in q], 0)
for k, col in enumerate((GAP, TUB, SPOUT, TUB)):
    j = (k + 1) % 4; I = own([p.P[i] for i in (q[k], q[j], q[4 + j], q[4 + k])]); face(I, col, np.mean([sub(i) for i in I], 0) - mid)
face(own([p.P[i] for i in q[4:]]), STONE_LOW, (0, 0, -1))
p.part('trough', 'stand'); T = (0, 0, -136)
p.body(T, [(0, 44), (32, 46), (35, 44), (34, 34), (22, 32)], 9, [TUB, TUBTOP, TUBTOP, STONE_LOW], 0, top=GAP, turn=20)
p.part('flour', 'stand'); p.body(T, [(25, 34), (30, 22), (33, 8)], 9, FLOUR, .5, bottom=False, top=FLOUR, turn=20)

# ---------------------------------------------------------------- the wheel: axle, cross, four half barrels. Its arms stand slantwise at rest, as in the painting
Y0, Y1, W, END = 205, 235, 14, 132
p.part('axle', 'wheel'); p.board((0, 116, 0), (34, Y0 - 112, 34), WOOD, turn=45)
p.part('cross', 'wheel'); D = [math.radians(45 + 90 * k) for k in range(4)]
u = [np.array((math.sin(w), 0, -math.cos(w))) for w in D]


def arm(y, wide, end):
    """The twelve corners of the cross at one height: for each arm its two corners at the end, and the inner corner to the next arm."""
    r = []
    for k in range(4):
        d, s = u[k], u[(k + 1) % 4]; r += [tuple(d * end - s * wide + (0, y, 0)), tuple(d * end + s * wide + (0, y, 0)), tuple(d * wide + s * wide + (0, y, 0))]
    return r


low, high, top = own(arm(Y0, W, END)), own(arm(Y1 - 2, W, END)), own(arm(Y1, W - 2, END - 2))
for i in range(12):
    j = (i + 1) % 12; k = i // 3; o = (u[k] if i % 3 == 0 else u[(k + 1) % 4] if i % 3 == 1 else u[k])
    face([low[i], low[j], high[j], high[i]], WOOD, o); face([high[i], high[j], top[j], top[i]], WOODTOP, o + (0, 1, 0))
for L, c, o in ((low, WOOD, (0, -1, 0)), (top, WOODTOP, (0, 1, 0))):
    face([L[2], L[5], L[8], L[11]], c, o)
    for k in range(4): face([L[3 * k - 1], L[3 * k], L[3 * k + 1], L[3 * k + 2]], c, o)

ROWS = [(-50, 34), (-22, 43), (20, 43), (50, 34)]; INNER = [(-42, 27), (0, 36), (42, 27)]; S, MID, MOUTH = 5, 134, 8


def barrel(k):
    """Half a barrel, standing, cut from top to bottom: d is out along the arm, s the way the mouth looks."""
    d, s = u[k], np.array((math.cos(D[k]), 0, math.sin(D[k]))); c = d * MID + s * MOUTH + (0, 220, 0)
    def ring(y, r, back=0): return [tuple(c + d * r * math.cos(math.pi * i / S) - s * (r * math.sin(math.pi * i / S) + 0) + (0, y, 0)) for i in range(S + 1)]
    O = [own(ring(*q)) for q in ROWS]; I = [own(ring(*q)) for q in INNER]
    for a, b in zip(O, O[1:]):
        for i in range(S): face([a[i], a[i + 1], b[i + 1], b[i]], RED, sub(a[i]) + sub(b[i + 1]) - 2 * c, ('stave', k, i))
    for a, b in zip(I, I[1:]):
        for i in range(S): face([a[i], a[i + 1], b[i + 1], b[i]], IN, 2 * c - sub(a[i]) - sub(b[i + 1]))
    def lid(y, r, col, o):
        L = own(ring(y, r)); face([L[0], L[1], L[4], L[5]], col, o); face([L[1], L[2], L[3], L[4]], col, o)
    lid(50, 34, REDTOP, (0, 1, 0)); lid(-50, 34, RIM, (0, -1, 0)); lid(42, 27, IN, (0, -1, 0)); lid(-42, 27, INLOW, (0, 1, 0))
    e = lambda y, r, z: own([tuple(c + d * r * z + (0, y, 0))])[0]
    for z in (1, -1):                                                              # the cut edge, all in one plane
        a = [e(y, r, z) for y, r in ROWS]; b = [e(y, r, z) for y, r in INNER]
        face([a[0], a[1], b[0]], RIM, s); face([a[1], b[1], b[0]], RIM, s); face([a[1], a[2], b[1]], RIM, s); face([a[2], b[2], b[1]], RIM, s); face([a[2], a[3], b[2]], RIM, s)
    for y, r, y2, r2 in ((50, 34, 42, 27), (-50, 34, -42, 27)): face([e(y, r, 1), e(y, r, -1), e(y2, r2, -1), e(y2, r2, 1)], RIM, s)


for k in range(4): p.part('barrels', 'wheel'); barrel(k)

# ---------------------------------------------------------------- the client lights an object once, as it rests, and the shade then goes round with the wheel:
# without this, two barrels are bright and two nearly black wherever they stand. Each face of the wheel is painted so much lighter or darker that all four arms look alike.
AMB, CON = 34, 28; BASE, SWING, LIGHT = 64 + AMB, 65000 / (768 + 25 * CON), np.array((-50., 10, -50)) / 71.4
Q = np.array(p.P, float); F = p._oriented(); NV = np.zeros_like(Q)
for f in F:
    n = np.cross(Q[f[1]] - Q[f[0]], Q[f[2]] - Q[f[0]]); n /= max(1e-6, np.linalg.norm(n))
    for v in f: NV[v] += n
NV /= np.maximum(1e-6, np.linalg.norm(NV, axis=1))[:, None]
SUM = {}
for i, f in enumerate(F):
    if p.part_of[i] not in ('barrels', 'cross', 'axle'): continue
    x, _, z = Q[list(f)].mean(0); k = round((math.atan2(x, -z) - D[0]) / (math.pi / 2)) if math.hypot(x, z) > 1 else 0; a = -k * math.pi / 2; is_ = want = 0
    for v in f:
        n = NV[v]; q = np.array((n[0] * math.cos(a) - n[2] * math.sin(a), n[1], n[0] * math.sin(a) + n[2] * math.cos(a))); is_ += BASE + 1.2 * SWING * (n @ LIGHT); want += BASE + SWING * (.4 * (q @ (LIGHT * (1, 0, 1))) + .02 + .3 * n[1])
    e = SUM.setdefault(TONE.get(i, i), [0, 0, []]); e[0] += want; e[1] += max(60., is_); e[2].append(i)
for want, is_, I in SUM.values():
    for i in I: hue, sat, light = p.C[i] >> 10, p.C[i] >> 7 & 7, p.C[i] & 127; p.C[i] = h(hue, sat, int(np.clip(round(light * want / is_), 4, 110)))

# ---------------------------------------------------------------- it turns for ever
g = Rig('mill'); g.joint('stand', None, (0, 0, 0)); g.joint('wheel', 'stand', (0, 220, 0)); g.pins(p)
m = p.finish(g.numbers()); m.save('model.bin'); P = np.array(p.P); print(len(m.F), 'faces', P.min(0), P.max(0))
way = TURN if (rot(0, 10, 0) @ np.array((0., 0, -1)))[0] > 0 else -TURN             # plus: from the front toward +x
g.sampled('idle', lambda t: {'wheel': tuple(float(v) for v in euler(rot(0, way * 360 * t / CYCLES, 0)))}, CYCLES, 4)
def stop(t):          # the minute without wind: it runs out in some seconds, rocks, and stands
    v = 360 / CYCLES; T = 260; a = v * (t - t * t / (2 * T)) if t < T else v * T / 2 + 5 * math.sin((t - T) * .05) * math.exp(-(t - T) / 60); return {'wheel': tuple(float(q) for q in euler(rot(0, way * a, 0)))}
g.sampled('stop', stop, 480, 6, loop=False, loop_frames=1)
g.write('clips')
