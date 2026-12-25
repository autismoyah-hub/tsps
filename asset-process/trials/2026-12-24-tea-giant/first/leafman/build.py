"""Tannin, a giant of tea leaves: rolled leaf from head to foot, two leaves and a bud for a crest, arms so long that a mug only reaches his mouth round the back of his neck.
osrs.py build boss. The second form (boss/low) is the same body after the milk. (x, up, back), front is minus back, a player is 190 high."""
import json, math, os, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; os.chdir(HERE); sys.path.insert(0, str(HERE))
import numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from osrskit.colour import hsl as h

RED, REDD, REDL, WHITE = h(0, 7, 26), h(0, 7, 17), h(0, 7, 35), h(8, 1, 104)
STEEP = dict(name='steep', black=h(3, 3, 9), dark=h(3, 3, 14), leaf=h(3, 4, 18), warm=h(4, 5, 23), lit=h(5, 6, 31), wet=h(6, 7, 42), fresh=h(17, 5, 36), freshd=h(18, 5, 25), bud=h(13, 4, 66), eye=h(7, 6, 74), pupil=h(3, 3, 6), gum=h(1, 4, 14), tea=h(5, 7, 34))
MILKY = dict(name='milky', black=h(5, 3, 31), dark=h(5, 3, 40), leaf=h(5, 4, 48), warm=h(6, 4, 58), lit=h(6, 4, 68), wet=h(7, 3, 80), fresh=h(16, 4, 52), freshd=h(17, 4, 40), bud=h(13, 3, 82), eye=h(4, 5, 26), pupil=h(3, 3, 8), gum=h(2, 4, 30), tea=h(6, 4, 66))
# joints of the winding arm, shoulder to wrist, on his right (minus x); the left is its mirror
ARM = [(-88, 440, -14), (-122, 354, 2), (-138, 262, 14), (-143, 176, -4), (-134, 88, -34)]
MOUTH = (0, 490, -142)
GRIP = (-133, 58, -44)          # where the right hand holds the handle


def big_leaf(s, spine, wides, across, C, labels, lift=5, keel=7):
    """One rolled tea leaf, broad: a spine of points, half widths, closed on both sides, a midrib that stands up. C: (lit half, dark half, rib edge, underside)."""
    P = [np.array(p, float) for p in spine]; rows = []
    for i, (p, w) in enumerate(zip(P, wides)):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; a = np.array(across[i] if isinstance(across[0], (tuple, list)) else across, float); a -= d * (a @ d) / (d @ d); a /= np.linalg.norm(a); n = np.cross(d, a); n /= np.linalg.norm(n)
        if n @ np.array(OUT[0]) < 0: n = -n
        l = labels[i] if isinstance(labels, (list, tuple)) else labels
        rows.append([s.v(*(p - a * w), label=l), s.v(*(p + n * keel), label=l), s.v(*(p + a * w), label=l), s.v(*(p - n * lift), label=l)] if w > 0 else [s.v(*p, label=l)])
    for A, B in zip(rows, rows[1:]):
        if len(B) == 1: [s.tri(A[k], A[(k + 1) % 4], B[0], C[k]) for k in range(4)]
        elif len(A) == 1: [s.tri(A[0], B[(k + 1) % 4], B[k], C[k]) for k in range(4)]
        else: [s.quad(A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k], C[k]) for k in range(4)]
    if len(rows[0]) == 4: s.quad(*rows[0], C[3])


OUT = [(0, 0, -1)]


def leaf(s, look, spine, wides, across, C, labels): OUT[0] = look; big_leaf(s, spine, wides, across, C, labels)


