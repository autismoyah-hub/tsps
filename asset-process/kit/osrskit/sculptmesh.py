"""A generated or hand-made high-detail sculpt (.glb with a colour texture) made into a game model: one outside skin, a few materials
with clean borders, a real boss's face count, and joints.

    S = Sculpt('raw.glb', height=640)                      # author space: x, up, back; the face looks to negative back
    S.materials({'hide':  dict(seed=[(20,60,66)], ramp=[hsl(33,3,14), hsl(33,3,21), hsl(33,3,29)]),
                 'coral': dict(seed=[(170,30,45)], ramp=[...], keep=True)})        # keep: small islands of it are real marks
    S.reduce(3400)
    S.bind(R, {'chest': [((0,300,-40),(0,280,60),90)], ...})     # joint: limbs as (from, to, thickness)
    model = S.finish(R)
Every step prints what it did; `S.look('x.png')` draws the materials from four sides without the game."""
import math
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from .codec import seamqem
from .model import Model
from . import colour


def _geom(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b - a, c - a); l = np.linalg.norm(n, axis=1)
    return (a + b + c) / 3, n / np.maximum(l, 1e-12)[:, None], l / 2


def _pairs(F):
    """Face pairs over each shared edge, and the edge's vertices."""
    e = np.sort(np.vstack((F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]])), 1); f = np.tile(np.arange(len(F)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]
    s = np.flatnonzero((e[1:] == e[:-1]).all(1)); return f[s], f[s + 1], e[s, 0], e[s, 1]


def _parts(F, n=None):
    a, b, _, _ = _pairs(F); return connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(F), len(F))), directed=False)[1]


def lab(rgb):
    c = np.clip(np.asarray(rgb, float), 0, 255) / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    X = c @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / [.9505, 1, 1.089]; X = np.where(X > .008856, np.cbrt(X), 7.787 * X + 16 / 116)
    return np.stack((116 * X[..., 1] - 16, 500 * (X[..., 0] - X[..., 1]), 200 * (X[..., 1] - X[..., 2])), -1)


