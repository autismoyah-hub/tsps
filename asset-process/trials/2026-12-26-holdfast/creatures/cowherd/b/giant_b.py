"""The giant who flies his cow like a kite, upright in an open stance. Places are (x, up, back); half a body on x >= 0, then its like, then a few points of one side moved."""
import os, sys
import numpy as np
from osrskit.pull import Skin, ring, A
from osrskit.colour import hsl
HERE = os.path.dirname(os.path.abspath(__file__))
SKIN, SKIN2, HIDE, HIDE2, BELT, HAIR, HAIR2, DARK, WHITE = hsl(4, 4, 55), hsl(4, 4, 46), hsl(4, 5, 22), hsl(4, 5, 17), hsl(4, 7, 23), hsl(6, 0, 52), hsl(6, 0, 42), hsl(4, 5, 7), hsl(5, 1, 84)
JOINTS = ['pelvis', 'waist', 'chest', 'neck', 'head', 'jaw', 'beard', 'beard2', 'skirt'] + [j + e for e in 'LR' for j in ('thigh', 'shin', 'foot', 'arm', 'fore', 'hand', 'fingers', 'thumb')]
JL = lambda j: j + '_l'
unit = lambda v: A(v) / np.linalg.norm(v)


def dissolve(s):
    """Points on an edge between two faces only are of no use any more."""
    on = {i for f in s.named('seam') for i in s.F[f]}
    for i in {i for p in s.F.values() for i in p} - on:
        fs = [f for f, p in s.F.items() if i in p]
        if len(fs) == 2: [s.F[f].remove(i) for f in fs]
    s.check('dissolve')


def tones(s, fs, lit, dark, d=(.35, .5, -.8), at=.1):
    """Two steps of one paint, by the way a plane looks."""
    for f in fs: s.col[f] = lit if s.normal(f) @ unit(d) > at else dark


# ---------------------------------------------------------------- the trunk, from the belt up. c0 is the middle in front, c6 the middle behind
belt0 = [(0, 150, -36), (28, 150, -31), (51, 150, -12), (60, 150, 14), (51, 150, 41), (27, 150, 58), (0, 150, 61)]
belt1 = [(0, 167, -38), (29, 167, -33), (53, 167, -13), (61, 167, 14), (52, 167, 42), (28, 167, 59), (0, 167, 62)]
s = Skin(belt0, belt1, paint=BELT, joint='waist')
for i in s.F[s.near]: s.L[i] = 'pelvis'
R = [s.F[s.far][:]]; W = {}
up = s.far


def rise(pts, joint, name, paint):
    global up
    up = s.pull(up, to=pts, joint=joint, name=name, paint=paint)
    for i, f in enumerate(s.walls): W[name, i] = f


rise([(0, 187, -43), (31, 186, -37), (56, 188, -14), (64, 187, 15), (56, 188, 43), (29, 186, 60), (0, 187, 63)], 'waist', 'belly', HIDE)
rise([(0, 206, -40), (30, 207, -38), (53, 199, -17), (60, 196, 13), (53, 199, 42), (28, 206, 60), (0, 206, 62)], 'chest', 'rib', HIDE)
rise([(0, 219, -33), (26, 228, -29), (49, 226, -13), (55, 224, 14), (51, 226, 38), (27, 228, 57), (0, 226, 59)], 'chest', 'breast', HIDE)
rise([(0, 243, -14), (18, 245, -15), (41, 245, -5), (51, 247, 15), (42, 246, 36), (23, 247, 49), (0, 247, 51)], 'chest', 'yoke', HIDE)
rise([(0, 252, -6), (13, 253, -5), (23, 255, 4), (28, 257, 18), (23, 258, 33), (13, 258, 42), (0, 258, 44)], 'chest', 'nape', HIDE)
rise([(0, 257, -3), (12, 258, -1), (22, 261, 7), (27, 264, 18), (22, 267, 32), (12, 268, 41), (0, 268, 44)], 'neck', 'neck', SKIN)


