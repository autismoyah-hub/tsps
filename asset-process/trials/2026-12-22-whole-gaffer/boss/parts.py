"""Helpers: oriented faces, the glass bulb, the flame with its face, the bellows and the man inside."""
import math
import numpy as np
from paint import *

V = lambda *a: np.array(a, float)


def tri_out(s, a, b, c, col, centre, alpha=0):
    """a face turned away from `centre`"""
    p, q, r = (V(*s.P[i]) for i in (a, b, c))
    if np.cross(q - p, r - p) @ ((p + q + r) / 3 - V(*centre)) < 0: b, c = c, b
    s.tri(a, b, c, col, alpha)


def quad_out(s, a, b, c, d, col, centre, alpha=0, turn=0):
    if turn: a, b, c, d = b, c, d, a
    tri_out(s, a, b, c, col, centre, alpha); tri_out(s, c, d, a, col, centre, alpha)


def loft(s, loops, cols, centre=None, cap0=None, cap1=None):
    """loops of equal count -> skin, each face turned out from the loft's own axis"""
    for i, (a, b) in enumerate(zip(loops, loops[1:])):
        c = centre or tuple(np.mean([s.P[j] for j in a + b], 0))
        n = len(a)
        for k in range(n):
            col = cols(i, k) if callable(cols) else cols[i] if isinstance(cols, list) else cols
            quad_out(s, a[k], a[(k + 1) % n], b[(k + 1) % n], b[k], col, c, turn=k % 2)
    for loop, col in ((loops[0], cap0), (loops[-1], cap1)):
        if col is None: continue
        m = np.mean([s.P[j] for j in loop], 0)
        other = np.mean([s.P[j] for j in (loops[1] if loop is loops[0] else loops[-2])], 0)
        t = s.v(*m, label=s.L[loop[0]], new=True)
        for k in range(len(loop)): tri_out(s, loop[k], loop[(k + 1) % len(loop)], t, col, other)


# ---------------------------------------------------------------- the glass bulb
ONION = [(-.99, .30), (-.84, .46), (-.60, .76), (-.24, .99), (.14, 1.02), (.52, .88), (.82, .60), (.98, .26)]   # height, width in radii
PALE = h(32, 2, 96)


