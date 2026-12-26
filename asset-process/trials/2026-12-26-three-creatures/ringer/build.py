"""The dead ringer: body, bones and all five clips.   python build.py  (KIT = the kit's folder; start.bin beside it)   -> model.bin, clips/
Places are (x, up, back); minus back is the front, plus x the creature's own left."""
import sys, os, json, math
sys.path.insert(0, os.environ['KIT'])
import numpy as np
from osrskit.model import Model
from osrskit.sculpt import Skin
from osrskit.colour import hsl
HERE = os.path.dirname(os.path.abspath(__file__))

# ---- the paints: few and dull, one loud (the eye)
GREEN, GREENL, GREEND = hsl(24, 1, 38), hsl(24, 1, 44), hsl(24, 1, 27)
BAND, BANDD = hsl(5, 3, 54), hsl(5, 3, 34)
RAG = hsl(5, 3, 60)                                                      # a shade paler than the band, or its tail is lost before it
SKIN, SKIND = hsl(5, 0, 52), hsl(5, 0, 44)
DARK = hsl(6, 1, 7)
INSIDE, HEAD, HEADL, BACK2 = hsl(10, 2, 25), hsl(5, 0, 14), hsl(5, 0, 23), hsl(5, 0, 33)          # the bell's inside; the head, its brow and lids; the back
EYE = hsl(6, 6, 62); PUPIL = DARK

s = Skin(); s.glow('body', 0); J = {}                                                       # J: name -> (parent, place)
def joint(n, parent, at): J[n] = (parent, [round(float(q), 1) for q in at])
sgn = {'l': 1, 'r': -1}
AX = 22                                                                  # the bell's axis lies here (back)
joint('hips', None, (0, 118, 40)); joint('spine', 'hips', (0, 126, 26)); joint('bell', 'spine', (0, 114, AX))      # the middle of its mouth; `rock` (below) tips it over whichever lip is down
joint('crown', 'bell', (0, 284, AX)); joint('eye', 'spine', (-1, 151, -64))

# ---------------------------------------------------------------- the bell: turned on its axis, eighteen staves, cracked in front, the lip lifted over each arm
ANG = [0, 22, 44, 67, 82, 97, 118, 139, 160]; ANG = ANG + [180] + [-a for a in reversed(ANG[1:])]; N = len(ANG)
OUT = [(119, 114), (121, 137), (111, 147), (86, 171), (66, 241)]         # radius, up: lip below, lip above, its bevel, waist, shoulder
INN = [(108, 114), (109, 134), (101, 146), (77, 172), (59, 238)]
LIFT = {82: (23, 14, 9, 0, 0), 67: (3, 3, 3, 0, 0), 97: (3, 3, 3, 0, 0)}
def spot(r, up, a, lift=0): return (r * math.sin(math.radians(a)), up + lift, AX - r * math.cos(math.radians(a)))
def ring(P, i, a, inner=False): r, u = P[i]; return spot(r + (3 if inner is False and i < 2 and abs(a) == 82 else 0), u, a, LIFT.get(abs(a), (0,) * 5)[i])
# the crack: its two edges from the lip up to the tip, (x, up)
TIP = (5, 208)
LEFT = [(-18, 114), (-18, 137), (-18, 147), (-32, 152), (-18, 166), (0, 179), (-6, 191)]
RIGHT = [(2, 114), (2, 137), (3, 147), (24, 150), (13, 165), (15, 180), (4, 193)]
def radius(P, up):
    for (r0, u0), (r1, u1) in zip(P, P[1:]):
        if up <= u1: return r0 + (r1 - r0) * (up - u0) / (u1 - u0)
    return P[-1][0]
def edge(P, line, i):
    x, up = line[i]; r = P[i][0] if i < 3 else radius(P, up); up = P[i][1] if i < 3 else up; return (x, up, AX - math.sqrt(r * r - x * x))
def strip(A, B, col):
    """skin between two lines that climb side by side, matched by height"""
    i = j = 0
    while i < len(A) - 1 or j < len(B) - 1:
        if j == len(B) - 1 or (i < len(A) - 1 and s.P[A[i + 1]][1] + s.P[B[j]][1] * 0 <= s.P[B[j + 1]][1]): s.tri(A[i], A[i + 1], B[j], col(min(s.P[A[i]][1], s.P[B[j]][1]))); i += 1
        else: s.tri(A[i], B[j + 1], B[j], col(min(s.P[A[i]][1], s.P[B[j]][1]))); j += 1
s.part('bell', 'bell', flat=True)
def shell(P, inner):
    paint = (lambda i: (BANDD, INSIDE, INSIDE, INSIDE)[i]) if inner else (lambda i: [BANDD, BAND, GREENL, GREEN][i])
    by = (lambda u: INSIDE) if inner else (lambda u: BANDD if u < 130 else BAND if u < 145 else GREENL if u < 170 else GREEN)
    G = {a: [s.v(*ring(P, i, a, inner)) for i in range(5)] for a in ANG if a}; G[0] = [None] * 4 + [s.v(*ring(P, 4, 0, inner))]
    tip = s.v(TIP[0], TIP[1], AX - radius(P, TIP[1])); E = {}
    for a, b in zip(ANG, ANG[1:] + [0]):
        if a and b: [s.quad(G[a][i], G[b][i], G[b][i + 1], G[a][i + 1], paint(i), 1 if a < 0 or a == 180 else 0) for i in range(4)]
    for side, line, q in ((-22, LEFT, -1), (22, RIGHT, 1)):
        e = [s.v(*edge(P, line, i)) for i in range(len(line))]; E[side] = e + [tip]
        for i in range(2): s.quad(G[side][i], e[i], e[i + 1], G[side][i + 1], paint(i))
        strip(G[side][2:], e[2:] + [tip, G[0][4]], by)
    return G, E
Go, Eo = shell(OUT, False); Gi, Ei = shell(INN, True)
for a, b in zip(ANG, ANG[1:] + [0]):                                     # under the lip
    if a and b: s.quad(Go[a][0], Go[b][0], Gi[b][0], Gi[a][0], BANDD)
for d in (-22, 22):
    s.quad(Go[d][0], Eo[d][0], Ei[d][0], Gi[d][0], BANDD)
    for i in range(len(Eo[d]) - 1): s.quad(Eo[d][i], Eo[d][i + 1], Ei[d][i + 1], Ei[d][i], BANDD if i < 2 else GREEND if d < 0 else DARK)   # the thickness of the broken metal
