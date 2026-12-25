"""One big body with many small, uneven faces: how the game makes the thing itself. (A real station: five parts that count, the largest has half of all the surface, the three largest nine tenths; edges 14 units long.)

    b = Mass(seed=3)                                                      # is a Piece, with
    b.body(at, rows, n=16, col=.., wobble=2, ridges=f, rise=f, lean=(4, 0), face=f)   # a closed body from rings: rows (height, radius[, radius along back]); inside too when the rows go down again
    b.lump(at, (rx, up, rz), n=9, col=..)                                 # a stone
    R = b.body(..); b.patch(R, [(side, row), ..], col, rim)               # something burnt, pitched or painted onto it: lies on the body and bends with it
wobble: how far a point may stray; ridges {side: how far out}, f(row, side) -> radius factor; rise: f(row, side) -> units up (a jagged rim); col: one, a list a row, or f(row, side) -> colour."""
import math, random
import numpy as np
from osrskit.scenery import Piece


class Mass(Piece):
    def __init__(self, seed=1): super().__init__(); self.rnd = random.Random(seed)

    def body(self, at, rows, n=16, col=0, wobble=2., ridges=None, lean=(0, 0), turn=0., bottom=True, top=True, axis='up', rise=None):
        r = self.rnd; h0, h1 = min(q[0] for q in rows), max(q[0] for q in rows); L = []
        for j, q in enumerate(rows):
            h, a, b = q[0], q[1], q[2] if len(q) > 2 else q[1]; t = (h - h0) / max(1, h1 - h0); l = []
            for k in range(n):
                w = math.tau * k / n + math.radians(turn); f = ridges(j, k) if callable(ridges) else 1.; e = (ridges or {}).get(k, 0) if isinstance(ridges, dict) else 0
                x, z = math.sin(w) * (a * f + e), -math.cos(w) * (b * f + e); s = 0 if a < 4 else wobble
                p = (x + lean[0] * t + r.uniform(-s, s), h + (rise(j, k) if rise else 0) + r.uniform(-s, s) * .6 * (0 < j < len(rows) - 1), z + lean[1] * t + r.uniform(-s, s)); l.append(p)
            L.append(l)
        o = {'up': lambda p: p, 'x': lambda p: (p[1], p[0], p[2]), 'back': lambda p: (p[0], p[2], p[1])}[axis]; return self.solid([[tuple(np.add(at, o(p))) for p in l] for l in L], col, bottom=bottom, top=top, turn=0)          # side 0 is the front

    def finish(self, *a, **k):
        """As ever, less the faces that rounding to whole units leaves without area."""
        P = np.rint(np.array(self.P, float)); F = np.array(self.F); keep = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) >= 1; new = np.cumsum(keep) - 1
        self._glowed = {int(new[i]): g for i, g in self._glowed.items() if keep[i]}
        if hasattr(self, '_up'): self._up = {int(new[i]) for i in self._up if keep[i]}
        for n in ('F', 'C', 'part_of', 'flat', 'alpha', 'pri'): setattr(self, n, [x for x, y in zip(getattr(self, n), keep) if y])
        return super().finish(*a, **k)

    def lump(self, at, size, n=8, col=0, wobble=.12, flat=.5):
        a, u, b = size; k = min(a, b) * wobble; s = self.rnd; return self.body(at, [(0, a * .86, b * .86), (u * .35, a, b), (u * .75, a * .84, b * .82), (u, a * flat, b * flat)], n, col, k, turn=s.uniform(0, 40))

    def on(self, R, k, j, out=1.5):
        """The point over a body at side k and row j (both may have parts), `out` units off its skin. R: what body() gave back."""
        N = len(R[0]); j = min(max(j, 0), len(R) - 1.001); a, b = math.floor(k), math.floor(j); s, t = k - a, j - b; q = [np.array(self.P[R[r][c % N]], float) for r in (b, b + 1) for c in (a, a + 1)]
        x = (q[0] * (1 - s) + q[1] * s) * (1 - t) + (q[2] * (1 - s) + q[3] * s) * t; d = x - np.mean([self.P[v] for r in R for v in r], 0); return tuple(x + d / np.linalg.norm(d) * out)

    def patch(self, R, outline, col, rim=None, out=2.4, edge=1.2):
        """A closed outline [(side, row), ..] in one colour, with an edge in another, laid over a body. Give it a part of its own with priority 1 or more when the body is glass."""
        c = np.mean(outline, 0); n = len(outline); at = lambda f, o: self.pts([self.on(R, *(c + (np.array(q) - c) * f), o) for q in outline]); self.apart = True; L = [at(edge, .4), at(1, out), at(.5, out + .2)]; m = self.v(*self.on(R, *c, out + .2)); self.apart = False
        for x, y, w in ((0, 1, col if rim is None else rim), (1, 2, col)):
            for a in range(n): b = (a + 1) % n; self.quad(L[x][a], L[x][b], L[y][b], L[y][a], w)
        for a in range(n): self.tri(L[2][a], L[2][(a + 1) % n], m, col)
