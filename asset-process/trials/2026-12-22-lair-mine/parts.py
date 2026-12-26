"""The lowest hall: everything where it stands, in one space (units from the middle of the floor; x east, up, z north).
U: the top of the salt floor; the brine lies at 0."""
import math, random
import numpy as np
from scipy.spatial import Voronoi
from osrskit.lair import Lair, Big, Flow, at, T
from osrskit.rig import Rig, rot, euler
from osrskit.effects import curve
from osrskit.colour import lighter
from palette import *

U = 76
FLOOR_R = 8.9                                   # tiles
rad, deg = math.radians, math.degrees
sin, cos, tau = math.sin, math.cos, math.tau


def frame(t):
    """Local (a across, up, d out from the middle of the floor, in units) -> the lair, turned to compass angle t. +a is to the right of one looking outward."""
    s, c = sin(rad(t)), cos(rad(t)); return lambda a, u, d: np.array((a * c + d * s, u, -a * s + d * c))


def v(t):
    """The same turn for a direction."""
    f = frame(t); return lambda a, u, d: f(a, u, d)


def gap(t, mid, half): return abs((t - mid + 180) % 360 - 180) < half


# ---------------------------------------------------------------- small forms
def cone(p, base, tip, r, cols, n=4, turn=0.):
    b = np.array(base, float); t = np.array(tip, float); axis = t - b; axis /= np.linalg.norm(axis) or 1
    x = np.cross(axis, (0, 0, 1.) if abs(axis[2]) < .9 else (1., 0, 0)); x /= np.linalg.norm(x); y = np.cross(axis, x)
    k0 = len(p.F); p.apart = True
    ring = [p.v(*(b + r * (x * cos(tau * i / n + turn) + y * sin(tau * i / n + turn)))) for i in range(n)]; apex = p.v(*t); p.apart = False
    for i in range(n): p.tri(ring[i], ring[(i + 1) % n], apex, cols[i % len(cols)])
    p._look(k0, None, b + axis * np.linalg.norm(t - b) * .25)


def crystal(p, base, r, h, lean=(0, 0), R=random, cols=CRY, n=5):
    x, y, z = base; t = R.uniform(0, 6.3); k0 = len(p.F)
    def ring(f, rr): return [(x + lean[0] * f + rr * cos(t + i * tau / n), y + h * f, z + lean[1] * f + rr * sin(t + i * tau / n)) for i in range(n)]
    p.apart = True; a = p.pts(ring(0, r)); b = p.pts(ring(.7, r * .88)); tip = p.v(x + lean[0], y + h, z + lean[1]); p.apart = False
    for i in range(n):
        j = (i + 1) % n; p.quad(a[i], a[j], b[j], b[i], cols[i % len(cols)]); p.tri(b[i], b[j], tip, cols[(i + 1) % len(cols)])
    p._look(k0, None, (x + lean[0] * .4, y + h * .4, z + lean[1] * .4))


def boulder(p, c, rx, ry, rz, cols, R=random, n=6):
    """A broken lump standing on c: a foot ring, a shoulder ring, a flat crooked top."""
    x, y, z = c; t = R.uniform(0, 6.3); k0 = len(p.F)
    j = lambda: R.uniform(.72, 1.18)
    def ring(f, k):
        out = []
        for i in range(n):
            a = t + i * tau / n + R.uniform(-.25, .25); m = k * j(); out.append((x + rx * m * cos(a), y + ry * f * R.uniform(.85, 1.15), z + rz * m * sin(a)))
        return out
    p.apart = True; A = p.pts(ring(0, 1)); B = p.pts(ring(.62, .92)); C = p.pts(ring(.97, .48)); p.apart = False
    for i in range(n):
        k = (i + 1) % n; p.quad(A[i], A[k], B[k], B[i], cols[1 % len(cols)], i % 2); p.quad(B[i], B[k], C[k], C[i], cols[0], i % 2)
    p.cap(C, cols[0])
    p._look(k0, None, (x, y + ry * .35, z))


def slab(p, pts, u, col, look=(0, 1, 0)):
    p.pane([(x, u, z) for x, z in pts], col, look=look)


def see(p, faces_from, alpha):
    p.alpha[faces_from:] = [alpha] * (len(p.F) - faces_from)


def clip_disc(poly, r, n=40):
    """A convex polygon (tiles) kept inside an n-gon of radius r."""
    for k in range(n):
        a = tau * (k + .5) / n; nx, nz = sin(a), cos(a); lim = r * cos(math.pi / n); out = []
        for i, q in enumerate(poly):
            s = poly[i - 1]; dq, ds = q[0] * nx + q[1] * nz - lim, s[0] * nx + s[1] * nz - lim
            if dq <= 0:
                if ds > 0: out.append(s + (q - s) * ds / (ds - dq))
                out.append(q)
            elif ds <= 0: out.append(s + (q - s) * ds / (ds - dq))
        poly = out
        if not poly: break
    return poly


def thin(poly, tol=.12):
    out = []
    for q in poly:
        if not out or np.linalg.norm(q - out[-1]) > tol: out.append(q)
    if len(out) > 2 and np.linalg.norm(out[0] - out[-1]) <= tol: out.pop()
    return out


# ================================================================ the floor: a salt pan
def pan(R, apart=1.42):
    """Seeds thrown so that none stand close: cells of many shapes and sizes. -> (cells in tiles, the edges between them)"""
    seeds = []; lim = FLOOR_R + 2.4
    for i in range(6000):
        x, z = R.uniform(-lim, lim), R.uniform(-lim, lim)
        if math.hypot(x, z) > lim: continue
        near = apart * (1 + .45 * sin(x * .9 + 1) * sin(z * .8))
        if all((x - a) ** 2 + (z - b) ** 2 > near ** 2 for a, b in seeds): seeds.append((x, z))
    V = Voronoi(np.array(seeds)); cells = []
    for i, (x, z) in enumerate(seeds):
        reg = V.regions[V.point_region[i]]
        if not reg or -1 in reg: continue
        poly = [V.vertices[k].copy() for k in reg]; c = np.mean(poly, 0); poly.sort(key=lambda q: math.atan2(q[1] - c[1], q[0] - c[0]))
        poly = thin(clip_disc(poly, FLOOR_R + .02), .04)
        if len(poly) >= 3: cells.append(poly)
    edges = []
    for a, b in V.ridge_vertices:
        if a < 0 or b < 0: continue
        p, q = V.vertices[a].copy(), V.vertices[b].copy(); lim = FLOOR_R - .08
        if np.linalg.norm(p) > lim and np.linalg.norm(q) > lim: continue
        for u, w in ((p, q), (q, p)):
            if np.linalg.norm(u) > lim:
                d = u - w; A = d @ d; B = 2 * w @ d; C = w @ w - lim ** 2; t = (-B + math.sqrt(max(0, B * B - 4 * A * C))) / (2 * A); u[:] = w + d * t
        if np.linalg.norm(p - q) > .05: edges.append((p, q))
    return cells, edges


def floor(p, R):
    cs, edges = pan(random.Random(23))
    p.part('cell')
    for poly in cs:
        c = np.mean(poly, 0); d = np.linalg.norm(c)
        col = CELL_WET[R.choice((0, 1))] if d < 3.1 + .5 * sin(math.atan2(c[0], c[1]) * 3) else CELL[R.choice((0, 0, 1, 1, 2, 3))]
        if 4.55 < d < 7.0: col = TRACK[R.choice((0, 1))]
        P = [(x * T, U + 2.2, z * T) for x, z in poly]; mid = (c[0] * T, U + R.uniform(-.6, .4), c[1] * T)
        for i in range(len(P)): p.pane([mid, P[i - 1], P[i]], col)
    p.part('ridge')                                                                   # salt that has pushed up where two cells meet
    for a, b in edges:
        d = b - a; n = np.linalg.norm(d); s = np.array((-d[1], d[0])) / n; m = (a + b) / 2 + s * R.uniform(-.07, .07) * min(1, n)
        w = R.uniform(.035, .06); col = RIDGE[R.choice((0, 0, 1))]
        for u, v in ((a, m), (m, b)):
            e = v - u; e = e / (np.linalg.norm(e) or 1) * .02; u2, v2 = u - e, v + e
            t = lambda q, up: (q[0] * T, U + up, q[1] * T)
            for side in (-1, 1):
                p.pane([t(u2 + s * w * side, 2.4), t(v2 + s * w * side, 2.4), t(v2, 6.6), t(u2, 6.6)], col)


HAND_PALM = [(-.52, -.30), (-.50, .34), (-.22, .58), (.26, .56), (.50, .28), (.46, -.32), (.16, -.52), (-.30, -.52)]     # (forward, side) in tiles


def handprint(p, c, head, side, R, k=1.0):
    """One print of a great hand on the floor: palm, four fingers, a thumb. head: the way he was going (radians from north)."""
    fx, fz = sin(head), cos(head); sx, sz = cos(head), -sin(head)
    W = lambda f, s: ((c[0] + (fx * f + sx * s * side) * k) * T, (c[1] + (fz * f + sz * s * side) * k) * T)
    slab(p, [W(f, s) for f, s in HAND_PALM], U + 7.2, WORN)
    def lip(a, b, wid=.065):
        d = np.array((b[0] - a[0], b[1] - a[1])); d = d / (np.linalg.norm(d) or 1); n = np.array((d[1], -d[0]))
        if n[0] < 0: n = -n
        slab(p, [W(*a), W(a[0] + n[0] * wid, a[1] + n[1] * wid), W(b[0] + n[0] * wid, b[1] + n[1] * wid), W(*b)], U + 8.6, LIP)
    for a, b in zip(HAND_PALM[3:6], HAND_PALM[4:7]): lip(a, b)
    for i, s in enumerate((-.42, -.14, .15, .43)):
        ln = (.6, .8, .82, .64)[i] * R.uniform(.92, 1.08); w = .112; splay = s * .34
        f0 = .34; f1 = f0 + ln + .12
        slab(p, [W(f0, s - w), W(f0, s + w), W(f1, s + splay + w * .85), W(f1 + .16, s + splay), W(f1, s + splay - w * .85)], U + 7.2, WORN)
        lip((f1, s + splay + w * .85), (f1 + .16, s + splay)); lip((f1 + .16, s + splay), (f1, s + splay - w * .85))
    slab(p, [W(-.22, .66), W(.12, .72), W(.40, 1.02), W(.30, 1.14), W(.05, 1.00), W(-.30, .80)], U + 7.2, WORN)


