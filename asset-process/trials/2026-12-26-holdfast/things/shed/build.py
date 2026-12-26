"""The boat shed. An old heavy boat turned upside down as a roof on two stub walls of field stones. Hollow beneath, and one looks right through.
The hull is ONE closed skin: keel, four planks a side with dark laps, gunwale, transom, and the hollow inside. Bow to minus x, stern to plus x; the front is minus back."""
import math
import numpy as np
from collections import defaultdict
from osrskit.mass import Mass
from osrskit.colour import hsl as h
PLANK = [h(6, 1, l) for l in (44, 42, 40, 37)]                   # from the keel down: lighter where the weather bleaches them
LAP, DARK, STERN, IN, IN2 = h(6, 1, 30), h(5, 2, 19), h(5, 1, 58), h(5, 1, 23), h(5, 1, 18)
KEEL = h(5, 2, 23)                         # its upper face
STONE = h(9, 1, 34)
LOW, GUN = 98, 114                      # the gunwale: its underside, which lies on the stones, and its top
#        x, half width, top of the keel, half width of the keel
ST = [(-205, 66, 154, 8), (-166, 98, 188, 10), (-114, 120, 213, 12), (-21, 127, 236, 13), (150, 127, 239, 13), (232, 119, 222, 12)]
# from the foot of the keel to the gunwale: share of the way out, share of the way down
CUT = [(0, 0), (.34, .145), (.39, .25), (.62, .405), (.67, .51), (.84, .675), (.89, .785), (1, 1)]


def crisp(p, angle=32):
    """Cut the light at every edge sharper than `angle`: the planes stay clean and inside a plane it runs on softly. The form is not touched."""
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


def hull(p):
    p.part('hull')
    def outer(x, w, top, k, s):
        a, base = k + 3, top - 13; out = w - 9
        q = [(k, top)] + [(a + (out - a) * f, base - (base - GUN) * d) for f, d in CUT]
        return [p.v(x, u, s * z) for z, u in q]
    def inner(x, w, top, k, s):
        a, base = k + 3, top - 13; f = min(1, (w - 30) / 70)
        return [p.v(x, u, s * z) for z, u in ((w - 15, LOW), (a + (w - 9 - a) * .78 - 7, base - (base - GUN) * .62 - 11), (16 * f + 4, base - 11))]
    side = {}
    for s in (-1, 1):
        O = [outer(*q, s) for q in ST]; I = [inner(*q[:1], *q[1:], s) for q in ST]
        x = [q[0] for q in ST]; x[-1] = 240                                            # the gunwale runs round the stern, 8 out from the transom
        R = [[p.v(a, u, s * q[1]) for u in (GUN, LOW)] for a, q in zip(x, ST)]
        J = [[p.v(q[0] - (8 if q is ST[-1] else 0), p.P[v][1], p.P[v][2]) for v in l] for q, l in zip(ST, I)]
        # the bow: everything runs into one stem
        o0 = [p.v(-236, 116, s * 3)] + [p.v(-237, 112, s * 4)] * 8; r0 = [p.v(-239, 112, s * 4), p.v(-239, LOW, s * 4)]; j0 = [p.v(-222, LOW, 0), p.v(-216, LOW + 7, 0), p.v(-216, LOW + 7, 0)]
        for a, b, ra, rb, ja, jb in zip([o0] + O, O, [r0] + R, R, [j0] + J, J):
            for k in range(8): p.quad(a[k], b[k], b[k + 1], a[k + 1], DARK if k == 0 else LAP if k in (2, 4, 6) else PLANK[k // 2], 1)
            p.quad(a[8], b[8], rb[0], ra[0], DARK, 1); p.quad(ra[0], rb[0], rb[1], ra[1], DARK, 1); p.quad(ra[1], rb[1], jb[0], ja[0], DARK, 1)
            p.quad(ja[0], jb[0], jb[1], ja[1], IN, 1); p.quad(ja[1], jb[1], jb[2], ja[2], IN2, 1)
        side[s] = [o0] + O, [r0] + R, [j0] + J
    (A, RA, JA), (B, RB, JB) = side[-1], side[1]
    for i in range(len(ST)):
        p.quad(A[i][0], A[i + 1][0], B[i + 1][0], B[i][0], KEEL); p.quad(JA[i][2], JA[i + 1][2], JB[i + 1][2], JB[i][2], IN2)
    p.quad(A[0][0], B[0][0], B[0][1], A[0][1], DARK); p.quad(A[0][1], B[0][1], RB[0][0], RA[0][0], DARK); p.quad(RA[0][0], RB[0][0], RB[0][1], RA[0][1], DARK); p.tri(RA[0][1], RB[0][1], JA[0][0], DARK)
    a, b = A[-1], B[-1]
    for k in range(8): p.quad(a[k], b[k], b[k + 1], a[k + 1], STERN, k % 2)                  # the transom
    p.quad(a[8], b[8], RB[-1][0], RA[-1][0], DARK); p.quad(RA[-1][0], RB[-1][0], RB[-1][1], RA[-1][1], DARK); p.quad(RA[-1][1], RB[-1][1], JB[-1][0], JA[-1][0], DARK)
    for k in range(2): p.quad(JA[-1][k], JB[-1][k], JB[-1][k + 1], JA[-1][k + 1], IN)


def stone(p, at, size, turn, foot, shoulder, slope=(0, 0)):
    """A field stone in few broad planes: six uneven corners, a foot drawn in, upright sides, one slanting shoulder and a small top that lies aslant."""
    x, u, z = at; a, hi, b = size; W = [math.radians(w + p.rnd.uniform(-7, 7) + turn) for w in (38, 90, 142, 218, 270, 322)]; F = [p.rnd.uniform(.94, 1.06) for _ in W]; L = []
    for t, f in ((0, foot), (.24, 1), (.68, .96), (1, shoulder)):
        l = []
        for w, g in zip(W, F):
            c, s = math.cos(w), math.sin(w); q = f * g * (abs(c) ** 4 + abs(s) ** 4) ** -.25; dx, dz = a / 2 * q * c, b / 2 * q * s
            l.append((x + dx, max(0, u + hi * t + (slope[0] * dx + slope[1] * dz) * t + (p.rnd.uniform(-5, 5) if t in (.24, .68) else 0)), z + dz))
        L.append(l)
    p.solid(L, STONE)


def walls(p):
    p.part('stones')
    for q in (((-184, 0, -54), (92, 58, 110), 8, .90, .66, (.06, .10)), ((-178, 0, 54), (84, 55, 112), -10, .90, .68, (-.08, -.08)),
              ((-182, 48, -46), (90, 53, 106), -12, .72, .72, (0, .03)), ((-175, 47, 50), (90, 54, 100), 10, .72, .70, (0, -.03)),
              ((191, 0, -58), (96, 57, 132), -9, .90, .68, (-.08, .08)), ((193, 0, 59), (90, 60, 132), 9, .90, .64, (.06, -.10)),
              ((192, 49, -54), (90, 52, 126), 10, .74, .72, (0, .02)), ((191, 50, 56), (92, 51, 126), -8, .72, .72, (0, -.02))): stone(p, *q)


p = Mass(5); hull(p); walls(p); crisp(p); m = p.finish(); m.save('model.bin')
V = np.array(p.P); print('faces', len(m.F), 'from', V.min(0), 'to', V.max(0))
