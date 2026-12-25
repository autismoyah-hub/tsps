"""Low-poly pictures that lie flat in an interface, made as the game makes its maps, clocks, chests and machines: a few large faces with bevelled edges, lit by the client.

    from osrskit.drawn import Plate
    p = Plate()                                                     # x across, y DOWN, in PIXELS of the game view from the middle of the picture
    p.block([(-30, -20), (30, -24), (28, 22), (-31, 20)], h(7, 1, 72), edge=4, up=6)      # a stone: a face on top, a bevel round it that catches the light
    p.face([(..), ..], h(8, 5, 60), z=8)                            # a flat piece lying z pixels nearer than the ground
    p.save('arch.bin')                                              # then Drawing('arch.bin', 300, 180) in build.py

Plate(soft=True) is lit softly, as nearly all the game's own are; hard facets read as an illustration. Show a THING standing on the bare window, not a view.

Outlines may turn either way round; they must not dent inwards much (they are filled as fans from their middle)."""
import math
import numpy as np
from .model import Model
K = 4                                                              # units to a pixel; Drawing's zoom 2048


class Plate:
    def __init__(self, soft=False): self.soft = soft; self.V, self.F, self.C, self.flat, self.al, self.pr = [], [], [], [], [], []

    def _v(self, x, y, z): self.V.append((round(x * K), round(y * K), round(-z * K))); return len(self.V) - 1

    def tri(self, a, b, c, col, alpha=0, order=0):
        A, B, C = (self.V[i] for i in (a, b, c))
        t = (A[0] - B[0]) * (C[1] - B[1]) - (A[1] - B[1]) * (C[0] - B[0])
        if abs(t) < 1: return
        self.F.append((a, b, c) if t > 0 else (a, c, b)); self.C.append(int(col)); self.flat.append(0 if self.soft else 1); self.al.append(int(alpha)); self.pr.append(order)

    def dome(self, x, y, r, col, high=1., z=0, n=14, rings=4, alpha=0, order=0, hole=0.):
        """Half a ball toward the player, softly lit: bulbs, knobs, beads. high: 1 is a true half ball. hole: leave out the middle (a rim of glass). col: one, or one for each ring from the edge in."""
        q = [math.pi / 2 * i / rings for i in range(rings + 1)]; q = [a for a in q if math.cos(a) > hole or a == 0]; L = [[self._v(x + r * math.cos(a) * math.sin(math.tau * i / n), y - r * math.cos(a) * math.cos(math.tau * i / n), z + r * high * math.sin(a)) for i in range(n)] for a in q if math.cos(a) > .01]
        c = lambda k: col[min(k, len(col) - 1)] if isinstance(col, (list, tuple)) else col
        for k, (A, B) in enumerate(zip(L, L[1:])):
            for i in range(n): j = (i + 1) % n; self.tri(A[i], A[j], B[j], c(k), alpha, order); self.tri(B[j], B[i], A[i], c(k), alpha, order)
        if not hole:
            t = self._v(x, y, z + r * high)
            for i in range(n): self.tri(L[-1][i], L[-1][(i + 1) % n], t, c(len(L) - 1), alpha, order)
        return self

    def face(self, P, col, z=0, alpha=0, order=0, tip=0):
        """A flat piece. tip: its middle stands so much nearer, which gives a few facets. col: one colour, or one for each side in turn."""
        n = len(P); m = self._v(*np.mean(P, 0), z + tip); v = [self._v(x, y, z) for x, y in P]
        for i in range(n): self.tri(v[i], v[(i + 1) % n], m, col[i % len(col)] if isinstance(col, (list, tuple)) else col, alpha, order)
        return self

    def block(self, P, col, edge=3, up=5, z=0, side=None, order=0, tip=0):
        """A thing with thickness seen from above: the outline lies on the ground at z, its top is drawn in by `edge` and stands `up` nearer."""
        P = np.array(P, float); n = len(P); c = P.mean(0); ar = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)); T = []
        for i in range(n):
            a, b = P[i] - P[i - 1], P[(i + 1) % n] - P[i]; f = lambda d: np.array((-d[1], d[0])) / max(np.hypot(*d), 1e-6) * (1 if ar > 0 else -1); u, w = f(a), f(b); q = u + w; T.append(P[i] + q * edge / max(q @ u, .5))
        v = [self._v(*p, z) for p in P]; t = [self._v(*p, z + up) for p in T]
        for i in range(n): j = (i + 1) % n; s = side or col; self.tri(v[i], v[j], t[j], s, 0, order); self.tri(t[j], t[i], v[i], s, 0, order)
        self.face(T, col, z + up, order=order, tip=tip); return self

    def ring(self, x, y, r0, r1, col, z=0, n=12, alpha=0, order=0, a0=0., a1=math.tau, sy=1.):
        """A band between two circles; col may be a list, one colour to a piece."""
        A = [a0 + (a1 - a0) * i / n for i in range(n + 1)]; p = lambda r, a: (x + r * math.sin(a), y - r * math.cos(a) * sy)
        for i in range(n): c = col[i % len(col)] if isinstance(col, (list, tuple)) else col; v = [self._v(*q, z) for q in (p(r0, A[i]), p(r1, A[i]), p(r1, A[i + 1]), p(r0, A[i + 1]))]; self.tri(v[0], v[1], v[2], c, alpha, order); self.tri(v[2], v[3], v[0], c, alpha, order)
        return self

    def disc(self, x, y, r, col, z=0, n=12, alpha=0, order=0, sy=1., tip=0):
        """A round face; sy: how high it is against its width."""
        return self.face([(x + r * math.sin(math.tau * i / n), y - r * math.cos(math.tau * i / n) * sy) for i in range(n)], col, z, alpha, order, tip)

    def save(self, f): m = Model.new(self.V, self.F, self.C, [0] * len(self.V), flat=self.flat, alpha=self.al if any(self.al) else None, priorities=self.pr if any(self.pr) else None); m.save(f); print(f'{f}: {len(self.F)} faces'); return m


__all__ = ['Plate']
