"""Grapple goose: one closed skin, drawn half and mirrored. Places are (x, up, back), read off ref/sculpt.png at 112 units high; paints after ref/one.png."""
import numpy as np
from osrskit.pull import Skin
from osrskit.colour import hsl as h
SLATE, WING, SLATE_D = h(40, 0, 43), h(40, 0, 36), h(40, 0, 26)               # back and tail; wings and rump; the shaded steps of the feathers
BUFF, BUFF_D, BUFF_L = h(6, 1, 71), h(6, 1, 59), h(6, 1, 78)                  # face, neck side, belly
BLACK, BLACK_D = h(5, 0, 17), h(5, 0, 11)                                     # legs, bill
HORN, HORN_D = h(4, 0, 60), h(4, 0, 42)                                       # claws
EYE, GAPE = h(0, 0, 2), h(1, 2, 9)
A = lambda q: np.array(q, float)

# ---- the trunk: half rings from the ridge to the keel:  R ridge, a, b edge of the back, m flank, c border of the paints, d, e, K keel
C = [(0, 82, -52), (10, 82, -51), (17, 77, -50), (21, 73, -50), (24, 70, -50), (16, 60, -62), (8, 59, -69), (0, 56, -71)]
D = [(0, 85, -43), (11, 84, -42), (21, 80, -40), (28, 73, -43), (33, 64, -44), (26, 46, -52), (9, 43, -62), (0, 43, -64)]
E = [(0, 90, -20), (14, 88, -21), (26, 83, -24), (33, 70, -36), (38, 55, -37), (28, 37, -48), (10, 32, -57), (0, 32, -58)]
F = [(0, 95, 0), (17, 92, -1), (29, 87, 2), (41, 61, -14), (40, 50, -24), (32, 34, -31), (13, 22, -41), (0, 21, -41)]

G = [(0, 100, 17), (17, 96, 14), (31, 87, 14), (43, 67, 8), (42, 48, -12), (33, 36, -5), (13, 28, -4), (0, 28, -4)]
H = [(0, 104, 31), (16, 98, 26), (31, 85, 22), (43, 67, 16), (46, 54, 10), (26, 44, 21), (12, 42, 22), (0, 42, 22)]
I = [(0, 100, 37), (9, 99, 37), (24, 84, 34), (34, 68, 30), (33, 54, 27), (22, 48, 28), (11, 48, 29), (0, 48, 29)]
N1 = [(0, 81, -68), (8, 80, -68), (13, 77, -67), (18, 73, -66), (15, 63, -73), (8, 58, -76), (0, 56, -76)]
N2 = [(0, 80, -83), (6, 79, -83), (10, 77, -82), (13, 74, -81), (13, 65, -84), (7, 58, -84), (0, 57, -84)]
HB = [(0, 81, -96), (5, 81, -96), (9, 79, -94), (12, 75, -91), (12, 66, -93), (7, 59, -93), (0, 58, -92)]
HM = [(0, 78, -106), (4, 78, -106), (7, 76, -106), (10, 69, -107), (10, 65, -105), (6, 59, -104), (0, 57, -104)]
HF = [(0, 75, -110), (3, 74, -110), (6, 70, -109), (8, 66, -107), (7, 63, -107), (4, 60, -108), (0, 60, -108)]

s = Skin(E, F, paint=SLATE, joint='chest')
front, back = s.near, s.far
def holds(*q):
    """The face (not the seam) that has all these places for corners."""
    ids = [s.pt(p) for p in q]; r = [f for f, p in s.F.items() if 'seam' not in s.names[f] and all(i in p for i in ids)]; assert r, q; return r[0]
def cutf(p, q, via=()): return s.split(holds(p, q), s.pt(p), s.pt(q), via)

def between(X, Y, paints):
    for i, c in enumerate(paints):
        if c is not None: s.dye(holds(X[i], X[i + 1], Y[i], Y[i + 1]), c)
