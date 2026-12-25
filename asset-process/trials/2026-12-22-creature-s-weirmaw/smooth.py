"""Halve the long edges of a finished skin along its own curve, so that broad planes turn softly as on the real ones. No T-joints: an edge is split for both its faces."""
import numpy as np
def soften(s, longest=40, bulge=.7, spare=()):
    """longest: edges over this are halved (one pass). bulge: 0 leaves the middle on the straight edge, 1 puts it on the curve the corners' normals ask for. spare: parts left alone."""
    P = [np.array(p, float) for p in s.P]; F = s._oriented(); N = {}
    for a, b, c in F:
        n = np.cross(P[b] - P[a], P[c] - P[a])
        for v in (a, b, c): N[v] = N.get(v, 0) + n
    N = {v: n / max(1e-9, np.linalg.norm(n)) for v, n in N.items()}; use = {}
    for i, f in enumerate(F):
        for k in range(3): use.setdefault(frozenset((f[k], f[(k + 1) % 3])), []).append(i)
    mid = {}
    for e, fs in use.items():
        a, b = tuple(e)
        if len(fs) != 2 or any(s.part_of[i] in spare for i in fs) or np.linalg.norm(P[a] - P[b]) <= longest: continue
        m = (P[a] + P[b]) / 2; d = -((m - P[a]) @ N[a] * N[a] + (m - P[b]) @ N[b] * N[b]) / 2 * bulge; keep = s._label; mid[e] = s.v(*(m + d), label=min(s.L[a], s.L[b], key=str), new=True); s._label = keep
    rows = []; M = lambda a, b: mid.get(frozenset((a, b)))
    for i, (a, b, c) in enumerate(F):
        x, y, z = M(a, b), M(b, c), M(c, a); n = sum(v is not None for v in (x, y, z))
        if n == 0: T = [(a, b, c)]
        elif n == 3: T = [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
        else:
            while not (x is not None and (n == 1 or y is not None)): a, b, c, x, y, z = b, c, a, y, z, x          # turn it so that the split sides come first
            T = [(a, x, c), (x, b, c)] if n == 1 else [(x, b, y), (a, x, y), (a, y, c)]
        rows += [(t, i) for t in T]
    for k in ('C', 'part_of', 'flat', 'alpha', 'pri'): old = getattr(s, k); setattr(s, k, [old[i] for _, i in rows])
    s._glowed = {n: s._glowed[i] for n, (_, i) in enumerate(rows) if i in s._glowed}; s.F = [t for t, _ in rows]; print('softened: faces', len(F), 'to', len(rows)); return len(mid)
