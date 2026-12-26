"""The carver's beasts: heads and necks that can be set on a wall (painted) or left half out of a log (fresh wood).
Local axes: across, up, forward. `Frame` puts them anywhere and turns them."""
import math
import numpy as np
from palette import *


class Frame:
    def __init__(self, p, origin, yaw=0., s=1.):
        """origin (x, up, back). yaw: the heading of `forward` in the x-back plane, degrees: 0 = +x, -90 = -back (the front of a piece)."""
        self.p, self.o, self.s = p, np.array(origin, float), s
        a = math.radians(yaw); self.f = np.array((math.cos(a), 0, math.sin(a))); self.r = np.array((-math.sin(a), 0, math.cos(a)))

    def pt(self, across, up, fwd):
        return tuple(self.o + self.s * (self.r * across + np.array((0, up, 0)) + self.f * fwd))

    def solid(self, loops, col, bottom=True, top=True):
        return self.p.solid([[self.pt(*q) for q in l] for l in loops], col, bottom=bottom, top=top)

    def box_ring(self, fwd, w, lo, hi, chamfer=.35):
        """a six-sided section across the forward axis: flat crown and chin, sharp cheeks"""
        m = lo + (hi - lo) * .55
        return [(-w * (1 - chamfer), lo, fwd), (w * (1 - chamfer), lo, fwd), (w, m, fwd), (w * (1 - chamfer), hi, fwd), (-w * (1 - chamfer), hi, fwd), (-w, m, fwd)]

    def tube(self, path, sizes, col, n=6, ends=True):
        """a neck or a horn along (across, up, fwd) points; sizes: radius or (rx, ry) per point; col: f(segment, side) or one"""
        P = [np.array(q, float) for q in path]; L = []; side = np.array((1., 0, 0))
        for i, q in enumerate(P):
            t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t /= np.linalg.norm(t)
            u = side - t * (side @ t); u /= np.linalg.norm(u); v = np.cross(t, u)
            r = sizes[i]; rx, ry = r if isinstance(r, tuple) else (r, r)
            L.append([tuple(q + u * rx * math.cos(math.tau * k / n + math.pi / n) + v * ry * math.sin(math.tau * k / n + math.pi / n)) for k in range(n)])
        return self.solid(L, col, bottom=ends, top=ends)

    def horn(self, path, r0, col, n=4, r1=2.2):
        k = len(path) - 1
        return self.tube(path, [r0 + (r1 - r0) * i / k for i in range(k + 1)], col, n=n)


def dragon_head(F, skin, skin2, belly, horn, eye=GOLD, mouth=RED, teeth=BONE, gape=1., hl=1.):
    """about 70 long; the origin is the top of the neck."""
    # skull and upper jaw
    F.solid([F.box_ring(-14, 11, -8, 14), F.box_ring(0, 19, -7, 20), F.box_ring(14, 17, -4, 18),
             F.box_ring(22, 11, -3, 9), F.box_ring(42, 9, -3, 9), F.box_ring(52, 10, -3, 12), F.box_ring(58, 5, -2, 6)],
            [skin2, skin, skin, skin, skin, skin2], bottom=skin2, top=skin2)
    # lower jaw, dropped open
    d = 14 * gape
    F.solid([F.box_ring(-6, 13, -20, -5), F.box_ring(16, 11, -14 - d, -8 - d * .6), F.box_ring(36, 8, -13 - d, -7 - d * .8), F.box_ring(46, 4, -11 - d, -7 - d)],
            [belly, belly, belly], bottom=belly, top=belly)
    # the red of the mouth: a wedge between the jaws
    F.solid([F.box_ring(-4, 10, -12, -5), F.box_ring(26, 7, -8 - d * .7, -3), F.box_ring(34, 4, -7 - d * .8, -5 - d * .4)], mouth)
    for s in (-1, 1):
        # brow ridge and eye
        F.solid([[(s * 10, 12, 2), (s * 21, 12, 2), (s * 19, 19, 0), (s * 10, 21, 0)], [(s * 9, 13, 18), (s * 18, 12, 18), (s * 16, 17, 17), (s * 9, 19, 17)]], skin2)
        F.solid([[(s * 15, 6, 6), (s * 19.5, 6, 7), (s * 19.5, 11, 7), (s * 15, 11, 6)], [(s * 14, 6, 14), (s * 18.5, 6, 13), (s * 18.5, 11, 13), (s * 14, 11, 14)]], eye)
        F.horn([(s * 10, 15, -4), (s * 15, 15 + 13 * hl, -4 - 14 * hl), (s * 18, 15 + 19 * hl, -4 - 32 * hl), (s * 17, 15 + 31 * hl, -4 - 42 * hl)], 6 + (1 - hl) * 3, horn)
        if hl >= 1: F.horn([(s * 16, 0, -8), (s * 28, 3, -20), (s * 33, 10, -32)], 4.5, horn)
        F.horn([(s * 6, 8, 52), (s * 9, 13, 57), (s * 12, 20, 52)], 3.5, skin2)          # curling nostril
        for fwd, up, l in ((46, -3, 9), (32, -3, 6), (18, -3, 5)):
            F.solid([[(s * 6, up, fwd - 3), (s * 9, up, fwd - 3), (s * 9, up, fwd + 3), (s * 6, up, fwd + 3)],
                     [(s * 6.5, up - l, fwd - .5), (s * 9, up - l, fwd - .5), (s * 9, up - l, fwd + 2), (s * 6.5, up - l, fwd + 2)]], teeth)


