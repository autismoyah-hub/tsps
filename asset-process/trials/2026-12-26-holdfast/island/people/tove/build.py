"""Tove, about nine, in a grown man's jacket. The game's own woman's face and jaw (378, 437) made larger, its bare feet (55108), hands (10218) and trousers (14423), widened;
of our own: the blown hair and the features (label 1), jacket with collar and turned-up sleeves, rope with its knot and the end that hangs to the ground."""
import math
import numpy as np
from osrskit.asset import game
from osrskit.model import Model
from osrskit.sculpt import Skin
from osrskit.colour import hsl, lighter

SKIN, HAIR, SHADE = 4550, hsl(7, 4, 54), hsl(6, 4, 41)
COAT, FOLD, CUFF, UNDER, SHIRT = hsl(4, 3, 28), hsl(4, 3, 17), hsl(5, 2, 43), hsl(5, 2, 29), hsl(7, 2, 80)
ROPE, ROPED, GREEN = hsl(6, 5, 43), hsl(6, 5, 33), hsl(9, 2, 26)
BROW, PUPIL, WHITE, MOUTH = hsl(4, 4, 20), hsl(4, 5, 8), hsl(7, 2, 92), hsl(2, 4, 25)
g = game()
R = lambda V: [[int(round(float(c))) for c in v] for v in V]


def keep(m, faces, colours=None):
    """Only these faces of a model, and the points they use."""
    F = m.F[faces]; use = np.unique(F); to = {int(v): k for k, v in enumerate(use)}
    return Model.new(m.V[use], [[to[int(v)] for v in f] for f in F], colours or m.C[faces].tolist(), m.L[use].tolist(), priority=m.d.get('priority') or 0)


def lies(V, F, x, up):
    """How far forward this skin reaches here."""
    best = None
    for q in F:
        a, c, d = V[q]; M = np.array([[c[0] - a[0], d[0] - a[0]], [c[1] - a[1], d[1] - a[1]]])
        if abs(np.linalg.det(M)) < .5: continue
        u, t = np.linalg.solve(M, [x - a[0], up - a[1]])
        if u < -.02 or t < -.02 or u + t > 1.04: continue
        z = a[2] + u * (c[2] - a[2]) + t * (d[2] - a[2])
        if best is None or z < best: best = z
    return best


# ---- the head: the game's face without its hair and eyes, a quarter larger about the neck, and its jaw
def big(m, zs=1.12):
    V = m.V.copy(); up = -V[:, 1]; k = np.clip((up - 162) / 6, 0, 1)
    V[:, 0] *= 1 + .26 * k; V[:, 2] = V[:, 2] * (1 + (zs - 1) * k)
    V[(up < 171) & (up > 166) & (m.L == 1) & (V[:, 2] < -6), 0] *= 1.4                    # a child's jaw is round
    V[:, 1] = -(162 + (up - 162) * 1.24); m.d['vertices'] = R(V); return m
f = g.model(378); face = big(keep(f, [i for i in range(len(f.F)) if f.C[i] == SKIN]))
black = big(keep(f, [i for i in range(len(f.F)) if f.C[i] == 0], [SKIN] * 4))
def grown(m, k=1.07): m.d['vertices'] = R((m.V - (0, -162, 0)) * k + (0, -162, 0)); return m              # and her head is large on her
jaw = g.model(437).copy(); V = jaw.V.copy(); V[V[:, 1] == -167, 1] = -168.6; jaw.V = V
face.d['vertices'] = R(face.V); at = lambda x, u: [i for i, v in enumerate((f.V[np.unique(f.F[[i for i in range(len(f.F)) if f.C[i] == SKIN]])]).tolist()) if v[0] == x and v[1] == -u][0]
nose = Model.new(face.V[[at(-1, 174), at(1, 174), at(0, 175)]], [[0, 1, 2]], [lighter(SKIN, -30)], [1, 1, 1])                       # the hole under the nose, which the game leaves open
if np.cross(nose.V[1] - nose.V[0], nose.V[2] - nose.V[0])[2] > 0: nose.d['faces'] = [[1, 0, 2]]
head = Model.combine([face, black, big(jaw), nose]); HV, HF = head.V * [1, -1, 1], head.F
grown(head.copy()).save('head.bin')
def face_z(x, u, d=2): z = lies(HV, HF, x, u); return None if z is None else round(z - d)              # features lie two units before the skin: the client sorts by depth

