"""Shapes shared by the lair and its blockouts: the outline of the greater ray, its offsets, water, hoods."""
import sys, math, random
from pathlib import Path
import numpy as np
from osrskit.lair import *
from osrskit.colour import hsl as h, lighter
from osrskit.rig import Rig
from osrskit.effects import curve
UP = 128
# half of the outline in tiles: x east, y north. The head lies north, the tail runs south to the way in
HALF = [(0, 10.6), (1.5, 10.2), (3.7, 8.9), (6.4, 7.3), (9.4, 5.2), (12.1, 2.6), (13.7, .2), (13.3, -1.1), (11.0, -1.9), (8.2, -2.9), (5.9, -4.6), (4.3, -6.7), (3.1, -9.0), (2.3, -11.4)]


def spline(P, per):
    P = [np.array(p, float) for p in P]; o = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for k in range(per): t = k / per; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return o + [P[-1]]


def outline(per=2):
    """closed, clockwise from the nose (north) over east, south, west"""
    e = spline(HALF, per); return [tuple(p) for p in e] + [(-p[0], p[1]) for p in e[::-1][:-1] if abs(p[0]) > 1e-6]


def offset(P, d):
    """the outline pushed out by d tiles along its own normal"""
    P = np.array(P, float); n = len(P); t = np.roll(P, -1, 0) - np.roll(P, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; N = np.c_[-t[:, 1], t[:, 0]]; N *= np.where((N * P).sum(1) < 0, -1, 1)[:, None]; return P + N * d


def inside(x, y, P):
    c = False; n = len(P)
    for i in range(n):
        (a, b), (e, f) = P[i], P[i - 1]
        if (b > y) != (f > y) and x < (e - a) * (y - b) / (f - b) + a: c = not c
    return c


def pts(P, u): return [(x * T, u if not callable(u) else u(x, y), y * T) for x, y in P]


def hood(p, x, y, face, high, wide, R, cols, base=0, n=10, lean=.12, look=None):
    """One who waited: a cloak of dripstone, its hood hollow. face: compass angle it looks to. cols: folds light, folds dark, hollow"""
    s, c = math.sin(math.radians(face)), math.cos(math.radians(face)); W = lambda a, u, f: (x * T + a * c + f * s, u + base, y * T - a * s + f * c)          # a across, f forward
    rows = [(0, 1.0, .95, 0), (.10, .86, .80, .02), (.34, .70, .60, .05), (.56, .66, .52, .09), (.70, .60, .46, .12), (.78, .42, .40, .16), (.88, .40, .44, .20), (.96, .26, .30, .20)]; ph = R.uniform(0, 6); L = []
    for f, a, b, q in rows:
        k = (1 - f) * .16; L.append([W(wide * a * math.sin(math.tau * i / n) * (1 + k * (1 if i % 2 else -1)), high * f, wide * b * math.cos(math.tau * i / n) * (1 + k * (1 if i % 2 else -1)) + high * lean * q * 6) for i in range(n)])
    p.part('hood'); p.solid(L, lambda b, i: cols[(i + b // 3) % 2] if b < 5 else cols[0], bottom=False); tip = high * lean * 1.2
    fz = tip + wide * .43; p.pane([W(-wide * .22, high * .78, fz - 4), W(-wide * .26, high * .87, fz + 6), W(0, high * .955, fz - 4), W(wide * .26, high * .87, fz + 6), W(wide * .22, high * .78, fz - 4), W(0, high * .72, fz - 10)], cols[2], look=(s, .2, c))
