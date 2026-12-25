"""The round by taking away: a bare floor with one figure, eight large faces of three kinds, four lamps. Utilities and what is kept come from parts.py."""
import math, random
import numpy as np
from parts import *

SL = 180                                                                          # way in, compass


FIGURES = {   # pool radius (tiles), rays: (compass, half width at the pool, at the end, the mouth's extra, bend)
    'eight': (3.3, [(22.5 + 45 * k, .92, .36, .75, (-1) ** k * 4.) for k in range(8)]),
    'five': (3.9, [(a, 1.3, .52, 1.0, b) for a, b in ((0, 7), (70, -9), (142, 8), (218, -8), (290, 9))]),
    'deltas': (3.0, [(22.5 + 45 * k, .42, 1.15, .7, (-1) ** k * 3.) for k in range(8)]),
}


# ================================================================ the floor: large worn slabs, the figure cut into them, salt thick at the rim
def pan_unused(): pass


def arm(name, i):
    """The middle line of the i-th river: compass angle in radians at r tiles out."""
    pool, rays = FIGURES[name]; end = FLOOR_R - .04; start = pool - .7; phi, _, _, _, bend = rays[i % len(rays)]
    turn = 360 if i >= len(rays) else 0
    return lambda r: rad(phi + turn + bend * sin(math.pi * min(1, max(0, (r - start) / (end - start)))))


def wet(name, x, z, margin=0.):
    """Is the point (tiles) inside the figure, or within margin of it?"""
    pool, rays = FIGURES[name]; r = math.hypot(x, z); t = math.atan2(x, z) % tau; i = int(t / tau * 72)
    if r < pool + .24 * sin(5 * tau * i / 72 + 1) + .15 * sin(11 * tau * i / 72) + margin: return True
    end = FLOOR_R - .04; start = pool - .7
    for phi, w0, w1, mouth, bend in rays:
        f = min(1, max(0, (r - start) / (end - start))); a = rad(phi + bend * sin(math.pi * f)); d = (t - a + math.pi) % tau - math.pi
        if abs(d) < 1.2 and abs(r * sin(d)) < w0 + (w1 - w0) * f ** .8 + mouth * max(0, (f - .7) / .3) ** 2 + margin: return True
    return False


def worn(poly, R, gapw=.0042):
    """A slab's outline in tiles: every edge sags or bulges a little, every corner is rubbed, and it stands back from its neighbours by the joint."""
    P = [np.array(q, float) for q in poly]; c = np.mean(P, 0); out = []
    for i, a in enumerate(P):
        b = P[(i + 1) % len(P)]; d = b - a; n = np.linalg.norm(d)
        if n < .06: out.append(a); continue
        s = np.array((-d[1], d[0])) / n
        out += [a + d * min(.3, .09 / n), a + d * R.uniform(.4, .6) + s * R.uniform(-.035, .035), b - d * min(.3, .09 / n)]
    return [q - (q - c) / (np.linalg.norm(q - c) or 1) * gapw * 1.5 for q in out]


def lay(p, poly, col, u=U + 2.4):
    c = np.mean(poly, 0); mid = (c[0] * T, u, c[1] * T)
    for i in range(len(poly)): p.pane([mid, (poly[i - 1][0] * T, u, poly[i - 1][1] * T), (poly[i][0] * T, u, poly[i][1] * T)], col)


