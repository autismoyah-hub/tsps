"""Faults a player would see. Run on ours AND on the real peers with the same code, so a number only counts when the real ones do better.

  holes, bad edges, faces of no area          at rest
  tears        an edge that opens far beyond its rest length in some pose (worst ones named with the labels at both ends)
  flips        faces that turn inside out against their neighbours in a pose (a dark or missing patch)
  feet         lowest point over each clip: floating or sunk; for the walk, slip of the planted foot against the ground
  copies       vertices that sit on a peer's vertices (an original must not be a moved real model)"""
from collections import Counter, defaultdict
import numpy as np
from .asset import Asset, game, read_clip


def poses(m, clip):
    return [m.posed(f, b) for f, b in clip['frames']]


def edges(F):
    return np.unique(np.sort(np.vstack((F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]])), axis=1), axis=0)


def motion(m, clip, scale=(128, 128), travel=None, soles=None):
    d = m.solid(); F = m.F[d]; V = m.V; L = m.L; E = edges(F); r0 = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); ok = r0 > 0
    P = poses(m, clip); worst = np.zeros(len(E)); at = np.zeros(len(E), int); s = np.array([scale[0], scale[1], scale[0]]) / 128
    big = np.zeros(len(E)); low = []
    for k, p in enumerate(P):
        l = np.linalg.norm(p[E[:, 0]] - p[E[:, 1]], axis=1); g = l - r0; big = np.maximum(big, g); q = np.where(ok, l / np.maximum(r0, 1), 1); up = q > worst; worst[up] = q[up]; at[up] = k
        low.append(float((-p[np.unique(F), 1]).min() * s[1]))
    size = np.ptp(V[np.unique(F)], axis=0).max(); bad = np.argsort(-big)[:6]
    out = dict(stretch_p99=round(float(np.quantile(worst, .99)), 2), over_2x=int(((worst > 2) & (big > .03 * size)).sum()), widest=round(float(big.max() / size), 3),
               lowest=[round(min(low), 1), round(max(low), 1)],
               worst=[dict(key=int(at[i]), labels=sorted((int(L[E[i, 0]]), int(L[E[i, 1]]))), rest=round(float(r0[i]), 1), opens=round(float(big[i]), 1)) for i in bad if big[i] > .03 * size])
    n0 = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); nb = defaultdict(list)
    for i, f in enumerate(F):
        for a, b in ((0, 1), (1, 2), (2, 0)): nb[frozenset((f[a], f[b]))].append(i)
    two = [(e, v) for e, v in nb.items() if len(v) == 2]; pr = np.array([v for _, v in two] or [(0, 0)]); un = lambda n: n / np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]; c0 = (un(n0)[pr[:, 0]] * un(n0)[pr[:, 1]]).sum(1); fold = tiny = 0
    # a fold shows where two joints meet and both faces are large enough to be seen; inside one stiff part (all its corners on one label) or on a splinter under 16 square units (half a pixel in the game) it is only the rounding to whole units
    stiff = (L[F] == L[F[:, :1]]).all(1); seen = ~stiff[pr].all(1) & (np.linalg.norm(n0, axis=1)[pr].min(1) / 2 >= 16)
    for k, p in enumerate(P):
        n = un(np.cross(p[F[:, 1]] - p[F[:, 0]], p[F[:, 2]] - p[F[:, 0]])); c = (n[pr[:, 0]] * n[pr[:, 1]]).sum(1); over = (c < -.6) & (c0 > -.2); tiny = max(tiny, int((over & ~seen).sum())); over &= seen
        if over.sum() > fold: fold, key, turned = int(over.sum()), k, np.flatnonzero(over)
    out['folded_over'] = fold; out['folded_unseen'] = tiny
    if fold: out['folded_at'] = dict(key=key, labels=Counter(tuple(sorted({int(L[v]) for v in two[i][0]})) for i in turned).most_common(3))          # the labels at the two ends of the folded edge: two of them is a joint
    if travel: out['slip'] = slip(m, clip, P, s, travel, soles)
    return out


def feet(m, at=None):
    """Vertices of the soles: the lowest at rest, grouped into feet by position; or those within 16 units (more on a big body) of the points given
    (asset.json "feet": [[x, up, back], ...], for bodies whose lowest points are not only soles)."""
    d = m.solid(); u = np.unique(m.F[d])
    if at:
        A = m.V * [1, -1, 1]; r = max(16, .045 * np.ptp(A[u], axis=0).max()); g = [u[np.linalg.norm(A[u] - np.array(p, float), axis=1) < r] for p in at]; return [x[A[x, 1] <= A[x, 1].min() + 4] for x in g if len(x)]
    V = m.V; X = V[:, [0, 2]]; y = -V[u, 1]; s = u[y <= y.min() + 4]; groups = []; r = max(14, .045 * np.ptp(V[u], axis=0).max())          # m.V is made anew at every call: asked once here, not for every pair
    for i in s:
        for g in groups:
            if np.linalg.norm(X[g] - X[i], axis=1).min() < r: g.append(i); break
        else: groups.append([i])
    return [np.array(g) for g in groups if len(g) > 1]