def glass(s, c, r, n=12, lean=(0, 1, -.22)):
    """a blown bulb. Nearly clear where it faces the front (the face shows); behind and at the sides a thin pale skin (neutral, so the fire behind it
    does not turn green), pale over the crown so there is a rim from every side, thick at the neck with a solid lip, one long highlight and a short one"""
    s.glow('glass', 8)
    s.part('glass', 'glass')
    w = V(*lean); w /= np.linalg.norm(w)
    u = V(1, 0, 0); q = np.cross(w, u)
    if q[2] > 0: q = -q
    def at(y, k, a, out=1.0): return V(*c) + w * y * r * out + (u * math.sin(a) + q * math.cos(a)) * k * r * out        # a: 0 faces the front
    R = [[s.v(*at(y, k, math.tau * i / n), label='glass', new=True) for i in range(n)] for y, k in ONION]
    top = s.v(*(V(*c) + w * r * 1.07), label='glass', new=True)

    def face(tri, col, al):
        tri_out(s, *tri, col, c)
        al = int(al) + (int(al) % 8 == 6)
        s.alpha[-1] = al

    for j, (a, b) in enumerate(zip(R, R[1:])):
        for i in range(n):
            front = math.cos(math.tau * (i + .5) / n)
            if j == 0: col, al = AQUA[2], 56                          # the thick neck
            elif j == 1: col, al = AQUA[2], 150 if front < .6 else 215
            elif j >= 5: col, al = PALE, 146 + 30 * (j == 5) + 40 * (front > .6)      # the crown: the rim one sees from anywhere
            elif front > .55: col, al = PALE, 236
            elif front > -.2: col, al = AQUA[3], 190
            else: col, al = PALE, 186
            i2 = (i + 1) % n
            face((a[i], a[i2], b[i2]), col, al); face((b[i2], b[i], a[i]), col, al)
    for i in range(n): face((R[-1][i], R[-1][(i + 1) % n], top), PALE, 140)

    def stroke(a0, rows, wide, alpha, out=1.015):
        """a curved bar of light lying on the bulb"""
        L = [s.v(*at(y, k, a0 - wide * t, out), label='glass', new=True) for (y, k), t in zip(rows, (.2, .9, 1, .7, .2))]
        M = [s.v(*at(y, k, a0 + wide * t, out), label='glass', new=True) for (y, k), t in zip(rows, (.2, .9, 1, .7, .2))]
        for x in range(len(rows) - 1):
            face((L[x], M[x], M[x + 1]), SHINE, alpha); face((M[x + 1], L[x + 1], L[x]), SHINE, alpha)

    long_ = [(.80, .63), (.52, .88), (.14, 1.02), (-.24, .99), (-.52, .83)]
    stroke(-1.05, long_, .10, 84)                                     # the long one, front left, seen from front and side
    stroke(2.25, long_, .08, 118)                                     # and behind right
    stroke(1.55, [(.72, .71), (.52, .88), (.34, .96), (.14, 1.02), (-.02, 1.01)], .06, 130)
    # the lip: a ring of thick glass on the pipe's mouth. It belongs to the PIPE: it does not swell, and it is what is left when the bulb bursts
    s.glow()
    s.part('collar', 'head')
    lip = lambda y, k: [s.v(*at(y, k, math.tau * i / n), label='head', new=True) for i in range(n)]
    A, B, C_, D_ = lip(-1.06, .31), lip(-.96, .41), lip(-.88, .40), lip(-.95, .24)
    for x, y_ in ((A, B), (B, C_), (C_, D_), (D_, A)):
        for i in range(n):
            i2 = (i + 1) % n
            face((x[i], x[i2], y_[i2]), AQUA[1], 96); face((y_[i2], y_[i], x[i]), AQUA[1], 96)
    s.glow()
    return R


# ---------------------------------------------------------------- the flame and its face
TH = [0, 12, 26, 42, 62, 88, 120, 150, 180]
TH = TH + [-t for t in TH[-2:0:-1]]
PH = [-70, -52, -34, -16, 0, 16, 34, 52, 70]
TONGUES = (('tongue1', -.6, 1.55, -.42), ('tongue2', 1.75, .85, .30), ('tongue3', -2.5, 1.05, -.18), ('tongue2', .75, .5, .20))   # joint, round, height, lean