s.fan([Gi[a][4] for a in ANG], (0, 240, AX), INSIDE)
s.glow('plug', 250)                                                       # unseen until he is dead: the dark behind the crack, when nobody is in it any more
P_ = [[s.v(x, u, AX - math.sqrt(max(1, (radius(INN, u) - 4) ** 2 - x * x)), new=True) for x in (-34, -4, 26)] for u in (113, 150, 206)]
for A, B in zip(P_, P_[1:]): [s.quad(A[i], A[i + 1], B[i + 1], B[i], DARK) for i in (0, 1)]
joint('floor', None, (0, 118, AX)); s.part('floor', 'floor'); s.fan([s.v(90 * math.sin(q), 118, AX - 90 * math.cos(q), new=True) for q in np.arange(12) * math.pi / 6], (0, 119, AX), DARK)          # and the dark on the ground under it
s.part('bell', 'bell', flat=True); s.glow('body', 0)
def turned(r, up): return [s.v(*spot(r, up, a)) for a in ANG]
rows = [[Go[a][4] for a in ANG], turned(69, 239), turned(69, 246), turned(45, 273)]
for k, c in enumerate((BANDD, BANDD, BAND)): s.between(rows[k], rows[k + 1], c, turn=0, both=False)
few = ANG[::2]; dome = [s.v(*spot(27, 284, a)) for a in few]             # the cap has half as many staves
for k in range(len(few)):
    a, b, c = (rows[3][(2 * k + q) % N] for q in range(3)); p, q = dome[k], dome[(k + 1) % len(few)]
    s.tri(a, b, p, GREENL); s.tri(b, q, p, GREENL); s.tri(b, c, q, GREENL)
s.fan(dome, (0, 288, AX), GREENL)

# ---------------------------------------------------------------- the crown: two loops side by side, a rag knotted round one leg of both
s.part('crown', 'crown', flat=True)
def loop(back, high, wide, half):
    way = [(-.62, 0), (-.98, .30), (-1, .60), (-.62, .92), (0, 1.0), (.62, .92), (1, .60), (.98, .30), (.62, 0)]; R = []
    for i, (x, u) in enumerate(way):
        t = np.array(way[min(i + 1, 8)], float) - way[max(i - 1, 0)]; t *= (wide, high); t /= np.linalg.norm(t); n = np.array([-t[1], t[0]]); c = np.array([x * wide, 281 + u * high])
        R.append([s.v(c[0] + n[0] * o, c[1] + n[1] * o, back + b, new=True) for o, b in ((6, -half * .55), (6, half * .55), (0, half), (-6, half * .55), (-6, -half * .55), (0, -half))])
    for a, b in zip(R, R[1:]): s.between(a, b, lambda k: GREEN if k in (0, 5, 1) else GREEND, turn=0, both=False)
    s.cap(R[0], GREEND); s.cap(R[-1], GREEND)
loop(AX - 9, 39, 22, 8.5); loop(AX + 9, 43, 22, 8.5)
s.part('rag', 'crown')
def box(rings, col, close=True):
    for a, b in zip(rings, rings[1:]): s.between(a, b, col, turn=0, both=False)
    if close: s.cap(rings[0], col if not callable(col) else col(0)); s.cap(rings[-1], col if not callable(col) else col(0))
# the turns of the rag: two bands wound crosswise round the +x leg of both loops, and the knot they are drawn into
LEG = np.array([20.5, 307., AX])
def wound(lean, tip, fat, hi, n=10):
    """one turn: a band with a ridge, its plane leaning; closed, its inside sunk in the bronze"""
    a = np.array([-.38 + lean, .92, tip]); a /= np.linalg.norm(a); u = np.array([1., 0, 0]) - a * a[0]; u /= np.linalg.norm(u); w = np.cross(u, a); w *= np.sign(w[2]); G = []
    for t in np.arange(n) * math.tau / n:
        e = u * math.cos(t) * 8.5 + w * math.sin(t) * 19.5; o = e / np.linalg.norm(e); G.append([s.v(*(LEG + a * hi + e + o * f + a * h), new=True) for f, h in ((-1, 5.5), (fat, 1), (-1, -5.5))])
    for A, B in zip(G, G[1:] + G[:1]): s.between(A, B, lambda k: (RAG, BANDD, BANDD)[k], turn=0, both=False)
wound(.30, .16, 8, 2.5); wound(-.26, -.2, 6.5, -3)
K = [[s.v(x, 309 - (x - 27) * .25 + r * math.cos(q), 19 + r * 1.15 * math.sin(q), new=True) for q in np.arange(6) * math.tau / 6 + .3] for x, r in ((27, 7), (35, 11.5), (43, 5.5))]
s.between(K[0], K[1], RAG, turn=0, both=False); s.between(K[1], K[2], lambda k: RAG if k in (0, 5) else BANDD, turn=0, both=False); s.cap(K[0], RAG); s.cap(K[2], BANDD)
def ribbon(name, way, notch):
    """a tail of the rag: a flat strip with thickness, forked at its end. way: (place, half width, direction of its width)"""
    j = [name + '_a', name + '_b']; joint(j[0], 'crown', way[0][0]); joint(j[1], j[0], way[2][0]); R = []
    for i, (p, w, d) in enumerate(way):
        p = np.array(p, float); d = np.array(d, float); d /= np.linalg.norm(d); t = np.array(way[min(i + 1, len(way) - 1)][0], float) - way[max(i - 1, 0)][0]; n = np.cross(t, d); n *= 2.0 / np.linalg.norm(n); n *= np.sign(n[1]) or 1
        R.append([s.v(*q, label=j[i >= 2]) for q in (p + d * w + n * .5, p + n * 1.3, p - d * w + n * .5, p - d * w - n * .7, p - n * .3, p + d * w - n * .7)])
    for a, b in zip(R, R[1:]): s.between(a, b, lambda k: RAG if k < 2 else BANDD, turn=0, both=False)
    s.cap(R[0], RAG); p, w, d = way[-1]; t = np.array(p, float) - way[-2][0]; t /= np.linalg.norm(t); d = np.array(d, float) / np.linalg.norm(d); a = R[-1]
    for m, q in ((1, (a[0], a[1], a[4], a[5])), (-1, (a[1], a[2], a[3], a[4]))): s.fan(list(q), tuple(np.array(p, float) + t * notch * (1 if m > 0 else .75) + d * m * w * 1.05), RAG)
ribbon('ragl', [((28, 312, 22), 5, (-.3, .3, 1)), ((45, 313, 28), 8, (-.2, .6, .9)), ((62, 302, 34), 9, (.25, .6, .8)), ((74, 285, 39), 8.5, (.4, .5, .8))], 13)
ribbon('rags', [((29, 306, 14), 5, (.4, .2, 1)), ((41, 299, 8), 7.5, (.6, .4, .7)), ((55, 285, 0), 8.5, (.75, .35, .6)), ((65, 270, -5), 8, (.8, .25, .5))], 12)

