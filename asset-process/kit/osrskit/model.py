"""A game model: vertices (x across, y DOWN, z with the head toward -z), triangles, one colour per face, one label per
vertex. Reads and writes the client's own format through codec/modelio, so everything a real model carries survives."""
import copy, math
from collections import Counter, defaultdict
import numpy as np
from .codec import modelio, animlib as A


class Model:
    def __init__(self, d):
        self.d = d

    # ---- in and out
    @classmethod
    def decode(cls, data):
        return cls(modelio.decode(data))

    @classmethod
    def load(cls, path):
        """A .bin of ours, or of the game's."""
        return cls.decode(open(path, 'rb').read())

    def encode(self):
        data = modelio.encode(self.d)
        modelio.check_roundtrip(self.d, data)
        return data

    def save(self, path):
        open(path, 'wb').write(self.encode())
        return path

    @classmethod
    def new(cls, V, F, colours, labels, *, flat=None, alpha=None, face_labels=None, priority=0, priorities=None, depth=None):
        """V in GAME axes. flat: 1 per face for flat shading (None = all smooth). alpha: 0 opaque .. 254, 255 = never drawn."""
        d = modelio.new_model(V, F, colours, labels, render_types=flat, priority=priority, alpha=alpha, face_skins=face_labels)
        if priorities is not None:
            d['priorities'] = [int(p) for p in priorities]
        if depth is not None:
            d['face_flags'] = [int(p) for p in depth]
        return cls(d)

    # ---- access
    @property
    def V(self): return np.array(self.d['vertices'], float).reshape(-1, 3)
    @V.setter
    def V(self, P): self.d['vertices'] = np.rint(np.asarray(P, float)).astype(int).tolist()          # m.V = m.V @ R.T: to tip an icon over
    @property
    def F(self): return np.array(self.d['faces'], int).reshape(-1, 3)
    @property
    def C(self): return np.array(self.d['colors'], int)
    @property
    def L(self): return np.array(self.d['vertex_skins'] if self.d['vertex_skins'] is not None else [0] * len(self.d['vertices']), int)

    def drawn(self):
        """Faces the client draws: not alpha 255, not render type 2 without a texture."""
        n = len(self.d['faces'])
        a = np.array(self.d['alpha'] or [0] * n)
        t = np.array(self.d['render_types'] or [0] * n, int) & 3
        x = np.array(self.d['face_textures'] or [-1] * n)
        return (a != 255) & ~((t == 2) & (x == -1))

    def solid(self):
        """Drawn faces that are not a ground shadow or a glow (alpha under 100): the body itself."""
        return self.drawn() & (np.array(self.d['alpha'] or [0] * len(self.d['faces'])) < 100)

    def flat(self):
        return (np.array(self.d['render_types'] or [0] * len(self.d['faces'])) & 3) == 1

    def copy(self): return Model(copy.deepcopy(self.d))

    def _alike(self, span=20):
        """(faces that touch and are of one paint: hue and saturation within 2, lightness within span) -> [(i, j)]"""
        F, key, E = self.F, {}, {}; C = self.C; H, S, L = C >> 10, C >> 7 & 7, C & 127; W = np.array([key.setdefault(tuple(v), len(key)) for v in self.V.tolist()]); s = self.solid()
        for i, f in enumerate(F):
            if s[i]: [E.setdefault(tuple(sorted((W[f[p]], W[f[q]]))), []).append(i) for p, q in ((0, 1), (1, 2), (2, 0))]
        return [(x[a], x[b]) for x in E.values() for a in range(len(x)) for b in range(a) if abs(H[x[a]] - H[x[b]]) <= 2 and abs(S[x[a]] - S[x[b]]) <= 2 and abs(L[x[a]] - L[x[b]]) <= span]

    def step(self, span=20):
        """The mean jump of lightness from one face to the next within one paint. What reads as "hard facets" is mostly this."""
        L = self.C & 127; N = self._alike(span); return round(float(np.mean([abs(int(L[i]) - int(L[j])) for i, j in N])), 2) if N else 0.

    def even(self, rounds=8, span=20, spare=(), hold=(), at=()):
        """Even the paint out: each face takes the mean lightness of itself and its neighbours of the same paint, `rounds` times; borders between paints and jumps over `span` stay. Shape
        untouched. It helped four of nine pieces that judges caught (Downcast, Conehide, Cairnback, Pelagios: half as often or less), not Kype, Sand Warden, Weirmaw, Canary, Rimeglass. For bodies
        that judges call faceted or patchy; look at both. spare: vertex labels left alone. hold: small second tones that must not melt (socket, nostril, ring, fold, fleck), as (hue, saturation, lightness) or a colour
        number; at: only where these labels are. Borders within 2 hues and 20 steps do melt otherwise."""
        if hold:
            W = self.C; q = np.isin(W, [h if isinstance(h, int) else h[0] << 10 | h[1] << 7 | h[2] for h in hold]) & (np.isin(self.L[self.F], list(at)).any(1) if len(at) else True); self.d['colors'] = np.where(q, W ^ 32 << 10, W).tolist()
            self.even(rounds, span, spare); self.d['colors'] = np.where(q, W, self.C).tolist(); return self
        N = self._alike(span); C = self.C; L = (C & 127).astype(float); V, F = self.V.astype(float), self.F; a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) + 1; keep = np.isin(self.L[F], list(spare)).any(1) if spare else np.zeros(len(F), bool)
        if not N: return self
        I = np.array(N); I = np.r_[I, I[:, ::-1]]
        for _ in range(rounds): top, low = L * a, a.copy(); np.add.at(top, I[:, 0], L[I[:, 1]] * a[I[:, 1]]); np.add.at(low, I[:, 0], a[I[:, 1]]); L = np.where(keep, L, top / low)
        self.d['colors'] = [int(c & ~127 | max(1, min(126, round(l)))) for c, l in zip(C.tolist(), L)]; return self

    def flecks(self, rounds=3):
        """Faces one step of hue or saturation off the paint they lie in (grey triangles in a cream band) take the hue and saturation of the neighbours that touch them most. Lightness stays.
        Judges name such flecks; an uneven paint hides them and `even` brings them out."""
        from collections import Counter, defaultdict; N = defaultdict(list); [(N[i].append(j), N[j].append(i)) for i, j in self._alike(40)]
        for _ in range(rounds):
            C = self.C; new = C.copy()
            for i, o in N.items():
                w = Counter(int(C[j]) & ~127 for j in o); top, k = w.most_common(1)[0]
                if top != C[i] & ~127 and k > w.get(int(C[i]) & ~127, 0): new[i] = top | C[i] & 127
            self.d['colors'] = new.tolist()
        return self

    def crisp(self, least=32):
        """KEEP THE PLANES of a painting: at every edge sharper than `least` degrees the two planes get corners of their own, so the light breaks there and runs on softly inside a plane. The form is not touched. -> another Model,
        for things, stones, houses, creatures; not for worn or held things: the client welds their points again (there flat faces, each quad laid nearly plane)."""
        V, F = self.V, self.F; n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n = n / np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]; up = list(range(len(F))); own = {}
        def root(i):
            while up[i] != i: up[i] = up[up[i]]; i = up[i]
            return i
        for i, f in enumerate(F.tolist()):
            for a, b in ((0, 1), (1, 2), (2, 0)):
                e = tuple(sorted((f[a], f[b]))); j = own.setdefault(e, i)
                if j != i and n[i] @ n[j] > np.cos(np.radians(least)): up[root(i)] = root(j)
        at = {}; G = [[at.setdefault((root(i), v), len(at)) for v in f] for i, f in enumerate(F.tolist())]; m = self.copy(); old = [v for _, v in at]
        m.d['faces'] = G; m.d['vertices'] = [self.d['vertices'][v] for v in old]
        for k in ('vertex_skins',):
            if m.d.get(k): m.d[k] = [self.d[k][v] for v in old]
        return m

    def recolour(self, pairs):
        """[(old paint, new paint), ..] -> another Model. The points of one are m.V (x, DOWN, z), read and written: m.V = m.V @ R.T turns it."""
        m = self.copy()
        for a, b in pairs or []:                         # in order: a later pair can recolour an earlier one's result
            m.d['colors'] = [b if c == a else c for c in m.d['colors']]
        return m

    def scaled(self, scale):
        """Vertices after a definition scale (xz, y) of 128ths, or an object scale (x, y, z)."""
        s = scale if len(scale) == 3 else (scale[0], scale[1], scale[0])
        return self.V * np.array(s) / 128

    @staticmethod
    def combine(parts):
        """The client's model_merge: one vertex per position over all parts, the first part's label wins."""
        parts = [p.d for p in parts]
        if len(parts) == 1:
            return Model(copy.deepcopy(parts[0]))
        prio, prios = 255, False
        for p in parts:
            if p['priorities'] is not None: prios = True
            else:
                if prio == 255: prio = p['priority']
                if prio != p['priority']: prios = True
        some = lambda k: any(p.get(k) is not None for p in parts)
        o = dict(format='skinned-extended', vertices=[], faces=[], colors=[], priority=prio, priorities=[] if prios else None,
                 vertex_skins=[], bone_weights=[] if some('bone_weights') else None, texture_types=[], texture_triangles=[], metadata=None)
        fill = dict(render_types=0, alpha=0, face_skins=0, face_flags=0, face_textures=-1)
        for k in fill: o[k] = [] if some(k) else None
        o['texture_coords'] = [] if some('texture_coords') else None
        at = {}
        def vert(p, i):
            k = tuple(int(v) for v in p['vertices'][i])
            if k not in at:
                at[k] = len(o['vertices']); o['vertices'].append(list(k))
                o['vertex_skins'].append(p['vertex_skins'][i] if p['vertex_skins'] is not None else 0)
                if o['bone_weights'] is not None:
                    o['bone_weights'].append(list(p['bone_weights'][i]) if p['bone_weights'] is not None else [])
            return at[k]
        for p in parts:
            off = len(o['texture_types'])
            for i, f in enumerate(p['faces']):
                o['faces'].append([vert(p, j) for j in f]); o['colors'].append(p['colors'][i])
                for k, dflt in fill.items():
                    if o[k] is not None: o[k].append(p[k][i] if p[k] is not None else dflt)
                if prios: o['priorities'].append(p['priorities'][i] if p['priorities'] is not None else p['priority'])
                if o['texture_coords'] is not None:
                    t = p['texture_coords'][i] if p['texture_coords'] is not None else -1
                    o['texture_coords'].append(-1 if t == -1 else t + off)
            for kind, tri in zip(p['texture_types'], p['texture_triangles']):
                o['texture_types'].append(kind)
                o['texture_triangles'].append([vert(p, j) for j in tri] if kind == 0 else [0, 0, 0])
        return Model(o)

    # ---- posing: the client's integer arithmetic, vectorised
    def posed(self, frame, base, origins=None):
        """Vertices (game units, int) after one classic frame, or one set of bone matrices of a weighted clip (base None). `origins` (a dict)
        collects each pivot used."""
        if base is None:
            from .codec.weighted import skin
            return np.round(skin(self.V, self.d['bone_weights'] or [], frame)).astype(np.int64) if self.d.get('bone_weights') else self.V.astype(np.int64)
        V = self.V.astype(np.int64); L = self.L
        idx = {l: np.flatnonzero(L == l) for l in set(L.tolist())}
        none = np.zeros(0, int)
        piv = np.zeros(3, np.int64)
        i32 = lambda x: ((x + 2**31) % 2**32) - 2**31
        for g, val in A.transforms(frame, base):
            kind = base['types'][g]
            ii = np.concatenate([idx.get(l, none) for l in base['labels'][g]] or [none])
            if kind == 0:
                piv = np.array(val, np.int64)
                if len(ii): piv = piv + np.trunc(V[ii].sum(0) / len(ii)).astype(np.int64)
                if origins is not None: origins[g] = piv.copy()
            elif kind == 1:
                np.add.at(V, ii, np.array(val, np.int64))
            elif kind == 2 and len(ii):
                P = V[ii] - piv
                for ax, (p, q) in ((2, (0, 1)), (0, (1, 2)), (1, (0, 2))):
                    a = (val[ax] & 255) * 8
                    if not a: continue
                    s, c = int(math.sin(a * 0.0030679615) * 65536), int(math.cos(a * 0.0030679615) * 65536)
                    x, y = P[:, p].copy(), P[:, q].copy()
                    if ax == 0: P[:, p], P[:, q] = i32(c * x - s * y) >> 16, i32(s * x + c * y) >> 16
                    else: P[:, p], P[:, q] = i32(s * y + c * x) >> 16, i32(c * y - s * x) >> 16
                V[ii] = P + piv
            elif kind == 3 and len(ii):
                V[ii] = np.trunc((V[ii] - piv) * np.array(val) / 128).astype(np.int64) + piv
        return V

    # ---- measures
    def facts(self, scale=(128, 128)):
        """The numbers a maker compares with real peers. Solid faces only: ground shadows and glows are left out."""
        d = self.solid(); F = self.F[d]; V = self.scaled(scale); C = self.C[d]
        if not len(F): return dict(tris=0)
        used = np.unique(F); P = V[used]
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); area = np.linalg.norm(n, axis=1) / 2
        ok = area > 0; N = n / np.maximum(1e-9, 2 * area)[:, None]
        key = {}; W = np.array([key.setdefault(tuple(v), len(key)) for v in V.round(3).tolist()])
        edges = defaultdict(list)
        for i, f in enumerate(W[F]):
            for a, b in ((0, 1), (1, 2), (2, 0)):
                if f[a] != f[b]: edges[tuple(sorted((f[a], f[b])))].append(i)
        par = list(range(len(F)))
        def find(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        ang, same = [], 0
        for fs in edges.values():
            for j in fs[1:]: par[find(fs[0])] = find(j)
            if len(fs) == 2:
                a, b = fs
                if ok[a] and ok[b]:
                    ang.append(math.degrees(math.acos(max(-1, min(1, float(N[a] @ N[b]))))))
                    same += C[a] == C[b]
        sh = Counter()
        for i in range(len(F)): sh[find(i)] += area[i]
        big = [s for s in sh.values() if s >= .01 * area.sum()]
        ang = np.array(ang or [0.])
        colour = Counter()
        for c, a in zip(C, area): colour[int(c)] += a
        top = colour.most_common(); cum, k = 0, 0
        for _, a in top:
            cum += a; k += 1
            if cum >= .9 * area.sum(): break
        light = (self.C[d] & 127)
        return dict(tris=int(len(F)), verts=int(len(used)), shells=len(sh), shells_1pct=len(big), largest_share=round(max(sh.values()) / area.sum(), 3),
                    open_edges=sum(len(f) == 1 for f in edges.values()), bad_edges=sum(len(f) > 2 for f in edges.values()),
                    height=round(float(-P[:, 1].min()), 1), width=round(float(np.ptp(P[:, 0])), 1), length=round(float(np.ptp(P[:, 2])), 1),
                    lowest=round(float(-P[:, 1].max()), 1), colours=len(colour), colours_90=k,
                    light_p10_50_90=[int(x) for x in _wq(light, area, (.1, .5, .9))],
                    fold_flat=round(float((ang < 2).mean()), 3), fold_soft=round(float(((ang >= 5) & (ang < 20)).mean()), 3),
                    fold_mid=round(float(((ang >= 20) & (ang < 50)).mean()), 3), fold_hard=round(float((ang >= 50).mean()), 3),
                    same_colour_edges=round(same / max(1, len(ang)), 3), flat_shaded=round(float(self.flat()[d].mean()), 3),
                    median_edge=round(float(np.median(np.linalg.norm(V[F[:, 0]] - V[F[:, 1]], axis=1))), 1))


def _wq(x, w, qs):
    o = np.argsort(x); c = np.cumsum(w[o]) / w.sum()
    return [x[o][min(len(x) - 1, np.searchsorted(c, q))] for q in qs]