def flame(s, c, r, root=None):
    """a welded body of fire, not a ball: waisted, twisted, three tongues of very different length. The eyes and the mouth are torn holes that go IN,
    darkening, with a white ember at the bottom of each"""
    cx, cy, cz = c
    s.glow('flame', 0)
    s.part('flame', 'flame')

    def tongue(t):
        t = math.radians(t)
        best, who, lean = 0, None, 0
        for name, at_, hi, ln in TONGUES:
            w = max(0, math.cos(t - at_)) ** 14 * hi
            if w > best: best, who, lean = w, name, ln
        return best, who, lean

    def pos(t, p, k=1.0, lift=True):
        t_, p_ = math.radians(t), math.radians(p)
        rr = r * k
        if abs(t) > 50 or p > 40: rr *= 1 + .10 * math.sin(3 * t_ + 2.4 * p_) + .06 * math.sin(5 * t_ - 1.7 * p_ + 1)     # licks in the flanks
        if p < -20: rr *= 1.0 - .12 * min(1, (-20 - p) / 50)                                                              # waisted toward the pipe
        x, u, b = cx + rr * math.cos(p_) * math.sin(t_), cy + rr * math.sin(p_), cz - rr * math.cos(p_) * math.cos(t_)
        if p > 0: x += r * .10 * math.sin(math.radians(p) * 2.2)                                                          # the body sways as it rises
        if lift and p >= 52:
            w, _, lean = tongue(t)
            f = (p - 34) / 36
            u += r * .92 * w * f; b += r * .30 * w * f; x = cx + (x - cx) * (1 - .42 * f) + r * lean * w * f
        return (x, u, b)

    G = {}
    for i, p in enumerate(PH):
        for t in TH:
            k = 1.0
            if p == 34 and abs(t) <= 42: k = 1.12 if abs(t) >= 12 else 1.02
            if p == 16 and t == 0: k = 1.07
            if p == -52 and abs(t) <= 26: k = 1.05
            lab = 'flame'
            if p >= 52:
                w, who, _ = tongue(t)
                if w > .25: lab = who
            G[i, t] = s.v(*pos(t, p, k), label=lab)

    def col(i, t, t2):
        mid = (abs(t) + abs(t2)) / 2
        v = [3, 4, 4, 4, 4, 3, 2, 1][i]                    # hottest round the holes, red at the tips
        if i in (2, 3) and mid < 20: v += 1                # the brightness pools on the face, it does not ring him
        streak = {62: 1, -88: 1, 150: 1, -62: -1, 88: -1, -150: -1}.get(t, 0)      # licks that run UP, so no band goes round him
        if i < 7: v += streak
        if mid > 75: v -= 1
        if mid > 135: v -= 1
        return FLAME[max(0, min(6, v))]

    skip = set()
    for i in (4, 5):
        for t in (12, 26): skip.add((i, t))
        for t in (-26, -42): skip.add((i, t))
    for i in (1, 2):
        for t in (-42, -26, -12, 0, 12, 26): skip.add((i, t))
    for i in range(len(PH) - 1):
        for j, t in enumerate(TH):
            t2 = TH[(j + 1) % len(TH)]
            if (i, t) in skip: continue
            quad_out(s, G[i, t], G[i, t2], G[i + 1, t2], G[i + 1, t], col(i, t, t2), c, turn=(j + i) % 2)
    last = len(PH) - 1
    top = s.v(cx - r * .10, cy + r * 1.22, cz + r * .12, label='flame')
    for j, t in enumerate(TH): tri_out(s, G[last, t], G[last, TH[(j + 1) % 16]], top, FLAME[2], c)
    bot = s.v(*(root or (cx, cy - r * 1.05, cz)), label='flame')
    for j, t in enumerate(TH): tri_out(s, G[0, TH[(j + 1) % 16]], G[0, t], bot, FLAME[3], c)

    def inward(pt, d):
        v = V(*pt) - V(*c); return tuple(V(*pt) - v / np.linalg.norm(v) * d)

    def loop(pts, d=0.0, k=1.0, drop=0.0):
        P = np.array(pts, float); m = P.mean(0)
        return [s.v(*(V(*inward(m + (p - m) * k, d)) + V(0, -drop, 0)), label='flame', new=True) for p in P]

    def burn(hole, outline, deep, drop, core=.3):
        """torn lip glowing, then darker and darker inward, and a white ember far down"""
        a = loop(outline); s.bridge(hole, a, FRIM)
        b = loop(outline, d=r * deep * .45, k=.80, drop=drop * .3); s.bridge(a, b, FDARK2)
        d_ = loop(outline, d=r * deep, k=.52, drop=drop * .7); s.bridge(b, d_, FDARK)
        e = loop(outline, d=r * deep * 1.02, k=core, drop=drop); s.bridge(d_, e, HOLE); s.cap(e, PUP)

    for q, big in ((1, 1.0), (-1, 1.14)):                              # the eyes: torn, slanted, one larger, a lick running up from the outer corner
        hole = [G[4, q * 12], G[4, q * 26], G[4, q * 42], G[5, q * 42], G[6, q * 42], G[6, q * 26], G[6, q * 12], G[5, q * 12]]
        outline = [pos(q * a_, 16 + (b_ - 16) * big, k) for a_, b_, k in ((8, 2, 1.01), (25, -5, 1.0), (41, 7, 1.0), (52, 42, 1.04), (37, 27, 1.03), (23, 30, 1.09), (9, 18, 1.08), (15, 10, 1.0))]
        burn(hole, outline, .17, 3, core=.42)
    hole = [G[1, t] for t in (-42, -26, -12, 0, 12, 26, 42)] + [G[2, 42]] + [G[3, t] for t in (42, 26, 12, 0, -12, -26, -42)] + [G[2, -42]]
    # the mouth: a howl torn crooked, wider below one eye than the other
    lip = [pos(t, p, k) for t, p, k in ((-34, -46, 1.0), (-25, -55, 1.0), (-9, -59, 1.02), (2, -50, 1.02), (13, -57, 1.02), (27, -47, 1.0), (33, -34, 1.0), (40, -22, 1.02),
                                        (25, -25, 1.0), (15, -16, 1.04), (3, -26, 1.02), (-13, -17, 1.02), (-23, -27, 1.0), (-39, -15, 1.02), (-31, -33, 1.0))]
    burn(hole, lip, .28, 12, core=.3)
    s.glow()