def ground_floor(p, R, name='five'):
    p.part('joint', priority=1)
    radii = (FLOOR_R + .02, 7.7, 6.4, 5.1, 3.8, 2.5, 1.2, .02)
    for r0, r1 in zip(radii, radii[1:]):
        n = max(10, int(r0 * 6))
        for k in range(n):
            a, b = 360 * k / n, 360 * (k + 1) / n; p.pane([at(a, r0, U + .5), at(b, r0, U + .5), at(b, r1, U + .5), at(a, r1, U + .5)], JOINT)
    p.part('slab', priority=2)
    Q = lambda a, r: (r * sin(a), r * cos(a)); count = 0
    for i in range(len(FIGURES[name][1])):                                          # the land between two rivers: courses that follow their banks
        A, B = arm(name, i), arm(name, i + 1); rows = [2.6, 4.35, 5.95 + R.uniform(-.15, .15), 7.45 + R.uniform(-.15, .15), FLOOR_R - .03]
        for k, (r0, r1) in enumerate(zip(rows, rows[1:])):
            m = (r0 + r1) / 2; arc = (B(m) - A(m)) % tau * m; n = max(1, round(arc / 1.75))
            cut = [0.] + [(j + (R.uniform(-.2, .2)) + (.28 if k % 2 else 0)) / n for j in range(1, n)] + [1.]
            for f0, f1 in zip(cut, cut[1:]):
                ang = lambda f, r: A(r) + ((B(r) - A(r)) % tau) * f
                poly = [Q(ang(f0, r0), r0), Q(ang((f0 + f1) / 2, r0), r0), Q(ang(f1, r0), r0), Q(ang(f1, m), m), Q(ang(f1, r1), r1), Q(ang((f0 + f1) / 2, r1), r1), Q(ang(f0, r1), r1), Q(ang(f0, m), m)]
                col = SLAB[R.choice((0, 1, 1, 2, 2, 3))]; count += 1
                if count % 14 == 5:                                                    # one in fourteen is broken across
                    w = worn(poly, R); c = np.mean(w, 0); ax = R.uniform(0, math.pi); nrm = np.array((cos(ax), sin(ax)))
                    for s in (-1, 1):
                        half = []
                        for j, q in enumerate(w):
                            prev = w[j - 1]; d0, d1 = (prev - c) @ nrm * s, (q - c) @ nrm * s
                            if (d0 > 0) != (d1 > 0): half.append(prev + (q - prev) * d0 / (d0 - d1) + nrm * s * .022 + np.array((R.uniform(-.03, .03), R.uniform(-.03, .03))))
                            if d1 > 0: half.append(q + nrm * s * .022)
                        if len(half) > 2: lay(p, half, col if s > 0 else SLAB[0])
                else: lay(p, worn(poly, R), col)


def figure(p, name, grow=0., u=U + 5.2, col=None, shift=(0., 0.)):
    pool, rays = FIGURES[name]; col = col if col is not None else FIG; end = FLOOR_R - .04
    def tile(x, z):
        x, z = x + shift[0], z + shift[1]; d = math.hypot(x, z)
        if d > end: x, z = x * end / d, z * end / d
        return x * T, z * T
    N = 72; rr = [pool + grow + .24 * sin(5 * tau * i / N + 1) + .15 * sin(11 * tau * i / N) for i in range(N)]
    for i in range(N):
        j = (i + 1) % N; a, b = tau * i / N, tau * j / N
        for f0, f1 in ((0, .34), (.34, .67), (.67, 1)):
            q = [tile(rr[i] * f0 * sin(a), rr[i] * f0 * cos(a)), tile(rr[i] * f1 * sin(a), rr[i] * f1 * cos(a)), tile(rr[j] * f1 * sin(b), rr[j] * f1 * cos(b)), tile(rr[j] * f0 * sin(b), rr[j] * f0 * cos(b))]
            slab(p, q[1 if f0 == 0 else 0:], u, col)
    for phi, w0, w1, mouth, bend in rays:
        start = pool - .7; n = 12; L, Rr = [], []
        for i in range(n + 1):
            f = i / n; r = start + (end - start) * f; a = rad(phi + bend * sin(math.pi * f))
            w = w0 + (w1 - w0) * f ** .8 + mouth * max(0, (f - .7) / .3) ** 2 + grow
            c = np.array((sin(a), cos(a))) * r; s = np.array((cos(a), -sin(a)))
            L.append(tile(*(c + s * w))); Rr.append(tile(*(c - s * w)))
        for i in range(n): slab(p, [L[i], L[i + 1], Rr[i + 1], Rr[i]], u + .03 * (i % 2), col)


