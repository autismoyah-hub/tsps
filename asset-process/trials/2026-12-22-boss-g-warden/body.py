"""The Warden under the sand: the body, drawn by hand from sections measured on raw.glb (craft/sculpt.md, "a measured drawing":
armoured and robed). Author space (x, up, back); he faces negative back. exec'd by build.py, which sets HEAD and WEAPON."""
import math, numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from osrskit.colour import hsl as h

# ------------------------------------------------------------------ paint: iron, sand wrappings, red cloth, ember; brass for the lock
IR, IR1, IR2, IR3 = h(0,0,13), h(6,1,20), h(6,1,29), h(8,1,48)          # deep, main, plane, edge
SPK, SPK1 = h(8,2,66), h(8,2,48)
SA, SA1, SA2 = h(7,3,38), h(7,3,49), h(7,3,60)
RD, RD1, RD2, OC = h(0,6,17), h(0,6,25), h(1,6,31), h(5,6,38)
EM, FL, EY, BK = h(3,7,44), h(6,7,60), h(10,7,82), h(6,1,6)
GO, GO1, BN, BN1 = h(8,6,44), h(7,6,30), h(8,2,66), h(7,2,46)

s = Skin(); R = Rig('warden'); J = R.joint
V = lambda *a: np.array(a, float)


# ------------------------------------------------------------------ helpers
def ring(c, rx, ry, n, axis='up', turn=None): return s.ring(c, rx, ry, n, axis=axis, turn=(180 / n if turn is None else turn))


def cone(base, tip, r, col, n=4, col2=None):
    d = V(*tip) - V(*base); a = ring(tuple(base), r, r, n, axis=tuple(d))
    s.fan(a, tuple(tip), [col, col2 or col])


def torus(c, rx, rz, t, col, n=12, sag=0, tilt=0, m=4, col2=None):
    """A thick band round a vertical axis. sag: the front hangs lower by this much."""
    loop = []
    for k in range(n):
        a = math.tau * k / n; d = V(math.sin(a), 0, -math.cos(a)); p = V(c[0] + rx * math.sin(a), c[1] - sag * max(0, math.cos(a)) + tilt * d[0], c[2] - rz * math.cos(a))
        nxt = []
        for j in range(m):
            b = math.tau * j / m + math.pi / 4
            nxt.append(s.v(*(p + d * t * math.cos(b) + V(0, 1, 0) * t * math.sin(b))))
        loop.append(nxt)
    for k in range(n):
        for j in range(m): s.quad(loop[k][j], loop[k][(j + 1) % m], loop[(k + 1) % n][(j + 1) % m], loop[(k + 1) % n][j], col if col2 is None or j else col2)


def sheet(grid, thick, out_col, in_col, labels=None):
    """A thin closed cloth or plate from a grid of rows of points (x, up, back); `thick` goes toward negative back (inward, for a
    cloth behind him) when positive. out_col(r, c), in_col(r, c)."""
    A = [[s.v(*p, label=labels(r) if labels else None) for p in row] for r, row in enumerate(grid)]
    B = [[s.v(p[0], p[1], p[2] - thick, label=labels(r) if labels else None) for p in row] for r, row in enumerate(grid)]
    nr, nc = len(grid), len(grid[0])
    for r in range(nr - 1):
        for c in range(nc - 1):
            s.quad(A[r][c], A[r][c + 1], A[r + 1][c + 1], A[r + 1][c], out_col(r, c), (r + c) % 2)
            s.quad(B[r][c], B[r + 1][c], B[r + 1][c + 1], B[r][c + 1], in_col(r, c), (r + c + 1) % 2)
    edge = [(0, c) for c in range(nc)] + [(r, nc - 1) for r in range(1, nr)] + [(nr - 1, c) for c in range(nc - 2, -1, -1)] + [(r, 0) for r in range(nr - 2, 0, -1)]
    for (r0, c0), (r1, c1) in zip(edge, edge[1:] + edge[:1]):
        s.quad(A[r0][c0], B[r0][c0], B[r1][c1], A[r1][c1], in_col(min(r0, nr - 2), min(c0, nc - 2)))


def link(c, along, side, col, col2, w, l, t_):
    c, d, up = V(*c), V(*along), V(*side); d /= np.linalg.norm(d); up -= d * (up @ d); up /= np.linalg.norm(up)
    P = [c + d * l * .82 + up * w * .72, c + d * l * .82 - up * w * .72, c - d * l * .82 - up * w * .72, c - d * l * .82 + up * w * .72]      # a squared link, not a diamond
    Q = [ring(tuple(p), t_, t_, 3, axis=tuple(P[(k + 1) % 4] - P[k - 1])) for k, p in enumerate(P)]
    for k in range(4): s.bridge(Q[k], Q[(k + 1) % 4], col if k % 2 else col2)


def hsec(u, pts, label=None): return s.cut([(x, u + du, z) for x, z, du in pts], label=label)


