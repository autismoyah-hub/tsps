"""A drying rack where a gale always blows from one side: two heavy posts in boulders, one level beam, four fat cod tied to it by the tail, all streaming out level to the front like flags.
Axes: x along the beam, up, back (minus is the front, where the fish point)."""
import math
import numpy as np
from osrskit.mass import Mass
from osrskit.colour import hsl as h
from osrskit.rig import Rig
WOOD, WOODT, TIE, TIET = h(5, 3, 27), h(5, 3, 33), h(5, 3, 32), h(5, 3, 38)
STONE, STONE2, STONET = h(8, 1, 38), h(8, 1, 32), h(8, 1, 45)
BACK, SIDE, BELLY, HEAD, FIN, EYE = h(10, 1, 37), h(8, 1, 62), h(8, 1, 51), h(8, 1, 69), h(8, 1, 56), h(7, 3, 9)
Z, POST, BEAM = 66, 143, 164                       # the beam's middle: how far back, half the way between the posts, how high
p = Mass(4)

# ---- two boulders, each its own shape; the post stands in the flat top
p.part('stones', 'stand', flat=True)
for s, turn, fat, rise in ((-1, 12, (1.03, .94, 1.02, .97, 1.04, .93, 1), (0, 7, 2, -5, 3, 6, -4)), (1, -20, (.95, 1.04, .96, 1.02, .93, 1.03, .98), (5, -3, 3, 7, -5, 0, 4))):
    p.body((s * POST, 0, Z), [(0, 42, 41), (23, 49, 48), (55, 31, 30)], 7, STONE, 1, lambda j, k: fat[(k + j) % 7], turn=turn, rise=lambda j, k: rise[k] * (0, 1, .6)[j], top=STONET)

# ---- posts and beam
p.part('posts', 'stand')
for s in (-1, 1): p.board((s * POST, 40, Z), (35, 150, 35), [WOOD, WOODT], chamfer=3, top=WOODT, taper=.95)
p.part('beam', 'stand'); p.beam((-POST + 8, BEAM, Z), (POST - 8, BEAM, Z), 25, 27, WOOD, chamfer=2.5)

# ---- the cod. rows: how far from the tail knot, half width, half height, middle (up), shoulder (share of width, of height)
ROWS = [(0, 6, 9, 0, .75, .5), (26, 15, 19, 0, .78, .5), (60, 22, 26, -1, .78, .42), (88, 23, 26, -2, .66, .62), (112, 17, 18, -2, .72, .5), (127, 8, 9, -4, .8, .45)]
def fish(x, up, yaw, roll, long, n):
    own = f'fish{n}'
    z0 = Z - 13 - 4; y, r = math.radians(yaw), math.radians(roll)
    def at(a, u, d):                                # across, up, distance from the beam's band -> the world
        a, u = a * math.cos(r) - u * math.sin(r), a * math.sin(r) + u * math.cos(r); return (x + a * math.cos(y) + d * math.sin(y), up + u, z0 - d * math.cos(y) + a * math.sin(y))
    p.part('ties', 'stand')
    p.board((x, BEAM - 17.5, Z), (24, 35, 34), [TIE, TIET], chamfer=2.5, top=TIET)                      # round the beam
    p.part('ties2', own); p.solid([[at(a * f, u * f, d) for a, u in ((-9, -11), (9, -11), (9, 11), (-9, 11))] for d, f in ((23, .85), (25, 1), (36, 1), (38, .85))], TIE)      # round the tail
    p.part('tails', own)
    o = [(30, 6), (13, 13), (-2, 25), (4, 5), (4, -5), (-2, -25), (13, -13), (30, -6)]
    F = [[at(w, u, d) for d, u in o] for w in (-2.2, 2.2)]; p.apart = True; A, B = p.pts(F[0]), p.pts(F[1]); p.apart = False
    for L in (A, B):
        for q in ((0, 1, 3), (1, 2, 3), (4, 5, 6), (4, 6, 7), (0, 3, 4), (0, 4, 7)): p.tri(*(L[i] for i in (q if L is A else q[::-1])), FIN)
    for i in range(8): j = (i + 1) % 8; p.quad(A[j], A[i], B[i], B[j], FIN)
    p.part('fish', own); L = []
    for d, w, t, m, sw, st in ROWS:
        half = [(0, t), (sw * w, st * t), (w, -.12 * t), (.62 * w, -.75 * t), (0, -t)]
        L.append([at(a, m + u, 36 + d * long) for a, u in half + [(-a, u) for a, u in half[3:0:-1]]])
    def col(b, k):
        k = min(k, 7 - k); return BACK if k == 0 else (HEAD if b >= 3 else SIDE) if k < 3 else BELLY
    p.solid(L, col, top=HEAD, bottom=SIDE)
    p.part('eyes', own)
    for a, b in ((1, 2), (7, 6)):
        P = [np.array(L[i][k], float) for i, k in ((3, a), (4, a), (4, b), (3, b))]; f = lambda s, t: (P[0] * (1 - s) + P[1] * s) * (1 - t) + (P[3] * (1 - s) + P[2] * s) * t
        c = f(.6, .5); e = P[1] - P[0]; e /= np.linalg.norm(e); n = np.cross(e, P[3] - P[0]); n /= np.linalg.norm(n); n *= np.sign((n @ (c - np.mean(L[3] + L[4], 0)))); g = np.cross(n, e)
        q = [tuple(c + e * i + g * j + n * 1.2) for i, j in ((-4.6, 0), (0, -4.6), (4.6, 0), (0, 4.6))]          # one flat lozenge: with a rim it shone through from the far side
        p.apart = True; p.quad(*p.pts(q), EYE); p.apart = False