LOOK = 1
s = Skin()
s.part('eyes', 1, flat=True, priority=7)
def flat(pts, col, d=2, even=False):
    z = [face_z(x, u, d) for x, u in pts]; most = max([q for q in z if q is not None]); p = [s.v(x, u, (round(np.mean([q for q in z if q is not None])) if even else most if z[i] is None else z[i]), new=True) for i, (x, u) in enumerate(pts)]
    s.quad(*p, col) if len(p) == 4 else s.tri(*p, col)
for a, w, e in ((-7, -4, -2), (2, 6, 7)):                                                   # widths that survive the client's rounding: narrower ones near the middle vanish when she turns her head
    flat([(a, 181), (a, 185), (w, 185), (w, 181)], PUPIL, 2, True); flat([(w, 181), (w, 185), (e, 185), (e, 181)], WHITE, 2, True)
for q in (1, -1): flat([(q * 2, 189), (q * 2, 190), (q * 6, 191), (q * 6, 189)], BROW); flat([(q * 6, 189), (q * 6, 191), (q * 8, 190), (q * 8, 189)], BROW)
for q in (1, -1):
    for x, u in ((3, 178), (5, 177), (6, 179)): flat([(q * x, u), (q * x, u + 1), (q * (x + 1), u + 1), (q * (x + 1), u)], lighter(SKIN, -18), 2, True)
s.part('mouth', 1, flat=True, priority=7)
flat([(-4, 176), (0, 176), (0, 172), (-2, 172)], MOUTH, 1); flat([(0, 176), (4, 176), (2, 172), (0, 172)], MOUTH, 1)

# ---- the hair: pressed flat on her right, combed over to her left into stiff points
def hair(s, label, at=lambda x, u, z: (x, u, z)):
    s.part('hair', label, priority=6)
    #        front parting .. her left temple .. back .. her right temple
    A = [(-3, 192, -16), (4, 191, -17), (8, 187, -14), (11, 181, -7), (13, 186, 1), (11, 169, 6), (6, 167, 13), (-3, 168, 14), (-10, 171, 7), (-13, 186, 1), (-11, 181, -7), (-8, 189, -14)]
    B = [(-3, 197, -14), (4, 196, -15), (9, 194, -11), (13, 191, -5), (14, 190, 3), (13, 186, 10), (7, 184, 17), (-3, 184, 17), (-10, 186, 11), (-13, 190, 3), (-13, 191, -5), (-9, 194, -11)]
    C = [(-1, 202, -7), (3, 202, -8), (7, 201, -6), (9, 199, -2), (9, 199, 4), (8, 197, 9), (4, 196, 13), (-2, 196, 13), (-7, 197, 8), (-9, 198, 2), (-9, 198, -3), (-6, 200, -7)]
    a, b, c = ([s.v(*at(*p)) for p in L] for L in (A, B, C)); n = 12
    for k in range(n):
        j = (k + 1) % n; s.quad(b[k], b[j], a[j], a[k], HAIR if k in (0, 1, 2, 11, 10) else SHADE if 3 < k < 8 else lighter(HAIR, -5), k % 2)
        s.quad(c[k], c[j], b[j], b[k], HAIR if not 4 < k < 8 else lighter(HAIR, -5), k % 2)
    for q, w in (((3, 4, 5), 8), ((10, 9, 8), -8)): p = s.v(*at(w, 177, 3)); s.tri(a[q[0]], a[q[1]], p, SHADE); s.tri(a[q[1]], a[q[2]], p, SHADE)
    s.fan(c, at(1, 203, 2), lighter(HAIR, 2))
    s.fan([a[k] for k in (4, 5, 6, 7, 8, 9)], at(0, 174, 4), lighter(SHADE, -12))
    s.part('blown', label, priority=6)
    def point(root, tip, col, dark):
        r = [s.v(*at(*p), new=True) for p in root]; t = s.v(*at(*tip), new=True); N = len(r)
        for k in range(N): s.tri(r[k], r[(k + 1) % N], t, (col, col, dark, dark)[k % 4])
        s.quad(*r, dark)
    #      top front, top back, low back, low front
    point([(8, 200, -8), (6, 200, 9), (11, 189, 10), (12, 190, -8)], (35, 192, 5), HAIR, SHADE)
    point([(11, 193, -9), (10, 193, 10), (11, 180, 11), (13, 184, -6)], (38, 183, 7), lighter(HAIR, -2), SHADE)
    point([(11, 185, 2), (6, 186, 16), (6, 168, 13), (11, 168, 6)], (26, 171, 11), SHADE, lighter(SHADE, -8))
    point([(-4, 193, 14), (4, 192, 16), (4, 178, 16), (-5, 179, 15)], (24, 181, 20), lighter(HAIR, -5), SHADE)