def slip(m, clip, P, s, travel, at=None):
    """How fast each planted foot moves back, in units a cycle, against the client's travel. Real walks: median 2.2 against 4."""
    L = clip['lengths']; out = []
    for g in feet(m, at):
        z = np.array([p[g, 2].mean() * s[2] for p in P]); y = np.array([(-p[g, 1]).min() * s[1] for p in P]); down = y <= y.min() + 4; v = []
        for k in range(len(P)):
            j = (k + 1) % len(P)
            if down[k] and down[j] and z[j] > z[k] - .01: v.append((z[j] - z[k]) / L[k])
        out.append(round(float(np.median(v)), 2) if v else None)
    return dict(travel=travel, planted_speed_by_foot=out)


def legs(m, at=None):
    """The soles again, those of one foot joined (toe and heel, claw and claw): [(vertices, x, back)]."""
    A = m.V * [1, -1, 1]; u = np.unique(m.F[m.solid()]); r = .14 * np.ptp(A[u], axis=0)[[0, 2]].max(); out = []
    for g in feet(m, at):
        c = A[g].mean(0)[[0, 2]]; near = [o for o in out if np.linalg.norm(A[o].mean(0)[[0, 2]] - c) < r]; out = [o for o in out if not any(o is n for n in near)] + [np.concatenate([g, *near])]
    return [(g, float(A[g, 0].mean()), float(A[g, 2].mean())) for g in out]


