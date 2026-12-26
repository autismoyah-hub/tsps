"""A faceted sculpt (.glb) straight down to a game's body, mended by hand, bound to joints.
    from facet import Body
    B = Body('sculpt.glb', 112, 900, weight=lambda p: ..)     height, faces; weight(points) -> how finely to cut there (1; 2 at a face, .5 on a shell). Kept in cache/ beside the script
    B.paints({'slate': ((92, 94, 98), hsl(..)), ..})          name: (its colour in the sculpt, rgb 0-255; the game's paint). Every face the nearest, then borders calmed
    B = Body.start('m.bin', 112)                              OR: begin from a body that is reduced already; prints its paints. Then B.repaint({'slate': (printed number, hsl(..)), ..})
    B.pick(lambda c, n: ..)                                   faces by middle c = (x, up, back) and outward direction n -> indices.  B.paint(faces, 'slate')
    B.move(at, to) | B.move(at, by=(x,y,z), reach=0)          the nearest point moves (reach: its neighbours with it, fading out)
    B.eye(at, facing, 'black', wide, high)                    a flat almond of two faces cut INTO the skin at that place
    B.cut(faces) ; B.close()                                  take faces out; close every hole with a flat lid
    B.slivers() ; B.weld(d) (shuts seams between pieces)                                   long thin faces collapsed
    B.bind(R, limbs)                                          as Sculpt.bind of the kit: {joint: [(from, to, thickness), ..]}
    m = B.model(R)                                            -> kit Model (weighted: R.soften(m, 2) after it)
    strut(R, B.skin(), 'walk', ..)                         for the kit's calls that want a skin
    B.look('x.png')                                           four sides with edges, near by with box=(x0, x1, low, high)"""
