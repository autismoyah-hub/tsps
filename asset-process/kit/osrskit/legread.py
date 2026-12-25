"""Reads how a leg is made off any model: finds the feet of one side, walks up each leg along the surface and cuts it square to its own line at twelve places. `osrs.py legs FOLDER|NPC,NPC`.
Against 48 plain animals of one and two tiles (osrskit/legs.py REAL). Author space: x right, y up, z back (head at -z)."""
import heapq
from collections import defaultdict, Counter
import numpy as np
ST = [.03, .08, .15, .24, .33, .42, .51, .60, .69, .78, .87, .96]          # shares of the free leg (sole to belly; for legs that stand out sideways the whole of it), from the sole up

def mesh(m):
    f = m.solid(); V = m.V.astype(float) * [1, -1, 1]; F = m.F[f]; C = np.array([int(c) for c in m.C[f]]); L = np.array(m.L if m.L is not None else [0] * len(V))
    W, idx, inv = np.unique(np.round(V), axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); F = inv[F]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F, C = F[ok], C[ok]
    al = np.array(m.d.get('alpha') or [0] * len(m.F))[f][ok]; keep = ~((al > 60) & (al < 250)); return W, F[keep], C[keep], L[idx]

def comps(n, F):
    p = list(range(n))
    def find(i):
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    for a, b, c in F: p[find(a)] = find(b); p[find(b)] = find(c)
    return np.array([find(i) for i in range(n)])

def graph(V, F, G, H):
    A = defaultdict(dict)
    for f in F:
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): d = float(np.linalg.norm(V[a] - V[b])); A[a][b] = d; A[b][a] = d
    used = np.unique(F); u = G[used]                                              # loose pieces that touch are joined, or a leg of three pieces ends at the first
    for g in set(u):
        I = used[u == g]; J = used[u != g]
        if not len(J) or len(I) < 3: continue
        D = np.linalg.norm(V[I][:, None] - V[J][None], axis=2); near = np.argwhere(D < .035 * H)
        for a, b in near: d = float(D[a, b]) + 1; A[I[a]][J[b]] = min(d, A[I[a]].get(J[b], 1e9)); A[J[b]][I[a]] = A[I[a]][J[b]]
    return A

def dijkstra(A, S, stop=1e9):
    D = {}; h = [(0., s) for s in S]
    while h:
        d, i = heapq.heappop(h)
        if i in D or d > stop: continue
        D[i] = d
        for j, w in A[i].items():
            if j not in D: heapq.heappush(h, (d + w, j))
    return D

def level(V, F, D, d):
    """Loops of the surface at walking distance d: [(centre, perimeter, points)]"""
    seg = []
    for f in F:
        t = [D.get(i) for i in f]
        if None in t: continue
        q = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            x, y = t[a], t[b]
            if (x - d) * (y - d) < 0: q.append((tuple(sorted((f[a], f[b]))), V[f[a]] + (V[f[b]] - V[f[a]]) * (d - x) / (y - x)))
        if len(q) == 2: seg.append(q)
    return chain(seg)

def chain(seg):
    nb = defaultdict(list); P = {}
    for (a, p), (b, q) in seg: nb[a].append(b); nb[b].append(a); P[a] = p; P[b] = q
    out = []; seen = set()
    for s in P:
        if s in seen: continue
        path = [s]; seen.add(s)
        for turn in range(2):
            while True:
                n = [x for x in nb[path[-1]] if x not in seen]
                if not n: break
                path.append(n[0]); seen.add(n[0])
            path = path[::-1]
        X = np.array([P[k] for k in path]); c = np.roll(X, -1, 0) - X; out.append((X.mean(0), float(np.linalg.norm(c, axis=1).sum()), X))
    return out

def plane(V, F, o, n):
    s = (V - o) @ n; seg = []
    for f in F:
        t = s[f]; q = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if t[a] * t[b] < 0: q.append((tuple(sorted((f[a], f[b]))), V[f[a]] + (V[f[b]] - V[f[a]]) * t[a] / (t[a] - t[b])))
        if len(q) == 2: seg.append(q)
    return chain(seg)

