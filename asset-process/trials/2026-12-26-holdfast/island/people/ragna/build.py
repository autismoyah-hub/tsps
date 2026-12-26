"""Ragna, who keeps the lamps: tiny, thin and old. The game's own woman's head, breast, sleeves, hands and boots, drawn thinner;
of our own: nose, brows, knot and blown strands (label 1), dress skirt and belt, crossed shawl with one corner blown out (label 8 and the upper arms), the two stones.
The wind comes from her right (-x): everything loose lies to her left (+x)."""
import math
import numpy as np
from osrskit.asset import game
from osrskit.model import Model
from osrskit.sculpt import Skin
from osrskit.colour import hsl, lighter

SKIN, HAIR, DRESS, SHAWL, BELT, STONE, GLOVE = hsl(5, 3, 68), hsl(8, 0, 98), hsl(41, 0, 38), hsl(7, 1, 62), hsl(5, 4, 32), hsl(5, 0, 43), hsl(5, 1, 24)
g = game()


def part(mid, out, paint, f=None, pri=None):
    """A part of the game: its paints exchanged, every point (n, x, up, back, label) moved by f."""
    m = g.model(mid).copy(); V = np.array(m.V, float) * [1, -1, 1]
    if f: V = np.array([f(n, x, u, z, int(m.L[n])) for n, (x, u, z) in enumerate(V)], float)
    m.d['vertices'] = [[int(round(x)), int(round(-u)), int(round(z))] for x, u, z in V]
    m.d['colors'] = [int(paint(i, int(c), V[f_].mean(0)) if callable(paint) else paint.get(int(c), c)) for i, (f_, c) in enumerate(zip(np.array(m.F), m.C))]
    m.save(out); return V, np.array(m.F)


# ---- head: 391, longer and hollow in the cheek, the hair drawn back from the forehead
MOVE = {28: (-3, 167, -11), 18: (3, 167, -11), 29: (-5, 175, -10), 4: (5, 175, -10), 30: (-7, 173, -4), 19: (7, 173, -4),
        59: (-6, 190, -10), 23: (6, 190, -10), 25: (0, 190, -12), 54: (0, 196, -6), 58: (-4, 197, 2), 53: (4, 197, 2), 65: (-9, 189, 0), 22: (9, 189, 0), 57: (0, 194, 9), 56: (-7, 187, 10), 52: (7, 187, 10)}
def head(n, x, u, z, lab):
    if n in MOVE: return MOVE[n]
    return (x, u, z)
def hp(i, c, p):
    if c == 6798: return HAIR
    if c == 4550: return lighter(SKIN, -9) if p[1] < 177 and p[2] < -7 and abs(p[0]) > 3 else SKIN
    return c
part(391, 'head.bin', hp, head)
s = Skin(); s.part('nose', 1, priority=7)
r, t, b = s.v(0, 184, -14), s.v(0, 176, -21), s.v(0, 174, -18)
for q in (1, -1):
    e, w = s.v(q * 1.6, 183, -13), s.v(q * 2.6, 175, -13)
    m = s.v(q * 1.1, 180, -17)
    s.tri(r, m, e, SKIN + 2); s.tri(e, m, w, SKIN - 3); s.tri(r, t, m, SKIN + 3); s.tri(m, t, w, SKIN - 3); s.tri(t, b, w, SKIN - 14); s.tri(b, w, s.v(0, 174, -13), SKIN - 16)
s.part('brows', 1, priority=7)
for q in (1, -1): s.quad(s.v(q * 1.5, 183, -15), s.v(q * 1.5, 185, -15), s.v(q * 7, 187, -13), s.v(q * 7, 185, -13), hsl(6, 1, 44))
s.part('mouth', 1, priority=7)
s.tri(s.v(-3, 170, -13), s.v(3, 170, -13), s.v(0, 171, -14), hsl(4, 3, 40))
s.part('knot', 1, priority=7)
A = [s.ring((0, 195, 8), 3, 3, 6), s.ring((0, 199, 9), 5, 5, 6, turn=15), s.ring((0, 203, 9), 4, 4, 6)]
s.tube(A, [lighter(HAIR, -12), HAIR]); 
s.part('strands', 1, priority=7)
for way in ([(5, 189, 8, 2.5), (17, 187, 10, 2), (27, 188, 10, 1.6), (37, 184, 9, 0)], [(6, 182, 8, 2.2), (15, 177, 10, 1.8), (24, 178, 10, 1.4), (33, 174, 9, 0)]):
    up = [(x, u + h, z) for x, u, z, h in way]; lo = [(x, u - h, z) for x, u, z, h in way[:-1]]
    for k in range(3): s.sheet([up[k], up[k + 1]] + ([lo[k + 1]] if k < 2 else []) + [lo[k]], lighter(HAIR, -2 - 3 * k), lift=.6)