hair(s, 1)
h = s.finish(quiet=True); W = h.V; F = h.F.tolist()
for i, f in enumerate(F):                                                                 # single faces of the face look forward
    if h.C[i] in (PUPIL, WHITE, BROW, MOUTH, lighter(SKIN, -18)):
        a, b, c = W[f]
        if np.cross(b - a, c - a)[2] * LOOK > 0: F[i] = f[::-1]
h.d['faces'] = F; grown(h).save('hair.bin')

# ---- the jacket: one skin from the shoulders to a hem that the wind has lifted on her left; the front edge folds over a dark slit
s = Skin(); T = [-24, -5, 18, 56, 90, 122, 152, 180, 208, 238, 270, 300, 332]; N = len(T)
def ring(up, wl, wr, front, back, lab, e=.8, lift=None):
    out = []
    for t in T:
        q, c = math.sin(math.radians(t)), math.cos(math.radians(t)); x = (wl if q > 0 else wr) * np.sign(q) * abs(q) ** e; z = (-front if c > 0 else back) * abs(c) ** e
        u = up + (lift(q, c) if lift else 0); out.append(s.v(x, u, z, label=lab(x, z)))
    return out
hips = lambda x, z: 30
seat = lambda x, z: 79 if abs(x) < 9 else 40 if x > 0 else 42
thigh = lambda x, z: (167 if x > 0 else 166) if abs(x) < 8 else 43 if x > 0 else 44
hem = lambda x, z: (81 if x > 0 else 80) if abs(x) < 8 else 35 if x > 0 else 34
s.part('chest', 8, priority=3)
K = [ring(160, 7, 7, 6, 7, lambda x, z: 8), ring(153, 16, 16, 9, 11, lambda x, z: 8), ring(139, 17, 17, 14, 13, lambda x, z: 8), ring(122, 16, 16, 13, 12, lambda x, z: 8), ring(110, 15, 15, 12, 11, hips)]
S = [K[-1], ring(98, 17, 17, 14, 14, seat), ring(77, 23, 21, 20, 19, thigh), ring(51, 35, 27, 24, 25, hem, lift=lambda q, c: 10 * max(0, q) ** 1.5 - 3 * max(0, c) * (abs(q) < .3))]
for L in (K, S):
    for r in range(len(L) - 1):
        if L is S: s.part('skirt', 30, priority=2)
        for k in range(N):
            j = (k + 1) % N; s.quad(L[r][k], L[r][j], L[r + 1][j], L[r + 1][k], FOLD if L is S and k == 0 and r else COAT if k % 3 else lighter(COAT, -1), k % 2)
s.part('lid', 41, priority=0); s.fan(S[-1], (0, 66, 1), lighter(FOLD, -4))
torso = s.finish(quiet=True); torso.save('coat.bin'); TV, TF = np.array(torso.V, float) * [1, -1, 1], np.array(torso.F)


# ---- collar: two broad lapels that lie on the breast, standing up behind the neck; the shirt in between
s = Skin(); s.part('shirt', 8, priority=4)
def on(x, u, d=2): z = lies(TV, TF, x, u); return x, u, round((-8 if z is None else z) - d)
t = [s.v(-7, 160, -8), s.v(6, 160, -8), s.v(*on(3, 150)), s.v(*on(-6, 150)), s.v(*on(-1, 139)), s.v(*on(-6, 139)), s.v(*on(-6, 130))]
s.quad(s.v(-3, 162, -4), s.v(3, 162, -4), t[1], t[0], SHIRT)
s.quad(*t[:4], SHIRT); s.quad(t[3], t[2], t[4], t[5], SHIRT); s.tri(t[5], t[4], t[6], SHIRT)
s.part('collar', 8, priority=5)
IN = [on(-5, 131, 3), on(-5, 145, 3), (-6, 160, -9), (-8, 164, -1), (-6, 165, 8), (0, 165, 10), (6, 165, 8), (8, 164, -1), (5, 160, -9), on(0, 146, 3), on(-7, 123, 3)]
OUT = [on(-7, 133, 4), on(-12, 142, 4), (-17, 150, -11), (-19, 153, 1), (-13, 151, 14), (0, 149, 16), (13, 151, 14), (19, 153, 1), (17, 149, -11), on(9, 139, 4), on(-4, 124, 4)]
i, o = [s.v(*p) for p in IN], [s.v(*p) for p in OUT]
for k in range(len(i) - 1): s.quad(i[k], i[k + 1], o[k + 1], o[k], CUFF if k % 2 else lighter(CUFF, -2), k % 2)
w = [s.v(*p) for p in [(-5, 156, -7), (-6, 157, -1), (-5, 157, 5), (0, 157, 7), (5, 157, 5), (6, 157, -1), (4, 156, -7)]]
s.finish(quiet=True)
for k in range(6): s.quad(i[k + 2], i[k + 3], w[k + 1], w[k], UNDER)
collar = s.finish(quiet=True); collar.save('collar.bin')