def floor_figure(p, R, name):
    p.part('line', priority=3); figure(p, name, .05, U + 3.6, FIGR); figure(p, name, .02, U + 4.0, FIGR, (-.13, .13))      # cut into the stone: the dark lip is wide on one side
    p.part('fill', priority=4); figure(p, name)


def crust(p, x, z, r, h, col, side, u, R):
    """One low scab of salt: an uneven five-sided plate."""
    n = R.choice((5, 5, 6)); t = R.uniform(0, tau); q = []
    for i in range(n):
        a = t + i * tau / n + R.uniform(-.25, .25); m = r * R.uniform(.6, 1.25); q.append(((x + m * cos(a)) * T, u, (z + m * sin(a)) * T))
    p.plate(q, h, col, joint=0, edge=2.2, side=side, tilt=.8, rnd=R)


def rim_salt(p, R, name='five'):
    """The last two tiles of the floor: scabs of salt that thicken toward the edge, none on the water."""
    p.part('crust', priority=5); n = 0
    while n < 620:
        a = R.uniform(0, tau); f = R.random() ** .45; r = 6.85 + (FLOOR_R - 6.95) * f; x, z = r * sin(a), r * cos(a)
        s = R.uniform(.055, .1) + .11 * f * f * R.random()
        if wet(name, x, z, s + .1) or gap(deg(a), SL, 6): continue
        k = R.choice((0, 1, 1, 2)) if f < .75 else R.choice((1, 2, 2, 3)); crust(p, x, z, s, 1.2 + 2.2 * f * R.random(), CRUSTF[k], CRUSTF[max(0, k - 1)], U + 2.5 + R.uniform(0, .3), R); n += 1


# ================================================================ the edge: a broken lip, salt that has crept over it
def lip(p, R):
    r2 = lambda t: 9.85 + .2 * sin(t * .13) + .1 * sin(t * .29)
    r1 = lambda t: FLOOR_R + .3 + .06 * sin(rad(t) * 9) + .04 * sin(rad(t) * 23)
    p.part('shelf'); n = 72
    for k in range(n):
        a, b = 360 * k / n, 360 * (k + 1) / n
        if gap((a + b) / 2, SL, 8.4): continue
        p.pane([at(a, FLOOR_R - .03, U + 2), at(b, FLOOR_R - .03, U + 2), at(b, r1(b), U + 4), at(a, r1(a), U + 4)], SHELF[0])
        p.pane([at(a, r1(a), U + 4), at(b, r1(b), U + 4), at(b, r2(b), U - 22), at(a, r2(a), U - 22)], SHELF[0])
        p.pane([at(a, r2(a), U - 22), at(b, r2(b), U - 22), at(b, r2(b) - .08, -10), at(a, r2(a) - .08, -10)], SHELF[1 + k % 2], look=np.array(at((a + b) / 2, 1)))
    p.part('lip'); a = 0.
    while a < 360:                                                                   # blocks of crust along the edge: uneven, some gone, some slipped
        w = R.uniform(2.2, 5.2); b = a + w; m = (a + b) / 2
        if not gap(m, SL, 8.6):
            if R.random() < .9:
                slip = R.random() < .14; o = r1(m) + R.uniform(-.06, .2) + (.22 if slip else 0); y = U + 5 - (9 if slip else 0)
                q = [at(a + .25, FLOOR_R - .03 + R.uniform(-.03, .05), U + 2), at(m, FLOOR_R - .07 + R.uniform(-.04, .06), U + 2), at(b - .25, FLOOR_R - .03 + R.uniform(-.03, .05), U + 2), at(b - .4, o, y), at(m + R.uniform(-.8, .8), o + R.uniform(-.08, .12), y - 2), at(a + .4, o + R.uniform(-.08, .08), y)]
                p.plate(q, R.uniform(5, 11), EDGE[0] if R.random() < .55 else EDGE[1], joint=1.2, edge=3.5, side=SHELF[0], tilt=2, rnd=R)
        a = b
    p.part('creep'); n = 0
    while n < 430:                                                                   # salt on the shelf below it
        t = R.uniform(0, 360); f = R.random() ** 1.5; r = r1(t) + (r2(t) - r1(t)) * f
        if gap(t, SL, 8.6): continue
        x, z = r * sin(rad(t)), r * cos(rad(t)); y = U + 4 - 26 * f; s = R.uniform(.05, .14) * (1.2 - .5 * f)
        k = R.random(); crust(p, x, z, s, R.uniform(2, 6), EDGE[1] if k < .25 else CRUSTF[1] if k < .65 else SHELF[0], SHELF[1], y - 1, R); n += 1
    for i in range(150):                                                             # and hanging into the brine
        t = R.uniform(0, 360)
        if gap(t, SL, 8.8): continue
        r = r2(t) + .03; x, _, z = at(t, r); ln = R.uniform(18, 58); cone(p, (x, U - 20 + R.uniform(-4, 6), z), (x, U - 20 - ln, z), R.uniform(6, 12), (EDGE[1], SHELF[0], CRUSTF[1], SHELF[0]), n=4)