s.finish(quiet=True).save('face.bin')

# ---- body, sleeves, hands, boots: thinner about their own middle
part(18914, 'body.bin', {8741: DRESS}, lambda n, x, u, z, l: (x * (.9 if u > 126 else .8), u if u > 126 else u - 5, (z * .82 if z < 0 else z * .9) * (1 if u > 126 else .8)))
def limb(k, more=None):
    def f(n, x, u, z, l):
        side = 1 if x > 0 else -1; c = 22.5 if u > 135 else 24
        x = side * (c - 1.5 + (abs(x) - c) * k)
        return more(x, u, z * k, l) if more else (x, u, z * k)
    return f
part(3848, 'arms.bin', {8741: DRESS}, lambda n, x, u, z, l: ((1 if x > 0 else -1) * (21 + (abs(x) - 22) * (.7 if u > 130 else .9)), 116 + (u - 108) if u < 111 else u, z * (.72 if u > 130 else .9)))
part(353, 'hands.bin', {4550: GLOVE, 43072: SKIN}, limb(.95, lambda x, u, z, l: (x, u + 11 if u > 104 else u, z)))
part(14848, 'boots.bin', {8887: GLOVE, 8747: lighter(GLOVE, -5), 5815: lighter(GLOVE, -8)}, lambda n, x, u, z, l: ((1 if x > 0 else -1) * (8.5 + (abs(x) - 9) * .8), u, z * .88))

# ---- the dress below the belt: blown out to her left, open in front
s = Skin(); N = 12; T = [math.radians(a) for a in (14, 46, 74, 106, 134, 166, 194, 226, 254, 286, 314, 346)]
SIDE = {101: (40, 42, 79, 79), 82: (43, 44, 167, 166), 64: (35, 34, 81, 80), 44: (37, 31, 82, 83), 24: (38, 32, 76, 77)}
def ring(up, w, front, back, lab=None, blow=0, lift=0, e=.85, dy=0):
    out = []
    for t in T:
        c, q = math.cos(t), math.sin(t); x = w * np.sign(q) * abs(q) ** e; z = (-front if c > 0 else back) * abs(c) ** e; u = up
        if blow and x > 0: k = (x / w) ** 1.6; x += blow * k; u += lift * k; z = z * (1 - .25 * k) + 3 * k
        a, b, cp, cm = SIDE[up] if lab is None else (lab,) * 4
        out.append(s.v(x, u, z, label=(cp if x > 0 else cm) if abs(math.sin(t)) < .4 else a if x > 0 else b))
    return out
s.part('skirt', 30, priority=2)
R = [ring(118, 12.3, 9, 7, 30), ring(101, 16, 13, 13), ring(82, 18, 14, 14, blow=2), ring(64, 19, 14, 15, blow=7, lift=2), ring(44, 20, 14, 16, blow=20, lift=2), ring(24, 21, 15, 17, blow=36, lift=6)]
SH = [0, 1, -5, -5, 0, 0, 0, 0, -5, -5, 1, 0]
for k in range(5):
    for i in range(N):
        j = (i + 1) % N
        if i == N - 1 and k == 4: s.tri(R[4][i], R[4][j], R[5][i], lighter(DRESS, -9)); continue                                       # the slit in front
        s.quad(R[k][i], R[k][j], R[k + 1][j], R[k + 1][i], lighter(DRESS, SH[i]), (i > 5) ^ (k > 2))
s.part('lid', 41, priority=0); s.fan([R[5][i] for i in range(N)], (6, 50, 1), lighter(DRESS, -24))
s.part('belt', 30, priority=4)
B = [ring(122, 11.5, 7.5, 5.5, 30, e=.8), ring(121, 13, 10, 7.5, 30, e=.8), ring(114, 14, 11.5, 9.5, 30, e=.8), ring(113, 12.5, 9, 7, 30, e=.8)]
for k in range(3):
    for i in range(N): j = (i + 1) % N; s.quad(B[k][i], B[k][j], B[k + 1][j], B[k + 1][i], BELT)