def marks(p, R):
    p.part('stain')                                                                   # where he weeps when nothing is happening
    for r, col, up, n in ((2.55, WORN, 7.0, 22), (1.35, WORN2, 7.6, 16)):
        e = [r * (1 + .17 * sin(3 * i + r) + R.uniform(-.09, .09)) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n; a, b = tau * i / n, tau * j / n
            slab(p, [(0, 0), (e[i] * T * sin(a), e[i] * T * cos(a)), (e[j] * T * sin(b), e[j] * T * cos(b))], U + up, col)
    p.part('prints')                                                                  # blind, he has gone round on his knuckles: the ring is worn
    n = 11
    for i in range(n):
        a = tau * i / n + .12; side = 1 if i % 2 else -1; r = 5.75 + side * .5 + R.uniform(-.12, .12); c = (r * sin(a), r * cos(a))
        if gap(deg(a), 180, 9): continue
        head = a + math.pi / 2 + R.uniform(-.12, .12); handprint(p, c, head, side, R, 1.05)
        p.part('drag'); f = np.array((sin(head), cos(head))); q = np.array((f[1], -f[0]))
        for k in (-.3, -.02, .27):
            a0 = np.array(c) - f * (.62 + R.uniform(-.05, .1)) + q * k; a1 = a0 - f * R.uniform(.55, 1.05) + q * R.uniform(-.1, .1)
            slab(p, [tuple(x * T) for x in (a0 + q * .045, a1, a0 - q * .045)], U + 7.1, WORN)
        p.part('prints')
    p.part('pool')                                                                    # the wet heart of the figure, ragged, under him
    N = 44; e = [3.55 + .34 * sin(5 * tau * i / N + 1) + .2 * sin(11 * tau * i / N) for i in range(N)]
    for i in range(N):
        j = (i + 1) % N; a, b = tau * i / N, tau * j / N
        slab(p, [(0, 0), (e[i] * T * sin(a), e[i] * T * cos(a)), (e[j] * T * sin(b), e[j] * T * cos(b))], U + 6.75, POOLW)
        slab(p, [(e[i] * T * sin(a), e[i] * T * cos(a)), ((e[i] + .3) * T * sin(a), (e[i] + .3) * T * cos(a)), ((e[j] + .3) * T * sin(b), (e[j] + .3) * T * cos(b)), (e[j] * T * sin(b), e[j] * T * cos(b))], U + 7.5, RUN)
    p.part('run')                                                                     # his tears have found their ways down to the brine: that is what the brine is
    for n, a0 in enumerate((28, 96, 150, 228, 318)):
        Q = random.Random(300 + n); r = 3.6; t = rad(a0); pts = []; drift = 0.
        while r < FLOOR_R + .02:
            drift = max(-.09, min(.09, drift + Q.uniform(-.06, .06))); t += drift * (3.0 / max(r, 2.2))
            t += (rad(a0) - t) * .12
            pts.append(np.array((r * sin(t), r * cos(t)))); r += .38
        pts.append(np.array((FLOOR_R * sin(t), FLOOR_R * cos(t))))
        m = len(pts) - 1
        for i in range(m):
            u, w_ = pts[i], pts[i + 1]; d = w_ - u; d = d / (np.linalg.norm(d) or 1); q = np.array((-d[1], d[0]))
            wa = (.24 - .12 * i / m + .04 * sin(i * 2.1 + n)) * 1.9; wb = (.24 - .12 * (i + 1) / m + .04 * sin((i + 1) * 2.1 + n)) * 1.9
            if i == m - 1: wb *= 2.4
            a_, b_ = u - d * .04, w_ + d * .04
            slab(p, [tuple(x * T) for x in (a_ + q * wa, b_ + q * wb, b_ - q * wb, a_ - q * wa)], U + 7.4 + .02 * (i % 2), RUN)
            for side in (-1, 1):
                if Q.random() < .8: slab(p, [tuple(x * T) for x in (u + q * side * wa, w_ + q * side * wb, w_ + q * side * (wb + .05), u + q * side * (wa + .06))], U + 8.2, TIDE)
    p.part('tide')                                                                    # the floods that have dried: broken pale lines
    for r, seed in ((7.75, 1), (8.45, 2)):
        n = 120
        for i in range(n):
            a, b = tau * i / n, tau * (i + 1) / n
            if sin(a * 7 + seed * 2) + sin(a * 13 + seed) < -.55: continue
            f = lambda a: r + .12 * sin(a * 9 + seed) + .07 * sin(a * 23)
            slab(p, [(f(a) * T * sin(a), f(a) * T * cos(a)), (f(b) * T * sin(b), f(b) * T * cos(b)), ((f(b) + .07) * T * sin(b), (f(b) + .07) * T * cos(b)), ((f(a) + .07) * T * sin(a), (f(a) + .07) * T * cos(a))], U + 7.8, TIDE)
    p.part('crack')
    for a0, r0, steps in ((38, 2.7, 9), (165, 3.3, 8), (262, 2.5, 10), (318, 6.2, 5), (100, 6.6, 4)):
        q = np.array((r0 * sin(rad(a0)), r0 * cos(rad(a0)))); d = q / np.linalg.norm(q)
        for i in range(steps):
            d = d + np.array((R.uniform(-.6, .6), R.uniform(-.6, .6))); d /= np.linalg.norm(d); e = q + d * R.uniform(.35, .62)
            if np.linalg.norm(e) > FLOOR_R - .3: break
            s = np.array((-d[1], d[0])); w = .035 * (1 - i / steps) + .008
            slab(p, [tuple(x * T) for x in (q + s * w, e + s * w * .6, e - s * w * .6, q - s * w)], U + 8.0, CRACK); q = e


def litter(p, R):
    p.part('litter', flat=True)                                                                  # salt knocked off the shelf, thickest at the edge
    for i in range(80):
        a = R.uniform(0, 360); r = FLOOR_R - abs(R.gauss(0, .55)) - .05
        if r < 7.2 or gap(a, 180, 7): continue
        x, _, z = at(a, r); s = R.uniform(10, 21) * (1.6 if r > 8.5 else 1)
        boulder(p, (x, U + 3, z), s, s * .7, s * R.uniform(.6, 1.2), (CELL[0], CRUST) if R.random() < .7 else (CRUSTL, CRUST), R, n=3)
    for i in range(14):
        a = R.uniform(0, 360); x, _, z = at(a, R.uniform(8.55, 8.85))
        if gap(a, 180, 8): continue
        for _ in range(R.choice((2, 3, 4))):
            crystal(p, (x + R.uniform(-22, 22), U + 2, z + R.uniform(-22, 22)), R.uniform(6, 10), R.uniform(18, 38), (R.uniform(-9, 9), R.uniform(-9, 9)), R, n=4)


# ================================================================ the salt shelf round the floor
N_RIM = 48


def rim_radius(k, R0):
    return R0 + .2 * sin(k * 2.3) + .13 * sin(k * 5.1 + 2)


def rim(p, R):
    p.part('lip')                                                                     # the crisp white edge the floods have left: where one may stand ends
    n = 132
    for i in range(n):
        a, b = 360 * i / n, 360 * (i + 1) / n
        if gap((a + b) / 2, 180, 8.4): continue
        f = lambda t: FLOOR_R - .02 + .05 * sin(rad(t) * 29) + .03 * sin(rad(t) * 53)
        w = lambda t: .2 + .06 * sin(rad(t) * 19 + 2)
        p.pane([at(a, f(a), U + 17), at(b, f(b), U + 17), at(b, f(b) + w(b), U + 19), at(a, f(a) + w(a), U + 19)], EDGE[i % 7 in (2, 5)])
        p.pane([at(a, f(a) - .03, U + 3), at(b, f(b) - .03, U + 3), at(b, f(b), U + 17), at(a, f(a), U + 17)], EDGE[1], look=(0, 1, 0))
    p.part('shelf')
    A = [360 * k / N_RIM for k in range(N_RIM + 1)]
    ro = [rim_radius(k % N_RIM, 10.12) for k in range(N_RIM + 1)]
    mid = [rim_radius((k + 7) % N_RIM, 9.55) for k in range(N_RIM + 1)]
    for k in range(N_RIM):
        a, b = A[k], A[k + 1]
        if gap((a + b) / 2, 180, 8.4): continue
        ya = U + 11 + 6 * sin(k * 1.7); yb = U + 11 + 6 * sin((k + 1) * 1.7)
        p.plate([at(a, FLOOR_R - .02, U + 1), at(b, FLOOR_R - .02, U + 1), at(b, mid[k + 1], yb), at(a, mid[k], ya)], 6, CRUST, joint=2.4, edge=5, side=SHELF[0], tilt=1.5, rnd=R)
        p.plate([at(a, mid[k], ya), at(b, mid[k + 1], yb), at(b, ro[k + 1], U - 10), at(a, ro[k], U - 10)], 9, CRUSTL if R.random() < .3 else CRUST, joint=2.4, edge=8, side=SHELF[0], tilt=3, rnd=R, chip=.3)
        for j, (u0, u1, i0, i1, col) in enumerate(((U - 10, U - 34, 0, -.14, SHELF[0]), (U - 34, 18, -.14, .02, SHELF[1]), (18, -10, .02, -.08, SHELF[2]))):
            m = (a + b) / 2 + R.uniform(-1.4, 1.4); bulge = R.uniform(.02, .13)
            out = np.array(at((a + b) / 2, 1, 0))
            for x, y, rx, ry in ((a, m, ro[k], (ro[k] + ro[k + 1]) / 2 + bulge), (m, b, (ro[k] + ro[k + 1]) / 2 + bulge, ro[k + 1])):
                p.pane([at(x, rx + i0, u0), at(y, ry + i0, u0), at(y, ry + i1, u1), at(x, rx + i1, u1)], col, look=out)
    p.part('foam')
    n = 150
    for i in range(n):
        a, b = 360 * i / n, 360 * (i + 1) / n
        if gap((a + b) / 2, 180, 8): continue
        f = lambda a: rim_radius(a / 360 * N_RIM, 10.08) + .03 * sin(rad(a) * 31)
        w = lambda a: .09 + .07 * sin(rad(a) * 17 + 1)
        p.pane([at(a, f(a), 8), at(b, f(b), 8), at(b, f(b) + max(.02, w(b)), 8), at(a, f(a) + max(.02, w(a)), 8)], FOAM)


def icicles(p, R):
    """Salt stalactites under the lip of the shelf, over the brine."""
    p.part('icicle')
    a = 0.
    while a < 360:
        a += R.uniform(1.4, 3.1)
        if gap(a, 180, 9): continue
        r = rim_radius(a / 360 * N_RIM, 10.12) + .04; k = R.random(); ln = R.uniform(24, 60) if k < .8 else R.uniform(70, 116)
        top = U - 8 - R.uniform(0, 8); x, _, z = at(a, r); ln = min(ln, 66)
        cone(p, (x, top, z), (x, max(2, top - ln), z), R.uniform(8, 15), ICE, n=4, turn=R.uniform(0, 1))


def shelf_salt(p, R):
    """Crystals that have grown on the shelf: low on the near side, never tall enough to hide a player."""
    p.part('cry', flat=True)
    a = 0.
    while a < 360:
        a += R.uniform(11, 19)
        if gap(a, 180, 11): continue
        pier = max(0, 1 - min(abs((a - t + 180) % 360 - 180) for t in (45, 135, 225, 315)) / 18)
        r = R.uniform(9.66, 9.95); x, _, z = at(a, r); s = R.uniform(.95, 1.45) + pier * .5
        for i in range(R.choice((3, 4, 4, 5))):
            dx, dz = R.uniform(-34, 34) * s, R.uniform(-34, 34) * s
            crystal(p, (x + dx, U + 4, z + dz), R.uniform(10, 17) * s, R.uniform(30, 66) * s * (1.5 if i == 0 else 1), (dx * .5, dz * .5), R)


def on_track(a):
    return any(gap(a, t, w) for t, w in ((28, 17), (108, 12), (246, 12), (292, 10), (340, 12), (204, 8), (70, 8)))


def rails(p, R):
    p.part('sleeper')
    a = 0.
    while a < 360:
        a += 5.2
        if gap(a, 180, 9) or not on_track(a): continue
        t = a + R.uniform(-.8, .8); p.beam(at(t, 9.22, U + 14), at(t, 9.66, U + 16), 17, 9, WOOD[R.choice((0, 1, 1))], chamfer=0)
    p.part('rail')
    for r in (9.3, 9.58):
        n = 60
        for i in range(n):
            a, b = 360 * i / n, 360 * (i + 1) / n
            if gap((a + b) / 2, 180, 8) or not on_track((a + b) / 2): continue
            p.beam(at(a, r, U + 23), at(b, r, U + 23), 9, 8, IRONL)


def tub(p, c, head, load, R, tipped=0.):
    """A mine tub on the rails, heaped with what was cut from him."""
    x, y, z = c; p.part('tub'); t = deg(head)
    W = lambda a, u, d: (x + a * cos(head) + d * sin(head), y + u, z - a * sin(head) + d * cos(head))
    def ring(u, w, d): return [W(-w, u, -d), W(w, u, -d), W(w, u, d), W(-w, u, d)]
    p.solid([ring(18, 30, 46), ring(70, 46, 62)], lambda b, k: WOOD[1] if k % 2 else WOOD[2], top=ROSED if load else WOOD[0])
    p.solid([ring(62, 49, 65), ring(74, 49, 65)], IRON, top=False, bottom=False)
    for sa in (-1, 1):
        for sd in (-1, 1): p.turned(W(sa * 36, 14, sd * 30), [(-5, 14), (5, 14)], IRONL, n=8, axis=tuple(np.array(W(1, 0, 0)) - np.array(W(0, 0, 0))))
    if load:                                                                          # broken lumps heaped over the brim: many small ones, so that it cannot be read as a head
        p.part('load', flat=True)
        for i, (a_, u_, d_) in enumerate(((-24, 64, -34), (20, 66, -26), (-8, 70, 8), (26, 64, 30), (-28, 64, 34), (4, 86, -10), (-12, 84, 22), (6, 100, 4))):
            boulder(p, W(a_ + R.uniform(-6, 6), u_, d_ + R.uniform(-6, 6)), R.uniform(17, 25), R.uniform(18, 30), R.uniform(17, 25), ((ROSEL, ROSE), (CRY[0], CRUSTL), (ROSE, ROSED))[i % 3], R, n=4)


def tubs(p, R):
    for t, load in ((24, 1), (31.5, 1), (108, 1), (246, 1), (292, 1), (339, 1)):
        x, _, z = at(t, 9.36); tub(p, (x, U + 14, z), rad(t + 90), load, R)


def shelf_things(p, R):
    """What the miners left on the shelf: picks in the salt, sacks, buckets, coils of rope, rose salt knocked into heaps."""
    p.part('thing', flat=True)
    for t in (13, 60, 79, 150, 214, 263, 285, 355):
        r = 9.78; k = R.randrange(3); x, _, z = at(t, r)
        if k == 0:                                                                 # a pick stood in the crust
            top = (x + R.uniform(-20, 20), U + 92, z + R.uniform(-20, 20)); p.beam((x, U + 4, z), top, 11, 11, WOOD[3])
            f = frame(t); a = np.array(top) + f(-40, -12, 0) - f(0, 0, 0); b = np.array(top) + f(40, -12, 0) - f(0, 0, 0)
            p.beam(tuple(a), tuple(np.array(top) + (0, 4, 0)), 10, 10, IRONL, taper=2.0); p.beam(tuple(np.array(top) + (0, 4, 0)), tuple(b), 20, 20, IRONL, taper=.4)
        elif k == 1:                                                               # sacks of salt
            for i in range(3):
                dx, dz = R.uniform(-55, 55), R.uniform(-55, 55)
                p.turned((x + dx, U + 6, z + dz), [(0, 26), (16, 34), (40, 27), (52, 9), (64, 16)], (WOOD[4], h_sack), n=7)
        else:                                                                      # a heap of what was cut
            for i in range(5):
                dx, dz = R.uniform(-60, 60), R.uniform(-50, 50)
                boulder(p, (x + dx, U + 6, z + dz), R.uniform(20, 36), R.uniform(20, 44), R.uniform(18, 30), (ROSEL, ROSE) if i < 2 else (CRUSTL, CRUST), R, n=5)


h_sack = h(7, 2, 34)


# ================================================================ the brine
def shore(a, j):
    """The j-th line of the water, tiles out, at compass angle a (degrees)."""
    base = (9.5, 10.5, 10.85, 11.3, 11.95, 12.8, 13.8, 17.0)[j]
    w = (0, .03, .07, .13, .22, .34, .5, 0)[j]
    return base + w * (.6 * sin(rad(a) * 8 + j) + .4 * sin(rad(a) * 19 + 2 * j))


def brine(p, R):
    p.part('water'); n = 96
    for j in range(7):
        for i in range(n):
            a, b = 360 * i / n, 360 * (i + 1) / n
            p.pane([at(a, shore(a, j), 6), at(b, shore(b, j), 6), at(b, shore(b, j + 1), 6), at(a, shore(a, j + 1), 6)], BRINE[j])


def floes(p, R):
    p.part('floe')
    for i in range(16):
        a = R.uniform(0, 360); r = R.uniform(10.6, 13.2)
        if gap(a, 180, 10): continue
        x, _, z = at(a, r); s = R.uniform(14, 46); n = R.choice((5, 6, 7)); t = R.uniform(0, 6)
        pts = [(x + s * R.uniform(.6, 1.2) * cos(t + tau * k / n), z + s * R.uniform(.6, 1.2) * sin(t + tau * k / n)) for k in range(n)]
        slab(p, pts, 11, CRUSTL if R.random() < .4 else CRUST)
        if s > 30 and R.random() < .6:
            for k in range(3): crystal(p, (x + R.uniform(-16, 16), 9, z + R.uniform(-16, 16)), 8, R.uniform(20, 44), (R.uniform(-8, 8), R.uniform(-8, 8)), R, n=4)


def drowned(p, R):
    """What the water took."""
    p.part('drowned')
    for t, r, lean in ((66, 11.4, 1), (158, 11.3, -1), (293, 11.6, 1)):              # posts of an older floor
        for k in range(4):
            x, _, z = at(t + k * 3.2 * lean, r + R.uniform(-.25, .25)); hh = R.uniform(30, 120)
            p.beam((x, -10, z), (x + R.uniform(-14, 14), hh, z + R.uniform(-14, 14)), 22, 22, WOOD[R.choice((0, 1))], chamfer=3)
    for t, r, dt in ((248, 11.5, 9), (336, 12.0, -8)):                               # ladders going down
        a = np.array(at(t, r, -20)); b = np.array(at(t + dt, r + .9, 70))
        side = np.array(at(t + 90, .2, 0))
        for s in (-1, 1): p.beam(tuple(a + side * s), tuple(b + side * s), 13, 13, WOOD[2])
        for k in range(1, 6): c = a + (b - a) * k / 6; p.beam(tuple(c - side * 1.15), tuple(c + side * 1.15), 9, 9, WOOD[3])


# ================================================================ the wall of the mine
def wall_height(t):
    base = 470 + 80 * cos(rad(t))                      # higher behind him, lower on the side one comes in by
    if gap(t, 180, 55): base = 200 + 180 * (abs((t - 180 + 180) % 360 - 180) / 55)
    return base


BANDS = [(0, 46, ROCKDD), (46, 68, SEAMD), (68, 84, SEAM), (84, 176, ROCKD), (176, 196, ROCK), (196, 232, VEIN), (232, 254, VEIND), (254, 330, ROCK), (330, 362, SEAMD), (362, 700, ROCKL)]


def column(p, t, r, wide, deep, height, R, shade=0, n=6):
    """One buttress of the face: a crooked polygon, its rings at the heights where the strata run, so that the seams go on from one to the next."""
    cx, _, cz = at(t, r); W = frame(t)
    foot = []
    for i in range(n):
        a = tau * (i + .5) / n; foot.append((sin(a) * wide * R.uniform(.82, 1.2), cos(a) * deep * R.uniform(.75, 1.2)))
    levels = [0, 46, 68, 84, 176, 196, 232, 254, 330, 362]
    levels = [u for u in levels if u < height - 26] + [height]
    O = W(0, 0, 0)
    def ring(u, k):
        f = u / max(height, 1); out = []
        for a, d in foot:
            step = .10 if k in (3, 6, 9) else 0                                     # a ledge under a seam
            m = 1 - .34 * f ** 2 - step + R.uniform(-.06, .06)
            q = W(a * m, u + (R.uniform(-16, 16) if 0 < k < len(levels) - 1 else 0) * (k in (4, 7)) + (R.uniform(-90, 70) if k == len(levels) - 1 else 0), d * m) - O
            out.append((cx + q[0], q[1], cz + q[2]))
        return out
    L = [ring(u, k) for k, u in enumerate(levels)]
    def col(b, k):
        u = levels[b]; c = next(c for lo, hi, c in BANDS if lo <= u < hi)
        return c
    p.solid(L, col, bottom=False, top=False)
    crown = L[-1]; mx = sum(q[0] for q in crown) / n; mz = sum(q[2] for q in crown) / n; my = sum(q[1] for q in crown) / n
    peak = (mx + R.uniform(-40, 40), my + R.uniform(40, 150), mz + R.uniform(-40, 40)); k0 = len(p.F); p.apart = True
    ring_ = p.pts(crown); tip = p.v(*peak); p.apart = False
    for i in range(n): p.tri(ring_[i], ring_[(i + 1) % n], tip, (ROCK, ROCKD, ROCKL)[(i + shade) % 3] if height > 250 else ROCKL)
    p._look(k0, None, (mx, my - 120, mz))
    if R.random() < .3: crystal(p, (mx + R.uniform(-50, 50), my - 20, mz + R.uniform(-50, 50)), R.uniform(20, 34), R.uniform(90, 170), (R.uniform(-30, 30), R.uniform(-30, 30)), R, cols=(VEIN, VEIND, SEAMD))
    return L


def wall(p, R):
    p.part('face', flat=True)
    t = 0.
    while t < 360:
        step = R.uniform(7.2, 10.5); m = t + step / 2
        if not gap(m, 180, 8.5) and not gap(m, 0, 12):
            hh = wall_height(m) * R.uniform(.78, 1.12)
            column(p, m, R.uniform(15.95, 16.45), step / 360 * tau * 15.4 * T * .62, R.uniform(105, 190), hh, R)
        t += step
    p.part('back', flat=True)
    t = 4.
    while t < 360:
        step = R.uniform(9, 14); m = t + step / 2
        if not gap(m, 180, 9):
            hh = wall_height(m) * R.uniform(1.05, 1.36)
            column(p, m, R.uniform(16.7, 17.2), step / 360 * tau * 16.9 * T * .66, R.uniform(100, 150), hh, R)
        t += step
    p.part('foot', flat=True)                                                        # rock and salt fallen at the foot, in the water
    a = 0.
    while a < 360:
        a += R.uniform(5, 11)
        if gap(a, 180, 10) or gap(a, 0, 11): continue
        r = R.uniform(14.0, 14.75); x, _, z = at(a, r)
        boulder(p, (x, -8, z), R.uniform(60, 130), R.uniform(46, 150), R.uniform(50, 110), (ROCK, ROCKD), R, n=6)
        if R.random() < .55:
            x2, _, z2 = at(a + R.uniform(-2, 2), r - R.uniform(.3, .6))
            for i in range(R.choice((3, 4, 5))):
                dx, dz = R.uniform(-44, 44), R.uniform(-44, 44)
                crystal(p, (x2 + dx, -4, z2 + dz), R.uniform(14, 26), R.uniform(50, 130) * (1.5 if i == 0 else 1), (dx * .55, dz * .55), R)


def wall_dress(p, R):
    """Salt that has run down the face, crystals on the ledges, the miners' timber set against it."""
    p.part('drip')
    for i in range(150):
        a = R.uniform(0, 360)
        if gap(a, 180, 12) or gap(a, 0, 13): continue
        u = R.choice((196, 196, 330, 330, 84, 176))
        if u > wall_height(a) * .8: u = 84
        r = 15.3 - 1.0 * (1 - .3 * (u / 500) ** 2) - R.uniform(-.05, .12); x, _, z = at(a, r)
        cone(p, (x, u + 6, z), (x, u - R.uniform(34, 100), z), R.uniform(9, 17), ICE, n=4, turn=R.uniform(0, 1))
    p.part('ledge')
    for i in range(12):
        a = R.uniform(0, 360)
        if gap(a, 180, 16) or gap(a, 0, 14): continue
        u = R.choice((68, 196, 330))
        if u > wall_height(a) * .75: u = 68
        x, _, z = at(a, R.uniform(14.2, 14.55))
        for k in range(R.choice((3, 4))):
            dx, dz = R.uniform(-36, 36), R.uniform(-36, 36)
            crystal(p, (x + dx, u - 6, z + dz), R.uniform(9, 17), R.uniform(34, 80), (dx * .7, dz * .7), R)
    p.part('veincry', flat=True)                                                     # where the seam comes through, it grows out of the rock
    for t in (33, 57, 79, 101, 124, 146, 168, 192, 214, 236, 259, 281, 304, 327):
        hh = 196
        if wall_height(t) < 270: hh = 90
        x, _, z = at(t + R.uniform(-2, 2), 14.05)
        cx_, _, cz_ = at(t, 1); ux, uz = -cx_ / T, -cz_ / T
        for k in range(R.choice((4, 5, 6))):
            dx, dz = R.uniform(-48, 48), R.uniform(-48, 48); ln = R.uniform(60, 130) * (1.5 if k == 0 else 1)
            crystal(p, (x + dx, hh - 16 + R.uniform(-20, 20), z + dz), R.uniform(11, 20), ln, (ux * ln * .55 + R.uniform(-30, 30), uz * ln * .55 + R.uniform(-30, 30)), R, cols=(VEIN, ROSEL if k % 2 else VEIN, VEIND))
    p.part('prop')
    for t in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5):
        hh = 536
        for dt in (-6.9, 6.9):
            p.beam(at(t + dt, 13.95, -10), at(t + dt, 14.5, hh), 40, 40, WOOD[1], chamfer=6)
        p.beam(at(t - 8.3, 14.48, hh - 4), at(t + 8.3, 14.48, hh - 4), 46, 36, WOOD[2], chamfer=6)


