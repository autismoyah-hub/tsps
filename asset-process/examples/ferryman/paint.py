"""The hides. HIDE names the one in use (board of five: look/hides.png)."""
import json, os
from osrskit.colour import hsl as h
H = dict(
    river=dict(back=[(6, 3, 14), (6, 3, 18), (6, 3, 23)], belly=[(7, 2, 72), (6, 2, 64), (5, 2, 55), (4, 2, 46)], spot=(8, 2, 54), eye=(9, 7, 60)),
    ink=dict(back=[(42, 1, 11), (42, 1, 16), (41, 1, 22)], belly=[(7, 1, 76), (6, 1, 66), (3, 2, 54), (2, 2, 44)], spot=(7, 1, 62), eye=(8, 7, 58)),
    slate=dict(back=[(30, 3, 13), (30, 3, 18), (29, 3, 24)], belly=[(8, 2, 74), (7, 2, 65), (4, 2, 54), (2, 2, 44)], spot=(9, 3, 56), eye=(7, 7, 56)),
    rust=dict(back=[(2, 5, 13), (3, 5, 18), (3, 5, 24)], belly=[(6, 2, 74), (5, 2, 65), (3, 3, 54), (1, 3, 44)], spot=(6, 4, 50), eye=(12, 7, 60)),
    moss=dict(back=[(14, 4, 12), (13, 4, 17), (12, 4, 22)], belly=[(5, 2, 72), (3, 3, 63), (1, 3, 54), (0, 4, 44)], spot=(10, 5, 46), eye=(7, 7, 58)),
)
HIDE = os.environ.get('HIDE', 'ink'); c = H[HIDE]
D, D2, D3 = (h(*x) for x in c['back']); P, P2, P3, P4 = (h(*x) for x in c['belly']); SPOT, EYE = h(*c['spot']), h(*c['eye'])
DARK, DARK2, GUM, GILL = h(0, 4, 4), h(0, 4, 8), h(0, 5, 17), h(1, 4, 30)
HOLLOW_RIM, LIP = P2, P2
KNOB, KNOB2 = D3, D2
BONE, BONE2 = h(8, 2, 72), h(8, 3, 54)
FINGER, FOOT, FOOT2 = D2, D3, D2
EYE_RIM = [(-26, 28, -2), (-2, 32, -6), (20, 16, -8), (30, -12, -8), (24, -34, -6), (4, -28, -4), (-16, -2, -2)]


def back(r, j, q):
    if r == 0: return D2
    if j <= 1: return D3 if 2 <= r <= 8 else D2                # the hump over the spine
    if j == 2: return D2
    if j == 3: return D if r >= 3 else D2                       # the hollow behind the arm
    if j == 4: return D2 if r <= 9 else D
    return D3 if 3 <= r <= 8 else D2                            # the arm


def front(r, j, q):
    if r <= 3 and j == 4 or r == 0 and j >= 3: return D2       # the black hide comes round the edge of the hood
    if r == 8 and j >= 3: return D2                              # the glove: the black hide comes round the wrist
    if j <= 1: return P if r <= 6 else P2 if r <= 9 else P3
    if j == 2: return P2 if r <= 8 else P3
    return P3                                                    # the inside of the arm: flesh


def tailcol(g, k): return D3 if k in (0,) else D2 if g < 5 else D


# in two rows, each falling in size: down the arm (columns 3, 4) and down beside the spine (column 1)
SPOTS = [((3, 3), .55, .55, .40), ((4, 4), .5, .75, .34), ((6, 4), .5, .4, .30), ((7, 4), .5, .5, .22), ((3, 1), .5, .6, .30), ((5, 1), .5, .4, .27), ((6, 1), .5, .75, .23), ((8, 1), .5, .4, .19)]
GILLS = (7, 8)


def grains(s):
    s.grain(('body',), along=(0, 1, -.35), share=.26, step=2, run=4, seed=5, only=(D, D2, D3))
    s.grain(('body',), along=(0, 1, 0), share=.16, step=2, run=3, seed=9, only=(P, P2, P3))
    s.grain(('tail',), along=(0, .3, 1), share=.3, step=3, run=2, seed=2, only=(D, D2, D3))
