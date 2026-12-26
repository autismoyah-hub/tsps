"""Ulla, the miller: a broad heavy woman of fifty, grown crooked in the wind. The game's own woman's head, breast, short sleeves, hands and trousers and its boots, made broad;
of our own: hair with one streak blown out, nose, brows, lips (label 1), the smock below the belt and the belt.
HIGH: the side of the high broad shoulder. -1 is her right, the side the wind comes from, as in the painting; +1 would be her left."""
import json, math
import numpy as np
from osrskit.asset import game
from osrskit.model import Model
from osrskit.sculpt import Skin
from osrskit.colour import hsl, lighter

HIGH = -1
SKIN, HAIR, BROW, SMOCK, BELT, TROUS, BOOT = hsl(4, 3, 68), hsl(3, 4, 37), hsl(3, 3, 22), hsl(7, 1, 80), hsl(3, 3, 25), hsl(5, 1, 38), hsl(4, 3, 30)
LIPS = hsl(2, 3, 52)
g = game()


def part(mid, out, paint, f=None):
    """A part of the game: its paints exchanged, every point (n, x, up, back, label) moved by f."""
    m = g.model(mid).copy(); V = np.array(m.V, float) * [1, -1, 1]
    if f: V = np.array([f(n, x, u, z, int(m.L[n])) for n, (x, u, z) in enumerate(V)], float)
    m.d['vertices'] = [[int(round(x)), int(round(-u)), int(round(z))] for x, u, z in V]
    m.d['colors'] = [int(paint(i, int(c), V[f_].mean(0)) if callable(paint) else paint.get(int(c), c)) for i, (f_, c) in enumerate(zip(np.array(m.F), m.C))]
    m.save(out); return V, np.array(m.F)


# ---- head: 391, a fuller jaw, thick hair
two = lambda d: {n: ((-1) ** k * x, u, z) for (a, b), (x, u, z) in d.items() for k, n in enumerate((a, b))}
MOVE = two({(18, 28): (5, 168, -9), (4, 29): (7, 175, -10), (19, 30): (9, 174, -4), (23, 59): (6, 188, -12), (22, 65): (11, 188, -1), (52, 56): (10, 184, 8), (53, 58): (6, 197, 1), (5, 60): (9, 181, -7)})
MOVE.update({54: (0, 197, -7), 25: (0, 189, -13), 57: (0, 193, 10)})
part(391, 'head.bin', lambda i, c, p: HAIR if c == 6798 else SKIN if c == 4550 else c, lambda n, x, u, z, l: MOVE.get(n, (x, u, z)))


def hair(s, lab, M, k=1.):
    """The hair both heads wear: parted fringe, sides to the jaw, nape, the streak blown to her left. M puts a place of the small head onto the other one."""
    v = lambda *p: s.v(*M(*p), label=lab)
    s.part('fringe', lab, priority=7)
    for q in (1, -1):
        top, cor, tem, low, mid = v(q * 1, 193, -13), v(q * 9, 191, -9), v(q * 11, 183, -8), v(q * 9.5, 180, -12), v(q * 6, 185, -14.5)
        s.tri(top, cor, mid, HAIR + 4); s.quad(cor, tem, low, mid, HAIR)
        a, b, c, d, e = v(q * 12, 187, 0), v(q * 11.5, 171, 1), v(q * 10.5, 169, -5), v(q * 13, 178, -3), v(q * 9.5, 184, 9)
        s.tri(cor, a, tem, HAIR + 2); s.quad(tem, a, b, d, HAIR - 3); s.tri(tem, d, c, HAIR - 5); s.tri(d, b, c, HAIR - 8); s.tri(tem, c, low, HAIR - 5)
        n = v(q * 8, 167, 8); s.quad(a, e, n, b, HAIR - 5); s.tri(b, n, c, HAIR - 12)
        if q > 0: E, NN = e, n
        else: s.quad(E, e, n, NN, HAIR - 7)
    s.part('streak', lab, priority=7)
    R = [[v(3, 194, -3), v(7, 190, -9), v(10, 183, -5), v(8, 185, 6), v(3, 192, 6)],
         [v(18, 192, 1), v(19, 188, -3), v(20, 182, 0), v(20, 183, 5), v(19, 189, 6)],
         [v(27, 190, 4), v(27, 187, 1), v(28, 183, 3), v(28, 184, 6), v(27, 187, 7)]]
    s.tube(R, [HAIR + 2, HAIR + 4], close=None); s.fan(R[2], M(38, 182, 7), HAIR + 6)


