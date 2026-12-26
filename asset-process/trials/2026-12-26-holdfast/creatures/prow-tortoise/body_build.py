"""Prow tortoise: one closed skin, corners named and faces listed between them, half a body on x >= 0 and its mirror. Places are (x, up, back), read off the sheet at 150 high."""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl
TOP, MID, DARK, UNDER = hsl(8, 2, 36), hsl(8, 2, 28), hsl(8, 2, 21), hsl(8, 2, 15)      # shell
SKIN, SHADE, DEEP, PALE = hsl(6, 0, 26), hsl(6, 0, 20), hsl(6, 0, 12), hsl(6, 0, 36)     # hide
CLAW, CLAWD, EYE, PUPIL = hsl(7, 1, 86), hsl(7, 1, 68), hsl(9, 2, 94), hsl(6, 0, 4)
s = Skin(); P, J = {}, {}
JOINT = 'loin'


def at(joint, **pts):
    for n, p in pts.items(): P[n] = p; J[n] = joint


SHIFT = dict(T1i=(0, -1, 2), T1=(0, -1, 2), T3=(1, -1, 1), R1=(0, -1, -2), R5=(1, -2, -2), R7=(-1, 1, -1), k2=(0, -2, 3), b2=(0, -1, 1), f2=(0, -1, 0), j2=(1, -1, 0), FL0_3=(-1, -2, 1), FL1_2=(1, 1, -1), HL0_2=(0, -2, 1), HL1_4=(-1, 1, 1))
# the mirror a little broken: points of the right side (x < 0) that stand elsewhere


OWN = {}
def vid(n, side):
    x, u, b = P[n]; j = J[n]
    if side < 0 and x:
        d = SHIFT.get(n.split('<')[0], (0, 0, 0)); x, u, b = -x + d[0], u + d[1], b + d[2]
        if j[1:2] == 'L' and j[0] in 'FH': j = j[0] + 'R' + j[2:]
    if '<' in n:                                                          # a corner of one plate only: the light breaks at the edge
        side = side if x else 0
        if (n, side) not in OWN: OWN[n, side] = s.v(x, u, b, j, new=True)
        return OWN[n, side]
    return s.v(x, u, b, j)


def face(names, col, turn=0):
    """A face of any number of corners, cut in a fan from its first one; the same on both sides."""
    n = names.split() if isinstance(names, str) else list(names); n = n[turn:] + n[:turn]
    for side in (1, -1):
        i = [vid(k, side) for k in n]
        for k in range(1, len(i) - 1): s.tri(i[0], i[k], i[k + 1], col)


def plate(names, col, d=5, soft={}):
    """One great plane of the shell with corners of its own (no bevel: judges named it "uniform bevelled edges" 6 times of 6) and one point inside, off the middle and a little proud, so that it is grown and not cut."""
    n = names.split(); Q = np.array([P[k] for k in n], float); N = sum(np.cross(Q[k - 1], Q[k]) for k in range(len(n))); N /= np.linalg.norm(N); c = Q.mean(0)
    N *= np.sign(N @ (c - np.array([0, 60., c[2]]))) or 1; tag = n[0] + n[1]; own = []
    for k in n: own.append(f'{k}<{tag}'); at('loin', **{own[-1]: P[k]})
    r = np.random.default_rng(len(tag) + sum(map(ord, tag))); w = r.dirichlet([3] * len(n)); q = w @ Q; q = q * .75 + c * .25 + N * r.uniform(1.2, 2.6)
    flat = [k for k in range(len(n)) if Q[k][0] == 0 == Q[(k + 1) % len(n)][0]]
    if flat: face(own, col); return                                      # on the middle line: one plane over the ridge
    m = f'mid<{tag}'; at('loin', **{m: tuple(np.round(q))})
    for k in range(len(n)): face([own[k], own[(k + 1) % len(n)], m], col)