s.finish(quiet=True).save('dress.bin')

# ---- the two stones, each a flat slab on a strap
s = Skin()
for q in (1, -1):
    lab = 40 if q > 0 else 42; c = np.array([q * 16.5, 92, -15.5]); a = math.radians(24 * q)
    ex, ez = np.array([math.cos(a), 0, math.sin(a)]), np.array([math.sin(a), 0, -math.cos(a)])       # along the slab, out of it
    n = 8; WOB = [1, .94, 1.04, .97, 1.02, .95, 1.03, .98]
    def disc(r, o): return [s.v(*(c + ex * r * .88 * WOB[k] * math.sin((k + .5) * math.tau / n) + np.array([0, 1, 0]) * r * 1.08 * WOB[k] * math.cos((k + .5) * math.tau / n) + ez * o), label=lab) for k in range(n)]
    s.part('stone%d' % q, lab, flat=True, priority=5)
    F, E, K = disc(8.4, 2.8), disc(10.6, .6), disc(9.4, -2.4)
    s.cap(F, STONE + 6)
    for k in range(n): j = (k + 1) % n; s.quad(F[k], F[j], E[j], E[k], STONE + (4 if k in (7, 0, 1) else -7 if 2 < k < 6 else 0)); s.quad(E[k], E[j], K[j], K[k], STONE - 12)
    s.cap(K, STONE - 14)
    s.part('strap%d' % q, lab, priority=6)
    P = [(c + ex * (d - 1.5 * q) + [0, u, 0] + ez * o) for u, o, d in ((25, .5, -2), (25, .5, 2), (13, 3.4, 2), (13, 3.4, -2), (4, 3.6, 1.8), (4, 3.6, -1.8))]
    I = [s.v(*p, label=30 if k < 2 else lab) for k, p in enumerate(P)]
    s.quad(I[0], I[1], I[2], I[3], BELT); s.quad(I[3], I[2], I[4], I[5], BELT - 3)
s.finish(quiet=True).save('stones.bin')

# ---- the shawl: round the shoulders, its left half laid over the right one, one corner blown out behind her left arm
s = Skin(); s.part('shawl', 8, priority=6)
arm = lambda q: 25 if q > 0 else 21
#            neck edge            over the shoulder        lower edge       (from the middle of the back round each side to the front)
def side(q, rows): return [[s.v(q * x, u, z, label=(arm(q) if x > 22 else 8)) for x, u, z in r] for r in rows]
L = side(1, [[(0, 163, 9), (0, 153, 14), (0, 134, 14)], [(7, 165, 8), (13, 158, 11), (15, 136, 13)], [(9, 166, 1), (23, 158, 2), (30, 143, 9)], [(8, 163, -6), (22, 156, -7), (30, 141, -4)], [(4, 158, -10), (12, 151, -15), (20, 139, -14)]])
Q = side(-1, [[(0, 163, 9), (0, 153, 14), (0, 134, 14)], [(7, 165, 8), (13, 158, 11), (15, 136, 13)], [(9, 165, 1), (23, 157, 2), (30, 140, 9)], [(8, 162, -6), (22, 154, -7), (30, 137, -4)]])
for H, d in ((L, 0), (Q, 0)):
    for a in range(len(H) - 1):
        for k in range(2): s.quad(H[a][k], H[a + 1][k], H[a + 1][k + 1], H[a][k + 1], lighter(SHAWL, (3, -5)[k] if a else (0, -4)[k]), (a + k) % 2)
