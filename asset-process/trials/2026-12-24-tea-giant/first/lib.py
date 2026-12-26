"""Shared by the four blockouts. (x, up, back); front is minus back; a player is 190 high."""
import math, os, sys
sys.path.insert(0, os.environ['KIT'])
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
RED, REDD, REDL, WHITE, TEA, TEAL = h(0,7,26), h(0,7,16), h(0,7,36), h(8,1,104), h(5,7,34), h(6,7,48)
BLACK, LEAF, LEAFL, COPPER, COPL = h(3,3,11), h(3,3,16), h(3,4,21), h(4,5,24), h(5,6,31)
FRESH, FRESHD, BUD = h(17,5,36), h(18,5,26), h(13,4,64)


def rnd(up, back, w, d, n=12, q=.8, sh=0.0):
    """One level of an upright trunk: a rounded square, w and d the half sizes; sh leans its front forward."""
    P = []
    for i in range(n):
        a = 2*math.pi*(i+.5)/n; c, t = math.cos(a), math.sin(a)
        P.append((w*math.copysign(abs(c)**q, c), up - (sh if t < 0 else 0), back + d*math.copysign(abs(t)**q, t)))
    return P


def trunk(s, rows, col, n=12):
    R = [s.pts(rnd(*r[:4], n=n, sh=(r[4] if len(r) > 4 else 0))) if hasattr(s, 'pts') else None for r in rows]
    s.tube(R, col, close='cap'); s.cap(R[0], col if isinstance(col, int) else col[0]); return R


def frame(axis):
    n = math.sqrt(sum(a*a for a in axis)); u = [a/n for a in axis]; r = (0, 0, 1) if abs(u[2]) < .8 else (1, 0, 0)
    v = [u[1]*r[2]-u[2]*r[1], u[2]*r[0]-u[0]*r[2], u[0]*r[1]-u[1]*r[0]]; m = math.sqrt(sum(a*a for a in v)); v = [a/m for a in v]
    return u, v, [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]


def mug(s, at, r, high, handle=(1, 0, 0), n=10, col=RED, thick=.13, tea=TEA):
    """A great mug standing at `at` (middle of its foot), its handle towards `handle` (level)."""
    x, u, b = at; ring = lambda k, rr: s.pts([(x+rr*math.cos(2*math.pi*(i+.5)/n), u+high*k, b+rr*math.sin(2*math.pi*(i+.5)/n)) for i in range(n)])
    A = [ring(0, r*.92), ring(.1, r), ring(.9, r), ring(1, r*1.04), ring(1, r*(1-thick)), ring(.82, r*(1-thick))]
    s.cap(A[0], REDD); s.tube(A, [REDD, col, REDL, WHITE, WHITE], close=None); s.cap(A[5], tea)
    hx, _, hb = handle; p = lambda out, k: (x+hx*out*r, u+high*k, b+hb*out*r); side = (abs(hb), 0, abs(hx))
    s.limb([(p(.92, .78), r*.16, r*.16), (p(1.45, .76), r*.16, r*.16), (p(1.72, .5), r*.16, r*.16), (p(1.4, .24), r*.16, r*.16), (p(.92, .22), r*.16, r*.16)], col, ridge=(0, 1, 0), sides=5, stagger=False)


def leaf(s, root, tip, wide, face, col, edge=None, bend=8, thick=5): s.blade(root, tip, wide, face, col, edge or col, thick=thick, bend=bend, belly=.42)


def crest(s, at, k=1.0):
    """Two leaves and a bud, what a picker takes: long, wet, lying back like ears; the bud curls forward."""
    x, u, b = at
    for q in (1, -1): s.limb([((x+q*8*k, u-6, b), 9*k, 4), ((x+q*52*k, u+26*k, b+26*k), 25*k, 4), ((x+q*104*k, u+20*k, b+58*k), 21*k, 4), ((x+q*150*k, u-14*k, b+76*k), 2, 1)], lambda i, c: FRESHD if c % 2 else FRESH, ridge=(0, 1, 0), sides=4, stagger=False)
    s.limb([((x, u-8, b), 9*k, 9*k), ((x, u+34*k, b+4*k), 10*k, 9*k), ((x, u+70*k, b-18*k), 1, 1)], BUD, sides=4, stagger=False)