# ---------------------------------------------------------------- the head: nose, eye and brow are its own rings
def col(c0, c1, c2, c3, c4, c5, c6): return [c0, c1, c2, c3, c4, c5, c6]


rise(col((0, 253, -21), (11, 254, -18), (21, 258, -7), (27, 264, 7), (28, 268, 23), (16, 269, 40), (0, 269, 45)), 'jaw', 'chin', SKIN)
for i in s.F[up]:
    if s.P[i][2] > 15: s.L[i] = 'head'
rise(col((0, 265, -29), (10, 266, -26), (21, 267, -14), (29, 270, 5), (31, 272, 22), (18, 272, 43), (0, 272, 48)), 'jaw', 'lip', SKIN)
for i in s.F[up]:
    if s.P[i][2] > 15: s.L[i] = 'head'
rise(col((0, 273, -31), (11, 271, -27), (22, 273, -15), (30, 275, 5), (32, 276, 22), (19, 276, 44), (0, 276, 49)), 'head', 'mouth', SKIN)
rise(col((0, 277, -44), (13, 277, -34), (23, 280, -18), (31, 281, 5), (32, 282, 22), (19, 282, 45), (0, 282, 50)), 'head', 'under', SKIN)
rise(col((0, 283, -50), (13, 283, -36), (24, 285, -19), (31, 287, 4), (32, 288, 22), (19, 288, 45), (0, 288, 50)), 'head', 'nose', SKIN)
rise(col((0, 292, -37), (6, 291.5, -28), (22, 292.5, -20), (31, 292, 3), (32, 293, 22), (19, 293, 45), (0, 293, 50)), 'head', 'eye', SKIN)
rise(col((0, 299, -33), (6, 297, -28.5), (22, 298.5, -20.5), (31, 298, 3), (32, 298, 22), (19, 297, 44), (0, 296, 49)), 'head', 'lid', SKIN)
rise(col((0, 302, -35), (7, 302, -34), (25, 304, -25), (31, 304, 2), (31, 304, 22), (18, 302, 43), (0, 300, 48)), 'head', 'brow', SKIN)
rise(col((0, 313, -27), (12, 312, -24), (22, 311, -13), (27, 312, 5), (25, 312, 22), (14, 313, 35), (0, 313, 38)), 'head', 'fore', SKIN)
top = s.pull(up, to=[(0, 320, -8), (12, 318, -4), (13, 318, 12), (0, 320, 20)], joint='head', name='crown', paint=SKIN)

# the back of the head needs none of the face's rings: two calm rows, and the hair is pulled out of them
rows = [('mouth', 'under', 'nose'), ('eye', 'lid', 'brow')]; hair = []
s.merge([W['chin', 4], W['lip', 4]]); s.merge([W['chin', 5], W['lip', 5]])
for r in rows:
    for c in (4, 5): hair.append(s.merge([W[n, c] for n in r]))
ear = s.merge([W['under', 3], W['nose', 3], W['eye', 3]]); above = s.merge([W['lid', 3], W['brow', 3]]); s.merge([W['lip', 3], W['mouth', 3]]); s.merge([W['lip', 2], W['mouth', 2]]); s.merge([W['under', 2], W['nose', 2], W['eye', 2]]); s.merge([W['lid', 2], W['brow', 2]])
for n in (('belly', 'rib'), ('breast', 'yoke')):                      # a calm back
    for c in (4, 5): s.merge([W[q, c] for q in n])
dissolve(s)
hs = s.pull(hair + [above], by=(0, -1, 1.5), scale=(1.17, 1.06, 1.1), name='hair', joint='head', paint=HAIR)
hw = list(s.walls)
s.move((36, 305, 1), to=(34.5, 303, 9)); s.move((37, 306, 23), by=(-1, 1, 0))              # the hair begins aslant before the ear
for q, t in (((9, 270, 48), (9, 255, 57)), ((26, 270, 36), (27, 256, 44))):     # points of the hair, out of its lower edge
    f = s.at(q, (0, -.4, 1) if t[0] < 20 else (1, -.3, .5), among=hs); s.tuft(f, s.edge(q, f), t, deep=.55)