def shape(X, o, n):
    """A cut's half measures: width (front view), depth (side view), area share of its box, corners (turns over 14 degrees), biggest turn, share of the round taken by its two longest sides"""
    a = np.array([1., 0, 0]) - n * n[0]
    if np.linalg.norm(a) < .5: a = np.array([0, 0, 1.]) - n * n[2]
    a /= np.linalg.norm(a); b = np.cross(n, a); P = np.c_[(X - o) @ a, (X - o) @ b]; w, d = np.ptp(P, axis=0); q = np.roll(P, -1, 0); area = abs((P[:, 0] * q[:, 1] - P[:, 1] * q[:, 0]).sum()) / 2
    if w < 1e-6 or d < 1e-6: return None
    keep = [p for i, p in enumerate(P) if np.linalg.norm(p - P[i - 1]) > .02 * (w + d)]; K = np.array(keep)
    if len(K) < 3: return None
    e = np.roll(K, -1, 0) - K; t = np.degrees(np.arctan2(e[:, 1], e[:, 0])); turn = np.abs((np.roll(t, -1) - t + 180) % 360 - 180); l = np.linalg.norm(e, axis=1); two = np.sort(l)[-2:].sum() / l.sum()
    return dict(w=float(w), d=float(d), fill=float(area / (w * d)), corners=int((turn > 14).sum()), sharp=float(turn.max()), two=float(two), n=len(K))

def feet(V, F, G, want):
    """Clusters of low vertices on the right side (x > 0)."""
    used = np.unique(F); lo, hi = V[used].min(0), V[used].max(0); H = hi[1] - lo[1]; Lz = hi[2] - lo[2]; best = None
    for band, gap in [(b, .07) for b in (.04, .07, .1, .14, .19, .25)] + [(b, .035) for b in (.03, .06, .1, .16)]:
        I = [i for i in used if V[i, 1] < lo[1] + band * H and V[i, 0] > .02 * (hi[0] - lo[0])]; r = []; left = set(I)
        while left:
            s = left.pop(); g = [s]; todo = [s]
            while todo:
                i = todo.pop(); near = [j for j in left if np.linalg.norm((V[i] - V[j])[[0, 2]]) < gap * max(Lz, H)]
                for j in near: left.discard(j); g.append(j); todo.append(j)
            r.append(g)
        r = [g for g in r if len(g) >= 1]
        if len(r) >= want and (best is None or abs(len(r) - want) < abs(len(best) - want)): best = r
        if best and len(best) == want: break
    if not best: return [], H, lo, hi
    best.sort(key=lambda g: V[g][:, 2].mean()); 
    if len(best) > want:                                                          # keep the lowest ones that stand widest apart
        best = sorted(sorted(best, key=lambda g: V[g][:, 1].min() - .1 * len(g))[:want], key=lambda g: V[g][:, 2].mean())
    return best, H, lo, hi

def tips(V, F, A, want, lo, hi):
    """The far ends of the surface from the middle of the trunk that lie low, on the right side: hoof, toe, claw."""
    used = np.unique(F); S = hi - lo; mid = np.array([0, lo[1] + .62 * S[1], lo[2] + .55 * S[2]]); s = min(used, key=lambda i: np.linalg.norm(V[i] - mid)); D = dijkstra(A, [s]); R = .2 * max(S[1], S[2]); out = []
    for lim in (.12, .2, .32, .45):
        C = sorted((i for i in used if i in D and V[i, 0] > .02 * S[0] and V[i, 1] < lo[1] + lim * S[1]), key=lambda i: -D[i]); out = []
        for i in C:
            if all(np.linalg.norm(V[i] - V[j]) > R * .55 for j in out) and all(D[i] >= D[j] - 1e-6 for j in dijkstra(A, [i], R * .8) if j in D): out.append(i)
        if len(out) >= want: break
    out = sorted(out, key=lambda i: V[i, 1])[:want]; return [[i] for i in sorted(out, key=lambda i: V[i, 2])]

def legs(m, want=2):
    """Both ways of finding feet; the legs that hold up, one for each place."""
    V, F, C, L = mesh(m); Z = np.ptp(V[np.unique(F)][:, 2]); R = []
    for way in (0, 1, 2): R += _legs(m, want, way)
    ok = [r for r in R if r['faces'] >= 14 and sum(c is None for c in r['cuts']) <= 1 and r['T_H'] > .1]; ok.sort(key=lambda r: -r['length'] - .15 * r['faces']); out = []
    for r in ok:
        if all(np.hypot(r['foot'][0] - q['foot'][0], r['foot'][2] - q['foot'][2]) > .11 * Z and np.linalg.norm(np.array(r['root']) - q['root']) > .04 * Z for q in out): out.append(r)
    return sorted(out[:want], key=lambda r: r['root'][2])

