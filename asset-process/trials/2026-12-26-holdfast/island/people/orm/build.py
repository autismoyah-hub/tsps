"""The islander who carries a stone against the wind. The game's own head, arms, hands, trousers and boots; its wide shirt (299) with the paunch drawn in;
of our own: beard and blown forelock (label 1), belt, straps and coat skirt, the stone (label 8, the chest)."""
import math
import numpy as np
from osrskit.asset import game
from osrskit.model import Model
from osrskit.sculpt import Skin
from osrskit.colour import hsl, lighter

COAT, DARK, HAIR, BEARD, STONE = hsl(5, 3, 38), hsl(4, 2, 22), hsl(4, 0, 51), hsl(4, 0, 47), hsl(5, 0, 45)
g = game()

# ---- the shirt: 299, its paunch drawn in so that the belt lies on it
b = g.model(299); V = [list(v) for v in b.d['vertices']]
for v in V:
    up = -v[1]
    if v[2] < -16 and 118 < up < 135: v[2] = -18
b.d['vertices'] = V; b.save('body.bin')
# ---- the trousers: 14380, drawn in where the coat hides them, or they come through at the hip
l = g.model(14380)
l.d['vertices'] = [[round(x * .7), y, round(z * .7)] if -y > 85 else [x, y, z] for x, y, z in l.d['vertices']]; l.save('legs.bin')
# ---- a stocky man: the game's sleeves and hands thicker about their own middle, ring by ring
for mid, out, k, ky in ((26630, 'arms.bin', 1.16, 1.), (10218, 'hands.bin', 1.2, 1.15)):
    m = g.model(mid); W = np.array(m.V, float); side = W[:, 0] > 0
    for lab in set(m.L.tolist()):
        for sd in (True, False):
            q = (m.L == lab) & (side == sd)
            if q.any():
                c = W[q].mean(0)
                if out == 'hands.bin': c[1] = W[q, 1].min()                       # grows downwards from the wrist
                W[q] = c + (W[q] - c) * [k, ky, k]
    m.d['vertices'] = [[int(round(x)) for x in v] for v in W]; m.save(out)
BV, BF = np.array(b.V, float) * [1, -1, 1], np.array(b.F)


def lies(x, up, front=True):
    """How far forward (or back) the shirt reaches at this place."""
    best = None
    for f in BF:
        a, c, d = BV[f]; M = np.array([[c[0] - a[0], d[0] - a[0]], [c[1] - a[1], d[1] - a[1]]])
        if abs(np.linalg.det(M)) < .5: continue
        s, t = np.linalg.solve(M, [x - a[0], up - a[1]])
        if s < -.02 or t < -.02 or s + t > 1.04: continue
        z = a[2] + s * (c[2] - a[2]) + t * (d[2] - a[2])
        if best is None or (z < best if front else z > best): best = z
    return best


# ---- coat below the belt, belt, straps, collar
s = Skin(); N = 12; T = [math.radians(a) for a in (12, 42, 72, 108, 138, 168, 192, 222, 252, 288, 318, 348)]
def ring(up, w, front, back, lab, e=.8):
    out = []
    for t in T:
        c, q = math.cos(t), math.sin(t); x = w * np.sign(q) * abs(q) ** e; z = (-front if c > 0 else back) * abs(c) ** e
        out.append(s.v(x, up, z, label=lab(x, z)))
    return out
hips = lambda x, z: 30
seat = lambda x, z: 79 if abs(x) < 9 else 40 if x > 0 else 42
thigh = lambda x, z: (167 if x > 0 else 166) if abs(x) < 9 else 43 if x > 0 else 44
hem = lambda x, z: (81 if x > 0 else 80) if abs(x) < 9 else 35 if x > 0 else 34
s.part('skirt', 30, priority=2)
R = [ring(111, 18, 16, 13, hips), ring(97, 20, 16, 16, seat), ring(76, 22, 17, 18, thigh), ring(55, 25, 18, 20, hem)]
for k in range(3):
    for i in range(N):
        j = (i + 1) % N; s.quad(R[k][i], R[k][j], R[k + 1][j], R[k + 1][i], COAT, i % 2)
s.part('lid', 41, priority=0); s.fan(R[3], (0, 66, 1), lighter(COAT, -26))
s.part('belt', 30, priority=4)
B = [ring(119, 19, 18, 12, hips, .6), ring(118, 21, 21, 16, hips, .6), ring(107, 21, 20, 17, hips, .6), ring(106, 19, 17, 15, hips, .6)]
for k in range(3):
    for i in range(N): j = (i + 1) % N; s.quad(B[k][i], B[k][j], B[k + 1][j], B[k + 1][i], DARK)