BODY, BREAST = [SLATE] * 4 + [BUFF, BUFF_D, BUFF_D], [SLATE] * 4 + [BUFF, BUFF, BUFF]
between(E, F, BODY)
back = s.pull(back, to=G, joint='pelvis'); between(F, G, BODY)
back = s.pull(back, to=H, joint='pelvis'); between(G, H, [SLATE] * 4 + [WING] * 3)
back = s.pull(back, to=I); between(H, I, [SLATE] * 3 + [SLATE, WING, WING, WING])
front = s.pull(front, to=D, joint='chest'); between(D, E, BREAST)
front = s.pull(front, to=C, joint='neck'); between(C, D, [SLATE] * 4 + [BUFF_L, BUFF, BUFF])
s.weld(s.pt(C[3]), s.pt(C[4])); C = C[:3] + C[4:]
NECK = [SLATE] * 3 + [BUFF, BUFF_D, BUFF_D]
front = s.pull(front, to=N1, joint='neck'); between(N1, C, NECK)
front = s.pull(front, to=N2, joint='neck2'); between(N2, N1, NECK)
front = s.pull(front, to=HB, joint='neck2'); between(HB, N2, NECK)
front = s.pull(front, to=HM, joint='head'); between(HM, HB, [BUFF_L, BUFF_L, BUFF_L, BUFF_L, BUFF, BUFF_D])
front = s.pull(front, to=HF, joint='head'); between(HF, HM, [BUFF_L, BUFF_L, BUFF_L, BUFF, BUFF, BUFF_D])

# ---- the rump and the stub of a tail
rest = s.split(back, s.pt(I[1]), (0, 83, 44), via=[(12, 83, 44)]); tail = holds(I[0], I[1], (12, 83, 44))
s.split(holds(I[3], I[4], (12, 83, 44)), s.pt((12, 83, 44)), (0, 59, 41), via=[(21, 74, 40), (14, 60, 42)])
cutf(I[2], (21, 74, 40)); cutf(I[3], (14, 60, 42)); cutf(I[4], (14, 60, 42))
s.dye(holds((0, 59, 41), I[5]), WING)
def drag(f, way, **k):
    """Pull a face so that each of its corners goes where `way` says (the corner of the first place to the first new place ..)."""
    old = list(s.F[f]); ids = [s.pt(p, f) for p, _ in way]; r = s.pull(f, by=(0, 0, 0), **k); r = r if isinstance(r, int) else r[0]
    new = dict(zip(old, s.F[r]))
    for i, (_, q) in zip(ids, way): s.P[new[i]] = A(q)
    return r
T0, T1, T2 = [(0, 100, 37), (9, 99, 37), (12, 83, 44), (0, 83, 44)], [(0, 102, 41), (9, 101, 41), (11, 87, 46), (0, 87, 46)], [(0, 112, 61), (8, 110, 56), (8, 108, 57), (0, 110, 62)]
tail = drag(tail, list(zip(T0, T1)), joint='tail', name='tail'); tail = drag(tail, list(zip(T1, T2)), name='tail2')
s.dye([holds(T0[2], T0[3], T1[2]), holds(T1[2], T1[3], T2[2])], WING)

# ---- the wing shut on the flank: two feathers, each a wedge that stands off behind
s.merge([holds(D[2], D[3], E[2]), holds(D[3], D[4], E[3])]); s.merge([holds(E[2], E[3], F[2]), holds(E[3], E[4], F[3])])
s.merge([holds(D[3], E[4]), holds(F[3], E[4], E[2])])
cutf(E[4], F[2]); cutf(E[4], F[3]); cutf(D[4], E[2]); cutf(F[2], G[3])
one = holds(D[4], E[4], F[2], E[2]); two = s.merge([holds(E[4], F[3], F[2]), holds(F[2], G[3], F[3])])
two = s.pull(two, to=[(41, 54, -35), (46, 63, -12), (52, 73, 12), (37, 83, 5)], joint='wing_l', name='two', paint=WING)
one = s.pull(one, to=[(35, 67, -45), (41, 55, -37), (41, 84, -10), (30, 86, -24)], joint='wing_l', name='one', paint=WING)
def ledge(p, q, end): return next(f for f, c in s.F.items() if f != end and s.pt(p, end) in c and s.pt(q, end) in c)
s.dye([ledge((41, 55, -37), (41, 84, -10), one), ledge((35, 67, -45), (41, 55, -37), one), ledge((41, 54, -35), (46, 63, -12), two), ledge((46, 63, -12), (52, 73, 12), two)], SLATE_D)

