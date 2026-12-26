"""The Patient ferry: the river has gone, the boat still lies where the water carried it, held by the four trunks it was once moored to. After paint/ferry-2.png.
Bow to minus x, front minus back. WATER is the height at which the river stood (the hog's legs are dark to the same line). The bell stirs, then rests."""
import math
from collections import defaultdict
import numpy as np
from osrskit.mass import Mass
from osrskit.rig import Rig, key
from osrskit.colour import hsl as h
WATER = 104
PALE, PALE2, RIM, WET, WET2 = h(6, 2, 42), h(6, 2, 38), h(6, 2, 54), h(5, 2, 17), h(5, 2, 14)
IN, FLOOR, SEAT, SEAT2 = h(5, 2, 27), h(5, 2, 22), h(6, 2, 50), h(6, 2, 40)
BARK, BARK2, CUT = h(5, 3, 30), h(5, 3, 25), h(6, 2, 58)
BRASS, BRASS2, HOLLOW = h(7, 5, 46), h(7, 5, 40), h(6, 4, 14)


def crisp(p, angle=32):
    """Cut the light at every edge sharper than `angle` (from the kit's trial `boat shed`): planes stay clean, the form is not touched."""
    [print('FAULT', f) for f in p.faults()]
    F = [tuple(f) for f in p._oriented()]; P = np.array(p.P, float); T = P[np.array(F)]; N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]
    at, G = defaultdict(list), [list(f) for f in F]
    for i, f in enumerate(F): [at[v].append(i) for v in f]
    for v, fs in at.items():
        left, first = set(fs), True
        while left:
            todo = [left.pop()]; group = list(todo)
            while todo:
                i = todo.pop()
                for j in [j for j in left if len(set(F[i]) & set(F[j])) == 2 and N[i] @ N[j] > math.cos(math.radians(angle))]: left.discard(j); todo.append(j); group.append(j)
            if not first:
                w = p.v(*p.P[v], p.L[v], new=True)
                for i in group: G[i][F[i].index(v)] = w
            first = False
    p.F = [tuple(f) for f in G]; p._oriented = lambda: p.F; p.faults = lambda: []


p = Mass(4)
# ---- the hull, one closed skin. station: x, rim (half width, up), half width at the water, chine (half width, up), bottom (half width, up)
ST = [(-138, (24, 176), 13, (9, 96), (3, 91)), (-96, (47, 149), 37, (31, 88), (17, 80)), (-34, (62, 137), 54, (48, 86), (31, 76)), (42, (65, 138), 56, (50, 86), (33, 76)),
      (106, (58, 149), 48, (42, 90), (27, 80)), (156, (45, 166), 37, (32, 96), (20, 88))]
p.part('hull', 'boat')
FL = 112                                                                      # the floor inside
side = {}
for q in (-1, 1):
    O = [[p.v(x, u, q*z) for z, u in (b, c, (w, WATER), r)] for x, r, w, c, b in ST]
    I = [[p.v(x + (8 if k == 0 else -8 if k == 5 else 0), u, q*z) for z, u in ((max(2, r[0] - 10), r[1]), (max(1, w - 12), max(FL, r[1] - 30) if k in (0,) else FL))] for k, (x, r, w, c, b) in enumerate(ST)]
    side[q] = O, I
tip, stem, foot = [[p.v(x, u, q*z) for q in (-1, 1)] for x, u, z in ((-176, 212, 3), (-154, WATER, 3), (-142, 92, 2))]
for n, q in enumerate((-1, 1)):
    O, I = side[q]
    for a, b, c, d in zip(O, O[1:], I, I[1:]):
        p.quad(a[0], b[0], b[1], a[1], WET2); p.quad(a[1], b[1], b[2], a[2], WET); p.quad(a[2], b[2], b[3], a[3], PALE)
        p.quad(a[3], b[3], d[0], c[0], RIM); p.quad(c[0], d[0], d[1], c[1], IN)
    a = O[0]; p.quad(tip[n], a[3], a[2], stem[n], PALE); p.quad(stem[n], a[2], a[1], foot[n], WET); p.tri(foot[n], a[1], a[0], WET2)