def mug(s, at, r, high, tea, hand=(0, 0, 1), n=10):
    """his great red mug, standing on `at`, the handle toward `hand`"""
    x, u, b = at; tau = math.tau
    ring = lambda k, q: s.pts([(x + r * q * math.cos(tau * (i + .5) / n), u + high * k, b + r * q * math.sin(tau * (i + .5) / n)) for i in range(n)])
    A = [ring(0, .9), ring(.08, 1), ring(.86, 1), ring(.93, 1.05), ring(1, 1.03), ring(1, .86), ring(.84, .84)]
    s.cap(A[0], REDD); s.tube(A, [REDD, RED, REDL, WHITE, WHITE, WHITE], close=None); s.cap(A[6], tea)
    p = lambda o, k: (x + hand[0] * o * r, u + high * k, b + hand[2] * o * r); q = r * .17
    s.limb([(p(.9, .8), q, q), (p(1.42, .8), q, q), (p(1.74, .5), q, q), (p(1.42, .2), q, q), (p(.9, .2), q, q)], RED, ridge=(0, 1, 0), sides=5, stagger=False)


HEAD = [          # up, then half a level from the middle of the face to the nape: (x, back)
    (466, [(0, -124), (10, -122), (19, -115), (25, -102), (22, -86), (12, -74), (0, -70)]),
    (480, [(0, -141), (14, -138), (26, -126), (32, -106), (28, -82), (15, -66), (0, -62)]),
    (489, [(0, -136), (15, -133), (28, -123), (34, -106), (30, -80), (16, -62), (0, -58)]),
    (496, [(0, -143), (15, -140), (30, -127), (36, -106), (32, -79), (17, -60), (0, -55)]),
    (505, [(0, -172), (11, -160), (32, -130), (38, -106), (34, -78), (18, -58), (0, -52)]),
    (518, [(0, -168), (10, -152), (30, -130), (39, -106), (35, -77), (19, -56), (0, -50)]),
    (530, [(0, -156), (8, -141), (29, -127), (37, -105), (35, -76), (19, -55), (0, -49)]),
    (544, [(0, -150), (8, -139), (29, -127), (37, -104), (35, -76), (19, -55), (0, -49)]),
    (553, [(0, -157), (12, -156), (34, -142), (41, -106), (36, -76), (19, -55), (0, -50)]),
    (568, [(0, -138), (12, -136), (29, -126), (35, -103), (31, -78), (17, -59), (0, -55)]),
    (584, [(0, -118), (10, -116), (19, -110), (22, -99), (19, -85), (10, -75), (0, -73)])]


def head(s, C):
    s.part('head'); rows = []
    for j, (u, half) in enumerate(HEAD):
        def lab(k): return 'jaw' if j <= 1 and k <= 4 else 'cheek' if j in (2, 3, 4) and k in (2, 3) else 'head'
        full = [(x, u - (4 if j in (0, 1) and k > 4 else 0), b, lab(k)) for k, (x, b) in enumerate(half)]
        full += [(-x, uu, b, l) for x, uu, b, l in full[-2:0:-1]]; rows.append([s.v(x, uu, b, label=l) for x, uu, b, l in full])
    n = 12
    def col(j, k):
        q = min(k, n - 1 - k)          # which strip, 0 at the nose
        if j == 1 and q <= 2 or j == 2 and q <= 2: return C['gum']
        if j == 0: return C['leaf'] if q < 3 else C['dark']
        if j == 3: return C['warm'] if q <= 1 else C['leaf']
        if j in (4, 5) and q == 0: return C['lit']
        if j == 6 and q == 1: return C['eye']
        if j == 7: return C['dark'] if q in (0, 1) else C['leaf']
        if j >= 8: return C['warm'] if (q + j) % 3 == 0 else C['leaf']
        return C['warm'] if q in (1, 2) else C['leaf'] if q < 5 else C['dark']
    for j in range(len(rows) - 1):
        for k in range(n): s.quad(rows[j][k], rows[j][(k + 1) % n], rows[j + 1][(k + 1) % n], rows[j + 1][k], col(j, k))
    s.fan(rows[-1], (0, 588, -96), C['leaf']); s.cap(rows[0], C['dark'])
    for q in (1, -1):          # a pupil on each eye
        s.quad(*s.pts([(q * 13, 530, -141), (q * 21, 531, -136), (q * 21, 543, -136), (q * 13, 543, -141)][::q], label='head'), C['pupil'])


