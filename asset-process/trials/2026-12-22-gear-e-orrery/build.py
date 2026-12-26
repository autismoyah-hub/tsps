"""The Orrery hunter: a ranged set from a boss in a ruined observatory.

One idea: the hunter wears the observatory's broken armillary ring round the head and sights through one great lens.
Helm authored whole on the bare head; body on Torva's mesh and legs on Masori chaps, whose fit, labels, priorities and
female meshes are kept. Everything is in author space (x, up, back); the wearer's RIGHT is negative x, FRONT is negative back.
"""
import math
from collections import Counter, defaultdict
import numpy as np
from osrskit.gear import Donor, ladder, to_female, _clip, _shells
from osrskit.sculpt import Skin
from osrskit.colour import hsl, lighter

# ---- ONE ladder for helm, body and legs
NIGHT = ladder(42, 2, (7, 12, 17, 23, 30, 40))     # the value family that owns the figure: night sky
MOON = ladder(40, 1, (38, 55, 72, 90, 104))        # the second block: cold silver
BRASS = ladder(6, 4, (22, 34, 46, 60))             # small: rims, joints, the instrument
BRIGHT = hsl(40, 1, 118)                             # silver on the back, where the light does not reach
STAR, GLINT = hsl(32, 6, 62), hsl(32, 5, 104)      # the one accent: the lens, repeated at the eye, the chest and in the back's stars
PIT = hsl(43, 2, 3)


# ---------------------------------------------------------------- shapes
def lift_back(d, mask, by):
    """Lighten the night of what faces away from the front: backs get a third of the light and go black otherwise."""
    d.paint(mask & d.near(colour_is=lambda h, s, l: h == 42), lambda c, n, col: lighter(col, by))


def poly_ring(c, rx, ry, n, turn=0.):
    return [(c[0] + rx * math.cos(turn + math.tau * k / n), c[1] + ry * math.sin(turn + math.tau * k / n)) for k in range(n)]


def disc(s, cx, cu, back, r, col, n=6, dome=1.):
    """A facing disc (normal to the front): a fan with a raised middle. col: list of colours round it."""
    R = [s.v(x, u, back, new=True) for x, u in poly_ring((cx, cu), r, r, n, math.pi / 2)]
    s.fan(R[::-1], s.v(cx, cu, back - dome, new=True), col)
    return R


def band_ring(s, cx, cu, b0, b1, r0, r1, col, n=6):
    """A short barrel from radius r0 at depth b0 to radius r1 at depth b1 (b1 nearer the front)."""
    A = [s.v(x, u, b0, new=True) for x, u in poly_ring((cx, cu), r0, r0, n, math.pi / 2)]
    B = [s.v(x, u, b1, new=True) for x, u in poly_ring((cx, cu), r1, r1, n, math.pi / 2)]
    for k in range(n):
        j = (k + 1) % n; s.quad(A[j], A[k], B[k], B[j], col[k % len(col)])
    return B


def ball(s, c, r, cols, n=8, label=None, squash=1.):
    """A planet: three rings and two poles; cols top to bottom (4)."""
    cx, cu, cb = c
    R = [s.ring((cx, cu + r * h * squash, cb), r * w, r * w, n, label=label) for h, w in ((.62, .78), (0, 1), (-.62, .78))]
    s.fan(R[0], (cx, cu + r * squash, cb), cols[0]); s.between(R[0], R[1], cols[1], both=False)
    s.between(R[1], R[2], cols[2], both=False); s.fan(R[2], (cx, cu - r * squash, cb), cols[3])


YAW = math.radians(17)                              # the hoop is turned about the upright: it has width from the side as well


def on_hoop(centre, r, q, lean, depth=0.):
    """A point of the hoop: angle q (degrees) from +x (wearer's left) toward up, radius r, leaning back at the top."""
    cx, cu, cb = centre; a = math.radians(q)
    x, u, b = r * math.cos(a), r * math.sin(a), lean * r * math.sin(a) + depth
    return (cx + x * math.cos(YAW) - b * math.sin(YAW), cu + u, cb + x * math.sin(YAW) + b * math.cos(YAW))