# the under end: from her right shoulder down to a point at her left
U = [s.v(-3, 157, -11), s.v(-10, 150, -14), s.v(-12, 136, -14), s.v(0, 144, -17), s.v(3, 133, -15), s.v(14, 127, -14), s.v(17, 138, -15), s.v(8, 146, -17)]
s.quad(Q[3][0], U[0], U[1], Q[3][1], SHAWL - 2); s.quad(U[0], U[7], U[3], U[1], SHAWL - 6)
s.quad(U[1], U[3], U[4], U[2], SHAWL - 13); s.quad(U[3], U[7], U[6], U[4], SHAWL - 13); s.tri(U[4], U[6], U[5], SHAWL - 14)
s.quad(Q[3][1], U[1], U[2], Q[3][2], SHAWL - 4)
# the upper end: one broad fold from her left shoulder down to her right elbow
O = [L[4][0], s.v(-1, 154, -14), s.v(-12, 145, -17), s.v(-29, 134, -7, label=21), s.v(-24, 133, -14, label=21), s.v(-6, 134, -18), s.v(8, 138, -18), L[4][2], L[4][1]]
s.quad(O[0], O[1], O[6], O[8], SHAWL + 7); s.tri(O[8], O[6], O[7], SHAWL - 3); s.quad(O[1], O[2], O[5], O[6], SHAWL + 5, 1); s.quad(O[2], O[3], O[4], O[5], SHAWL + 1)
s.part('corner', 8, priority=3)
W = [(18, 156, 10), (33, 149, 15), (55, 146, 13), (74, 124, 20), (57, 133, 19), (44, 124, 21), (30, 131, 18), (15, 137, 12)]
s.sheet([W[0], W[1], W[6], W[7]], SHAWL - 2, lift=1); s.sheet([W[1], W[2], W[4], W[5], W[6]], SHAWL + 3, lift=1); s.sheet([W[2], W[3], W[4]], SHAWL, lift=1)
s.finish(quiet=True).save('shawl.bin')

# ---- the talking head: 114, the same nose, brows, knot and strands
SX = 4.4
UP = 14                                    # the client centres a head by its height: chin inside the box
CM = {21: (-27, 3, -37), 39: (27, 3, -37), 20: (-15, 11, -43), 53: (15, 11, -43), 24: (-12, -40, -14), 79: (12, -40, -14), 25: (-6, -40, -43), 83: (6, -40, -43), 6: (-19, -15, -35), 27: (19, -15, -35),
      123: (2, -8, -69), 124: (-2, -8, -69), 127: (-1, 1, -68), 133: (1, 1, -68), 121: (1, -5, -58), 122: (-1, -5, -58), 112: (0, 14, -59), 111: (-5, 6, -50), 113: (5, 6, -50),
      45: (0, 62, -42), 44: (0, 78, -20), 32: (25, 64, -29), 61: (-25, 64, -29), 43: (18, 84, 8), 60: (-18, 84, 8), 42: (37, 62, 4), 69: (-37, 62, 4), 59: (0, 72, 40)}
def chat(n, x, u, z, lab):
    x, u, z = CM.get(n, (x, u, z)); return x, u + UP, z
def cp(i, c, p):
    if c == 6798: return hsl(6, 1, 40) if p[2] < -44 and abs(p[0]) < 30 and p[1] < 45 else HAIR
    if c != 4550: return c
    return lighter(SKIN, -7 if -14 < p[1] < 12 and 21 < abs(p[0]) < 34 and p[2] < -20 else -7 if p[1] < -30 else 0)
part(114, 'chat_head.bin', cp, chat)
s = Skin(); s.part('knot', 15, priority=7)
A = [s.ring((0, 78, 24), 15, 15, 7), s.ring((0, 88, 28), 22, 22, 7, turn=25), s.ring((0, 101, 29), 20, 20, 7), s.ring((0, 110, 29), 10, 10, 7, turn=25)]
s.tube(A, [lighter(HAIR, -14), lighter(HAIR, -3), HAIR + 2])
s.part('strands', 15, priority=7)
for way in ([(22, 56, 34, 9), (52, 52, 40, 8), (84, 55, 40, 6), (118, 42, 36, 0)], [(26, 26, 34, 8), (50, 12, 40, 7), (80, 14, 40, 5), (108, 0, 36, 0)]):
    up = [(x, u + h, z) for x, u, z, h in way]; lo = [(x, u - h, z) for x, u, z, h in way[:-1]]
    for k in range(3): s.sheet([up[k], up[k + 1]] + ([lo[k + 1]] if k < 2 else []) + [lo[k]], lighter(HAIR, -2 - 3 * k), lift=1)
m = s.finish(quiet=True); m.d['vertices'] = [[x, y - UP, z] for x, y, z in m.d['vertices']]; m.save('chat_own.bin')
import json
fs = json.load(open('asset.json')); n = {f: len(Model.load(f).F) for f in fs['models'] + fs['head_models']}
print(n, 'body faces', sum(n[f] for f in fs['models']))
