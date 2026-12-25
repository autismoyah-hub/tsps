"""What gave ours away in blind line-ups, measured the same way on 110 real creatures of 2 to 5 tiles with models of id 33000 and up (craft/blind.md).
A number outside the real range is a question to answer with a picture, not a fault by itself: one real creature in ten lies outside each line too."""
from collections import Counter, defaultdict
import numpy as np

REAL = dict(pieces=(1, 1, 15), patches=(0, .06, .21), largest=(.36, 1, 1))          # tenth, middle and ninetieth of a hundred


def _roots(n, pairs):
    p = list(range(n))
    def find(i):
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    for a, b in pairs: p[find(a)] = find(b)
    return [find(i) for i in range(n)]


def tells(m):
    """pieces: closed or open pieces with more than 0.2% of the surface that touch no other at a vertex (the client shades across a shared vertex). largest: the share of the biggest one.
    patches: the share of the surface in fields of one paint (hue and saturation; its lightness may run, or an evened model would be all patches) smaller than 0.5% of it. shadow: stands on a dark see-through disc."""
    d = m.solid(); F = m.F[d]; V = m.V; C = m.C[d]; A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; key = {}; W = np.array([key.setdefault(tuple(v), len(key)) for v in V.tolist()]); E = defaultdict(list)
    for i, f in enumerate(W[F]):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if f[a] != f[b]: E[min(f[a], f[b]), max(f[a], f[b])].append(i)
    pairs = [(x[0], j) for x in E.values() for j in x[1:]]; T = A.sum()
    def shares(r):
        c = Counter()
        for k, a in zip(r, A): c[k] += a / T
        return c
    at = {}; P = shares(_roots(len(F), [(i, at.setdefault(int(v), i)) for i, f in enumerate(W[F]) for v in f])); Q = shares(_roots(len(F), [(i, j) for i, j in pairs if C[i] >> 7 == C[j] >> 7]))
    al = np.array(m.d['alpha'] or [0] * len(m.F)); low = V[:, 1].max(); sh = [(V[f, 1] > low - 14).all() for f in m.F[(al >= 60) & (al < 250)]]
    return dict(pieces=sum(x > .002 for x in P.values()), largest=round(max(P.values()), 2), patches=round(sum(x for x in Q.values() if x < .005), 2), shadow=any(sh))


def report(m, peers):
    """peers: [(name, Model)]. -> lines to print"""
    t = tells(m); P = [(n, tells(p)) for n, p in peers]; out = ['what gives ours away in a blind line-up (craft/blind.md), against 110 real creatures and the peers:']; say = lambda k: ', '.join(f'{n} {q[k]}' for n, q in P)
    out.append(f'  {"LOOK" if t["pieces"] > REAL["pieces"][2] else "ok  "} separate pieces {t["pieces"]}, the largest {t["largest"]:.0%} of the surface; 6 real in 10 are one piece, 9 in 10 have 15 or fewer; peers: {say("pieces")}')
    out.append(f'  {"LOOK" if t["patches"] > REAL["patches"][2] else "ok  "} {t["patches"]:.0%} of the surface in patches of paint too small to be a field; real: middle 6%, nine in ten under 21%; peers: {say("patches")}')
    out.append(f'  {"LOOK" if t["shadow"] and not any(q["shadow"] for _, q in P) else "ok  "} ground shadow {"yes" if t["shadow"] else "no"}; 1 real in 3 has one; peers: {say("shadow")}'); return out