def orbit(centre, radius, angles, lean): return [on_hoop(centre, radius, q, lean) for q in angles]


def hoop(s, centre, angles, r_out, r_in, half, lean, faces, label=None):
    """A flat graduated hoop with a rectangular section. faces: f(segment) -> (front, outer, rear, inner) colours."""
    R = []
    for q in angles:
        at = lambda r, d: s.v(*on_hoop(centre, r, q, lean, d), label=label, new=True)
        R.append([at(r_out, -half), at(r_out, half), at(r_in, half), at(r_in, -half)])       # front-outer, rear-outer, rear-inner, front-inner
    for i, (A, B) in enumerate(zip(R, R[1:])):
        front, outer, rear, inner = faces(i)
        s.quad(A[0], A[3], B[3], B[0], front); s.quad(A[1], A[0], B[0], B[1], outer)
        s.quad(A[2], A[1], B[1], B[2], rear); s.quad(A[3], A[2], B[2], B[3], inner)
    for E, flip in ((R[0], False), (R[-1], True)):      # closed ends
        s.quad(*(E[::-1] if flip else E), faces(0)[1])
    return R


def cut_in(s, cuts, inner, around, c1, c2, one_side_dark=False):
    """Fill strip 1 (nose to cheek, both sides) of two sections with a rim round an inner slit of its own: the slit is part of the
    skin, so the client cannot sort it behind the face. one_side_dark: the right eye (under the lens) stays dark."""
    A, B = cuts; n = len(A)
    for sd in (1, -1):
        at = lambda sec, k: sec[k if sd > 0 else (n - k) % n]
        out = [at(A, 1), at(A, 2), at(B, 2), at(B, 1)]; q = [s.v(sd * x, u, b) for x, u, b in inner]
        if sd < 0: out = [out[1], out[0], out[3], out[2]]; q = [q[1], q[0], q[3], q[2]]
        for k in range(4): s.quad(out[k], out[(k + 1) % 4], q[(k + 1) % 4], q[k], around)
        dark = one_side_dark and sd < 0
        s.tri(q[0], q[1], q[2], PIT if dark else c1); s.tri(q[2], q[3], q[0], PIT if dark else c2)