# ---- sleeves far too wide, turned up twice
s = Skin()
def loop(q, x, up, z, w, d, lab, tilt=.45, n=6):
    out = []
    for k in range(n):
        t = math.tau * (k + .5) / n; dx = w * math.cos(t); out.append(s.v(q * (x + dx), up + tilt * dx, z + d * math.sin(t), label=lab, new=True))
    return out
def skin(a, b, col):
    for k in range(len(a)): j = (k + 1) % len(a); s.quad(a[k], a[j], b[j], b[k], col, k % 2)
for q, (top, mid, elbow, wrist) in ((1, (25, 24, 23, 22)), (-1, (21, 18, 17, 19))):
    s.part('sleeve', top, priority=10)
    r = [loop(q, 15, 157, 0, 8, 7, top, -.35), loop(q, 21, 146, 0, 10, 10, mid, -.1), loop(q, 26, 130, 0, 10, 10, elbow, .25), loop(q, 30, 118, 1, 9, 9, wrist)]
    for k in range(3): skin(r[k], r[k + 1], COAT)
    s.fan(r[0], (q * 13, 159, 0), COAT)
    s.part('cuffs', wrist, priority=10)
    A = [loop(q, 29, 121, 1, 9, 9, wrist), loop(q, 29.5, 121, 1, 12, 12, wrist), loop(q, 32, 111, 1, 13, 13, wrist), loop(q, 32, 109, 1, 10, 10, wrist), loop(q, 34, 101, 1, 13, 13, wrist), loop(q, 34, 100, 1, 7, 7, wrist)]
    for k, col in enumerate((lighter(CUFF, -6), CUFF, UNDER, CUFF, UNDER)): skin(A[k], A[k + 1], col)
    s.fan(A[-1], (q * 34, 104, 1), FOLD)
s.finish(quiet=True).save('arms.bin')

# ---- hands, trousers, feet: the game's own
m = g.model(10218).copy(); V = m.V.copy(); V[V[:, 1] == -103, 1] = -102; q = np.sign(V[:, 0]); V[:, 0] = q * (34 + (np.abs(V[:, 0]) - 30) * 1.2); V[:, 1] = -(103 + (-V[:, 1] - 114) * 1.12); V[:, 2] = 1 + V[:, 2] * 1.2
m.d['vertices'] = R(V); m.save('hands.bin')
m = g.model(14423).copy(); V = []
for x, y, z in m.V.tolist():
    up, sg = -y, 1 if x > 0 else -1
    if up > 85: V.append([x * .75, y, z * .8])
    elif up < 25: V.append([sg * (10 + (abs(x) - 9.5) * 2.3), y - 1, z * 2.3 + .5])
    else: V.append([sg * (9.5 + (abs(x) - 8.5) * 1.15), y, max(z, -6)])
m.d['vertices'] = R(V); m.d['colors'] = [GREEN] * len(m.F); m.save('legs.bin')
m = g.model(55108).copy(); V = m.V.copy(); q = np.sign(V[:, 0]); V[:, 0] = q * (9.8 + (np.abs(V[:, 0]) - 9) * 1.25); V[:, 2] *= 1.2; V[V[:, 1] < -16, 1] -= 9; m.d['vertices'] = R(V); m.save('feet.bin')

# ---- the rope: twice as thick as it need be, one great knot, a short end in front, the long one behind her down to the ground
s = Skin(); s.part('rope', 30, priority=5)
T = [0, 32, 62, 90, 120, 150, 180, 210, 240, 270, 298, 328]
B = [ring(u, w, w, f, k, hips) for u, w, f, k in ((112, 15, 13, 12), (111, 18, 16, 15), (105, 18.5, 16, 16), (103, 16, 14, 14))]
for r in range(3):
    for k in range(12): j = (k + 1) % 12; s.quad(B[r][k], B[r][j], B[r + 1][j], B[r + 1][k], ROPED if r == 2 else ROPE)