def planks(p, R):
    p.part('plank'); z = -FLOOR_R + .05
    while z > -27.4:
        d = R.uniform(.55, .7)
        p.board((R.uniform(-6, 6), U - 12, (z - d / 2) * T), (2.8 * T, 16, d * T - 7), WOOD[R.choice((1, 2, 2))], chamfer=2, turn=R.uniform(-.8, .8)); z -= d
    for x in (-1.3, 1.3):
        p.beam((x * T, U - 26, -FLOOR_R * T + 30), (x * T, U - 26, -27.3 * T), 40, 34, WOOD[0], chamfer=4)
    for z in (-10.4, -12.8, -15.2):
        for x in (-1.3, 1.3): p.beam((x * T, -16, z * T), (x * T, U - 26, z * T), 34, 34, WOOD[0], chamfer=5)


def way_rocks(p, R):
    p.part('gate', flat=True)
    z = -15.0
    while z > -27:
        for s in (-1, 1):
            boulder(p, (s * R.uniform(2.5, 3.0) * T, -10, z * T), R.uniform(100, 150), R.uniform(160, 300), R.uniform(90, 130), (ROCKD, ROCKDD), R, n=6)
        z -= R.uniform(.9, 1.3)
    for i in range(50):
        x = R.choice((-1, 1)) * R.uniform(4.6, 9.4); z = R.uniform(-27, -15.5)
        boulder(p, (x * T, -30, z * T), R.uniform(150, 250), R.uniform(160, 280), R.uniform(130, 220), (ROCKDD, ROCKDD), R, n=5)


def rock(p, R):
    """The mine behind the faces: one quiet dark wall, a single rose seam at one height."""
    p.part('face', flat=True)
    t = 0.
    while t < 360:
        step = R.uniform(9, 13); m = t + step / 2
        if not gap(m, SL, 8.5):
            column(p, m, R.uniform(16.7, 17.3), step / 360 * tau * 17 * T * .62, R.uniform(100, 170), wall_height(m) * R.uniform(.95, 1.18), R)
        t += step


def dark_beyond(p, R):
    p.part('far', flat=True)
    a = 0.
    while a < 360:
        a += R.uniform(6, 11)
        x, _, z = at(a, R.uniform(19.4, 21.6))
        boulder(p, (x, 500, z), R.uniform(100, 210), R.uniform(60, 220), R.uniform(80, 170), (ROCKDD, ROCKDD), R, n=5)


# ================================================================ the lamps: four, on salt, and they light him
LAMP_AT, LAMP_R, LAMP_S = 45, 10.8, 210