# ---------------------------------------------------------------- helm
def helm():
    s = Skin(); s.part('shell', 1)
    H, M_, B = NIGHT, MOON, BRASS
    N = [s.v(7, 164, -8, 2), s.v(7, 165, 4, 2), s.v(-7, 165, 4, 2), s.v(-7, 164, -8, 2)]      # the donor's own neck ring
    # half sections from the front middle round +x to the back: front, nose, cheek, temple, hood edge, behind ear, nape, back
    J = s.cut([(0, 165, -20), (3, 166, -18), (7, 168, -14), (9, 170, -8), (10, 170, -5), (10, 169, 3), (6, 168, 7), (0, 168, 8)])
    M = s.cut([(0, 173, -20), (2, 173, -19), (7, 174, -16), (10, 175, -9), (11, 175, -6), (10, 175, 3), (5, 174, 7), (0, 174, 8)])
    U = s.cut([(0, 178, -20), (2, 178, -19), (8, 180, -15), (10, 180, -9), (11, 180, -6), (11, 180, 3), (5, 179, 8), (0, 179, 9)])
    L = s.cut([(0, 183, -19), (2, 185, -18), (8, 187, -14), (10, 187, -9), (11, 187, -6), (11, 187, 3), (5, 186, 9), (0, 186, 10)])
    T = s.cut([(0, 186, -21), (2, 189, -20), (9, 190, -16), (11, 190, -9), (12, 190, -5), (11, 189, 4), (5, 188, 9), (0, 188, 11)])
    C = s.cut([(0, 194, -16), (2, 195, -15), (5, 196, -11), (7, 196, -8), (8, 196, -5), (7, 195, 3), (3, 193, 8), (0, 193, 10)])
    s.bridge(N, J, PIT)
    #                  nose        cheek       jaw         edge        side        back        spine
    s.between(J, M, [M_[3], M_[2], M_[1], B[2], H[2], H[2], M_[2]], skip=(1,))
    s.between(M, U, [M_[4], M_[3], M_[2], B[2], H[3], H[2], M_[3]])
    s.between(U, L, [M_[4], PIT, PIT, B[1], B[1], B[2], B[3]], skip=(1,))   # the dark slot: the nose line runs through it
    s.between(L, T, [M_[3], M_[3], M_[2], B[3], H[4], H[3], M_[3]])      # the brim of the hood, silver, peaked down on the nose
    s.between(T, C, [H[4], H[4], H[3], H[3], H[4], H[3], M_[2]])
    s.fan(C, (0, 198, -4), lambda i: M_[2] if i in (6, 7) else H[4])
    # the left eye is a slant of light cut into the slot; the two breathing cuts run toward the nose line
    cut_in(s, (J, M), [(3, 169, -18), (7, 171, -15), (7, 173, -15), (3, 170, -19)], M_[2], H[0], H[0])
    cut_in(s, (U, L), [(3, 180, -18), (6, 182, -15), (7, 185, -14), (3, 182, -18)], PIT, STAR, GLINT, one_side_dark=True)
    # the sighting lens over the right eye: brass collar, barrel, silver rim, glass
    band_ring(s, -6.5, 183, -18, -22, 6.5, 6, [B[1], B[2], B[3], B[2], B[1], B[0]])
    band_ring(s, -6.5, 183, -22, -24, 6, 4, [B[3], B[3], M_[4], M_[3], B[2], B[2]])
    disc(s, -6.5, 183, -24, 4, [STAR, STAR, GLINT, STAR, STAR, STAR], dome=1.5)
    # ---- the broken armillary ring
    centre, lean = (0, 191, 9), .2
    angles = list(np.linspace(-32, 214, 16))
    hoop(s, centre, angles, 29, 23.5, 1.8, lean,
         lambda i: (M_[4] if i % 3 == 0 else M_[2], M_[4], M_[2] if i % 3 == 0 else M_[1], M_[0]))
    # its snapped end: two teeth of different length
    for (r, a, long) in ((27.6, 214, 10), (25, 214, 5)):
        p = orbit(centre, r, [a, a + long * 1.4], lean)
        s.bar(p, 1.6, M_[3], n=4, w2=.4)
    # the axle: brass pins from the temples to the ring, with a bead where they meet it
    for sd, a in ((1, 6), (-1, 174)):
        q = orbit(centre, 26, [a], lean)[0]
        s.bar([(sd * 11, 182, 0), (sd * 17, 187, q[2] * .55), q], 1.7, B[2], n=4)
        ball(s, q, 3.4, [B[3], B[3], B[2], B[1]], n=5)
    # the world still riding the ring, low on the left; a small one high on the right
    ball(s, orbit(centre, 27, [-32], lean)[0], 5.5, [B[3], B[3], B[1], B[0]], n=7)
    ball(s, orbit(centre, 28.5, [128], lean)[0], 3.2, [B[3], B[2], B[2], B[1]], n=5)
    return s