# ---------------------------------------------------------------- what lives under it: a dark lump, and the eye in the crack
s.glow('dweller', 0); s.part('lump', 'trunk')          # seen whole when the bell flies back: head with brow, socket and mouth in front, shoulder blades and backbone behind
joint('trunk', 'spine', (0, 126, 26)); joint('rump', 'hips', (0, 118, 60)); joint('jaw', 'trunk', (0, 124, -14))
#        up   half width, depth, how far the face juts, then what single columns are pushed out by (0 front, 6 the backbone, 4 and 8 the shoulder blades)
BODY = [(104, 52, 54, 40, {}),
        (119, 86, 82, 29, {6: 6, 5: -5, 7: -5}),                          # lower lip
        (125, 89, 84, 31, {6: 9, 5: -6, 7: -6}),                          # upper lip
        (147, 82, 85, 18, {0: -9, 6: 4, 5: -7, 7: -7, 4: 3, 8: 3, 3: -2, 9: -2}),          # the socket
        (170, 66, 72, 6, {1: 4, 11: 4, 6: 10, 5: -7, 7: -7, 4: 9, 8: 9, 3: -3, 9: -3}),     # the brow
        (193, 47, 50, 0, {6: 6, 5: -4, 7: -4, 4: 2, 8: 2})]
JUT = {0: 1, 1: .9, 11: .9, 2: .5, 10: .5}; L = []
for n, (up, rx, rb, jut, push) in enumerate(BODY):
    r = []
    for q in range(12):
        a = q * math.pi / 6; o = push.get(q, 0); x, z = (rx + o) * math.sin(a), 30 - (rb + o) * math.cos(a) - jut * JUT.get(q, 0)
        r.append(s.v(x, up, z, label='jaw' if n < 2 and q in (11, 0, 1) else 'rump' if z > 50 else 'trunk'))
    L.append(r)
def flesh(c):
    """head, a ragged step, flank; the back darker above"""
    x, up, z = c; a = abs(math.degrees(math.atan2(x, 30 - z)))
    if up > 180: return HEADL
    if up < 112: return HEADL if a < 75 else BACK2
    if a < 47: return HEAD if up < 158 else HEADL
    if a < 76: return HEADL
    if a < 104: return BACK2
    return BACK2 if up > 150 or a > 164 else SKIND
MOUTH = (10, 11, 0, 1)
def skin(A, B, skip=()):
    for q in range(12):
        if q in skip: continue
        a, b, c, d = A[q], A[(q + 1) % 12], B[(q + 1) % 12], B[q]
        for f in (((a, b, c), (a, c, d)) if q < 6 else ((a, b, d), (b, c, d))): s.tri(*f, flesh(np.mean([s.P[i] for i in f], 0)))
for n in range(5): skin(L[n], L[n + 1], MOUTH if n == 1 else ())
throat = [s.v(s.P[L[1][q]][0] * .7, 122, s.P[L[1][q]][2] + 26, label='trunk', new=True) for q in (11, 0, 1)]; W0 = [L[1][q] for q in (10, 11, 0, 1, 2)]; W1 = [L[2][q] for q in (10, 11, 0, 1, 2)]
for W in (W0, W1): T_h = [W0[0], *throat, W0[-1]]; [s.tri(*f, DARK) for i in range(4) for f in ((W[i], W[i + 1], T_h[i + 1]), (W[i], T_h[i + 1], T_h[i])) if len(set(f)) == 3]
s.fan(L[0], (0, 101, 34), HEADL); s.fan(L[-1], (0, 203, 32), HEADL)
s.glow('eye', 0); s.part('eye', 'eye')
d = np.array([-.08, .30, -.95]); d /= np.linalg.norm(d); a = np.cross(d, [0, 1, 0]); a /= np.linalg.norm(a); b = np.cross(a, d); c = np.array([-1, 153, -77.])
def disc(r, f, n=8): return [s.v(*(c + d * f + a * r * math.cos(t) + b * r * math.sin(t))) for t in (np.arange(n) + .5) * math.tau / n]
E = [disc(6, -26), disc(12.5, 0), disc(9.5, 5.5), disc(4.6, 8)]
s.cap(E[0], DARK); s.between(E[0], E[1], DARK, turn=0, both=False); s.between(E[1], E[2], BANDD, turn=0, both=False); s.between(E[2], E[3], EYE, turn=0, both=False); s.fan(E[3], tuple(c + d * 8.6), PUPIL)
ARC = [math.radians(q) for q in (-8, 40, 90, 140, 188)]                    # the upper lid: a heavy fold over the eye
O_, I_, U_ = ([s.v(*(c + d * f + a * r * math.cos(q) + b * r * math.sin(q)), new=True) for q in ARC] for r, f in ((16.5, -5), (12, 9), (10, 3)))
s.between_open = [s.quad(A[i], A[i + 1], B[i + 1], B[i], col) for A, B, col in ((O_, I_, HEADL), (I_, U_, DARK), (U_, O_, DARK)) for i in range(4)]

# ---------------------------------------------------------------- the arms: start.bin's own, each point given its bone, the bones turned (and drawn out) to the stance of the picture
m0 = Model.load(os.path.join(HERE, 'start.bin')); V0 = m0.V * [1, -1, 1]
OLD = [np.array(p, float) for p in ((130, 111, -35), (163, 88, -37), (171, 43, -31))]          # shoulder, elbow, wrist as start.bin has them
NEW = [np.array(p, float) for p in ((99, 125, 12), (133, 87, 13), (114, 25, -21))]             # and as the creature stands
LIMB = [t for t in m0.F[((m0.C >> 7 & 7) == 0) & ((m0.C & 127) > 20)].tolist() if V0[t][:, 0].mean() > 110]
def frame(p, q, pole):
    y = (q - p) / np.linalg.norm(q - p); x = np.cross(y, pole); x /= np.linalg.norm(x); return np.stack([x, y, np.cross(x, y)], 1)
def section(i, t, n=6):
    """start.bin's arm cut across bone i at the share t of its length: how far its skin lies from the bone in n directions. (Its own net of faces does not bear the stance: the forearm is
    half as long again in the picture, and its triangles, few and crooked, became slivers.)"""
    A = frame(OLD[i], OLD[i + 1], np.array([0, 0, 1.])); o = OLD[i] + (OLD[i + 1] - OLD[i]) * t; P = []
    for f in LIMB:
        q = (V0[f] - o) @ A
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (q[a][1] > 0) != (q[b][1] > 0): e = q[a] + (q[b] - q[a]) * q[a][1] / (q[a][1] - q[b][1]); P.append((e[0], e[2]))
    P = np.array(P); P = P[np.hypot(*P.T) < 34]; mid = (P.max(0) + P.min(0)) / 2; ang = np.arange(n) * math.tau / n
    return [float(((P - mid) @ (math.cos(a), math.sin(a))).max()) for a in ang], ang