def footfall(m, clip, at=None):
    """Four legs: how long after the hind foot of its side the fore foot leaves the floor, as a share of the stride. None when it cannot be told."""
    F = legs(m, at)
    if not 3 <= len(F) <= 4: return None
    L = np.array(clip['lengths'], float); t = (np.cumsum(L) - L / 2) / L.sum(); P = poses(m, clip); mid = (min(b for *_, b in F) + max(b for *_, b in F)) / 2; Z = {}
    for g, x, b in F: z = np.array([p[g, 2].mean() for p in P]); Z['FH'[b > mid] + 'LR'[x < 0]] = (z - np.average(z, weights=L)) * L
    of = lambda n: {k: (z * np.exp(2j * np.pi * n * t)).sum() for k, z in Z.items()}; ph = max((of(n) for n in range(1, max(2, min(7, len(t) // 4)))), key=lambda q: sum(map(abs, q.values())))      # a clip may hold several strides
    d = [ph['F' + s] / abs(ph['F' + s]) * np.conj(ph['H' + s] / abs(ph['H' + s])) for s in 'LR' if {'F' + s, 'H' + s} <= set(ph) and min(abs(ph['F' + s]), abs(ph['H' + s])) > .2 * max(map(abs, ph.values()))]          # a tail that only drags is no hind foot
    return round(float(np.angle(sum(d)) / (2 * np.pi) % 1), 2) if d and abs(sum(d)) > .3 * len(d) else None


# Between the first two lie half of 120 real attacks (two tiles and up), over the third nine in ten. body: how far half of the body gets from its stand; pace: % of the height it covers a cycle; feet: the foot that moves most
CARRIED = {'four': dict(body=(.29, .61, .20), pace=(1.6, 3.4), feet=(.17, 1.03)), 'two': dict(body=(.14, .42, .08), pace=(.6, 2.1), feet=(.01, .35)), 'many': dict(body=(.15, .37, .07), pace=(.8, 1.9), feet=(.12, .67))}


# of an attack as eight moments show it (moments.shown). Real ones: 41 that stand as company. Ours, 84 versions asked 482 times: picked 87% of the time with a step under .15, 56% to .22, 37% to .42, 28% above;
# 70% with a bend under .13, 46% to .16, 33% above; 29% where both are good, 51% where one is not; the real ones in the same places 26% (22 December, evening)
SHOWN = dict(step=.25, bend=.22, half='.30 to .60 and .27 to .45')
# what nine in ten of those attacks do to their own skin: faces folded over, widest opening, new crossings. An attack was held against the peers' WALK until then, and blows were calmed to please it
ROUGH = dict(fold=95, widest=.23, cross=350)


def lands(m, clip, scale=(128, 128)):
    """Where a blow comes down: (lowest, highest point of what struck, how far in front of the creature's middle), in units of the world. What strikes: the fiftieth part of the
    body that moves fastest in the fastest key; where: in that key or the two after it, wherever it is lowest."""
    u = np.unique(m.F[m.solid()]); P = np.array(poses(m, clip), float)[:, u] * np.array([scale[0], scale[1], scale[0]]) / 128
    if len(P) < 3: return None
    d = np.linalg.norm(np.diff(P, axis=0), axis=2); k = int(np.quantile(d, .99, axis=1).argmax()); w = d[k] >= np.quantile(d[k], .98); q = min((P[j][w] for j in range(k + 1, min(len(P), k + 4))), key=lambda v: np.median(-v[:, 1])); return round(float((-q[:, 1]).min())), round(float((-q[:, 1]).max())), round(float(-np.median(q[:, 2])))


def carried(m, clip, at=None):
    """Does the body go into the blow? Same three numbers as CARRIED, in body heights, and which of its rows to read."""
    P = np.array(poses(m, clip), float); u = np.unique(m.F[m.solid()]); h = np.ptp(m.V[u, 1]); F = legs(m, at); far = np.median(np.linalg.norm(P[:, u] - P[0][u], axis=2), axis=1).max() / h; way = np.median(np.linalg.norm(np.diff(P[:, u], axis=0), axis=2).sum(0)) / h
    return dict(kind='two' if len(F) <= 2 else 'four' if len(F) <= 4 else 'many', body=round(float(far), 2), pace=round(float(100 * way / max(1, sum(clip['lengths']))), 1), feet=round(max([float(np.linalg.norm(P[:, g].mean(1) - P[0, g].mean(0), axis=1).max() / h) for g, *_ in F] or [0]), 2))


def inward(m):
    """Share of same-colour edge length that folds INWARD 30 degrees or more: valleys between masses. Real median 0.064 (0.015 to 0.139)."""
    d = m.solid(); F = m.F[d]; C = m.C[d]; V = m.V; E = defaultdict(list); W = {}; key = [W.setdefault(tuple(v), len(W)) for v in V.tolist()]
    for i, f in enumerate(F):
        for a, b in ((0, 1), (1, 2), (2, 0)): E[frozenset((key[f[a]], key[f[b]]))].append((i, f[a], f[b]))
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n = n / np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]; c = V[F].mean(1); tot = ins = 0
    for v in E.values():
        if len(v) != 2 or C[v[0][0]] != C[v[1][0]]: continue
        (i, a, b), (j, _, _) = v; l = np.linalg.norm(V[a] - V[b]); tot += l
        if n[i] @ n[j] < .866 and (c[j] - c[i]) @ n[i] > 0: ins += l
    return round(ins / max(1e-9, tot), 3)


def inside_out(m):
    """Parts of a closed skin that show their inside: {label: (faces, of)}. A limb twisted while it was bridged to its hole; it looks dark and hollow, and no count of holes finds it."""
    F = m.F[m.solid()]; V = m.V.astype(float); L = m.L; W = np.unique(np.round(V), axis=0, return_inverse=True)[1].reshape(-1); E = defaultdict(list)
    for i, f in enumerate(F):
        for k in range(3): E[frozenset((W[f[k]], W[f[(k + 1) % 3]]))].append(i)
    seen = set(); out = {}
    for i0 in range(len(F)):
        if i0 in seen: continue
        g, todo = [i0], [i0]; seen.add(i0)
        while todo:
            i = todo.pop()
            for k in range(3):
                near = E[frozenset((W[F[i][k]], W[F[i][(k + 1) % 3]]))]
                if len(near) == 2: new = [j for j in near if j not in seen]; seen.update(new); todo += new; g += new
        if len(g) < 40: continue
        T = V[F[g]]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]; c = T.mean(1); w = []
        for s in (.4, -.4):
            X = c + n * s; D = T[None] - X[:, None, None]; l = np.linalg.norm(D, axis=3); u, v, z = D[:, :, 0], D[:, :, 1], D[:, :, 2]
            w.append(np.abs(np.arctan2((u * np.cross(v, z)).sum(2), l.prod(2) + (u * v).sum(2) * l[:, :, 2] + (v * z).sum(2) * l[:, :, 0] + (z * u).sum(2) * l[:, :, 1]).sum(1) / (2 * np.pi)))
        a, b = w; wrong = (a > .5) & (b < .5) if (a > .5).sum() < (b > .5).sum() else (b > .5) & (a < .5)
        lab = L[F[g][:, 0]]
        for x in np.unique(lab):
            k, of = int(wrong[lab == x].sum()), int((lab == x).sum())
            if k > max(3, .3 * of): out[int(x)] = (k, of)
    return out


def crossings(m, clip=None, keys=8, spots=False, apart=False):
    """Pairs of faces that share no corner and pass through each other (legs through belly, jaw through neck): the worst of up to `keys` poses. In motion, or with apart, a piece
    that hangs on one joint alone is not counted against itself: it cannot bend, and only rounding makes its own bars nick each other."""
    d = m.solid(); F = m.F[d]; best = (0, None); share = None; n = len(clip['frames']) if clip else 1
    pick = sorted({round(i * (n - 1) / max(1, keys - 1)) for i in range(keys)}) if clip else [0]
    for k in pick:
        p = m.V if clip is None else m.posed(*clip['frames'][k]); T = p[F].astype(float); lo, hi = T.min(1), T.max(1)
        a, b = np.nonzero(np.triu((lo[:, None] < hi[None]).all(2) & (hi[:, None] > lo[None]).all(2), 1))
        if share is None:
            W = {}; w = np.array([W.setdefault(tuple(v), len(W)) for v in m.V.tolist()])[F]
        ok = ~(w[a][:, :, None] == w[b][:, None, :]).any((1, 2)); one = m.L[F]; stiff = np.where((one == one[:, :1]).all(1), one[:, 0], -1); ok &= ~((stiff[a] >= 0) & (stiff[a] == stiff[b])) if apart or clip is not None else True; a, b = a[ok], b[ok]
        hit = _cross(T[a], T[b]) if len(a) else np.zeros(0, bool); c = int(hit.sum())
        if c > best[0]: best = (c, k); where = (a[hit], b[hit])
    if spots:
        from collections import Counter
        if not best[0]: return best, []
        R = m.V[F].mean(1) * [1, -1, 1]; name = lambda i: Counter(m.L[F[i]].tolist()).most_common(1)[0][0]; n = Counter(); at = {}
        for i, j in zip(*where): q = tuple(sorted((name(i), name(j)))); n[q] += 1; at.setdefault(q, []).append((R[i] + R[j]) / 2 * [np.sign(R[i][0] or 1), 1, 1])
        return best, [(q, c, [int(x) for x in np.mean(at[q], 0)]) for q, c in n.most_common()]
    return best


def _cross(t, S):
    """For each pair: does an edge of one properly pierce the other."""
    def seg(P, Q, A, B, C):
        n = np.cross(B - A, C - A); a = ((P - A) * n).sum(-1); b = ((Q - A) * n).sum(-1); ok = a * b < -1e-6
        t_ = np.where(ok, a / np.where(a == b, 1, a - b), 0)[..., None]; X = P + (Q - P) * t_
        s = [(np.cross(V - U, X - U) * n).sum(-1) for U, V in ((A, B), (B, C), (C, A))]
        return ok & ((np.minimum.reduce(s) > 1e-6) | (np.maximum.reduce(s) < -1e-6))
    r = np.zeros(len(S), bool)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        r |= seg(t[:, a], t[:, b], S[:, 0], S[:, 1], S[:, 2]) | seg(S[:, a], S[:, b], t[:, 0], t[:, 1], t[:, 2])
    return r


def real_numbers(npc, slot):
    """A real creature's own motion numbers, measured once and kept on this machine."""
    import json
    from . import config
    g = game(); d = g.npc(npc); q = d['animations'][slot]; f = config.path('scratch') / 'real' / f'{npc}-{slot}-2.json'
    if f.exists(): return json.loads(f.read_text())
    k = read_clip(q) if q not in (-1, 65535) else None; b = g.body(npc)
    r = None if not k or k['weighted'] else dict(motion(b, k, d['scale'], 4 if slot == 3 else None), cross=crossings(b, k)[0])
    f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(r, default=float)); return r


def copied(m, scale, n, nscale):
    from scipy.spatial import cKDTree
    a = m.scaled(scale)[np.unique(m.F[m.solid()])]; b = n.scaled(nscale)[np.unique(n.F[n.solid()])]; best = 0
    for X in (a, a * [-1, 1, 1]):
        for _ in range(2):
            d, i = cKDTree(b).query(X); X = X + np.median(b[i] - X, axis=0)
        d, i = cKDTree(b).query(X); best = max(best, len(set(i[d < 1.75])) / len(b))
    return round(best, 3)


def joint_names(a):
    """{label number: joint name} where the clips are on a rig of ours; else empty."""
    import json
    for c in a.d['clips'].values():
        if isinstance(c, int): continue
        r = (a.dir / c).parent / '_rig'
        for f, get in ((r / 'labels.json', lambda d: d), (r / 'rig.json', lambda d: d['labels'])):
            if f.exists(): return {int(n): k for k, n in get(json.loads(f.read_text())).items()}
    return {}


def sunk(m, clip, name, scale=128, under=-8):
    """[(part, lowest, key)] of what goes under the floor in a clip, worst first."""
    P = poses(m, clip); used = np.zeros(len(m.V), bool); used[np.unique(m.F[m.solid()])] = True; out = []
    for l in set(m.L[used].tolist()):
        i = used & (m.L == l); y = [float((-p[i, 1]).min()) * scale / 128 for p in P]; k = int(np.argmin(y))
        if y[k] < under: out.append((name(l), round(y[k]), k))
    return sorted(out, key=lambda x: x[1])


def rests(m, clip):
    """How high the body stands at the end of a death, as a share of its standing height."""
    u = np.unique(m.F[m.solid()]); return round(float(np.ptp(m.posed(*clip['frames'][-1])[u, 1]) / np.ptp(m.V[u, 1])), 2)


def real_deaths(peers):
    """[(name, share)] for the peers: from the clips on their skeleton whose name says death."""
    g = game(); out = []
    for p in peers:
        try:
            q = next((i for i, n in g.same_skeleton(g.skeleton_id(g.npc(p)['animations'][0])).items() if 'death' in n), None)
            if q is not None: out.append((g.npc(p)['name'], rests(g.body(p), read_clip(q))))
        except Exception: pass
    return out


def strike(m, clip):
    """How hard an attack hits: the furthest any point travels in ONE key, in body heights, and in the wind-up before it. A strike is one or two keys."""
    P = poses(m, clip); u = np.unique(m.F[m.solid()]); h = np.ptp(m.V[u, 1]); go = [np.linalg.norm(q[u] - p[u], axis=1).max() / h for p, q in zip(P, P[1:])]
    if not go: return None
    k = int(np.argmax(go)); L = clip['lengths']; return dict(one_key=round(float(go[k]), 2), at_cycle=int(sum(L[:k + 1])), before=round(float(max(go[:max(1, k - 1)] or [0])), 2), wind_up=round(sum(L[:k + 1]) / max(1, sum(L)), 2))


HAND = dict(loose=(0, .01, .52), ringed=(.03, .06, .12), six=(.27, .33, .41), hubs=(.08, .13, .17))          # 192 new real creatures of two tiles and up (model ids above 48000): tenth, middle, ninetieth



def floating(m, gap=4):
    """Pieces that hang in the air beside the body: nothing of them within `gap` units of any other piece. -> [(faces, middle (x, up, back), distance, label)]"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    F = m.F[m.solid()]; V = m.V * [1, -1, 1]; at = {}; w = np.array([at.setdefault(tuple(v), len(at)) for v in V.tolist()])[F]; c = connected_components(coo_matrix((np.ones(2 * len(w)), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), shape=(len(at),) * 2))[1][w[:, 0]]; n = np.bincount(c)
    B = np.array([(i, j, 6 - i - j) for i in range(7) for j in range(7 - i)]) / 6; S = np.einsum('kj,fjx->fkx', B, V[F]); out = []
    for k in np.flatnonzero(n):
        if k == n.argmax() or (c != k).sum() == 0: continue
        me, them = S[c == k].reshape(-1, 3), S[c != k].reshape(-1, 3); d = cKDTree(them).query(me)[0].min()
        if d > gap + 6 and not len(crossings_between(V, F[c == k], F[c != k])): f = F[c == k]; out.append((int(n[k]), [int(x) for x in V[f].mean((0, 1))], round(float(d)), int(m.L[f].ravel()[0])))
    return out


def ghosts(m, clip, gap=60):
    """Hidden parts that are not hidden: faces nearly clear (alpha 240 to 253, there for one attack) that stand in the open in this clip. At alpha 250 a stack of them is a speck on bright sand.
    -> {label: (faces, furthest from the body)}"""
    from scipy.spatial import cKDTree
    al = np.array(m.d['alpha'] or [0] * len(m.d['faces'])); g = (al >= 240) & (al < 254); out = {}
    if not g.any(): return out
    P = m.posed(*clip['frames'][0]) if clip else m.V; B = np.array([(i, j, 6 - i - j) for i in range(7) for j in range(7 - i)]) / 6; F = m.F[g]
    d = cKDTree(np.einsum('kj,fjx->fkx', B, P[m.F[m.solid()]]).reshape(-1, 3)).query(P[F].mean(1))[0]; l = m.L[F[:, 0]]
    for x in np.unique(l[d > gap]): out[int(x)] = (int((d[l == x] > gap).sum()), round(float(d[l == x].max())))
    return out


def crossings_between(V, A, B):
    T, S = V[A], V[B]; lo, hi, l2, h2 = T.min(1), T.max(1), S.min(1), S.max(1); a, b = np.nonzero((lo[:, None] < h2[None]).all(2) & (hi[:, None] > l2[None]).all(2)); return np.flatnonzero(_cross(T[a], S[b])) if len(a) else np.zeros(0, int)


def hand(m, scale=(128, 128)):
    """How the skin is made, the script's hand or a modeller's. loose: share of the faces in pieces other than the body's own. ringed: share of edge length that lies in one plane right
    across the body (whole rings). six, hubs: share of points where exactly six, and where eight or more faces meet. shank: corners of the lower leg's cut, and how much of its box it fills."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    V = m.scaled(scale) * [1, -1, 1]; F = m.F[m.solid()]; at = {}; w = np.array([at.setdefault(tuple(v), len(at)) for v in V.round(2).tolist()]); G = w[F]; P = np.zeros((len(at), 3)); P[w] = V; u = np.unique(G); H = np.ptp(P[u], axis=0); k = 1 if H[1] > 1.1 * H[2] else 2
    lab = connected_components(coo_matrix((np.ones(2 * len(G)), (np.r_[G[:, 0], G[:, 1]], np.r_[G[:, 1], G[:, 2]])), shape=(len(at),) * 2))[1][G[:, 0]]; n = np.bincount(G.ravel()); n = n[n > 0]
    E = edges(G); d = np.abs(P[E[:, 0]] - P[E[:, 1]]); l = np.linalg.norm(d, axis=1); out = dict(loose=1 - np.bincount(lab).max() / len(G), ringed=l[(d[:, k] <= .6) & (d[:, 0] > 1)].sum() / max(1e-9, l.sum()), six=(n == 6).mean(), hubs=(n >= 8).mean())
    cut = []
    for y in (P[u, 1].min() + f * H[1] for f in (.12, .2)):
        nb, pt = defaultdict(list), {}
        for g in G:
            e = [(min(a, b), max(a, b)) for a, b in ((g[0], g[1]), (g[1], g[2]), (g[2], g[0])) if (P[a, 1] < y) != (P[b, 1] < y)]
            if len(e) == 2:
                for a, b in e: t = (y - P[a, 1]) / (P[b, 1] - P[a, 1]); pt[a, b] = (P[a] + (P[b] - P[a]) * t)[[0, 2]]
                nb[e[0]].append(e[1]); nb[e[1]].append(e[0])
        seen = set()
        for q in nb:
            if q in seen: continue
            L = [q]; seen.add(q)
            while (z := next((x for x in nb[L[-1]] if x not in seen), None)): L.append(z); seen.add(z)
            p = np.array([pt[x] for x in L]); p = p[np.linalg.norm(p - np.roll(p, 1, 0), axis=1) > .2]; box = np.ptp(p, axis=0) if len(p) > 2 else np.zeros(2)
            if len(p) < 3 or not .02 * H[1] < box[0] < .4 * H[1] or abs(p[:, 0].mean()) < .02 * H[1]: continue
            a, b = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p; turn = np.degrees(np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)))); cut.append(((turn > 12).sum(), abs((p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)).sum()) / 2 / max(1e-9, box.prod())))
    out = {a: round(float(b), 2) for a, b in out.items()}
    if cut: out['shank'] = [round(float(np.median([c[0] for c in cut])), 1), round(float(np.median([c[1] for c in cut])), 2)]
    return out


