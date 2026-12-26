"""What a player would SEE of a fault: the body looked at from the play camera (45 degrees down, from eight sides), by points strewn over its skin, no picture drawn.

  lost     share of the body's picture that lies under the floor (the client does not show it there): a head in the ground, legs gone to the knee
  inside   share of the picture where one looks at the back of a face: a hole, a twisted limb, a coat torn open
  drawn    share of the picture that is skin pulled out far beyond itself (a face three times as long as at rest, and a tenth of the body): a web, a spike
  through  share of the picture where one part comes out of another that did not at rest

Every number is the worst key of a clip from the worst of eight sides, and how many cycles of the clip it is at least half as bad. The same is measured on the game's own creatures: REAL holds what nine in ten of them stay under."""
import numpy as np

YAWS, PITCH, FLOOR = 8, 256, 9.          # looks round it; the play camera's pitch (2048 a circle); units under the floor before it counts


class Skin:
    """The points of a body, strewn over its faces by area, always the same ones."""
    def __init__(s, m, scale=(128, 128), n=26000):
        s.m, s.k = m, np.array([scale[0], -scale[1], scale[0]]) / 128.; d = m.solid(); s.F = m.F[d]; s.at = np.flatnonzero(d) if d.dtype == bool else d; V = m.V * s.k; T = V[s.F]; a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
        s.H = max(1., float(np.ptp(V[np.unique(s.F), 1]))); s.size = float(np.ptp(V[np.unique(s.F)], axis=0).max()); c = np.maximum(1, np.minimum(4000, np.round(a / max(a.sum(), 1e-9) * n))).astype(int); s.f = np.repeat(np.arange(len(s.F)), c); R = np.random.default_rng(5); u, v = R.random((2, len(s.f))); g = u + v > 1; u[g], v[g] = 1 - u[g], 1 - v[g]
        s.B = np.stack((1 - u - v, u, v), 1); s.lab = np.array([np.bincount(x).argmax() for x in m.L[s.F]]); s.long0 = np.linalg.norm(T - np.roll(T, 1, 1), axis=2); s.cell = s.H / 34 if s.H > .35 * s.size else s.size / 60; s.views = [s._axes(i * 2048 / YAWS, PITCH) for i in range(YAWS)]; s.sign = -1.          # the game's own winding

    @staticmethod
    def _axes(yaw, pitch):
        a, p = yaw * np.pi / 1024, pitch * np.pi / 1024; h = np.array((np.sin(a), 0, np.cos(a))); right = np.array((np.cos(a), 0, -np.sin(a))); f = h * np.cos(p) - np.array((0, np.sin(p), 0)); return right, np.cross(f, right), f

    def points(s, V): return np.einsum('kj,kjx->kx', s.B, V[s.F[s.f]])

    def front(s, P, V, view, keep=None):
        """(the points one sees from there, + where one sees the face's outside)"""
        r, u, f = view; T = V[s.F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); out = -(n @ f) * s.sign / np.maximum(1e-9, np.linalg.norm(n, axis=1)); I = np.arange(len(P)) if keep is None else np.flatnonzero(keep)
        x, y = np.floor(P[I] @ r / s.cell).astype(int), np.floor(P[I] @ u / s.cell).astype(int); d = P[I] @ f; c = (x - x.min()) * (np.ptp(y) + 1) + y - y.min(); near = np.full(c.max() + 1, np.inf); np.minimum.at(near, c, d)
        o = out[s.f[I]]; ok = o > 0; W = int(np.ptp(y)) + 1; full = np.zeros(len(near), bool); full[c] = True
        order = np.lexsort((d - np.where(ok, .6 * s.cell, 0), c)); q = c[order]; first = np.r_[True, q[1:] != q[:-1]]; J = I[order][first]; C = q[first]; back = np.zeros(len(near) + 2 * W + 2, bool); back[C + W] = out[s.f[J]] < -.3          # a sheet with two sides shows the side that looks here
        occ = np.zeros(len(back), bool); occ[c + W] = True; z = C + W; rim = ~(occ[z - 1] & occ[z + 1] & occ[z - W] & occ[np.minimum(z + W, len(occ) - 1)]); lone = back[z - 1].astype(int) + back[z + 1] + back[z - W] + back[np.minimum(z + W, len(back) - 1)] < 2
        see = out[s.f[J]]; return J, np.where((see < 0) & (rim | lone | (see > -.3)), 1e-9, see)                                                                      # on the outline, at a grazing angle and in a single cell it is only the far side peeping round the edge

    def alpha(s, frame, base):
        """faces that a clip has made clear in this key: they are not there"""
        gone = np.zeros(len(s.F), bool)
        if base is None or not any(s.m.d.get('face_skins') or []): return gone
        fs = np.array(s.m.d['face_skins'])[s.at]
        for g, v in frame['groups'].items():
            if base['types'][g] == 5 and v and v[0] * 8 > 150: gone |= np.isin(fs, base['labels'][g])
        return gone

    def look(s, clip=None, most=26):
        """{lost, inside, drawn: dict(share, key, at, cycles, parts [(label, share of it)], side)} and how deep the lowest point goes, of one clip (none: as it was built)"""
        clip = clip or dict(frames=[None], lengths=[1])
        n = len(clip['frames']); K = sorted({round(i * (n - 1) / max(1, min(n, most) - 1)) for i in range(min(n, most))}); st = np.cumsum([0] + list(clip['lengths'])); val = {k: [] for k in ('lost', 'inside', 'drawn')}; who = {k: [] for k in val}; deep = []
        for k in K:
            fr, b = clip['frames'][k] or (None, None); V = (s.m.V if fr is None else s.m.posed(fr, b)) * s.k; P = s.points(V); gone = s.alpha(fr, b); keep = ~gone[s.f] if gone.any() else None; T = V[s.F]; long = np.linalg.norm(T - np.roll(T, 1, 1), axis=2); far = ((long > 3 * np.maximum(s.long0, 1)) & (long - s.long0 > .1 * s.size)).any(1); best = {x: (0., None, 0, None) for x in val}
            deep.append(float(P[:, 1].min() if keep is None else P[keep, 1].min() if keep.any() else 0))
            if keep is not None and keep.sum() < 50: [val[x].append(0.) or who[x].append((None, 0, None)) for x in val]; continue
            for i, w in enumerate(s.views):
                J, out = s.front(P, V, w, keep); N = len(J); under = P[J, 1] < -FLOOR; back = out < 0
                for x, hit in (('lost', under), ('inside', back & ~under), ('drawn', far[s.f[J]] & ~under)):
                    q = hit.sum() / max(1, N)
                    if q > best[x][0]: best[x] = (float(q), s.lab[s.f[J[hit]]], i, s.lab[s.f[J]] if x == 'lost' else None)
            for x in val: val[x].append(best[x][0]); who[x].append(best[x][1:])
        o = {}
        for x in val:
            v = np.array(val[x]); j = int(v.argmax()); bad = v >= .5 * v[j]; cyc = sum(st[min(n, (K[i + 1] if i + 1 < len(K) else n))] - st[K[i]] for i in range(len(K)) if bad[i]); L = who[x][j][0]; c = np.bincount(L) if L is not None and len(L) else np.zeros(1, int); top = np.argsort(-c)[:4]
            o[x] = dict(share=round(float(v[j]), 3), key=int(K[j]), at=int(st[K[j]]), cycles=int(cyc), parts=[(int(l), round(float(c[l] / max(1, c.sum())), 2)) for l in top if c[l]], side=int(who[x][j][1]))
            if x == 'lost' and L is not None and len(L):                                    # parts of some size that are gone altogether: a head in the ground is more than so many percent
                al = np.bincount(who[x][j][2], minlength=len(c)); o[x]['gone'] = [(int(l), round(float(c[l] / al[l]), 2)) for l in top if al[l] >= .025 * al.sum() and c[l] > .5 * al[l]]
        o['deep'] = round(min(deep)); return o

    def pieces(s):
        """which piece of skin each face belongs to (faces that share a place)"""
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        W = {}; w = np.array([W.setdefault(tuple(v), len(W)) for v in s.m.V.tolist()])[s.F]; return connected_components(coo_matrix((np.ones(2 * len(w)), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), shape=(len(W),) * 2))[1][w[:, 0]]

    def apart(s, clip, most=14, touch=4., gap=12.):
        """pieces that touch the body at rest and hang in the air beside it in a key: [(label, units away, cycle, cycles, faces)]"""
        from scipy.spatial import cKDTree
        if getattr(s, 'loose', None) is None:
            c = s.pieces(); n = np.bincount(c); P = s.points(s.m.V * s.k); s.loose = []
            for k in np.flatnonzero(n >= 4):
                if k == n.argmax(): continue
                me = c[s.f] == k
                if me.sum() < 6 or (~me).sum() < 6: continue
                d = cKDTree(P[~me]).query(P[me])[0].min()
                if d <= touch + s.cell * .4: s.loose.append((k, me, float(d), int(np.bincount(s.lab[c == k]).argmax()), int(n[k])))
            s.loose = sorted(s.loose, key=lambda x: -x[4])[:40]
        n = len(clip['frames']); K = sorted({round(i * (n - 1) / max(1, min(n, most) - 1)) for i in range(min(n, most))}); st = np.cumsum([0] + list(clip['lengths'])); far = {}
        for i, k in enumerate(K):
            fr, b = clip['frames'][k]; P = s.points(s.m.posed(fr, b) * s.k); gone = s.alpha(fr, b)[s.f]
            for q, me, d0, l, c in s.loose:
                if gone[me].all() or np.ptp(P[me], axis=0).max() < 6: continue                # faded, or shrunk to a point: put away
                rest = P[~me & ~gone]; lo, hi = P[me].min(0) - 80, P[me].max(0) + 80; rest = rest[((rest > lo) & (rest < hi)).all(1)][::2]; d = cKDTree(rest).query(P[me][::2])[0].min() if len(rest) else (80. if (~me & ~gone).any() else 0.)          # the rest of him has faded: nothing to hang beside
                if d > max(gap, d0 + gap): far.setdefault(q, [l, 0., 0, 0, c]); z = far[q]; z[3] += int(st[min(n, K[i + 1] if i + 1 < len(K) else n)] - st[k]); z[1:3] = (float(d), int(st[k])) if d > z[1] else z[1:3]
        return sorted(((l, round(d), t, c, f) for l, d, t, c, f in far.values()), key=lambda x: -x[1])

    def through(s, clip=None, most=5):
        """share of the picture where one part comes out of another that did not at rest, the worst of a few keys: (share, cycle, [(label, label)])"""
        from .check import _cross
        if clip is not None and getattr(s, 'rest', None) is None: s.rest = set(); s.rest = s.through(None)[3]
        frames = [None] if clip is None else clip['frames']; n = len(frames); K = sorted({round(i * (n - 1) / max(1, min(n, most) - 1)) for i in range(min(n, most))}); st = np.cumsum([0] + list(clip['lengths'] if clip else [1])); best = (0., 0, [], set())
        if getattr(s, 'same', None) is None: W = {}; w = np.array([W.setdefault(tuple(v), len(W)) for v in s.m.V.tolist()])[s.F]; s.same = w
        for k in K:
            V = s.m.V * s.k if clip is None else s.m.posed(*frames[k]) * s.k; T = V[s.F].astype(float); lo, hi = T.min(1), T.max(1); a, b = np.nonzero(np.triu((lo[:, None] < hi[None]).all(2) & (hi[:, None] > lo[None]).all(2), 1)); ok = ~(s.same[a][:, :, None] == s.same[b][:, None, :]).any((1, 2)) & (s.lab[a] != s.lab[b]); a, b = a[ok], b[ok]
            hit = _cross(T[a], T[b]) if len(a) else np.zeros(0, bool); a, b = a[hit], b[hit]; pair = [tuple(sorted(x)) for x in zip(s.lab[a].tolist(), s.lab[b].tolist())]
            if clip is None: return 0., 0, [], set(pair)
            new = np.array([p not in s.rest for p in pair], bool)
            if not new.any(): continue
            bad = np.zeros(len(s.F), bool); bad[a[new]] = bad[b[new]] = True; P = s.points(V); share = max(float(bad[s.f[s.front(P, V, w)[0]]].mean()) for w in s.views[::2])
            if share > best[0]: c = {}; [c.__setitem__(p, c.get(p, 0) + 1) for p, x in zip(pair, new) if x]; best = (share, int(st[k]), sorted(c, key=lambda p: -c[p])[:3], None)
        return round(best[0], 3), best[1], best[2], best[3]

    def floats(s, clip):
        """(how high its lowest point hangs over the floor all through the clip, at which cycle it comes nearest)"""
        y = [float(s.points(s.m.posed(*f) * s.k)[:, 1].min()) for f in clip['frames']]; k = int(np.argmin(y)); return round(y[k]), int(sum(clip['lengths'][:k]))

    def strikes(s, clip):
        """(how low over the ground anything comes that moves fast in the fastest keys of a blow, the cycle of it): over 190 it goes over a man's head. A flame that flickers does not count: what is as fast all the time strikes nobody"""
        P = np.array([s.points(s.m.posed(*f) * s.k)[::9] for f in clip['frames']])
        if len(P) < 4: return None
        d = np.linalg.norm(np.diff(P, axis=0), axis=2) / np.maximum(1, np.array(clip['lengths'][:-1]))[:, None]; busy = np.median(d, axis=0); e = np.where(busy > .4 * d.max(0), 0, d); k = int(np.quantile(e, .98, axis=1).argmax()); w = slice(max(0, k - 1), k + 3); fast = e[w] >= .3 * e[k].max(); y = P[1:][w][..., 1][fast]
        return (round(float(np.quantile(y, .03))), int(sum(clip['lengths'][:k + 1]))) if len(y) else None

    def joins(s, clip, before, last=False):
        """(how far nine tenths of the body get, in body heights, from the nearest key of `before` (last: from its last key) to the first key of `clip`,)"""
        p = lambda f: s.points(s.m.posed(*f) * s.k)[::9]; a = p(clip['frames'][0]); F = before['frames'][-1:] if last else before['frames']; return (round(float(min(np.quantile(np.linalg.norm(a - p(f), axis=1), .9) for f in F)) / s.H, 2),)

    def on_air(s, clip, at=None, low=9., high=45., least=16):
        """a foot that stands still over the ground, as a leg does that is asked for more than its length: [(units up, from cycle, cycles, side)], the longest first"""
        from .check import legs
        L = np.array(clip['lengths'], float); st = np.cumsum(np.r_[0, L]); P = [s.m.posed(*f) * s.k for f in clip['frames']]; out = []
        feet = legs(s.m, at); wide = max([abs(x) for _, x, _ in feet] or [0])
        for g, x, b in feet:
            if abs(x) < .12 * wide: continue                                               # in the middle: a chin or a tail that rests on the ground, no foot
            q = np.array([[p[g, 0].mean(), p[g, 1].min(), p[g, 2].mean()] for p in P]); go = np.r_[np.linalg.norm(np.diff(q, axis=0), axis=1) / L[:-1], 0] if len(q) > 1 else np.zeros(1); hang = (q[:, 1] > low) & (q[:, 1] < high) & (go < .35); i = 0
            while i < len(q):
                j = i
                while j < len(q) and hang[j]: j += 1
                if j > i and st[j] - st[i] >= least: out.append((round(float(np.median(q[i:j, 1]))), int(st[i]), int(st[j] - st[i]), ('left' if x > 0 else 'right') + (' fore' if b < 0 else ' hind')))
                i = max(j, i + 1)
        return sorted(out, key=lambda t: -t[2])