def dragon_neck(F, path, sizes, skin, skin2, belly, crest=None):
    """path from the root to the head (across, up, fwd). The strip that faces forward/down is the belly."""
    n = 8
    def col(b, k):
        return belly if k in (5, 6) else (skin if b % 2 == 0 else skin2)          # sides 5,6 face down/front for a rising neck
    F.tube(path, sizes, col, n=n)
    if crest is not None:
        P = [np.array(q, float) for q in path]
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]; t = (b - a) / np.linalg.norm(b - a); back = np.cross((1, 0, 0), t); back /= np.linalg.norm(back)
            if back[1] < 0 or back[2] > 0: back = -back
            r = sizes[i] if not isinstance(sizes[i], tuple) else sizes[i][1]
            m = a + (b - a) * .5 + back * (r - 4)
            tip = m + back * 20 - t * 6
            F.solid([[tuple(a + back * (r - 5) + np.array((-3, 0, 0))), tuple(a + back * (r - 5) + np.array((3, 0, 0))), tuple(b + back * (r - 7) + np.array((3, 0, 0))), tuple(b + back * (r - 7) + np.array((-3, 0, 0)))],
                     [tuple(tip + np.array((-1, 0, 0))), tuple(tip + np.array((1, 0, 0))), tuple(tip + t * 3 + np.array((1, 0, 0))), tuple(tip + t * 3 + np.array((-1, 0, 0)))]], crest)


def ram_head(F, wool, wool2, face, horn, horn2, eye=BLACK, fine=True):
    """about 55 long; the origin is the top of the neck."""
    F.solid([F.box_ring(-14, 14, -10, 18), F.box_ring(2, 18, -12, 22), F.box_ring(16, 13, -16, 16), F.box_ring(30, 8, -22, 4), F.box_ring(40, 8, -24, -6)],
            [wool, face, face, face], bottom=wool, top=face)
    for s in (-1, 1):
        F.solid([[(s * 14, 4, 8), (s * 18.5, 4, 9), (s * 17, 10, 9), (s * 13, 10, 8)], [(s * 12, 4, 14), (s * 16, 4, 14), (s * 15, 9, 14), (s * 11, 9, 14)]], eye)
        # the great curled horn: a spiral in the side plane, getting thinner
        path = []; q = range(12) if fine else range(0, 12, 2)
        for i in q:
            a = math.radians(95 + 32 * i); r = 25 - 1.35 * i
            path.append((s * (15 + 1.9 * i), 6 + r * math.sin(a), 0 + r * math.cos(a)))
        F.tube(path, [9.5 - .52 * i for i in q], lambda b, k: horn if b % 2 == 0 else horn2, n=6 if fine else 4)
        F.horn([(s * 16, 6, -12), (s * 30, 0, -16), (s * 36, -8, -14)], 6, wool2)        # ear
 
    F.solid([[(-4, -10, 40.5), (4, -10, 40.5), (2, -16, 40.5), (-2, -16, 40.5)], [(-4, -10, 43), (4, -10, 43), (2, -16, 43), (-2, -16, 43)]], BLACK)


def seahorse(F, body, body2, belly, fin, eye=GOLD):
    """a whole sea-horse about 120 tall in the forward-up plane; origin at its middle against the wall."""
    path = [(0, 34, 14), (0, 40, 24), (0, 30, 32), (0, 10, 30), (0, -10, 18), (0, -28, 14), (0, -44, 20), (0, -50, 32), (0, -44, 40), (0, -36, 36), (0, -38, 30)]
    sizes = [(10, 11), (11, 12), (14, 16), (16, 19), (13, 14), (10, 10), (8, 8), (7, 7), (5.5, 5.5), (4.5, 4.5), (2, 2)]
    F.tube(path, sizes, lambda b, k: belly if k in (1, 2) else (body if b % 2 == 0 else body2), n=8)
    # head: a long snout pointing forward and down
    F.tube([(0, 34, 8), (0, 46, 20), (0, 44, 32), (0, 34, 46), (0, 27, 60), (0, 26, 66)], [(9, 10), (13, 14), (11, 12), (6, 6), (4.5, 4.5), (7, 7)],
           lambda b, k: body2 if b >= 3 else body, n=8)
    for s in (-1, 1):
        F.solid([[(s * 9, 44, 25), (s * 14.5, 44, 26), (s * 13.5, 50, 26), (s * 8, 50, 25)], [(s * 8, 43, 32), (s * 13, 43, 32), (s * 12, 49, 32), (s * 7, 49, 32)]], eye)
        F.solid([[(s * 11, 26, 14), (s * 13, 26, 14), (s * 13, 36, 24), (s * 11, 36, 24)], [(s * 24, 22, 2), (s * 25, 22, 2), (s * 25, 40, 6), (s * 24, 40, 6)]], fin)      # pectoral fin
    # coronet and the fin down the back
    for up, fwd, du, df, l in ((56, 18, 18, -2, 6), (55, 10, 14, -10, 5), (44, 6, 8, -16, 5), (30, 9, 2, -18, 7), (14, 12, -2, -18, 7), (-4, 6, -4, -16, 6), (-22, 2, -4, -14, 5)):
        F.solid([[(-3, up - l, fwd + 3), (3, up - l, fwd + 3), (3, up + l, fwd), (-3, up + l, fwd)], [(-1, up + du - 1, fwd + df), (1, up + du - 1, fwd + df), (1, up + du + 1, fwd + df), (-1, up + du + 1, fwd + df)]], fin)


def plaque(F, col, rim, r=40, n=10, depth=7):
    """the round board a head is mounted on, flat against the wall (forward = out of the wall)"""
    ring = lambda f, k: [(k * r * math.sin(math.tau * i / n), k * r * 1.15 * math.cos(math.tau * i / n), f) for i in range(n)]
    F.solid([ring(0, 1), ring(depth, 1), ring(depth + 3, .82)], [rim, col], bottom=rim, top=col)