# ---------------------------------------------------------------- body
def mantle():
    """A short pointed cape of the collar: night above, a broad silver chevron, a dark line under it. One sheet, rigid on the chest."""
    s = Skin(); s.part('mantle', 8)
    #        front mid   front      corner       shoulder     back corner  back         back mid
    neck = [(0, 158, -12), (5, 162, -10), (9, 165, -4), (10, 166, 2), (8, 166, 8), (4, 166, 11), (0, 166, 12)]
    mid = [(0, 152, -20), (9, 156, -18), (18, 161, -11), (22, 164, 1), (17, 162, 11), (8, 157, 15), (0, 152, 15)]
    low = [(0, 141, -21), (11, 150, -20), (21, 157, -13), (27, 161, 1), (21, 157, 14), (11, 146, 16), (0, 134, 17)]
    rim = [(0, 137, -21), (12, 147, -20), (22, 154, -14), (29, 158, 1), (23, 154, 15), (12, 141, 16), (0, 126, 17)]
    half = [tuple((a + b) / 2 for a, b in zip(p, q)) for p, q in zip(mid, low)]
    half = [(x, u, b * 1.09) for x, u, b in half]
    A, B, H, C, D = (s.cut(q) for q in (neck, mid, half, low, rim))
    s.between(A, B, [NIGHT[4], NIGHT[3], NIGHT[4], NIGHT[5], NIGHT[4], NIGHT[4]])
    s.between(B, H, [MOON[3], MOON[2], MOON[2], MOON[3], MOON[2], MOON[3]])
    s.between(H, C, [MOON[3], MOON[2], MOON[2], MOON[3], MOON[2], MOON[3]])
    s.between(C, D, [NIGHT[0], NIGHT[1], NIGHT[1], NIGHT[1], NIGHT[1], NIGHT[1]])
    return s


def crescent():
    """A sickle of silver standing off the left shoulder, horns up and out: the sharp one of the two shoulders."""
    s = Skin(); s.part('crescent', 25)
    outer = [(20, 153), (30, 148), (40, 151), (47, 160), (49, 171), (46, 182), (39, 190)]
    inner = [(21, 162), (28, 160), (35, 161), (39, 166), (42, 173), (42, 181), (39, 190)]
    mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(outer, inner)]
    O = [s.v(x, u, 0) for x, u in outer]; I = [s.v(x, u, 0) for x, u in inner]
    F = [s.v(x, u, -5 if k < 4 else -3) for k, (x, u) in enumerate(mid[:-1])] + [O[-1]]
    K = [s.v(x, u, 5 if k < 4 else 3) for k, (x, u) in enumerate(mid[:-1])] + [O[-1]]
    for k in range(6):
        for A, B, c in ((O, F, BRIGHT), (F, I, MOON[3]), (I, K, NIGHT[4]), (K, O, MOON[4])):
            s.quad(A[k], A[k + 1], B[k + 1], B[k], c)
    s.cap([O[0], F[0], I[0], K[0]], NIGHT[2])
    return s


def planet_shoulder():
    """The other shoulder: a banded world inside its own brass ring."""
    s = Skin(); s.part('world', 21)
    ball(s, (-30, 159, 0), 10.5, [BRIGHT, NIGHT[5], MOON[2], NIGHT[2]], n=8)
    A, B = [], []
    for k in range(10):
        a = math.tau * k / 10; x, b = math.cos(a), math.sin(a)
        A.append(s.v(-30 + 17 * x, 158 - 7 * x + 6 * b, 16 * b, new=True)); B.append(s.v(-30 + 11.5 * x, 158 - 4.8 * x + 4 * b, 10.8 * b, new=True))
    for k in range(10):
        j = (k + 1) % 10
        s.quad(A[k], B[k], B[j], A[j], BRASS[3] if k % 2 else BRASS[2])
        s.quad(A[j], B[j], B[k], A[k], BRASS[2])
    return s


def clear_of(d, tag, gap=1.5):
    """Push the points of a part out until none lies under the donor's own surface (seen from the body's upright axis)."""
    ids = np.unique(d.F[np.char.startswith(d.tag.astype(str), tag)]); n = 0
    for i in ids:
        p = d.P[i]; v = np.array([p[0], 0, p[2] + 2.]); r = np.linalg.norm(v)
        if r < 1 or p[1] > (156 if d.sex == 'm' else 153): continue          # the neck edge stays: pushed out it swallows the chin
        v /= r; s = d.surface([(0, p[1], -2)], v)[0]
        if not np.isnan(s) and r < s + gap: d.P[i] = np.array([0, p[1], -2]) + v * (s + gap); n += 1
    d.log.append(f'{tag}: {n} points pushed clear')