f = s.at((34, 278, 24), (1, 0, 0), among=[f for f in s.named('hair')]); s.tuft(f, s.edge((35, 270, 25), f), (36, 258, 30), deep=.5)
tones(s, s.named('hair'), HAIR, HAIR2, (.4, .7, .5), .25)
e1 = s.pull(ear, to=[(37, 290, 10), (42, 290, 20), (38, 280, 20), (33, 276, 11), (35, 284, 5)], name='ear', joint='head', paint=SKIN)
s.tip(e1, (34, 284, 14), paint=SKIN2)

# mouth, brow, eye
s.col[W['under', 0]] = SKIN2
s.tip(W['mouth', 0], (0, 268, -22), paint=DARK, joint='head')
b = s.pull(W['brow', 1], to=[(5, 297, -32.5), (5, 303, -36), (24, 307, -28), (28, 300, -22)], name='eyebrow', paint=HAIR, joint='head'); tones(s, s.named('eyebrow'), HAIR, HAIR2, (0, 1, -1), .2)
e = W['lid', 1]; s.col[e] = WHITE; p, q = s.split(e, (11, 291.8, -25.6), (11, 297.5, -26))
o = max((p, q), key=lambda f: s.centre(f)[0]); s.col[min((p, q), key=lambda f: s.centre(f)[0])] = SKIN2
p, q = s.split(o, (16, 292.1, -22.9), (16, 298, -23.6)); s.col[min((p, q), key=lambda f: s.centre(f)[0])] = DARK

# the V at the neck: an edge from corner to corner
P = lambda name, i, k: min(s.F[W[name, i]], key=lambda j: np.linalg.norm(s.P[j] - A(k)))
for name, i, a, b in (('yoke', 0, (0, 219, -33), (18, 245, -15)), ('nape', 1, (18, 245, -15), (23, 255, 4))):
    x, y = s.split(W[name, i], P(name, i, a), P(name, i, b)); s.col[max((x, y), key=lambda f: s.centre(f)[1] - 2 * s.centre(f)[0])] = SKIN
s.col[W['nape', 0]] = SKIN

# ---------------------------------------------------------------- the arm, out of the armhole; the hide's edge is a dark lip
hole = [W['breast', 2], W['breast', 3], W['yoke', 2], W['yoke', 3]]
hole = s.merge(hole)
lip = s.pull(hole, to=[(61, 202, 13), (55, 206, -11), (48, 236, -8), (54, 245, 15), (48, 236, 34), (55, 206, 37)], name='lip', paint=HIDE2, joint='chest')


def limb(f, rings):
    for c, w, d, ax, first, joint, bump in rings:
        r = ring(c, w, d, 6, ax, first, side=(0, 0, -1)); m = A(c); r = [m + (q - m) * k for q, k in zip(r, bump)]; f = s.pull(f, to=r, joint=JL(joint), name=joint + 'w', paint=SKIN)
    return f


J = (1, 1, 1, 1, 1, 1)
a = s.pull(lip, to=ring((68, 224, 14), 23, 24, 6, (.92, -.38, 0), 30, side=(0, 0, -1)), joint='chest', name='cap', paint=SKIN)
a = limb(a, [((80, 213, 17), 26, 27, (.76, -.65, .02), 0, 'arm', J),
             ((90, 191, 18), 26, 25, (.45, -.89, .02), 30, 'arm', (1, 1.05, 1, 1, 1, 1)),
             ((97, 172, 21), 21, 20, (.55, -.83, 0), 30, 'arm', J),
             ((106, 160, 20), 22, 21, (.93, -.35, -.1), 30, 'fore', J),
             ((123, 162, 13), 24, 22, (.96, .12, -.25), 0, 'fore', J),
             ((143, 163, 8), 16, 15, (.95, .2, -.25), 30, 'fore', J)])