TALL = {3: ((220, 330), (320, 495)), 4: ((245, 320), (500, 600)), 5: ((290, 420), (530, 740)), 6: ((450, 520), (565, 865))}          # tiles: units above the ground of the middle half of 129 real bosses in their stand, longer than high and higher than long (trials/2026-12-23-heights)


def how_tall(a):
    """One line on a large one's height beside real bosses of its footprint, or None."""
    size = a.d.get('size', 1)
    if size < 3: return None
    m = a.body(); c = a.clip('idle') if 'idle' in a.d['clips'] else dict(frames=[]); V = m.V if not c['frames'] else m.posed(*c['frames'][0]).astype(float); P = V[np.unique(m.F[m.solid()])] * np.array([a.d['scale'][0], a.d['scale'][1], a.d['scale'][0]]) / 128
    up, long = float((-P[:, 1]).max()), float(np.ptp(P[:, 2])); low = long > 1.15 * up; lo, hi = TALL[min(size, 6)][not low]
    return f'stands {up:.0f} high ({up / 190:.1f} players), {long:.0f} long; half of the real bosses of {size if size < 6 else "6 and more"} tiles that are {"longer than high" if low else "higher than long"} stand {lo} to {hi}' + (' <- taller than most: he will look like a tower beside them' if up > 1.15 * hi else ' <- lower than most' if up < .85 * lo else '')