s.part('straps', 8, priority=4)
WAY = [(118, 11, 19), (130, 10.5, 18.5), (145, 9.5, 17.5), (156, 8.5, 16.5)]
for side in (1, -1):
    rows = []
    for up, a, c in WAY:
        z = [min(lies(x, up) or 0, lies(min(x, 15), up) or 0) for x in (a, c)]; m = min(z) if up < 125 else None
        rows.append([(a, up, (m or z[0]) - 2), (c, up, (m or z[1]) - 2)])
    rows += [[(8.5, 166, -8), (16.5, 165, -6)], [(8.5, 168, 3), (16.5, 167, 3)], [(8.5, 163, 13), (16.5, 162, 13)], [(9, 150, 18), (17, 150, 18)]]
    top = [[s.v(side * x, u, z) for x, u, z in r] for r in rows]
    low = [[s.v(side * x, u - (3 if 3 < n < 7 else 0), z + (3 if n < 5 else 0 if n == 5 else -3)) for x, u, z in r] for n, r in enumerate(rows)]
    for n in range(len(rows) - 1):
        s.quad(top[n][0], top[n][1], top[n + 1][1], top[n + 1][0], DARK)
        s.quad(top[n][0], top[n + 1][0], low[n + 1][0], low[n][0], lighter(DARK, -5)); s.quad(top[n][1], top[n + 1][1], low[n + 1][1], low[n][1], lighter(DARK, -5))
    s.quad(low[0][0], low[0][1], top[0][1], top[0][0], DARK)
s.part('collar', 8, priority=4)
z = lies(0, 153) - 1
s.tri(s.v(-7, 164, -11), s.v(7, 164, -11), s.v(0, 153, z), lighter(COAT, -9))
s.finish(quiet=True).save('coat.bin')

# ---- the stone: one flat round slab, a broad worn edge, split so that what one sees from behind lies over the man and the rest under him
s = Skin(); C, n = (0, 139), 12; Z0, Z1, Z2 = 17, 23, 34
WOB = [1, .98, 1.01, .97, 1, 1.02, .98, 1, .97, 1.01, .99, 1.02]
def disc(r, z): return [s.v(.92 * r * WOB[k] * math.sin((k + .5) * math.tau / n), C[1] + r * WOB[k] * math.cos((k + .5) * math.tau / n), z, label=8) for k in range(n)]
F, E0, E1, K = disc(44, Z0), disc(51, Z1), disc(51, Z2), disc(46, Z2 + 3)
STEP = [0, 2, -1, 1, -2, 0, -1, 1, 0, -2, 1, 2]
s.part('front', 8, flat=True, priority=0); s.fan(F, (0, C[1], Z0), STONE)
for k in range(n): j = (k + 1) % n; s.quad(F[k], F[j], E0[j], E0[k], STONE + 6 + STEP[k])
s.part('back', 8, flat=True, priority=5)
for k in range(n): j = (k + 1) % n; s.quad(E0[k], E0[j], E1[j], E1[k], STONE + 4 + STEP[k]); s.quad(E1[k], E1[j], K[j], K[k], STONE + 16 + STEP[k])
s.fan(K, (2, C[1] + 4, Z2 + 4), STONE + 20)
s.finish(quiet=True).save('stone.bin')

# ---- beard and forelock
s = Skin(); s.part('beard', 1, priority=6)
half = lambda pts: [[s.v(sx * x, u, z) for x, u, z in pts] for sx in (1, -1)]
#        ear          cheek          moustache      | jaw below ear   jaw corner    chin front
A = [(10.7, 183, -10), (9.6, 176, -13), (6, 175.5, -17), (2, 176.5, -19)]
J = [(10.7, 174, -4), (9.5, 166, -9), (6.5, 163, -18), (2.5, 162, -20)]
U = [(6, 168, -1), (6, 165, -5), (5, 164, -8), (2, 164, -8)]
(al, ar), (jl, jr), (ul, ur) = half(A), half(J), half(U)
for a, j, u in ((al, jl, ul), (ar, jr, ur)):
    for k in range(3): s.quad(a[k], a[k + 1], j[k + 1], j[k], BEARD - 2 * (k == 0), k % 2); s.quad(j[k], j[k + 1], u[k + 1], u[k], BEARD - 8)
mid = [s.v(0, 176, -20), s.v(0, 170, -21), s.v(0, 162, -21)]
for a, j in ((al, jl), (ar, jr)): s.tri(a[3], mid[0], mid[1], BEARD + 2); s.tri(a[3], mid[1], j[3], BEARD); s.tri(mid[1], mid[2], j[3], BEARD)
s.quad(jl[3], jr[3], ur[3], ul[3], BEARD - 8)
s.part('brows', 1, priority=7)
for q in (1, -1): s.quad(s.v(q * 1.5, 184, -20), s.v(q * 1.5, 186, -20), s.v(q * 9, 188, -18), s.v(q * 9.5, 185.5, -17), hsl(5, 1, 12))
s.part('lock', 1, priority=7)
# a wedge of hair on the forehead that ends in two points blown forward
r0 = [s.v(-9, 188, -14), s.v(-3, 189, -17), s.v(4, 189, -17), s.v(9, 188, -13)]
t0 = [s.v(-8, 194, -9), s.v(-2, 197, -8), s.v(4, 197, -7), s.v(8, 194, -7)]
P, Q = s.v(-7, 190, -28), s.v(2, 194, -27)
s.quad(t0[0], t0[1], P, r0[0], HAIR, 0); s.tri(t0[1], r0[1], P, HAIR - 4); s.tri(r0[0], r0[1], P, HAIR - 10)
s.quad(t0[1], t0[2], Q, r0[1], HAIR + 2, 0); s.tri(t0[2], r0[2], Q, HAIR); s.tri(r0[1], r0[2], Q, HAIR - 10)
s.quad(t0[2], t0[3], r0[3], r0[2], HAIR)
s.finish(quiet=True).save('face.bin')
for f in ('body', 'coat', 'stone', 'face', 'legs', 'arms', 'hands'): print(f, len(Model.load(f + '.bin').F))