def adit(p, t, r, wide, high, R, lit=True):
    """A working cut into the face: a black mouth in heavy timber, a lamp far inside."""
    W = frame(t); look = tuple(-(W(0, 0, 1) - W(0, 0, 0)))
    p.part('mouth')
    p.pane([tuple(W(a, u, r * T + 40)) for a, u in ((-wide, -10), (wide, -10), (wide, high * .78), (wide * .62, high), (-wide * .62, high), (-wide, high * .78))], DARK, look=look)
    if lit:
        for a, u, s in ((-wide * .3, high * .5, 18), (wide * .38, high * .34, 11)):
            p.pane([tuple(W(a + s * x, u + s * y, r * T + 34)) for x, y in ((-.7, -1), (.7, -1), (.8, .8), (-.8, .8))], GLASSD, look=look)
    p.part('frame')
    for s in (-1, 1):
        p.beam(tuple(W(s * (wide + 26), -12, r * T)), tuple(W(s * (wide + 6), high * .8, r * T)), 52, 52, WOOD[1], chamfer=8)
        p.beam(tuple(W(s * (wide + 8), high * .76, r * T)), tuple(W(s * wide * .56, high + 14, r * T)), 36, 36, WOOD[2], chamfer=6)
        for u in (high * .24, high * .55):
            p.beam(tuple(W(s * (wide + 16), u, r * T - 4)), tuple(W(s * (wide + 16), u + 20, r * T - 4)), 66, 62, IRON, chamfer=6)
    p.beam(tuple(W(-wide * .78, high + 22, r * T - 6)), tuple(W(wide * .78, high + 22, r * T - 6)), 52, 48, WOOD[2], chamfer=8)
    p.beam(tuple(W(-wide * .9, high + 64, r * T + 10)), tuple(W(wide * .9, high + 58, r * T + 10)), 36, 40, WOOD[0], chamfer=6)