# ---------------------------------------------------------------- the man who never stopped blowing (seen only when the glass is stretched thin)
def man(s, c):
    """an old glass-blower sitting in the middle of the fire, knees up, the pipe at his lips; about 150 high"""
    cx, cy, cz = c
    at = lambda x, u, b: (cx + x * 1.18, cy + u * 1.18, cz + b * 1.18)
    s.glow('man', 250)

    def bar(a, b, r0, r1, col, n=4, lab='man'):
        a, b = V(*at(*a)), V(*at(*b)); w = (b - a) / np.linalg.norm(b - a)
        u = np.cross(w, (0, 0, 1) if abs(w[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); q = np.cross(w, u)
        ring = lambda p, r: [s.v(*(p + (u * math.cos(math.tau * i / n + .8) + q * math.sin(math.tau * i / n + .8)) * r), label=lab, new=True) for i in range(n)]
        loft(s, [ring(a, r0), ring(b, r1)], col, cap0=col, cap1=col)

    s.part('man', 'man')
    bar((0, -46, 16), (0, 18, -2), 17, 26, RAG)                        # trunk, bent forward
    bar((0, 14, -2), (0, 36, -10), 26, 12, RAG2)
    # the head, big, cheeks full
    for sx in (1,):
        ring = lambda u_, rx, rz, b_: [s.v(*at(rx * math.sin(math.tau * i / 8), u_, b_ - rz * math.cos(math.tau * i / 8)), label='man', new=True) for i in range(8)]
        L = [ring(34, 8, 8, -16), ring(42, 30, 18, -16), ring(60, 24, 24, -14), ring(80, 20, 20, -10), ring(90, 6, 8, -6)]
        loft(s, L, lambda i, k: (BONE if i in (1, 2) else BONE2), cap0=BONE3, cap1=BONE3)
    s.part('manface', 'man')
    for q in (1, -1):                                                   # sockets
        a = [s.v(*at(q * x, u_, b_), label='man', new=True) for x, u_, b_ in ((4, 62, -39), (17, 68, -36), (14, 55, -39))]
        tri_out(s, *a, FDARK, at(0, 60, -14))
    # beard, the pipe at his lips and its bowl of glass
    a = [s.v(*at(*p), label='man', new=True) for p in ((-18, 40, -34), (18, 40, -34), (0, -4, -38))]
    tri_out(s, *a, BONE, at(0, 20, -10))
    s.part('manpipe', 'man')
    bar((0, 46, -34), (0, -74, -62), 8, 8, BRASS2)
    bar((0, -74, -62), (0, -86, -64), 10, 18, BRASS)
    s.part('man', 'man')
    for q in (1, -1):
        bar((q * 24, 12, 0), (q * 48, -20, -26), 14, 11, RAG2)           # upper arm
        bar((q * 48, -20, -26), (q * 9, -2, -46), 11, 9, BONE2)          # forearm to the pipe
        bar((q * 16, -44, 14), (q * 50, -10, -34), 19, 14, RAG)          # thigh
        bar((q * 50, -10, -34), (q * 38, -62, -28), 14, 10, BONE2)       # shin
        bar((q * 38, -62, -28), (q * 40, -68, -52), 9, 12, BONE3)
    s.glow()