# ------------------------------------------------------------------ joints
J('pelvis', None, (0, 300, 10)); J('waist', 'pelvis', (0, 345, 5)); J('chest', 'waist', (0, 405, 0)); J('neck', 'chest', (0, 535, -50))
J('head', 'neck', (0, 560, -80)); J('jaw', 'head', (0, 612, -62)); J('flameA', 'head', (-28, 612, -50)); J('flameB', 'head', (28, 612, -50)); J('lock', 'head', (0, 548, -168))
ARM = {1: [(146, 492, -10), (226, 396, 38), (254, 320, -60)], -1: [(-146, 492, -10), (-226, 396, 38), (-254, 320, -60)]}
LEG = {1: [(66, 300, 12), (100, 170, -55), (112, 52, -36)], -1: [(-66, 300, 12), (-102, 170, -22), (-114, 52, 40)]}          # left foot leads
for q, n in ((1, 'L'), (-1, 'R')):
    a, l = ARM[q], LEG[q]
    J('pad' + n, 'chest', (q*136, 510, -10)); J('arm' + n, 'chest', a[0]); J('fore' + n, 'arm' + n, a[1]); J('hand' + n, 'fore' + n, a[2])
    J('th' + n, 'pelvis', l[0]); J('sh' + n, 'th' + n, l[1]); J('ft' + n, 'sh' + n, l[2]); J('tas' + n, 'pelvis', (q*80, 332, -40))
J('flap1', 'pelvis', (0, 330, -68)); J('flap2', 'flap1', (0, 225, -78))
J('cape1', 'chest', (0, 522, 58)); J('cape2', 'cape1', (0, 432, 82)); J('cape3', 'cape2', (0, 232, 100))

# ------------------------------------------------------------------ torso: one skin, pelvis to neck; front ridge sharp (plate keel)
def T(w, zf, zb, keel=8): return [(0, zf - keel, -6), (w * .58, zf + 6, 0), (w, zf + (zb - zf) * .36, 2), (w * .96, zf + (zb - zf) * .72, 2), (w * .56, zb - 4, 0), (0, zb, 0)]
rows = [('pelvis', 286, T(78, -44, 60, 2)), ('pelvis', 322, T(92, -56, 62, 4)), ('waist', 348, T(80, -54, 52, 6)), ('waist', 384, T(92, -66, 52, 8)),
        ('chest', 414, T(116, -90, 56, 10)), ('chest', 462, T(142, -106, 56, 14)), ('chest', 508, T(136, -92, 60, 8)), ('chest', 536, T(92, -78, 52, 4)), ('neck', 552, T(48, -76, 24, 2))]
s.part('torso', 'pelvis'); cuts = [hsec(u, p, label=lab) for lab, u, p in rows]
cols = [[IR, IR, IR, IR, IR], [IR1, IR, IR, IR, IR], [IR, IR, IR, IR, IR], [IR1, IR, IR, IR, IR], [IR2, IR1, IR, IR, IR1], [IR2, IR1, IR1, IR, IR1], [IR1, IR1, IR, IR1, IR1], [SA, SA, SA, SA, SA]]
for (a, b), c in zip(zip(cuts, cuts[1:]), cols): s.between(a, b, c)
s.cap(cuts[0], IR); s.cap(cuts[-1], SA)

# belt and buckle
s.part('belt', 'pelvis'); torus((0, 330, 4), 94, 64, 10, IR2, 10, m=3)
s.cube((0, 326, -68), (20, 18, 9), (IR3, IR3, IR2)); s.cube((0, 326, -79), (9, 9, 4), (GO, GO1, GO1))

# chest tabards: two torn red strips hanging from under the scarf
for q in (1, -1):
    s.part('strip', 'chest')
    g = [[(q*34, 528, -100), (q*68, 530, -100), (q*96, 524, -84)], [(q*40, 486, -124), (q*70, 488, -122), (q*104, 480, -102)],
         [(q*42, 446, -122), (q*68, 430, -118), (q*98, 450, -100)], [(q*48, 420, -118), (q*66, 392 if q > 0 else 408, -114), (q*82, 432, -110)]]
    sheet(g, 7, lambda r, c: (RD1, RD)[c % 2], lambda r, c: RD)

# scarf: thick sand wrap round the neck, sagging at the front
s.part('scarf', 'chest'); torus((0, 536, -40), 96, 72, 20, SA1, 12, sag=18, col2=SA2, m=3)