H0 = A((149, 164, 5)); h = unit((.72, .56, -.40)); p = A((-.40, -.05, -.92)); p = unit(p - h * (p @ h)); t = np.cross(p, h); t = t if t[1] > 0 else -t
loc = lambda u, v, w: H0 + h * u + t * v + p * w                    # along the hand, to the thumb, out of the palm
quad = lambda *q: [loc(*x) for x in q]
a = s.pull(a, to=quad((5, 14, -8), (4, 15, 8), (4, -14, 9), (5, -14, -8)), joint=JL('hand'), name='palm', paint=SKIN)
a = s.pull(a, to=quad((30, 18, -10), (26, 18, 7), (25, -18, 7), (28, -19, -9)), joint=JL('hand'), name='back')
bw = list(s.walls)
a = s.pull(a, to=quad((47, 17, 3), (35, 18, 14), (33, -18, 14), (42, -19, 3)), joint=JL('fingers'), name='knuck')
a = s.pull(a, to=quad((48, 18, 21), (36, 17, 21), (35, -18, 20), (45, -18, 21)), joint=JL('fingers'), name='mid')
cuts = [(9.5,), (0,), (-9,)]; f = a; fing = []
for (v,) in cuts:
    F = s.F[f]; pp = [(s.P[i] - H0) @ t for i in F]; L = lambda u0, w0, u1, w1: loc(u0 + (u1 - u0) * (18 - v) / 36, v, w0 + (w1 - w0) * (18 - v) / 36)
    x, y = s.split(f, L(48, 21, 45, 21), L(36, 21, 35, 20)); hi = max((x, y), key=lambda f: s.centre(f) @ t); fing.append(hi); f = y if hi == x else x
fing.append(f)
for k, f in enumerate(fing):
    vs = [18, 9.5, 0, -9, -18]; a1, b1 = vs[k] - 1, vs[k + 1] + 1; d = (0, 3, 2, -3)[k]
    s.pull(f, to=quad((37, a1, 35 + d), (27 - d * .6, (a1 + b1) / 2, 29 + d), (37, b1, 35 + d)), joint=JL('fingers'), name=f'tip{k}')
    s.dye([x for x in s.walls if abs(s.normal(x) @ t) > .75], SKIN2)
f = max(bw, key=lambda f: s.normal(f) @ t)
f = s.pull(f, to=quad((25, 29, -2), (24, 27, 11), (12, 27, 12), (11, 29, -1)), joint=JL('thumb'), name='thumb0')
s.pull(f, to=quad((33, 34, 16), (30, 28, 22), (22, 29, 23), (23, 36, 17)), joint=JL('thumb'), name='thumb1')

# ---------------------------------------------------------------- the skirt: from the belt to a ragged hem, and up again inside it
hem = [(0, 109, -58), (16, 77, -93), (30, 107, -56), (48, 88, -86), (53, 112, -38), (84, 93, -55), (68, 114, -10), (91, 97, -10), (68, 113, 18), (80, 94, 34), (55, 109, 48), (37, 89, 65), (0, 105, 66)]
f = s.pull(s.near, to=hem, joint='skirt', name='skirt', paint=HIDE)
for w in s.walls:                                                   # one side of every fold is the darker step
    c = s.centre(w) - A((0, 0, 12)); tau = unit(np.cross((0, 1, 0), c)); s.col[w] = HIDE2 if s.normal(w) @ tau > .12 else HIDE
f = s.pull(f, to=[(0, 125, -30), (25, 125, -27), (46, 125, -10), (55, 126, 15), (47, 125, 41), (25, 125, 53), (0, 125, 56)], joint='pelvis', name='lining', paint=HIDE2)