STATION = [(0, -.32, .85, 0), (0, .55, 1.0, 0), (1, .02, 1.08, 1), (1, .34, 1.12, 1), (1, .72, 1.12, 1), (1, .97, 1.05, 2)]     # bone, share of it, made how much thicker, whose
def arm(k, x):
    S = 1 if x > 0 else -1; lab = ['arm_' + k, 'forearm_' + k, 'hand_' + k]; f = lambda p: (p[0] * S, p[1], p[2]); R = []
    joint(lab[0], 'spine', f(NEW[0])); joint(lab[1], lab[0], f(NEW[1])); joint(lab[2], lab[1], f(NEW[2])); s.part('arm', lab[0])
    for i, t, fat, w in STATION:
        r, ang = section(i, max(.1, min(t, .9))); B = frame(NEW[i], NEW[i + 1], np.array([0, 0, 1.])); o = NEW[i] + (NEW[i + 1] - NEW[i]) * t
        if w == 1 and t < .1: B = frame(NEW[0], NEW[2], np.array([0, 0, 1.]))                 # the elbow's ring halves the bend
        if w == 2: B[:, 1] = (0, -1, 0); B[:, 0] = (B[0, 0] and np.sign(B[0, 0]), 0, 0); B[:, 2] = np.cross(B[:, 0], B[:, 1])
        R.append([s.v(*f(o + B[:, 0] * q * fat * math.cos(a) + B[:, 2] * q * fat * math.sin(a)), label=lab[w]) for q, a in zip(r, ang)])
    print('arm', [[round(q) for q in section(i, max(.1, min(t, .9)))[0]] for i, t, _, _ in STATION])
    for a, b in zip(R, R[1:]): s.between(a, b, SKIN, turn=0, both=False)
    return R[0], R[-1]

# ---------------------------------------------------------------- hands and feet: new. A sole on the ground, a row of roots, four-sided fingers with a fold at each knuckle
def paw(k, wrist, heel, digits, lab, tiplab, col, claw=False):
    """wrist: loop of vertices. heel: two places on the ground, inner and outer. digits from the inner to the outer: [(place on the ridge, half width), ...] from root to tip; up is the height of the ridge there"""
    digits = [[D[0], (tuple((np.array(D[0][0]) * .5 + np.array(D[1][0]) * .5 - (0, 1, 0)).tolist()), D[0][1] * .8), *[((p[0], p[1] + (1 if i == 0 else 0), p[2]), w * (1.08 if i == 0 else 1)) for i, (p, w) in enumerate(D[1:])]] for D in digits]   # drawn in between the knuckles
    S = sgn[k]; n = len(digits); s.part('paw', lab); f = lambda p: (p[0] * S, p[1], p[2]); roots = []; dirs = []
    for D in digits: d = np.array(D[1][0], float) - D[0][0]; d[1] = 0; dirs.append(d / np.linalg.norm(d))
    acr = [np.array([-d[2], 0, d[0]]) for d in dirs]                     # across a finger, toward the outer side
    acr = [a if a[0] * 1 + 0 > 0 else a * (1 if a @ acr[i - 1] > 0 else -1) for i, a in enumerate(acr)]
    low = []                                                             # the webs on the ground
    for i in range(n + 1):
        P = [np.array(digits[j][0][0], float) + acr[j] * digits[j][0][1] * (1 if j < i else -1) * 1.25 for j in (i - 1, i) if 0 <= j < n]; q = np.mean(P, 0)
        if len(P) == 2: q -= (dirs[i - 1] + dirs[i]) * 2.0
        low.append(s.v(*f((q[0], 1, q[2]))))
    top = []
    for i, D in enumerate(digits):
        jn = tiplab(i); p, w = np.array(D[0][0], float), D[0][1]; joint(jn, lab, f((p[0], p[1] * .6, p[2]))); r = [s.v(*f(p - acr[i] * w * .62)), s.v(*f(p + acr[i] * w * .62)), low[i + 1], low[i]]; top += r[:2]; R = [r]
        for q, w in D[1:]:
            q = np.array(q, float); g = 0 if q[1] < 9 else 1; end = q is D[-1][0]
            R.append([s.v(*f(q - acr[i] * w * .6), label=jn), s.v(*f(q + acr[i] * w * .6), label=jn), s.v(*f((q[0] + acr[i][0] * w, g, q[2] + acr[i][2] * w)), label=jn), s.v(*f((q[0] - acr[i][0] * w, g, q[2] - acr[i][2] * w)), label=jn)])
        for a, b in zip(R, R[1:]): s.between(a, b, lambda e: col if e == 0 else SKIND, turn=0, both=False)
        if claw: a = np.array(D[-1][0], float); s.fan(R[-1], f(tuple(np.array([a[0], 1, a[2]]) + dirs[i] * claw)), col)
        else: s.cap(R[-1], col)
    # back of the hand
    H = [s.v(*f(h)) for h in heel]; W = list(wrist); P = np.array([s.P[i] for i in W], float) * [S, 1, 1]; o = P.mean(0)
    ang = np.arctan2(P[:, 0] - o[0], -(P[:, 2] - o[2])); W = [W[i] for i in np.argsort(ang)]; ang = np.sort(ang)          # from behind by way of the inner side, the front, the outer side
    line = [H[0], low[0]] + [t for i in range(n) for t in ((top[2 * i], top[2 * i + 1], low[i + 1]) if i < n - 1 else top[2 * i:])] + [low[n], H[1]]
    rim = [H[0], low[0]] + top + [low[n], H[1]]
    for i in range(n - 1): s.tri(top[2 * i + 1], top[2 * i + 2], low[i + 1], SKIND)                                       # the web between two fingers
    Q = np.array([s.P[i] for i in rim], float) * [S, 1, 1]; ra = np.unwrap(np.arctan2(Q[:, 0] - o[0], -(Q[:, 2] - o[2]))); ra += math.tau * round((ang.mean() - ra.mean()) / math.tau)
    i = j = 0; tone = lambda *v: col if sum(s.P[q][1] for q in v) > 16 and not set(v) & {H[0], H[1]} else SKIND
    while i < len(W) - 1 or j < len(rim) - 1:
        if j == len(rim) - 1 or (i < len(W) - 1 and ang[i + 1] < (ra[j] + ra[j + 1]) / 2 + .0): s.tri(W[i], W[i + 1], rim[j], tone(rim[j])if 0 else col); i += 1
        else: s.tri(W[i], rim[j + 1], rim[j], SKIND if {rim[j], rim[j + 1]} & set(H) else col); j += 1
    s.quad(W[-1], W[0], H[0], H[1], SKIND)
    c = s.v(*f(tuple(np.mean([np.array(s.P[q], float) * [S, 1, 1] for q in low + H], 0) * [1, 0, 1] + [0, 1, 0]))); g = low + [H[1], H[0]]
    for a, b in zip(g, g[1:] + g[:1]): s.tri(a, b, c, SKIND)