def main(folder, whole=False):
    """What a player would see, first and in one line each (osrskit/health.py); then the faults of the build; every number only with --all. -> 1 when there is something anybody would see, or a fault"""
    import contextlib, io
    from . import health
    worst = health.seen_first(folder) if Asset(folder).d['kind'] != 'object' else 0; b = io.StringIO()
    with contextlib.redirect_stdout(b) if not whole else contextlib.nullcontext(): rc = numbers(folder)
    if not whole:
        L = [l for l in b.getvalue().splitlines() if l.startswith('BAD')]; print(); print('THE BUILD' if L else 'The build: no fault found.'); [print(' ', l[4:]) for l in L]
        from . import pace
        L = pace.said(Asset(folder)); print(); print('HOW HE MOVES, AND HIS PAINT, beside the game\'s own by measure (osrskit/pace.py: signs, not faults):' if L else 'Movement and paint: inside what nine in ten of the game\'s own show.'); [print(' ', l) for l in L]
        print(); print(len([l for l in b.getvalue().splitlines() if l.strip()]), 'more lines (every clip against the peers, feet, folds, the strike, the joins): --all')
    return int(bool(rc or worst))


FACETED = ("every face is marked flat (render_types 1): the client then lights each facet by itself, and the body stands apart from the game's (one that was near the real one in form was found 8 of 8 so, 4 of 8 "
           'with the mark off). render_types None, and the mark only where an edge must be hard')