# ---- the talking head: the game's (53, which goes with his head 215), thick dark brows, dark eyes; beard and forelock as on the figure, at the chat head's size
m = g.model(53).copy(); V = m.V.copy(); L = m.L
for q in (13, 14): w = L == q; mid = V[w].mean(0); V[w] = mid + (V[w] - mid) * [1.15, 1.9, 1] + [0, 1, -2]
m.d['vertices'] = [[int(round(float(c))) for c in v] for v in V]
brow = np.isin(L, (13, 14))[np.array(m.F)].all(1)
m.d['colors'] = [hsl(5, 1, 14) if b else hsl(4, 4, 16) if c == 43303 else int(c) for c, b in zip(m.C, brow)]; m.save('head_face.bin')
s = Skin(); s.part('beard', 10, priority=6)
sides = lambda *p: [[s.v(q * x, u, z, label=10) for x, u, z in p] for q in (1, -1)]
#                 ear            behind the jaw   cheek          mouth corner    under the lip   jaw corner       chin
low, chin, neck = s.v(0, -21, -49, label=10), s.v(0, -47, -48, label=10), s.v(0, -38, -14, label=10)
for e, b, c, o, l, j, k in sides((42, 12, -13), (41, -6, -2), (33, -2, -38), (17, -10, -46), (10, -20, -48), (21, -40, -10), (17, -45, -43)):
    f = s.v((1 if s.P[c][0] > 0 else -1) * 27, 0, -34, label=10); s.tri(c, o, f, BEARD - 2)
    s.quad(e, c, j, b, BEARD - 4, 1); s.tri(c, k, j, BEARD - 3); s.tri(c, o, k, BEARD); s.tri(o, l, k, BEARD + 1); s.quad(l, low, chin, k, BEARD + 2); s.quad(j, k, chin, neck, BEARD - 9)
s.part('moustache', 11, priority=7)
top, peak, under = s.v(0, -2, -50), s.v(0, -9, -56), s.v(0, -14, -48)
for q in (1, -1):
    t, end, back = s.v(q * 9, -1, -48), s.v(q * 21, -18, -44), s.v(q * 16, -5, -46)
    s.tri(top, t, peak, BEARD + 3); s.quad(t, back, end, peak, BEARD + 1); s.tri(peak, end, under, BEARD - 7)
s.part('lock', 15, priority=7)
at = lambda x, u, z: s.v(round(4 * x), round(20 + (u - 183) * 3.9), round(-50 + (z + 17) * (4.2 if z > -20 else 2.8)))
r0 = [at(-9, 188, -14), at(-3, 189, -18.3), at(4, 189, -18.3), at(9, 188, -13)]; t0 = [at(-8, 194.5, -9), at(-2, 199, -8), at(4, 199, -7), at(8, 194.5, -7)]; P, Q = at(-7, 190, -28), at(2, 194, -27)
s.quad(t0[0], t0[1], P, r0[0], HAIR, 0); s.tri(t0[1], r0[1], P, HAIR - 4); s.tri(r0[0], r0[1], P, HAIR - 10)
s.quad(t0[1], t0[2], Q, r0[1], HAIR + 2, 0); s.tri(t0[2], r0[2], Q, HAIR); s.tri(r0[1], r0[2], Q, HAIR - 10); s.quad(t0[2], t0[3], r0[3], r0[2], HAIR)
h = s.finish(quiet=True); V, L = h.V, h.L                                                 # the beard's inner side by the mouth: seen when he turns and speaks
inner = [i for i, f in enumerate(h.F.tolist()) if set(L[f]) == {10} and V[f, 2].max() < 0]
for k, v in h.d.items():
    if v and k in ('colors', 'render_types', 'priorities', 'alpha', 'face_skins', 'face_flags', 'face_textures', 'texture_coords'): h.d[k] = v + [lighter(v[i], -12) if k == 'colors' else v[i] for i in inner]
own = np.unique(h.F[inner]); to = {int(v): len(V) + k for k, v in enumerate(own)}          # points of its own a unit further in, or the two sides put out each other's light
h.d['faces'] = h.F.tolist() + [[to[int(v)] for v in h.F[i][::-1]] for i in inner]; h.d['vertices'] += [[x - (x > 0) + (x < 0), y, z + 1] for x, y, z in (h.d['vertices'][v] for v in own)]; h.d['vertex_skins'] += [h.d['vertex_skins'][v] for v in own]
h.save('head_hair.bin')