HAND = [  # +x hand, thumb side first: root, knuckle, last joint, tip
    [((91, 13, -53), 6.0), ((71, 16, -70), 5.2), ((56, 11, -86), 4.6), ((47, 6, -101), 3.6)],
    [((98, 15, -66), 6.0), ((86, 17, -92), 5.2), ((74, 11, -115), 4.6), ((65, 6, -133), 3.6)],
    [((109, 16, -70), 6.0), ((107, 18, -98), 5.4), ((103, 12, -124), 4.8), ((100, 6, -145), 3.8)],
    [((120, 15, -67), 6.0), ((128, 17, -93), 5.2), ((134, 11, -118), 4.6), ((139, 6, -138), 3.6)],
    [((128, 13, -56), 6.0), ((143, 16, -74), 5.2), ((152, 11, -94), 4.6), ((158, 6, -112), 3.6)]]
FOOT = [
    [((34, 12, 52), 5.6), ((28, 12, 35), 5.0), ((25, 7, 20), 3.8)],
    [((43, 13, 48), 5.8), ((41, 14, 27), 5.2), ((40, 7, 10), 4.0)],
    [((53, 13, 48), 5.8), ((56, 14, 28), 5.2), ((58, 7, 13), 4.0)],
    [((61, 11, 55), 5.4), ((69, 12, 40), 4.8), ((75, 7, 27), 3.8)]]
FN = ['thumb', 'index', 'middle', 'ring', 'little']
for k, S in sgn.items():
    s.glow('armr' if S < 0 else 'body', 0)
    top, wrist = arm(k, S); s.cap(top, SKIN)
    # one side is not the other: this hand's fingers lie a little otherwise
    H = HAND if S > 0 else [[((p[0] + (2 if i else 0) * (j - 2), p[1], p[2] + (3 if j % 2 else -2) * i), w) for i, (p, w) in enumerate(D)] for j, D in enumerate(HAND)]
    paw(k, wrist, [(101, 1, -15), (121, 1, -14)], H, 'hand_' + k, lambda i: FN[i] + '_' + k, SKIN)
    # the legs: hip in the dark, knee forward, heel back
    s.glow('hid', 0); th, sh, fo = 'thigh_' + k, 'shin_' + k, 'foot_' + k; joint(th, 'hips', (40 * S, 114, 68)); joint(sh, th, (45 * S, 77, 56)); joint(fo, sh, (45 * S, 22, 83)); joint('toes_' + k, fo, (48 * S, 8, 52)); s.part('leg', th)
    def girth(c, rx, rf, rb, lab, slope=0):                              # six corners, one of them the shin
        return [s.v((c[0] + x * rx) * S, c[1] - z * slope, c[2] + z * (rf if z < 0 else rb), label=lab) for x, z in ((0, -1), (.9, -.45), (1, .4), (.35, 1), (-.45, 1), (-.95, -.1))]
    R = [girth((42, 116, 70), 19, 26, 20, th), girth((45, 90, 64), 19, 24, 20, th), girth((46, 74, 57), 17, 17, 19, sh, 5), girth((46, 58, 67), 15.5, 15, 18, sh, 3), girth((45, 36, 80), 10, 9, 10, sh), girth((45, 24, 82), 11, 11, 10, fo)]
    s.cap(R[0], DARK)
    for a, b in zip(R, R[1:]): s.between(a, b, lambda e: SKIN if e in (0, 1, 5) else SKIND, turn=0, both=False)
    n0 = dict(J); paw(k, R[-1], [(37, 1, 96), (54, 1, 95)], FOOT, fo, lambda i: 'toes_' + k, SKIN, claw=11)
    joint('toes_' + k, fo, (48 * S, 8, 52))

# ---- out
names = list(J)
# the bell hangs a little back on its bearer: tipped by two degrees about its lip, with all that is on it
T = math.radians(2); tip = lambda p: (p[0], 109 + (p[1] - 109) * math.cos(T) - (p[2] - AX) * math.sin(T), AX + (p[2] - AX) * math.cos(T) + (p[1] - 109) * math.sin(T))
ON = {'bell', 'crown', 'ragl_a', 'ragl_b', 'rags_a', 'rags_b'}
s.P = [tuple(int(round(q)) for q in tip(p)) if l in ON else p for p, l in zip(s.P, s.L)]
for n in ON: J[n] = (J[n][0], [round(q, 1) for q in tip(J[n][1])])
names = list(J); order = {n: i + 1 for i, n in enumerate(names)}
low = min(p[1] for p in (s.P[i] for f in s.F for i in f)); high = max(p[1] for p in (s.P[i] for f in s.F for i in f)); print('from', low, 'to', high)
assert low == 0
# ================================================================ bones and movement
from osrskit.rig import Rig, gait, carriage, more, key, rot
from osrskit.onto import strut
R = Rig('ringer')
for n in names: R.joint(n, J[n][0], J[n][1])
R.fade('body', [s.glows['body']]); R.fade('hid', [s.glows['hid']]); R.fade('dweller', [s.glows['dweller']]); [R.fade(q, [s.glows[q]]) for q in ('plug', 'eye', 'armr')]
R.pins(s); m = s.finish(R.numbers()); m.save(os.path.join(HERE, 'model.bin'))
print(len(m.F), 'faces', len(m.V), 'points', len(names), 'joints')

S_, T_ = math.sin, math.tau
ARM = {k: ('arm_' + k, 'forearm_' + k, 'hand_' + k) for k in 'lr'}; LEG_ = {k: ('thigh_' + k, 'shin_' + k, 'foot_' + k) for k in 'lr'}
PALM = {k: np.array((sgn[k] * 109., 0, -45)) for k in 'lr'}; BALL = {k: np.array((sgn[k] * 48., 0, 52)) for k in 'lr'}
OUTW = {k: (sgn[k] * 1., .12, .3) for k in 'lr'}
LEGS = [([*ARM[k]], tuple(PALM[k]), None, OUTW[k]) for k in 'lr'] + [([*LEG_[k]], tuple(BALL[k]), None, -1) for k in 'lr']
WRIST = {k: np.array(J['hand_' + k][1], float) for k in 'lr'}; LIPR = 119