# ---------------------------------------------------------------- legs
b = f; x, y = s.split(b, (25, 125, -27), (25, 125, 53), via=[(5, 108, -4), (5, 108, 38)])
leg = max((x, y), key=lambda f: s.centre(f)[0]); s.dye([x, y], HIDE2)


def shank(f, rings):
    for c, w, d, first, joint in rings: f = s.pull(f, to=ring(c, w, d, 6, (0, 1, 0), first), joint=JL(joint), name=joint + 'w', paint=SKIN)
    return f


leg = shank(leg, [((38, 104, 16), 32, 29, 30, 'thigh'), ((44, 85, 13), 26, 27, 0, 'thigh'), ((47, 68, 12), 29, 26, 30, 'shin'), ((50, 51, 24), 28, 27, 0, 'shin'), ((50, 34, 38), 21, 20, 30, 'shin'), ((50, 23, 40), 20, 21, 30, 'foot')])
fw = unit((.2, 0, -1)); sd = A((-fw[2], 0, fw[0])); foot = lambda u, y, v: A((50, y, 40)) + sd * u + fw * v
sole = s.pull(leg, to=[foot(0, 0, 21), foot(19, 0, 12), foot(18, 0, -13), foot(0, 0, -25), foot(-18, 0, -13), foot(-20, 0, 12)], joint=JL('foot'), name='heel')
fr = [f for f in s.walls if s.normal(f) @ fw > .35]; print('front of the heel', len(fr))
f = s.pull(fr, to=[foot(-20, 0, 26), foot(-16, 20, 27), foot(1, 23, 28), foot(16, 18, 26), foot(20, 0, 26)], joint=JL('foot'), name='step')
f = s.pull(f, to=[foot(-25, 0, 43), foot(-24, 13, 42), foot(-3, 15, 42), foot(24, 9, 37), foot(26, 0, 37)], joint=JL('foot'), name='ball')
us = [-25, -11, -1, 9, 18, 26]; toes = []
topy = lambda u: 13 + (u + 24) * 2 / 21 if u < -3 else 15 - (u + 3) * 6 / 27
fz = lambda u: 43 - max(0, (u + 3)) * 5.5 / 29
for k in range(1, 5):
    u = us[k]; x, y = s.split(f, foot(u, topy(u), fz(u)), foot(u, 0, fz(u))); lo = min((x, y), key=lambda f: s.centre(f) @ sd); toes.append(lo); f = y if lo == x else x
toes.append(f)
for k, f in enumerate(toes):
    a1, b1 = us[k] + 1, us[k + 1] - 1; v = (60, 58, 56, 52, 46)[k]; yt = (10, 9, 8.5, 8, 7)[k]
    s.pull(f, to=[foot((a1 + b1) / 2, 0, v), foot(a1 + .5, yt - 1, v), foot(b1 - .5, yt - 1, v)], joint=JL('foot'), name=f'toe{k}'); s.dye([x for x in s.walls if abs(s.normal(x) @ sd) > .7], SKIN2)


# bare muscle: what looks up or ahead is the lighter step, what looks down or away the darker; the borders are the edges of the planes
for n in ('cap', 'armw', 'forew', 'palm', 'back', 'knuck', 'thighw', 'shinw', 'footw', 'heel'): tones(s, s.named(n), SKIN, SKIN2, (.25, .7, -.65) if n[0] in 'cafpbk' and n != 'footw' else (.3, .45, -.8), -.05)
s.dye([W['mouth', 1], W['under', 1]], SKIN2)

