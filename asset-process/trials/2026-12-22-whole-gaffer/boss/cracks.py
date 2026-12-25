"""Fire showing through the slag: a crack is CUT into the skin (the faces it crosses are split), never laid over it, so nothing fights for which is drawn
first. path: a few places on the surface; the crack follows the shortest run of faces between them, zigzags from edge to edge and tapers to nothing."""
import heapq, math, random
from collections import defaultdict
import numpy as np

SKIN = ('body', 'arm', 'leg', 'hand', 'foot')


def cracks(s, paths, seed=3):
    """paths: [(places, width, (hot, warm, deep))]. Returns the indices of the faces that burn."""
    R = random.Random(seed); used = set(); burning = []; drop = set()
    P = lambda i: np.array(s.P[i], float)
    F = list(s.F)
    ok = [i for i, f in enumerate(F) if s.part_of[i] in SKIN and s.alpha[i] != 255]
    edges = defaultdict(list)
    for i in ok:
        for k in range(3): edges[frozenset((F[i][k], F[i][(k + 1) % 3]))].append(i)
    near = defaultdict(list)
    for e, v in edges.items():
        if len(v) == 2: near[v[0]].append((v[1], e)); near[v[1]].append((v[0], e))
    C = {i: (P(F[i][0]) + P(F[i][1]) + P(F[i][2])) / 3 for i in ok}

    def route(a, b):
        Q = [(0, a)]; dist = {a: 0}; back = {}
        while Q:
            d, x = heapq.heappop(Q)
            if x == b: break
            for y, e in near[x]:
                if y in used: continue
                nd = d + np.linalg.norm(C[y] - C[x])
                if nd < dist.get(y, 1e18): dist[y] = nd; back[y] = (x, e); heapq.heappush(Q, (nd, y))
        if b not in dist: return None
        run = [b]
        while run[-1] != a: run.append(back[run[-1]][0])
        return run[::-1]

    def add(i, a, b, c, col, like):
        """a face in the place of face i, turned as it was"""
        A, B, D = (P(x) for x in F[i]); n = np.cross(B - A, D - A)
        x, y, z = P(a), P(b), P(c); m = np.cross(y - x, z - x)
        if np.linalg.norm(m) < .5: return
        if m @ n < 0: b, c = c, b
        k = len(s.F)
        s.F.append((a, b, c)); s.C.append(int(col)); s.part_of.append(s.part_of[i]); s.flat.append(s.flat[i]); s.alpha.append(s.alpha[i]); s.pri.append(s.pri[i])
        if i in s._glowed: s._glowed[k] = s._glowed[i]
        if like: burning.append(k)

    for places, wide, (hot, warm, deep) in paths:
        ends = []
        for p in places:
            cand = [i for i in ok if i not in used]
            ends.append(min(cand, key=lambda i: np.linalg.norm(C[i] - np.array(p, float))))
        run = [ends[0]]
        for a, b in zip(ends, ends[1:]):
            r = route(run[-1], b)
            for x in (r or [])[1:]:
                if x in run: del run[run.index(x) + 1:]           # it doubled back: cut the loop out, so neighbours stay neighbours
                else: run.append(x)
        if len(run) < 3: continue
        n = len(run)
        shared = []
        for x, y in zip(run, run[1:]):
            e = next(e for z, e in near[x] if z == y)
            shared.append(e)
        cut = []
        for k, e in enumerate(shared):
            u, v = sorted(e); A, B = P(u), P(v); L = np.linalg.norm(B - A) or 1
            w = wide * (1 - .75 * abs(k + .5 - n * .35) / (n * .65))
            h = min(.42, max(.04, w / 2 / L)); t = min(1 - h - .04, max(h + .04, .5 + R.uniform(-.3, .3)))
            pt = {}
            for tt in (t - h, t + h):
                q = A + (B - A) * tt
                pt[tt] = s.v(*q, label=s.L[u] if tt < .5 else s.L[v], new=True)
            cut.append({u: pt[t - h], v: pt[t + h]})            # the point nearer u, the point nearer v
        for k, i in enumerate(run):
            used.add(i); drop.add(i)
            a, b, c = F[i]
            col = hot if abs(k - n * .35) < n * .18 else warm if abs(k - n * .35) < n * .4 else deep
            if k in (0, n - 1):
                e = shared[0 if k == 0 else -1]; m = cut[0 if k == 0 else -1]; u, v = sorted(e)
                o = next(x for x in F[i] if x not in e)
                tip = s.v(*((C[i] + (P(u) + P(v)) / 2) / 2), label=s.L[o], new=True)
                add(i, tip, m[u], m[v], deep, True)
                for x, y in ((u, m[u]), (m[v], v), (v, o), (o, u)): add(i, x, y, tip, s.C[i], False)
                continue
            ei, eo = shared[k - 1], shared[k]; mi, mo = cut[k - 1], cut[k]
            V = next(iter(ei & eo)); X = next(iter(ei - {V})); Y = next(iter(eo - {V}))
            add(i, V, mi[V], mo[V], s.C[i], False)
            add(i, mi[V], mi[X], mo[Y], col, True); add(i, mi[V], mo[Y], mo[V], col, True)
            add(i, mi[X], X, Y, s.C[i], False); add(i, mi[X], Y, mo[Y], s.C[i], False)
    # take the cut faces away, keeping every list in step
    keep = [i for i in range(len(s.F)) if i not in drop]; new = {o: n for n, o in enumerate(keep)}
    for name in ('F', 'C', 'part_of', 'flat', 'alpha', 'pri'): setattr(s, name, [getattr(s, name)[i] for i in keep])
    s._glowed = {new[k]: v for k, v in s._glowed.items() if k in new}
    if getattr(s, '_up', None): s._up = {new[k] for k in s._up if k in new}
    return [new[i] for i in burning if i in new]