def rock(p, pitch=0, roll=0, lift=0, fwd=0, side=0, yaw=0, r=LIPR, front=None):
    """the bell on its bearer: it tips over the lip that is down. pitch +: its front lifts, on the hind lip; roll +: leans to +x, on the +x lip"""
    if front is not None: w = max(0, min(1, -pitch / 6)); r = front * w + r * (1 - w)          # tipped forward it turns nearer its middle, so that the hind rim stays on the back
    M = rot(pitch, yaw, roll); n = math.hypot(pitch, roll); L = np.array((roll, 0, pitch)) * (r / n if n > 1e-6 else 0)
    p['bell'] = (pitch, yaw, roll); d = L - M @ L + (side, lift, -fwd); p['bell.move'] = tuple(float(q) for q in d)
    c = M @ (0, 37, -97) + d - (0, 37, -97); w = max(0, min(1, (42 - c[1]) / 20)); x, u, b = p.get('eye.move', (0, 0, 0))          # the eye on its stalk goes with the crack as long as the bell only rocks
    p['eye.move'] = (x + w * max(-9, min(9, c[0] * .8)), u + w * max(-4 if front is None else -20, min(15, c[1] * .85)) - (9 if front is None else 4) * (1 - w), b + 8 * (1 - w)); return p          # bell up: the eye sinks into its socket

def feet(p, at=None, tips=None):
    """at: {'l': (x, up, forward)} from where the sole rests"""
    for k in 'lr':
        x, u, f = (at or {}).get(k, (0, 0, 0)); R.plant(p, LEG_[k], tuple(BALL[k]), (BALL[k][0] + x, u, BALL[k][2] - f), -1, tip=(tips or {}).get(k, 0)); p['toes_' + k] = (max(0, -(tips or {}).get(k, 0)), 0, 0)          # the heel lifts, the toes stay
    return p

def hands(p, at=None, turn=None, pole=None, free=None):
    """the palms on the floor, moved by (x, up, forward), turned in the world (a fourth angle: splayed outward). free: {'l': (share, direction)}: that much of the way to an arm held out from the shoulder"""
    for k in 'lr':
        x, u, f = (at or {}).get(k, (0, 0, 0)); q = (*(turn or {}).get(k, (0, 0, 0)), 0)[:4]; M = rot(0, 0, q[3] * sgn[k]) @ rot(*q[:3]); w = PALM[k] + (x, u, -f) + M @ (WRIST[k] - PALM[k])
        if free and k in free: h, d = free[k]; d = np.array(d, float) * (sgn[k], 1, 1); w = w * (1 - h) + (R.world(p, 'arm_' + k) + d / np.linalg.norm(d) * 116) * h
        R.reach(p, ARM[k], tuple(w), (pole or {}).get(k, OUTW[k])); R.put(p, 'hand_' + k, R.world(p, 'hand_' + k), M)
    return p

def fingers(p, k, bend, thumb=None):
    """+ lifts the tips, minus curls them down"""
    for i, n in enumerate(FN): b = bend[i] if isinstance(bend, (list, tuple)) else bend; p[f'{n}_{k}'] = (thumb if n == 'thumb' and thumb is not None else b, 0, 0)
    return p

def rags(f, length, loop=False):
    """the rag is dragged by the crown: two springs, the ends later than the root"""
    P = [f(t % length if loop else min(t, length)) for t in range(length + 1)]; X = np.array([R.world(p, 'crown', (30, 309, AX)) for p in P]); out = {}
    for j, w, most, much in (('a', T_ / 17, 55, 1.5), ('b', T_ / 13, 65, 1.9)):
        for n, o in (('ragl_', 1.), ('rags_', 1.18)):
            y, v = X[0].copy(), np.zeros(3); E = np.zeros((length + 1, 3))
            for lap in range(3 if loop else 1):
                for t in range(length + 1): v = v + (w * o) ** 2 * (X[t] - y) - .42 * w * o * v; y = y + v; E[t] = y - X[t]
            out[n + j] = [tuple(most * np.tanh(np.array((0, 1, 0)) * (e[2] * much / most) + np.array((0, 0, 1)) * (-e[1] * much / most) + np.array((1, 0, 0)) * (e[0] * .6 / most))) for e in (R.frame(p, 'crown')[0].T @ e for p, e in zip(P, E))]
    def g(t):
        p = f(t); i = int(t) % length if loop else int(min(t, length)); w = 1 if loop else min(1, (length - i) / 8) if g.home else 1
        for n in out: p[n] = tuple(q * w for q in out[n][i])
        return p
    g.home = True; return g
def times(H): return [sum(H[:i]) for i in range(len(H))]
def act(name, f, H, **q): R.clip(name, sum(H), {t: f(t) for t in times(H)}, hold=list(H), ease='hold', **q)

# ---------------------------------------------------------------- idle: it breathes, peeps out from under the lip, drums with its fingers
def idle(t, L=120):
    u = t / L; br = S_(T_ * u * 2); peep = key(t, (0, 0), (42, 0), (56, 1), (78, 1), (93, 0), (L, 0)); look = key(t, (0, 0), (8, 0), (13, 1), (32, 1), (37, -.8), (52, -.8), (58, .3), (76, .3), (84, 0), (L, 0))
    p = {'hips.move': (2.5 * S_(T_ * u), -4 + 2.2 * br, 0), 'hips': (.8 * br, 0, 0), 'spine': (1.2 * br + 2 * peep, 2.5 * look, 1.2 * S_(T_ * u)), 'eye': (4 * peep, 13 * look, 0), 'eye.move': (3.5 * look, -17 * peep, 0)}
    for a in (40, 100, 107): p['eye.scale'] = (1, min(p.get('eye.scale', (1, 1, 1))[1], key(t, (a - 4, 1), (a, .15), (a + 4, 1))), 1)
    rock(p, 1.5 + 1.5 * S_(T_ * (u * 2 - .15)) + 11.5 * peep, 1.6 * S_(T_ * (u - .1)))
    feet(p); hands(p)
    drum = lambda i: 17 * sum(max(0, 1 - abs(t - (a + 4 * (4 - i))) / 5) for a in (8, 26, 90)); fingers(p, 'l', [drum(i) for i in range(5)]); fingers(p, 'r', 3 * max(0, br)); return p
R.sampled('idle', rags(idle, 120, True), 120, 4)
STAND = idle(0)

# ---------------------------------------------------------------- walk
CYC = 42; BACK = 240
base = carriage(LEGS, BACK, 'heavy', pelvis='hips', chest='spine', low=.055, duty=.58)
def trunk(u):
    p = base(u); rock(p, .5 + 3.5 * S_(T_ * 2 * (u - .10)), 7 * S_(T_ * (u - .12)), lift=1, yaw=2.5 * S_(T_ * (u - .2))); p['eye'] = (0, 6 * S_(T_ * u), 0); return p