def adits(p, R):
    adit(p, 0, 15.1, 270, 390, R, lit=False)
    for t in (90, 270): adit(p, t, 14.7, 110, 230, R)


# ================================================================ the way in
def way(p, R):
    p.part('plank'); z = -FLOOR_R + .05
    while z > -27.4:
        d = R.uniform(.34, .46)
        xs = [-1.42 + R.uniform(-.07, .07), R.uniform(-.4, .4), 1.42 + R.uniform(-.07, .07)]
        for x0, x1 in zip(xs, xs[1:]):
            p.board(((x0 + x1) / 2 * T, U - 12 + R.uniform(-1.5, 1.5), (z - d / 2) * T), ((x1 - x0) * T - 6, 16, d * T - 6), WOOD[R.choice((1, 2, 2, 3))], chamfer=2, turn=R.uniform(-1.2, 1.2))
        z -= d
    p.part('beam')
    for x in (-1.3, 1.3):
        p.beam((x * T, U - 26, -FLOOR_R * T + 30), (x * T, U - 26, -27.3 * T), 40, 34, WOOD[0], chamfer=4)
    for z in (-9.9, -11.3, -12.7, -14.1, -15.5):
        for x in (-1.55, 1.55):
            p.beam((x * T, -16, z * T), (x * T, U + 56 + R.uniform(-6, 8), z * T), 30, 30, WOOD[1], chamfer=5)
        p.beam((-1.55 * T, U - 60, z * T), (1.55 * T, U - 60, z * T), 20, 24, WOOD[0])
    p.part('rope')
    for x in (-1.55, 1.55):
        for z0 in (-9.9, -11.3, -12.7, -14.1):
            p.rope([(x * T, U + 48, z0 * T), (x * T, U + 30, (z0 - .7) * T), (x * T, U + 48, (z0 - 1.4) * T)], 5, ROPE)
    p.part('rail')
    for x in (-.42, .42):
        p.beam((x * T, U + 6, -9.1 * T), (x * T, U + 6, -27.2 * T), 9, 8, IRONL)


def south_mouth(p, R):
    """The gallery one comes by: low rock either side of the planks, timber sets along it, lamps on two of them. Nothing overhead: it would hide the player."""
    p.part('gate', flat=True)
    z = -15.0
    while z > -27:
        for s in (-1, 1):
            x = s * R.uniform(2.35, 2.85); h_ = R.uniform(90, 210) if z < -16 else R.uniform(130, 250)
            boulder(p, (x * T, -10, z * T), R.uniform(90, 140), h_ + U, R.uniform(80, 130), (ROCKL, ROCKD), R, n=6)
            boulder(p, (s * R.uniform(3.6, 5.2) * T, -10, (z - R.uniform(0, .8)) * T), R.uniform(120, 190), R.uniform(150, 330), R.uniform(100, 160), (ROCK, ROCKDD), R, n=6)
            if R.random() < .4: crystal(p, (s * R.uniform(1.85, 2.1) * T, U - 20, z * T), R.uniform(14, 22), R.uniform(60, 130), (-s * 20, R.uniform(-20, 20)), R)
        z -= R.uniform(.8, 1.2)
    p.part('gate', flat=True)
    for i in range(56):
        x = R.choice((-1, 1)) * R.uniform(5.4, 9.6); z = R.uniform(-27, -15.5)
        boulder(p, (x * T, -30, z * T), R.uniform(150, 250), R.uniform(150, 260), R.uniform(130, 220), (ROCKD, ROCKDD), R, n=6)
    p.part('portal')
    for s in (-1, 1):
        p.beam((s * 232, -12, -15.1 * T), (s * 204, U + 222, -15.1 * T), 70, 70, WOOD[1], chamfer=10)
        p.beam((s * 214, U + 156, -15.1 * T), (s * 128, U + 236, -15.1 * T), 40, 40, WOOD[2], chamfer=6)
        for u in (40, U + 90): p.beam((s * 222, u, -15.1 * T - 4), (s * 222, u + 24, -15.1 * T - 4), 86, 82, IRON, chamfer=8)
        for i in range(3):
            x = s * (318 + 100 * i + R.uniform(-20, 20)); boulder(p, (x, -10, (-15.3 - .2 * i) * T), 96, U + 250 - 46 * i, 100, (ROCKL, ROCKD), R, n=6)
    p.beam((-262, U + 250, -15.1 * T), (262, U + 250, -15.1 * T), 66, 60, WOOD[2], chamfer=10)
    p.beam((-228, U + 312, -15.1 * T + 12), (228, U + 306, -15.1 * T + 12), 42, 46, WOOD[0], chamfer=7)
    lantern(p, (0, U + 176, -15.1 * T), 50, 0, True, R)
    p.beam((0, U + 224, -15.1 * T), (0, U + 250, -15.1 * T), 7, 7, IRONL)
    p.part('set')
    for z in (-16.6, -19.6, -22.6, -25.6):
        for s in (-1, 1):
            p.beam((s * 1.72 * T, U - 30, z * T), (s * 1.64 * T, U + 190, z * T), 46, 46, WOOD[1], chamfer=7)
            p.beam((s * 1.66 * T, U + 186, z * T), (s * 1.1 * T, U + 214, z * T), 30, 30, WOOD[2], chamfer=5)
    for z, s in ((-16.6, -1), (-22.6, 1)):
        lantern(p, (s * 1.5 * T, U + 124, z * T), 46, 180 + s * 90, True, R)


# ================================================================ the great lamps and the wheels that hold them
WIND = 45                                       # one winder is built at this compass angle and turned four times
PIVOT_R, HANG_R = 12.5, 11.2                  # tiles out: the wheel's axle, the chain
AXLE = U + 292
JIB = U + 404


def pier(p, t, r, R, big=1.0):
    p.part('pier', flat=True)
    for i, (dr, da, rr, hh) in enumerate(((0, 0, 1.0, 1.0), (.55, 4.5, .62, .7), (.45, -5.0, .7, .55), (-.6, 3.0, .45, .42))):
        x, _, z = at(t + da * big, r + dr * big)
        boulder(p, (x, -14, z), 150 * rr * big, 128 * hh, 140 * rr * big, (ROCKL, ROCK) if i else (ROCKLL, ROCKL), R, n=7)
    for k in range(16):
        a = R.uniform(0, tau); x, _, z = at(t, r); x += cos(a) * R.uniform(110, 185) * big; z += sin(a) * R.uniform(110, 185) * big
        crystal(p, (x, -4, z), R.uniform(12, 24), R.uniform(40, 104), (cos(a) * R.uniform(8, 34), sin(a) * R.uniform(8, 34)), R)


AXLE2 = U + 48                                   # the axle of a great wheel: low, so that half of it stands out of the brine
RAD = 350


def on_wheel(a, rr, off):
    """A point of the winder's wheel: angle a from the top (radians), rr out from the axle, off units out of the wheel's plane (+ away from the floor)."""
    return tuple(frame(WIND)(rr * sin(a), AXLE2 + rr * cos(a), PIVOT_R * T + off))