def lie_on(d, outline, direction, col, lift=1.2, carry=None, rigid=None, pri=3):
    """A flat painted shape laid on whatever the donor shows in that direction (+1 back, -1 front): a star, a line. Each point
    takes the label of the donor point under it, so it goes with the cloth."""
    O = np.array(outline, float)
    P = np.array([(x, u, 0) for x, u in O], float)
    if d.sex == 'f' and carry: P = to_female(P, carry)
    dv = (0, 0, direction)
    h = d.surface(P, dv)
    if np.isnan(h).any():
        d.log.append(f'a mark missed the surface at {O[np.isnan(h)].round().tolist()}'); return
    V, F, L, _ = d.base
    ids = []
    for p, q in zip(P, h):
        p = p.copy(); p[2] = direction * (q + lift)
        l = rigid if rigid is not None else int(L[np.argmin(((V - p) ** 2).sum(1))])
        ids.append(d._vert(np.rint(p), l))
    for t in _clip(O):
        a, b, c = (np.rint(d.P[ids[i]]) for i in t)
        n = np.cross(c - a, b - a)
        if n[2] * direction < 0: t = (t[0], t[2], t[1])
        d._faces([tuple(ids[i] for i in t)], col, pri, 'mark')


def star(d, x, u, r, direction, col, carry, lift=1.6, rigid=None, pri=3):
    """A four-pointed star: two thin diamonds crossed."""
    lie_on(d, [(x, u + r), (x + r * .34, u), (x, u - r), (x - r * .34, u)], direction, col, lift, carry, rigid, pri)
    lie_on(d, [(x - r * .8, u), (x, u + r * .3), (x + r * .8, u), (x, u - r * .3)], direction, col, lift + .4, carry, rigid, pri)


def body(sex):
    d = Donor(26384, sex); up = 0 if sex == 'm' else -3
    emblem = d.near(colour_is=lambda h, s, l: h == 48)
    trim = d.near(colour_is=lambda h, s, l: s == 0 and l >= 45)
    d.ramp(lambda h, s, l: True, NIGHT[1:6], ~(emblem | trim))
    d.ramp(lambda h, s, l: True, MOON[1:4], trim)
    d.paint(emblem, NIGHT[1])
    # Torva's knot on the chest is gone: the whole breast is one dark field under the collar
    d.paint(d.near(label=(8, 4), front=True, up=(124, 156 + up), x=(0, 11)), NIGHT[2])
    d.paint(d.near(label=(8, 4), front=False, up=(118, 150 + up), x=(0, 14)), NIGHT[3])
    # lines that run to one point under the collar: two silver straps from the flanks to the instrument, and the belt
    chest = lambda: d.near(label=(8, 4), front=True, up=(116, 140 + up), x=(0, 15))
    for sd in (1, -1):
        n = np.array([-sd * 11, 13, 0.]); n /= np.linalg.norm(n)
        d.band((0, 135 + up, 0), n, 2.5, MOON[2], chest() & (d.cen[:, 0] * sd >= -1))
    d.band((0, 117 + up, 0), (0, 1, 0), 3, BRASS[2], d.near(label=(8, 4), up=(112, 126)))
    # bracers: silver cuffs, the bow arm's one longer
    arm = lambda sd: d.near(x=(22, 60), up=(100, 134), where=lambda c: c[:, 0] * sd > 0)
    for sd, lo, wide in ((1, 117 + up, 9), (-1, 118 + up, 5)):
        d.band((0, lo, 0), (0, 1, 0), wide, MOON[2], arm(sd))
        d.band((0, lo + wide, 0), (0, 1, 0), 2, BRASS[2], arm(sd))
    # the shoulders: Torva's lames shaved down under our own two
    g = d.verts(label=(21, 25), where=lambda P: (np.abs(P[:, 0]) > (29 if sex == 'm' else 24)) & (P[:, 1] > 140))
    d.shave(g, (24, 148, 0) if sex == 'm' else (19, 144, 0), (13, 14, 10))
    lift_back(d, d.near(front=False, up=(108, 168)), 8)
    d.add(mantle(), 'own', priority=10, tag='mantle'); clear_of(d, 'mantle', 2.6)
    d.add(crescent(), 'own', priority=10)
    d.add(planet_shoulder(), 'own', priority=10)
    # the instrument on the breast, where all the lines meet: brass collar, silver ring, the same glass as the lens
    a = Skin(); a.part('astrolabe', 8)
    band_ring(a, 0, 135, -19, -22, 6.5, 5.5, [BRASS[2], BRASS[3], BRASS[3], BRASS[2], BRASS[1], BRASS[0]])
    band_ring(a, 0, 135, -22, -23, 5.5, 3.2, [MOON[3], MOON[4], MOON[4], MOON[3], MOON[2], MOON[2]])
    disc(a, 0, 135, -23, 3.2, [STAR, STAR, GLINT, STAR, STAR, STAR])
    d.add(a, 'own', priority=10)
    d.remember()
    # the back of the collar carries the first stars of the chart
    k = 0 if sex == 'm' else -2
    star(d, 0, 143 + k, 6.5, 1, GLINT, None, rigid=8, pri=11)
    star(d, -9, 153 + k, 4, 1, MOON[4], None, rigid=8, pri=11)
    star(d, 10, 150 + k, 4, 1, MOON[4], None, rigid=8, pri=11)
    return d