g = gait(R, LEGS, CYC, 4.0, .58, 26, trunk, tip=24, lead={'thigh_l': 6, 'thigh_r': 6, 'arm_l': -4, 'arm_r': -4})
R.sampled('walk', g, CYC, 3); print('walk reach', round(g.reach, 3))
print(strut(R, s, 'walk', 'bear', BACK, pelvis='hips', chest='spine', limbs=[tuple(l[0]) for l in LEGS]))
W = {t: p for t, p in R.clips['walk']['keys'].items()}
def walking(t):
    t = t % CYC; a = int(t // 3) * 3; return dict(W[a])
wr = rags(walking, CYC, True)
for t in W:
    p = wr(t % CYC)
    for k in 'lr':                                                      # the fingers hang from a lifted hand, never into the floor
        c = min(24, max(0, R.world(p, 'hand_' + k)[1] - 27) * 1.3)
        while True:
            fingers(p, k, -c, -c * .5)
            if c < .5 or R.low(p, s, ['hand_' + k] + [f'{n}_{k}' for n in FN]) > 1: break
            c *= .7
    for k in 'lr': a = R.frame(p, 'foot_' + k)[0]; p['toes_' + k] = (max(0, math.degrees(math.asin(a[1, 2]))) * .85, 0, 0)
    R.clips['walk']['keys'][t] = p

# ---------------------------------------------------------------- attack: up on its feet, the bell thrown back on its hind lip; then all of it falls forward, and the bell tolls on
END, TOP, HIT = 63, 24, 34
def attack(t):
    k = lambda *q: key(t, (0, 0.), *q, (END, 0.)); v = lambda *q: key(t, (0, (0., 0, 0)), *q, (END, (0., 0, 0))); p = {}
    p['hips.move'] = v((6, (14, -24, 18)), (13, (6, -4, 28)), (TOP, (-8, 7, 36)), (28, (-4, 9, 20)), (HIT, (4, -30, -80)), (38, (5, -40, -92)), (45, (-4, -14, -62)), (52, (-6, -16, -30)), (57, (2, -5, -8)))
    p['hips'] = (k((6, -10), (13, 14), (TOP, 32), (28, 35), (HIT, -8), (38, -11), (45, 2), (52, -5), (57, 2)), k((6, -17), (13, -4), (TOP, 14), (28, 9), (HIT, -9), (45, 7), (54, -5)), k((6, 9), (13, -5), (TOP, 6), (HIT, -4), (45, 6), (54, -4)))
    p['spine'] = (k((6, -8), (13, 11), (TOP, 17), (28, 20), (HIT, -5), (38, -6), (45, 7), (52, -4), (57, 2)), k((6, -12), (TOP, 11), (HIT, -7), (45, 6), (54, -4)), k((13, 6), (TOP, -6), (HIT, 4), (45, 4)))
    p['eye'] = (k((TOP, -16), (28, -18), (HIT, 8)), 0, 0)
    p['jaw'] = (k((16, 0), (21, -22), (TOP, -36), (28, -44), (HIT - 2, -26), (HIT, 0)), 0, 0)
    rock(p, k((6, -13), (13, 12), (TOP, 32), (28, 36), (HIT - 2, 12), (HIT, -5), (HIT + 4, -18), (HIT + 11, 21), (HIT + 18, -14), (HIT + 23, 9), (HIT + 27, -3)), k((6, -10), (13, 8), (TOP, -6), (HIT, 0), (HIT + 8, 9), (HIT + 16, -11), (HIT + 22, 8), (HIT + 26, -3)), lift=k((TOP, 2), (HIT, 0), (HIT + 4, -4), (HIT + 11, 3), (HIT + 18, 0)), fwd=k((13, 4), (TOP, 20), (28, 22), (HIT, 0), (HIT + 4, -6), (HIT + 11, 0)), front=42)
    feet(p, {'l': v((13, (4, 0, 0)), (19, (8, 20, -12)), (TOP, (10, 0, -26)), (28, (10, 26, 0)), (HIT, (6, 0, 78)), (47, (6, 0, 78)), (52, (4, 18, 36)), (57, (0, 0, 0))), 'r': v((TOP, (-4, 0, 0)), (HIT, (-4, 0, 0)), (39, (-6, 14, 30)), (43, (-6, 0, 52)), (54, (-6, 0, 52)), (59, (-3, 16, 22)))},
         {'l': k((13, 0), (28, -16), (HIT, 0), (47, 0), (52, -14), (57, 0)), 'r': k((TOP, 0), (HIT, -30), (39, -20), (43, 0), (54, 0), (59, -12))})
    up = lambda a, b, c, d: key(t, (a, 0.), (b, 1.), (c, 1.), (d, 0.))
    hands(p, {'l': v((5, (4, 26, 10)), (13, (40, 120, 30)), (28, (48, 150, 66)), (HIT, (18, 0, 92)), (46, (18, 0, 92)), (52, (10, 30, 40)), (57, (0, 0, 0))),
              'r': v((9, (0, 0, 0)), (16, (-26, 96, 30)), (28, (-54, 150, 58)), (HIT, (-24, 0, 84)), (49, (-24, 0, 84)), (55, (-14, 28, 36)), (60, (0, 0, 0)))},
          {'l': v((13, (40, 0, 0, 10)), (TOP, (68, -10, 0, 34)), (28, (74, -10, 0, 22)), (HIT, (0, 0, 0, 0))), 'r': v((9, (0, 0, 0, 0)), (16, (34, 0, 0, 10)), (TOP, (64, 34, 0, 28)), (28, (72, 34, 0, 22)), (HIT, (0, 0, 0, 0)))} if 5 < t < HIT else None,
          free={'l': (up(8, 15, 28, HIT - 1), key(t, (13, (.9, .1, -.5)), (TOP, (.85, .6, .05)), (28, (.6, .85, -.15)), (HIT - 2, (.3, .5, -.9)))), 'r': (up(13, 20, 28, HIT - 1), key(t, (15, (.9, -.1, -.4)), (TOP, (.9, .35, -.1)), (28, (.7, .7, -.2)), (HIT - 2, (.3, .4, -.9))))} if t < HIT else None)
    c = k((13, -10), (TOP, 16), (28, 20), (HIT, 0), (HIT + 3, 14), (HIT + 8, 0)); fingers(p, 'l', c); fingers(p, 'r', c); return p
A = rags(attack, END)
act('attack', A, [3] * 8 + [2] * 8 + [3] * 7 + [2], priority=6)

# ---------------------------------------------------------------- block: the blow rings it
def block(t, END=48):
    k = lambda *q: key(t, (0, 0.), *q, (END, 0.)); v = lambda *q: key(t, (0, (0., 0, 0)), *q, (END, (0., 0, 0))); p = {}
    p['hips.move'] = v((5, (-10, -14, 34)), (10, (-12, -20, 38)), (20, (-6, -10, 22)), (34, (0, -5, 6))); p['hips'] = (k((5, 9), (12, -4), (22, 2)), k((5, -9), (18, 4)), k((5, -8), (14, 4)))
    p['spine'] = (k((5, 8), (12, -7), (24, 2)), k((5, -10), (18, 5)), k((5, -5), (14, 5))); p['eye.scale'] = (1, key(t, (0, 1), (3, .15), (12, .15), (17, 1)), 1)
    rock(p, k((5, 24), (12, -15), (19, 11), (26, -7), (33, 4), (40, -2)), k((5, -11), (12, 9), (19, -7), (26, 4), (33, -2)))
    feet(p, {'l': v((18, (0, 0, 0))), 'r': v((3, (0, 8, -8)), (7, (-4, 0, -30)), (26, (-4, 0, -30)), (32, (-2, 12, -14)), (38, (0, 0, 0)))}, {'l': k((6, 8), (14, 0))})
    hands(p, {'l': v((4, (8, 40, -10)), (9, (10, 0, -26)), (24, (10, 0, -26)), (30, (4, 14, -10)), (36, (0, 0, 0))), 'r': v((40, (0, 0, 0)))}, {'l': v((4, (26, 0, 0)), (9, (0, 0, 0)))})
    c = k((4, 12), (12, 0)); fingers(p, 'l', c); fingers(p, 'r', c * .8); return p
act('block', rags(block, 48), [2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4, 4], priority=5)

# ---------------------------------------------------------------- death: limb after limb gives way and the bell comes down over everything
DEND, DOWN = 152, 50; q0 = {}; rock(q0, -2); DROP = -R.low(q0, s, ['bell'])
def death(t):
    k = lambda *q: key(t, (0, 0.), *q); v = lambda *q: key(t, (0, (0., 0, 0)), *q); p = {}
    p['hips.move'] = v((7, (0, -8, 14)), (16, (-6, 0, 18)), (24, (12, -22, 10)), (33, (2, -46, 14)), (40, (-2, -78, 10)), (46, (0, DROP, 0)), (DOWN, (0, DROP, 0)))
    p['hips'] = (k((7, 6), (16, 17), (24, 8), (33, 14), (41, 5), (DOWN, 0)), k((16, -8), (24, 10), (33, -6), (DOWN, 0)), k((16, -5), (24, 13), (33, -9), (41, -4), (DOWN, 0)))
    p['spine'] = (k((7, 5), (16, 14), (24, 2), (33, 6), (41, 2), (DOWN, 0)), k((16, -6), (24, 8), (DOWN, 0)), k((16, -4), (24, 9), (33, -4), (DOWN, 0)))
    p['jaw'] = (k((7, -6), (16, -26), (26, -10), (33, -18), (44, 0)), 0, 0)
    rock(p, k((7, 14), (16, 27), (24, 6), (33, 16), (41, 16), (46, 15), (DOWN, -1), (57, 7), (65, -2), (73, -4), (81, -2), (86, 0), (91, -2)), k((7, -8), (16, 6), (24, 12), (33, -8), (41, 6), (46, 9), (DOWN, -3), (57, 4), (65, -5), (73, -9), (81, -5), (86, -7), (91, -6)))
    if t >= DOWN: x, u, b = p['bell.move']; p['bell.move'] = (x, u - R.low(p, s, ['bell']), b)          # mouth on the ground, one rim propped by the arm
    feet(p, {'l': v((36, (0, 0, 0)), (DOWN, (0, 0, -22))), 'r': v((24, (0, 0, 0)), (33, (-10, 0, -20)), (DOWN, (6, 0, -22)))})
    p['arm_l.move'] = key(t, (24, (0., 0, 0)), (DOWN, (-82., 6, 0)), (76, (-80., 6, 0)), (84, (-52., -4, -4))); p['arm_r.move'] = key(t, (36, (0., 0, 0)), (DOWN, (40., 4, 40)))
    # the left hand slides out and stays: one twitch, then its fingers curl under it and it rolls over, slack. The right one is dragged in under the rim before it shuts
    M_l = lambda x, u, f: {'l': (x, u, f), 'r': v((16, (0, 0, 0)), (28, (-10, 0, 30)), (36, (-14, 0, 44)), (40, (-8, 0, 32)), (45, (18, 0, -26)), (DOWN, (66, 0, -100)))}
    at = v((7, (4, 20, 6)), (14, (18, 70, 14)), (20, (40, 0, 4)), (26, (66, 0, 0)), (38, (58, 0, -10)), (DOWN, (34, 0, -38)), (76, (36, 0, -38)), (84, (66, 0, -42)), (101, (62, 0, -42)))
    turn = {'l': v((14, (24, 0, 0)), (20, (0, 30, 0)), (26, (0, 48, 0)), (DOWN, (0, 58, 0)), (78, (0, 58, 0)), (90, (0, 62, 122)), (97, (0, 62, 134)), (103, (0, 62, 128))), 'r': v((28, (0, 0, 0)), (37, (0, -8, 0)), (DOWN, (0, 6, 0)))}
    pole = {'l': key(t, (20, OUTW['l']), (DOWN, (-.2, .3, 1.))), 'r': key(t, (30, OUTW['r']), (44, (-.9, .5, .4)), (DOWN, (.3, .8, .5)))}
    c = k((14, 18), (20, 0), (DOWN - 1, 0), (DOWN + 3, 22), (59, 2), (67, 2), (70, 20), (75, 0), (81, -8), (92, -60), (103, -32)); fingers(p, 'l', [c * a for a in (.6, 1, .9, 1.1, .8)])
    lift = 0
    for _ in range(4):
        hands(p, M_l(at[0], at[1] + lift, at[2]), turn, pole)
        lo = R.low(p, s, ['hand_l'] + [n + '_l' for n in FN]) if t > 26 else 0
        if abs(lo) < .6 or (lo > 0 and lift == 0): break
        lift -= lo
    e = key(t, (45, 1.), (51, .55), (59, .04)); p['eye.scale'] = (1, e, 1)
    if t >= 46: p['jaw'] = (0, 0, 0)
    R.put(p, 'floor', (0, 1, AX))
    if t >= DOWN:                                                       # the rim is shut: what is inside is gone, dark is left behind the crack and on the ground; the eye goes with the crack until it is closed
        M, o = R.frame(p, 'bell'); R.put(p, 'eye', M @ np.array(J['eye'][1], float) + o, M)
        p.update({j + '.scale': (.1, .1, .1) for j in ('thigh_l', 'thigh_r', 'arm_r', 'trunk', 'rump')}); p.update({q + '.fade': 1 for q in ('hid', 'armr', 'dweller')})
        if t >= 59: p['eye.scale'] = (.05, .05, .05); p['eye.fade'] = 1
    p['plug.fade'] = -key(t, (DEND - 34, 1.), (DEND - 8, 0.)) if t >= DOWN else 0; p['body.fade'] = k((DEND - 32, 0), (DEND - 4, 1)); return p
D_ = rags(death, DEND); D_.home = False
H = [3] * 14 + [2] * 3 + [3] * 14 + [4] * 10; H += [4] * ((DEND - sum(H)) // 4); H += [DEND - sum(H)] if DEND > sum(H) else []
act('death', D_, H, priority=10, loop_frames=1)
R.write(os.path.join(HERE, 'clips')); 
