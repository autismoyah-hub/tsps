"""pull.py: box modelling as a script. One closed skin of polygons; every operation leaves it closed and one (checked after each).
Frame: x to the body's left (the picture's right from the front), y up, z to the back; the face looks to -z. Half a body lies on x >= 0:
its open side is a face like any other, named 'seam', whose points stay on x = 0; mirror() takes it away and joins the halves.
A place is (x, y, z). A face is a number, found by name, place or direction; most operations return the faces they made."""
import numpy as np, functools, itertools
A = lambda q: np.array(q, float)
class Torn(Exception): pass

def op(fn):
    @functools.wraps(fn)
    def run(self, *a, **k):
        self.deep += 1
        try: r = fn(self, *a, **k)
        finally: self.deep -= 1
        if not self.deep: self.ops += 1; self.check(fn.__name__)
        return r
    return run

class Skin:
    def __init__(self, ring, depth=None, seam=True, paint=0, joint='hips'):
        """A block: a ring of places and its other end (a second ring as long, or a vector). With seam, the ring's first and last lie on x = 0."""
        self.P, self.L, self.F, self.col, self.names, self.fold = [], [], {}, {}, {}, {}; self.n = self.deep = self.ops = self.holes = 0; self.paint, self.joint = paint, joint
        ring = [A(q) for q in ring]; far = [q + A(depth) for q in ring] if np.ndim(depth) == 1 else [A(q) for q in depth]; n = len(ring)
        if np.cross(ring[1] - ring[0], ring[2] - ring[1]) @ (far[0] - ring[0]) > 0: ring, far = ring[::-1], far[::-1]     # the near end looks away from the far one
        a, b = [self.point(q) for q in ring], [self.point(q) for q in far]; self.near, self.far = self.face(a), self.face(b[::-1])
        for i in range(n):
            j = (i + 1) % n; f = self.face([a[j], a[i], b[i], b[j]]); s = seam and all(abs(self.P[q][0]) < 1e-9 for q in self.F[f]); self.names[f] = {'seam'} if s else set()
        self.check('block')
    # ---- the small parts
    def point(self, q, joint=None): self.P.append(A(q)); self.L.append(joint or self.joint); return len(self.P) - 1
    def face(self, ids, like=None, names=()):
        f = self.n; self.n += 1; self.F[f] = list(ids); self.col[f] = self.paint if like is None else self.col[like]; self.names[f] = set(names) | (set() if like is None else self.names[like]); return f
    def drop(self, f): return self.F.pop(f), self.col.pop(f), self.names.pop(f), self.fold.pop(f, None)
    def edges(self): return {(a, b): f for f, p in self.F.items() for a, b in zip(p, p[1:] + p[:1])}
    def centre(self, f): return np.mean([self.P[i] for i in self.F[f]], 0)
    def normal(self, f, unit=True):
        p = [self.P[i] for i in self.F[f]]; n = sum((np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(p) - 1)), np.zeros(3)); return n / max(1e-9, np.linalg.norm(n)) if unit else n
    def check(self, who='check'):
        """Closed: each edge is walked once each way. One: all hangs together, and round each point runs one fan. Euler's number says how many holes go through."""
        e = {}
        for f, p in self.F.items():
            if len(set(p)) != len(p) or len(p) < 3: raise Torn(f'{who}: face {f} meets itself {p}')
            for q in zip(p, p[1:] + p[:1]):
                if q in e: raise Torn(f'{who}: edge {q} is walked twice the same way, near {self.P[q[0]].round()}')
                e[q] = f
        for a, b in e:
            if (b, a) not in e: raise Torn(f'{who}: open at edge {(a, b)}, near {self.P[a].round()}')
        star = {}
        for f, p in self.F.items():
            for i, q in enumerate(p): star.setdefault(q, {})[p[i - 1]] = p[(i + 1) % len(p)]
        for q, s in star.items():
            a = b = next(iter(s)); k = 0
            while True:
                b = s[b]; k += 1
                if b == a or k > len(s): break
            if k != len(s): raise Torn(f'{who}: two skins touch at point {q} {self.P[q].round()}')
        todo, seen = [next(iter(star))], set()
        while todo:
            q = todo.pop()
            if q not in seen: seen.add(q); todo += star[q]
        if len(seen) != len(star): raise Torn(f'{who}: the skin is in pieces')
        if len(star) - len(e) // 2 + len(self.F) != 2 - 2 * self.holes: raise Torn(f'{who}: {(2 - len(star) + len(e) // 2 - len(self.F)) / 2} holes, {self.holes} known')
    # ---- to find
    def __getitem__(self, n):
        """The one face called so (what became of it: the first, if it was cut); a name nobody has is an error and no neighbour."""
        r = self.named(n)
        if not r: raise Torn(f'no face is called {n}')
        return r[0]
    def named(self, *n): return [f for f in self.F if self.names[f] >= set(n)]
    def at(self, q, d=None, among=None):
        """The face whose middle lies nearest to a place, of those that look the way d."""
        k = [f for f in (self.F if among is None else among) if f in self.F and 'seam' not in self.names[f] and (d is None or self.normal(f) @ (A(d) / np.linalg.norm(d)) > .35)]; return min(k, key=lambda f: np.linalg.norm(self.centre(f) - A(q)))
    def look(self, d, more=.5, box=None, among=None):
        """All faces that look the way d (cosine more), with their middles in box = (low corner, high corner)."""
        d = A(d) / np.linalg.norm(d); return [f for f in (self.F if among is None else among) if f in self.F and 'seam' not in self.names[f] and self.normal(f) @ d > more and (box is None or (np.all(self.centre(f) >= box[0]) and np.all(self.centre(f) <= box[1])))]
    def pt(self, q, of=None): return min({i for f in ([of] if of is not None else self.F) for i in self.F[f]}, key=lambda i: np.linalg.norm(self.P[i] - A(q)))
    def edge(self, q, of=None):
        """The edge that passes nearest to a place, as two points (of a face, in that face's sense)."""
        def far(e): a, b = self.P[e[0]], self.P[e[1]]; t = np.clip((A(q) - a) @ (b - a) / max(1e-9, (b - a) @ (b - a)), 0, 1); return np.linalg.norm(a + t * (b - a) - A(q))
        s = [e for f in ([of] if of is not None else [f for f in self.F if 'seam' not in self.names[f]]) for e in zip(self.F[f], self.F[f][1:] + self.F[f][:1])]; return min(s, key=far)
    def rim(self, fs):
        """The one border of a group of faces, in their own sense."""
        s = {e for f in fs for e in zip(self.F[f], self.F[f][1:] + self.F[f][:1])}; nx = {}
        for a, b in s:
            if (b, a) not in s:
                if a in nx: raise Torn(f'the group touches itself at {self.P[a].round()}')
                nx[a] = b
        a = next(iter(nx)); r = [a]
        while nx[r[-1]] != a: r.append(nx[r[-1]])
        if len(r) != len(nx): raise Torn('the group has more than one border')
        return r
    # ---- walls between two rings; a = the old ring, b = the new, both in the sense of the face that is pulled
    def _walls(self, a, b, shut, like):
        w, n, m = [], len(a), len(b); add = lambda p: w.append(self.face(list(dict.fromkeys(p)), like)); g = lambda r, i: r[i % len(r)]
        if n == m: [add([a[i], g(a, i + 1), g(b, i + 1), b[i]]) for i in range(n if shut else n - 1)]; return w
        N, M = (n, m) if shut else (n - 1, m - 1); ca, cb = (np.mean([self.P[i] for i in r], 0) for r in (a, b)); d = lambda i, j: np.linalg.norm(self.P[g(a, i)] - ca - self.P[g(b, j)] + cb) + .01; best = {(0, 0): (0, None)}
        for i, j in itertools.product(range(N + 1), range(M + 1)):                                  # unequal rings: the walls with the shortest rungs
            c = [(best[q][0] + d(i, j), q) for q in ((i - 1, j - 1), (i - 1, j), (i, j - 1)) if q in best]
            if c: best[i, j] = min(c)
        q = (N, M)
        while best[q][1] is not None: p = best[q][1]; add([g(a, p[0]), g(a, q[0]), g(b, q[1]), g(b, p[1])]); q = p
        return w[::-1]
    def _seams(self, r):
        """A ring turned so that its part on the seam comes last: (points off the seam and the two on it, the seam face) or None."""
        e = self.edges(); s = [e[b, a] for a, b in zip(r, r[1:] + r[:1])]; on = ['seam' in self.names[f] for f in s]
        if not any(on): return None
        k = next(i for i in range(len(r)) if on[i - 1] and not on[i]); r, on, s = r[k:] + r[:k], on[k:] + on[:k], s[k:] + s[:k]; n = on.index(True); return r[:n + 1], r[n:] + r[:1], s[n]
    def _reseam(self, f, old, new):
        """In the seam face the way old (points, in the seam's sense) becomes new."""
        p = self.F[f]; k = p.index(old[0]); p = p[k:] + p[:k]; assert p[:len(old)] == old; self.F[f] = new + p[len(old):]
    # ---- the operations
    @op
    def pull(self, fs, to=None, by=(0, 0, 0), scale=1., turn=None, name=None, paint=None, joint=None, shift=None):
        """Pulls a face or a group out (or in). to: a ring of places for its new border, any number of them, begun anywhere; or by, scale (one number or
        one an axis), turn = (axis, degrees) about its middle. Returns the pulled faces (one with `to`). With a name the walls are called name.0, name.1 .., the end name.end: self['name.3']. The walls are in self.walls, at a seam in the order of `to`, else in the border's."""
        fs = [fs] if isinstance(fs, (int, np.integer)) else list(fs); self.joint = joint or self.joint; like = fs[0]; r = self.rim(fs); s = self._seams(r); a = s[0] if s else r
        if to is not None:
            to = [A(q) for q in to]; n, m = len(a), len(to); old = A([self.P[i] for i in a]); old = old - old.mean(0)
            def cost(t): t = A(t); t = t - t.mean(0); return sum(np.linalg.norm(old[i] - t[round(i * (m - 1) / max(1, n - 1)) if s else round(i * m / n) % m]) ** 2 for i in range(n))
            if s: back = to[::-1]; t = to if cost(to) <= cost(back) else back; assert abs(t[0][0]) + abs(t[-1][0]) < 1e-6, 'a ring at the seam begins and ends on x = 0'
            else: t = min((q[k:] + q[:k] for q in (to, to[::-1]) for k in range(m)), key=cost); t = t[(shift or 0) % m:] + t[:(shift or 0) % m]
            new = [self.point(q) for q in t]; caps = [new]
        else:
            ids = list(dict.fromkeys(i for f in fs for i in self.F[f])); c = np.mean([self.P[i] for i in r], 0); R = rot(*turn) if turn else np.eye(3); on = {i for i in ids if s and i in s[1]}; m = {}; c[0] = 0 if s else c[0]
            for i in ids: q = R @ ((self.P[i] - c) * scale) + c + A(by); q[0] = 0 if i in on else q[0]; m[i] = self.point(q)
            new = [m[i] for i in a]; caps = [[m[i] for i in self.F[f]] for f in fs]
        if s: mid = [] if to is not None else [m[i] for i in s[1][1:-1]]; self._reseam(s[2], s[1][::-1], [s[1][-1], new[0]] + mid[::-1] + [new[-1], s[1][0]])
        self.walls = self._walls(a, new, not s, like); self.walls = self.walls[::-1] if to is not None and s and t is not to else self.walls
        out = [self.face(p, like if to is not None else f) for p, f in zip(caps, fs)]; [self.drop(f) for f in fs]
        for f in out + self.walls:
            if name: self.names[f] = {q for q in self.names[f] if q == 'hollow'} | {name}
        if name: [self.names[f].add(f'{name}.{i}') for i, f in enumerate(self.walls)]; [self.names[f].add(name + '.end') for f in out]
        for f in out + self.walls:
            if paint is not None: self.col[f] = paint
        self.paint = self.paint if paint is None else paint; return out[0] if len(out) == 1 else out
    def limb(self, f, rings, **k):
        """Ring after ring; a ring may be (places, dict of what pull takes)."""
        for r in rings: r, o = r if isinstance(r, tuple) and isinstance(r[1], dict) else (r, {}); f = self.pull(f, to=r, **{**k, **o})
        return f
    def inset(self, fs, share=.3, **k): return self.pull(fs, scale=1 - share, **k)
    def sink(self, fs, depth, share=.3, paint=None):
        """A hollow: a smaller floor pushed in along the face's own direction; walls and floor take the paint and fold inwards."""
        g = [fs] if isinstance(fs, (int, np.integer)) else fs; n = sum(self.normal(f, False) for f in g); r = self.pull(fs, by=-n / np.linalg.norm(n) * depth, scale=1 - share, paint=paint, name='hollow'); self.fold.update({f: -1 for f in self.walls}); return r
    @op
    def tip(self, f, q, paint=None, joint=None, name=None):
        """The whole face runs out into one point: horn end, claw, tooth, tuft."""
        s = self._seams(self.F[f]); a = s[0] if s else self.F[f]; p = self.point(q, joint)
        if s: self.P[p][0] = 0; self._reseam(s[2], s[1][::-1], [s[1][-1], p, s[1][0]])
        w = [self.face([x, y, p], f, [name] if name else ()) for x, y in zip(a, a[1:] + ([] if s else a[:1]))]; self.drop(f)
        if paint is not None: self.col.update({x: paint for x in w})
        return w
    @op
    def tuft(self, f, e, q, deep=.4, paint=None, joint=None):
        """One point pulled out of the skin at an edge of a face: a third point is set into the face, the small triangle runs out to q (three faces)."""
        a, b = e if e in zip(self.F[f], self.F[f][1:] + self.F[f][:1]) else self.edge((self.P[e[0]] + self.P[e[1]]) / 2, f); m = (self.P[a] + self.P[b]) / 2; c = self.point(m + deep * (self.centre(f) - m), self.L[a]); k = self.F[f].index(a); t = self.face([a, b, c], f)
        self.F[f].insert(k + 1, c); return self.tip(t, q, paint, joint or self.L[a])
    @op
    def move(self, q, to=None, by=None, joint=None):
        """A point (its number, or the one nearest a place) set anew."""
        i = q if isinstance(q, (int, np.integer)) else self.pt(q); self.P[i] = A(to) if to is not None else self.P[i] + A(by); self.L[i] = joint or self.L[i]; return i
    @op
    def add(self, e, t=.5, to=None):
        """A new point on an edge, in both faces."""
        a, b = e; p = self.point(self.P[a] + t * (self.P[b] - self.P[a]) if to is None else to, self.L[a if t < .5 else b])
        for f in self.F.values():
            for x, y in ((a, b), (b, a)):
                if x in f and f[(f.index(x) + 1) % len(f)] == y: f.insert(f.index(x) + 1, p); break
        return p
    @op
    def split(self, f, a, b, via=()):
        """A face cut in two from a to b (points, or places: the corner there, else a new point on the edge), by way of new points inside it."""
        ids = []
        for q in (a, b):
            if not isinstance(q, (int, np.integer)):
                i = self.pt(q, f)
                if np.linalg.norm(self.P[i] - A(q)) > .5: i = self.add(self.edge(q, f), to=q)
                q = i
            ids.append(q)
        a, b = ids; v = [self.point(q, self.L[a]) for q in via]; p = self.F[f]; k = p.index(a); p = p[k:] + p[:k]; j = p.index(b); fold = self.fold.get(f); r = [self.face(p[:j + 1] + v[::-1], f), self.face(p[j:] + [a] + v, f)]; self.drop(f)
        if fold: self.fold.update({x: fold for x in r})
        return r
    @op
    def loop(self, e, t=.5, scale=1., by=(0, 0, 0)):
        """A ring cut round the body through the edge e, from quad to quad; a face that is no quad takes the new point and ends it. t: where on e."""
        ed = self.edges(); new, cut = {}, []
        def mid(a, b):
            if (b, a) in new: return new[b, a]
            if (a, b) not in new: new[a, b] = self.point(self.P[a] + t * (self.P[b] - self.P[a]), self.L[a if t < .5 else b])
            return new[a, b]
        mid(*e); done = False
        for s in ((e[1], e[0]), e):                                    # s: the edge as the next face walks it; its first point is on side b for one way, a for the other
            x = s; low = s[0] == e[0]
            while not done:
                f = ed[x]; p = self.F[f]
                if len(p) != 4 or 'seam' in self.names[f] or f in cut: break
                k = p.index(x[0]); p = p[k:] + p[:k]; y = (p[2], p[3]); near = (p[3], p[2]) if low else (p[2], p[3]); mid(*near); cut.append(f); x = (y[1], y[0]); done = set(x) == set(e)
        m = {**new, **{(b, a): i for (a, b), i in new.items()}}
        for f in list(self.F):
            p = self.F[f]; q = []
            for a, b in zip(p, p[1:] + p[:1]): q += [a] + ([m[a, b]] if (a, b) in m else [])
            if f in cut:
                at = [k for k, x in enumerate(q) if x in m.values()]
                if len(at) != 2: raise Torn('the loop runs into itself')
                i, j = at; self.face(q[i:j + 1], f); self.face(q[j:] + q[:i + 1], f); self.drop(f)
            elif len(q) > len(p): self.F[f] = q
        ids = list(new.values()); c = np.mean([self.P[i] for i in ids], 0)
        for i in ids: q = c + (self.P[i] - c) * scale + A(by); q[0] = 0 if abs(self.P[i][0]) < 1e-9 else q[0]; self.P[i] = q
        return ids
    @op
    def merge(self, fs):
        """A group becomes one face; points that lay inside it go."""
        f = self.face(self.rim(fs), fs[0]); [self.drop(x) for x in fs]; return f
    @op
    def weld(self, a, b):
        """The edge from a to b shrinks to b; what has no width goes."""
        for f in list(self.F):
            p = [b if i == a else i for i in self.F[f]]; p = [x for i, x in enumerate(p) if x != p[i - 1]]
            if len(p) < 3: self.drop(f)
            else: self.F[f] = p
        return b
    @op
    def bridge(self, f, g):
        """Two faces go and a tunnel (or a handle) runs from the border of one to that of the other."""
        a, b = self.F[f], self.F[g][::-1]; m = len(b); c = A([self.P[i] for i in a]); w = lambda k: sum(np.linalg.norm(c[i] - self.P[b[(k + round(i * m / len(a))) % m]]) for i in range(len(a))); k = min(range(m), key=w); self.walls = self._walls(a, b[k:] + b[:k], True, f); self.drop(f); self.drop(g); self.holes += 1; return self.walls
    @op
    def mirror(self):
        """The half and its like, joined along the seam; joints and names that end in _l get their _r."""
        r = lambda s: s[:-2] + '_r' if s.endswith('_l') else s; on = {i for f in self.named('seam') for i in self.F[f]}; [self.drop(f) for f in self.named('seam')]; m = {}
        for i in {i for p in self.F.values() for i in p}:
            if i in on: self.P[i][0] = 0; m[i] = i
            else: m[i] = self.point(self.P[i] * [-1, 1, 1], r(self.L[i]))
        for f in list(self.F): g = self.face([m[i] for i in self.F[f]][::-1], f); self.names[g] = {r(s) for s in self.names[f]}; self.fold[g] = self.fold.get(f, 0)
        self.holes *= 2
    # ---- paint
    def dye(self, fs, c): self.col.update({f: c for f in ([fs] if isinstance(fs, (int, np.integer)) else fs)})
    def byplane(self, d, c, more=.6, of=None, among=None): """Faces that look the way d take paint c (only those now painted `of`)."""; self.dye([f for f in self.look(d, more, among=among) if of is None or self.col[f] == of], c)
    def hollows(self, turn=20.):
        """Faces that lie lower than what surrounds them: over all their edges they fold inwards, on the mean by more than `turn` degrees."""
        e = self.edges(); r = []
        for f, p in self.F.items():
            w = s = 0
            for g, a, b in [(e[b, a], a, b) for a, b in zip(p, p[1:] + p[:1]) if 'seam' not in self.names[e[b, a]]]: n, k = self.normal(f), self.normal(g); l = np.linalg.norm(self.P[a] - self.P[b]); w += l; s += l * np.degrees(np.arccos(np.clip(n @ k, -1, 1))) * np.sign((self.centre(g) - self.centre(f)) @ n)
            if w and s / w > turn and 'seam' not in self.names[f]: r.append(f)
        return r
    # ---- the end
    def tris(self):
        """Triangles of whole numbers. Of all ways to cut a face the one with short cuts whose triangles all look as the face looks; `fold` +1 raises the
        ridge, -1 lays the valley, else a face that is not flat bulges a little."""
        ids = sorted({i for p in self.F.values() for i in p}); m = {i: k for k, i in enumerate(ids)}; used = set(self.edges()); P = {i: np.rint(self.P[i]) for i in ids}; T, C = [], []
        for f, p in self.F.items():
            n, N = len(p), self.normal(f); k = self.fold.get(f) or 0; size = np.linalg.norm(self.normal(f, False)) + 1; mid = self.centre(f); best = {}
            def cost(i, j, l): u, v, w = P[p[i]], P[p[j]], P[p[l]]; c = np.cross(v - u, w - u); a = np.linalg.norm(c); return (50 if a < 1e-6 or c @ N < .15 * a else 0) + (500 if (i, l) != (0, n - 1) and (p[i], p[l]) in used else 0) + a * (1 - c @ N / max(a, 1e-6)) / size + (np.linalg.norm(u - w) ** 2) / size * .25 - (.2 + 9 * k if k >= 0 else -9) * ((u - mid) @ c) / size ** 1.5
            for d in range(2, n):
                for i in range(n - d): best[i, i + d] = min((best.get((i, j), (0,))[0] + best.get((j, i + d), (0,))[0] + cost(i, j, i + d), j) for j in range(i + 1, i + d))
            todo = [(0, n - 1)]
            while todo:
                i, l = todo.pop()
                if l - i > 1: used |= {(p[i], p[l]), (p[l], p[i])}; j = best[i, l][1]; T.append([m[p[i]], m[p[j]], m[p[l]]]); C.append(self.col[f]); todo += [(i, j), (j, l)]
        return A([P[i] for i in ids]).astype(int), np.array(T), np.array(C), [self.L[i] for i in ids]
    def through(self, *more, deep=1.):
        """Does the skin (with other skins) pass through itself? All pairs of triangles without a common point, an edge of one through the other by more than `deep` at both ends:
        {(joint, joint): [how many, a place]}, the most first."""
        V, T, L, n = [], [], [], 0
        for s in (self, *more): v, t, _, l = s.tris(); V.append(v); T.append(t + n); L += l; n += len(v)
        V, T = np.vstack(V).astype(float), np.vstack(T); X = V[T]; lo, hi = X.min(1), X.max(1); N = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        i, j = np.nonzero(np.all((lo[:, None] < hi[None]) & (lo[None] < hi[:, None]), 2)); k = (i != j) & ~(T[i][:, :, None] == T[j][:, None]).any((1, 2)); i, j = i[k], j[k]; out = {}
        for a in range(3):                                                                     # each edge of i against the plane, then the inside, of j
            p, q = X[i, a], X[i, (a + 1) % 3]; dp, dq = ((p - X[j, 0]) * N[j]).sum(1), ((q - X[j, 0]) * N[j]).sum(1); w = np.nonzero((dp * dq < 0) & (np.minimum(abs(dp), abs(dq)) > deep))[0]; c = p[w] + (q[w] - p[w]) * (dp[w] / (dp[w] - dq[w]))[:, None]; Y = X[j[w]]
            ins = np.all([(np.cross(Y[:, (b + 1) % 3] - Y[:, b], c - Y[:, b]) * N[j[w]]).sum(1) > 0 for b in range(3)], 0)
            for u, m in zip(w[ins], c[ins]): o = out.setdefault(tuple(sorted((L[T[i[u], 0]], L[T[j[u], 0]]))), [0, m.round()]); o[0] += 1
        return dict(sorted(out.items(), key=lambda z: -z[1][0]))
    def save(self, path, joints, height=None, more=()):
        """The kit's model.bin: feet on y = 0, y down, joints = the list of labels in order (1, 2, ..). more: other skins, pieces of their own (a belt)."""
        from osrskit.model import Model
        ys = [self.P[i][1] for p in self.F.values() for i in p]; k = height / (max(ys) - min(ys)) if height else 1.; V, T, C, L, n = [], [], [], [], 0
        for s in (self, *more):
            for i in {i for p in s.F.values() for i in p}: s.P[i] = (s.P[i] - [0, min(ys), 0]) * k
            v, t, c, l = s.tris(); V.append(v); T.append(t + n); C.append(c); L += l; n += len(v)
        V, T, C = np.vstack(V), np.vstack(T), np.concatenate(C); m = Model.new((V * [1, -1, 1]).tolist(), T[:, ::-1].tolist(), C.tolist(), [joints.index(q) + 1 for q in L]); m.save(path); return V, T, C, L

def rot(axis, deg):
    x, y, z = A(axis) / np.linalg.norm(axis); K = A([[0, -z, y], [z, 0, -x], [-y, x, 0]]); a = np.radians(deg); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def ring(c, w, d, n=6, axis=(0, 1, 0), first=0., side=(1, 0, 0)):
    """n places round c: w the half width along side, d the half depth across it, in the plane the axis stands on; first = where the first corner stands (degrees)."""
    a = A(axis) / np.linalg.norm(axis); s = A(side) - a * (A(side) @ a); s /= np.linalg.norm(s); t = np.cross(a, s); return [A(c) + s * w * np.cos(q) + t * d * np.sin(q) for q in np.radians(first) + np.arange(n) * 2 * np.pi / n]