s = Skin(); hair(s, 1, lambda x, u, z: (x, u, z))
s.part('nose', 1, priority=7)
r, t = s.v(0, 183, -14), s.v(0, 176, -18.4)
for q in (1, -1):
    w, e = s.v(q * 2.6, 174.6, -13.5), s.v(q * 1.5, 181, -13.5)
    s.tri(r, t, e, SKIN + 2); s.tri(e, t, w, SKIN - 4); s.tri(t, w, s.v(0, 174.4, -14), SKIN - 14)
s.part('brows', 1, priority=7)
for q in (1, -1): s.quad(s.v(q * 1.6, 182.6, -14.6), s.v(q * 1.6, 184, -14.6), s.v(q * 7.4, 186, -13), s.v(q * 7.6, 184.4, -13), BROW)
s.part('lips', 1, priority=7)
m = s.v(0, 171.6, -15.4)
s.tri(s.v(-3, 171, -14), m, s.v(0, 170, -15), LIPS); s.tri(s.v(3, 171, -14), m, s.v(0, 170, -15), LIPS)
s.finish(quiet=True).save('face.bin')

# ---- breast, sleeves, hands: broad, the one shoulder higher and broader
def crook(x, u):
    """What the wind did: how far a place on her upper body is lifted and pushed out."""
    a = max(0., min(1., (u - 126) / 26)); b = max(0., min(1., (HIGH * x) / 18))
    return a * b
NECK = {34: (0, 153, -12), 17: (11, 153, -11), 33: (-11, 153, -11), 31: (0, 156, -9), 16: (12, 156, -7), 30: (-12, 156, -7), 36: (0, 142, -13), 18: (7.5, 141, -17.5), 35: (-7.5, 141, -17.5), 37: (9, 128, -8), 38: (-9, 128, -8)}
def body(n, x, u, z, l):
    x, u, z = NECK.get(n, (x, u, z))
    c = crook(x, u); low = u < 131
    return (x * (1.48 if low else 1.42 if abs(x) > 12 else 1.36) + HIGH * 3 * c, u + 9 * c, z * (1.32 if z < 0 else 1.3) * (.92 if low else 1))
part(18554, 'body.bin', lambda i, c, p: SKIN if c == 4550 and p[1] > 143 else SMOCK if p[1] > 143 or p[2] > 0 or p[1] < 131 else lighter(SMOCK, 1), body)
def arm(n, x, u, z, l):
    q = 1 if x > 0 else -1; big = q == HIGH; a = abs(x)
    if l in (21, 25):                                                              # the sleeve
        k = 1.6 if big else 1.25; hem = u < 142
        return (q * (18 + (a - 14) * k + (5 if hem else 3) * (1.3 if big else 1)), (u - 7 if hem else u + 1) + (11 if big else 0) * (.6 if hem else 1), z * k * (1.15 if hem else 1.2))
    return limb(q, a, u, z, big)
#       height: middle and half width of the game's ring, of ours; middle and half depth of the game's, of ours
RING = {140: (20.5, 4.5, 30, 6.8, .5, 4.5, .5, 6), 127: (21.5, 3.5, 31, 5.6, 1.5, 2.5, 1, 4.6), 120: (22.5, 4.5, 32, 6.6, 1.5, 3.5, 1, 5.6), 110: (23.5, 2.5, 33.5, 4.6, 2, 2, 1.5, 4), 98: (25.5, 1.5, 34.5, 3.8, 2, 1, 1.5, 3.4), 92: (27, 3.5, 36, 5.8, 1, 3, 1, 4.6), 86: (27, 3, 35.5, 4.6, 1, 2, 1, 3.4)}
def limb(q, a, u, z, big):
    c, w, C, W, d, e, D, E = RING[min(RING, key=lambda r: abs(r - u))]; g_ = 1.12 if big else 1
    return (q * (C + (2 if big else 0) + (a - c) / w * W * g_), (110 + (u - 110) * 1.12 if u < 110 else u + (3 if big and u > 130 else 0)), D + (z - d) / e * E * g_)
part(3476, 'arms.bin', {4550: SKIN, 8741: SMOCK}, arm)
def hand(n, x, u, z, l): q = 1 if x > 0 else -1; return limb(q, abs(x), u, z, q == HIGH)
part(353, 'hands.bin', {4550: SKIN, 43072: SKIN}, hand)