def lamp(p, R, lit=True):
    """A great lantern hung out toward him from one heavy gallows: what the miners keep him lit with."""
    W = frame(LAMP_AT); P = lambda a, u, d: tuple(W(a, u, d * T))
    x, _, z = at(LAMP_AT, LAMP_R + 1.15)
    p.part('pier', flat=True); boulder(p, (x, -14, z), 170, U + 40, 160, (ROCK, ROCKD), R, n=7)
    p.part('gallows')
    d = LAMP_R + 1.15; top = U + 96 + 1.12 * LAMP_S + 62
    p.beam(P(0, 10, d + .12), P(0, top, d), 84, 84, WOOD[2], chamfer=14, taper=.86)
    p.beam(P(0, top - 26, d + .3), P(0, top - 12, LAMP_R - .22), 62, 66, WOOD[3], chamfer=12)
    p.beam(P(0, top - 250, d - .06), P(0, top - 46, LAMP_R + .3), 50, 50, WOOD[1], chamfer=10)
    p.part('iron')
    p.beam(P(0, top - 40, LAMP_R), P(0, U + 96 + 1.04 * LAMP_S, LAMP_R), 16, 16, IRONL)
    cx, _, cz = at(LAMP_AT, LAMP_R)
    lantern(p, (cx, U + 96, cz), LAMP_S, LAMP_AT + 180, lit, R)


def lamp_light(p, R):
    x, _, z = at(LAMP_AT, 7.7); glow_on_floor(p, (x, z), U + 11)


# ================================================================ the faces: him, eight times, three kinds
K, F_R, LEAN = 1.72, 13.4, .55
MASK = ((-14, 150), (36, 126), (92, 120), (152, 148), (212, 150), (268, 132), (318, 96), (352, 46))