s.part('knot', 30, priority=6)
def lump(outline, z0, z1, col, dark):
    """A pad: its outline at z0, a smaller face at z1 before it."""
    c = np.mean(outline, 0); a = [s.v(x, u, z0, new=True) for x, u in outline]; b = [s.v(*(c + (np.array(p) - c) * .68), z1, new=True) for p in outline]; k = len(a)
    for i in range(k): j = (i + 1) % k; s.quad(a[i], a[j], b[j], b[i], dark if (a[i], a[j]) and outline[i][1] + outline[j][1] < 2 * c[1] else col)
    s.cap(b, col)
lump([(-13, 105), (-12, 111), (-4, 117), (3, 113), (-5, 104), (-9, 101)], -12, -21, ROPE, ROPED)
lump([(1, 113), (6, 112), (9, 105), (5, 99), (-2, 101), (-4, 107)], -13, -22, lighter(ROPE, 3), ROPED)
def cord(path, w, d, face=(0, 0, -1)):
    rs = []
    for x, u, z, lab in path: rs.append([s.v(x - w, u, z, label=lab, new=True), s.v(x, u, z - d, label=lab, new=True), s.v(x + w, u, z, label=lab, new=True), s.v(x, u, z + d, label=lab, new=True)])
    for a, b in zip(rs, rs[1:]):
        for k in range(4): j = (k + 1) % 4; s.quad(a[k], a[j], b[j], b[k], (ROPE, ROPE, ROPED, ROPED)[k])
    s.cap(rs[0], ROPE); s.cap(rs[-1], ROPED)
s.part('short', 30, priority=6); cord([(-4, 104, -17, 30), (-6, 92, -19, 30), (-7, 82, -20, 30)], 3, 2)
s.part('end', 30, priority=6); cord([(12, 108, 13, 30), (16, 94, 19, 30), (22, 72, 27, 30), (27, 50, 32, 30), (30, 28, 32, 30), (29, 1, 32, 30)], 3.5, 3.5)
s.finish(quiet=True).save('rope.bin')
Model.combine([Model.load('coat.bin'), Model.load('collar.bin')]).save('coat.bin')
# ---- the talking head: the game's (103) without its bun, a rounder jaw, brown eyes, freckles; the same hair
m = g.model(103); b = keep(m, [i for i in range(len(m.F)) if m.C[i] != 6798 or set(m.L[m.F[i]]) & {13, 14}]); V = b.V.copy(); L = b.L
V[np.isin(L, (7, 8, 10)), 0] *= 1.18; V[(V[:, 1] > 50), 0] *= .8; 
for q in (13, 14): w = L == q; mid = V[w].mean(0); V[w] = mid + (V[w] - mid) * [1.1, 1.7, 1] + [0, 0, -1.5]
b.d['vertices'] = R(V)
b.d['colors'] = [BROW if c == 6798 else hsl(4, 5, 16) if c == 43303 else int(c) for c in b.C]; CV, CF = b.V * [1, -1, 1], b.F; b.save('chat_face.bin')
s = Skin(); s.part('freckles', 15, flat=True, priority=7); fr = lighter(SKIN, -14)
for q in (1, -1):
    for x, u in ((14, 3), (21, 6), (19, -3), (26, 1)):
        p = [(q * (x + a), u + c) for a, c in ((0, 0), (0, 3), (4, 3), (4, 0))]; z = min(lies(CV, CF, *k) or -30 for k in p) - 1; s.quad(*[s.v(*k, z, new=True) for k in p], fr)
hair(s, 15, lambda x, u, z: (round(3.75 * (x if x < 13 else 13 + (x - 13) * .62)), round(22 + (u - 183.5) * 3.15), round(-50 + (z + 14.6) * 3.6)))
h = s.finish(quiet=True); W, F = h.V, h.F.tolist()
for i, f in enumerate(F):
    if h.C[i] == fr and np.cross(W[f[1]] - W[f[0]], W[f[2]] - W[f[0]])[2] > 0: F[i] = f[::-1]
h.d['faces'] = F; h.save('chat_hair.bin')
t = 0
for f in ('head', 'hair', 'coat', 'arms', 'hands', 'legs', 'feet', 'rope'): n = len(Model.load(f + '.bin').F); t += n; print(f, n, end='; ')
print('all', t)