def faceted(m): k = m.solid(); return bool(k.any() and m.flat()[k].all())


def numbers(folder):
    a = Asset(folder); m = a.body(); g = game(); bad = []; f = m.facts(a.d['scale'] if a.d['kind'] != 'object' else [128] * 3); N = joint_names(a); called = lambda l: N.get(int(l), f'label {l}')
    print(a.name, {k: f[k] for k in ('tris', 'verts', 'shells', 'shells_1pct', 'open_edges', 'bad_edges')}, 'inward folds', inward(m), 'crossing faces at rest', crossings(m)[0])
    if a.d['kind'] == 'creature' and how_tall(a): print(how_tall(a))
    for n, at, d, l in floating(m)[:6]: bad.append(f'a piece of {n} faces ({called(l)}) hangs in the air near (x, up, back) {at}, {d} units from anything else: join it, unless it is meant to float')
    if a.d['kind'] != 'object':
        h = hand(m, a.d['scale']); say = dict(loose='stuck on: grow it out of the skin (hole, spike)', ringed='whole rings: knit', six='a lattice: knit', hubs='')
        print('how it is made (new real creatures, tenth to ninetieth):', '; '.join(f'{k} {h[k]:.2f} ({v[0]:.2f} to {v[2]:.2f})' + (f' <- {say[k]}' if say[k] and h[k] > v[2] else '') for k, v in HAND.items()) + (f'; lower leg {h["shank"][0]:g} corners, fills {h["shank"][1]:.2f} of its box (slim beasts 4 to 6 corners; a diamond fills .50)' if 'shank' in h else ''))
    if a.d['kind'] == 'creature':
        from . import legread, legs
        try: R = legread.sums(m)
        except Exception: R = []                                                     # no legs, or none that can be read
        if R: print('legs, each from the front (`osrs.py legs`): ' + '; '.join(f'{c:g} corners, two longest sides {f:.2f} of the round' for c, f, r, _ in R) + f'; real {legs.REAL["corners"][0]:g} to {legs.REAL["corners"][2]:g} and {legs.REAL["flat"][0]} to {legs.REAL["flat"][2]}' + (' <- a pipe: s.leg' if any(c > legs.REAL['corners'][2] and f < .3 for c, f, _, _ in R) else ''))
    if a.d['kind'] != 'object':
        v = m.step(); print(f'paint: from face to face inside one paint the lightness jumps {v:.1f} steps; new real ones of two and three tiles 0.4 to 2.0, the middle one 1.1' + ('. Over that: try `m = s.finish(..).even()` and look at both; no pass mark either way' if v > 2.1 else ''))
    for l, (k, of) in inside_out(m).items(): bad.append(f'{called(l)}: {k} of {of} faces show their INSIDE (dark, hollow): a limb twisted where it leaves its hole, or a ring that stands edge-on to the way the limb runs. First ring straight out of the hole, then turn')
    for q, c, at in crossings(m, spots=True)[1][:6]: print(f'   {c} crossings between {called(q[0])} and {called(q[1])} near (x, up, back) {at}, both sides together')
    if a.d.get('skeleton_of'):
        from .skeleton import seat
        bad += seat(a)
    if f['open_edges'] and a.d['kind'] == 'object' or f['open_edges'] > 1.2 * max([g.body(p).facts()['open_edges'] for p in a.d['peers']] or [0]) + 24: bad.append(f'{f["open_edges"]} open edges: holes, unless they are meant sheets or pieces rooted in the skin')
    if faceted(m): bad.append(FACETED) if a.d['kind'] == 'creature' else print('LOOK', FACETED)
    if a.d['kind'] == 'object':
        [print('BAD', b) for b in bad]; return int(bool(bad))
    if 'idle' in a.d['clips'] and not a.clip('idle')['weighted']:
        for l, (k, far) in ghosts(m, a.clip('idle')).items(): bad.append(f'{called(l)}: {k} hidden faces (nearly clear) stand in the open in the idle, up to {far} units from the body: judges saw such a speck on sand. In every clip that does not use it also shrink it to a point inside the body (scale .02 and a put)')
    from .tells import report
    [print(x) for x in report(m, [(g.npc(p)['name'], g.body(p)) for p in a.d['peers']])]
    sc = a.d['scale']; real = {}; (rest0, _), pairs0 = crossings(m, apart=True, spots=True); pairs0 = {q: c for q, c, _ in pairs0}
    for p in a.d['peers']:
        d = g.npc(p); b = g.body(p); c = copied(m, sc, b, d['scale'])
        if c > .35 and any(not isinstance(x, int) for x in a.d['models']) and not any(isinstance(x, int) for x in a.d['models']): bad.append(f'{c:.0%} of {p} {d["name"]}\'s vertices are also ours: this is a copy')
        for slot, name in ((0, 'idle'), (3, 'walk')):
            r = real_numbers(p, slot)
            if r: real.setdefault(name, []).append((p, r))
    twin = {}
    for n in a.d['clips']:
        k = a.clip(n)
        if k['weighted']: print(n, 'is a weighted clip: check it by eye in the film'); continue
        r = motion(m, k, sc, 4 if n == 'walk' else None, a.d.get('feet')); [w.update(labels=[called(l) for l in w['labels']]) for w in r['worst']]; where = ''
        if 'folded_at' in r: at = r['folded_at']; r['folded_at'] = where = f'key {at["key"]}: ' + ', '.join(f'{"/".join(dict.fromkeys(map(called, q)))} {c}' for q, c in at['labels'])
        print(f'\n{n}: {sum(k["lengths"])} cycles, {len(k["lengths"])} keys', r)
        if any(b and b['types'][g] == 5 and any(v) for f, b in k['frames'] if b for g, v in f['groups'].items()) and not any(m.d['face_skins'] or []): bad.append(f'{n}: this clip fades faces by their face labels and the model has none: it will not fade. See skeleton.face_labels')
        ref = real.get(n) or real.get('walk') or []; own = isinstance(a.d['clips'][n], int); s_of = a.d.get('skeleton_of')
        if own and s_of and s_of not in twin: twin[s_of] = g.body(s_of)
        if own and s_of: ref = [(f'{s_of} with this very clip', dict(motion(twin[s_of], k, g.npc(s_of)['scale'], 4 if n == 'walk' else None), cross=crossings(twin[s_of], k)[0]))] + ref
        for p, q in ref: print(f'   real {p}: over_2x {q["over_2x"]} widest {q["widest"]} folded {q["folded_over"]} lowest {q["lowest"]}' + (f' slip {q["slip"]["planted_speed_by_foot"]}' if 'slip' in q else ''))
        hard = n not in ('idle', 'idle2', 'walk', 'walk2', 'run', 'death', 'block', 'defend', 'hit', 'hurt')
        if ref:
            if r['widest'] > max(max(q['widest'] for _, q in ref) * 1.3 + .02, hard * ROUGH['widest']): bad.append(f'{n}: skin opens {r["widest"]:.0%} of the body length between {r["worst"][0]["labels"] if r["worst"] else ""}, the peers at most {max(q["widest"] for _, q in ref):.0%}')
            if r['folded_over'] > max(max(q['folded_over'] for _, q in ref) + 4, hard * ROUGH['fold']): bad.append(f'{n}: {r["folded_over"]} faces fold over at a joint, large enough to be seen (worst at {where}), the peers at most {max(q["folded_over"] for _, q in ref)}' + ('. Mend it at the knee, not by lifting the feet less: walks calmed for this line were picked out at once' if n == 'walk' else ''))
        lo, hi = min([q['lowest'][0] for _, q in ref] or [0]), max([q['lowest'][1] for _, q in ref] or [0])
        if n in ('idle', 'walk') and (r['lowest'][1] > max(6, hi + 4) or r['lowest'][0] < min(-8, lo - 4)): bad.append(f'{n}: the lowest point runs from {r["lowest"][0]} to {r["lowest"][1]} above the floor')
        x, spot = crossings(m, k, spots=True); x0 = rest0; print('   crossing faces', x[0], 'at key', x[1], '; most:', ', '.join(f'{called(q[0])} and {called(q[1])} {c}' for q, c, _ in spot[:4]))
        if n.startswith(('attack', 'special')) or 'slam' in n or 'hit' in n:
            h = strike(m, k); w = carried(m, k, a.d.get('feet')); q = CARRIED[w['kind']]; print(f'   strike: the furthest point moves {h["one_key"]} body heights in one key, at cycle {h["at_cycle"]} ({h["wind_up"]:.0%} of the clip); at most {h["before"]} a key before it. Real ones measured: 0.23 to 1.06')
            if h['one_key'] < .2 and not ('warn' in ' '.join(a.d['clips']) and n != 'attack'): bad.append(f'{n}: a weak strike, {h["one_key"]} body heights in its fastest key (real ones 0.23 to 1.06): fewer keys at the hit, further')
            y = lands(m, k, a.d['scale']); y and print(f'   it lands {y[0]} to {y[1]} units over the floor (a player is 190 tall), {y[2] / 128:.1f} tiles in front of its middle; its own edge is at {a.d["size"] / 2:g}, the player stands on the tile beyond')
            print(f'   weight: half of the body gets {w["body"]} body heights from its stand, {w["pace"]}% a cycle; the foot that moves most {w["feet"]}. Half of the real ones with {w["kind"]} legs: {q["body"][0]} to {q["body"][1]}, {q["pace"][0]} to {q["pace"][1]}%, {q["feet"][0]} to {q["feet"][1]}')
            if w['body'] < q['body'][2] and not ('warn' in ' '.join(a.d['clips']) and n != 'attack'): bad.append(f'{n}: only head and limbs strike, the body stays behind ({w["body"]}; nine in ten real ones with {w["kind"]} legs over {q["body"][2]}): see rig.strike')
            if n.startswith('attack'):                                             # a telegraph, or a blow of which the telegraph is another clip, shows only half of it: look at both together with lineup --attack --clip a,b
                from .moments import shown
                e = shown(m, k); print(f'   as eight moments show it: the pose changes by {e["step"]} of the spread of the body from one to the next, {e["alike"]} of the seven steps show nothing; {e["bend"]} of it is the body changing SHAPE, not turning as a block. Nine in ten of 41 real ones: over {SHOWN["step"]}, at most 1, over {SHOWN["bend"]}; half of them {SHOWN["half"]}')
                if e['bend'] < .16: bad.append(f'{n}: it moves as ONE BLOCK (shape changes {e["bend"]}, nine in ten real ones over {SHOWN["bend"]}); ours like that were picked 58 times of 100, others 33. Bend it between hips, chest and head (flex=1.5), let what hangs on come late (drag), or take a way that bends more: maul, swing, slam')
                if e['step'] < .22 or e['alike'] > 2: bad.append(f'{n}: too little is SEEN of it (pose changes {e["step"]} a moment, nine in ten real ones over {SHOWN["step"]}; {e["alike"]} of 7 steps show nothing): it pops up once and stands still. Spread it: a crouch before, the top in two of the eight moments, a way back that runs past the stance; or shorten the clip')
        if n == 'walk':
            z = footfall(m, k, a.d.get('feet'))
            if z is not None: print(f'   footfalls: each fore foot leaves the floor {z} of a stride after the hind foot of its side; 19 of 21 real ones 0.22 to 0.64, the middle one 0.42'); .15 < z < .7 or bad.append(f'walk: each fore foot leaves the floor {z} of a stride after the hind foot of its side, real ones 0.22 to 0.64: leave the phases None in gait')
        if n == 'walk' and not r.get('slip', {}).get('planted_speed_by_foot'): print('   NO FEET FOUND, so their slip is not measured: name them in asset.json, "feet": [[x, up, back], ...]')
        if n.startswith('death'): print(f'   ends at {rests(m, k):.0%} of standing height (its highest point, a thing on its back included); the peers:', ', '.join(f'{q} {v:.0%}' for q, v in real_deaths(a.d['peers'])) or 'no death found')
        s = sunk(m, k, called, sc[1]); print('   under the floor:', ', '.join(f'{p} {y} at key {i}' for p, y, i in s[:6])) if s else None
        rc = max([q['cross'] for _, q in ref] or [0]); print('   real worst', rc if ref else 'not known: the peers have weighted clips')
        rc = rc if ref else 80
        more = sorted(((c - pairs0.get(q, 0), q) for q, c, _ in spot), key=lambda t: -t[0])[:3]
        if hard: rc = max(rc, ROUGH['cross'])
        if x[0] - x0 > max(12, rc * 1.3, .35 * x0) or more and more[0][0] > max(24, rc): bad.append(f'{n}: parts pass through each other at key {x[1]}, {x[0]} faces ({x0} at rest, the peers {f"at most {rc}" if ref else "not measured"}); most of the new ones: ' + ', '.join(f'{called(q[0])} and {called(q[1])} +{c}' for c, q in more if c > 0))
    if 'idle' in a.d['clips'] and not a.clip('idle')['weighted']:
        I = poses(m, a.clip('idle')); u = np.unique(m.F[m.solid()]); far = lambda p, q: float(np.linalg.norm(p[u] - q[u], axis=1).max()); own = max(far(p, q) for p, q in zip(I, I[1:] + I[:1]))
        print(f'\njoins (the client cuts from one pose to the next, it never blends): idle moves at most {own:.0f} units between its own keys')
        for n in a.d['clips']:
            k = a.clip(n)
            if n == 'idle' or k['weighted']: continue
            P = poses(m, k); d = sorted(far(p, P[0]) for p in I); back = far(P[-1], I[0]); print(f'   idle to {n}: {d[0]:.0f} to {d[-1]:.0f} units; {n} back to the first idle pose: {back:.0f}')
            if n.startswith('attack') and d[0] > max(45, 2.5 * own) and not isinstance(a.d['clips'][n], int): bad.append(f'{n}: its first pose is {d[0]:.0f} units from every idle pose: it will snap')
    print(); [print('BAD', b) for b in bad] or print('no fault found; this is not a judgement of how it looks')
    return int(bool(bad))