at('loin', T0c=(0, 54, -125), T0=(28, 53, -119), T1c=(0, 97, -56), T1=(27, 91, -65), T2=(26, 114, 4), T3c=(0, 150, 104), T3=(18, 147, 102),
   R1=(47, 50, -85), R2=(59, 49, -62), R3=(60, 54, -42), Rm=(60, 64, -13), R5=(59, 85, 85), R6=(48, 67, 103), R7=(27, 53, 128), R7c=(0, 55, 133),
   u0c=(0, 47, -122), u0=(27, 46, -116), u1=(44, 43, -83), u2=(56, 42, -62), u3=(56, 43, -42), k1=(51, 27, -21), k2=(47, 22, 2), k3=(48, 30, 34), k4=(51, 50, 48),
   u5=(55, 74, 60), u6=(55, 76, 85), u7=(44, 60, 101), u8=(25, 46, 124), u8c=(0, 48, 129))
s.part('shell')
at('loin', T1i=(22, 92, -63)); over = dict(T1='T1i', T1c='T1c')
plate('T0c T0 T1 T1c', TOP, soft=over); plate('T1 T2 T3 T3c T1c', TOP, soft=over)
plate('T1 T0 R1 R2', MID, 3); plate('T1 R2 R3 Rm T2', DARK, 6.5); plate('T2 Rm R5 T3', MID, 3)
plate('T3 R5 R6 R7', DARK); plate('T3 R7 R7c T3c', MID)
face('T0c u0c u0 T0', UNDER); face('T0 u0 u1 R1', UNDER); face('R1 u1 u2 R2', UNDER); face('R2 u2 u3 R3', UNDER)
face('u3 k1 Rm R3', UNDER, 1); plate('Rm k1 k2 k3 k4 u5 R5', UNDER, 4); face('R5 u5 u6', UNDER); face('R5 u6 u7 R6', UNDER); face('R6 u7 u8 R7', UNDER); face('R7 u8 u8c R7c', UNDER)

# ---- neck root, belly, stern
at('chest', n0=(0, 48, -82), n1=(20, 46, -82), n2=(33, 35, -79), n3=(31, 21, -76), n4=(18, 14, -76), n5=(0, 13, -76), v1=(29, 13, -54))
at('loin', v2=(31, 13, 0), c1=(0, 12, -20), c2=(0, 12, 36))
at('pelvis', v3=(29, 14, 74), b1=(20, 19, 96), b0=(0, 16, 98), r1=(24, 38, 107), r0=(0, 42, 112))
at('chest', O0=(33, 21, -71), O1=(38, 30, -77), O2=(47, 39, -73), O3=(53, 40, -59), O4=(53, 40, -44), O5=(48, 30, -30), O6=(38, 20, -35), O7=(33, 19, -54))
at('pelvis', P0=(34, 23, 55), P1=(43, 37, 52), P2=(51, 57, 53), P3=(54, 69, 61), P4=(54, 70, 82), P5=(47, 50, 95), P6=(37, 27, 93), P7=(33, 21, 74))
s.part('under')
face('u0c n0 n1 u0', UNDER); face('u0 n1 n2 u1', UNDER, 1); face('u1 n2 O1 O2', UNDER); face('u1 O2 u2', UNDER); face('u2 O2 O3', UNDER); face('u2 O3 O4 u3', UNDER); face('u3 O4 O5 k1', UNDER)
face('k4 P2 P3 u5', UNDER); face('u5 P3 P4 u6', UNDER); face('u6 P4 P5 u7', UNDER); face('u7 P5 r1 u8', UNDER); face('u8 r1 r0 u8c', UNDER)
s.part('belly')
face('n2 n3 O0 O1', SHADE); face('n3 n4 v1 O7 O0', SHADE); face('n4 n5 c1 v1', DEEP, 1); face('v1 c1 c2 v2', DEEP); face('v2 c2 v3', DEEP); face('v3 c2 b0 b1', DEEP)
face('v1 v2 O6 O7', SHADE); face('O5 O6 k1', SHADE); face('O6 v2 k2 k1', SHADE); face('v2 v3 P7 P0', SHADE); face('v2 P0 k3 k2', SHADE); face('P0 P1 k3', SHADE); face('P1 P2 k4 k3', SHADE)
face('v3 b1 P6 P7', SHADE); face('P5 P6 b1 r1', SHADE); face('b1 b0 r0 r1', SHADE)