def _legs(m, want, way):
    V, F, C, L = mesh(m); G = comps(len(V), F); used = np.unique(F); lo, hi = V[used].min(0), V[used].max(0); H = hi[1] - lo[1]; A = graph(V, F, G, H); fs = tips(V, F, A, want + way, lo, hi) if way < 2 else feet(V, F, G, want)[0]; out = []; cen = V[F].mean(1)
    area = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; big = Counter()
    for f, a in zip(F, area): big[G[f[0]]] += a
    trunk = big.most_common(1)[0][0]
    for g in fs:
        D = dijkstra(A, [min(g, key=lambda i: V[i, 1])], 2.2 * max(H, hi[0] - lo[0])); step = .012 * max(H, hi[0] - lo[0]) + .5; line = []; c = V[g].mean(0); per = []; d = step; W = hi[0] - lo[0]
        while d < 2 * max(H, W):                                                  # up along the surface until the cut goes over to the other side: that is the trunk
            Q = [q for q in level(V, F, D, d) if q[1] > 1.]
            if not Q: break
            q = min(Q, key=lambda q: np.linalg.norm(q[0] - c) + (0 if q[1] > .3 * (np.median(per[-6:]) if per else 0) else 1e3))
            line.append(q[0]); per.append(q[1]); c = q[0]; d += step
            if q[2][:, 0].min() < -.02 * W and len(per) > 3: line.pop(); per.pop(); break
        N = len(per); e = N
        for i in range(max(4, int(.3 * N)), N):                                   # and back to where it leaves the trunk: the first great jump above the foot
            if per[i] > 2.0 * np.median(per[max(0, i - 9):i]): e = i; break
        line = line[:e]; per = per[:e]; d = step * (e + 1)
        if len(line) < 6: continue
        P = np.array(line); P = np.array([P[max(0, i - 1):i + 2].mean(0) for i in range(len(P))]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; whole = s[-1]
        body = [j for j in np.unique(F) if abs(V[j, 0]) < .05 * (hi[0] - lo[0]) and abs(V[j, 2] - P[-1][2]) < .12 * max(hi[2] - lo[2], 1)]; by = [float(V[body, 1].min()), float(V[body, 1].max())] if body else None
        over = [i for i in range(len(P)) if by and P[i][1] >= by[0]]; upright = abs(P[-1][0] - P[0][0]) < .55 * (P[-1][1] - P[0][1]); T = float(s[over[0]]) if upright and over and s[over[0]] > .3 * whole and by[0] > lo[1] + .1 * H else whole
        if T < .06 * H: continue
        at = lambda u: np.array([np.interp(u * T, s, P[:, k]) for k in range(3)]); dist = np.array([min((D.get(i, 1e9) for i in f)) for f in F]); mine = dist < d + step; R = []
        for u in ST:
            o = at(u); n = at(min(1, u + .06)) - at(max(0, u - .06)); n /= np.linalg.norm(n); near = mine & (np.linalg.norm(cen - o, axis=1) < .5 * T); Q = [q for q in plane(V, F[near], o, n) if q[1] > .5]
            if not Q: R.append(None); continue
            q = min(Q, key=lambda q: np.linalg.norm(q[0] - o) - .15 * q[1]); r = shape(q[2], o, n)
            if r: r['w'] /= T; r['d'] /= T
            R.append(r)
        e_ = max(3, int(np.searchsorted(s, T)) + 1); P_ = P; P = P[:e_]; chord = P[-1] - P[0]; k = chord / np.linalg.norm(chord); off = (P - P[0]) - np.outer((P - P[0]) @ k, k); bi = int(np.argmax(np.linalg.norm(off, axis=1))); bend = off[bi] / T
        fc = [i for i in range(len(F)) if mine[i] and np.mean([D.get(j, 1e9) for j in F[i]]) <= T * d / max(whole, 1e-9)]; u = np.array([np.mean([D[j] for j in F[i]]) for i in fc]) / max(T * d / max(whole, 1e-9), 1e-9); sh = Counter()
        for i in fc: sh[C[i]] += area[i]
        tot = sum(sh.values()) or 1; tones = [(int(c), round(a / tot, 2)) for c, a in sh.most_common() if a / tot > .04]; band = []
        for a in np.arange(0, 1, .1):
            k_ = Counter(); [k_.update({C[i]: area[i]}) for i, x in zip(fc, u) if a <= x < a + .1]; band.append(int(k_.most_common(1)[0][0]) if k_ else None)
        used = np.unique(F[fc]) if fc else []; key = {tuple(v) for v in np.round(V).astype(int).tolist()}; mir = np.mean([any((-x + e, y + k2, z + l) in key for e in (-1, 0, 1) for k2 in (-1, 0, 1) for l in (-1, 0, 1)) for x, y, z in np.round(V[used]).astype(int).tolist()]) if len(used) else 0
        lv = np.sort([D[j] for j in used]) if len(used) else np.zeros(1); far = [int((abs(lv - x) < .02 * T).sum()) for x in lv]
        out.append(dict(upright=bool(upright), whole=round(float(whole), 1), ringed=round(float(np.mean([x >= 4 for x in far])), 2), foot=[round(float(x), 1) for x in P[0]], root=[round(float(x), 1) for x in P_[-1]], length=round(float(T), 1), T_H=round(float(T / H), 2), cuts=R, bend=[round(float(x), 3) for x in bend], bend_at=round(float(s[bi] / T), 2), faces=len(fc), verts=len(used), body=by, root_up=round(float((P_[-1][1] - by[0]) / max(1, by[1] - by[0])), 2) if by else None,
            welded=bool(G[g[0]] == trunk), mirror=round(float(mir), 2), tones=tones, band=band, line=P.round(1).tolist(), H=float(H)))
    return out

def sums(m, want=2):
    """-> [(corners, share of the round in the two longest sides, share of points in rings, legs' record)] middle values between foot and belly, one row a leg, from the front."""
    out = []
    for l in legs(m, want):
        c = [x for x in l['cuts'][3:11] if x]
        if len(c) > 3: out.append((float(np.median([x['corners'] for x in c])), float(np.median([x['two'] for x in c])), l['ringed'], l))
    return out

HEAD = dict(faces=(.15, .25, .30), finer=(2.4, 3.9, 5.2), tones=(4, 9, 14))          # tenth, middle, ninetieth of 21 plain four-legged animals

def head(m, L):
    """What a plain four-legged animal spends on its head: share of the faces, how many times finer its net is than the trunk's, tones. L: from `legs`. The head: all that lies before the middle of the neck."""
    V, F, C, _ = mesh(m); c = V[F].mean(1); b = [l['body'][0] for l in L if l['body']]; z0 = L[0]['root'][2]; front = V[np.unique(F)][:, 2].min(); belly = float(np.median(b)) if b else V[:, 1].min()
    a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; h = (c[:, 2] < front + .45 * (z0 - front)) & (c[:, 1] > belly); t = ~h & (c[:, 1] > belly)
    return dict(faces=round(float(h.mean()), 2), finer=round(float(h.sum() / max(1e-9, a[h].sum()) / (t.sum() / max(1e-9, a[t].sum()))), 1), tones=len(set(C[h].tolist()))) if h.any() and t.any() else None

def main(what, want=2):
    from pathlib import Path
    from .asset import Asset, game
    from .legs import REAL
    print(f'real: corners {REAL["corners"]}, two longest sides {REAL["flat"]} of the round, points in rings {REAL["ringed"]} (tenth, middle, ninetieth)')
    print(f'plain real heads: share of the faces {HEAD["faces"]}, net finer than that of the trunk {HEAD["finer"]} times, tones {HEAD["tones"]}')
    for x in what.split(','):
        a = Asset(x) if Path(x).exists() else None; m = a.body() if a else game().body(int(x)); R = sums(m, want); print(('OURS ' + a.name) if a else f'{x} {game().npc(int(x))["name"]}', '' if R else 'no leg found: feet off the ground, or --want 3 for six legs')
        for i, (c, f, r, l) in enumerate(R): print(f'   leg {i + 1} from the front: {c:g} corners, two longest sides {f:.2f}, rings {r:.2f}, {l["faces"]} faces' + ('   <- a pipe: s.leg (craft/creature.md, Legs: name the kind)' if c > REAL['corners'][2] and f < .3 else ''))
        if want == 2 and len(R) == 2:
            h = head(m, [r[3] for r in R])
            if h: print(f'   head: {h["faces"]:.0%} of the faces, net {h["finer"]} times finer than the trunk, {h["tones"]} tones' + ('   <- real ones spend more here (craft/creature.md, A plain animal)' if h['faces'] < HEAD['faces'][0] or h['tones'] < 6 else ''))