def trestle(p, R):
    """The standing part of one winder: the pier, the double rim of the great wheel above the brine, its bearings, the mast behind and the jib over its top."""
    pier(p, WIND, PIVOT_R, R)
    W = frame(WIND); P = lambda a, u, d: tuple(W(a, u, d * T)); out = W(0, 0, 1) - W(0, 0, 0); across = W(1, 0, 0) - W(0, 0, 0)
    p.part('rim')
    for k in range(18):
        a, b = rad(-108 + 12 * k), rad(-108 + 12 * (k + 1))
        for off in (-62, 62):
            p.beam(on_wheel(a, RAD, off), on_wheel(b, RAD, off), 26, 54, RIM_WOOD[k % 2] if off < 0 else WOOD[2], chamfer=8, up=tuple(out))
        if k % 3 == 0:
            p.part('iron'); m = (a + b) / 2
            for off in (-62, 62): p.beam(on_wheel(m - .02, RAD - 2, off), on_wheel(m + .02, RAD - 2, off), 34, 52, IRON, chamfer=6, up=tuple(out))
            p.part('rim')
    p.part('frame')
    for off in (-104, 104):
        d = PIVOT_R + off / T
        for s in (-1, 1): p.beam(P(s * 190, 30, d), P(s * 26, AXLE2 + 4, d), 38, 38, WOOD[1], chamfer=7)
        p.beam(P(-64, AXLE2 + 6, d), P(64, AXLE2 + 6, d), 66, 50, WOOD[3], chamfer=10)
        p.beam(P(-134, AXLE2 - 56, d), P(134, AXLE2 - 56, d), 28, 30, WOOD[0], chamfer=4)
    p.part('axle'); p.turned(tuple(W(0, AXLE2, PIVOT_R * T)), [(-138, 20), (-122, 32), (122, 32), (138, 20)], IRON, n=8, axis=tuple(out))
    p.part('jib')
    for s in (-1, 1):
        p.beam(P(s * 66, 30, PIVOT_R + .92), P(s * 34, AXLE2 + RAD + 150, PIVOT_R + .66), 40, 40, WOOD[1], chamfer=7)
        p.beam(P(s * 34, AXLE2 + RAD + 134, PIVOT_R + .68), P(s * 26, JIB, HANG_R - .05), 24, 30, WOOD[2], chamfer=5)
    p.beam(P(-58, AXLE2 + RAD + 150, PIVOT_R + .66), P(58, AXLE2 + RAD + 150, PIVOT_R + .66), 34, 34, WOOD[2], chamfer=6)
    p.turned(tuple(W(0, JIB, HANG_R * T)), [(-14, 18), (-9, 30), (9, 30), (14, 18)], IRONL, n=10, axis=tuple(across))


def wheel(p, g, R, C=240):
    """What turns: twelve spokes and twenty-four troughs that come up out of the brine full and pour it back. It repeats after a twelfth of a turn;
    what goes under the water is faded out and what comes up is faded in."""
    W = frame(WIND); axis = W(0, 0, 1) - W(0, 0, 0); c = W(0, AXLE2, PIVOT_R * T); across = W(1, 0, 0) - W(0, 0, 0)
    g.joint('root', None, tuple(c)); g.joint('spin', 'root', tuple(c))
    fades = []
    for k in range(-4, 4):                                                            # spokes at every thirty degrees
        a0 = 30 * k + 2; a = rad(a0); name = f's{k + 4}'; p.part('spoke', 'spin'); p.glow(name, 0); fades.append((name, a0))
        for off in (-52, 52): p.beam(on_wheel(a, 40, off), on_wheel(a, RAD - 8, off), 20, 30, WOOD[3] if off < 0 else WOOD[1], up=tuple(axis))
    for k in range(-9, 7):                                                            # troughs at every fifteen
        if not k % 2: continue
        a0 = 15 * k + 9; a = rad(a0); name = f't{k + 9}'; p.part('trough', 'spin'); p.glow(name, 0); fades.append((name, a0))
        turn = tuple(W(sin(a), cos(a), 0) - W(0, 0, 0))
        p.beam(on_wheel(a, RAD + 44, -82), on_wheel(a, RAD + 44, 82), 40, 34, WOOD[1], chamfer=8, up=turn)
    p.part('hub', 'root'); p.glow('solid', 0)
    p.turned(tuple(c), [(-70, 32), (-58, 66), (58, 66), (70, 32)], WOOD[2], n=8, axis=tuple(axis))
    p.turned(tuple(c), [(-76, 18), (76, 18)], IRONL, n=8, axis=tuple(axis))
    drops = []
    for m in range(6):                                                                # brine spilling out of the troughs on the way down
        j = f'd{m}'; a = rad(46 + R.uniform(-8, 12)); o = np.array(on_wheel(a, RAD + 30, R.uniform(-70, 70))); g.joint(j, 'root', tuple(o)); p.part('drop', j); p.glow(j, 0)
        cone(p, tuple(o), tuple(o + (0, 56, 0)), 10, (GLINT, h(33, 3, 84)), n=4); cone(p, tuple(o), tuple(o - (0, 14, 0)), 10, (GLINT, h(33, 3, 84)), n=4)
        drops.append((j, o[1], R.random()))
    n = axis / np.linalg.norm(axis); K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    def pose(t):
        th = 30 * t / C; M = np.eye(3) + sin(rad(th)) * K + (1 - cos(rad(th))) * K @ K
        probe = M @ np.array(on_wheel(0, RAD, 0)) - M @ c + c; sign = 1 if (probe - c) @ across > 0 or th == 0 else -1
        o = {'spin': euler(M)}
        for name, a0 in fades:
            a = a0 + sign * th; o[name + '.fade'] = min(1, max(0, (abs(a) - 92) / 14))
        for j, y0, ph in drops:
            u = (2 * t / C + ph) % 1; o[j + '.move'] = (0, -(y0 - 20) * u ** 2, 0); o[j + '.fade'] = 1 - u / .1 if u < .1 else 0 if u < .85 else (u - .85) / .15
        return o
    g.sampled('idle', pose, C, 8)


def lantern(p, c, s, face, lit=True, R=random):
    """A miners' lantern s wide, its glass centred on c, one pane to compass angle `face`."""
    W = frame(face); c = np.array(c, float); O = W(0, 0, 0)
    P = lambda a, u, d: tuple(c + W(a, u, d) - O)
    ring = lambda u, w: [P(-w, u, -w), P(w, u, -w), P(w, u, w), P(-w, u, w)]
    w = s / 2
    p.part('foot_'); p.solid([ring(-.84 * s, w * .62), ring(-.74 * s, w * 1.04), ring(-.56 * s, w * 1.02)], IRON, top=IRONL)
    p.part('glass')
    lo, mid, hi = -.56 * s, -.12 * s, .48 * s
    for u0, u1, w0, w1, col in ((lo, mid, w * .80, w * .88, GLASSL if lit else UNLITL), (mid, hi, w * .88, w * .78, GLASS if lit else UNLIT)):
        back = lambda b, k, col=col: col if s <= 150 or k == 2 or not lit else SHADE_GLASS[k % 2]      # the great lamps are shaded: they light the floor, not the camera behind them
        p.solid([ring(u0, w0), ring(u1, w1)], back, bottom=False, top=False)
    if lit:
        for sa, sd in ((0, 1),) if s > 150 else ((0, -1), (0, 1), (-1, 0), (1, 0)):                              # the flame seen in every pane
            for q, col, proud in (([(-.13, -.47), (.13, -.47), (.25, -.3), (.19, -.1), (.02, .3), (-.19, -.08), (-.25, -.3)], h_flame_o, .93), ([(-.07, -.43), (.07, -.43), (.12, -.3), (0, -.07), (-.12, -.3)], h_flame, .945)):
                pts = [P(x * s if sd else sa * w * proud, y * s, sd * w * proud if sd else x * s) for x, y in q]
                p.pane(pts, col, look=tuple(W(sa, 0, sd) - O))
    p.part('cage')
    for i in (-1, 1):
        for j in (-1, 1): p.beam(P(i * w * .94, -.60 * s, j * w * .94), P(i * w * .84, .52 * s, j * w * .84), .10 * s, .10 * s, IRON)
    for i, j, a, b in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
        p.beam(P(i * w * .93, -.02 * s, j * w * .93), P(a * w * .93, -.02 * s, b * w * .93), .055 * s, .07 * s, IRON)
    p.part('roof'); p.solid([ring(.50 * s, w * 1.20), ring(.60 * s, w * 1.10), ring(.92 * s, w * .34)], lambda b, k: WOOD[2] if k % 2 else WOOD[1], top=WOOD[3])
    p.solid([ring(.92 * s, w * .24), ring(1.06 * s, w * .24)], IRONL)
    if s > 60:
        p.part('trim')
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p.beam(P(i * w * 1.20, .50 * s, j * w * 1.20), P(i * w * .34, .93 * s, j * w * .34), .07 * s, .07 * s, IRON)
            cone(p, P(i * w * 1.18, .50 * s, j * w * 1.18), P(i * w * 1.42, .66 * s, j * w * 1.42), .065 * s, (IRONL, IRON))
            cone(p, P(i * w * .9, -.84 * s, j * w * .9), P(i * w * .9, -1.02 * s, j * w * .9), .07 * s, (IRONL, IRON))
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            p.beam(P(a[0] * w * 1.22, .50 * s, a[1] * w * 1.22), P(b[0] * w * 1.22, .50 * s, b[1] * w * 1.22), .06 * s, .08 * s, IRON)


h_flame = h(11, 5, 118)
h_flame_o = h(9, 7, 96)


def pool_disc(p, centre, r0, r1, y, alpha, R, n=20, col=POOL):
    """Lamplight lying on the water: see-through, soft at the rim by a second, fainter ring."""
    x, z = centre; k0 = len(p.F)
    P = lambda r, k: (x + r * cos(tau * k / n) * (1 + .08 * sin(k * 3)), y, z + r * sin(tau * k / n) * (1 + .08 * sin(k * 3)))
    for k in range(n): p.pane([(x, y, z), P(r0, k), P(r0, k + 1)], col)
    see(p, k0, alpha)
    k1 = len(p.F)
    for k in range(n): p.pane([P(r0, k), P(r1, k), P(r1, k + 1), P(r0, k + 1)], col)
    see(p, k1, min(244, alpha + 28))


def glow_on_floor(p, centre, y, n=20):
    """Lamplight on the salt in three faint steps, so that it has no edge."""
    x, z = centre; radii = (0, 92, 164, 240, 310); alpha = (218, 230, 240, 246)
    P = lambda r, k: (x + r * cos(tau * k / n), y, z + r * sin(tau * k / n))
    for i, al in enumerate(alpha):
        k0 = len(p.F)
        for k in range(n):
            if i == 0: p.pane([(x, y, z), P(radii[1], k), P(radii[1], k + 1)], POOLF)
            else: p.pane([P(radii[i], k), P(radii[i + 1], k), P(radii[i + 1], k + 1), P(radii[i], k + 1)], POOLF)
        see(p, k0, al)


def great_lamp(p, g, lit, R):
    """The lamp that hangs from a winder: its own piece, swaying on the chain; its dark twin has no light on the water."""
    W = frame(WIND); top = W(0, JIB - 22, HANG_R * T)
    g.joint('root', None, tuple(top)); g.joint('sway', 'root', tuple(top))
    s = 198; centre = W(0, U + 172, HANG_R * T)
    p.part('chain', 'sway'); y = JIB - 24
    bottom = U + 172 + 1.04 * s; k = 0
    while y > bottom:
        a = W(9 if k % 2 else 0, 0, 0 if k % 2 else 9) - W(0, 0, 0)
        p.beam(tuple(W(0, y, HANG_R * T) - a), tuple(W(0, y, HANG_R * T) + a), 7, 26, IRONL)
        y -= 17; k += 1
    p.beam(tuple(W(0, JIB - 24, HANG_R * T)), tuple(W(0, bottom - 4, HANG_R * T)), 6, 6, IRON)
    class Tag:                                                                        # every part of the lamp swings with the chain
        pass
    keep = p.part
    p.part = lambda name, label=None, flat=False, priority=0: keep(name, 'sway', flat, priority)
    lantern(p, centre, s, WIND + 180, lit, R)
    p.part = keep
    if lit:
        p.part('pool', 'root'); x, _, z = W(0, 0, (HANG_R + .35) * T)
        pool_disc(p, (x, z), 150, 240, 14, 212, R)
    def pose(t):
        u = t / 192 * tau
        K = lambda n: np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
        def about(n, th): n = n / np.linalg.norm(n); return np.eye(3) + sin(rad(th)) * K(n) + (1 - cos(rad(th))) * K(n) @ K(n)
        M = about(W(1, 0, 0) - W(0, 0, 0), 2.6 * sin(u)) @ about(W(0, 0, 1) - W(0, 0, 0), 1.8 * sin(u + 1.7))
        return {'sway': euler(M)}
    g.sampled('idle', pose, 192, 8)