# ---------------------------------------------------------------- the beard, a piece sunk into the jaw; it is blown straight ahead
g = Skin([(0, 247, -4), (20, 251, 0), (35, 267, 12), (32, 279, 5), (13, 264, -18), (0, 263, -20)], [(0, 234, -26), (20, 239, -23), (33, 254, -17), (32, 268, -20), (16, 263, -35), (0, 261, -38)], paint=HAIR, joint='jaw')
for i in g.F[g.far]: g.L[i] = 'beard'
f = g.pull(g.far, to=[(0, 257, -70), (15, 261, -66), (29, 260, -57), (31, 249, -53), (18, 235, -57), (0, 231, -61)], joint='beard2', name='mass'); mw = [g.at(q, among=g.walls) for q in ((7, 261, -52), (22, 263, -44), (31, 258, -37), (26, 244, -38), (9, 235, -43))]
for w, a, b, q in ((1, (16, 263, -35), (29, 260, -57), (27, 268, -84)), (2, (32, 268, -20), (31, 249, -53), (38, 256, -86)), (3, (33, 254, -17), (18, 235, -57), (31, 239, -86))):       # shorter locks that stand off the sides
    x, y = g.split(mw[w], g.pt(a, mw[w]), g.pt(b, mw[w])); g.tip(max((x, y), key=lambda f: -g.centre(f)[2]), q, joint='beard2')
g.add(g.edge((0, 243, -65), f), to=(0, 249, -66)); up_, lo_ = g.split(f, (0, 249, -66), (31, 249, -53), via=[(15, 248, -62)])      # four locks a side, two over two
up_, lo_ = sorted((up_, lo_), key=lambda q: -g.centre(q)[1]); A_ = g.split(up_, (15, 261, -66), g.pt((15, 248, -62))); C_ = g.split(lo_, g.pt((15, 248, -62)), (18, 235, -57)); side = lambda q: g.centre(q)[0]
for f, q in ((min(A_, key=side), (0, 263, -124)), (max(A_, key=side), (30, 257, -112)), (min(C_, key=side), (0, 242, -114)), (max(C_, key=side), (24, 242, -118))): g.tip(f, q, joint='beard2')
tones(g, g.F, HAIR, HAIR2, (.45, .85, -.2), .1)
g.mirror()

# the moustache lies over the mouth, its ends run ahead with the beard
B = Skin([(0, 278, -34), (13, 276, -29), (23, 267, -19), (12, 266, -26), (0, 271, -32)], [(0, 277, -42), (12, 275, -39), (25, 264, -30), (13, 262, -36), (0, 270, -43)], paint=HAIR, joint='head')
e = B.edge((18, 263, -33), B.far); q = B.split(B.far, (12, 275, -39), (13, 262, -36)); B.tip(max(q, key=lambda f: B.centre(f)[0]), (31, 257, -68), joint='head')
tones(B, B.F, HAIR, HAIR2, (.2, .9, -.4), .1)
B.mirror()

s.mirror()
for o in (s, g, B): o.L = [q.replace('_l', 'L').replace('_r', 'R') for q in o.L]
# no two halves are alike
for o, q, by in ((s, (-16, 77, -93), (-5, -8, 5)), (s, (-48, 88, -86), (4, 6, 4)), (s, (-91, 97, -10), (5, -4, -9)), (s, (-37, 89, 65), (-4, 4, 0)), (s, (-27, 256, 44), (2, -3, 1)),
                 (g, (0, 262, -124), (5, 1, 0)), (g, (0, 242, -114), (-6, 1, 5)), (g, (-30, 257, -112), (0, 3, 9)), (g, (-24, 242, -118), (0, -2, 12)), (g, (-27, 268, -84), (3, 1, -8)), (B, (-31, 257, -68), (0, 1, 6))):
    o.move(q, by=by)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'giant.bin')
    for n, o in (('body', s), ('beard', g), ('moustache', B)): print(n, len(o.tris()[1]), o.through())
    V, T, C, L = s.save(out, JOINTS, more=(g, B)); import collections; print(dict(collections.Counter(L[i] for i in T[:, 0]))); print(len(T), 'faces', V.min(0), V.max(0), sorted(set(JOINTS) - set(L)))