for n, (x, up, yaw, roll, long) in enumerate(((-93, 160, -2, 3, 1), (-31, 162, 1.5, -3, .97), (31, 160, -1, 2, 1.02), (93, 161, 2, -2, .98))): fish(x, up, yaw, roll, long, n)
g = Rig('rack'); g.joint('stand', None, (0, 0, 0))
for n, x in enumerate((-93, -31, 31, 93)): g.joint(f'fish{n}', 'stand', (x, BEAM - 10, Z - 14))
g.pins(p); m = p.finish(g.numbers())
# finish() cannot tell which way a lone flat face looks: turn each eye away from the middle of its own fish, as the fish's skin is turned
V, F, who = np.array(m.V, float), np.array(m.F), np.array(p.part_of); mid = V[F].mean(1); nor = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); near = np.array([min((-93, -31, 31, 93), key=lambda x: abs(x - c)) for c in mid[:, 0]])
out = np.sign(nor[:, 0] * (mid[:, 0] - near)); skin = np.sign(out[who == 'fish'].sum()); turn = (who == 'eyes') & (out != skin); F[turn] = F[turn][:, ::-1]; m.d['faces'] = type(m.d['faces'])(type(m.d['faces'][0])(int(i) for i in f) for f in F)
m.save('model.bin'); print(len(m.F), 'faces', [(q, sum(1 for y in p.part_of if y == q)) for q in dict.fromkeys(p.part_of)])

# they beat like flags; `hang`: the minute without wind, sixty seconds: they fall, swing, and hang
g.sampled('idle', lambda t: {f'fish{n}': (3.2 * math.sin(math.tau * t / 40 + n * 1.9) + 1.5 * math.sin(math.tau * t / 24 + n), 4 * math.sin(math.tau * t / 60 + n * 2.3), 0) for n in range(4)}, 120, 4)
def hang(t):
    out = {}
    for n in range(4):
        u = max(0, t - 6 - n * 7); a = 88 * (1 - math.exp(-u / 22) * math.cos(u * .085)); out[f'fish{n}'] = (WAY * a, 0, 0)
    return out
import sys; WAY = -1
g.sampled('hang', hang, 400, 8, loop=False, loop_frames=1); g.write('clips')          # it holds its last frame until it is told otherwise