# chains: across the chest, and one loop under the belt
def chain_run(path, n, col, col2, w, l, t, lab, part):
    P = np.array(path, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for i in range(n):
        d = L[-1] * (i + .5) / n; at = V(*(np.interp(d, L, P[:, k]) for k in range(3))); nx = V(*(np.interp(min(L[-1], d + 4), L, P[:, k]) - np.interp(max(0, d - 4), L, P[:, k]) for k in range(3))); nx /= np.linalg.norm(nx)
        side = np.cross(nx, (0, 0, 1.)); side /= np.linalg.norm(side)
        s.part(part, lab(at) if callable(lab) else lab); link(tuple(at), tuple(nx), tuple(side if i % 2 == 0 else (0, 0, 1.)), col, col2, w, l, t)
chain_run([(-136, 514, -92), (-100, 482, -122), (-52, 456, -134), (0, 447, -136), (52, 456, -134), (100, 482, -122), (136, 514, -92)], 5, IR2, IR3, 23, 40, 10, 'chest', 'chain')
chain_run([(-74, 318, -74), (-56, 270, -94), (-22, 244, -100), (22, 250, -100), (60, 282, -94), (76, 318, -74)], 4, IR2, IR3, 19, 33, 8, 'flap1', 'hipchain')

# front flap of the tabard, ochre torn hem
g1 = [[(-48, 330, -70), (-16, 330, -76), (16, 330, -76), (48, 330, -70)], [(-52, 280, -76), (-17, 278, -82), (17, 278, -82), (52, 280, -76)], [(-54, 225, -78), (-18, 222, -86), (18, 222, -86), (54, 225, -78)]]
s.part('flap', 'flap1'); sheet(g1, 7, lambda r, c: (RD1, RD, RD1)[c], lambda r, c: RD)
g2 = [[(x, u - 2, z - 1) for x, u, z in g1[-1]], [(-56, 170, -78), (-18, 168, -86), (18, 170, -86), (56, 168, -78)], [(-58, 140, -78), (-22, 96, -84), (22, 132, -84), (50, 104, -78)]]
s.part('flap', 'flap2'); sheet(g2, 7, lambda r, c: OC if r else (RD1, RD, RD1)[c], lambda r, c: RD)

# tassets: two heavy plates over the thighs
for q, n in ((1, 'L'), (-1, 'R')):
    s.part('tasset', 'tas' + n)
    g = [[(q*46, 332, -66), (q*84, 334, -62), (q*106, 332, -26)], [(q*56, 278, -82), (q*104, 282, -72), (q*134, 278, -26)], [(q*62, 236, -84), (q*102, 208, -80), (q*140, 232, -24)]]
    if q < 0: g = [row[::-1] for row in g]
    sheet(g, 10, lambda r, c: (IR1, IR2)[(c + (q < 0)) % 2], lambda r, c: IR)
    s.bar([(q*62, 236, -86), (q*102, 208, -83), (q*140, 232, -27)], 6, IR3, 4)

# ------------------------------------------------------------------ legs: sand-wrapped thighs, iron knees and greaves, heavy boots
def seg(a, b, ts, radii, labs, cols, n=8, part='leg'):
    a, b = V(*a), V(*b); d = b - a; rs = []
    for t, (rx, ry), lab in zip(ts, radii, labs):
        s.part(part, lab); rs.append(ring(tuple(a + d * t), rx, ry, n, axis=tuple(d)))
    for (x, y), c in zip(zip(rs, rs[1:]), cols): s.between(x, y, c, both=False)
    return rs

for q, n in ((1, 'L'), (-1, 'R')):
    hp, kn, an = (V(*p) for p in LEG[q]); th, sh, ft = 'th' + n, 'sh' + n, 'ft' + n
    # thigh, wrapped: bands of two sand tones
    d = kn - hp
    a = seg(hp, kn, [-.04, .2, .4, .44, .64, .68, .9], [(46, 46), (56, 54), (50, 48), (52, 50), (44, 43), (47, 46), (37, 37)], [th]*7, [SA, SA1, SA2, SA, SA1, SA], 8)
    s.cap(a[0], SA)
    d = an - kn
    s.part('leg', sh); b = [ring(tuple(kn + d * t), rx, ry, 8, axis=tuple(hp - kn) if t < .05 else tuple(-d)) for t, rx, ry in ((.06, 36, 36),)]
    s.between(a[-1], ring(tuple(kn + d * .06), 36, 36, 8, axis=tuple((kn - hp) / np.linalg.norm(kn - hp))), SA, both=False)
    g = seg(kn, an, [.04, .2, .4, .78, 1.02], [(36, 36), (47, 50), (50, 54), (37, 38), (36, 36)], [sh]*5, [IR1, IR1, IR, IR], 8, 'greave')
    s.cap(g[0], IR); s.cap(g[-1], IR)
    s.part('greave', sh); torus(tuple(kn + d * .80), 41, 42, 8, IR3, 8, m=3)
    # knee cop: a domed plate with a keel and a point, forward of the joint
    s.part('knee', sh); c = kn + V(0, -2, -28)
    r0 = ring(tuple(c + V(0, 0, 10)), 44, 46, 8, axis=(0, 0, -1)); r1 = ring(tuple(c + V(0, 0, -14)), 30, 34, 8, axis=(0, 0, -1))
    s.between(r0, r1, [IR2, IR1, IR2, IR1, IR, IR1, IR, IR1], both=False); s.fan(r1, tuple(c + V(q * 2, 4, -34)), [IR3, IR2, IR2, IR1])
    cone(tuple(c + V(q*4, 30, -8)), tuple(c + V(q*14, 66, -22)), 11, IR3, 4, IR2)
    # boot: sections from heel to toe
    s.part('boot', ft); x, z = an[0], an[2]; secs = []
    for dz, w, top in ((40, 30, 42), (16, 44, 70), (-16, 46, 58), (-52, 48, 42), (-84, 34, 24)):
        secs.append([s.v(x + px, py, z + dz) for px, py in ((0, top), (w * .72, top * .84), (w, top * .42), (w * .86, 2), (-w * .86, 2), (-w, top * .42), (-w * .72, top * .84))])
    for i, (a_, b_) in enumerate(zip(secs, secs[1:])): s.between(a_, b_, (lambda k, i=i: (IR2 if i < 2 else IR1) if k in (0, 6) else IR1 if k in (1, 5) else IR), both=False)
    s.cap(secs[0], IR); s.cap(secs[-1], IR2)
    s.bar([(x - q*2, 50, z - 52), (x + q*44, 24, z - 46)], 6, IR3, 4); s.bar([(x - q*2, 50, z - 52), (x - q*46, 24, z - 46)], 6, IR3, 4)

# ------------------------------------------------------------------ arms: wrapped upper arm, flared iron gauntlet, big fist
for q, n in ((1, 'L'), (-1, 'R')):
    sh_, el, wr = (V(*p) for p in ARM[q]); ar, fo, ha = 'arm' + n, 'fore' + n, 'hand' + n
    d = el - sh_
    a = seg(sh_, el, [-.12, .28, .52, .56, .9], [(40, 40), (45, 45), (38, 38), (41, 41), (31, 31)], [ar]*5, [SA, SA1, SA, SA1], 7, 'arm')
    s.cap(a[0], SA)
    d2 = wr - el
    s.part('arm', fo); e = ring(tuple(el + d2 * .1), 31, 31, 7, axis=tuple(d))
    s.between(a[-1], e, SA2, both=False)
    g = seg(el, wr, [.06, .34, .88, .98], [(30, 30), (41, 41), (54, 54), (34, 34)], [fo]*4, [IR, IR1, IR3], 8, 'gauntlet')
    s.cap(g[0], IR); s.cap(g[-1], IR)
    s.part('gauntlet', fo); cone(tuple(el + V(q * 6, -4, 14)), tuple(el + V(q * 30, 8, 58)), 15, IR2, 4, IR3)
    # fist: a block of knuckles; the hand hangs forward-down from the wrist
    u = V(q * .08, -.72, -.69); u /= np.linalg.norm(u)
    s.part('fist', ha)
    r = [ring(tuple(wr + u * t), rx, ry, 8, axis=tuple(u)) for t, rx, ry in ((-6, 30, 28), (20, 45, 34), (52, 46, 34), (70, 32, 22))]
    for (x_, y_), c in zip(zip(r, r[1:]), ([IR1]*8, [IR2, IR1, IR1, IR, IR1, IR, IR1, IR1], [IR3, IR2, IR2, IR1, IR2, IR1, IR2, IR2])): s.between(x_, y_, c, both=False)
    s.cap(r[-1], IR); s.cap(r[0], IR)
    s.bar([tuple(wr + u * 18 + V(-q * 36, -2, -8)), tuple(wr + u * 50 + V(-q * 44, -10, -16)), tuple(wr + u * 66 + V(-q * 26, -16, -6))], 13, [IR2, IR1], 4, 9)
    for k in (-1, 0, 1): cone(tuple(wr + u * 48 + V(k * 24, 16, -18)), tuple(wr + u * 58 + V(k * 26, 36, -36)), 8, IR3, 4)

# ------------------------------------------------------------------ pauldrons: a dome and two lames, three spikes; his left one is bigger
for q, n, k in ((1, 'L', 1.0), (-1, 'R', .84)):
    lab = 'pad' + n; ax = V(q * .5, .87, 0); c = V(q * 174, 506, -12)
    s.part('pauldron', lab)
    r = [ring(tuple(c + ax * t * k), rx * k, rz * k, 8, axis=tuple(ax)) for t, rx, rz in ((-22, 80, 66), (14, 74, 60), (42, 54, 44), (58, 24, 22))]
    for (x_, y_), col in zip(zip(r, r[1:]), ([IR1, IR1, IR, IR, IR1, IR1, IR, IR], [IR2]*8, [IR2]*8)): s.between(x_, y_, col, both=False)
    s.fan(r[-1], tuple(c + ax * 64 * k), [IR2, IR1]); s.cap(r[0], IR)
    torus(tuple(c + ax * (-20) * k), 80 * k, 66 * k, 7, IR3, 10, tilt=-q * 46 * k, m=3)
    ax2 = V(q * .78, .62, 0)
    for off, rx, rz, t0, t1 in ((V(q * 30, -34, 0), 62, 60, -10, 20), (V(q * 46, -66, 2), 52, 51, -10, 18)):
        a = ring(tuple(c + off * k + ax2 * t0), rx * k, rz * k, 8, axis=tuple(ax2)); b = ring(tuple(c + off * k + ax2 * t1), rx * .82 * k, rz * .82 * k, 8, axis=tuple(ax2))
        s.between(a, b, [IR2, IR1, IR1, IR, IR, IR1, IR1, IR2], both=False); s.cap(a, IR); s.cap(b, IR1)
    for p, t, rr in (((q*178, 556, -32), (q*216, 632, -62), 19), ((q*208, 540, -4), (q*282, 594, -6), 19), ((q*178, 556, 24), (q*214, 624, 56), 17)):
        base = c + (V(*p) - c) * k; cone(tuple(base), tuple(base + (V(*t) - V(*p)) * k), rr * k, SPK, 4, SPK1)

# ------------------------------------------------------------------ the head: a cell. An iron cage, and the prisoner burning in it
HC = V(0, 0, -82)


def cage_head(bone=False):
    s.part('cage', 'head')
    profile = ((546, 86), (578, 97), (630, 99), (676, 82), (708, 36))
    for ang in (-24, 24, -68, 68, -114, 114, 180):
        a = math.radians(ang); s.bar([(r * math.sin(a), u, HC[2] - r * math.cos(a)) for u, r in profile], 8 if abs(ang) < 90 else 9, [IR1, IR2, IR2, IR1] if abs(ang) < 90 else [IR, IR1, IR1, IR], 4)
    torus((0, 550, HC[2]), 92, 92, 14, IR2, 12, col2=IR3, m=3); torus((0, 670, HC[2]), 86, 86, 9, IR2, 12, col2=IR3, m=3)
    t = ring((0, 700, HC[2]), 40, 40, 8); u = ring((0, 722, HC[2]), 20, 20, 8); s.between(t, u, [IR2, IR1], both=False); s.fan(u, (0, 730, HC[2]), IR2); s.cap(t, IR)
    pts = [(24 * math.cos(math.tau * k / 6), 744 + 22 * math.sin(math.tau * k / 6), HC[2]) for k in range(6)]
    s.bar(pts + [pts[0]], 6, IR3, 3, ends=False)
    # the prisoner: a charred skull. Decided planes: pale brow, black sockets, ember-lit cheeks, black nose, bone teeth.
    CH, CH1, CH2, LIT = h(6,2,26), h(6,2,40), h(5,2,17), h(4,6,34)
    Z = HC[2]; UP = 16
    def pt(x, u, z): return s.v(x, u + UP, Z + z)
    s.part('skull', 'head')
    # crown and brow: a half dome ending in a ledge that juts over the eyes
    top = pt(0, 684, -2)
    rim = [pt(x, u, z) for x, u, z in ((0, 643, -66), (26, 650, -63), (50, 644, -46), (54, 640, 0), (36, 642, 40), (0, 642, 50), (-36, 642, 40), (-54, 640, 0), (-50, 644, -46), (-26, 650, -63))]
    mid = [pt(x, u, z) for x, u, z in ((0, 666, -52), (20, 668, -48), (38, 668, -34), (42, 668, 0), (28, 668, 30), (0, 668, 38), (-28, 668, 30), (-42, 668, 0), (-38, 668, -34), (-20, 668, -48))]
    for k in range(10):
        j = (k + 1) % 10; s.quad(rim[k], rim[j], mid[j], mid[k], CH1 if k in (0, 9, 1, 8) else CH); s.tri(mid[k], mid[j], top, CH)
    # under the brow: the sockets set back, the back of the skull
    sock = [pt(x, u, z) for x, u, z in ((0, 634, -48), (28, 634, -34), (44, 626, -34), (48, 616, 2), (32, 602, 34), (0, 602, 42), (-32, 602, 34), (-48, 616, 2), (-44, 626, -34), (-28, 634, -34))]
    for k in range(10):
        j = (k + 1) % 10; s.quad(sock[k], sock[j], rim[j], rim[k], BK if k in (0, 1, 8, 9) else CH2)
    cheek = [pt(x, u, z) for x, u, z in ((0, 612, -60), (26, 608, -60), (48, 608, -44))]
    cheek += [None] * 4 + [pt(-48, 608, -44), pt(-26, 608, -60)]
    nose = cheek[0]; cl, cr = cheek[1], cheek[2]; ml, mr = cheek[-1], cheek[-2]
    mouth = [pt(x, u, z) for x, u, z in ((0, 590, -56), (26, 592, -52), (40, 596, -38))] + [pt(-40, 596, -38), pt(-26, 592, -52)]
    # sockets to cheek bones (black above, lit bone below)
    s.quad(sock[0], sock[1], cl, nose, BK); s.quad(sock[1], sock[2], cr, cl, BK)
    s.quad(sock[9], sock[0], nose, ml, BK); s.quad(sock[8], sock[9], ml, mr, BK)
    s.quad(nose, cl, mouth[1], mouth[0], CH1); s.quad(cl, cr, mouth[2], mouth[1], LIT)
    s.quad(ml, nose, mouth[0], mouth[4], CH1); s.quad(mr, ml, mouth[4], mouth[3], LIT)
    s.quad(sock[2], sock[3], sock[4], cr, CH2); s.tri(cr, sock[4], mouth[2], CH2); s.quad(sock[8], mr, sock[6], sock[7], CH2); s.tri(mr, mouth[3], sock[6], CH2)
    s.quad(sock[4], sock[5], mouth[0], mouth[2], CH2); s.quad(sock[5], sock[6], mouth[3], mouth[0], CH2)
    s.part('skull', 'head'); br = [pt(-7, 646, -67), pt(7, 646, -67), pt(9, 610, -65), pt(-9, 610, -65)]; s.quad(br[0], br[1], br[2], br[3], CH1)
    # nose hole, cheek ridge
    s.tri(pt(0, 620, -68), pt(-8, 604, -67), pt(8, 604, -67), BK)
    for q in (1, -1):
        s.bar([(q * 14, 610 + UP, Z - 62), (q * 36, 606 + UP, Z - 56), (q * 52, 612 + UP, Z - 30)], 5.5, [CH1, CH1], 3, 4)
        # eyes: a small hot coal deep in each black socket, slanted
        o = lambda x, u, z: s.v(q * x, u + UP, Z + z)
        i, a_, e, d_ = o(9, 621, -61), o(24, 635, -66), o(47, 642, -52), o(30, 615, -64)
        s.tri(i, a_, d_, EY); s.tri(a_, e, d_, FL)
    s.part('teeth', 'head'); s.teeth([(-30, 594 + UP, Z - 46), (-14, 591 + UP, Z - 57), (14, 591 + UP, Z - 57), (30, 594 + UP, Z - 46)], (0, -1, -.06), [13, 9, 8, 9, 13], BN, .38, BN1)
    # the jaw: a narrow U of bone that drops open
    s.part('jaw', 'jaw')
    up = [pt(x, u, z) for x, u, z in ((0, 576, -54), (24, 577, -50), (36, 584, -32), (40, 600, 6), (-40, 600, 6), (-36, 584, -32), (-24, 577, -50))]
    lo = [pt(x, u, z) for x, u, z in ((0, 556, -50), (20, 558, -46), (30, 566, -28), (34, 586, 6), (-34, 586, 6), (-30, 566, -28), (-20, 558, -46))]
    for k in (0, 1, 2, 4, 5, 6):
        j = (k + 1) % 7; s.quad(up[k], up[j], lo[j], lo[k], CH1 if k in (0, 6) else CH)
    for k in (1, 2, 3, 4): s.tri(lo[0], lo[k], lo[k + 1], CH2)
    s.tri(lo[0], lo[5], lo[6], CH2)
    s.teeth([(-24, 577 + UP, Z - 48), (-10, 575 + UP, Z - 54), (10, 575 + UP, Z - 54), (24, 577 + UP, Z - 48)], (0, 1, -.06), [12, 8, 8, 12], BN, .38, BN1)

    # fire behind and around the skull: curved tongues, yellow at the root, orange, red at the tip
    F0, F1, F2 = h(8,7,66), h(5,7,52), h(2,7,40)
    def flame(a, b, w, sway):
        a, b = V(*a), V(*b); side = np.cross(b - a, (0, 0, 1.)); side /= np.linalg.norm(side)
        path = [a, a + (b - a) * .3 + side * sway * 2.1, a + (b - a) * .66 - side * sway * 1.1, b + side * sway * .8]
        rings = [ring(tuple(p), ww, ww * .45, 4, axis=tuple(b - a), turn=0) for p, ww in zip(path[:3], (w * .7, w * 1.05, w * .42))]
        s.tube(rings, [F0, F1], close=None); s.fan(rings[-1], tuple(path[3]), F2); s.cap(rings[0], F0)
        if w > 20:                                                 # a lick splitting off the side of the big tongues
            r0 = ring(tuple(path[1]), w * .45, w * .25, 3, axis=tuple(b - a), turn=0); s.fan(r0, tuple(path[1] + (b - a) * .34 + side * sway * 2.6), [F1, F1, F2]); s.cap(r0, F1)
    for n, specs in (('flameA', ((-36, 590, 30, -88, 704, 34, 24, -14), (-14, 640, 40, -30, 764, 52, 25, 16), (-48, 572, 2, -102, 652, 4, 17, -8))),
                     ('flameB', ((36, 590, 30, 84, 690, 32, 22, 12), (10, 648, 42, 40, 800, 62, 28, -18), (48, 572, 2, 98, 636, 6, 16, 9), (-2, 660, 30, -4, 726, 26, 16, 7)))):
        s.part('flame', n); s.glow('fire', 0)
        for x0, u0, z0, x1, u1, z1, w, sway in specs: flame((x0, u0, Z + z0), (x1, u1, Z + z1), w, sway)
    s.glow(None)
    # padlock hanging from the collar
    s.part('lock', 'lock'); s.cube((0, 516, HC[2] - 106), (19, 18, 9), (GO, GO1, GO1)); s.cube((0, 514, HC[2] - 116), (5, 8, 2), (BK, BK, BK))
    s.bar([(-12, 532, HC[2] - 106), (-12, 546, HC[2] - 104), (0, 553, HC[2] - 100), (12, 546, HC[2] - 104), (12, 532, HC[2] - 106)], 4.5, IR3, 4)


def helm_head():
    """The sculpt's own helm, scaled up: a closed pot with bars over the face."""
    s.part('cage', 'head')
    r = [ring((0, u, HC[2]), w, w, 10) for u, w in ((546, 70), (600, 80), (660, 80), (694, 56), (708, 24))]
    for x_, y_ in zip(r, r[1:]): s.between(x_, y_, IR1, both=False)
    s.cap(r[0], IR); s.fan(r[-1], (0, 716, HC[2]), IR2)
    for x in (-44, -22, 0, 22, 44): s.bar([(x, 562, HC[2] - 86), (x, 660, HC[2] - 86)], 5, IR3, 4)
    for q in (1, -1): s.tri(s.v(q*12, 626, HC[2] - 82), s.v(q*46, 640, HC[2] - 76), s.v(q*38, 618, HC[2] - 80), EY)


if HEAD == 'helm': helm_head()
else: cage_head(bone=(HEAD == 'bone'))

# ------------------------------------------------------------------ the cloak: one bent panel with a barred window worked on it
CX = [-150, -112, -82, -52, -24, 24, 52, 82, 112, 150]
CU = [524, 446, 422, 386, 358, 266, 232, 150, 84]
KEY = [24, 16, 52, 52, 19, 48, 30, 24, 24]                     # half width of the middle strip, row by row: it draws the keyhole
HEM = [-42, 4, -30, 26, -12, 14, -26, 8, -32, -10]
def cz(u): return float(np.interp(u, [84, 200, 330, 430, 524], [164, 138, 114, 94, 60]))
def cwide(u): return float(np.interp(u, [84, 300, 430, 524], [1.24, 1.1, .96, .74]))
def cloak_point(c, r):
    x, u = CX[c], CU[r]
    if c in (4, 5): x = math.copysign(KEY[r], x)
    if c in (3, 6): x = math.copysign(KEY[r] + 24, x)
    if r == len(CU) - 1: u = u - HEM[c]
    fold = 0 if 3 <= c <= 6 else (10 if c % 2 else -8) * min(1, (524 - u) / 200)
    return (x * cwide(u), u, cz(u) + fold - 66 * (abs(x) / 150) ** 2 * min(1, (540 - u) / 160))
grid = [[cloak_point(c, r) for c in range(len(CX))] for r in range(len(CU))]


def cloak_col(r, c):
    hi, lo = CU[r], CU[r + 1]
    if hi <= 446 and lo >= 266:
        if c == 4: return GO
        if c in (3, 5): return BK
    if r >= 7: return OC
    return (RD1, RD)[c % 2] if r > 0 else RD


s.part('cloak', 'cape1')
lab = lambda r: 'cape1' if CU[r] > 446 else 'cape2' if CU[r] > 232 else 'cape3'
sheet(grid, 7, cloak_col, lambda r, c: OC if r >= 7 else h(0, 5, 12), labels=lab)

def lift(u): return float(np.interp(u, [0, 52, 170, 330, 1000], [0, 52, 188, 362, 1032]))
def place(p):
    x, u, b = p; return (x, lift(u), b - max(0, u - 330) * .085)
for i, p in enumerate(s.P): s.P[i] = tuple(int(round(v)) for v in place(p))
s._at = {}
for i, p in enumerate(s.P): s._at.setdefault(p, i)
for j in R.J.values(): j['pivot'] = place(j['pivot'])
LEG = {q: [place(p) for p in l] for q, l in LEG.items()}; ARM = {q: [place(p) for p in a] for q, a in ARM.items()}
s.shadow(245, 210, -8)

# ------------------------------------------------------------------ the weapon
HAND = V(*ARM[-1][2]) + V(2, -34, -34)          # the middle of the right fist


def haft_and_chain(end_pt, links=5):
    a = V(*HAND) + V(2, 26, 24); b = V(*HAND) + V(-20, -20, -46)
    J('haft', 'handR', tuple(HAND)); s.part('haft', 'haft')
    s.bar([tuple(a), tuple(b)], 13, IR, 6); torus(tuple(a), 15, 15, 7, IR3, 6, m=3); torus(tuple(b), 15, 15, 7, IR3, 6, m=3)
    E = V(*end_pt); P = [b + (E - b) * (i + .5) / links for i in range(links)]; d = E - b; d /= np.linalg.norm(d)
    side = np.cross(d, (0, 0, 1.)); side /= np.linalg.norm(side)
    for i in range(links):
        n = f'c{i+1}'; J(n, None, tuple(P[i])); s.part('wchain', n)
        L = np.linalg.norm(E - b) / links
        link(tuple(P[i]), tuple(d), tuple(side if i % 2 == 0 else np.cross(d, side)), IR3, IR2, 21, 27, 9)


CELL_TOP = V(-322, 214, -176)


def weapon_cell():
    haft_and_chain(CELL_TOP + V(0, 16, 0))
    J('cell', None, tuple(CELL_TOP + V(0, 20, 0))); s.part('cell', 'cell')
    c = V(CELL_TOP[0], 0, CELL_TOP[2]); W = 82
    W = 76
    def slab(u0, u1, w, col):
        lo = [s.v(c[0] + x * w, u0, c[2] + z * w) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; hi = [s.v(c[0] + x * w, u1, c[2] + z * w) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        s.between(lo, hi, [col[1]] * 4, both=False); s.cap(lo, IR); s.cap(hi, col[0])
    slab(4, 30, W + 10, (IR2, IR1)); slab(174, 200, W + 10, (IR1, IR2))
    for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        s.bar([(c[0] + x * W, 26, c[2] + z * W), (c[0] + x * W, 178, c[2] + z * W)], 14, IR2, 4, ends=False)
        cone((c[0] + x * (W + 2), 192, c[2] + z * (W + 2)), (c[0] + x * (W + 30), 244, c[2] + z * (W + 30)), 14, IR3, 4, IR2)
    for k in (-.36, .36):
        for x, z in ((k, -1), (k, 1), (-1, k), (1, k)):
            s.bar([(c[0] + x * W, 26, c[2] + z * W), (c[0] + x * W, 178, c[2] + z * W)], 6, IR3, 4, ends=False)
    s.bar([(c[0] - 22, 198, c[2]), (c[0] - 20, 222, c[2]), (c[0], 236, c[2]), (c[0] + 20, 222, c[2]), (c[0] + 22, 198, c[2])], 9, IR3, 4)
    # the last prisoner: a skull as big as a player's chest, facing out
    # the last prisoner: a skeleton slumped against the back bars, skull on its chest
    BONE, BONE1, BONE2 = h(7,2,66), h(7,2,52), h(7,2,38)
    cx, cz_ = c[0], c[2]
    s.bar([(cx + 4, 30, cz_ + 24), (cx - 2, 70, cz_ + 30), (cx - 4, 90, cz_ + 18)], 9, BONE2, 4, ends=False)          # spine
    for u_, w_ in ((50, 40), (64, 44), (80, 38)):
        s.bar([(cx - w_, u_ - 6, cz_ + 6), (cx - w_ * .55, u_, cz_ - 14), (cx, u_ - 4, cz_ + 6), (cx + w_ * .55, u_, cz_ - 14), (cx + w_, u_ - 6, cz_ + 6)], 5, [BONE1] * 4, 3)
    for q in (1, -1):                                                                                                 # legs stuck out, one hand through the bars
        s.bar([(cx + q * 12, 34, cz_ + 10), (cx + q * 40, 58, cz_ - 34), (cx + q * 46, 34, cz_ - 58)], 7, [BONE1, BONE2], 4)
    s.bar([(cx - 34, 84, cz_ + 12), (cx - 58, 62, cz_ - 20), (cx - 66, 80, cz_ - 92)], 5.5, [BONE1, BONE], 4)
    hu, hz = 108, cz_ - 26
    def cut_at(half): return [s.v(cx + x, u_, z) for x, u_, z in half] + [s.v(cx - x, u_, z) for x, u_, z in reversed(half) if x]
    a = cut_at([(0, hu - 24, hz - 30), (14, hu - 24, hz - 22), (18, hu - 22, hz), (0, hu - 22, hz + 14)])
    b = cut_at([(0, hu - 6, hz - 36), (28, hu - 4, hz - 24), (34, hu - 2, hz), (0, hu - 2, hz + 30)])
    d = cut_at([(0, hu + 20, hz - 30), (24, hu + 22, hz - 20), (28, hu + 22, hz + 2), (0, hu + 22, hz + 24)])
    s.between(a, b, [BONE1, BONE2, BONE2]); s.between(b, d, [BONE, BONE1, BONE2]); s.cap(a, BONE2); s.fan(d, (cx, hu + 34, hz), BONE)
    for q in (1, -1): s.tri(s.v(cx + q*4, hu + 8, hz - 36), s.v(cx + q*24, hu + 12, hz - 28), s.v(cx + q*13, hu - 6, hz - 37), BK)
    s.tri(s.v(cx, hu - 5, hz - 39), s.v(cx - 5, hu - 14, hz - 35), s.v(cx + 5, hu - 14, hz - 35), BK)
    # light that fills the cell in the big attack's warning
    s.glow('cellfire', 250)
    for k in range(3):
        a = math.tau * k / 3 + .4
        s.blade((c[0] + 40 * math.cos(a), 30, c[2] + 40 * math.sin(a)), (c[0] + 52 * math.cos(a + .5), 168, c[2] + 34 * math.sin(a + .5)), 30, (math.cos(a), 0, math.sin(a)), EM, FL, thick=8)
    s.glow(None)


def weapon_ball():
    E = V(-318, 140, -170); haft_and_chain(E)
    J('cell', None, tuple(E)); s.part('cell', 'cell'); c = E - V(0, 66, 0)
    r = [ring((c[0], c[1] + u, c[2]), w, w, 8) for u, w in ((-56, 30), (-30, 58), (10, 64), (44, 44), (62, 16))]
    for x_, y_ in zip(r, r[1:]): s.between(x_, y_, [IR1, IR], both=False)
    s.cap(r[0], IR); s.cap(r[-1], IR2)
    for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (.6, .7, -.4), (-.6, .7, .4)):
        d = V(*d) / np.linalg.norm(d); cone(tuple(c + d * 50), tuple(c + d * 112), 17, IR3, 4, IR2)


def weapon_catcher():
    J('haft', 'handR', tuple(HAND)); s.part('haft', 'haft')
    d = V(.05, 1, -.22); d /= np.linalg.norm(d); a = HAND - d * 200; b = HAND + d * 420
    s.bar([tuple(a), tuple(b)], 14, IR, 6); torus(tuple(a), 16, 16, 8, IR3, 8)
    for q in (1, -1):
        pts = [tuple(b + V(q * x, y, 0)) for x, y in ((0, 0), (60, 26), (82, 80), (64, 138), (28, 158))]
        s.bar(pts, 14, IR2, 4, 8)
        for i in (1, 2, 3): cone(pts[i], tuple(V(*pts[i]) - V(q * 40, 4, 0)), 9, IR3, 4)


{'cell': weapon_cell, 'ball': weapon_ball, 'catcher': weapon_catcher}[WEAPON]()
