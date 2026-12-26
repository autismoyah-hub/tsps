"""A lamp in a stone: one rough upright boulder, broad at the foot, leaning to +x, one deep sooty hollow in its front with a stone lip, one thick flame in it.
The boulder and its hollow are ONE skin: the big planes of the painting are written down corner by corner (P, FACES), and `planes` lays a narrow strip along
every edge between them, so that they keep their edges under the game's smooth light."""
import numpy as np
from osrskit.mass import Mass
from osrskit.colour import hsl as h

g = lambda l: h(6, 0, l)          # one warm grey; each plane of the painting has its own depth of it
PALE, UPPER, SIDE, LOW, RIGHT, FRONT, REAR = g(59), g(48), g(43), g(39), g(39), g(34), g(40)
SILL, WARM, SOOT, DEEP = g(53), g(24), g(14), g(9)
FLAME, CORE = h(4, 7, 56), h(8, 6, 62)

P = dict(
    # the foot, from the left round the front
    B0=(-46, 0, -6), B1=(-31, 0, -34), B2=(-8, 0, -43), B3=(32, 0, -36), B4=(46, 0, -8), B5=(40, 0, 22), B6=(18, 0, 42), B7=(-16, 0, 42), B8=(-40, 0, 24),
    # the lip of the hollow, from its lowest point to the right and round
    H0=(-2, 29, -42), H1=(14, 32, -40), H2=(24, 46, -35), H3=(27, 68, -30), H4=(19, 82, -26), H5=(0, 86, -24), H6=(-14, 78, -26), H7=(-23, 64, -30), H8=(-26, 43, -36),
    # the front and the right
    A=(2, 100, -18), C=(23, 90, -23), D=(33, 81, -18), E=(41, 87, 0), F=(38, 67, -3), G=(35, 50, -13), I=(43, 30, -12), O=(-43, 20, -14), N=(-35, 67, -12), M=(-16, 99, -6),
    # the top
    J=(34, 112, 2), K=(25, 120, 22), L=(1, 110, 19),
    # the back
    Q=(30, 86, 29), R=(17, 48, 40), S=(-17, 54, 36), T=(-37, 48, 17), U=(-12, 91, 27), V=(36, 49, 20),
    # inside: a second ring behind the lip, a third deep in the stone
    a0=(3, 36, -30), a1=(14, 37, -29), a2=(22, 46, -25), a3=(24, 66, -20), a4=(17, 77, -16), a5=(1, 80, -14), a6=(-10, 72, -15), a7=(-16, 60, -18), a8=(-16, 43, -26),
    c0=(3, 37, 6), c1=(12, 38, 7), c2=(18, 45, 8), c3=(19, 61, 9), c4=(14, 70, 9), c5=(1, 72, 10), c6=(-8, 68, 9), c7=(-13, 58, 8), c8=(-11, 43, 7))
FACES = [
    ('O H8 H0 B2 B1 B0', LOW), ('H0 H1 H2 G I B3 B2', FRONT), ('I B4 B3', FRONT), ('N H7 H8 O', SIDE), ('M A H5 H6 H7 N', UPPER), ('M L K J A', PALE),
    ('A J E D C', RIGHT), ('A C D E F G H2 H3 H4 H5', FRONT),
    ('I V B5 B4', FRONT), ('G F V I', RIGHT), ('F E Q V', RIGHT), ('E J K Q', RIGHT),
    ('V R B6 B5', REAR), ('R S B7 B6', REAR), ('S T B8 B7', REAR), ('V Q R', REAR), ('Q K L U S R', REAR), ('U L M N T', SIDE), ('S U T', REAR), ('T N O B0 B8', SIDE)]
for k in range(9):
    j = (k + 1) % 9
    FACES.append((f'H{k} a{k} a{j} H{j}', SILL if k in (8, 0, 1) else WARM)); FACES.append((f'a{k} c{k} c{j} a{j}', SOOT))
FACES.append((' '.join(f'c{k}' for k in range(8, -1, -1)), DEEP))


def ears(q, n):
    """A flat many-sided face into triangles, dents and all."""
    I, out = list(range(len(q))), []
    turn = lambda a, b, c: np.cross(q[b] - q[a], q[c] - q[b]) @ n
    while len(I) > 3:
        best = None
        for k in range(len(I)):
            a, b, c = I[k - 1], I[k], I[(k + 1) % len(I)]
            if turn(a, b, c) <= 1e-6 or any(min(turn(a, b, x), turn(b, c, x), turn(c, a, x)) > -1e-6 for x in I if x not in (a, b, c)): continue
            e = [np.linalg.norm(q[x] - q[y]) for x, y in ((a, b), (b, c), (c, a))]; s = turn(a, b, c) / max(e) ** 2
            if best is None or s > best[0]: best = s, k, (a, b, c)
        if best is None: raise SystemExit('a face that cannot be cut')
        out.append(best[2]); I.pop(best[1])
    return out + [tuple(I)]


