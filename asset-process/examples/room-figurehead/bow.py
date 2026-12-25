"""The mock bow: a ship's fore end, cut off, with its stem post. Used by the rocking cradle (and by its blockout)."""
import math
from palette import *
from parts import swept, arc

#        back,  half width, deck height, keel height
SEC = [(-66, 8, 138, 80), (-46, 32, 124, 55), (-12, 50, 112, 38), (36, 56, 110, 33), (86, 50, 116, 40)]


def loop(b, w, top, k):
    half = [(0, k), (w * .56, k + (top - k) * .2), (w * .88, k + (top - k) * .55), (w, top)]
    return [(x, u, b) for x, u in half] + [(0, top + 2, b)] + [(-x, u, b) for x, u in reversed(half[1:])]


def hull(p, strakes=(TAR, TAR2, RED, OAKL)):
    loops = [loop(*s) for s in SEC]
    col = lambda band, k: strakes[k if k < 4 else 7 - k]
    p.solid(loops, col, bottom=TAR, top=TAR)            # the stern is sawn off and tarred


def stem(p, col=OAKD):
    path = [(0, SEC[1][3] - 4, -44), (0, 70, -68), (0, 108, -80), (0, 160, -80), (0, 202, -72), (0, 222, -58), (0, 222, -44), (0, 210, -40)]
    swept(p, path, [(7, 9), (7, 9), (8, 9), (8, 9), (7, 8), (6, 7), (5, 6), (4, 5)], col)