# ---- the leg: ob, o, of, f, i, ib
def pull(f, to, **k): r = s.pull(f, to=to, **k); return r
leg = holds(G[4], G[5], H[4], H[5])
leg = pull(leg, [(37, 51, 20), (46, 53, 9), (45, 48, 1), (38, 41, 1), (31, 35, 5), (26, 41, 18)], joint='pelvis', name='groin')
leg = pull(leg, [(49, 39, 25), (54, 41, 13), (51, 38, 4), (42, 34, 4), (35, 31, 10), (37, 33, 22)], joint='HL0_l', name='thigh', paint=BLACK)
leg = pull(leg, [(51, 33, 27), (56, 35, 13), (53, 32, 4), (43, 29, 3), (38, 26, 10), (41, 29, 23)], joint='HL1_l', name='hock')
leg = pull(leg, [(54, 24, 17), (60, 24, 8), (56, 22, -2), (46, 21, -3), (40, 21, 5), (43, 23, 16)], joint='HL1_l', name='shank')
TOP = [(38, 13, -4), (47, 13, -8), (56, 13, -9), (65, 13, -4), (64, 13, 7), (56, 19, 14), (45, 19, 14), (38, 13, 7)]
SOLE = [(39, 2, -4), (46, 2, -7), (56, 2, -8), (64, 2, -3), (63, 2, 8), (56, 4, 13), (44, 4, 13), (39, 2, 8)]
leg = pull(leg, TOP, joint='HL2_l', name='ankle')
leg = pull(leg, SOLE, joint='HL2_l', name='foot'); s.dye(leg, BLACK_D)
def toe(k, c, way, long, w=6.):
    """A toe out of wall k of the foot: c the middle of its end, way in plan, then the hooked claw. (across, up, on)"""
    y = A((way[0], 0, way[1])); y /= np.linalg.norm(y); x = A((-y[2], 0, y[0])); at = lambda a, u, o: A(c) * [1, 0, 1] + x * a + y * o + A((0, u, 0))
    f = holds(TOP[k], TOP[k + 1], SOLE[k])
    f = pull(f, [at(-3, 15, -6), at(3, 15, -6), at(w, 8, -6), at(4, 1, -6), at(-4, 1, -6), at(-w, 7, -6)], joint='toes_l', name=f'toe{k}', paint=BLACK)
    f = pull(f, [at(-3, 13, 0), at(3, 13, 0), at(w, 8, 0), at(4, 2, -1), at(-4, 2, -1), at(-w, 8, 0)], name=f'tip{k}')
    f = pull(f, [at(0, 13, 1), at(3.6, 9, 1), at(0, 5, 1), at(-3.6, 9, 1)], name=f'cuff{k}', paint=BLACK_D)
    f = pull(f, [at(0, 13, .45 * long), at(3.6, 9, .42 * long), at(0, 6, .34 * long), at(-3.6, 9, .42 * long)], name=f'claw{k}', paint=HORN)
    f = pull(f, [at(0, 9, .84 * long), at(2.6, 7, .74 * long), at(0, 4, .6 * long), at(-2.6, 7, .74 * long)], name=f'hook{k}')
    w = s.tip(f, at(0, 0, long), name=f'nail{k}')
    for q in s.named(f'claw{k}') + s.named(f'hook{k}') + w: s.dye(q, HORN if s.normal(q)[1] > -.1 else HORN_D)