import sys, os, pickle, hashlib, numpy as np
sys.path[:0] = [p for p in (os.environ.get('KIT'), os.environ.get('PYLIB')) if p]          # PYLIB: where fast_simplification lies; only cutting a sculpt down needs it
from osrskit.sculptmesh import Sculpt, _geom, _pairs, _parts, lab
from osrskit import colour, sheet
from osrskit.colour import hsl
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
class Body(Sculpt):
    def __init__(s, glb, height, faces, weight=None, agg=5, key=''):
        p = os.path.join('cache', hashlib.md5(f'{os.path.abspath(glb)}{height}'.encode()).hexdigest()[:8] + '.pkl'); os.makedirs('cache', exist_ok=True)
        if os.path.exists(p): V, F, C = pickle.load(open(p, 'rb'))
        else: S = Sculpt(glb, height); V, F, C = np.asarray(S.V, float), np.asarray(S.F), np.asarray(S.rgb, float); pickle.dump((V, F, C), open(p, 'wb'))
        import fast_simplification as fs
        s.V, s.F, s.rgb = V, F, C; W = V / height
        if weight is not None:                                       # space is stretched where fineness is wanted: solved as a height field over a few passes is too dear; faces are cut twice instead
            c = V[F].mean(1); w = np.clip(weight(c), .2, 6); hot = w > 1.01; cold = w < .99
        v, f = fs.simplify(W.astype(np.float32), np.ascontiguousarray(F.astype(np.int32)), target_count=int(faces * (3 if weight is not None else 1)), agg=agg); v = np.asarray(v, float) * height; f = np.asarray(f)
        if weight is not None: v, f = s._more(v, f, faces, weight)
        s.v, s.f = v, f; s._clean(); s._sample(); s.mats = {}; s.names = []
        print(len(s.f), 'faces', len(set(_parts(s.f).tolist())), 'pieces', np.ptp(s.v, 0).round())
    @classmethod
    def start(cls, path, height):
        from osrskit.model import Model
        from collections import Counter
        s = cls.__new__(cls); m = Model.load(path); s.v = np.asarray(m.V, float) * [1, -1, 1]; s.v *= height / np.ptp(s.v[:, 1]); s.v -= [(s.v[:, 0].max() + s.v[:, 0].min()) / 2, s.v[:, 1].min(), (s.v[:, 2].max() + s.v[:, 2].min()) / 2]
        s.f = np.asarray(m.F)[:, [0, 2, 1]]; C = np.asarray(m.C).tolist(); a = _geom(s.v, s.f)[2]; n = sorted(set(C), key=lambda c: -sum(a[i] for i, q in enumerate(C) if q == c)); s.names = [str(c) for c in n]; s.mats = {str(c): dict(ramp=[c], seed=(0, 0, 0)) for c in n}; s.k = np.array([n.index(c) for c in C]); s._clean(); s.col = np.array([colour.rgb(int(c)) for c in s.colours()], float)
        for c in n: i = np.array(C) == c; print(f'paint {c} = hsl({c >> 10}, {c >> 7 & 7}, {c & 127}) {a[i].sum() / a.sum():.0%}')
        print(len(s.f), 'faces', np.ptp(s.v, 0).round()); return s
    def repaint(s, mats):
        old = list(s.names); new = list(mats); at = {str(c): new.index(n) for n, (c, _) in mats.items()}; miss = [o for o in old if o not in at]
        for o in miss: at[o] = 0
        s.k = np.array([at[old[k]] for k in s.k]); s.names = new; s.mats = {n: dict(ramp=[int(p)], seed=(0, 0, 0)) for n, (_, p) in mats.items()}; print('not named, given to the first:', miss) if miss else None; return s
    @staticmethod
    def _more(v, f, faces, weight):
        """edge by edge, the cheapest first (quadrics times the weight of the place) down to `faces`"""
        import heapq
        v = v.copy(); n = len(v); Q = np.zeros((n, 4, 4)); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; N = np.cross(b - a, c - a); A = np.linalg.norm(N, axis=1); ok = A > 1e-9; f = f[ok]; N = N[ok] / A[ok][:, None]; A = A[ok]; P = np.c_[N, -(N * v[f[:, 0]]).sum(1)]; K = P[:, :, None] * P[:, None, :] * A[:, None, None]
        for k in range(3): np.add.at(Q, f[:, k], K)
        w = np.clip(weight(v), .1, 12) ** 2; T = [set() for _ in range(n)]; F = {i: list(map(int, t)) for i, t in enumerate(f)}
        for i, t in F.items(): [T[q].add(i) for q in t]
        ver = [0] * n; nb = lambda i: {q for t in T[i] for q in F[t]} - {i}
        def cost(i, j):
            q = Q[i] + Q[j]; best = None
            try: x = np.linalg.solve(q[:3, :3] + 1e-3 * np.trace(q[:3, :3]) * np.eye(3), -q[:3, 3] + 1e-3 * np.trace(q[:3, :3]) * (v[i] + v[j]) / 2)
            except np.linalg.LinAlgError: x = (v[i] + v[j]) / 2
            L = np.linalg.norm(v[i] - v[j])
            if np.linalg.norm(x - (v[i] + v[j]) / 2) > 1.5 * L: x = (v[i] + v[j]) / 2
            h = np.r_[x, 1]; return max(0, h @ q @ h) * max(w[i], w[j]) + 1e-4 * L * L * max(w[i], w[j]), x
        H = []
        for i in range(n):
            for j in nb(i):
                if i < j: c_, x = cost(i, j); H.append((c_, i, j, 0, 0, tuple(x)))
        heapq.heapify(H)
        while len(F) > faces and H:
            c_, i, j, vi, vj, x = heapq.heappop(H)
            if ver[i] != vi or ver[j] != vj or not T[i] or not T[j]: continue
            if len(nb(i) & nb(j)) != 2: continue
            x = np.array(x); bad = False
            for t in (T[i] ^ T[j]):
                p = [v[q] for q in F[t]]; r = [x if q in (i, j) else v[q] for q in F[t]]; n0 = np.cross(p[1] - p[0], p[2] - p[0]); n1 = np.cross(r[1] - r[0], r[2] - r[0]); m = np.linalg.norm(n0) * np.linalg.norm(n1)
                if m < 1e-9 or n0 @ n1 < .35 * m: bad = True; break
            if bad: continue
            for t in list(T[i] & T[j]): [T[q].discard(t) for q in F[t]]; del F[t]
            for t in list(T[j]): F[t] = [i if q == j else q for q in F[t]]; T[i].add(t)
            T[j] = set(); v[i] = x; Q[i] += Q[j]; w[i] = max(w[i], w[j]); ver[i] += 1; ver[j] += 1
            for q in nb(i): a_, b_ = (i, q) if i < q else (q, i); c_, y = cost(a_, b_); heapq.heappush(H, (c_, a_, b_, ver[a_], ver[b_], tuple(y)))
        return v, np.array(list(F.values()))
    def _clean(s):
        q, i = np.unique(np.round(s.v, 2), axis=0, return_inverse=True); f = i.reshape(-1)[s.f]; ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); s.keep_ = ok; f = f[ok]; u = np.unique(f); r = np.full(len(q), -1); r[u] = np.arange(len(u)); s.v, s.f = q[u], r[f]
        for n in ('k',):
            if hasattr(s, n): setattr(s, n, getattr(s, n)[ok])
    def _sample(s):
        c, N, _ = _geom(s.v, s.f); c0, N0, _ = _geom(s.V, s.F); j = cKDTree(np.hstack((c0, N0 * 6))).query(np.hstack((c, N * 6)), k=25)[1]; s.col = np.median(s.rgb[j], 1)
    def paints(s, mats, calm=3, light=.55):
        s.mats = {n: dict(ramp=[int(p)], seed=c) for n, (c, p) in mats.items()}; s.names = list(mats); L = lab(s.col) * [light, 1, 1]; S = lab(np.array([m[0] for m in mats.values()], float)) * [light, 1, 1]; D = np.linalg.norm(L[:, None] - S[None], axis=2); s.k = D.argmin(1); a, b, ea, eb = _pairs(s.f); w = np.linalg.norm(s.v[ea] - s.v[eb], axis=1)
        for _ in range(calm):
            V = np.zeros((len(s.f), len(s.names))); np.add.at(V, (a, s.k[b]), w); np.add.at(V, (b, s.k[a]), w); V /= np.maximum(V.sum(1, keepdims=True), 1e-9); s.k = (D / 14 - 1.2 * V).argmin(1)
        ar = _geom(s.v, s.f)[2]; print({n: f'{ar[s.k == i].sum() / ar.sum():.0%}' for i, n in enumerate(s.names)}); return s
    def pick(s, f): c, N, _ = _geom(s.v, s.f); return [i for i in range(len(s.f)) if f(c[i], N[i])]
    def paint(s, faces, name): s.k[np.asarray(faces, int)] = s.names.index(name); return s
    def near(s, at): return int(np.linalg.norm(s.v - np.array(at, float), axis=1).argmin())
    def move(s, at, to=None, by=None, reach=0):
        i = s.near(at); d = np.array(to, float) - s.v[i] if to is not None else np.array(by, float)
        if reach: w = np.clip(1 - np.linalg.norm(s.v - s.v[i], axis=1) / reach, 0, 1); s.v = s.v + (w * w * (3 - 2 * w))[:, None] * d
        else: s.v[i] += d
        return s
    def cut(s, faces): k = np.ones(len(s.f), bool); k[np.asarray(faces, int)] = False; s.f, s.k = s.f[k], s.k[k]; return s
    def add(s, pts, faces, name):
        n = len(s.v); s.v = np.vstack((s.v, np.array(pts, float))); s.f = np.vstack((s.f, np.array(faces) + n)); s.k = np.r_[s.k, np.full(len(faces), s.names.index(name))]; return s
    def tri(s, a, b, c, name): s.f = np.vstack((s.f, [[a, b, c]])); s.k = np.r_[s.k, s.names.index(name)]; return s
    def close(s, name=None):
        E = {}
        for i, t in enumerate(s.f):
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): E[(int(a), int(b))] = i
        nx = {}
        for (a, b), i in E.items():
            if (b, a) not in E: nx.setdefault(b, []).append((a, i))
        n = 0
        while nx:
            st = next(iter(nx)); loop = [st]; k = None
            while True:
                if loop[-1] not in nx: break
                q, k = nx[loop[-1]].pop()
                if not nx[loop[-1]]: del nx[loop[-1]]
                if q == st: break
                loop.append(q)
                if len(loop) > 400: break
            if len(loop) >= 3:
                n += 1; nm = name or s.names[s.k[k]] if k is not None else s.names[0]
                while len(loop) > 3:                                   # ears, the sharpest corner first
                    P = s.v[loop]; a, c = np.roll(P, 1, 0), np.roll(P, -1, 0); L = np.linalg.norm(a - c, axis=1); i = int(L.argmin()); s.tri(loop[i - 1], loop[i], loop[(i + 1) % len(loop)], nm); loop.pop(i)
                s.tri(*loop, nm)
        print('closed', n, 'holes'); s._clean(); return s
    def slivers(s, thin=.09, short=None, rounds=60):
        """the short edge of each needle drawn together where nothing turns over"""
        for _ in range(rounds):
            P = s.v[s.f]; E = np.stack([np.linalg.norm(P[:, i] - P[:, (i + 1) % 3], axis=1) for i in range(3)], 1); A = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); q = A / np.maximum(E.max(1) ** 2, 1e-9); done = 0
            for t in np.argsort(q):
                if q[t] > thin: break
                e = int(E[t].argmin()); i, j = int(s.f[t][e]), int(s.f[t][(e + 1) % 3]); m = (s.v[i] + s.v[j]) / 2; T = ((s.f == i) | (s.f == j)); one = T.sum(1) == 1; r = s.f[one]; p0 = s.v[r]; p1 = p0.copy(); p1[T[one]] = m; n0 = np.cross(p0[:, 1] - p0[:, 0], p0[:, 2] - p0[:, 0]); n1 = np.cross(p1[:, 1] - p1[:, 0], p1[:, 2] - p1[:, 0]); d = (n0 * n1).sum(1) / np.maximum(np.linalg.norm(n0, axis=1) * np.linalg.norm(n1, axis=1), 1e-9); big = np.linalg.norm(n0, axis=1) > 2
                if (d[big] < .3).any(): continue
                s.v[i] = m; s.v[j] = m; done = 1; break
            if not done: break
            s._clean()
        print('after slivers', len(s.f)); return s
    def eye(s, at, facing, name, wide=6, high=4, slant=0, out=.6):
        """two faces laid flush on the skin (a sunk almond wants a finer skin than this has)"""
        d = np.array(facing, float); d /= np.linalg.norm(d); u = np.cross([0, 1, 0], d); u /= np.linalg.norm(u); w = np.cross(d, u); t = np.radians(slant); u, w = u * np.cos(t) + w * np.sin(t), w * np.cos(t) - u * np.sin(t); c, N, _ = _geom(s.v, s.f)
        def on(p):                                                      # along the facing onto the skin
            best = None
            for i in np.flatnonzero((N @ d > .1) & (np.linalg.norm(c - p, axis=1) < 60)):
                n = N[i]; h = ((s.v[s.f[i][0]] - p) @ n) / (d @ n); q = p + d * h; a, b, e = s.v[s.f[i]]; m = np.linalg.lstsq(np.c_[b - a, e - a], q - a, rcond=None)[0]
                if m[0] > -.02 and m[1] > -.02 and m.sum() < 1.02 and (best is None or h > best): best = h
            return p + d * ((best if best is not None else 0) + out)
        p = np.array(at, float); P = [on(p + x * u * wide / 2 + y * w * high / 2) for x, y in ((-1, 0), (0, -1), (1, 0), (0, 1))]; g = np.cross(P[1] - P[0], P[2] - P[0]) @ d > 0; return s.add(P, [(0, 1, 2), (0, 2, 3)] if g else [(0, 2, 1), (0, 3, 2)], name)
    def weld(s, d=1.5):
        """points nearer than d to each other become one: shuts the seams between the sculpt's pieces"""
        for a, b in sorted(cKDTree(s.v).query_pairs(d), key=lambda q: np.linalg.norm(s.v[q[0]] - s.v[q[1]])): s.v[b] = s.v[a]
        s._clean(); print('welded', len(s.f)); return s
    def skin(s):
        """after model(R): what the kit's walk and blow want of a skin (strut, strike, onto, R.low): points and labels only"""
        from types import SimpleNamespace as N
        return N(P=[tuple(int(x) for x in q) for q in s.v], L=list(s.joint), F=[tuple(int(x) for x in t) for t in s.f], loops=[], _at={})
    def colours(s): return np.array([s.mats[s.names[k]]['ramp'][0] for k in s.k])
    def model(s, R=None, skin=None):
        s.v = np.round(s.v); s._clean(); s.tone = np.zeros(len(s.f), int)
        if R is not None: s.joint = s._lab[cKDTree(s._labv).query(s.v)[1]].tolist()
        return s.finish(R, skin)
    def bind(s, R, limbs, **kw): Sculpt.bind(s, R, limbs, **kw); s._labv, s._lab = s.v.copy(), np.array(s.joint); return s
    def where(s, cols=None): return s
    def look(s, out, edges=True, box=None, turns=((0, 8), (90, 8), (180, 8), (35, 18)), px=640, joints=False):
        W = Image.new('RGB', (len(turns) * px, px), (92, 96, 104)); r = max(np.ptp(s.v[:, 0]), np.ptp(s.v[:, 2]), np.ptp(s.v[:, 1])) * .56; mid = (s.v.max(0) + s.v.min(0)) / 2; L = np.array([-.4, .75, -.55]) / 1.013
        if box is not None: mid = np.array(box[:3], float); r = box[3]
        kk = px / 2 / r; col = np.array([colour.rgb(int(c)) for c in s.colours()], float) if len(s.mats) else s.col
        if joints: J = sorted(set(s.joint)); pal = np.array([colour.rgb(hsl((i * 23) % 64, 6, 40 + 20 * (i % 3))) for i in range(len(J))], float); col = np.array([pal[J.index(s.joint[t[0]])] for t in s.f])
        for i, (a, b) in enumerate(turns):
            P = sheet.turned(s.v - mid, a, b); T = P[s.f]; N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; im = Image.new('RGB', (px, px), (92, 96, 104)); d = ImageDraw.Draw(im); g = s.sign(); G = np.cross(s.v[s.f[:, 1]] - s.v[s.f[:, 0]], s.v[s.f[:, 2]] - s.v[s.f[:, 0]]) * g; G /= np.linalg.norm(G, axis=1, keepdims=True) + 1e-9
            for f in np.argsort(-T[:, :, 2].mean(1)):
                if N[f, 2] * g < -1e-4: q = tuple(int(x) for x in np.clip(255 * (col[f] / 255) ** .8 * (.6 + .5 * max(0, G[f] @ L)), 0, 255)); d.polygon([((x + r) * kk, (r - y) * kk) for x, y in T[f][:, :2]], fill=q, outline=(18, 18, 22) if edges else q)
            W.paste(im, (i * px, 0))
        W.save(out); return s
    def sign(s):
        c, N, a = _geom(s.v, s.f); return 1. if ((c * N).sum(1) * a).sum() > 0 else -1.