def face(p, t, R, var='shut', mood='shut', side=1):
    """var: shut (both hands over the eyes), low (one hand slid down, that eye looks), gone (one side run away into brine), looked (hands fallen, eyes open and pale).
    mood: the base, 'open' (his warning: hands part, eyes on), 'rest' (he is dead)."""
    W = frame(t); look = tuple(-(W(0, 0, 1) - W(0, 0, 0))); lv = [m[0] for m in MASK]
    gone = side if var == 'gone' else 0

    def P(a, u, pr=0., melt=True):
        hw = float(np.interp(u, lv, [m[1] for m in MASK])); f = min(1., abs(a) / max(1., hw))
        bulge = 104 * (1 - f ** 2) ** .5 + 26 * math.exp(-((u - 262) / 26) ** 2) * (1 - f ** 4) - 22 * math.exp(-((u - 215) / 30) ** 2) * math.exp(-((abs(a) - 62) / 34) ** 2)
        sink = 0.
        if melt and gone and a * gone > 0:
            g = min(1, (a * gone) / 120); u = u - g * max(0, u - 60) * .5 + 14 * g * sin(u * .07 + a * .05); sink = 56 * g
        return tuple(W(a * K, u * K, F_R * T - (bulge - sink) * K + LEAN * max(0, u) * K - pr * K))

    p.part('mask')
    n = 8
    rows = [[P(h_ * (2 * i / n - 1), u) for i in range(n + 1)] for u, h_ in MASK]
    for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for i in range(n): p.pane([lo[i], lo[i + 1], hi[i + 1], hi[i]], MASKC[1] if k < 1 or i in (0, n - 1) else MASKC[0], look=look)
        for i in range(n): p.pane([lo[i], lo[i + 1], hi[i + 1], hi[i]], MASKC[1], look=-np.array(look))      # its back: the near faces are seen from behind
    out = -(W(0, 0, 1) - W(0, 0, 0)); up = out + np.array((0, .8, 0))
    def block(a, b, w0, w1, cols, thick=.82): p.stone(a, b, w0 * K, w0 * K * thick, w1 * K, w1 * K * thick, up=up, cols=cols, joint=1.5 * K, edge=4 * K, rnd=R, rough=2.0)

    p.part('brow', flat=True)
    for s in (-1, 1):
        if s == gone: continue
        for (a0, u0), (a1, u1) in (((10, 250), (66, 276)), ((66, 276), (134, 238))): block(P(s * a0, u0, 6), P(s * a1, u1, 6), 34, 30, (MASKC[2], MASKC[2], MASKC[0], MASKC[1]))
    p.part('nose', flat=True)
    block(P(0, 250, 2), P(0, 152, 30), 30, 52, (MASKC[2], MASKC[2], MASKC[0], MASKC[1]))
    p.part('mouth')
    if mood == 'rest':
        line = [(-72, 78), (-34, 102), (0, 108), (34, 102), (72, 78)]
        for (a0, u0), (a1, u1) in zip(line, line[1:]): block(P(a0, u0, 8), P(a1, u1, 8), 18, 18, (MASKC[2], MASKC[2], MASKC[1], DARK))
    else:
        top = [(-88, 62), (-60, 112), (-22, 136), (22, 136), (60, 112), (88, 62)]; bot = [(88, 62), (48, 48), (0, 58), (-48, 48), (-88, 62)]
        p.pane([P(a, u, 8) for a, u in top + bot[1:-1]], GUM, look=look)
        for line, lift in ((top, 7), (bot, -5)):
            for (a0, u0), (a1, u1) in zip(line, line[1:]): block(P(a0, u0 + lift, 9), P(a1, u1 + lift, 9), 22, 22, (MASKC[2], MASKC[2], MASKC[1], MASKC[1]))
        p.part('teeth')
        for a, u, d in ((-46, 116, -1), (0, 134, -1), (46, 116, -1), (-25, 56, 1), (25, 56, 1)):
            if gone and a * gone > 10: continue
            cone(p, P(a, u + 2 * d, 16), P(a, u + d * 42, 20), 16 * K, (HANDC[0], HANDC[1]), n=4)
    for s in (-1, 1):                                                              # the eyes, under the hands or not
        ex, eu = s * 62, 214
        ring = lambda rx, ru, pr, m=10: [P(ex + rx * cos(tau * i / m), eu + ru * sin(tau * i / m), pr) for i in range(m)]
        bare = mood == 'open' or var == 'looked' or (var == 'low' and s == side) or s == gone
        if mood == 'rest':
            arc = [(ex - 42, eu + 6), (ex, eu - 18), (ex + 42, eu + 6)]
            if s != gone:
                for (a0, u0), (a1, u1) in zip(arc, arc[1:]): block(P(a0, u0 + 12, 18), P(a1, u1 + 12, 18), 24, 24, (MASKC[2], MASKC[2], MASKC[1], DARK)); p.beam(P(a0, u0 - 4, 34), P(a1, u1 - 4, 34), 12 * K, 12 * K, DARK)
            continue
        if not bare: continue
        p.part('socket'); p.pane(ring(50, 40, 26), DARK, look=look)
        if s != gone:
            p.part('eye')
            if mood == 'open': p.pane(ring(36, 29, 52), EYEG[1], look=look); p.pane(ring(21, 17, 70), EYEG[0], look=look)
            else: p.pane(ring(27, 20, 46), EYEG[2], look=look); p.pane(ring(11, 10, 58), EYEG[1], look=look)
        if mood == 'open' or s == gone:
            p.part('torrent')
            wide = 2.1 if s == gone and mood != 'open' else 1.0
            line = [(ex, eu - 14), (ex + s * 16, 150), (ex + s * 40, 70), (ex + s * 54, -18)]
            melted = s == gone and mood != 'open'
            for wd, col, pr in (((28 * wide, BRINE[0], 46), (6, EYEG[1], 54)) if melted else ((28, EYEG[2], 46), (12, EYEG[0], 54))):
                for k, ((a0, u0), (a1, u1)) in enumerate(zip(line, line[1:])):
                    w0, w1 = wd * (1 + .25 * k), wd * (1 + .25 * (k + 1)); p.pane([P(a0 - w0, u0, pr), P(a0 + w0, u0, pr), P(a1 + w1, u1, pr), P(a1 - w1, u1, pr)], col, look=look)
    HC = (HANDC[0], HANDC[1], HANDC[2], MASKC[1])
    for s in (-1, 1):                                                              # the two small hands, with weight
        if s == gone: continue
        how = mood
        if mood == 'shut':
            if var == 'looked': how = 'fallen'
            elif var == 'low' and s == side: how = 'slid'
        if how == 'shut': sh = lambda a, u, pr: P(s * a, u, pr, False)
        elif how == 'open': sh = lambda a, u, pr: P(s * (a + 78 + .34 * max(0, u - 150)), u + 2, pr + 10, False)
        elif how == 'slid': sh = lambda a, u, pr: P(s * (a + 36 + .12 * max(0, u - 150)), u - 118, pr + 14, False)
        elif how == 'fallen': sh = lambda a, u, pr: P(s * (a + 62 + .5 * max(0, u - 150)), u * .62 - 8, pr + 16, False)
        else: sh = lambda a, u, pr: P(s * (a + 70), 190 - (u - 146) * .85, pr + 10, False)     # rest: fingers hang
        p.part('arm', flat=True)
        block(tuple(W(s * 250 * K, -30, (F_R - .45) * T)), sh(152, 116, 40), 96, 68, HC)
        p.part('palm', flat=True)
        block(sh(152, 112, 42), sh(92, 192, 62), 72, 118, HC, .55)
        p.part('finger', flat=True)
        for i, (a0, a1, a2, u1, u2) in enumerate(((132, 138, 120, 262, 298), (98, 98, 86, 276, 326), (64, 58, 46, 272, 314), (31, 22, 16, 250, 284))):
            b0 = sh(a0 - 6, 184 + 4 * i, 58); b1 = sh(a1, u1, 82); b2 = sh(a2, u2, 48)
            block(b0, b1, 39, 36, HC); block(b1, b2, 36, 24, HC)
        p.part('thumb', flat=True)
        block(sh(146, 130, 44), sh(92, 112, 78), 46, 36, HC); block(sh(92, 112, 78), sh(46, 128, 66), 36, 24, HC)
    p.part('crown', flat=True)
    for a, u, sz in ((0, 376, 62), (-74, 352, 50), (76, 346, 54), (-128, 298, 40), (134, 286, 44), (30, 424, 36)):
        if gone and a * gone > 0: a, u = a * 1.05, u * .62
        x, y, z = tuple(W(a * K, (u - 20) * K, (F_R + LEAN * max(0, u) * K / T + .1) * T)); boulder(p, (x, y - sz * K * .5, z), sz * K * 1.1, sz * K * 1.2, sz * K * .7, (HANDC[2], MASKC[0]), R, n=6)
    p.part('footsalt', flat=True)
    for i, a in enumerate((-176, -108, -38, 38, 108, 176)):
        big = 2.0 if gone and a * gone > 0 else 1.0
        x, _, z = tuple(W(a * K, 0, (F_R - 1.45 + .4 * (abs(a) > 130)) * T)); boulder(p, (x, -8, z), R.uniform(46, 70) * big, R.uniform(36, 66) * big, R.uniform(40, 64) * big, (MASKC[1], MASKC[1]), R, n=5)