SMALL_AT = 90                                    # a gibbet built here and turned to the other side


def gibbet_frame(p, R):
    pier(p, SMALL_AT, 11.75, R, .7)
    W = frame(SMALL_AT); P = lambda a, u, d: tuple(W(a, u, d * T))
    p.part('gibbet')
    p.beam(P(0, 40, 11.8), P(0, U + 298, 11.8), 48, 48, WOOD[1], chamfer=8)
    p.beam(P(0, U + 280, 11.95), P(0, U + 286, 10.45), 30, 30, WOOD[2], chamfer=6)
    p.beam(P(0, U + 150, 11.8), P(0, U + 272, 11.05), 22, 22, WOOD[0], chamfer=4)
    for s in (-1, 1): p.beam(P(s * 80, 40, 11.95), P(0, U + 90, 11.82), 24, 24, WOOD[0], chamfer=4)


def small_lamp(p, g, lit, R):
    W = frame(SMALL_AT); top = W(0, U + 278, 10.55 * T)
    g.joint('root', None, tuple(top)); g.joint('sway', 'root', tuple(top))
    s = 104; centre = W(0, U + 134, 10.55 * T)
    p.part('chain', 'sway'); p.beam(tuple(W(0, U + 278, 10.55 * T)), tuple(W(0, U + 134 + 1.04 * s, 10.55 * T)), 7, 7, IRONL)
    keep = p.part
    p.part = lambda name, label=None, flat=False, priority=0: keep(name, 'sway', flat, priority)
    lantern(p, centre, s, SMALL_AT + 180, lit, R)
    p.part = keep
    if lit:
        p.part('pool', 'root'); x, _, z = W(0, 0, 10.8 * T); pool_disc(p, (x, z), 90, 150, 14, 204, R)
    K = lambda n: np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    def pose(t):
        u = t / 176 * tau; n = W(1, 0, 0) - W(0, 0, 0); th = rad(3.2 * sin(u)); M = np.eye(3) + sin(th) * K(n) + (1 - cos(th)) * K(n) @ K(n)
        return {'sway': euler(M)}
    g.sampled('idle', pose, 176, 8)


# ================================================================ life
def ripples(p, g, centre, wide, C=144, n=18):
    """Rings going out on the brine from where something stands or drips."""
    x, z = centre; g.joint('root', None, (x, 12, z))
    for k in range(3):
        g.joint(f'r{k}', 'root', (x, 12, z)); p.part('ring', f'r{k}'); p.glow(f'r{k}', 120)
        q = lambda f, i: (x + wide * f * sin(tau * i / n), 13 + k * .7, z + wide * f * cos(tau * i / n))
        for i in range(n):
            if (i * 5 + k * 3) % 7: p.pane([q(1, i), q(1, i + 1), q(.93, i + 1), q(.93, i)], h(33, 3, 84))
    def pose(c):
        o = {}
        for k in range(3):
            u = (c / C + k / 3) % 1; f = .55 + .75 * u; o[f'r{k}.scale'] = (f, 1, f)
            o[f'r{k}.fade'] = max(0, .52 * (1 - u / .15)) if u < .15 else .52 * ((u - .35) / .65) if u > .35 else 0
        return o
    g.sampled('idle', pose, C, 4)


def drips(p, g, t, r, top, R, C=128):
    """Brine falling from the salt under a ledge: three drops and the ring they make."""
    x, _, z = at(t, r); g.joint('root', None, (x, top, z)); phase = [R.random() for _ in range(3)]
    for k in range(3):
        dx, dz = R.uniform(-90, 90), R.uniform(-30, 30); j = f'd{k}'; g.joint(j, 'root', (x + dx, top, z + dz)); p.part('drop', j); p.glow(j, 0)
        cone(p, (x + dx, top, z + dz), (x + dx, top + 34, z + dz), 9, (GLINT, h(33, 3, 84)), n=4); cone(p, (x + dx, top, z + dz), (x + dx, top - 10, z + dz), 9, (GLINT, h(33, 3, 84)), n=4)
    def pose(c):
        o = {}
        for k in range(3):
            u = (c / C + phase[k]) % 1; fall = min(1, max(0, (u - .45) / .28))
            o[f'd{k}.move'] = (0, -(top - 16) * fall ** 2, 0); o[f'd{k}.fade'] = 1 - min(1, u / .3) if u < .45 else 0 if u < .73 else 1
            o[f'd{k}.scale'] = (min(1, .3 + u * 1.8), min(1, .3 + u * 1.8), min(1, .3 + u * 1.8))
        return o
    g.sampled('idle', pose, C, 4)


def glints(p, R):
    """Short bright lines lying on the lit water."""
    p.part('glint')
    for i in range(72):
        a = R.uniform(0, 360); j = R.choice((1, 1, 2, 3, 4)); r = shore(a, j) + R.uniform(.02, .24)
        if gap(a, 180, 9): continue
        d = R.uniform(.8, 2.6); w = R.uniform(.018, .038)
        p.pane([at(a - d, r, 8), at(a, r - w, 8), at(a + d, r, 8), at(a, r + w, 8)], (GLINT, h(33, 3, 84), h(33, 3, 84))[min(2, j - 1)])


def shade(p, R):
    """Dark water under what is heavy."""
    p.part('shade')
    for t, r, rx in ((45, 12.6, 2.1), (135, 12.6, 2.1), (225, 12.6, 2.1), (315, 12.6, 2.1), (90, 11.9, 1.3), (270, 11.9, 1.3), (0, 12.6, 2.2)):
        x, _, z = at(t, r); k0 = len(p.F); n = 16
        e = [(x + rx * T * cos(tau * i / n), 9, z + rx * T * sin(tau * i / n)) for i in range(n)]
        for i in range(n): p.pane([e[i - 1], e[i], (x, 9, z)], DARK)
        see(p, k0, 150)


def beyond(p, R):
    """Rock standing on in the dark, far out: shapes against black, nothing to look at twice."""
    p.part('far', flat=True)
    a = 0.
    while a < 360:
        a += R.uniform(4, 8)
        x, _, z = at(a, R.uniform(18.2, 20.6))
        boulder(p, (x, 500, z), R.uniform(90, 200), R.uniform(60, 240), R.uniform(80, 170), (ROCKDD, ROCKDD), R, n=5)
        if R.random() < .4:
            x, _, z = at(a + R.uniform(-4, 4), R.uniform(20.8, 22.5))
            cone(p, (x, 500, z), (x + R.uniform(-20, 20), 500 + R.uniform(200, 440), z), R.uniform(50, 100), (ROCKD, ROCKDD), n=5)


# ================================================================ the weeping faces: the salt has run into his own likeness, eight times round the hall
WEEPS = (22.5, 67.5)
F_K = 1.17                                                                        # the faces' size
F_R = 13.95                                                                       # tiles out: where the face stands in the brine
MASK = ((-14, 150), (36, 126), (92, 120), (152, 148), (212, 150), (268, 132), (318, 96), (352, 46))     # height, half width


def face_at(t, a, u, proud=0.):
    """A point on the face at compass angle t: a across, u up; proud: units out of its surface toward the floor."""
    lv = [m[0] for m in MASK]; hw = float(np.interp(u, lv, [m[1] for m in MASK]))
    f = min(1., abs(a) / max(1., hw)); bulge = 104 * (1 - f ** 2) ** .5 + 26 * math.exp(-((u - 262) / 26) ** 2) * (1 - f ** 4) - 22 * math.exp(-((u - 215) / 30) ** 2) * math.exp(-((abs(a) - 62) / 34) ** 2)
    return tuple(frame(t)(a * F_K, u * F_K, F_R * T - bulge * F_K + .34 * max(0, u) - proud * F_K))


def seam(p, t, kind, R, mood='shut'):
    """mood: shut (hands over the eyes), open (the hands part and the eyes shine: while he means to weep), rest (hands down, eyes closed: he is dead)."""
    k0 = len(p.F); face_body(p, t, kind, R, mood); shade_backs(p, t, k0)


def shade_backs(p, t, k0):
    """What looks away from the hall is in shadow: from behind (the camera on that side) a face is only dark rock, not a pale claw in the corner of the picture."""
    out = np.array((sin(rad(t)), 0, cos(rad(t))))
    for shell in p.shells():
        shell = [i for i in shell if i >= k0]
        if len(shell) < 8: continue                                                  # single panes keep their paint: they face the hall
        V = np.array([p.P[j] for i in shell for j in p.F[i]], float); middle = (V.max(0) + V.min(0)) / 2
        for i in shell:
            a, b, c = (np.array(p.P[j], float) for j in p.F[i]); n = np.cross(b - a, c - a); n /= np.linalg.norm(n) or 1
            if n @ ((a + b + c) / 3 - middle) < 0: n = -n
            d = n @ out
            if d > .25: p.C[i] = MASKC[1]
            elif d > -.3 and p.C[i] == HANDC[0]: p.C[i] = HANDC[2]