def crest(s, C):
    F, D, B = C['fresh'], C['freshd'], C['bud']
    for q, n in ((1, 'crestL'), (-1, 'crestR')):
        s.part('crest', n); k = 1 if q > 0 else .86
        leaf(s, (0, 1, -.3), [(q * 6, 580, -92), (q * 50 * k, 612, -72), (q * 104 * k, 608, -40), (q * 150 * k, 572, -14)], [7, 25 * k, 22 * k, 0], (0, .25, 1), (F, D, D, D), n)
    s.part('crest', 'bud'); s.limb([((0, 578, -94), 9, 9), ((2, 616, -90), 11, 10), ((4, 648, -104), 6, 6), ((4, 664, -122), 1, 1)], B, sides=5, stagger=False)


def body(C, low=False):
    s = Skin(); s.glow('body', 0); roll = [C['warm'], C['leaf'], C['lit'], C['leaf'], C['dark']]
    s.part('body'); T = []
    #        up   back  half width, before, behind, label
    for u, b, w, f, r, l in [(222, 24, 40, 32, 30, 'pelvis'), (248, 22, 52, 40, 38, 'pelvis'), (282, 20, 48, 38, 38, 'pelvis'), (312, 14, 43, 36, 36, 'waist'), (350, 4, 58, 44, 46, 'waist'), (392, -6, 82, 52, 54, 'chest'),
                             (428, -12, 98, 54, 56, 'chest'), (456, -16, 84, 44, 50, 'chest'), (474, -30, 46, 34, 40, 'chest'), (490, -52, 32, 28, 28, 'neck'), (504, -72, 27, 22, 22, 'head')]:
        ring = []
        for i in range(14):
            a = math.tau * (i + .5) / 14; c, t = math.cos(a), math.sin(a); d = r if t > 0 else f
            ring.append((w * math.copysign(abs(c) ** .82, c), u + (6 * t if u > 460 else 0), b + d * math.copysign(abs(t) ** .9, t)))
        T.append(s.pts(ring, label=l))
    s.tube(T, C['leaf'], close='cap'); s.cap(T[0], C['dark'])
    s.paint('body', lambda c, n, k: roll[int(math.floor(((math.atan2(c[2], c[0]) / math.tau) * 5 + c[1] / 62))) % 5])
    # arms: one leaf rolled long, its edge winding down them
    for q, n in ((-1, 'R'), (1, 'L')):
        P = [(-q * x, u, b) for x, u, b in ARM]; s.part('arm'); names = ['arm' + n, 'arm' + n + '2', 'fore' + n, 'fore' + n + '2', 'hand' + n]
        mid = lambda a, b, w: tuple(a[i] + (b[i] - a[i]) * w for i in range(3))
        way = [(mid(P[0], P[1], .12), 30, 33), (mid(P[0], P[1], .55), 31, 34), (P[1], 25, 27), (mid(P[1], P[2], .55), 20, 21), (P[2], 21, 22), (mid(P[2], P[3], .4), 25, 26), (P[3], 21, 22), (mid(P[3], P[4], .6), 15, 16), (P[4], 13, 14)]
        lab = [names[0], names[0], names[1], names[1], names[2], names[2], names[3], names[3], names[4]]
        s.limb(way, lambda i, k: roll[(i + k) % 5] if q < 0 else roll[(i - k) % 5], ridge=(q, 0, 0), sides=7, labels=lab, start=s.hole((q * 97, 430, -12), 27, part='body', sides=7), stagger=False)
        s.part('hand', 'hand' + n); W = P[4]
        s.limb([(W, 13, 14), ((q * 132, 66, -40), 12, 24), ((q * 130, 44, -44), 9, 22)], C['dark'], ridge=(q, 0, 0), sides=6, stagger=False)
        for a, (x, u, b) in enumerate(((128, 48, -62), (128, 42, -47), (129, 42, -32))):
            s.limb([((q * x, u + 4, b), 6, 8), ((q * (x - 4), u - 22, b - 3), 6, 7), ((q * (x - 18), u - 36, b - 4), 2, 3)], C['black'] if a % 2 else C['dark'], ridge=(q, 0, 0), sides=4, stagger=False)
        s.limb([((q * 126, 70, -58), 6, 7), ((q * 112, 52, -72), 6, 6), ((q * 106, 34, -72), 2, 2)], C['dark'], ridge=(q, 0, 0), sides=4, stagger=False)
        # legs: the darkest of him, what settles at the bottom
        s.part('leg'); th, sh, ft = 'thigh' + n, 'shin' + n, 'foot' + n
        s.limb([((q * 33, 240, 22), 29, 33), ((q * 44, 196, 6), 27, 32), ((q * 50, 152, -8), 20, 23), ((q * 51, 134, -10), 21, 23), ((q * 53, 98, 6), 21, 27), ((q * 54, 44, 18), 13, 16), ((q * 54, 22, 16), 15, 20)],
               lambda i, k: (C['leaf'], C['dark'], C['black'])[(i + k) % 3] if i < 4 else (C['dark'], C['black'])[(i + k) % 2], sides=6, labels=[th, th, th, sh, sh, ft, ft], stagger=False)
        s.part('foot', ft); s.limb([((q * 54, 26, 26), 15, 16), ((q * 56, 20, -8), 21, 17), ((q * 59, 12, -40), 24, 11)], C['black'], ridge=(0, 1, 0), sides=6, stagger=False)
        for a in (-1, 0, 1): s.limb([((q * 59 + a * 14, 11, -34), 9, 9), ((q * 60 + a * 21, 8, -62 - (a == 0) * 6), 7, 6), ((q * 60 + a * 27, 2, -84 - (a == 0) * 8), 2, 2)], C['dark'], ridge=(0, 1, 0), sides=4, stagger=False)
    # his coat: leaves that have not come away. Two lapels, two shoulders, two long tails and a back
    L4 = (C['lit'], C['warm'], C['dark'], C['black']); D4 = (C['warm'], C['leaf'], C['dark'], C['black'])
    s.part('coat')
    for q, n in ((1, 'L'), (-1, 'R')):
        leaf(s, (0, .2, -1), [(q * 40, 470, -52), (q * 50, 424, -72), (q * 34, 360, -62), (q * 10, 300, -42)], [12, 30, 26, 0], (1, .3, 0), L4 if q > 0 else D4, ['chest', 'chest', 'waist', 'pelvis'])
        leaf(s, (q * .7, 1, 0), [(q * 34, 474, 0), (q * 92, 474, 2), (q * 140, 424, 4), (q * 164, 352, 8)], [16, 46, 42, 0], (0, 0, 1), D4 if q > 0 else L4, ['chest', 'mant' + n, 'mant' + n, 'mant' + n])
        leaf(s, (q * .3, 0, 1), [(q * 26, 322, 54), (q * 40, 262, 74), (q * 50, 190, 82), (q * 40, 108, 66)], [16, 34, 30, 0], (1, 0, -.2), D4 if q > 0 else L4, ['waist', 'pelvis', 'tail' + n, 'tail' + n])
        leaf(s, (q * .5, 0, -1), [(q * 34, 270, -18), (q * 46, 216, -42), (q * 50, 168, -36)], [18, 24, 0], (1, 0, .2), D4, ['pelvis', 'thigh' + n, 'thigh' + n])
    leaf(s, (0, .3, 1), [(0, 478, 14), (0, 426, 54), (0, 358, 60), (0, 268, 72)], [20, 48, 40, 0], (1, 0, 0), L4, ['chest', 'chest', 'waist', 'waist'])
    head(s, C); crest(s, C)
    if low:          # what the milk left on his chin
        M, M2 = h(8, 1, 112), h(8, 1, 92); s.part('beard', 'jaw')
        for x, u, b, l, w in ((0, 484, -138, 74, 15), (15, 483, -132, 58, 13), (-15, 483, -132, 64, 13), (28, 486, -118, 44, 11), (-28, 486, -118, 38, 11)):
            s.limb([((x, u, b), w, 7), ((x * 1.05, u - l * .5, b - 9), w * .8, 7), ((x * .9, u - l, b + 2), 1, 1)], M if x >= 0 else M2, sides=4, stagger=False)
    s.part('mug', 'mug'); mug(s, (-133, 8, -126), 43, 96, C['tea'])
    s.part('steam', 'steam')
    for x, b, u, k in ((-146, -120, 112, 1), (-118, -134, 116, .8)):
        n0 = len(s.F); s.limb([((x, u, b), 5, 5), ((x + 10 * k, u + 26 * k, b), 11 * k, 9 * k), ((x - 6 * k, u + 58 * k, b + 4), 9 * k, 8 * k), ((x + 6 * k, u + 92 * k, b), 1, 1)], h(8, 0, 110), sides=5, stagger=False)
        for i in range(n0, len(s.F)): s.alpha[i] = 150
    return s