def face_weeps(p, g, t, R, var='shut', side=1, C=128):
    """Brine sliding from under the hands to the water: a thread either side and bright drops."""
    W = frame(t); inward = -(W(0, 0, 1) - W(0, 0, 0)); look = tuple(inward); across = W(1, 0, 0) - W(0, 0, 0)
    at_ = lambda a, u: np.array(W(a * K, u * K, F_R * T - 118 * K + LEAN * max(0, u) * K))
    g.joint('root', None, tuple(at_(0, 180)))
    lines = [[at_(s * a, u) for a, u in ((66, 168), (86, 118), (112, 60), (132, -14))] for s in (-1, 1) if not (var == 'gone' and s == side)]
    p.part('thread', 'root')
    for ln in lines:
        for i, (a, b) in enumerate(zip(ln, ln[1:])): p.pane([tuple(a - across * (12 + 3 * i)), tuple(a + across * (12 + 3 * i)), tuple(b + across * (15 + 3 * i)), tuple(b - across * (15 + 3 * i))], h(33, 4, 56), look=look)
    phase = [R.random() for _ in range(2)]
    def along(ln, u):
        f = u * (len(ln) - 1); i = min(len(ln) - 2, int(f)); return ln[i] + (ln[i + 1] - ln[i]) * (f - i)
    drops = []
    for n, ln in enumerate(lines):
        for m in range(2):
            j = f'w{n}{m}'; o = ln[0] + inward * 16; g.joint(j, 'root', tuple(o)); p.part('drop', j); p.glow(j, 0); drops.append((j, n, (phase[n] + m * .5) % 1))
            p.pane([tuple(o + (0, 54, 0)), tuple(o - across * 18), tuple(o - (0, 28, 0)), tuple(o + across * 18)], h(33, 3, 98), look=look)
    def pose(c):
        o = {}
        for j, n, ph in drops:
            u = (c / C + ph) % 1; q = along(lines[n], u ** 1.3) - lines[n][0]; o[j + '.move'] = (q[0], q[1], q[2])
            o[j + '.fade'] = 1 - min(1, u / .12) if u < .12 else 0 if u < .86 else (u - .86) / .14
        return o
    g.sampled('idle', pose, C, 4)


