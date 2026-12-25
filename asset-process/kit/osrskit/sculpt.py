"""Build one welded skin by hand, the way the best graded bodies were built: closed cross-sections along the body, limbs
drawn out of openings in it, every face given its colour as it is made.

Author space: (x, up, back). x across (+x is the creature's own left when it faces you... check on the first picture),
up from the floor, back toward the tail: THE HEAD POINTS TO NEGATIVE BACK. Whole units; a tile is 128, a player about 190 tall.

    s = Skin()
    s.part('body', label='chest')
    a = s.cut([(0, 83, -25), (9, 80, -29), (14, 64, -31), (5, 54, -31), (0, 54, -38)])   # ridge, down the +x side, keel
    b = s.cut([...]); s.between(a, b, [honey, straw, straw, white], skip=(2,))           # one colour per strip from the ridge
    for sd in (1, -1):                                                                   # skip leaves the opening for a limb
        o = s.opening(sd, [a, b], 2); r = s.ring((sd*17, 60, -25), 9, 12, len(o)); s.bridge(o, r, straw) ...
    model = s.finish({'chest': 1, ...})
"""
import math
from collections import Counter, defaultdict
import numpy as np
from .model import Model


class Skin:
    def __init__(self):
        self.P, self.L, self.F, self.C, self.part_of, self.flat, self.alpha = [], [], [], [], [], [], []
        self._at, self._part, self._label, self._flat = {}, 'body', None, 0
        self.pri, self._pri = [], 0
        self.glows, self._glow, self._glowed = {}, None, {}; self.loops = []          # loops: the rings and sections as they were made, for skeleton.wear

    # ---- state
    def part(self, name, label=None, flat=False, priority=0):
        """Everything made from now on belongs to this part (for paint and counts) and moves with this label."""
        self._part, self._label, self._flat, self._pri = name, label if label is not None else name, int(flat), priority
        return self

    def glow(self, name=None, alpha=250):
        """Faces from now on carry a face label and stand at this alpha (250: not seen until a clip fades them in; 0: solid until it fades them out). None ends it.
        Then R.fade(name, [s.glows[name]]) and key 'name.fade': -1 shows them.
        A whole creature that fades as it dies: s.glow('body', 0) before its first face, and 'body.fade': 1 at the end of the death. A second sheet of bright panes a unit proud of the dark ones is a light that comes on."""
        self._glow = None if name is None else (self.glows.setdefault(name, len(self.glows) + 1), alpha + (alpha % 8 == 6)); return self

    # ---- points
    def v(self, x, up, back, label=None, new=False):
        """A vertex on whole units. The same place gives the same vertex (that is what welds a skin); new=True forces a second."""
        p = (round(x), round(up), round(back))
        if p in self._at and not new: return self._at[p]
        self.P.append(p); self.L.append(label if label is not None else self._label)
        self._at.setdefault(p, len(self.P) - 1)
        return len(self.P) - 1

    def pts(self, rows, label=None): return [self.v(*r, label=label) for r in rows]

    def cut(self, half, label=None):
        """A closed section from half a profile: first point on the ridge, last on the keel, x >= 0. The other side is mirrored.
        A first or last point with x > 0 gives a flat ridge or keel. Order: ridge, down +x, keel, up -x."""
        a = [self.v(x, u, b, label) for x, u, b in half]
        z = [self.v(-x, u, b, label) for x, u, b in reversed(half) if x != 0]
        self.loops.append(a + z); return a + z

    def ring(self, c, rx, ry, n, axis='up', turn=0., label=None, shape=None, across=None):
        """n points round a centre. axis: what the limb runs along: 'up' (legs), 'back' (body, snout), 'x' (arm out to the side), or a
        direction vector. rx is the half-width across, ry the half-depth. turn in degrees rotates the first point.
        shape(k, angle) -> (rx factor, ry factor) lets one side bulge.
        across: the direction rx is measured in. Say it for every slanted axis: left alone it is x, but flips to back when the axis comes within 26 degrees of x, and width and depth change places."""
        w = {'up': (0, 1, 0), 'back': (0, 0, 1), 'x': (1, 0, 0)}.get(axis, axis) if isinstance(axis, str) else axis
        w = np.array(w, float); w /= np.linalg.norm(w)
        u = np.array(across, float) if across is not None else np.array([1., 0, 0]) if abs(w[0]) < .9 else np.array([0, 0, 1.])
        u -= w * (u @ w); u /= np.linalg.norm(u); q = np.cross(w, u)
        out = []
        for k in range(n):
            t = math.tau * k / n + math.radians(turn); fx, fy = shape(k, t) if shape else (1, 1)
            out.append(self.v(*(np.array(c, float) + u * rx * fx * math.cos(t) + q * ry * fy * math.sin(t)), label=label))
        self.loops.append(out); return out

    def relabel(self, ids, label):
        for i in ids: self.L[i] = label
        return ids

    def move(self, ids, x=0, up=0, back=0):
        for i in ids if hasattr(ids, '__iter__') else [ids]:
            p = self.P[i]; self._at.pop(p, None); self.P[i] = q = (round(p[0] + x), round(p[1] + up), round(p[2] + back)); self._at.setdefault(q, i)

    def graft(self, *parts, onto=None, near=10):
        """Weld pieces that were made on their own (fin, horn, ear, finger, tuft, plate) into the skin they stand in: where an edge of the piece goes through
        the skin both get the same vertex there, what was hidden inside is taken away, and the light runs across the join as it does on a real model, where 6
        creatures in 10 are ONE piece. Call it last, before R.pins and finish. onto: names of the parts that are the skin; default the biggest piece. The root
        then moves with the skin (its label), the rest of the piece with its own. Not for what must come off or fall. near: a root that only touches, or stands
        this far off the skin, is taken down to it. -> how many pieces were welded; it names those it could not."""
        from scipy.spatial import Delaunay
        P = [np.array(p, float) for p in self.P]; key = {}; W = [key.setdefault(tuple(p), i) for i, p in enumerate(self.P)]; up = set(getattr(self, '_up', ())); live = [i for i in range(len(self.F)) if i not in up]; E = defaultdict(list)
        for i in live:
            f = self.F[i]
            for k in range(3): E[frozenset((W[f[k]], W[f[(k + 1) % 3]]))].append(i)
        root = {i: i for i in live}
        def find(i):
            while root[i] != i: root[i] = root[root[i]]; i = root[i]
            return i
        for x in E.values():
            for j in x[1:]: root[find(x[0])] = find(j)
        piece = defaultdict(list); [piece[find(i)].append(i) for i in live]; size = lambda q: sum(np.linalg.norm(np.cross(P[self.F[i][1]] - P[self.F[i][0]], P[self.F[i][2]] - P[self.F[i][0]])) for i in q)
        body = [i for q in piece.values() if self.part_of[q[0]] in onto for i in q] if onto else max(piece.values(), key=size); T = np.array([[P[v] for v in self.F[i]] for i in body]); holes = defaultdict(list); gone, done, lost = set(), 0, []
        turned = self._oriented(); o = [turned[i] for i in body]; To = np.array([[P[v] for v in f] for f in o])
        def inside(x):
            """Winding number: right for a skin with an open mouth too."""
            a, b, c = To[:, 0] - x, To[:, 1] - x, To[:, 2] - x; la, lb, lc = (np.linalg.norm(v, axis=1) for v in (a, b, c))
            return np.arctan2((a * np.cross(b, c)).sum(1), la * lb * lc + (a * b).sum(1) * lc + (b * c).sum(1) * la + (c * a).sum(1) * lb).sum() / (2 * np.pi) > .5
        def through(a, b):
            """Where the edge from a (inside) to b goes out of the skin: (face, point)."""
            d = b - a; e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; h = np.cross(d, e2); det = (e1 * h).sum(1); ok = abs(det) > 1e-9; inv = 1 / np.where(ok, det, 1); q = a - T[:, 0]; u = (q * h).sum(1) * inv; r = np.cross(q, e1); v = (r @ d) * inv; t = (e2 * r).sum(1) * inv
            hit = np.flatnonzero(ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t >= 0) & (t <= 1)); return (int(hit[np.argmax(t[hit])]), a + d * t[hit].max()) if len(hit) else None
        def onto_skin(x):
            """The nearest point of the skin: (face, point, distance)."""
            n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]; h = ((x - T[:, 0]) * n).sum(1); best = None
            for k in np.argsort(abs(h) + 1e6 * (np.linalg.norm(T.mean(1) - x, axis=1) > 200))[:60]:
                b = self._bary(T[k], x - h[k] * n[k]); b = np.clip(b, 0, None); b /= b.sum(); y = b @ T[k]; g = np.linalg.norm(y - x)
                if best is None or g < best[2]: best = int(k), y, g
            return best
        for q in piece.values():
            if self.part_of[q[0]] not in parts or q[0] in set(body): continue
            vs = sorted({v for i in q for v in self.F[i]}); In = {v for v in vs if inside(P[v])}; link = defaultdict(set)
            for i in q:
                f = self.F[i]
                for k in range(3): link[f[k]].add(f[(k + 1) % 3]); link[f[(k + 1) % 3]].add(f[k])
            put = {}
            for v in In:
                x = [w for w in (through(P[v], P[u]) for u in link[v] if u not in In) if w]
                if x: put[v] = min(x, key=lambda w: np.linalg.norm(w[1] - P[v]))
            if not put:                                                              # it stands on the skin and does not go in
                c = [(v, onto_skin(P[v])) for v in vs]; put = {v: w[:2] for v, w in c if w[2] < near}; put = {} if len(put) > .6 * len(vs) else put
            if len(put) < 2: lost.append(self.part_of[q[0]]); continue
            for v, (k, x) in put.items(): holes[body[k]].append((v, x))
            gone |= {i for i in q if all(v in In or v in put for v in self.F[i])}; done += 1
        same = {}; add = []
        for i, pts in holes.items():
            f = self.F[i]; A = np.array([P[v] for v in f]); keep = []
            for v, x in pts:
                b = self._bary(A, x); near_ = [k for k in range(3) if np.linalg.norm(A[k] - x) < 3 or b[k] > .94]
                if near_: same[v] = f[near_[0]]; continue
                b = np.clip(b, .05, None); b /= b.sum(); x = tuple(int(round(c)) for c in b @ A); twin = [w for w in keep if self.P[w] == x]
                if twin: same[v] = twin[0]; continue
                self.P[v] = x; self.L[v] = self.L[f[int(np.argmax(b))]]; keep.append(v)
            if not keep: continue
            ids = list(f) + keep; Q = np.array([self.P[v] for v in ids], float); e = Q[1] - Q[0]; e /= np.linalg.norm(e); n = np.cross(e, Q[2] - Q[0]); n /= np.linalg.norm(n); xy = np.stack([(Q - Q[0]) @ e, (Q - Q[0]) @ np.cross(n, e)], 1)
            add += [(i, [ids[k] for k in t]) for t in Delaunay(xy).simplices if abs(np.cross(np.append(xy[t[1]] - xy[t[0]], 0), np.append(xy[t[2]] - xy[t[0]], 0))[2]) > .5]; gone.add(i)
        keep = [i for i in range(len(self.F)) if i not in gone]; rows = [(i, list(self.F[i])) for i in keep] + add; F, src = [], []
        for i, f in rows:
            f = tuple(same.get(v, v) for v in f)
            if len(set(f)) == 3: F.append(f); src.append(i)
        for k in ('C', 'part_of', 'flat', 'alpha', 'pri'): x = getattr(self, k); setattr(self, k, [x[i] for i in src])
        self.F = F; self._glowed = {n: self._glowed[i] for n, i in enumerate(src) if i in self._glowed}
        if up: self._up = type(self._up)(n for n, i in enumerate(src) if i in up)
        print(f'grafted {done} pieces' + (f'; could not reach the skin with {dict(Counter(lost))}' if lost else '')); return done

    @staticmethod
    def _bary(A, x):
        a, b, c = A[1] - A[0], A[2] - A[0], x - A[0]; d = np.array([[a @ a, a @ b], [a @ b, b @ b]]); u = np.linalg.lstsq(d, np.array([c @ a, c @ b]), rcond=None)[0]; return np.array([1 - u.sum(), *u])

    # ---- faces
    def tri(self, a, b, c, col, alpha=0):
        if len({a, b, c}) < 3: return
        if self._glow and alpha not in (0, 255) and self._glow[1] and self._glow[0] not in getattr(self, '_said', set()): self._said = getattr(self, '_said', set()) | {self._glow[0]}; print(f'glow: faces of {self._part} with an alpha of their own are NOT in this glow and will not fade with it: give no alpha')
        if self._glow and alpha != 255 and (not alpha or not self._glow[1]): self._glowed[len(self.F)] = self._glow[0]; alpha = alpha or self._glow[1]
        self.F.append((a, b, c)); self.C.append(int(col)); self.part_of.append(self._part); self.flat.append(self._flat); self.alpha.append(alpha); self.pri.append(self._pri)

    def quad(self, a, b, c, d, col, turn=0):
        """Four corners in order. turn=1 cuts it along the other diagonal: choose the diagonal that keeps the ridge you want."""
        if turn: a, b, c, d = b, c, d, a
        self.tri(a, b, c, col); self.tri(c, d, a, col)

    def between(self, A, B, col, skip=(), turn=None, both=True):
        """Skin between two sections of the same count. col: one colour, a list of colours from the ridge down (mirrored when both),
        or f(k). skip: strips left open (counted from the ridge; both sides when both)."""
        n = len(A); assert n == len(B), f'{n} against {len(B)} points: use bridge'
        for k in range(n):
            m = min(k, n - 1 - k) if both else k
            if m in skip: continue
            c = col(k) if callable(col) else col[m % len(col)] if isinstance(col, (list, tuple)) else col
            j = (k + 1) % n; self.quad(A[k], A[j], B[j], B[k], c, (k % 2) if turn is None else turn)

    def opening(self, side, cuts, strip, strips=1):
        """The loop round the hole left by skip=(strip,...) between two or more neighbouring cuts. side 1 = +x, -1 = -x."""
        n = len(cuts[0]); at = lambda c, k: c[k if side > 0 else (n - k) % n]
        top = [at(c, strip) for c in cuts]; bot = [at(c, strip + strips) for c in cuts]
        far = [at(cuts[-1], strip + i) for i in range(1, strips)]; near = [at(cuts[0], strip + i) for i in range(1, strips)]
        return top + far + bot[::-1] + near[::-1]

    def bridge(self, A, B, col, centre=None):
        """Skin between two loops of any counts, matched by angle about their own centres (never by nearest point, which folds)."""
        P = np.array(self.P, float); a, b = P[A], P[B]; ca, cb = a.mean(0), b.mean(0)
        w = cb - ca
        n = np.linalg.svd(a - ca)[2][2]
        if abs(n @ w) < 1e-6 and np.linalg.norm(w) > 1e-6: n = w                    # two loops in one plane (the lip of a bell, a washer) keep their own normal
        n = n / np.linalg.norm(n) * (1 if n @ w >= 0 else -1)
        u = np.cross(n, [0, 1, 0]); u = u if np.linalg.norm(u) > .2 else np.cross(n, [0, 0, 1]); u /= np.linalg.norm(u); q = np.cross(n, u)
        ang = lambda X, c: np.unwrap(np.arctan2((X - c) @ q, (X - c) @ u))
        def order(loop, X, c):
            t = ang(X, c); s = np.sign(t[-1] - t[0]) or 1
            return (loop, X) if s > 0 else (loop[::-1], X[::-1])
        A, a = order(list(A), a, ca); B, b = order(list(B), b, cb)
        ta = np.arctan2((a - ca) @ q, (a - ca) @ u); tb = np.arctan2((b - cb) @ q, (b - cb) @ u)
        j0 = int(np.argmin(np.abs(np.angle(np.exp(1j * (tb - ta[0]))))))
        B = B[j0:] + B[:j0]; tb = np.r_[tb[j0:], tb[:j0]]
        fa = np.unwrap(np.r_[ta, ta[0]]); fb = np.unwrap(np.r_[tb, tb[0]]); fb += round((fa[0] - fb[0]) / math.tau) * math.tau
        fa[-1] = fa[0] + math.tau; fb[-1] = fb[0] + math.tau
        i = j = k = 0; na, nb = len(A), len(B)
        while i < na or j < nb:
            c = col(k) if callable(col) else col[k % len(col)] if isinstance(col, (list, tuple)) else col
            if j >= nb or (i < na and (fa[i] + fa[i + 1]) / 2 <= (fb[j] + fb[j + 1]) / 2):
                self.tri(A[i], A[(i + 1) % na], B[j % nb], c); i += 1
            else:
                self.tri(A[i % na], B[(j + 1) % nb], B[j], c); j += 1
            k += 1

    def fan(self, loop, tip, col):
        """Close a loop to one point (tail tip, claw, horn, snout). tip: a vertex id or (x, up, back). A new tip moves with the loop it closes when that loop
        is all on one label, whatever part is set now: a tail tip left on the head's label tears the skin across the whole body."""
        own = {self.L[i] for i in loop}; t = tip if isinstance(tip, (int, np.integer)) else self.v(*tip, label=own.pop() if len(own) == 1 else None)
        for i in range(len(loop)):
            c = col(i) if callable(col) else col[i % len(col)] if isinstance(col, (list, tuple)) else col
            self.tri(loop[i - 1], loop[i], t, c)
        return t

    def cap(self, loop, col):
        """Close a loop flat, without a centre point (soles, blunt ends). A loop closed by nothing else is seen from one side only: a disc needs `cap` AND `fan`, or `sheet`."""
        lo, hi, side = 0, len(loop) - 1, 0
        while hi - lo > 1:
            if side: self.tri(loop[lo], loop[hi - 1], loop[hi], col); hi -= 1
            else: self.tri(loop[lo], loop[lo + 1], loop[hi], col); lo += 1
            side ^= 1

    def tube(self, rings, col, close='cap'):
        """Skin through a list of loops (counts may differ). col: a colour, or one per segment. close: how the last ends: cap | fan | None."""
        for i, (a, b) in enumerate(zip(rings, rings[1:])):
            c = col[i] if isinstance(col, (list, tuple)) else col; X, Y = (np.array([self.P[v] for v in r], float) for r in (a, b)); w = Y.mean(0) - X.mean(0); run = [float(np.cross(Q - Q.mean(0), np.roll(Q, -1, 0) - Q.mean(0)).sum(0) @ w) for Q in (X, Y)]
            if len(a) == len(b) and run[0] * run[1] < 0: print(f'TWISTED: in {self._part} ring {i + 1} runs the other way round than ring {i}, so the skin between them turns inside out: point both axes the same way along the limb')
            (self.between(a, b, c, both=False) if len(a) == len(b) and not callable(c) else self.bridge(a, b, c))
        if close == 'cap': self.cap(rings[-1], col[-1] if isinstance(col, (list, tuple)) else col)

    def limb(self, path, col, ridge=(0, 0, -1), sides=6, crest=.28, hollow=.14, stagger=True, labels=None, start=None, end='cap', exact=True, inset=.16, shade=6):
        """An arm, leg, neck, tail or finger cut like a real one and not like a pipe. path: [(point, half width across, half depth), ...] and ONLY where the form
        changes: root, the thick of the muscle a third of the way down, just above the joint, the joint, the thick of the next part, wrist. Never at even
        distances. A long bare shaft between two rings is right: that is one decided plane.
        A fourth number in a place of the path is a LEDGE: how far below it the mass ends, drawn in by `inset` and painted `shade` darker. Deltoid, biceps, forearm,
        thigh and calf of the real ones all end so; without it one swelling runs into the next.
        sides: one number, or one for each ring. A slim beast's shank has FOUR (a diamond with a corner forward), its thigh 6 to 8, a man's arm 6.
        ridge: the direction a crest runs down the limb (the shin, the outside of a forearm); the point there stands out by `crest`, its neighbours lie in by
        `hollow`, so one side is lit and one in shade. stagger: every second ring is turned half a step, and the edges zigzag like muscle; False where the limb is
        armour or bone. col: a colour, one per segment, or f(segment, k) (k counts round from the crest, mirrored on the other side of the body). labels: one per ring. start: a loop to grow out of (an
        opening in the body, or `hole`); else the root is left open. exact: the half width is what the front view shows and the half depth what the side view shows, wherever
        the ridge lies (it used to be measured from the ridge, so an arm with its ridge outside came out with the two changed over, and six sides 13 to 25% too narrow). -> the rings"""
        P = [np.array(p[0], float) for p in path]; g = np.array(ridge, float); n = len(path); N = list(sides) if isinstance(sides, (list, tuple)) else [sides] * n; stagger = stagger and len(set(N)) == 1; R = []; own = []; low = []; hand = -1 if exact and np.mean([x[0] for x in P]) < -.5 else 1          # a limb on the other side is the mirror of this one, paint and all
        assert len(N) == n, f'{len(N)} counts of sides for {n} rings'
        for i, (p, rx, ry, *lip) in enumerate(path):
            w = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]; w = w / np.linalg.norm(w); f = g - w * (g @ w); f = f / max(1e-9, np.linalg.norm(f)); a = np.cross(w, f); odd = stagger and i % 2; m = N[i]; q = []; rf, ra = ry, rx; A, B = f, a; turn = 0.
            if exact: A = np.array([0, 0, -1.]) if abs(w[2]) < .9 else np.array([0, 1., 0]); A -= w * (A @ w); A /= np.linalg.norm(A); B = np.cross(w, A); turn = math.atan2(f @ B, f @ A)      # width and depth as the front and the side see them, wherever the ridge lies
            for k in range(m):
                t = math.tau * (k + (.5 if odd else 0)) / m; out = 1 + (crest if not odd and k == 0 else -hollow if m > 4 and k in ((0, m - 1) if odd else (1, m - 1)) else 0) * (1 if 0 < i else .4); q.append([out * math.cos(t * hand + turn), out * math.sin(t * hand + turn)])
            q = np.array(q)
            if exact: lo, hi = q.min(0), q.max(0); q = (q - (lo + hi) / 2) * 2 / (hi - lo)
            for d, z in ((0, 1), *(((lip[0], 1 - inset),) if lip and lip[0] else ())):
                R.append([self.v(*(P[i] + w * d + (A * rf * x + B * ra * y) * z), label=labels[i] if labels else None) for x, y in q]); own.append(i); low.append(z < 1)
        c = lambda i: (lambda k: col(i, k)) if callable(col) else col[min(i, len(col) - 1)] if isinstance(col, (list, tuple)) else col
        dark = lambda x: (x & ~127) | max(2, (x & 127) - shade)
        if start: self.bridge(start, R[0], c(0) if not callable(c(0)) else col(0, 0))
        for i, (a, b) in enumerate(zip(R, R[1:])):
            q = own[i] + bool(start); x = c(q); y = (lambda k: x(k) if callable(x) else x); m = len(a)
            if len(b) != m:
                at = len(self.F); self.bridge(a, b, 0); A = [np.array(self.P[v], float) for v in a]; ca = np.mean(A, 0); w = np.mean([self.P[v] for v in b], 0) - ca; w /= np.linalg.norm(w); f = g - w * (g @ w); f /= max(1e-9, np.linalg.norm(f)); o = np.cross(w, f)
                for z in range(at, len(self.F)): d = np.mean([self.P[v] for v in self.F[z]], 0) - ca; self.C[z] = int(y(int(round(hand * math.atan2(d @ o, d @ f) / math.tau * m)) % m))
                continue
            for k in range(m):                             # an antiprism: each side is two long triangles that lean, not a square
                j = (k + 1) % m
                if low[i + 1]: self.quad(a[k], a[j], b[j], b[k], dark(y(k)), k % 2)
                elif not stagger: self.quad(a[k], a[j], b[j], b[k], y(k), k % 2)
                elif own[i] % 2 == 0: self.tri(a[k], a[j], b[k], y(k)); self.tri(a[j], b[j], b[k], y(k))
                else: self.tri(a[k], b[j], b[k], y(k)); self.tri(a[k], a[j], b[j], y(k))
        if end not in ('cap', None, False, 'open', '', 'none'): print(f'FAULT limb(end={end!r}) leaves the end OPEN: "cap" closes it flat; for a point use end=None and s.fan(R[-1], tip, col) on the rings it returns')
        if end == 'cap': self.cap(R[-1], c(n)(0) if callable(c(n)) else c(n))
        self.loops += R; return R

    def leg(self, kind, *way, **how):
        """A REAL leg by its name: hoof | paw | claw | insect | bird (profiles in osrskit/legs.py, read off 48 plain animals). Four or five corners all the way up, long single planes from joint to
        joint, a knee and a fetlock wider than the bone, no rings. `limb` stays for arms, necks, tails and for what no animal has.
          way: where it leaves the belly and where it stands, (x, up, back) each: s.leg('hoof', (24,112,-50), (22,0,-52)); insect and claw stand out, and need hip, KNEE, foot.
          start: the loop to grow out of (`opening`, `hole`). hind=True: the hock bends back, the thigh is deep. thick: 1 is a deer or a cat, 1.5 a cow, 2 a hippo.
          col: the hide; back: its back strip (default the same); foot: hoof, claw, pads; sole; skin: a bird's bare shank. labels: one, (thigh, shank, foot), or f(share of the leg from the sole).
          bends: (knee, ankle) as shares from the sole, where a skeleton that is there already bends: (.54, .17); a knee beside its joint tears open.
          form='edge': a hoofed leg with its corner in front (cow, goat) and not a flat one (deer, antelope). toes: degrees from straight ahead, for claw, bird, insect; on a paw (default none, as a cat's) nails in the colour of `sole`: toes=(-14, 0, 14). -> its rings from the belly down"""
        from .legs import build; return build(self, kind, *way, **how)

    # ---- grown out of the skin that is there: the newer real creatures are one piece, horns, ears, spikes and fingers with it
    def _drop(self, ids):
        """Take faces out; everything that counts faces by number is counted anew."""
        ids = set(ids); keep = [i for i in range(len(self.F)) if i not in ids]; to = {o: n for n, o in enumerate(keep)}
        for k in ('F', 'C', 'part_of', 'flat', 'alpha', 'pri'): setattr(self, k, [getattr(self, k)[i] for i in keep])
        self._glowed = {to[i]: v for i, v in self._glowed.items() if i in to}
        if hasattr(self, '_up'): self._up = {to[i] for i in self._up if i in to}

    def _round(self, v, faces=None):
        """The closed loop of vertices round vertex v, or None where the skin does not close round it. -> (loop, faces)"""
        fs = [i for i, f in enumerate(self.F) if v in f] if faces is None else faces; nx = defaultdict(list)
        for i in fs: a, b = (x for x in self.F[i] if x != v); nx[a].append(b); nx[b].append(a)
        if len(fs) < 3 or any(len(x) != 2 for x in nx.values()): return None
        loop = [next(iter(nx))]; last = None
        while True:
            n = nx[loop[-1]]; q = n[0] if n[0] != last else n[1]; last = loop[-1]
            if q == loop[0]: break
            loop.append(q)
        return (loop, fs) if len(loop) == len(fs) else None

    def hole(self, at, size=None, part=None, sides=6):
        """Open the skin round the vertex nearest to `at` and give back the loop, to draw a horn, ear, finger, tail or leg out of: s.limb(path, col, start=s.hole((22,475,-76), 9)).
        size: the half width of the opening; the skin between it and the faces that met there keeps its own paint. Without it the hole is as big as those faces."""
        use = {i for k, f in enumerate(self.F) for i in f if part is None or self.part_of[k] == part}; v = min(use, key=lambda i: math.dist(self.P[i], at)); r = self._round(v)
        if r is None: raise ValueError(f'the skin does not close round {self.P[v]}: choose a place inside it')
        loop, fs = r; F = self._oriented(); n = np.zeros(3); C, keep, lit = self.C[fs[0]], self._part, self._glowed.get(fs[0]); name, label = self.part_of[fs[0]], self.L[v]
        for k in fs: a, b, c = (np.array(self.P[q], float) for q in F[k]); n += np.cross(b - a, c - a)
        self._drop(fs)
        if size is None: return loop
        self._part = name; g, self._glow = self._glow, None; n0 = len(self.F); q = self.ring(self.P[v] if math.dist(self.P[v], at) > 3 * size else at, size, size, sides, axis=tuple(n / np.linalg.norm(n)), label=label); self.bridge(loop, q, C)
        if lit is not None: self._glowed.update({k: lit for k in range(n0, len(self.F))})
        self._part, self._glow = keep, g; return q

    def spike(self, at, tip, col=None, side=None, part=None):
        """A point of a mane, a spur, a tuft, a tooth of a ragged hem, pulled out of the skin itself: the two faces at the edge nearest to `at` become four that meet at the tip.
        Two faces more, and nothing stuck on. col: default the colour that was there; side: a second tone for the half that lies lower."""
        E = defaultdict(list); [E[frozenset((f[k], f[k - 1]))].append(i) for i, f in enumerate(self.F) if part is None or self.part_of[i] == part for k in range(3)]
        e = min((e for e, v in E.items() if len(v) == 2), key=lambda e: math.dist(np.mean([self.P[i] for i in e], 0), at)); i, j = E[e]; a, b = e; c, d = (next(x for x in self.F[k] if x not in e) for k in (i, j)); C, keep = self.C[i], self._part; self._part = self.part_of[i]
        g, lit = self._glow, self._glowed.get(i); self._glow = None; label = self.L[a]; self._drop((i, j)); n0 = len(self.F); t = self.v(*tip, label=label, new=True); mid = np.mean([self.P[x][1] for x in (a, b, c, d)])
        for x, y in ((a, c), (c, b), (b, d), (d, a)): self.tri(x, y, t, side if side is not None and (self.P[x][1] + self.P[y][1]) / 2 < mid else C if col is None else col)
        if lit is not None: self._glowed.update({k: lit for k in range(n0, len(self.F))})
        self._part, self._glow = keep, g; return t

    def mass(self, at, up=4, dip=1.5, reach=.55, part=None, skip=()):
        """A muscle under a plain hide: shoulder, haunch, point of the hip, breast. The vertex nearest to `at` rises by `up` out of the skin and a second ring round it, `reach` of the way to its
        neighbours, lies `dip` in: a hub of seven to nine faces that catch the light, as the newer real animals have at shoulder and rump, and no line of paint. Call it before `knit`, `pins` and `finish`,
        once for each side. skip: every how-many-th spoke stays whole (2 = every second), so that the mass runs out into the flank there. -> the vertex"""
        use = {i for k, f in enumerate(self.F) for i in f if part is None or self.part_of[k] == part}; v = min(use, key=lambda i: math.dist(self.P[i], at)); r = self._round(v); assert r, 'the skin is not closed round that place'
        loop, fs = r; P = lambda i: np.array(self.P[i], float); n = sum((np.cross(P(self.F[i][1]) - P(self.F[i][0]), P(self.F[i][2]) - P(self.F[i][0])) for i in fs), np.zeros(3)); n /= max(1e-9, np.linalg.norm(n)); mid = np.mean([P(i) for i in range(len(self.P))], 0)
        own = np.mean([P(i) for i in loop], 0); n = n if n @ (P(v) - own + (own - mid) * .2) > 0 else -n; look = {frozenset(self.F[i]): i for i in fs}; self.move(v, *(n * up)); c = P(v); m = []
        for k, i in enumerate(loop):
            q = c + (P(i) - c) * reach - n * (up * (1 - reach) * .8 + dip); m.append(None if skip and k % skip == 0 else self.v(*q, label=self.L[v] if reach < .6 else self.L[i], new=True))
        for k in range(len(loop)):
            a, b, x, y = loop[k], loop[(k + 1) % len(loop)], m[k], m[(k + 1) % len(loop)]; i = look[frozenset((v, a, b))]; f = self.F[i]; s = 1 if (f.index(b) - f.index(a)) % 3 == 1 else -1; keep = (self._part, self._label, self._flat, self._pri); self._part, self._flat, self._pri = self.part_of[i], self.flat[i], self.pri[i]
            T = [(v, x if x is not None else a, y if y is not None else b)] + ([(x, a, b)] if x is not None else []) + ([(x if x is not None else a, b, y)] if y is not None else []); col, al = self.C[i], self.alpha[i]
            for j, (p, q_, w) in enumerate(T):
                g = (p, q_, w) if s > 0 else (p, w, q_)
                if j == 0: self.F[i] = g
                else: self.tri(*g, col, al)
            self._part, self._label, self._flat, self._pri = keep
        return v

    def slit(self, a, b, width, col, deep=1.5, part=None):
        """A wound, a scar, a closed eye, a crack or a mouth line CUT INTO the skin: the edge that runs nearest from `a` to `b` opens into two faces of `col`, `width` across at the
        middle and `deep` in. Four faces more. A `decal` laid over a swelling skin sinks in and breaks up; this cannot. -> the two new vertices"""
        E = defaultdict(list); [E[frozenset((f[k], f[k - 1]))].append(i) for i, f in enumerate(self.F) if part is None or self.part_of[i] == part for k in range(3)]
        away = lambda e: min(math.dist(self.P[x], a) + math.dist(self.P[y], b) for x, y in (tuple(e), tuple(e)[::-1])); e = min((e for e, v in E.items() if len(v) == 2), key=away); i, j = E[e]; u, v = e
        A, B = (np.array(self.P[x], float) for x in (u, v)); m = (A + B) / 2; keep, C, D = self._part, self.C[i], self.C[j]; self._part = self.part_of[i]; g, lit = self._glow, self._glowed.get(i); self._glow = None; label = self.L[u]; n = np.zeros(3); F = self._oriented()
        for k in (i, j): x, y, z = (np.array(self.P[q], float) for q in F[k]); n += np.cross(y - x, z - x)
        n /= max(1e-9, np.linalg.norm(n)); q = []; ends = []
        for k in (i, j):
            c = next(x for x in self.F[k] if x not in e); w = np.array(self.P[c], float) - m; d = (B - A) / np.linalg.norm(B - A); w -= d * (w @ d); w /= np.linalg.norm(w); ends.append(c); q.append(self.v(*(m + w * width / 2 - n * deep), label=label, new=True))
        self._drop((i, j)); n0 = len(self.F)
        for c, x, k in ((ends[0], q[0], C), (ends[1], q[1], D)): self.tri(u, c, x, k); self.tri(x, c, v, k)
        self.tri(u, q[0], q[1], col); self.tri(q[0], v, q[1], col)
        if lit is not None: self._glowed.update({k: lit for k in range(n0, len(self.F))})
        self._part, self._glow = keep, g; return q

    def crack(self, way, col, face, lift=1.6):
        """A crack on a big hard form (bell, shell, statue): way = [((x, up, back), width), ...] from its wide end to its thin one, laid on the facets as a zigzag. face: the way the
        surface looks, or f(place). Five to nine points, each turn 30 to 70 degrees. `slit` opens an edge of the skin and makes wide black shards on large facets."""
        for (p, w), (q, v) in zip(way, way[1:]):
            p, q = np.array(p, float), np.array(q, float); n = np.array(face((p + q) / 2) if callable(face) else face, float); s = np.cross(q - p, n); s /= max(1e-9, np.linalg.norm(s)); self.decal([tuple(p - s * w / 2), tuple(p + s * w / 2), tuple(q + s * v / 2), tuple(q - s * v / 2)], col, tuple(n), lift=lift)

    def knit(self, part=None, tol=1.5, only=None, most=9, spare=()):
        """Take out the vertices the form does not need, both sides alike, and close each gap in a fan. Sections and rings leave a lattice of equal quads, a ring where only
        one side needed it; real skins have few vertices on a flat flank, hubs where a mass swells, and spend the faces on the head. tol: how far, in units, the skin may
        move where a vertex goes. Vertices where paint, part or joint change stay, and so does the ridge and the keel. spare: places (x, up, back, radius) to leave alone. -> faces saved"""
        names = None if part is None else {part} if isinstance(part, str) else set(part); start = len(self.F)
        def far(p, T):
            best = 1e9
            for a, b, c in T:
                n = np.cross(b - a, c - a); l = np.linalg.norm(n)
                if l < 1e-6: continue
                n /= l; q = p - n * ((p - a) @ n); s = [np.cross(y - x, q - x) @ n for x, y in ((a, b), (b, c), (c, a))]
                if min(s) >= -1e-6: best = min(best, abs((p - a) @ n)); continue
                for x, y in ((a, b), (b, c), (c, a)): u = np.clip((p - x) @ (y - x) / max(1e-9, (y - x) @ (y - x)), 0, 1); best = min(best, np.linalg.norm(p - x - (y - x) * u))
            return best
        while True:
            P = np.array(self.P, float); by = defaultdict(list); [by[v].append(i) for i, f in enumerate(self.F) for v in f]; edges = {frozenset((f[k], f[k - 1])) for f in self.F for k in range(3)}; val = {v: len(x) for v, x in by.items()}; here = {self.P[v]: v for v in by}; F = self._oriented(); cand = []
            def plan(v):
                r = self._round(v, by[v])
                if r is None or len(r[0]) > most: return None
                loop, fs = r; i = fs[0]
                if any((self.C[k], self.part_of[k], self.flat[k], self.alpha[k], self.pri[k]) != (self.C[i], self.part_of[i], self.flat[i], self.alpha[i], self.pri[i]) for k in fs) or any(self.L[x] != self.L[v] for x in loop): return None
                n = np.zeros(3)
                for k in fs: a, b, c = P[list(F[k])]; n += np.cross(b - a, c - a)
                n /= max(1e-9, np.linalg.norm(n)); f = F[fs[0]]; k = f.index(v); a, b = f[(k + 1) % 3], f[(k + 2) % 3]
                if loop[(loop.index(a) + 1) % len(loop)] != b: loop = loop[::-1]
                best = None
                for h in range(len(loop)):
                    q = loop[h:] + loop[:h]; T = [(q[0], q[m], q[m + 1]) for m in range(1, len(q) - 1)]
                    if val[q[0]] + len(q) - 4 > most or any(frozenset((q[0], x)) in edges for x in q[2:-1]): continue
                    N = [np.cross(P[b] - P[a], P[c] - P[a]) for a, b, c in T]; l = [np.linalg.norm(x) for x in N]
                    if min(l) < 2 or min(x @ n / y for x, y in zip(N, l)) < .5: continue
                    thin = min(y / max(np.linalg.norm(P[x] - P[z]) ** 2 for x in t for z in t) for t, y in zip(T, l))
                    if thin < .12: continue
                    d = far(P[v], [P[list(t)] for t in T])
                    if best is None or d - thin < best[0]: best = (d - thin, d, T)
                return best and (best[1], best[2], fs, loop)
            for v, x in by.items():
                p = self.P[v]
                if p[0] <= 0 or (names is not None and self.part_of[x[0]] not in names) or (only is not None and self.C[x[0]] not in only) or any(math.dist(p, q[:3]) < q[3] for q in spare): continue
                w = here.get((-p[0], p[1], p[2])); a = plan(v)
                if a is None or a[0] > tol: continue
                b = plan(w) if w is not None else None
                if w is not None and (b is None or b[0] > tol * 1.3 or set(a[2]) & set(b[2])): continue
                cand.append((a[0], v, w, a, b))
            if not cand: break
            busy, gone, add = set(), set(), []
            for _, v, w, a, b in sorted(cand, key=lambda c: c[0]):
                two = [x for x in (a, b) if x]
                if any(set(x[3]) & busy for x in two): continue
                for x in two: busy |= set(x[3]); gone |= set(x[2]); add += [(t, x[2][0]) for t in x[1]]
            old = [(t, self.C[i], self.part_of[i], self.flat[i], self.alpha[i], self.pri[i], self._glowed.get(i)) for t, i in add]; self._drop(gone)
            for t, c, pt, fl, al, pr, gl in old:
                if gl is not None: self._glowed[len(self.F)] = gl
                self.F.append(t); self.C.append(c); self.part_of.append(pt); self.flat.append(fl); self.alpha.append(al); self.pri.append(pr)
        return start - len(self.F)

    def halve(self, longest=40, bulge=.7, spare=()):
        """Halve the edges of the finished skin that are longer than `longest`, along the skin's own curve, so that broad planes turn softly as on the real ones. One pass;
        an edge is split for both its faces or for neither: no T-joints. bulge: 0 leaves the middle on the straight edge, 1 puts it where the corners' normals ask.
        spare: parts left alone (eye, a lip shaped by hand, crystal): on such a lip it made lumps. Decals, sheets and the ground shadow are always left. -> faces added"""
        P = [np.array(p, float) for p in self.P]; F = self._oriented(); up = set(getattr(self, '_up', ())); normal = defaultdict(float); use = defaultdict(list)
        for i, (a, b, c) in enumerate(F):
            n = np.cross(P[b] - P[a], P[c] - P[a])
            for v in (a, b, c): normal[v] = normal[v] + n
            for e in ((a, b), (b, c), (c, a)): use[frozenset(e)].append(i)
        N = {v: n / max(1e-9, np.linalg.norm(n)) for v, n in normal.items()}; mid = {}; keep = self._label
        for e, fs in use.items():
            a, b = sorted(e)
            if len(fs) != 2 or np.linalg.norm(P[a] - P[b]) <= longest or any(i in up or self.alpha[i] == 255 or self.part_of[i] in spare for i in fs): continue
            m = (P[a] + P[b]) / 2; off = sum((m - P[v]) @ N[v] * N[v] for v in (a, b)) / 2 * bulge; mid[e] = self.v(*(m - off), label=min(self.L[a], self.L[b], key=str), new=True)
        self._label = keep; rows = []
        for i, (a, b, c) in enumerate(F):
            x, y, z = (mid.get(frozenset(e)) for e in ((a, b), (b, c), (c, a))); n = sum(q is not None for q in (x, y, z))
            if n == 0: T = [tuple(self.F[i])]
            elif n == 3: T = [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
            else:
                while x is None or (n == 2 and y is None): a, b, c, x, y, z = b, c, a, y, z, x          # turned so that the split sides come first
                T = [(a, x, c), (x, b, c)] if n == 1 else [(x, b, y), (a, x, y), (a, y, c)]
            rows += [(i, t) for t in T]
        added = len(rows) - len(F); src = [i for i, _ in rows]; self.F = [t for _, t in rows]
        for k in ('C', 'part_of', 'flat', 'alpha', 'pri'): x = getattr(self, k); setattr(self, k, [x[i] for i in src])
        self._glowed = {n: self._glowed[i] for n, i in enumerate(src) if i in self._glowed}
        if up: self._up = {n for n, i in enumerate(src) if i in up}
        return added

    # ---- closed pieces that sit on or in the skin (see craft/creature.md, Layered parts)
    def bar(self, path, w, col, n=4, w2=None, turn=45, ends=True):
        """A rod along points: cage bar, bone, branch, strut, horn. w: half-width (to w2 at the end). col: one, or a list per segment. -> its rings"""
        R = []; c = col if isinstance(col, (list, tuple)) else [col] * (len(path) - 1)
        for i, p in enumerate(path):
            a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]; ww = w if w2 is None else w + (w2 - w) * i / (len(path) - 1)
            R.append(self.ring(p, ww, ww, n, axis=tuple(b[k] - a[k] for k in range(3)), turn=turn))
        self.tube(R, list(c), close=None)
        if ends: self.cap(R[0], c[0]); self.cap(R[-1], c[-1])
        return R

    def blade(self, root, tip, wide, face, col, edge=None, thick=3, belly=.45, bend=0., close=True):
        """A thin blade from root to tip: feather, scale, leaf, fin, thorn. face: the direction its flat side looks. edge: colour of the trailing
        half (default col). bend: how far its middle bows toward face. close=False makes an open sheet of one side (half the faces; its back
        is not drawn, so only where the back is never seen). Set the root a few units inside the skin."""
        a, e, f = (np.array(x, float) for x in (root, tip, face)); d = e - a; f -= d * (f @ d) / (d @ d); f /= np.linalg.norm(f); edge = col if edge is None else edge
        q = np.cross(d / np.linalg.norm(d), f); m, k = a + d * belly + f * bend, a + d * .82 + f * bend * .7
        P = lambda c, w: [self.v(*(c + q * w)), self.v(*(c + f * thick)), self.v(*(c - q * w))] + ([self.v(*(c - f * thick))] if close else [])
        r = P(a, wide * .55), P(m, wide), P(k, wide * .8); t = self.v(*(e + q * wide * .25)); n = 4 if close else 2; N = len(r[0])
        for x, y in zip(r, r[1:]):
            for j in range(n): self.quad(x[j], x[(j + 1) % N], y[(j + 1) % N], y[j], edge if j in (1, 2) else col)
        for j in range(n): self.tri(r[2][j], r[2][(j + 1) % N], t, edge if j in (1, 2) else col)
        return t

    def hem(self, path, fall, lengths, col, lining, notch=.55, out=3, thick=3, slant=0., label=None, loop=False):
        """The edge of a coat, mane, cape or moss that hangs over the body and ends in uneven points, as the real yak, Ba-Ba and the gryphon have it: one calm sheet, ragged
        only at its edge. path: vertices of the skin (or places) it hangs from, in order; fall: the way it hangs, or f(place); lengths: one per point, repeated:
        unequal, 0.6 to 1.6 of the middle one. notch: how far down the cuts begin. slant: the points lean along the path (wind, the lie of the hair). col, lining: outside and inside,
        a colour or f(k). 6 faces a point. The rest of the coat is the body's own skin, made fuller."""
        P = [np.array(self.P[q] if isinstance(q, (int, np.integer)) else q, float) for q in path]; lab = [label if label is not None else self.L[q] if isinstance(q, (int, np.integer)) else None for q in path]; n = len(P) - (0 if loop else 1); mid = np.mean(P, 0); pick = lambda c, k: c(k) if callable(c) else c
        way = [np.array(fall(q) if callable(fall) else fall, float) for q in P]; way = [w / np.linalg.norm(w) for w in way]; at = lambda k: k % len(P); face = []
        for k in range(len(P)):
            t = P[at(k + 1)] - P[at(k - 1)] if loop or 0 < k < len(P) - 1 else P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]; f = np.cross(t, way[k]); f /= max(1e-9, np.linalg.norm(f)); face.append(f if f @ (P[k] - mid) >= 0 else -f)
        L = lambda k: lengths[k % len(lengths)]; short = [notch * min(L(k), L(k - 1)) for k in range(len(P))]; up = self.__dict__.setdefault('_up', set())
        A = [self.v(*(P[k] + face[k] * out), label=lab[k], new=True) for k in range(len(P))]; B = [self.v(*(P[k] + face[k] * (out - thick)), label=lab[k], new=True) for k in range(len(P))]
        M = [self.v(*(P[k] + face[k] * (out + .10 * short[k]) + way[k] * short[k]), label=lab[k], new=True) for k in range(len(P))]; N = [self.v(*(P[k] + face[k] * (out - thick + .10 * short[k]) + way[k] * short[k]), label=lab[k], new=True) for k in range(len(P))]; tips = []
        def put(t, c, toward):
            a, b, d = (np.array(self.P[i], float) for i in t); up.add(len(self.F)) ; self.tri(*(t if np.cross(b - a, d - a) @ toward > 0 else (t[0], t[2], t[1])), c)
        for k in range(n):
            j = at(k + 1); f = face[k] + face[j]; w = way[k] + way[j]; w /= np.linalg.norm(w); T = self.v(*((P[k] + P[j]) / 2 + (P[j] - P[k]) * slant + w * L(k) + f / 2 * (out - thick / 2 + .06 * L(k))), label=lab[k], new=True); tips.append(T); c, d = pick(col, k), pick(lining, k)
            for t in ((A[k], A[j], M[j]), (A[k], M[j], M[k]), (M[k], M[j], T)): put(t, c, f)
            for t in ((B[k], B[j], N[j]), (B[k], N[j], N[k]), (N[k], N[j], T)): put(t, d, -f)
        return tips

    def shag(self, row, lengths, col, fall=(0, -1, 0), out=.12, lining=None):
        """Locks of a long coat as the game's shaggy sheep and rams have them: ONE hanging face a lock, on an edge of the skin and out of the same points, so that it melts into the coat at its root and only its tip stands off.
        row: vertices of the skin along the body, in order (one height of every section); lengths: one a pair of them, repeated, unequal, 0: none there; col: the tone of the coat ABOVE the row (a list goes by turns), so that the pale
        coat runs out in points over the darker one below; out: how far the tip stands off, a share of the length. lining: a paint for its back too, for the hem, which is seen from inside. Three rows and a hem make a coat: examples/fleece."""
        P = lambda i: np.array(self.P[i], float); mid = np.mean([P(i) for i in row], 0); up = self.__dict__.setdefault('_up', set()); tips = []
        for k, (a, b) in enumerate(zip(row, row[1:])):
            L = lengths[k % len(lengths)]
            if not L: continue
            m, t = (P(a) + P(b)) / 2, P(b) - P(a); w = np.array(fall(m) if callable(fall) else fall, float); w /= np.linalg.norm(w); f = np.cross(t, w); f /= max(1e-9, np.linalg.norm(f)); f = f if f @ ((m - mid) * (1, 0, 1) + (m[0], 0, 0)) >= 0 else -f
            T = self.v(*(m + w * L + f * out * L), label=self.L[a], new=True); c = col[k % len(col)] if isinstance(col, (list, tuple)) else col; q = (a, b, T) if np.cross(t, P(T) - P(a)) @ f > 0 else (b, a, T)
            up.add(len(self.F)); self.tri(*q, c); tips.append(T)
            if lining is not None: up.add(len(self.F)); self.tri(q[0], q[2], q[1], lining)
        return tips

    def lock(self, root, tip, wide, face, col, edge=None, thick=6, bend=4., label=None):
        """One lock of a coat, mane, moss or thatch: WIDE at the root and running to a point, one bend, closed (14 faces). `blade` is narrow at the root and broad in the
        middle, and rows of it read as leaves. root and tip: (x, up, back); face: the way its outside looks; edge: a second tone for one side. See Coat in craft/creature.md."""
        a, e, f = (np.array(v, float) for v in (root, tip, face)); d = e - a; f = f - d * (f @ d) / (d @ d); f /= np.linalg.norm(f); q = np.cross(d / np.linalg.norm(d), f); edge = col if edge is None else edge
        ring = lambda c, w, h: [self.v(*(c + o), label=label, new=True) for o in (q * w, f * h, -q * w, -f * h * .5)]
        A, B = ring(a, wide, thick), ring(a + d * .5 + f * bend, wide * .62, thick * .8); t = self.v(*e, label=label, new=True); self.cap(A, col)
        for k in range(4): j = (k + 1) % 4; c = edge if k == 1 else col; self.quad(A[k], A[j], B[j], B[k], c); self.tri(B[k], B[j], t, c)
        return t

    def teeth(self, gum, point, sizes, col, wide=.3, tip=None, sink=4, spread=1.):
        """A row of teeth or spikes: three-sided open pyramids along the gum line (a list of points). point: the way they point (one direction, or one
        for each gum point, for a jaw that curves). sizes: lengths, one a tooth: unequal ones, two fangs, look alive. col: base colour; tip: colour
        of one side (lighter or darker)."""
        G = np.array(gum, float); D = np.array(point, float); D = np.tile(D, (len(G), 1)) if D.ndim == 1 else D; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=1))]; n = len(sizes)
        for i, h in enumerate(sizes):
            t = s[-1] * (i + .5) / n; p = np.array([np.interp(t, s, G[:, k]) for k in range(3)]); d = np.array([np.interp(t, s, D[:, k]) for k in range(3)]); d /= np.linalg.norm(d)
            a = np.array([np.interp(min(s[-1], t + 1), s, G[:, k]) - np.interp(max(0, t - 1), s, G[:, k]) for k in range(3)]); a -= d * (a @ d); a /= np.linalg.norm(a); o = np.cross(d, a); w = min(h * wide, .55 * spread * s[-1] / n)
            r = [self.v(*(p - d * sink + a * w), new=True), self.v(*(p - d * sink - a * w), new=True), self.v(*(p - d * sink + o * w * 1.5), new=True), self.v(*(p - d * sink - o * w * .6), new=True)]
            q = self.v(*(p + d * h), new=True)
            for x, y, c in ((r[0], r[2], col), (r[2], r[1], tip or col), (r[1], r[3], col), (r[3], r[0], tip or col)): self.tri(x, y, q, c)

    def cup(self, c, axis, r, h, col, inside, n=6, mouth=.62, sink=4, rim=None):
        """A barnacle, crater, pot or socket: a tapering n-sided wall on the skin with a dark well in it. 5n faces. col: one or two colours by turns."""
        c, w = np.array(c, float), np.array(axis, float); w /= np.linalg.norm(w); cs = col if isinstance(col, (list, tuple)) else (col,)
        a, b, e = self.ring(tuple(c - w * sink), r, r, n, tuple(w)), self.ring(tuple(c + w * h), r * mouth, r * mouth, n, tuple(w)), self.ring(tuple(c + w * h), r * mouth * .66, r * mouth * .66, n, tuple(w))
        for k in range(n):
            j = (k + 1) % n; self.quad(a[k], a[j], b[j], b[k], cs[k % len(cs)]); self.quad(b[k], b[j], e[j], e[k], rim or cs[0])
        self.fan(e, tuple(c + w * h * .25), inside)

    def decal(self, outline, col, look, lift=1.2):
        """A flat mark laid on the skin: war paint, a crack, a rune, a tooth of a painted mouth. outline: its corners in order; look: the direction it faces (out of the
        skin). It keeps its side; a loose flat piece made with `tri` or `quad` is wound by chance and may not be drawn at all."""
        P = np.array(outline, float); n = np.array(look, float); n /= np.linalg.norm(n); i = [self.v(*(p + n * lift), new=True) for p in P]; b = len(self.F); a = np.array([self.P[j] for j in i], float)
        w = sum(np.cross(a[j] - a[0], a[j + 1] - a[0]) for j in range(1, len(i) - 1)) @ n
        for j in range(1, len(i) - 1): self.tri(*((i[0], i[j], i[j + 1]) if w >= 0 else (i[0], i[j + 1], i[j])), col)
        self.__dict__.setdefault('_up', set()).update(range(b, len(self.F)))

    def sheet(self, outline, col, back=None, lift=.6, labels=None):
        """A flat thing seen from both sides: flag, page, banner, leaf, torn cloth. outline: its corners in order, nearly in one plane. back: colour of the other side.
        Do not make sheets from `tri` by hand: `finish` turns every open piece outward by its bulge, a flat one has none, and one side vanishes.
        labels: one for every corner, for a towel or a cape that hangs over several joints and must bend with them: a sheet for each of its cells, the corners they share given alike."""
        P = np.array(outline, float); c = P.mean(0); B = list(labels) if labels else [None] * len(P); assert len(B) == len(P), 'labels: one for every corner'; n = np.linalg.svd(P - c)[2][2]; up = self.__dict__.setdefault('_up', set())
        for sg, k in ((1, col), (-1, col if back is None else back)):
            i = [self.v(*(p + n * sg * lift), q, new=True) for p, q in list(zip(P, B))[::sg]]; b = len(self.F); a = np.array([self.P[j] for j in i], float); w = np.cross(a[1] - a[0], a[2] - a[0]) @ n * sg
            for j in range(1, len(i) - 1): self.tri(*((i[0], i[j], i[j + 1]) if w >= 0 else (i[0], i[j + 1], i[j])), k)
            up |= set(range(b, len(self.F)))

    def cube(self, c, r, cols, yaw=0., lean=0.):
        """A crystal, die or crate of half-size r (one number or three). cols: (top, sides, under). yaw, lean in degrees."""
        y, l = math.radians(yaw), math.radians(lean); cy, sy, cl, sl = math.cos(y), math.sin(y), math.cos(l), math.sin(l); r = (r,) * 3 if isinstance(r, (int, float)) else r; v = []
        for j in (-1, 1):
            for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                x, u, b = i * r[0], j * r[1], k * r[2]; x, u = x * cl - u * sl, x * sl + u * cl; v.append(self.v(c[0] + x * cy - b * sy, c[1] + u, c[2] + x * sy + b * cy, new=True))
        self.cap(v[:4], cols[2]); self.cap(v[4:], cols[0])
        for i in range(4): self.quad(v[i], v[(i + 1) % 4], v[4 + (i + 1) % 4], v[4 + i], cols[1])
        return v

    def link(self, c, along, up, col, col2=None, w=26, l=44, t=9):
        """One link of a chain: a six-sided loop of three-sided bar, 36 faces. along: the way the chain runs; up: across the loop. Turn every
        second link a quarter (swap up) and set them 1.5 l apart."""
        c, d, up = (np.array(x, float) for x in (c, along, up)); d /= np.linalg.norm(d); up -= d * (up @ d); up /= np.linalg.norm(up)
        P = [c + d * l * math.cos(math.tau * k / 6) + up * w * math.sin(math.tau * k / 6) for k in range(6)]
        R = [self.ring(tuple(p), t, t, 3, axis=tuple(P[(k + 1) % 6] - P[k - 1])) for k, p in enumerate(P)]
        for k in range(6): self.bridge(R[k], R[(k + 1) % 6], col if k % 2 or col2 is None else col2)

    # ---- strokes, after the form
    def grain(self, part, along=(0, 0, 1), share=.3, step=4, hue=0, run=3, seed=1, only=None):
        """Long strokes in a hide, stone or cloth: runs of up to `run` neighbouring faces along a direction (hair, muscle, the flow of water) go `step` lighter
        or darker, half of them one hue over. Small steps: between real neighbours of one paint the step is 4 to 7, not 10. The same on both sides. share: how
        much of the part gets a stroke. only: colours it may touch."""
        import random
        R = random.Random(seed); P = np.array(self.P, float); flow = along if callable(along) else lambda _: along; names = (part,) if isinstance(part, str) else part; ids = [i for i in range(len(self.F)) if self.part_of[i] in names and self.alpha[i] == 0 and (only is None or self.C[i] in only)]
        c = {i: P[list(self.F[i])].mean(0) for i in ids}; ar = {i: np.linalg.norm(np.cross(P[self.F[i][1]] - P[self.F[i][0]], P[self.F[i][2]] - P[self.F[i][0]])) for i in ids}; E = defaultdict(list); [E[frozenset((self.F[i][k], self.F[i][k - 1]))].append(i) for i in ids for k in range(3)]
        near = defaultdict(set); [near[a].add(b) for v in E.values() for a in v for b in v if a != b]; key = {tuple(sorted(tuple(self.P[v]) for v in self.F[i])): i for i in ids}; old = {i: self.C[i] for i in ids}; done = set(); total = sum(ar.values()); got = 0
        other = lambda i: key.get(tuple(sorted((-self.P[v][0], *self.P[v][1:]) for v in self.F[i])))
        for i in R.sample(ids, len(ids)):
            if got >= share * total: break
            if i in done or any(j in done for j in near[i]): continue
            line = [i]; w = np.array(flow(c[i]), float); w /= np.linalg.norm(w)
            while len(line) < run:
                q = [(abs((c[j] - c[line[-1]]) @ w) / max(1e-9, np.linalg.norm(c[j] - c[line[-1]])), j) for j in near[line[-1]] if j not in done and j not in line and old[j] == old[i]]
                if not q or max(q)[0] < .55: break
                line.append(max(q)[1])
            up = R.choice((-1, -1, 1)); turn = hue * R.choice((0, 1, -1))
            for j in {*line, *(other(j) for j in line)} - {None}:
                if j in done: continue
                x = old[j]; h, l = (x >> 10 & 63) + turn, (x & 127) + up * step; self.C[j] = (h % 64) << 10 | x & 896 | max(2, min(120, l)); done.add(j); got += ar[j]
        return len(done)

    # ---- paint after the form
    def paint(self, part, f):
        """f(centre (x, up, back), normal (x, up, back), colour) -> colour or None (keep). part: a name, a tuple of names, or None for all."""
        P = np.array(self.P, float); F = self._oriented()
        for i, t in enumerate(F):
            if part is not None and self.part_of[i] not in ((part,) if isinstance(part, str) else part): continue
            a, b, c = P[list(t)]; n = np.cross(b - a, c - a); n = n / max(1e-9, np.linalg.norm(n))
            r = f((a + b + c) / 3, n, self.C[i])
            if r is not None: self.C[i] = int(r)

    def shadow(self, rx, rback, back=0, x=0, up=2, label=255):
        """The dark patch real creatures stand on (more than a third of those of two tiles and up have it; most big ones). Ten-sided, soft
        rim, lying on the floor, on label 255 which nothing moves (label: a joint of its own, for a body that leaps or falls elsewhere). rx, rback: half sizes; the real ones reach a little past
        the feet. It lies 2 units up: at 0 it sinks into any floor that is not perfectly flat."""
        keep = self._part, self._label, self._flat, self._pri; self.part('shadow', label)
        ring = lambda f: [self.v(x + rx * f * math.sin(math.tau * k / 10), up, back + rback * f * math.cos(math.tau * k / 10), new=True) for k in range(10)]
        a, b = ring(.72), ring(1.); n = len(self.F); self.cap(a, 898)
        for i in range(n, len(self.F)): self.alpha[i] = 170
        for i in range(10): self.tri(a[i - 1], a[i], b[i], 898, 208); self.tri(a[i - 1], b[i], b[i - 1], 898, 208)
        P = self.P
        for i in range(n, len(self.F)):
            p, q, r = (P[j] for j in self.F[i])
            if (q[2] - p[2]) * (r[0] - p[0]) - (q[0] - p[0]) * (r[2] - p[2]) < 0: self.F[i] = (self.F[i][0], self.F[i][2], self.F[i][1])
        self._up = getattr(self, '_up', set()) | set(range(n, len(self.F)))
        self._part, self._label, self._flat, self._pri = keep

    # ---- pivots, faults, output
    def pin(self, label, x, up, back):
        """A hidden triangle whose centre is exactly a joint's turning point. Give the pivot its own label and nothing else that label."""
        keep = self._part, self._label, self._flat, self._pri; self.part('pin', label)
        i = [self.v(x + a, up + b, back + c, new=True) for a, b, c in ((-2, 0, -1), (2, 0, -1), (0, 0, 2))]
        self.tri(*i, 0, alpha=255); self._part, self._label, self._flat, self._pri = keep

    def _oriented(self):
        """Faces wound outward: consistent across every shared edge, each closed piece by its volume, each open piece by its bulge."""
        F = [tuple(f) for f in self.F]; P = np.array(self.P, float); E = defaultdict(list)
        for i, f in enumerate(F):
            for k in range(3): E[frozenset((f[k], f[(k + 1) % 3]))].append(i)
        E.update({e: [i for i in v if i not in self._up] for e, v in E.items() if len(v) > 2 and hasattr(self, '_up')})          # a lock (`shag`) hangs on an edge that has its two faces already
        seen = [False] * len(F)
        for s in range(len(F)):
            if seen[s] or s in getattr(self, '_up', ()): continue
            seen[s] = True; todo, group = [s], [s]
            while todo:
                i = todo.pop(); f = F[i]
                for k in range(3):
                    a, b = f[k], f[(k + 1) % 3]; near = E[frozenset((a, b))]
                    if len(near) != 2: continue
                    j = near[0] if near[1] == i else near[1]
                    if seen[j]: continue
                    g = F[j]
                    if any(g[m] == a and g[(m + 1) % 3] == b for m in range(3)): F[j] = (g[0], g[2], g[1])
                    seen[j] = True; todo.append(j); group.append(j)
            c = P[[v for i in group for v in F[i]]].mean(0)
            vol = sum(np.dot(P[F[i][0]] - c, np.cross(P[F[i][1]] - c, P[F[i][2]] - c)) for i in group)
            if vol < 0:
                for i in group: F[i] = (F[i][0], F[i][2], F[i][1])
        return F

    def faults(self):
        """Things that show as holes, cracks or black specks. An empty list is needed, never enough."""
        P = np.array(self.P, float); E = defaultdict(list); out = []
        vis = [i for i in range(len(self.F)) if self.alpha[i] != 255]
        for i in vis:
            f = self.F[i]
            for k in range(3): E[frozenset((f[k], f[(k + 1) % 3]))].append(i)
            a, b, c = P[list(f)]
            if np.linalg.norm(np.cross(b - a, c - a)) < 1: out.append(f'face {i} in {self.part_of[i]} has no area at {self.P[f[0]]}')
        flat = getattr(self, '_up', set()); op = Counter(self.part_of[v[0]] for v in E.values() if len(v) == 1 and self.part_of[v[0]] != 'shadow' and v[0] not in flat); bad = [e for e, v in E.items() if len([i for i in v if i not in flat]) > 2]
        if op: out.append(f'open edges by part (a hole, unless the piece is meant to be an open sheet): {dict(op)}')
        for e in bad[:6]: out.append(f'edge {[self.P[i] for i in e]} is shared by {len(E[e])} faces')
        used = {i for f in self.F for i in f}; loose = [i for i in range(len(self.P)) if i not in used]
        if len(loose) > 12: out.append(f'{len(loose)} vertices belong to no face (a few are normal where skip= leaves an opening; they are dropped)')
        # two loose faces laid back to back by hand: `_oriented` turns each by itself, and when both end up the same way one side of the cloth is gone
        def way(f): p = [self.P[v] for v in f]; k = p.index(min(p)); return p[k], p[(k + 1) % 3]
        turned, twin = self._oriented(), defaultdict(list); [twin[frozenset(self.P[v] for v in self.F[i])].append(i) for i in vis if len({self.P[v] for v in self.F[i]}) == 3]
        gone = Counter(self.part_of[v[0]] for v in twin.values() if len(v) == 2 and way(self.F[v[0]]) != way(self.F[v[1]]) and way(turned[v[0]]) == way(turned[v[1]]))
        if gone: out.append(f'faces made from both sides by hand that now look the same way, so that one side is not seen: {dict(gone)}. Use s.sheet(.., labels=)')
        dup = Counter(tuple(sorted(f)) for i, f in enumerate(self.F) if i not in flat)
        out += [f'face {f} is made twice' for f, n in dup.items() if n > 1]
        return out

    def counts(self): return dict(Counter(p for p, a in zip(self.part_of, self.alpha) if a != 255))

    def finish(self, labels=None, priority=0, quiet=False):
        """-> Model in game axes. labels: {name: number}; None numbers them in order of first use (see .numbers)."""
        used = sorted({i for f in self.F for i in f}); new = {o: n for n, o in enumerate(used)}
        names = []
        for i in used:
            if self.L[i] not in names: names.append(self.L[i])
        self.numbers = labels or {n: (n if isinstance(n, int) else k + 1) for k, n in enumerate(names)}
        miss = [n for n in names if not isinstance(n, int) and n not in self.numbers]
        if miss: raise SystemExit(f'labels without a number: {miss}')
        V = [(self.P[i][0], -self.P[i][1], self.P[i][2]) for i in used]
        # flipping "up" to the game's "down" mirrors the solid, so the winding turns round
        F = [(new[a], new[c], new[b]) for a, b, c in self._oriented()]
        lab = [self.L[i] if isinstance(self.L[i], int) else self.numbers[self.L[i]] for i in used]
        many = len(set(self.pri)) > 1
        m = Model.new(V, F, self.C, lab, flat=self.flat if any(self.flat) else None, alpha=self.alpha if any(self.alpha) else None,
                      priority=self.pri[0] if self.pri and not many else priority, priorities=self.pri if many else None)
        if self._glowed: m.d['face_skins'] = [self._glowed.get(i, 0) for i in range(len(self.F))]
        if not quiet:
            print('faces by part', self.counts()); [print('FAULT', f) for f in self.faults()]
        return m