(A, IA), (B, IB) = side[-1], side[1]
for i in range(5): p.quad(A[i][0], A[i + 1][0], B[i + 1][0], B[i][0], WET2); p.quad(IA[i][1], IA[i + 1][1], IB[i + 1][1], IB[i][1], FLOOR)
p.quad(tip[0], tip[1], stem[1], stem[0], PALE2); p.quad(stem[0], stem[1], foot[1], foot[0], WET); p.quad(foot[0], foot[1], B[0][0], A[0][0], WET2)
p.quad(tip[0], tip[1], B[0][3], A[0][3], RIM); p.quad(A[0][3], B[0][3], IB[0][0], IA[0][0], RIM); p.quad(IA[0][0], IB[0][0], IB[0][1], IA[0][1], IN)
a, b = A[5], B[5]
p.quad(a[0], b[0], b[1], a[1], WET2); p.quad(a[1], b[1], b[2], a[2], WET); p.quad(a[2], b[2], b[3], a[3], PALE2); p.quad(a[3], b[3], IB[5][0], IA[5][0], RIM); p.quad(IA[5][0], IB[5][0], IB[5][1], IA[5][1], IN)
p.part('seats', 'boat')
for x, z in ((-52, 50), (62, 55)): p.board((x, 122, 0), (26, 7, 2*z), SEAT2, top=SEAT)

# ---- the trunks: six-sided, crooked, each its own way; wet to the line, dry bark above
p.part('trunks', 'boat')
def trunk(path, turn):
    """path: (x, up, back, half width). A ring is put in at the river's height."""
    k = next(i for i, q in enumerate(path) if q[1] > WATER); a, b = np.array(path[k - 1], float), np.array(path[k], float); path = path[:k] + [tuple(a + (b - a)*(WATER - a[1])/(b[1] - a[1]))] + path[k:]; L = []
    for i, (x, u, z, r) in enumerate(path):
        L.append([(x + r*math.cos(math.radians(60*j + turn)), u + (4*math.cos(math.radians(60*j + turn + 40)) if i == len(path) - 1 else 0), z + r*math.sin(math.radians(60*j + turn))) for j in range(6)])
    p.solid(L, lambda b, j: (WET if j % 3 else WET2) if b < k else (BARK if j % 3 else BARK2), bottom=WET2, top=CUT)
trunk([(-102, 0, -76, 15), (-95, 44, -80, 13), (-80, 92, -63, 13), (-68, 146, -70, 12), (-64, 176, -75, 11)], 8)
trunk([(-66, 0, 70, 14), (-74, 52, 76, 12), (-70, 98, 64, 12), (-62, 158, 71, 11), (-54, 190, 76, 10)], 25)
trunk([(88, 0, -82, 15), (106, 50, -86, 13), (90, 94, -67, 13), (96, 140, -74, 12), (102, 170, -78, 11)], 0)
trunk([(108, 0, 72, 14), (98, 46, 78, 12), (104, 98, 64, 12), (106, 166, 71, 11), (114, 200, 76, 10)], 40)

# ---- the bell on its bent post
p.part('post', 'boat')
def bar(P, w, col):
    L = []
    for i, (x, u) in enumerate(P):
        a = np.array(P[max(0, i - 1)]); b = np.array(P[min(len(P) - 1, i + 1)]); d = (b - a)/np.linalg.norm(b - a); n = np.array((-d[1], d[0]))*w*(1.06 if 0 < i < len(P) - 1 else 1)
        L.append([(x + n[0]*s, u + n[1]*s, z*w) for s, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    p.solid(L, col)
bar([(146, 113), (147, 226), (138, 246), (120, 253), (84, 250)], 8, lambda b, j: BARK if j % 2 else BARK2)
p.part('bell', 'bell'); BX = 93
p.turned((BX, 200, 0), [(4, 14), (0, 22), (7, 20), (20, 13), (31, 10), (36, 5), (46, 4)], [HOLLOW, BRASS2, BRASS, BRASS, BRASS2, BARK2], n=8)
crisp(p)
R = Rig('ferry'); R.joint('boat', None, (0, WATER, 0)); R.joint('bell', 'boat', (BX, 244, 0)); R.pins(p)
m = p.finish(R.numbers()); m.save('model.bin'); V = np.array(p.P); print(len(p.F), 'faces, from', V.min(0), 'to', V.max(0))
N = 160
def idle(t):
    much = key(t, (0, 0), (12, 1), (100, 0), (160, 0)); return {'bell': (3*much*math.sin(math.tau*t/40 + 1)*(t < 100), 0, 7*much*math.sin(math.tau*t/40))}
R.sampled('idle', idle, N, 5); R.write('clips')