RING = [(22.5, 'shut', 1), (67.5, 'low', 1), (112.5, 'shut', 1), (157.5, 'gone', 1), (202.5, 'low', -1), (247.5, 'shut', 1), (292.5, 'looked', 1), (337.5, 'gone', -1)]


# ================================================================ the one thing put back: the pit head, on the axis
def pithead(p, R):
    """What says mine: two great legs, a crosshead and one winding wheel over the black mouth of the old working, at the far end of the axis.
    Low enough (about 600) that the camera behind the north edge looks over it."""
    d = 14.3 * T
    p.part('mouth'); p.pane([(a, u, d + 150) for a, u in ((-170, -10), (170, -10), (170, 190), (90, 250), (-90, 250), (-170, 190))], DARK, look=(0, 0, -1))
    p.part('pier', flat=True)
    for s in (-1, 1): boulder(p, (s * 215, -14, d), 130, U + 20, 130, (ROCK, ROCKD), R, n=7)
    p.part('leg')
    for s in (-1, 1):
        p.beam((s * 238, 30, d), (s * 150, U + 330, d), 72, 72, WOOD[2], chamfer=14, taper=.86)
    p.part('head')
    p.beam((-222, U + 232, d - 14), (222, U + 232, d - 14), 60, 54, WOOD[3], chamfer=12)
    p.part('wheel')
    c = (0, U + 396, d - 40); rr = 128; n = 14
    P = lambda a, m: (m * sin(a), c[1] + m * cos(a), c[2])
    for k in range(n): p.beam(P(tau * k / n, rr), P(tau * (k + 1) / n, rr), 36, 38, RIM_WOOD[k % 2], chamfer=7, up=(0, 0, 1))
    for k in range(6): p.beam(c, P(tau * k / 6 + .26, rr - 8), 20, 24, WOOD[2], chamfer=4, up=(0, 0, 1))
    p.turned(c, [(-44, 20), (-30, 38), (30, 38), (44, 20)], IRONL, n=8, axis='back')
    for s in (-1, 1): p.beam((s * 150, U + 318, d), (0, U + 396, d + 8), 30, 30, WOOD[1], chamfer=6)
    p.part('rope'); p.beam((rr - 10, U + 396, d - 40), (rr - 10, U + 20, d - 40), 12, 12, IRON)
