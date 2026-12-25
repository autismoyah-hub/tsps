"""Rotwood lizard: a lizard that is a fallen, rotting log. Own skin on the Grimy Lizard's skeleton (13029), its idle, walk, melee and death.
Build: python <kit>/osrs.py build .   Places are (x, up, back): the head points to minus back."""
import math, random, sys
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
from osrskit import skeleton
from osrskit.asset import game

BARK, BARK2, DARK = h(6, 2, 40), h(5, 2, 28), h(5, 2, 17)
BELLY = h(7, 2, 50)
WOOD, RING, CORE = h(7, 3, 56), h(6, 3, 44), h(5, 3, 26)
MOSS, MOSS2 = h(15, 3, 30), h(14, 3, 36)
CAP, GILL = h(5, 6, 50), h(8, 4, 74)
MOUTH, GUM = h(1, 3, 18), h(2, 3, 34)
rnd = random.Random(7)
s = Skin()

# ---- the trunk and tail: one log. (back, half width, centre height, half height)
ROWS = [(-86, 24, 32, 20, 93), (-70, 26, 32, 22, 93), (-50, 24, 30, 21, 89), (-31, 22, 27, 20, 94), (-7, 23, 29, 20, 45), (11, 25, 30, 21, 46),
        (29, 22, 30, 19, 9), (47, 17, 30, 16, 7), (68, 14, 30, 13, 5), (86, 11, 29, 11, 6), (97, 10, 29, 10, 1), (122, 6, 26, 6, 2)]
ANG = [(0, 1.0), (38, 1.07), (72, .93), (106, 1.08), (145, .92), (180, 1.0)]          # degrees from the top, how far out: ridges and furrows of bark


def cut(i, back, rx, cu, ry, lab):
    pts = []
    for k, (a, out) in enumerate(ANG):
        j = 1 + (rnd.uniform(-.07, .09) if 0 < k < 5 else 0)
        t = math.radians(a)
        pts.append((rx * math.sin(t) * out * j, cu + ry * math.cos(t) * out * j, back + (rnd.uniform(-3, 3) if 0 < i < len(ROWS) - 1 else 0)))
    pts[0] = (0, pts[0][1], back); pts[-1] = (0, pts[-1][1], back)
    return s.cut(pts, label=lab)