def rig():
    R = Rig('tannin'); J = R.joint
    J('pelvis', None, (0, 250, 22)); J('waist', 'pelvis', (0, 312, 14)); J('chest', 'waist', (0, 372, 0)); J('neck', 'chest', (0, 474, -36)); J('head', 'neck', (0, 500, -74)); J('jaw', 'head', (0, 496, -88)); J('cheek', 'head', (0, 497, -108))
    J('crestL', 'head', (6, 582, -92)); J('crestR', 'head', (-6, 582, -92)); J('bud', 'head', (0, 580, -94))
    for q, n in ((1, 'L'), (-1, 'R')):
        P = [(-q * x, u, b) for x, u, b in ARM]
        J('mant' + n, 'chest', (q * 62, 462, 0)); J('arm' + n, 'chest', P[0]); J('arm' + n + '2', 'arm' + n, P[1]); J('fore' + n, 'arm' + n + '2', P[2]); J('fore' + n + '2', 'fore' + n, P[3]); J('hand' + n, 'fore' + n + '2', P[4])
        J('tail' + n, 'pelvis', (q * 42, 262, 60)); J('thigh' + n, 'pelvis', (q * 34, 244, 22)); J('shin' + n, 'thigh' + n, (q * 50, 140, -10)); J('foot' + n, 'shin' + n, (q * 54, 28, 18))
    J('mug', 'handR', GRIP); J('steam', 'mug', (-133, 104, -126)); return R


def build(C, out, low=False):
    s = body(C, low); R = rig(); R.pins(s); m = s.finish(); os.makedirs(out, exist_ok=True); m.save(f'{out}/model.bin'); print(C['name'], len(m.F), 'faces, high', -m.V[:, 1].min()); return R, s


if __name__ == '__main__':
    R, s = build(STEEP, '.'); build(MILKY, 'low', True)
    if (HERE / 'clips.py').exists():
        import clips; clips.make(R, s)
    d = dict(name='Tannin', kind='creature', size=3, ambient=26, contrast=24, build='build.py', models=['model.bin'], peers=[7416, 891, 14176], spot='grass', head=[0, 530, -110], clips={p.name: f'clips/{p.name}' for p in sorted((HERE / 'clips').glob('*')) if p.is_dir() or p.suffix == ''} if (HERE / 'clips').exists() else {})
    (HERE / 'asset.json').write_text(json.dumps(d, indent=1)); d2 = dict(d, name='Tannin with milk', clips={k: '../' + v for k, v in d['clips'].items()}); d2.pop('build'); (HERE / 'low/asset.json').write_text(json.dumps(d2, indent=1))