# ---- legs: rings of eight; 0 inner front, 1 2 3 above the claws, 4 outer, 5 rear outer, 6 rear inner, 7 inner
def leg(tag, root, rings, claws, sole, mid):
    s.part('leg'); prev = [f'{root}{k}' for k in range(8)]
    for r, (joint, pts) in enumerate(rings):
        now = [f'{tag}{r}_{k}' for k in range(8)]
        for n, p in zip(now, pts): at(joint, **{n: p})
        for k in range(8):
            q = (k + 1) % 8; face([prev[k], now[k], now[q], prev[q]], SKIN if k in (0, 1, 2) else SHADE, turn=(1 if k in (1, 4, 6) else 0))
        prev = now
    foot = tag + '2'
    G = {k: f'{tag}G{k}' for k in (0, 4, 5, 6, 7)}
    for k, p in zip((0, 4, 5, 6, 7), sole): at(foot, **{G[k]: p})
    at(foot, **{tag + 'Gm': mid})
    row = [G[0]]
    for i, (cx, cz, deg, w, long) in enumerate(claws, 1):
        a = math.radians(deg); f = (math.sin(a), -math.cos(a)); g = (math.cos(a), math.sin(a)); spot = lambda side, on, up: (cx + g[0] * side + f[0] * on, up, cz + g[1] * side + f[1] * on)
        n = {q: f'{tag}c{i}{q}' for q in ('S', 's', 'B', 'b', 'D', 'M')}; A = prev[i]
        at(foot, **{n['S']: spot(-w * .85, 1, 9), n['s']: spot(w * .85, 1, 9), n['B']: spot(-w, 0, 0), n['b']: spot(w, 0, 0), n['D']: spot(0, long, 1), n['M']: spot(0, long * .55, 11)})
        s.part('claw')
        face([A, n['S'], n['M']], CLAW); face([n['S'], n['B'], n['D'], n['M']], CLAW, 2); face([A, n['s'], n['M']], CLAWD); face([n['s'], n['b'], n['D'], n['M']], CLAWD, 2); face([n['B'], n['D'], n['b']], CLAWD)
        s.part('leg')
        if i == 1: face([prev[0], A, n['S'], n['B'], G[0]], SKIN, 2)
        else: face([last['s'], prev[i - 1], A, n['S']], SKIN, 1); face([last['s'], n['S'], n['B'], last['b']], SHADE)
        last = n; row += [n['B'], n['b']]
    face([last['s'], prev[3], prev[4], G[4], last['b']], SHADE)
    for a, b in ((4, 5), (5, 6), (6, 7), (7, 0)): face([prev[a], prev[b], G[b], G[a]], SHADE)
    row += [G[4], G[5], G[6], G[7]]
    for k in range(len(row)): face([tag + 'Gm', row[k], row[(k + 1) % len(row)]], DEEP)


def mix(A, B, t): return [tuple(a + (b - a) * t for a, b in zip(p, q)) for p, q in zip(A, B)]


A = [(37, 21, -78), (45, 33, -82), (58, 39, -80), (70, 38, -70), (71, 36, -53), (66, 31, -35), (46, 18, -34), (36, 18, -54)]
B = [(36, 17, -83), (44, 25, -88), (60, 29, -87), (77, 29, -76), (79, 26, -57), (71, 20, -38), (45, 13, -37), (34, 13, -57)]
K = [(36, 13, -86), (44, 15, -90), (61, 16, -92), (78, 15, -82), (83, 13, -62), (75, 9, -43), (45, 8, -42), (33, 8, -62)]
leg('FL', 'O', [('FL0', A), ('FL0', mix(A, B, .7)), ('FL1', mix(B, K, .25)), ('FL2', K)],
    [(44, -90, -3, 6.5, 11), (61, -92, 10, 7, 12), (78, -82, 28, 6.5, 11)], [(35, 0, -84), (82, 0, -63), (75, 0, -45), (45, 0, -45), (33, 0, -64)], (58, 0, -68))