# ---- trousers (drawn in where the smock hides them) and boots
def leg(n, x, u, z, l):
    if u > 85: return (x * .8, u, z * .8)
    q = 1 if x > 0 else -1; return (q * (9 + (abs(x) - 8.5) * (1.22 if u > 30 else .7)), u, z * (1.3 if u > 30 else .7))
part(14423, 'legs.bin', {11146: TROUS, 25238: TROUS}, leg)
part(14848, 'boots.bin', {8887: BOOT, 8747: lighter(BOOT, -6), 5815: lighter(BOOT, -10)}, lambda n, x, u, z, l: (x + (.5 if x > 0 else -.5), u, z))

# ---- the smock below the belt, stiff, its left corner blown out; the belt
s = Skin(); N = 12; T = [math.radians(a) for a in (14, 44, 74, 106, 136, 166, 194, 224, 254, 286, 316, 346)]
SIDE = {110: (30, 30, 30, 30), 98: (40, 42, 79, 79), 78: (43, 44, 167, 166), 56: (35, 34, 81, 80)}
def ring(up, w, front, back, lab=None, blow=0, lift=0, e=.8):
    out = []
    for t in T:
        c, q = math.cos(t), math.sin(t); x = w * np.sign(q) * abs(q) ** e; z = (-front if c > 0 else back) * abs(c) ** e; u = up
        if blow and x > 0: k = (x / w) ** 1.5; x += blow * k; u += lift * k; z = z * (1 - .2 * k) + 3 * k
        a, b, cp, cm = SIDE[up] if lab is None else (lab,) * 4
        out.append(s.v(x, u, z, label=(cp if x > 0 else cm) if abs(q) < .4 else a if x > 0 else b))
    return out
s.part('skirt', 30, priority=2)
R = [ring(110, 19, 17, 14), ring(98, 25, 19, 19), ring(78, 27, 19, 20, blow=4), ring(56, 30, 20, 22, blow=15, lift=1)]
SH = [3, -1, -9, -8, 0, 0, 0, 0, -8, -9, -1, 3]
for k in range(3):
    for i in range(N):
        j = (i + 1) % N; s.quad(R[k][i], R[k][j], R[k + 1][j], R[k + 1][i], lighter(SMOCK, SH[i]), (i > 5) ^ (k == 2))
s.part('lid', 41, priority=0); s.fan(R[3], (3, 70, 1), lighter(SMOCK, -44))
s.part('belt', 30, priority=4)
B = [ring(125, 18, 14, 10, 30), ring(124, 20, 17, 12, 30), ring(110, 21, 18.5, 15, 30), ring(109, 19, 16, 13, 30)]
for k in range(3):
    for i in range(N): j = (i + 1) % N; s.quad(B[k][i], B[k][j], B[k + 1][j], B[k + 1][i], BELT)
s.finish(quiet=True).save('smock.bin')

# ---- the talking head: 114 with the same jaw and hair
UP = 6
CM = two({(39, 21): (35, 4, -39), (53, 20): (17, 13, -44), (79, 24): (22, -36, -12), (83, 25): (11, -35, -37), (43, 60): (26, 84, 8), (42, 69): (48, 60, -2), (58, 91): (42, 38, 42), (32, 61): (27, 60, -40), (27, 6): (30, -13, -31)})
CM.update({44: (0, 88, -26), 59: (0, 72, 46), 45: (0, 58, -48)})
def chat(n, x, u, z, l): x, u, z = CM.get(n, (x, u, z)); return x, u + UP, z
part(114, 'chat_head.bin', lambda i, c, p: (BROW if p[2] < -44 and abs(p[0]) < 30 and p[1] < 45 + UP else HAIR) if c == 6798 else
     (hsl(4, 3, 65) if 14 < abs(p[0]) < 36 and -16 < p[1] < 10 + UP and p[2] < -25 else SKIN) if c == 4550 else c, chat)
s = Skin(); hair(s, 15, lambda x, u, z: (min(x * 4.3, 40 + (x * 4.3 - 40) * .45), (u - 175.6) * 4.5 + UP, z * 4. if z > -12 else -48 + (z + 12) * 3))
s.finish(quiet=True).save('chat_own.bin')
fs = json.load(open('asset.json')); n = {f: len(Model.load(f).F) for f in fs['models'] + fs['head_models']}
print(n, 'body faces', sum(n[f] for f in fs['models']))