# ---------------------------------------------------------------- legs
def paint_shape(d, outline, col, mask):
    """Cut a flat shape [(x, up)] into the donor's own cloth and paint it: it then moves, bends and sorts exactly as the cloth does.
    mask: the cloth it may be cut into. (slice() renumbers the faces, so the cloth is remembered in their tags.)"""
    O = np.array(outline, float); old = d.tag.copy(); d.tag[mask] = 'cloth'
    lo, hi = O.min(0) - 8, O.max(0) + 8
    for a, b in zip(O, np.roll(O, -1, 0)):
        e = b - a; c = d.cen
        near = (d.tag == 'cloth') & (c[:, 0] > lo[0]) & (c[:, 0] < hi[0]) & (c[:, 1] > lo[1]) & (c[:, 1] < hi[1])
        d.slice((a[0], a[1], 0), (-e[1], e[0], 0), near)
    c = d.cen; inside = np.zeros(len(d.F), bool); j = len(O) - 1
    for i in range(len(O)):
        (xi, ui), (xj, uj) = O[i], O[j]
        inside ^= ((ui > c[:, 1]) != (uj > c[:, 1])) & (c[:, 0] < (xj - xi) * (c[:, 1] - ui) / (uj - ui + 1e-9) + xi); j = i
    d.paint((d.tag == 'cloth') & inside, col); d.tag[d.tag == 'cloth'] = 'donor'


def hem_edges(d, cloth, below=70):
    """The real hem of a lined cloth: the edges an outer face (priority 2) shares with its lining (priority 0)."""
    w = d._weld(); at = {int(k): i for i, k in enumerate(w)}; E = defaultdict(set)
    for f, pri in zip(w[d.F[cloth]].tolist(), d.pri[cloth].tolist()):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if f[a] != f[b]: E[frozenset((f[a], f[b]))].add(min(pri, 1))
    out = []
    for e, p in E.items():
        a, b = (d.P[at[int(v)]].copy() for v in e)
        if p == {0, 1} and max(a[1], b[1]) < below: out.append((a, b))
    return out


def hem(d, mask, segs, width, col):
    """A strip `width` wide along those edges, cut into the cloth."""
    old = d.tag.copy(); d.tag[mask] = 'cloth'
    segs = [(a[:2], b[:2]) for a, b in segs]
    for p, q in segs:
        e = q - p
        if np.linalg.norm(e) < 4: continue
        n = np.array([-e[1], e[0]]) / np.linalg.norm(e); n = n if n[1] > 0 else -n
        m, c = (p + q) / 2, d.cen
        near = (d.tag == 'cloth') & (np.linalg.norm(c[:, :2] - m, axis=1) < np.linalg.norm(e) / 2 + 5)
        o = p + n * width
        d.slice((o[0], o[1], 0), (n[0], n[1], 0), near)
    c = d.cen[:, :2]; best = np.full(len(d.F), 1e9)
    for p, q in segs:
        e = q - p; t = np.clip((c - p) @ e / max(1e-9, e @ e), 0, 1); best = np.minimum(best, np.linalg.norm(c - p - t[:, None] * e, axis=1))
    d.paint((d.tag == 'cloth') & (best < width), col); d.tag[d.tag == 'cloth'] = 'donor'