class Sculpt:
    def __init__(self, glb, height, turn=0, small=.002, floor=0, centre=None):
        """height: units from floor to top. turn: degrees about the vertical if the sculpt does not already face you."""
        import trimesh
        m = trimesh.load(str(glb), force='mesh', process=False); F = np.array(m.faces); V = np.array(m.vertices) * [-1, 1, -1]
        img = np.asarray(m.visual.material.baseColorTexture.convert('RGB'), float); uv = m.visual.uv
        w = np.array([[1/3]*3, [.6, .2, .2], [.2, .6, .2], [.2, .2, .6]]); p = np.einsum('kj,fjd->fkd', w, uv[F]); h, wd = img.shape[:2]
        x = np.clip((p[..., 0] % 1) * (wd - 1), 0, wd - 1).astype(int); y = np.clip((1 - p[..., 1] % 1) * (h - 1), 0, h - 1).astype(int); rgb = img[y, x].mean(1)
        if turn: a = math.radians(turn); V = V @ np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        u, i = np.unique(V.round(5), axis=0, return_inverse=True); F = i.reshape(-1)[F]; good = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
        V, F, rgb = u, F[good], rgb[good]; s = height / np.ptp(V[:, 1]); V = V * s; V[:, 1] -= V[:, 1].min() - floor
        c = centre if centre is not None else ((V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 2].min() + V[:, 2].max()) / 2); V[:, 0] -= c[0]; V[:, 2] -= c[1]
        n0 = len(F); seen = self._outside(V, F); a = _geom(V, F)[2]; P = _parts(F); tot = np.bincount(P, a); vis = np.bincount(P, a * seen)
        # inner walls: faces nothing outside can see, unless they are a crease inside a visible region
        ia, ib, _, _ = _pairs(F); deg = np.bincount(np.r_[ia, ib], minlength=len(F))
        for _ in range(6): near = np.bincount(np.r_[ia, ib], np.r_[seen[ib], seen[ia]], len(F)); seen = np.where(near >= .6 * deg, True, np.where(near <= .34 * deg, False, seen)) & (deg > 0) | seen & (deg == 0)
        hid = ~seen; same = hid[ia] & hid[ib]; Q = connected_components(coo_matrix((np.ones(same.sum()), (ia[same], ib[same])), shape=(len(F),) * 2), directed=False)[1]
        big = np.bincount(Q, a)[Q] > .0003 * a[seen].sum(); keep = ~(hid & big) & (vis[P] > small * a[seen].sum()); P2 = np.full(len(F), -1); P2[keep] = _parts(F[keep]); keep &= np.bincount(P2[keep], a[keep], P2.max() + 1)[P2] > small * .5 * a[seen].sum()
        self.V, self.F, self.rgb = self._tidy(V, F[keep], rgb[keep]); self.log = {}
        q = Counter(_parts(self.F).tolist()); print(f'sculpt: {n0} faces, {len(self.F)} on the outside in {len(q)} pieces; {np.ptp(self.V, axis=0).round().astype(int).tolist()} units wide, high, long')

    @staticmethod
    def _tidy(V, F, rgb):
        """Drop faces on edges shared by more than two and fill holes. The sculpt's own winding is kept: it already faces outward."""
        for _ in range(3):
            e = np.sort(np.vstack((F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]])), 1); u, i, c = np.unique(e, axis=0, return_inverse=True, return_counts=True); bad = (c[i.reshape(-1)] > 2).reshape(3, -1).any(0)
            if not bad.any(): break
            F, rgb = F[~bad], rgb[~bad]
        n = len(F)
        # close every open loop with a fan round its middle
        d = np.vstack((F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]])); have = set(map(tuple, d.tolist())); nx = defaultdict(list)
        for a, b in have:
            if (b, a) not in have: nx[b].append(a)
        extra, pts = [], []
        while nx:
            s0 = next(iter(nx)); loop = [s0]; seen = {s0}
            while True:
                q = nx.get(loop[-1])
                if not q: break
                v = q.pop()
                if not nx[loop[-1]]: del nx[loop[-1]]
                if v in seen: loop = loop[loop.index(v):]; break
                loop.append(v); seen.add(v)
            if len(loop) >= 3 and len(loop) < 400:
                m = len(V) + len(pts); pts.append(V[loop].mean(0)); extra += [(loop[i], loop[(i + 1) % len(loop)], m) for i in range(len(loop))]
        V2 = np.vstack((V, pts)) if pts else V; F2 = np.vstack((F, extra)) if extra else F; c, _, _ = _geom(V2, F2)
        col = np.vstack((rgb, rgb[cKDTree(c[:n]).query(c[n:])[1]])) if len(F2) > n else rgb
        u = np.unique(F2); r = np.full(len(V2), -1); r[u] = np.arange(len(u)); return V2[u], r[F2], col

    @staticmethod
    def _outside(V, F, rays=26, need=2):
        """Faces from which at least `need` of the rays leaving their outer side get away without meeting the sculpt again. The space is a grid
        of cells a little larger than the sculpt's own triangles, so nothing leaks through between its points."""
        c, N, a = _geom(V, F); lo = V.min(0); h = max(2.4 * math.sqrt(np.quantile(a, .95)), np.ptp(V, axis=0).max() / 220)
        P = np.vstack([c] + [(V[F[:, k]] + c) / 2 for k in range(3)] + [V[F[:, k]] for k in range(3)] + [(V[F[:, k]] + V[F[:, (k + 1) % 3]]) / 2 for k in range(3)])
        dim = (np.ptp(V, axis=0) / h).astype(int) + 5; G = np.zeros(dim, bool); G[tuple(((P - lo) / h + 2).astype(int).T)] = True; esc = np.zeros(len(F), int); n = 2 * rays
        for k in range(n):
            z = 1 - 2 * (k + .5) / n; t = k * 2.399963; d = np.array([math.sqrt(1 - z * z) * math.cos(t), z, math.sqrt(1 - z * z) * math.sin(t)]); i = np.flatnonzero(N @ d > .3)
            q = (c[i] - lo) / h + 2 + N[i] * 1.1 + d * 1.2; live = np.ones(len(i), bool)
            for _ in range(int(dim.max() * 1.8)):
                j = q[live].astype(int); out = ((j < 0) | (j >= dim)).any(1); w = np.flatnonzero(live); esc[i[w[out]]] += 1; live[w[out]] = False; j = j[~out]; w = w[~out]; hit = G[tuple(j.T)]; live[w[hit]] = False
                if not live.any(): break
                q[live] += d * .8
        return esc >= need

    def save(self, path):
        """Keep the reduced sculpt so that painting, joints and clips can be changed without reducing again."""
        import pickle
        d = {k: v for k, v in self.__dict__.items() if k in ('v', 'f', 'k', 'tone', 'names', 'joint')}; d['mats'] = {n: {a: b for a, b in m.items() if not callable(b)} for n, m in self.mats.items()}
        with open(path, 'wb') as f: pickle.dump(d, f)
        return self

    @classmethod
    def load(cls, path):
        import pickle
        s = cls.__new__(cls)
        with open(path, 'rb') as f: s.__dict__.update(pickle.load(f))
        return s

    # ---- look at the sculpt itself, measure it, make it stand better
    def view(self, out, yaws=(0, 35, 90, 180), box=None, px=620, clay=False, pitch=10):
        """The dense sculpt drawn solid. box: (left, right, low, high) in units as seen from that side, to look at a face or a hand; clay: form without
        its colours. 0 looks at its front, 90 at its +x side."""
        from PIL import Image
        V, F = self.V, self.F; ims = []; p = math.radians(pitch); Q = np.array([[1, 0, 0], [0, math.cos(p), math.sin(p)], [0, -math.sin(p), math.cos(p)]])
        for yaw in yaws:
            a = math.radians(yaw); T = V @ np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]).T @ Q.T; c, n, ar = _geom(T, F); x0, x1, y0, y1 = box or (T[:, 0].min() - 5, T[:, 0].max() + 5, T[:, 1].min() - 5, T[:, 1].max() + 5)
            s = px / max(x1 - x0, y1 - y0); w, h = int((x1 - x0) * s) + 1, int((y1 - y0) * s) + 1; col = (np.full((len(F), 3), 190.) if clay else np.clip(self.rgb * 1.6, 0, 255)) * np.clip(.45 + .6 * (n @ np.array([-.4, .65, -.65])), .18, 1.1)[:, None]
            im = np.full((h, w, 3), 40.); zb = np.full((h, w), 1e9); size = np.sqrt(2 * ar) * s; inside = (c[:, 0] > x0 - 9) & (c[:, 0] < x1 + 9) & (c[:, 1] > y0 - 9) & (c[:, 1] < y1 + 9) & (n[:, 2] < .25); lo = 0
            for hi, k in ((2, 2), (5, 5), (12, 11), (30, 26), (80, 70), (1e9, 200)):
                i = np.flatnonzero(inside & (size >= lo) & (size < hi)); lo = hi
                for j in np.array_split(i, max(1, len(i) // 6000)) if len(i) else []:
                    A, B, C = (T[F[j, q]] for q in range(3))
                    for u in range(k + 1):
                        for v in range(k + 1 - u):
                            P = (A * u + B * v + C * (k - u - v)) / k; X, Y = ((P[:, 0] - x0) * s).astype(int), ((y1 - P[:, 1]) * s).astype(int); ok = (X >= 0) & (X < w) & (Y >= 0) & (Y < h); X, Y, z, cc = X[ok], Y[ok], P[ok, 2], col[j[ok]]; o = np.argsort(-z); X, Y, z, cc = X[o], Y[o], z[o], cc[o]; m = z < zb[Y, X] - 1e-6; zb[Y[m], X[m]] = z[m]; im[Y[m], X[m]] = cc[m]
            ims.append(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)))
        o = Image.new('RGB', (sum(i.width for i in ims) + 6 * len(ims), max(i.height for i in ims))); x = 0
        for i in ims: o.paste(i, (x, 0)); x += i.width + 6
        o.save(out); print('picture:', out); return out

    def section(self, at, along='up', n=12, reach=90, thick=5, where=None):
        """The outline of the sculpt where a plane cuts it: n points (x, up, back) round `at`, ready for Skin.pts, the first at the top (or front), going
        toward +x. along: what the limb runs along. reach: ignore what is further than this from `at`. where(centre) keeps other limbs out."""
        w = np.array({'up': (0, 1, 0), 'back': (0, 0, 1), 'x': (1, 0, 0)}.get(along, along) if isinstance(along, str) else along, float); w /= np.linalg.norm(w); first = np.array([0, 1., 0]) if abs(w[1]) < .7 else np.array([0, 0, -1.]); f = first - w * (first @ w); f /= np.linalg.norm(f); u = np.cross(f, w) if (np.cross(f, w) @ [1, 0, 0]) >= 0 else np.cross(w, f)
        c = _geom(self.V, self.F)[0]; d = c - np.array(at, float); i = (abs(d @ w) < thick) & (np.linalg.norm(d, axis=1) < reach)
        if where is not None: i &= where(c)
        d = d[i]; a = np.arctan2(d @ u, d @ f) % math.tau; r = np.linalg.norm(d - np.outer(d @ w, w), axis=1); out = []
        for k in range(n):
            g = abs((a - math.tau * k / n + math.pi) % math.tau - math.pi) < math.pi / n * 1.1; q = np.quantile(r[g], .85) if g.any() else 0; out.append(tuple((np.array(at, float) + q * (f * math.cos(math.tau * k / n) + u * math.sin(math.tau * k / n))).round(1).tolist()))
        return out

    def restand(self, rig, limbs, pose, sharp=6.4):
        """Give the sculpt another stance and other proportions BEFORE it is reduced: a doll with straight legs, a small head, flat wings. rig and limbs as for
        `bind`; pose as in a clip, and 'joint.scale': (x, up, back) for a bigger head or hand. Do it first, then drop, materials, reduce."""
        from .rig import rot
        P = self.V; N = list(limbs); D = np.stack([np.min([np.linalg.norm(P - np.array(a, float) - np.clip((P - np.array(a, float)) @ (np.array(b, float) - a) / max(1e-9, (np.array(b, float) - a) @ (np.array(b, float) - a)), 0, 1)[:, None] * (np.array(b, float) - a), axis=1) / r for a, b, r in limbs[n]], axis=0) for n in N], 1)
        W = np.exp(-sharp * (D - D.min(1, keepdims=True))); W[W < .02] = 0; W /= W.sum(1, keepdims=True); T = {}; out = np.zeros_like(P)
        for n, j in rig.J.items():
            o = np.array(j['pivot'], float); q = j['parent']; M = (T[q][0] if q else np.eye(3)) @ rot(*pose.get(n, (0, 0, 0))); at = ((o - T[q][1]) * T[q][3]) @ T[q][0].T + T[q][2] if q else o; T[n] = (M, o, at + np.array(pose.get(n + '.move', (0, 0, 0)), float), np.array(pose.get(n + '.scale', (1, 1, 1)), float))
        for k, n in enumerate(N): i = W[:, k] > 0; M, o, t, s = T[n]; out[i] += W[i, k][:, None] * (((P[i] - o) * s) @ M.T + t)
        lo = out[:, 1].min(); out[:, 1] -= lo; self.V = out; print(f'stands anew: {np.ptp(out, axis=0).round().astype(int).tolist()} units wide, high, long'); return {n: tuple((t[2] - [0, lo, 0]).round(1).tolist()) for n, t in T.items()}          # the joints' new places

    # ---- thin parts: lift them out, reduce, put clean ones back
    def groups(self, mask, least=6):
        """Connected patches of a face mask, largest first: [(faces, centre, size, root, tip)]. root: the middle of its border, tip: the point
        furthest from it. Use it on the colour of teeth, claws, coral, eyes to learn where they are."""
        fa, fb, ea, eb = _pairs(self.F); s = mask[fa] & mask[fb]; q = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(self.F),) * 2), directed=False)[1]; out = []
        for k, n in zip(*np.unique(q[mask], return_counts=True)):
            if n < least: continue
            i = mask & (q == k); P = self.V[np.unique(self.F[i])]; rim = i[fa] != i[fb]; B = self.V[np.unique(np.r_[ea[rim], eb[rim]])]; r = B.mean(0) if len(B) else P.mean(0)
            out.append((int(n), P.mean(0).round(1).tolist(), np.ptp(P, axis=0).round(1).tolist(), r.round(1).tolist(), P[np.linalg.norm(P - r, axis=1).argmax()].round(1).tolist()))
        return sorted(out, reverse=True)

    def grow(self, mask, steps=1):
        """The mask and its neighbours."""
        fa, fb, _, _ = _pairs(self.F); m = mask.copy()
        for _ in range(steps): n = m.copy(); n[fa[m[fb]]] = True; n[fb[m[fa]]] = True; m = n
        return m

    def drop(self, mask, grow=1):
        """Take thin parts (teeth, coral, spikes) off before reducing, and close the skin under them. A reducer turns them to rags; made again by
        hand at the same roots and tips (Skin.teeth, bar, cup) they are clean and cost a tenth."""
        m = self.grow(mask, grow); n = len(self.F); keep = ~m; P = np.full(n, -1); P[keep] = _parts(self.F[keep]); c = np.bincount(P[keep]); keep &= np.where(P >= 0, c[P] > .004 * n, False)
        self.V, self.F, self.rgb = self._tidy(self.V, self.F[keep], self.rgb[keep]); print(f'dropped {int(m.sum())} faces; {len(self.F)} left'); return self

    def at(self, p, facing=None):
        """The point of the reduced skin nearest p, and which way the skin looks there. facing: only skin that looks that way."""
        c, N, _ = _geom(self.v, self.f); d = np.linalg.norm(c - np.array(p, float), axis=1)
        if facing is not None: f = np.array(facing, float); d = d + 1e6 * (N @ (f / np.linalg.norm(f)) < .3)
        i = int(d.argmin()); return c[i], N[i]

    # ---- materials
    def materials(self, mats, smooth=2.2, min_share=.0012):
        """seed: 8-bit colours of the material as the concept shows it. where(centre, normal, rgb) -> cost to add (a big number forbids it there).
        A border prefers a real crease. Islands smaller than min_share of the surface are given to their neighbour unless keep is set."""
        self.mats = mats; self.names = list(mats); c, N, a = _geom(self.V, self.F); L = lab(self.rgb); K = len(mats); U = np.zeros((len(self.F), K))
        for k, m in enumerate(mats.values()):
            S = lab(np.array(m['seed'], float)); d = (L[:, None] - S[None]) * [.55, 1, 1]; U[:, k] = np.linalg.norm(d, axis=2).min(1) / 9 + m.get('cost', 0)
            if 'where' in m: U[:, k] += m['where'](c, N, self.rgb)
        fa, fb, ea, eb = _pairs(self.F); ang = np.degrees(np.arccos(np.clip((N[fa] * N[fb]).sum(1), -1, 1))); w = np.linalg.norm(self.V[ea] - self.V[eb], axis=1); w = smooth * w / w.mean() * np.where(ang > 28, .3, 1)
        W = coo_matrix((np.r_[w, w], (np.r_[fa, fb], np.r_[fb, fa])), shape=(len(self.F),) * 2).tocsr(); Q = np.exp(-(U - U.min(1, keepdims=True))); Q /= Q.sum(1, keepdims=True)
        for _ in range(30): E = U - W @ Q; E -= E.min(1, keepdims=True); Q = np.exp(-E); Q /= Q.sum(1, keepdims=True)
        l = Q.argmax(1)
        for _ in range(6): l = (U - W @ np.eye(K)[l]).argmin(1)
        for _ in range(4):
            same = l[fa] == l[fb]; q = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(self.F),) * 2), directed=False)[1]; ar = np.bincount(q, a); lim = min_share * a.sum()
            small = (ar[q] < lim) & ~np.array([bool(m.get('keep')) for m in mats.values()])[l] | (ar[q] < lim * .06)
            if not small.any(): break
            vote = W @ (np.eye(K)[l] * ~small[:, None]); go = small & (vote.sum(1) > 0); l = np.where(go, vote.argmax(1), l)
        self.lab = l; self._fair(); print('materials:', {n: f'{a[l == k].sum() / a.sum():.0%}' for k, n in enumerate(self.names)})

    def _fair(self, it=10):
        """Smooth each border along itself and put it back on the surface: a border must not follow the sculpt's tiny triangles."""
        V, F, l = self.V.copy(), self.F, self.lab; tree = cKDTree(self.V)
        fa, fb, ea, eb = _pairs(F); s = l[fa] != l[fb]; nb = defaultdict(set)
        for a, b in zip(ea[s], eb[s]): nb[a].add(b); nb[b].add(a)
        ids = [v for v, q in nb.items() if len(q) == 2]; A = np.array([list(nb[v]) for v in ids])
        if len(ids):
            for _ in range(it): V[ids] += .5 * (V[A].mean(1) - V[ids])
            c, N, _ = _geom(self.V, F); vn = np.zeros_like(V)
            for k in range(3): np.add.at(vn, F[:, k], N)
            vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]; j = tree.query(V[ids])[1]; V[ids] -= vn[j] * ((V[ids] - self.V[j]) * vn[j]).sum(1)[:, None]
        self.V = V

    # ---- reduction
    def reduce(self, faces, weight=None, seam_share=.3, tone_steps=True):
        """weight(centre) -> how finely to cut there (1 normal, 2 twice as fine: the face; .5 coarse: underside). Then each low face takes a tone
        of its material from how light the sculpt's own colour is there."""
        V, F, l = self.V, self.F, self.lab; c0, N0, a0 = _geom(V, F); L0 = lab(self.rgb)[:, 0]
        if weight is not None:                              # stretch space where detail is wanted: the reducer then keeps more of it
            g = np.sqrt(np.clip(weight(V), .2, 6)); self._w = g
        P = _parts(F); share = np.bincount(P, a0 * (np.clip(weight(c0), .2, 6) if weight is not None else 1)); share = share / share.sum(); oV, oF, oL, n = [], [], [], 0
        for p in np.argsort(-share):
            i = P == p; want = int(round(faces * share[p] ** .92 / (share ** .92).sum()))
            if want < 6: continue                            # crumbs the budget has no face for
            want = max(10, want)
            u = np.unique(F[i]); r = np.full(len(V), -1); r[u] = np.arange(len(u)); v, f, k = V[u], r[F[i]], l[i]
            if len(f) > want: v, f, k = self._cut(v, f, k, want, weight, seam_share)
            oV.append(v); oF.append(f + n); oL.append(k); n += len(v)
        v, f, k = np.vstack(oV), np.vstack(oF), np.concatenate(oL); v = np.round(v); q, i = np.unique(v, axis=0, return_inverse=True); f = i.reshape(-1)[f]
        ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]) & (_geom(q, f)[2] > .6); self.v, self.f, self.k = q, f[ok], k[ok]
        c, N, a = _geom(self.v, self.f); t = cKDTree(np.hstack((c0, N0 * 12))); d, j = t.query(np.hstack((c, N * 12)), k=24); same = l[j] == self.k[:, None]; w = same / (d + 2); L = (L0[j] * w).sum(1) / np.maximum(w.sum(1), 1e-9); L[w.sum(1) == 0] = np.nan
        self.tone = np.zeros(len(self.f), int)
        for m, name in enumerate(self.names):
            i = np.flatnonzero(self.k == m); R = len(self.mats[name]['ramp'])
            if not len(i) or R < 2: continue
            x = L[i]; x = np.where(np.isnan(x), np.nanmedian(x) if (~np.isnan(x)).any() else 0, x); o = np.argsort(x); cum = np.cumsum(a[i][o]) / a[i].sum(); cut = self.mats[name].get('shares') or [.22] + [(.60) / max(1, R - 2)] * (R - 2) + [.18] if R > 2 else [.4, .6]
            self.tone[i[o]] = np.minimum(R - 1, np.searchsorted(np.cumsum(cut)[:-1], cum))
        self._calm(); print(f'reduced to {len(self.f)} faces, {len(self.v)} vertices, {len(set(_parts(self.f).tolist()))} pieces')

    def planes(self, angle=24, rounds=14, moves=12, hold=.25, borders=True):
        """Clean planes: neighbouring faces that look nearly the same way (within `angle` degrees) are drawn to one common direction and the points
        moved to match, while sharper edges stay edges. A reduced sculpt is a scatter of small facets; a real model is a few decided planes.
        hold: how strongly a point stays where it was. borders: faces of another material do not pull on each other. Points may move about 2% of
        the size. Run it after cull, look, and lower the angle if a feature went soft."""
        V, F = self.v.astype(float).copy(), self.f; V0 = V.copy(); fa, fb, ea, eb = _pairs(F); s = math.radians(angle); ok = self.k[fa] == self.k[fb] if borders else np.ones(len(fa), bool); fa, fb = fa[ok], fb[ok]
        c, N, a = _geom(V, F); M = N.copy()
        for _ in range(rounds):
            d = np.arccos(np.clip((M[fa] * M[fb]).sum(1), -1, 1)); w = np.exp(-(d / s) ** 2 * 2) * (d < 1.6 * s); o = M * a[:, None]
            np.add.at(o, fa, M[fb] * (w * a[fb])[:, None]); np.add.at(o, fb, M[fa] * (w * a[fa])[:, None]); M = o / np.maximum(1e-9, np.linalg.norm(o, axis=1))[:, None]
        e = np.sort(np.vstack((F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]])), 1); u, i, n = np.unique(e, axis=0, return_inverse=True, return_counts=True); rim = np.zeros(len(V), bool); rim[u[n == 1].ravel()] = True          # open edges stay
        for _ in range(moves):
            c = V[F].mean(1); D = np.zeros_like(V); W = np.zeros(len(V))
            for k in range(3): x = ((c - V[F[:, k]]) * M).sum(1)[:, None] * M; np.add.at(D, F[:, k], x * a[:, None]); np.add.at(W, F[:, k], a)
            V += np.where(rim[:, None], 0, D / np.maximum(W, 1e-9)[:, None]) * .9 + hold * .1 * (V0 - V)
        flat = lambda V: float((np.degrees(np.arccos(np.clip((_geom(V, F)[1][fa] * _geom(V, F)[1][fb]).sum(1), -1, 1))) < 6).mean()); q = np.round(V); bad = (_geom(q, F)[1] * N).sum(1) < .3; q[np.unique(F[bad])] = V0[np.unique(F[bad])]          # a face that turned over goes back
        print(f'planes: joins flatter than 6 degrees {flat(V0):.0%} to {flat(q):.0%}; points moved {np.linalg.norm(q - V0, axis=1).mean():.1f} on average, {np.linalg.norm(q - V0, axis=1).max():.0f} at most; {int(bad.sum())} faces put back'); self.v = q; return self

    def cull(self, keep=None, rays=48):
        """Drop low faces that nothing outside can see at rest: buried layers of the sculpt. They cost faces and flicker where they cross the skin.
        keep(centre) -> bool holds on to some (under a flap that opens). Run it after reduce, then reduce can be given a larger number."""
        c, N, a = _geom(self.v, self.f); A, E1, E2 = self.v[self.f[:, 0]], self.v[self.f[:, 1]] - self.v[self.f[:, 0]], self.v[self.f[:, 2]] - self.v[self.f[:, 0]]; seen = np.zeros(len(self.f), bool)
        P = np.stack([c] + [c * .4 + self.v[self.f[:, k]] * .6 for k in range(3)], 1) + N[:, None] * .4
        for k in range(rays):
            z = 1 - 2 * (k + .5) / rays; t = k * 2.399963; d = np.array([math.sqrt(1 - z * z) * math.cos(t), z, math.sqrt(1 - z * z) * math.sin(t)]); go = np.flatnonzero(~seen & (N @ d > .08))
            h = np.cross(d, E2); det = (E1 * h).sum(1); ok = abs(det) > 1e-9; iv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            for q in range(0, len(go), 150):
                g = go[q:q + 150]; s = P[g].reshape(-1, 1, 3) - A[None]; u = (s * h).sum(2) * iv; r = np.cross(s, E1[None]); v = r @ d * iv; w = (r * E2).sum(2) * iv
                hit = ((u > 0) & (v > 0) & (u + v < 1) & (w > .05) & ok).any(1).reshape(len(g), -1); seen[g[~hit.all(1)]] = True
        if keep is not None: seen |= np.array([bool(keep(x)) for x in c])
        q = _parts(self.f); part = np.bincount(q, a * seen) / np.maximum(1e-9, np.bincount(q, a)); seen &= part[q] > .06; n = len(self.f)
        self.f, self.k, self.tone = self.f[seen], self.k[seen], self.tone[seen]; u = np.unique(self.f); r = np.full(len(self.v), -1); r[u] = np.arange(len(u)); self.v, self.f = self.v[u], r[self.f]; print(f'culled {n - len(self.f)} faces nothing can see, {len(self.f)} left'); return self

    @staticmethod
    def _thin(v, f, k, to, hold):
        """Blender's quick collapse down to `to` faces. hold: per vertex 0 (thin freely) to 1 (leave alone); borders between materials are held."""
        import subprocess, tempfile
        from . import config
        fa, fb, ea, eb = _pairs(f); s = k[fa] != k[fb]; W = np.clip(hold, 0, 1).copy(); W[ea[s]] = np.maximum(W[ea[s]], .85); W[eb[s]] = np.maximum(W[eb[s]], .85); W = 1 - np.round(W, 1)
        with tempfile.TemporaryDirectory(dir=config.path('scratch'), ignore_cleanup_errors=True) as t:
            a, b = Path(t) / 'a.npz', Path(t) / 'b.npz'; np.savez(a, V=v, F=f, L=k, W=W)
            p = subprocess.run([str(config.path('blender')), '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(Path(__file__).parent / 'codec' / 'blender_thin.py'), '--', str(a), str(b), str(to)], capture_output=True, text=True)
            if p.returncode: raise RuntimeError(p.stdout[-600:] + p.stderr[-600:])
            with np.load(b) as d: return d['V'].copy(), d['F'].astype(int), d['L'].astype(int)

    def _cut(self, v, f, k, want, weight, seam_share):
        fine = np.clip((weight(v) - 1) / 2, 0, .9) if weight is not None else np.zeros(len(v))
        if len(f) > want * 4.5 and len(f) > 6000: v, f, k = self._thin(v, f, k, max(5000, int(want * 3.2)), fine)
        a = seamqem.decimate(v, f, k, want, seam_share=seam_share, vw=None if weight is None else (np.clip(weight(v), .2, 6) ** 1.5).tolist())
        return a[0], a[1], a[2]

    def _calm(self, rounds=3, need=2):
        """A lone face of another tone is a speck: it takes the tone most of its neighbours of the same material have."""
        fa, fb, _, _ = _pairs(self.f); nb = defaultdict(list)
        for a, b in zip(fa, fb):
            if self.k[a] == self.k[b]: nb[a].append(b); nb[b].append(a)
        for _ in range(rounds):
            t = self.tone.copy()
            for i, q in nb.items():
                n = Counter(self.tone[q].tolist())
                if n[self.tone[i]] < 1 or (len(q) == 3 and n.most_common(1)[0][1] >= need and n[self.tone[i]] <= 1): t[i] = n.most_common(1)[0][0]
            self.tone = t

    # ---- hand work on the low model
    def pick(self, f):
        """Indices of low faces for which f(centre, normal, material name) is true."""
        c, N, _ = _geom(self.v, self.f); return [i for i in range(len(self.f)) if f(c[i], N[i], self.names[self.k[i]])]

    def colours(self): return np.array([self.mats[self.names[k]]['ramp'][min(t, len(self.mats[self.names[k]]['ramp']) - 1)] for k, t in zip(self.k, self.tone)])

    # ---- joints
    def bind(self, rig, limbs, only=None, smooth=2):
        """limbs: {joint: [(from, to, thickness), ...]}: a vertex goes to the limb it is nearest to, measured in thicknesses. only: {joint:
        f(points) -> bool} keeps a joint inside a region (no arm on the chest). Then stray vertices follow their neighbours, and small
        separate pieces move whole with the joint most of them belong to."""
        P = self.v; names = list(limbs); D = np.full((len(P), len(names)), 1e9)
        for j, n in enumerate(names):
            assert n in rig.J, f'{n} is not a joint'
            for a, b, r in limbs[n]:
                a, b = np.array(a, float), np.array(b, float); t = np.clip(((P - a) @ (b - a)) / max(1e-9, (b - a) @ (b - a)), 0, 1); D[:, j] = np.minimum(D[:, j], np.linalg.norm(P - a - t[:, None] * (b - a), axis=1) / r)
            if only and n in only: D[~only[n](P), j] = 1e9
        l = D.argmin(1); e = np.unique(np.sort(np.vstack((self.f[:, [0, 1]], self.f[:, [1, 2]], self.f[:, [2, 0]])), 1), axis=0); W = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(P),) * 2).tocsr()
        for _ in range(smooth): vote = W @ np.eye(len(names))[l]; own = vote[np.arange(len(P)), l]; l = np.where((vote.max(1) >= 3 * np.maximum(own, .5)), vote.argmax(1), l)
        q = _parts(self.f); main = Counter(q.tolist()).most_common(1)[0][0]
        for p in set(q.tolist()) - {main}:
            i = np.unique(self.f[q == p])
            if len(i) < .06 * len(P): l[i] = Counter(l[i].tolist()).most_common(1)[0][0]
        self.joint = [names[i] for i in l]; print('vertices by joint', dict(Counter(self.joint)))

    def finish(self, rig=None, skin=None, flat=None):
        """-> Model. skin: a Skin holding extra hand-made parts (weapon, teeth, shadow) in the same author space; the rig's pins go in too."""
        from .sculpt import Skin
        s = skin or Skin()
        if rig: rig.pins(s)
        E = s.finish(rig.numbers() if rig else None, quiet=True) if s.F else None; n = rig.numbers() if rig else {}
        lb = [n[j] for j in self.joint] if rig else [0] * len(self.v); V = [(x, -u, b) for x, u, b in self.v]; F = [(a, c, b) for a, b, c in self.f]
        m = Model.new(V, F, self.colours(), lb, flat=flat)
        return m if E is None else Model.combine([m, E])

    # ---- a quick look without the game
    def look(self, out, low=False, px=420):
        from PIL import Image
        V, F, k = (self.v, self.f, self.k) if low else (self.V, self.F, getattr(self, 'lab', None)); c, N, _ = _geom(V, F); ims = []
        col = self.rgb if k is None else np.array([colour.rgb(self.mats[n]['ramp'][len(self.mats[n]['ramp']) // 2]) for n in self.names], float)[k] if not low else np.array([colour.rgb(int(x)) for x in self.colours()], float)
        s = (px - 20) / np.linalg.norm(np.ptp(V, axis=0)) * 1.25
        for yaw in (35, 90, 145, 180, 0):
            a = math.radians(yaw); R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); T = V @ R.T; T = T @ np.array([[1, 0, 0], [0, .97, .24], [0, -.24, .97]]).T; n = _geom(T, F)[1]
            X = T[:, 0] * s + px / 2; Y = px / 2 - (T[:, 1] - (T[:, 1].min() + T[:, 1].max()) / 2) * s; im = np.full((px, px, 3), 60, np.uint8); zb = np.full((px, px), np.inf); sh = np.clip(.45 + .55 * (n @ np.array([-.35, .7, -.62])), .25, 1)
            if len(F) > 12000 and k is None: return self.view(out)
            if len(F) > 12000:                                  # dense with materials: splat the middles, nearest wins
                c = T[F].mean(1); xi = np.clip((c[:, 0] * s + px / 2).astype(int), 0, px - 2); yi = np.clip((px / 2 - (c[:, 1] - (T[:, 1].min() + T[:, 1].max()) / 2) * s).astype(int), 0, px - 2)
                for o in np.argsort(-c[:, 2])[None]: v = np.clip(col[o] * sh[o][:, None], 0, 255).astype(np.uint8); [im.__setitem__((yi[o] + i, xi[o] + j), v) for i in (0, 1) for j in (0, 1)]
                ims.append(Image.fromarray(im)); continue
            for f, q, g in zip(F, col, sh):
                x, y, z = X[f], Y[f], T[f, 2]; x0, x1, y0, y1 = max(0, int(x.min())), min(px - 1, int(x.max()) + 1), max(0, int(y.min())), min(px - 1, int(y.max()) + 1)
                if x1 < x0 or y1 < y0: continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
                if abs(d) < 1e-9: continue
                u = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d; v = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d; w = 1 - u - v; ok = (u >= -.01) & (v >= -.01) & (w >= -.01); zz = u * z[0] + v * z[1] + w * z[2]; ok &= zz < zb[y0:y1 + 1, x0:x1 + 1]
                zb[y0:y1 + 1, x0:x1 + 1][ok] = zz[ok]; im[y0:y1 + 1, x0:x1 + 1][ok] = np.clip(q * g, 0, 255)
            ims.append(Image.fromarray(im))
        o = Image.new('RGB', (px * len(ims), px)); [o.paste(m, (i * px, 0)) for i, m in enumerate(ims)]; o.save(out); return out