s.part('body')
T = [cut(i, *r) for i, r in enumerate(ROWS)]
FRONT, HIND = (1, 3), (4, 6)                                    # sections between which the legs leave, strip 3
MOSSAT = {(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (0, 6), (1, 2), (1, 3), (1, 4)}           # (strip, section): one cape of moss over the shoulders and back
for i in range(len(T) - 1):
    def col(k, i=i):
        m = min(k, 9 - k)
        if (m, i) in MOSSAT: return MOSS
        if m == 4: return BELLY
        return [BARK, BARK2, BARK, BARK2][m]
    skip = (3,) if i in (1, 4) else ()
    s.between(T[i], T[i + 1], col, skip=skip)

# broken tail tip: two dead twigs
last = T[-1]
s.fan(last, (0, 26, 127), RING)
for side, tip, lab in ((1, (15, 40, 148), None), (-1, (-9, 22, 152), None)):
    s.part('twig', 2); b = s.ring((side * 2, 27, 121), 4, 4, 4, axis='back'); e = s.ring(((tip[0]) * .6, (27 + tip[1]) / 2, 137), 3, 3, 4, axis='back')
    s.between(b, e, BARK2, both=False); s.fan(e, tip, WOOD)

# ---- head: the split end of the log. Upper jaw and skull, then the lower jaw.
s.part('head')
def hsec(back, pts): return s.cut([(x, u, back) for x, u in pts])
H = [hsec(-86, [(0, 53), (16, 50), (25, 40), (25, 28), (18, 20), (0, 20)]),
     hsec(-102, [(0, 54), (18, 50), (27, 40), (27, 27), (19, 21), (0, 23)]),
     hsec(-118, [(0, 52), (17, 49), (26, 39), (26, 27), (19, 22), (0, 24)]),
     hsec(-131, [(0, 51), (16, 47), (24, 38), (24, 28), (17, 23), (0, 25)])]
def hcol(seg):
    def f(k):
        m = min(k, 9 - k)
        if m == 4: return MOUTH
        if seg == 0 and m == 0: return BARK
        return [BARK, BARK2, BARK, DARK][m]
    return f
s.between(T[0], H[0], [BARK, BARK2, BARK, BARK2, BELLY]); s.between(H[0], H[1], hcol(0)); s.between(H[1], H[2], hcol(1)); s.between(H[2], H[3], hcol(2))


def sawn(loop, cx, cu, back, deep, rings=6):
    """The sawn end of a log: rings of the grain, one inside the other, round a dark heart."""
    old = loop; r = len(loop)
    for f, col, d, ox, ou in ((.84, BARK2, 1, 0, 0), (.66, WOOD, 2, -1, 0), (.54, RING, 2.5, -2, -1), (.36, WOOD, 3, -3, -1), (.24, RING, 3.2, -4, -2), (.12, WOOD, 3.5, -4.5, -2))[:rings]:
        new = [s.v(cx + ox + (s.P[i][0] - cx) * f, cu + ou + (s.P[i][1] - cu) * f, back - d, label=s.L[i], new=True) for i in loop]
        for k in range(r):                                         # one wedge split out of the grain: it runs from the heart to the bark
            j = (k + 1) % r; s.quad(old[k], old[j], new[j], new[k], CORE if k == 2 and f < .8 else col, k % 2)
        old = new
    s.fan(old, (cx - 5, cu - 2, back - deep), RING)


sawn(H[3], 0, 37, -131, 4)
def jsec(back, w, top, bot): return s.cut([(0, top - 3, back), (w * .75, top - 1, back), (w, top, back), (w * .8, bot + 2, back), (0, bot, back)])
J = [jsec(-84, 17, 19, 11), jsec(-100, 25, 17, 5), jsec(-116, 24, 17, 5), jsec(-130, 21, 18, 7)]
for a, b in zip(J, J[1:]): s.between(a, b, [MOUTH, GUM, BARK2, BELLY])
sawn(J[-1], 0, 13, -130, 4, 3); s.fan(J[0], (0, 16, -80), DARK)


def splinter(part, base, tip, w):
    s.part(part); x, u, b = base
    q = [s.v(x, u, b - w, new=True), s.v(x + w * (1 if x > 0 else -1) * .6, u, b, new=True), s.v(x, u, b + w, new=True), s.v(x - w * (1 if x > 0 else -1) * .6, u, b, new=True)]
    s.fan(q, tip, WOOD); s.cap(q, WOOD)


for side in (1, -1):
    for x, b, ln, w in ((19, -128, 9, 3), (23, -116, 6, 3), (24, -105, 8, 3)):
        splinter('head', (side * (x - 2), 24, b), (side * x, 24 - ln, b - 1), w)
    for x, b, ln, w in ((15, -128, 8, 3), (20, -120, 5, 3), (21, -109, 7, 3)):
        splinter('jaw', (side * x, 15, b), (side * (x + 1), 15 + ln, b), w)
splinter('head', (8, 27, -131), (8, 17, -134), 3); splinter('head', (-8, 27, -131), (-8, 19, -134), 3)

# eyes: a knot in the wood with an ember of rot-light in it
for side in (1, -1):
    s.part('head')
    out = np.array((side * .9, .35, -.25)); out /= np.linalg.norm(out)
    c = np.array((side * 21, 45, -108), float)
    a = s.ring(tuple(c), 10, 8, 6, axis=tuple(out)); b = s.ring(tuple(c + out * 5), 6, 4.5, 6, axis=tuple(out))
    d = s.ring(tuple(c + out * 3.5), 3.4, 3.2, 6, axis=tuple(out))
    s.between(a, b, BARK2, both=False); s.between(b, d, DARK, both=False); s.fan(d, tuple(c + out * 5), h(7, 6, 56))


# ---- legs: roots
def leg(side, pts, labs, toes, cuts, hind):
    s.part(('hip' if hind else 'leg') + ('R' if side < 0 else 'L'))
    path = [((side * p[0], p[1], p[2]), p[3], p[4]) for p in pts]
    s.limb(path, lambda i, k: [BARK, BARK2, BARK2, BARK, BARK2, BARK2][i % 6] if k % 3 else BARK, ridge=(0, 1, 0), sides=[6, 6, 6, 5, 5, 5], stagger=False, labels=labs, start=s.opening(side, cuts, 3), end='cap')
    fx, fz = path[-1][0][0], path[-1][0][2]
    for (tx, tz), (base, tip) in zip(toes, TOE[(side, hind)]):        # three root toes
        a = [s.v(fx, 8, fz, label=base, new=True), s.v(fx + side * 3, 0, fz - 5, label=base, new=True), s.v(fx + side * 3, 0, fz + 5, label=base, new=True)]
        s.fan(a, s.v(side * tx, 0, tz, label=tip), DARK); s.cap(a, BARK2)


TOE = {(-1, False): ((58, 59), (60, 61), (62, 63)), (1, False): ((73, 74), (75, 76), (77, 78)),
       (-1, True): ((11, 12), (13, 14), (15, 16)), (1, True): ((28, 29), (30, 31), (32, 33))}
for side in (1, -1):
    r = side < 0
    leg(side, [(22, 29, -70, 11, 13), (31, 23, -62, 10, 11), (39, 18, -56, 9, 9), (40, 12, -56, 7, 7), (41, 6, -57, 7, 7), (45, 2, -59, 8, 8)],
        [72, 72, 69, 70, 64, 66] if r else [87, 87, 84, 85, 79, 81], ((55, -48), (62, -60), (52, -73)), T[1:3], False)
    leg(side, [(22, 26, 14, 12, 14), (33, 24, 12, 11, 12), (43, 22, 11, 9, 10), (41, 14, 10, 7, 8), (39, 6, 10, 7, 7), (45, 2, 11, 8, 8)],
        [27, 27, 23, 25, 17, 19] if r else [44, 44, 40, 42, 34, 36], ((52, 25), (60, 13), (52, 1)), T[4:6], True)


# ---- branch stubs, sawn and snapped, pale at the end with a dark heart
def stub(base, tip, r0, r1, lab, part='stub'):
    s.part(part, lab); b, t = np.array(base, float), np.array(tip, float); ax = t - b; ax /= np.linalg.norm(ax)
    a = s.ring(tuple(b), r0, r0, 6, axis=tuple(ax)); m = s.ring(tuple(b + (t - b) * .45), r1 * 1.05, r1 * 1.05, 6, axis=tuple(ax))
    e = s.ring(tuple(t), r1, r1, 6, axis=tuple(ax))
    for k in range(6):                                             # a ragged break
        s.move(e[k], up=(4, 0, -1, 3, -2, 0)[k])
    s.between(a, m, BARK2, both=False); s.between(m, e, BARK, both=False)
    inner = s.ring(tuple(t - ax * 1), r1 * .55, r1 * .55, 6, axis=tuple(ax)); s.between(e, inner, WOOD, both=False); s.fan(inner, tuple(t + ax * .5), CORE)


stub((6, 44, -54), (20, 80, -42), 13, 9, 89)
stub((15, 62, -47), (34, 70, -54), 6, 4, 89)
stub((-10, 42, 6), (-28, 70, 22), 11, 8, 46)
stub((1, 36, 52), (-2, 54, 66), 6, 4, 8)
# a green shoot from the shoulder stub: the log is still trying to grow
s.part('leaf', 89); s.bar([(19, 74, -43), (24, 81, -42)], 2, BARK2, n=3)
s.blade((24, 80, -42), (37, 84, -50), 10, (0, 1, -.2), MOSS2, edge=MOSS)
s.blade((23, 80, -42), (26, 93, -31), 9, (1, .2, .2), MOSS2, edge=MOSS)
# shelf fungus on the left flank
def fungus(c, r, side=1):
    s.part('fungus', 46); x, u, b = c
    rim = [s.v(x + side * r * .95 * math.sin(math.pi * k / 4), u - 1, b - r * math.cos(math.pi * k / 4), new=True) for k in range(5)]
    top = s.v(x - side * 1, u + r * .45, b, new=True); bot = s.v(x - side * 1, u - r * .4, b, new=True)
    for k in range(4): s.tri(rim[k], rim[k + 1], top, CAP); s.tri(rim[k + 1], rim[k], bot, GILL)
    s.tri(rim[0], top, bot, CAP); s.tri(top, rim[4], bot, CAP)




s.graft('stub', onto=['body'])

# ---- labels: the trunk rings and legs carry theirs already; what is left takes the label of the stretch of log it stands on
NPC = 13029
pivots = set(skeleton.pins(s, NPC) or [])
STRETCH = lambda b: 56 if b < -84 else 93 if b < -60 else 89 if b < -36 else 92 if b < -18 else 45 if b < 3 else 46 if b < 40 else 8 if b < 60 else 6 if b < 100 else 2
for f, p in zip(s.F, s.part_of):
    for v in f:
        if isinstance(s.L[v], str):
            if p == 'jaw': s.L[v] = 56 if s.P[v][2] > -90 else 54
            elif p == 'head': s.L[v] = 56
            elif p == 'twig': s.L[v] = 2
            elif p != 'pin': s.L[v] = STRETCH(s.P[v][2])
s.grain('body', along=(0, 0, 1), share=.3, step=4, run=3, seed=3, only=None)

m = s.finish(); skeleton.face_labels(m, NPC); m.save('model.bin'); print(len(s.F), 'triangles; pivots', sorted(pivots))