toe(0, (40, 0, -16), (-.12, -1), 16); toe(1, (55, 0, -21), (.12, -1), 16); toe(2, (70, 0, -14), (.42, -1), 14)
f = holds(TOP[5], TOP[6], SOLE[5])
f = pull(f, [(47, 22, 16), (54, 22, 16), (57, 16, 17), (53, 9, 17), (47, 9, 17), (44, 16, 17)], joint='HL2_l', name='heel', paint=BLACK)
f = pull(f, [(50, 22, 18), (54, 17, 18), (50, 11, 18), (46, 17, 18)], name='heel2', paint=BLACK_D)
f = pull(f, [(50, 22, 26), (55, 17, 25), (50, 12, 24), (46, 17, 25)], name='spur', paint=HORN)
f = pull(f, [(52, 15, 34), (55, 12, 32), (52, 8, 29), (49, 12, 32)], name='spur2')
w = s.tip(f, (54, 2, 38), name='spur3')
for q in s.named('spur') + s.named('spur2') + w: s.dye(q, HORN if s.normal(q)[1] > -.1 else HORN_D)

# ---- the bill: upper and lower drawn as two, shut with a line between
s.split(front, s.pt(HF[3]), (0, 66, -109)); up, low = holds(HF[0], HF[1], HF[3]), holds(HF[3], HF[6])
up = pull(up, [(0, 71, -117), (3, 71, -117), (5, 69, -116), (6, 66, -115), (0, 66, -116)], joint='head', name='bill', paint=BLACK)
up = pull(up, [(0, 68, -124), (2, 67, -124), (3, 67, -123), (3, 66, -123), (0, 66, -125)], name='bill2')
low = pull(low, [(0, 66, -116), (6, 66, -115), (5, 63, -115), (3, 61, -115), (0, 61, -115)], joint='jaw', name='jaw', paint=BLACK_D)
low = pull(low, [(0, 66, -125), (3, 66, -123), (2, 63, -123), (1, 62, -122), (0, 62, -122)], name='jaw2')
for q in HF[4:]: s.L[s.pt(q)] = 'jaw'
nose = s.pull(holds(HF[1], HF[2], (3, 71, -117)), scale=.42, by=(0, .6, 1), joint='head', name='nose'); s.dye(nose, BLACK_D)
s.dye([s['bill.3'], s['bill2.3'], s['jaw.0'], s['jaw2.0']], GAPE)

# ---- the eye, set into its lids
eye = holds(HB[2], HB[3], HM[2], HM[3])
eye = pull(eye, [(9, 73, -106), (10, 77, -101), (12, 75, -96), (11, 72, -102)], joint='head', name='lid', paint=BUFF_L)
eye = pull(eye, [(9, 74, -105), (9, 76, -102), (10, 75, -100), (10, 73, -103)], name='ball'); s.dye(eye, EYE)
for q in s.named('ball'):
    if q != eye: s.dye(q, BUFF_D if s.centre(q)[1] > 74.6 else BUFF)

s.mirror()
for p, by in {(-28, 73, -43): (-1, 1, 0), (-31, 87, 14): (0, 1, 2), (-10, 43, -62): (-1, -1, 0), (-24, 84, 34): (0, -1, -1), (-52, 73, 12): (0, 1, 2), (-41, 84, -10): (0, -1, -2),
              (-56, 35, 13): (0, 1, 0), (-18, 73, -66): (0, 1, 1), (8, 110, 56): (0, -1, 0), (13, 22, -41): (1, 0, 2)}.items(): s.move(p, by=by)
NAMES = {'wing_l': 'wingL', 'wing_r': 'wingR', 'toes_l': 'toesL', 'toes_r': 'toesR', **{f'HL{i}_{a}': f'H{a.upper()}{i}' for i in range(3) for a in 'lr'}}
s.L = [NAMES.get(q, q) for q in s.L]
JOINTS = ['pelvis', 'chest', 'neck', 'neck2', 'head', 'jaw', 'tail', 'wingL', 'wingR', 'HL0', 'HL1', 'HL2', 'toesL', 'HR0', 'HR1', 'HR2', 'toesR']
print('through itself:', s.through())
V, T, *_ = s.save('model.bin', JOINTS); print(len(T), 'triangles', V.min(0), V.max(0))
