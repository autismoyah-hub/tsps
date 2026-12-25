"""The Ferryman's drop: his back. A cape of ray hide on the collar of a real cape: dark, with the pale spots of his own back lying in the cloth, cut like the hind edge of a ray into two points, and
turned up a finger wide along the sides so that the pale underside shows. One thing of ours, the hide and its cut; fit, collar, folds and labels are the real cape's."""
import math
import numpy as np
from osrskit.gear import Donor
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
HIDE = [h(41,2,14), h(41,2,18), h(41,2,22), h(41,2,27)]; SPOT, SPOT2 = h(8,2,72), h(8,2,64); RIM = h(6,2,70); LIN = h(2,3,60)
ROW = [(163, 13, 13), (152, 19, 17), (138, 24, 19), (121, 28, 21), (103, 31, 22), (84, 34, 24), (66, 37, 25), (50, 40, 26), (36, 42.4, 26), (31.5, 43, 26)]          # up, half width, back
TS = [-1, -.92, -.66, -.40, -.14, .14, .40, .66, .92, 1]; N = len(TS) - 1
def sheet():
    s = Skin(); s.part('hide', 8); G = []
    for i, (u, w, b) in enumerate(ROW):
        r = []
        for k in range(N + 1):
            t = TS[k]; a = abs(t); hang = 0 if i < 6 else min(1, (i - 5) / 3) * 13 * (1 - a) ** .8          # the hem climbs to the middle: two points and a small one
            fold = .7 * math.cos(3 * math.pi * t) * min(1, i / 4); r.append(s.v(w * t, u + hang, b + 3.4 * (1 - t * t) + fold + (1.6 if k in (4, 5) else 0), new=True))
        G.append(r)
    spot = {(2, 3), (2, 6), (4, 2), (4, 7), (6, 3), (6, 6)}          # two files beside the spine, as on his back
    mid, SIZE = {}, (.80, .74, .62)
    for i in range(len(ROW) - 1):
        for k in range(N):
            q = (G[i][k], G[i][k + 1], G[i + 1][k + 1], G[i + 1][k]); at = ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)); hit = [j for j, p in enumerate(at) if p in spot]
            c = RIM if k in (0, N - 1) and i > 0 or i == len(ROW) - 2 else HIDE[(3 if k == 4 else 1) - (i > 5) + ((k in (3, 5) and i % 3 == 1))]
            if not hit: s.quad(*q, c, (i + k) % 2); continue
            j = hit[0]; p = q[j:] + q[:j]; A = at[j]; big = SIZE[A[0] // 2 - 1]          # a corner cut off in three strokes: four such make a round spot; its edge points belong to both quads they lie between
            def cut(o, f, key):
                if key not in mid: P0, P1 = np.array(s.P[p[0]]), np.array(s.P[p[o]]); mid[key] = s.v(*(P0 + (P1 - P0) * f), new=True)
                return mid[key]
            m1, m2 = (cut(e, big * (.95 + .1 * ((A[0] + at[(j + e) % 4][1]) % 2)), (A, at[(j + e) % 4])) for e in (1, 3)); m3 = cut(2, big * .80, (A, i, k)); w = SPOT if A[0] % 3 else SPOT2
            for t_, c_ in (((p[0], m1, m3), w), ((p[0], m3, m2), w), ((m1, p[1], p[2]), c), ((m1, p[2], m3), c), ((m3, p[2], m2), c), ((m2, p[2], p[3]), c)): s.tri(*t_, c_)
    s._up = set(range(len(s.F))); return s
def want_back(s):          # every face looks backward
    for n, f in enumerate(s.F):
        a, b, c = (np.array(s.P[i], float) for i in f)
        if np.cross(b - a, c - a)[2] < 0: s.F[n] = (f[0], f[2], f[1])
    return s
for sex in 'mf':
    d = Donor(21295, sex); V = d.P.copy(); L = d.L.copy(); collar = np.isin(L[d.F], [8]).all(1); d.clear(~collar); d.paint(np.ones(len(d.F), bool), lambda c, n, k: RIM if n[1] < .15 and n[2] < .2 else HIDE[int(np.clip(round(1.4 + 1.6 * n[1] + .6 * n[2]), 0, 3))])
    k0 = len(d.P); d.add(want_back(sheet()), 9, priority=5, lining=(LIN, 0), tag='hide', warp=False)
    if sex == 'f':          # carried as a whole from his cape to hers: point by point the spots were bent out of shape
        a, b = (Donor(21295, x) for x in 'mf'); box = lambda e: (e.P[~np.isin(e.L, [8])].min(0), e.P[~np.isin(e.L, [8])].max(0)); (l0, h0), (l1, h1) = box(a), box(b); P = d.P[k0:]; d.P[k0:] = (P - l0) / (h0 - l0) * (h1 - l1) + l1
    for i in range(k0, len(d.P)): u = d.P[i][1]; d.L[i] = 8 if u > 158 else 10 if u > 150 else 9 if u > 108 else 14 if u > 70 else 13 if u > 52 else 12          # by height alone, so that a row stays a row and the lining never comes through
    d.save(f'cape-{sex}.bin')
    if sex == 'm': d.save_inventory('cape-i.bin')