def tidy(d, first):
    """Take back the cuts that paint does not need: a point made by slicing (index >= first) is folded into a neighbour when no
    colour border moves, no face turns over and the surface stays where it was (within three quarters of a unit)."""
    kind = lambda n: (int(d.C[n]), int(d.pri[n]))
    for _ in range(12):
        at = defaultdict(set)
        for n, f in enumerate(d.F.tolist()):
            for v in f: at[v].add(n)
        place = defaultdict(int)
        for v in at: place[tuple(np.rint(d.P[v]).astype(int).tolist())] += 1
        done, drop, touched = 0, set(), set()
        for v in [q for q in at if q >= first]:
            faces = at[v]
            if place[tuple(np.rint(d.P[v]).astype(int).tolist())] > 1 or faces & touched: continue
            near = {u for n in faces for u in d.F[n].tolist() if u != v}
            rim = [w for w in near if len({kind(n) for n in faces if w in d.F[n]}) > 1]
            for u in sorted(near, key=lambda u: np.sum((d.P[u] - d.P[v]) ** 2)):
                gone = [n for n in faces if u in d.F[n]]; keep = [n for n in faces if u not in d.F[n]]
                if len(gone) != 2 or not keep or d.L[u] != d.L[v]: continue
                if len({kind(n) for n in faces}) > 1:          # on a colour border: only along a straight stretch of it
                    if len({kind(n) for n in faces}) != 2 or len(rim) != 2 or u not in rim: continue
                    a, b = (d.P[w] - d.P[v] for w in rim)
                    if a @ b > -.98 * np.linalg.norm(a) * np.linalg.norm(b): continue
                ok = True
                for n in keep:
                    a = np.rint(d.P[d.F[n]]); b = a.copy(); b[d.F[n].tolist().index(v)] = np.rint(d.P[u])
                    p = np.cross(a[1] - a[0], a[2] - a[0]); q = np.cross(b[1] - b[0], b[2] - b[0]); lp, lq = np.linalg.norm(p), np.linalg.norm(q)
                    if lq < 1 or (lp > 0 and p @ q < .97 * lp * lq) or abs((np.rint(d.P[v]) - b[0]) @ q) / lq > .75: ok = False; break
                if not ok: continue
                for n in keep: d.F[n, d.F[n].tolist().index(v)] = u
                drop |= set(gone); touched |= faces | at[u]; done += 1
                break
        if not done: break
        k = np.ones(len(d.F), bool); k[list(drop)] = False; d._keep(k)