def planes(p, P, faces, wide):
    """Each face drawn in by `wide` along its edges, strips along the edges, the corners closed. Edges that only one face has stay where they are."""
    X = {k: np.array(v, float) for k, v in P.items()}; fs = [(f.split(), c) for f, c in faces]; owner = {}
    for i, (f, _) in enumerate(fs):
        for a, b in zip(f, f[1:] + f[:1]):
            assert (a, b) not in owner, (a, b, 'wound twice'); owner[a, b] = i
    ins = {}
    for i, (f, c) in enumerate(fs):
        q = np.array([X[k] for k in f]); n = sum(np.cross(q[k - 1], q[k]) for k in range(len(q))); n /= np.linalg.norm(n); m = len(f)
        for k in range(m):
            a, v, b = f[k - 1], f[k], f[(k + 1) % m]; d0, d1 = X[v] - X[a], X[b] - X[v]; l0, l1 = np.linalg.norm(d0), np.linalg.norm(d1); d0, d1 = d0 / l0, d1 / l1
            w0, w1 = (wide if (v, a) in owner else 0), (wide if (b, v) in owner else 0); s = np.cross(d0, d1) @ n
            if abs(s) < .3 and w0 and w1: o = np.cross(n, d0 + d1); o = o / np.linalg.norm(o) * wide          # nearly straight on
            else: o = (d1 * w0 - d0 * w1) / s
            ins[i, v] = X[v] + o * min(1, .3 * min(l0, l1) / max(1e-6, np.linalg.norm(o)))
        q = np.array([ins[i, k] for k in f]); ids = p.pts(q)
        for t in ears(q, n): p.tri(*(ids[x] for x in t), c)
    at = lambda i, v: p.v(*ins[i, v]); tone = lambda *I: max((fs[i][1] for i in I), key=lambda c: c & 127)
    for (a, b), i in owner.items():
        if a < b and (b, a) in owner: j = owner[b, a]; p.quad(at(i, b), at(i, a), at(j, a), at(j, b), tone(i, j))
    for v in X:
        out = {}; mine = [i for i, (f, _) in enumerate(fs) if v in f]
        for i in mine: f = fs[i][0]; k = f.index(v); out[i] = owner.get((v, f[k - 1]))                       # the next face round this corner
        first = next((i for i in mine if i not in out.values()), mine[0]); ring = [first]
        while out[ring[-1]] is not None and out[ring[-1]] != first: ring.append(out[ring[-1]])
        loop = [at(i, v) for i in ring] + ([p.v(*X[v])] if out[ring[-1]] is None else [])
        for k in range(1, len(loop) - 1): p.tri(loop[0], loop[k], loop[k + 1], tone(*ring))


def flame(p):
    p.part('flame', 'stone'); p.apart = True
    tip = p.v(5, 63, -15)
    rim = p.pts([(-7, 35, -19), (-9, 43, -19), (-5, 53, -17), (10, 52, -16), (15, 43, -18), (13, 35, -19)])                 # its outline, seen from the front
    back = p.pts([(-3, 35, -8), (-3, 46, -8), (9, 45, -8), (9, 35, -8)])
    c = p.pts([(-1, 35, -29), (-5, 43, -27), (4, 58, -19), (11, 43, -26), (7, 35, -29)])                                  # the yellow heart, forward
    p.apart = False
    p.quad(rim[0], rim[1], c[1], c[0], FLAME); p.quad(rim[1], rim[2], c[2], c[1], FLAME); p.tri(rim[2], tip, c[2], FLAME); p.tri(tip, rim[3], c[2], FLAME)
    p.quad(rim[3], rim[4], c[3], c[2], FLAME); p.quad(rim[4], rim[5], c[4], c[3], FLAME)
    p.apart = True; e = p.pts([p.P[i] for i in c]); p.apart = False
    p.quad(e[0], e[1], e[3], e[4], CORE); p.tri(e[1], e[2], e[3], CORE)
    p.quad(rim[0], back[0], back[1], rim[1], FLAME); p.quad(rim[1], back[1], tip, rim[2], FLAME); p.quad(back[0], back[3], back[2], back[1], FLAME)
    p.tri(back[1], back[2], tip, FLAME); p.quad(back[2], rim[4], rim[3], tip, FLAME); p.quad(back[3], rim[5], rim[4], back[2], FLAME)


p = Mass(4); p.part('stone', 'stone'); planes(p, P, FACES, 2.2); flame(p)
m = p.finish()
# where it burns one can stand: its light lies on the ground in the lee, three tiles long, as far as nothing blows
from osrskit.effects import Fx
from osrskit.model import Model
f = Fx(); f.part('light', 'stone', priority=0); LIGHT = h(6, 5, 62); R = [(0, 26, 0), (18, 40, -40), (40, 62, -100), (60, 84, -170), (76, 104, -230), (90, 124, -290)]; AL = (120, 140, 166, 194, 220, 240)
import math
def ring(k): w, l, z = R[k]; return [(w * math.sin(math.tau * i / 14) * (1 if k else 1), 5, -215 + (l + 60) * -math.cos(math.tau * i / 14) * (.35 + .13 * k)) for i in range(14)]
rings = [[(14 * (k + .4) * math.sin(math.tau * i / 14) * .78, 5, -205 - (30 * (k + .4)) * math.cos(math.tau * i / 14)) for i in range(14)] for k in range(6)]
c = (0, 5, -205)
for k, r in enumerate(rings):
    f.glow('light', AL[k])
    for i in range(14):
        a, b = r[i], r[(i + 1) % 14]
        if k == 0: f.tri(*f.pts([c, b, a]), LIGHT)
        else: d, e = rings[k - 1][i], rings[k - 1][(i + 1) % 14]; f.quad(*f.pts([a, d, e, b]), LIGHT)
g = f.finish(quiet=True) if 'quiet' in f.finish.__code__.co_varnames else f.finish()
Model.combine([m, g]).save('model.bin'); print(len(m.F), 'faces and', len(g.F), 'of light')