def face_body(p, t, kind, R, mood='shut'):
    W = frame(t); look = tuple(-(W(0, 0, 1) - W(0, 0, 0)))
    P = lambda a, u, pr=0.: face_at(t, a, u, pr)
    p.part('mask')
    n = 10
    rows = [[P(h_ * (2 * i / n - 1), u) for i in range(n + 1)] for u, h_ in MASK]
    for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for i in range(n): p.pane([lo[i], lo[i + 1], hi[i + 1], hi[i]], MASKC[1] if k < 1 else MASKC[0], look=look)
    p.part('brow', flat=True)
    for s in (-1, 1):
        pts = [(8, 250), (40, 274), (92, 268), (132, 236)]
        for (a0, u0), (a1, u1) in zip(pts, pts[1:]): p.beam(P(s * a0, u0, 4), P(s * a1, u1, 4), 35, 30, MASKC[2], chamfer=6)
    p.part('nose', flat=True)
    p.beam(P(0, 246, 2), P(0, 156, 30), 30, 24, MASKC[2], chamfer=6, taper=1.7)
    if mood == 'rest':                                                               # at rest the mouth is closed, a little down at the corners
        p.part('lip', flat=True)
        line = [(-70, 80), (-34, 102), (0, 108), (34, 102), (70, 80)]
        for (a0, u0), (a1, u1) in zip(line, line[1:]): p.beam(P(a0, u0, 10), P(a1, u1, 10), 18, 18, MASKC[2], chamfer=4); p.beam(P(a0, u0 - 14, 16), P(a1, u1 - 14, 16), 9, 9, DARK)
    else:
        p.part('mouth')                                                                  # the wail: high in the middle, corners dragged down
        top = [(-86, 66), (-58, 112), (-22, 134), (22, 134), (58, 112), (86, 66)]; bot = [(86, 66), (48, 56), (0, 66), (-48, 56), (-86, 66)]
        p.pane([P(a, u, 7) for a, u in top + bot[1:-1]], GUM, look=look)
        p.part('lip', flat=True)
        for (a0, u0), (a1, u1) in zip(top, top[1:]): p.beam(P(a0, u0 + 5, 8), P(a1, u1 + 5, 8), 20, 20, MASKC[2], chamfer=4)
        for (a0, u0), (a1, u1) in zip(bot, bot[1:]): p.beam(P(a0, u0 - 4, 8), P(a1, u1 - 4, 8), 18, 18, MASKC[2], chamfer=4)
        p.part('teeth')
        for a, u, d in ((-44, 118, -1), (0, 134, -1), (44, 118, -1), (-24, 62, 1), (24, 62, 1)):
            cone(p, P(a, u + 2 * d, 14), P(a, u + d * 36, 18), 13, (HANDC[0], HANDC[1]), n=4)
    for s in (-1, 1):                                                                # the eyes under the hands
        ex, eu = s * 62, 214
        ring = lambda rx, ru, pr, n=10: [P(ex + rx * cos(tau * i / n), eu + ru * sin(tau * i / n), pr) for i in range(n)]
        if mood == 'open':
            p.part('socket'); p.pane(ring(52, 40, 24), DARK, look=look)
            p.part('eye'); p.pane(ring(36, 28, 52), EYEG[1], look=look); p.pane(ring(21, 17, 70), EYEG[0], look=look)
            p.part('torrent')
            for off, wd, col, pr in ((0, 26, EYEG[2], 44), (0, 12, EYEG[0], 50)):
                line = [(ex + off, eu - 12), (ex + s * 16, 150), (ex + s * 36, 80), (ex + s * 52, -16)]
                for k, ((a0, u0), (a1, u1)) in enumerate(zip(line, line[1:])):
                    w0, w1 = wd * (1 + .3 * k), wd * (1 + .3 * (k + 1)); p.pane([P(a0 - w0, u0, pr), P(a0 + w0, u0, pr), P(a1 + w1, u1, pr), P(a1 - w1, u1, pr)], col, look=look)
        elif mood == 'rest':
            p.part('lid', flat=True)
            arc = [(ex - 40, eu + 6), (ex - 20, eu - 12), (ex, eu - 17), (ex + 20, eu - 12), (ex + 40, eu + 6)]
            for (a0, u0), (a1, u1) in zip(arc, arc[1:]): p.beam(P(a0, u0 + 10, 20), P(a1, u1 + 10, 20), 20, 22, MASKC[2], chamfer=4); p.beam(P(a0, u0 - 4, 28), P(a1, u1 - 4, 28), 9, 9, DARK)
    for s in (-1, 1):                                                                # the two small hands
        if mood == 'shut': shift = lambda a, u, pr: P(s * a, u, pr)
        elif mood == 'open': shift = lambda a, u, pr: P(s * (a + 70 + .32 * max(0, u - 150)), u + 4, pr + 10)
        else: shift = lambda a, u, pr: P(s * (a + 66), 196 - (u - 146) * .9, pr + 8)
        p.part('arm', flat=True)
        p.beam(tuple(W(s * 232, -20, (F_R - .2) * T)), shift(134, 150, 34), 56, 52, HANDC[2], chamfer=11, taper=.82)
        p.part('palm', flat=True)
        p.beam(shift(134, 146, 34), shift(84, 190, 46), 77, 40, HANDC[1], chamfer=10, taper=1.12)
        p.part('finger', flat=True)
        for i, (a0, a1, a2, u2) in enumerate(((104, 108, 100, 296), (80, 78, 68, 318), (56, 50, 40, 310), (36, 26, 17, 284))):
            b0 = shift(a0, 186 + 3 * i, 46); b1 = shift(a1, 244 + (8 if i in (1, 2) else 0), 56); b2 = shift(a2, u2, 30)
            p.beam(b0, b1, 27, 23, HANDC[0], chamfer=5, taper=.92); p.beam(b1, b2, 25, 21, HANDC[0], chamfer=5, taper=.55)
        p.beam(shift(124, 158, 40), shift(66, 138, 44), 28, 26, HANDC[1], chamfer=5, taper=.6)
    p.part('crown', flat=True)                                                       # salt heaped over the brow, as on his back
    for a, u, sz in ((0, 372, 58), (-72, 350, 46), (74, 344, 50), (-126, 296, 36), (132, 286, 40), (30, 420, 34)):
        x, y, z = tuple(W(a * F_K, (u - 20) * F_K, (F_R + .5) * T)); boulder(p, (x, y - sz * .5, z), sz * 1.2, sz * 1.25, sz * .8, (HANDC[1], MASKC[0]), R, n=6)
    p.part('footsalt', flat=True)
    for i, a in enumerate((-168, -104, -36, 36, 104, 168)):
        x, _, z = tuple(W(a, 0, (F_R - .55 + .18 * (abs(a) > 130)) * T)); boulder(p, (x, -8, z), R.uniform(36, 58), R.uniform(28, 50), R.uniform(30, 52), (MASKC[0], MASKC[1]), R, n=5)


def weeping(p, g, t, kind, R, C=128):
    """Brine that wells from under the hands and runs down the face into the hall's own brine: two threads either side and bright drops sliding down them."""
    W = frame(t); inward = -(W(0, 0, 1) - W(0, 0, 0)); look = tuple(inward); across = W(1, 0, 0) - W(0, 0, 0)
    g.joint('root', None, face_at(t, 0, 180, 30))
    lines = []
    for s in (-1, 1):
        for a0, a1, w in ((76, 118, 1.0), (40, 100, .7)):
            lines.append(([np.array(face_at(t, s * (a0 + (a1 - a0) * f), 182 - 190 * f, 16)) for f in (0, .2, .45, .7, 1)], w))
    p.part('thread', 'root')
    for ln, w in lines:
        for i, (a, b) in enumerate(zip(ln, ln[1:])):
            p.pane([tuple(a - across * (7 + i) * w), tuple(a + across * (7 + i) * w), tuple(b + across * (8.5 + i) * w), tuple(b - across * (8.5 + i) * w)], h(33, 4, 60) if w == 1 else h(33, 4, 48), look=look)
    phase = [R.random() for _ in range(4)]
    def along(ln, u):
        f = u * (len(ln) - 1); i = min(len(ln) - 2, int(f)); return ln[i] + (ln[i + 1] - ln[i]) * (f - i)
    drops = []
    for n, (ln, w) in enumerate(lines):
        for m in range(2):
            j = f'w{n}{m}'; o = ln[0] + inward * 10; g.joint(j, 'root', tuple(o)); p.part('drop', j); p.glow(j, 0); drops.append((j, n, (phase[n] + m * .5) % 1))
            p.pane([tuple(o + (0, 34, 0)), tuple(o - across * 11), tuple(o - (0, 18, 0)), tuple(o + across * 11)], h(33, 3, 98), look=look)
    def pose(c):
        o = {}
        for j, n, ph in drops:
            u = (c / C + ph) % 1; q = along(lines[n][0], u ** 1.3) - lines[n][0][0]; o[j + '.move'] = (q[0], q[1], q[2])
            o[j + '.fade'] = 1 - min(1, u / .12) if u < .12 else 0 if u < .86 else (u - .86) / .14
        return o
    g.sampled('idle', pose, C, 4)


# ================================================================ what the fight leaves
def scar(p, R, target=(0., -5.)):
    """Where the flood went: the salt it left, flat enough to walk on. The arc of effects/flood: about a point 410 units beyond the tile."""
    cx, cz = target[0] * T, target[1] * T + 410
    Q = lambda a, r: (cx + r * sin(a), cz - r * cos(a))
    p.part('scar'); N = 22
    for i in range(N):
        a0 = rad(-46 + 92 * i / N); a1 = rad(-46 + 92 * (i + 1) / N)
        for r0, r1, col, u in ((322, 496, CRUST, 7.5), (368, 448, CRUSTL, 9.5)):
            j = lambda: R.uniform(-22, 22)
            x0, z0 = Q(a0, r0 + j()); x1, z1 = Q(a1, r0 + j()); x2, z2 = Q(a1, r1 + j()); x3, z3 = Q(a0, r1 + j())
            p.pane([(x0, U + u, z0), (x1, U + u, z1), (x2, U + u, z2), (x3, U + u, z3)], col)
    for i in range(46):
        a = rad(R.uniform(-45, 45)); r = R.uniform(345, 475); x, z = Q(a, r)
        crystal(p, (x, U + 5, z), R.uniform(8, 15), R.uniform(12, 30), (R.uniform(-9, 9), R.uniform(-9, 9)), R, cols=(ROSEL, CRY[0], ROSE), n=4)


def bench(p, x, z, rx, rz, u0, h_, R, n=8):
    """One bed of the salt on his back: a crooked prism in bands, white at its lip."""
    t = R.uniform(0, 6.3); foot = [(rx * R.uniform(.78, 1.16) * cos(t + i * tau / n), rz * R.uniform(.78, 1.16) * sin(t + i * tau / n)) for i in range(n)]
    ring = lambda u, m: [(x + a * m, u, z + b * m) for a, b in foot]
    p.solid([ring(u0, 1.0), ring(u0 + h_ * .42, .97), ring(u0 + h_ * .72, .95), ring(u0 + h_, .86)], [ROSED, ROSE, ROSEL], bottom=False, top=ROSE)


def remains(p, R):
    """What is left of him: the benches of salt from his back, settled into a hill, the miners' hoist fallen across it, their lamp out, his two small hands turned to salt."""
    p.part('hill', flat=True)
    bench(p, 0, 50, 215, 180, U, 46, R, 11); bench(p, -20, 70, 150, 128, U + 46, 46, R, 9); bench(p, 8, 82, 96, 84, U + 92, 44, R, 8); bench(p, -6, 92, 52, 46, U + 136, 40, R, 7)
    bench(p, 232, 30, 66, 56, U, 40, R, 7); bench(p, -238, 110, 58, 66, U, 34, R, 6); bench(p, 120, 232, 74, 52, U, 30, R, 6)
    p.part('cry', flat=True)
    for i in range(34):
        a = R.uniform(0, tau); r = R.uniform(60, 250); x, z = r * cos(a), r * sin(a) * .85 + 60
        up = max(0, 150 - r * .75)
        crystal(p, (x, U + up * .8, z), R.uniform(9, 18), R.uniform(34, 86) * (1.15 - r / 420), (cos(a) * 26, sin(a) * 26), R, cols=(CRY[0], ROSEL, CRY[1]), n=4)
    for i in range(30):
        a = R.uniform(0, tau); r = R.uniform(230, 340); s = R.uniform(9, 22)
        boulder(p, (r * cos(a), U, r * sin(a) * .85 + 40), s, s * .8, s, (ROSEL, ROSE) if i % 3 else (CRY[0], CRUSTL), R, n=4)
    p.part('hoist')
    p.beam((-230, U + 12, -20), (10, U + 196, 74), 24, 24, WOOD[3]); p.beam((10, U + 196, 74), (168, U + 40, -96), 18, 18, WOOD[2])
    p.beam((-150, U + 60, 12), (-84, U + 24, -130), 16, 16, WOOD[2]); p.beam((110, U + 70, 190), (232, U + 14, 96), 17, 17, WOOD[1])
    for k in range(4):
        a = np.array((-200, U + 40, 150)); b = np.array((-60, U + 130, 130)); c = a + (b - a) * (k + .5) / 4; p.beam(tuple(c + (0, 0, -30)), tuple(c + (0, 0, 30)), 8, 8, WOOD[3])
    for s_ in (-30, 30): p.beam((-200, U + 40, 150 + s_), (-60, U + 130, 130 + s_), 10, 10, WOOD[2])
    lantern(p, (188, U + 46, -122), 66, 200, False, R)
    p.part('hands', flat=True)
    for s in (-1, 1):
        x, z = s * 96, -188
        boulder(p, (x, U, z), 46, 34, 50, (CRY[0], CRUSTL), R, n=7)
        for i in range(4):
            fx = x + (i - 1.5) * 24; ln = 70 + (16 if i in (1, 2) else 0)
            a = np.array((fx, U + 22, z - 34)); b = np.array((fx + (i - 1.5) * 8 + s * 6, U + 24, z - 34 - ln * .55)); c = np.array((fx + (i - 1.5) * 13 + s * 10, U + 7, z - 34 - ln))
            p.beam(tuple(a), tuple(b), 19, 17, CRY[0], taper=.85); cone(p, tuple(b), tuple(c), 11, (CRY[0], CRY[1]), n=4)
        cone(p, (x - s * 40, U + 18, z), (x - s * 88, U + 10, z - 44), 15, (CRY[0], CRY[1]), n=4)
    p.part('wrist', flat=True)
    for s in (-1, 1): p.beam((s * 96, U + 16, -160), (s * 70, U + 26, -80), 44, 34, CRUSTL, taper=1.2)