def legs(sex):
    d = Donor(27232, sex)
    # the sheathed blade on the left hip is Masori's own: gone (it is a piece by itself, so no hole)
    w = d._weld(); part = _shells(int(w.max()) + 1, w[d.F])[w[d.F][:, 0]]
    lone = [k for k in np.unique(part) if (part == k).sum() < 80]
    d.delete(np.isin(part, lone))
    gold = d.near(colour_is=lambda h, s, l: h in (5, 6) and s >= 4)
    bright = d.near(colour_is=lambda h, s, l: (h, s) == (6, 7))
    cloth = d.near(colour_is=lambda h, s, l: (h, s) == (0, 0))
    leather = d.near(colour_is=lambda h, s, l: (h, s) in ((26, 1), (3, 2), (16, 1), (0, 4), (5, 1)))
    hose = ~(gold | cloth | leather)
    shin = gold & (d.cen[:, 1] < 64)
    d.ramp(lambda *c: True, NIGHT[2:5], cloth)
    d.ramp(lambda *c: True, NIGHT[1:4], hose)
    d.ramp(lambda *c: True, NIGHT[1:4], leather)
    lift_back(d, cloth & ~d.near(front=True), 9)
    d.ramp(lambda *c: True, NIGHT[2:6], shin)          # night greaves ...
    d.ramp(lambda *c: True, MOON[0:2], shin & bright & (d.cen[:, 1] > 44))  # ... silver only on the knee plate
    d.ramp(lambda *c: True, BRASS[0:3], gold & ~shin)
    # the back of the coat smoothed into one field: Masori's folds broke the star into light and black
    q = d.verts(faces=cloth, where=lambda P: (P[:, 2] > 3) & (P[:, 1] < 104))
    goal = 11 + (104 - d.P[q, 1]) * .1 - d.P[q, 0] ** 2 * .022
    d.P[q, 2] += (goal - d.P[q, 2]) * .75
    q = d.verts(faces=cloth, where=lambda P: (P[:, 2] < -3) & (P[:, 1] < 100))
    goal = -(12 + (100 - d.P[q, 1]) * .07 - d.P[q, 0] ** 2 * .02)
    d.P[q, 2] += (goal - d.P[q, 2]) * .5
    # the coat's two tails: the hem drawn down beside a notch in the middle
    down, mid = (-11, 9) if sex == 'm' else (-10, 8)
    d.move(d.verts(faces=cloth, where=lambda P: (P[:, 1] < 66) & (np.abs(P[:, 0]) >= 5) & (P[:, 2] > 3)), up=down)
    d.move(d.verts(faces=cloth, where=lambda P: (P[:, 1] < 66) & (np.abs(P[:, 0]) < 3) & (P[:, 2] > 3)), up=mid)
    d.remember()
    edges, first = hem_edges(d, cloth), len(d.P)
    coat = lambda back: d.near(colour_is=lambda h, s, l: h == 42, back=(4, 30) if back else (-30, -4), up=(20, 108), x=(0, 22))
    u = 79 if sex == 'm' else 78
    # one great four-pointed star on the back of the coat, and its short rays
    for shape in ([(0, u + 22), (5.5, u + 3), (0, u - 29), (-5.5, u + 3)], [(-17, u + 2), (0, u + 8), (17, u + 2), (0, u - 4)]):
        paint_shape(d, shape, hsl(40, 1, 126), coat(True))
    paint_shape(d, [(0, u + 9), (4.5, u + 2), (0, u - 7), (-4.5, u + 2)], GLINT, coat(True))
    # silver along the hem of the coat, behind and before
    for back, col in ((True, MOON[3]), (False, MOON[2])):
        side = [(a, b) for a, b in edges if ((a[2] + b[2]) / 2 > 0) == back]
        hem(d, coat(back), side, 3.6, col)
    # in front only the hem and one star on the drape: thin lines broke into slivers on its twist
    for shape in ([(-9, u + 14), (-6, u + 3), (-9, u - 12), (-12, u + 3)], [(-17, u + 2), (-9, u + 5), (-1, u + 2), (-9, u - 1)]):
        paint_shape(d, shape, BRIGHT, coat(False))
    n = len(d.F); tidy(d, first); d.log.append(f'tidied {n} -> {len(d.F)} faces')
    return d


if __name__ == '__main__':
    for sex in 'mf':
        h = Donor(26382, sex).clear(); h.add(helm(), 'own', priority=6)
        if sex == 'f':
            q = h.verts(label=1)
            h.scale(q, (0, 178, -5), (.94, .93, .87)).move(q, back=.4)
            # the general carry leaves the brow and chin tight on her: the face comes forward
            h.move(h.verts(label=1, where=lambda P: (P[:, 1] > 171) & (P[:, 1] < 190) & (P[:, 2] < -9)), back=-.9)
            h.move(h.verts(label=1, where=lambda P: (P[:, 1] <= 171) & (P[:, 2] < -9)), back=.9)          # and the jaw stays set back under it
        for n, d in (('head', h), ('body', body(sex)), ('legs', legs(sex))):
            d.save(f'{n}-{sex}.bin')
            if sex == 'm': d.save_inventory(f'{n}-i.bin')