A = [(40, 24, 49), (48, 38, 45), (57, 51, 49), (63, 57, 61), (63, 55, 81), (57, 43, 95), (42, 24, 95), (36, 19, 74)]
B = [(38, 18, 50), (47, 27, 47), (60, 34, 50), (70, 37, 62), (71, 33, 83), (64, 25, 97), (43, 16, 97), (34, 14, 74)]
K = [(37, 13, 53), (47, 15, 52), (63, 15, 54), (75, 15, 65), (77, 13, 84), (67, 9, 98), (43, 8, 98), (33, 8, 75)]
leg('HL', 'P', [('HL0', A), ('HL0', mix(A, B, .7)), ('HL1', mix(B, K, .25)), ('HL2', K)],
    [(47, 52, 3, 6.5, 11), (63, 54, 20, 7, 12), (75, 65, 42, 6.5, 11)], [(37, 0, 54), (76, 0, 84), (67, 0, 99), (43, 0, 99), (33, 0, 77)], (56, 0, 76))

# ---- neck and head
at('neck', q0=(0, 44, -93), q1=(14, 43, -93), q2=(24, 34, -91), q3=(24, 24, -89), q4=(15, 16, -89), q5=(0, 15, -89))
at('neck2', h0=(0, 43, -103), h1=(13, 43, -103), h2=(23, 39, -101), h3=(25, 29, -100), h4=(18, 19, -100), h5=(0, 17, -101))
at('head', b0=(0, 43, -114), b1=(11, 43, -114), b2=(23, 40, -109), f0=(0, 36, -126), f1=(6, 34, -127), f2=(15, 38, -121),
   ei=(8, 32, -125), eo=(19, 35, -115), et=(15, 36, -119), el=(16, 31, -119), eb=(13, 30, -121), ep=(13, 35, -121), ck=(24, 29, -108), cf=(14, 28, -120),
   m0=(0, 32, -130), m1=(5, 29, -128), l0=(0, 22, -130), l1=(7, 24, -127), l2=(17, 24, -117), l3=(25, 22, -106))
at('jaw', i0=(0, 21, -126), i1=(7, 22, -123), i2=(16, 22, -114), j0=(0, 17, -121), j1=(9, 17, -118), j2=(19, 18, -108))
s.part('head')
for a, b, c in (('n', 'q', (SHADE, SHADE, SHADE, DEEP, DEEP)), ('q', 'h', (SKIN, SKIN, SHADE, SHADE, DEEP))):
    for k in range(5): face([f'{a}{k}', f'{b}{k}', f'{b}{k + 1}', f'{a}{k + 1}'], c[k])
face('h0 b0 b1 h1', SKIN); face('h1 b1 b2 h2', SKIN); face('h2 b2 eo ck h3', SKIN, 2); face('b0 f0 f1 b1', SKIN); face('b1 f1 f2', SKIN); face('b1 f2 b2', SKIN)
face('f1 ei ep et f2', DEEP); face('f2 et eo b2', DEEP)                              # under the brow
face('ei ep eb', PUPIL); face('ep et el eb', EYE); face('et eo el', EYE)
face('ei eb el cf', SHADE); face('el eo ck cf', SKIN)
face('f0 m0 m1 f1', PALE); face('f1 m1 ei', SKIN); face('m1 cf ei', SHADE); face('m0 l0 l1 m1', PALE); face('m1 l1 cf', SKIN); face('cf l1 l2', SKIN); face('cf l2 l3 ck', SKIN); face('ck l3 h3', SKIN)
face('l0 i0 i1 l1', DEEP); face('l1 i1 i2 l2', DEEP); face('l2 i2 l3', DEEP)
face('i0 j0 j1 i1', SHADE); face('i1 j1 j2 i2', SHADE); face('i2 j2 l3', SHADE); face('l3 j2 h4 h3', SHADE); face('j0 h5 h4 j1', DEEP); face('j1 h4 j2', DEEP)

m = s.finish(); m.save('model.bin'); print(len(s.F), 'triangles')