# ================================================================ the miners' walk along the wall
def walkway(p, R):
    """A plank gallery pinned to the face between the winders, with its rail, its braces and a ladder down to the water."""
    for t0, t1, u in ((31, 59, 262), (121, 149, 262), (211, 239, 262), (301, 329, 262), (75, 82, 214), (98, 105, 214), (255, 262, 214), (278, 285, 214)):
        r = 13.72; n = max(3, int((t1 - t0) / 4.2))
        p.part('deck')
        for i in range(n):
            a, b = t0 + (t1 - t0) * i / n, t0 + (t1 - t0) * (i + 1) / n
            p.plate([at(a, r, u + R.uniform(-3, 3)), at(b, r, u + R.uniform(-3, 3)), at(b, r + .72, u), at(a, r + .72, u)], 14, WOOD[R.choice((2, 2, 3))], joint=3, edge=2, side=WOOD[0])
        p.part('post')
        for i in range(n + 1):
            a = t0 + (t1 - t0) * i / n
            if i % 2 == 0:
                p.beam(at(a, r + .08, u - 6), at(a, r + .66, u - 96), 16, 16, WOOD[1])
        p.part('handrail')
        for i in range(n):
            a, b = t0 + (t1 - t0) * i / n, t0 + (t1 - t0) * (i + 1) / n
            pass
    p.part('ladder')
    for t, u in ((34, 262), (146, 262), (214, 262), (326, 262)):
        side = np.array(at(t + 90, .17, 0)); a = np.array(at(t, 13.45, -6)); b = np.array(at(t, 13.7, u + 40))
        for s_ in (-1, 1): p.beam(tuple(a + side * s_), tuple(b + side * s_), 12, 12, WOOD[2])
        for k in range(1, 8):
            c = a + (b - a) * k / 8; p.beam(tuple(c - side * 1.15), tuple(c + side * 1.15), 8, 8, WOOD[3])
    p.part('sack')
    for t, u in ((45, 262), (135, 262), (225, 262), (315, 262)):
        x, _, z = at(t, 14.1)
        for i in range(R.choice((2, 3))):
            dx, dz = R.uniform(-40, 40), R.uniform(-40, 40); p.turned((x + dx, u + 14, z + dz), [(0, 24), (16, 31), (38, 25), (50, 9), (60, 15)], (WOOD[4], h_sack), n=7)
    p.part('lantern')
    for t, u in ((31, 262), (59, 262), (121, 262), (239, 262), (301, 262), (329, 262)):
        p.beam(at(t, 13.8, u + 14), at(t, 13.8, u + 122), 12, 12, WOOD[1]); p.beam(at(t, 13.8, u + 120), at(t, 13.55, u + 126), 10, 10, WOOD[1])
        x, _, z = at(t, 13.55); lantern(p, (x, u + 80, z), 40, t + 180, True, R)


def ashlar(p, R):
    p.part('cut', flat=True)
    heights = (0, 70, 138, 206, 292, 378, 456)
    for j, (u0, u1) in enumerate(zip(heights, heights[1:])):
        t = R.uniform(0, 5)
        while t < 360 + 0:
            wide = R.uniform(6.2, 10.5) if j != 2 else R.uniform(4.2, 7.5)
            a, b = t, t + wide; m = (a + b) / 2; t = b
            if gap(m, 180, 10) or gap(m, 0, 11.5) or gap(m, 90, 5.5) or gap(m, 270, 5.5): continue
            if u1 > wall_height(m) * .98 + R.uniform(-30, 40): continue
            r = 14.45 + j * .07 + (R.uniform(-.09, .09) if j != 2 else -.06)
            col = ((ROCK, ROCKL)[R.randrange(2)], (ROCKLL, SEAMD, ROCKL)[R.randrange(3)], (VEIN, VEIN, VEIND)[R.randrange(3)], (ROCKLL, SEAMD, ROCKL)[R.randrange(3)], (ROCKL, ROCKLL)[R.randrange(2)], (ROCK, ROCKL)[R.randrange(2)])[j]
            lo, hi = u0 + R.uniform(-3, 3), u1 + R.uniform(-3, 3)
            p.plate([at(a, r, lo), at(b, r, lo), at(b, r + .03, hi), at(a, r + .03, hi)], 20 + R.uniform(-5, 7), col, joint=3.5, edge=8, out=np.array(at(m, -1)), side=ROCKDD, tilt=2.5, rnd=R, chip=.14)


def far_works(p, R):
    """Out in the dark, higher up: other people's timber and a few lamps left burning. The mine goes on."""
    for t, r, u, n in ((34, 18.5, 650, 3), (66, 19.2, 700, 2), (128, 18.7, 640, 2), (232, 18.8, 650, 2), (300, 19.4, 710, 3), (326, 18.4, 640, 2)):
        W = frame(t); P = lambda a, up, d: tuple(W(a, up, d * T))
        p.part('farrock', flat=True)                                                  # the ledge they stand on, and the face behind
        for k in range(2 * n + 1):
            x, _, z = W((k - n) * 120 + R.uniform(-30, 30), 0, (r + R.uniform(.1, .5)) * T)
            boulder(p, (x, 480, z), R.uniform(110, 160), u - 560 + R.uniform(-20, 20), R.uniform(90, 130), (ROCKD, ROCKDD), R, n=6)
            if k % 2 == 0:
                x, _, z = W((k - n) * 120, 0, (r + 1.0) * T); boulder(p, (x, 480, z), R.uniform(100, 170), u - 300 + R.uniform(-60, 90), R.uniform(90, 130), (ROCKDD, ROCKDD), R, n=5)
        for i in range(n):
            a = (i - (n - 1) / 2) * 170
            p.part('farwood', flat=True)
            p.beam(P(a - 80, u - 90, r), P(a - 80, u + 90, r), 24, 24, WOOD[1]); p.beam(P(a + 80, u - 90, r), P(a + 80, u + 90, r), 24, 24, WOOD[1])
            p.beam(P(a - 104, u + 90, r), P(a + 104, u + 86, r), 26, 30, WOOD[2]); p.beam(P(a - 110, u - 40, r - .15), P(a + 110, u - 34, r - .15), 18, 20, WOOD[2])
            if i == (t // 7) % n:
                p.part('farlamp'); p.pane([P(a - 20, u + 20, r - .2), P(a + 20, u + 20, r - .2), P(a + 24, u + 66, r - .2), P(a - 24, u + 66, r - .2)], GLASS, look=tuple(-(W(0, 0, 1) - W(0, 0, 0))))
                p.pane([P(a - 30, u + 68, r - .21), P(a + 30, u + 68, r - .21), P(a, u + 92, r - .21)], WOOD[2], look=tuple(-(W(0, 0, 1) - W(0, 0, 0))))


# ================================================================ the mother lamp: the thing all the others are hung to help
M_R, M_S, M_Y = 13.75, 282, U + 132                 # tiles north, the width of its glass, the height of the middle of the glass


def headframe(p, R):
    """Two great legs and a crosshead over the north brine, with the winding wheel on top: built round the mouth of the old working."""
    z = M_R * T
    for s in (-1, 1):
        x, _, zz = s * 2.5 * T, 0, z
        p.part('pier', flat=True)
        boulder(p, (x, -14, z + 40), 170, 150, 160, (ROCKLL, ROCKL), R, n=7)
        for k in range(8):
            a = R.uniform(0, tau); crystal(p, (x + cos(a) * R.uniform(120, 170), -4, z + 40 + sin(a) * R.uniform(120, 160)), R.uniform(14, 26), R.uniform(50, 110), (cos(a) * 26, sin(a) * 26), R)
        p.part('leg')
        for dz in (-60, 90):
            p.beam((s * 2.55 * T + 0, 60, z + dz), (s * 1.4 * T, U + 486, z + dz * .4), 52, 52, WOOD[1 if dz < 0 else 0], chamfer=10)
        p.beam((s * 2.35 * T, U + 140, z - 56), (s * 2.28 * T, U + 150, z + 84), 30, 34, WOOD[0], chamfer=5)
        p.beam((s * 2.42 * T, U + 70, z), (s * 1.55 * T, U + 370, z), 24, 24, WOOD[0], chamfer=4)
        for u, x_ in ((U + 170, 2.2), (U + 350, 1.73)):
            p.beam((s * x_ * T, u, z - 66), (s * x_ * T, u + 30, z - 66), 70, 60, IRON, chamfer=8)
    p.part('head')
    p.beam((-1.75 * T, U + 478, z), (1.75 * T, U + 478, z), 62, 58, WOOD[2], chamfer=11)
    p.beam((-1.6 * T, U + 420, z - 8), (1.6 * T, U + 420, z - 8), 34, 34, WOOD[1], chamfer=7)
    for s in (-1, 1): p.beam((s * 1.45 * T, U + 420, z), (s * .5 * T, U + 470, z), 22, 22, WOOD[0], chamfer=4)
    p.part('pulley')
    for dz in (-34, 34):
        c = (0, U + 566, z + dz); n = 14; rr = 82
        P = lambda a: (rr * sin(a), c[1] + rr * cos(a), c[2])
        for k in range(n):
            p.beam(P(tau * k / n), P(tau * (k + 1) / n), 16, 30, RIM_WOOD[k % 2], chamfer=4, up=(0, 0, 1))
        for k in range(7):
            p.beam(c, P(tau * k / 7 + .2), 12, 14, WOOD[1], up=(0, 0, 1))
    p.turned((0, U + 566, z), [(-56, 14), (-40, 28), (40, 28), (56, 14)], IRON, n=8, axis='back')
    for s in (-1, 1): p.beam((s * 60, U + 490, z), (0, U + 566, z - 50), 20, 20, WOOD[1], chamfer=4)


def mother_lamp(p, g, lit, R):
    top = (0, U + 458, M_R * T - 8)
    g.joint('root', None, top); g.joint('sway', 'root', top)
    centre = (0, M_Y, M_R * T - 8)
    p.part('chain', 'sway'); y = U + 458; bottom = M_Y + 1.05 * M_S; k = 0
    while y > bottom:
        a = (14, 0, 0) if k % 2 else (0, 0, 14)
        p.beam((-a[0], y, top[2] - a[2]), (a[0], y, top[2] + a[2]), 10, 36, IRONL); y -= 24; k += 1
    p.beam(top, (0, bottom - 6, top[2]), 9, 9, IRON)
    keep = p.part
    p.part = lambda name, label=None, flat=False, priority=0: keep(name, 'sway', flat, priority)
    lantern(p, centre, M_S, 180, lit, R)
    p.part = keep
    def pose(t):
        u = t / 224 * tau; th = rad(1.8 * sin(u)); M = np.array([[cos(th), -sin(th), 0], [sin(th), cos(th), 0], [0, 0, 1]])
        return {'sway': euler(M)}
    g.sampled('idle', pose, 224, 8)


def dusk(p, t, by=-9, above=.2):
    """What looks out of the hall is darker: the camera sees the near side's works from behind and above, and there they must be a dark frame, not the picture."""
    out = np.array((sin(rad(t)), 0, cos(rad(t)))); lit = {int(c) for c in (GLASS, GLASSL, h_flame, h_flame_o, POOL, POOLF, GLINT)}
    for shell in p.shells():
        if len(shell) < 6: continue
        V = np.array([p.P[j] for i in shell for j in p.F[i]], float); middle = (V.max(0) + V.min(0)) / 2
        for i in shell:
            a, b, c = (np.array(p.P[j], float) for j in p.F[i]); n = np.cross(b - a, c - a); n /= np.linalg.norm(n) or 1
            if n @ ((a + b + c) / 3 - middle) < 0: n = -n
            if n @ out > above and int(p.C[i]) not in lit: p.C[i] = lighter(int(p.C[i]), by)
