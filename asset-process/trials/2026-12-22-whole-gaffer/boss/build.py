"""The Gaffer: a headless brute of cooled slag that blows its own head. One welded body (trunk, arms, legs), the bellows on its back,
a brass pipe out of its collar, a glass bulb, a flame with a face inside it, and the man inside that is seen only in the special.
Author space (x, up, back), head toward -back. `python osrs.py build .`"""
import math, sys, pathlib, os
import numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from paint import *
from parts import *
from cracks import cracks

K = .84
UPL = 56                          # everything above the yoke rides this much higher: he stands on real legs
s = Skin()

# ---------------------------------------------------------------- the trunk: sections along a spine that rises from the hips to a high hunched yoke
# (centre, half width, half depth back, half depth front, part joint)
SPINE = [((0, 300, 172), 50, 40, 44, 'hips'), ((0, 328, 142), 112, 80, 78, 'hips'), ((0, 370, 106), 112, 88, 78, 'hips'), ((0, 406, 80), 90, 72, 66, 'belly'),
         ((0, 452, 52), 174, 118, 98, 'chest'), ((0, 505, 16), 270, 158, 132, 'chest'), ((0, 560, 4), 246, 148, 106, 'chest'), ((0, 590, -20), 150, 96, 72, 'chest'), ((0, 604, -38), 82, 60, 54, 'chest')]
# round a section: angle from the back ridge (0) down the side to the belly keel (180): a valley on the ridge, two decided breasts, a flat flank
PROF = [(0, .84), (26, 1.04), (58, 1.02), (86, .9), (108, 1.0), (130, 1.16), (154, 1.06), (180, .86)]
CUTS = []
for i, (c, rx, ry0, ry1, part) in enumerate(SPINE):
    a = V(*SPINE[max(0, i - 1)][0]); b = V(*SPINE[min(len(SPINE) - 1, i + 1)][0]); w = (b - a) / np.linalg.norm(b - a)
    q = np.cross(w, V(1, 0, 0)); q = q / np.linalg.norm(q)
    if q[2] < 0: q = -q                                        # q points to the back of the section
    half = []
    for t, k in PROF:
        if i < 4 or i > 6: k = 1.0                              # only chest and yoke carry the ridge and the breast
        ry = ry0 if t < 90 else ry1
        p = V(*c) + V(rx * k * math.sin(math.radians(t)), 0, 0) + q * ry * k * math.cos(math.radians(t))
        half.append((max(0.0, p[0]), p[1], p[2]))
    s.part('body', part)
    CUTS.append(s.cut(half, label=part))

for i in range(len(SPINE) - 1):
    skip = []
    if i in (4, 5): skip = [3, 4]                               # the shoulders
    if i == 1: skip = [4, 5]                                    # the hips
    s.part('body', SPINE[i + 1][4])
    s.between(CUTS[i], CUTS[i + 1], MID, skip=skip)
s.part('body', 'hips'); s.cap(CUTS[0][::-1], DARK_)
s.part('body', 'chest'); s.cap(CUTS[-1], DARK_)

for q, n in ((1, 'L'), (-1, 'R')):
    X = lambda x, u, b: (q * x, u, b)
    # arm: a great shoulder that ends in a ledge, a biceps a third of the way down, the thin of the elbow, a forearm heavier than all of it, a wrist.
    # His right (-x) is the working arm, heavier than the left
    o = s.opening(q, CUTS[4:7], 3, 2); s.part('arm', 'arm' + n)
    AK = 1.12 if q < 0 else .92
    path = [(X(290, 520, 6), 100 * AK, 108 * AK), (X(362, 474, 22), 116 * AK, 112 * AK, 16), (X(394, 414, 38), 66 * AK, 70 * AK), (X(398, 372, 46), 82 * AK, 80 * AK, 10),
            (X(414, 316, 46), 52 * AK, 54 * AK), (X(426, 294, 40), 66 * AK, 64 * AK), (X(424, 236, -14), 114 * AK, 100 * AK, 18), (X(404, 162, -74), 62 * AK, 60 * AK),
            (X(394, 120, -104), 50 * AK, 50 * AK)]
    s.relabel(o, 'shou' + n); n0 = len(s.P)
    s.limb(path, MID, ridge=(q * .6, 1, 0), sides=7, stagger=False, start=o, end=None, labels=['arm' + n] * 5 + ['fore' + n] * 4, hollow=.1, crest=.22, shade=4)
    s.relabel(range(n0, n0 + 7), 'shou' + n)
    wrist = [i for i in range(len(s.P)) if s.L[i] == 'fore' + n][-7:]
    # the fist: a square block of knuckle that stands on its front edge
    s.part('hand', 'hand' + n)
    fist = [(X(392, 110, -114), 66 * AK, 58 * AK, (0, -1, -.45)), (X(394, 84, -136), 104 * AK, 74 * AK, (0, -1, -.5)), (X(396, 46, -164), 112 * AK, 72, (0, -1, -.45)), (X(396, 16, -170), 86 * AK, 46, (0, -1, 0))]
    loops = [s.ring(c, rx, rz, 8, axis=ax, across=(1, 0, 0), label='hand' + n, turn=22.5) for c, rx, rz, ax in fist]
    s.bridge(wrist, loops[0], MID)
    for a, b in zip(loops, loops[1:]): s.bridge(a, b, MID)
    s.cap(loops[-1], DARK_)
    # three thick fingers curled to the floor and a thumb
    for dx, out, w_ in ((-62, -6, 32), (2, -22, 37), (66, -2, 32)):
        s.part('finger', 'hand' + n)
        s.limb([(X(394 + dx, 72, -196), w_, 34), (X(394 + dx * 1.12, 46, -240 + out), w_ * .92, 30), (X(394 + dx * 1.18, 8, -232 + out), w_ * .55, 16)],
               MID, ridge=(0, 1, -1), sides=5, stagger=False, labels=['hand' + n] * 3, crest=.2, hollow=0)
    s.part('finger', 'hand' + n)
    s.limb([(X(318, 66, -136), 36, 36), (X(282, 36, -176), 27, 27), (X(280, 8, -200), 15, 13)], MID,
           ridge=(0, 1, -1), sides=5, stagger=False, labels=['hand' + n] * 3, crest=.18, hollow=0)

    # leg: a third of him. A great thigh thick a third of the way down, a knee that breaks the line, a calf, a narrow ankle, a broad three-toed foot
    o = s.opening(q, CUTS[1:3], 4, 2); s.part('leg', 'leg' + n)
    path = [(X(132, 334, 134), 98, 94), (X(200, 324, 96), 112, 108, 16), (X(250, 266, 34), 62, 64), (X(272, 232, 30), 78, 72),
            (X(264, 176, 98), 88, 86, 16), (X(246, 92, 168), 40, 42), (X(248, 56, 164), 50, 50)]
    s.relabel(o, 'hip' + n); n1 = len(s.P)
    s.limb(path, MID, ridge=(q * .4, .4, -1), sides=7, stagger=False, start=o, end=None,
           labels=['leg' + n] * 4 + ['shin' + n] * 6, hollow=.1, crest=.24, shade=4)
    s.relabel(range(n1, n1 + 7), 'hip' + n)
    ankle = [i for i in range(len(s.P)) if s.L[i] == 'shin' + n][-7:]
    s.part('foot', 'foot' + n)
    sole = [s.ring(X(250, 36, 152), 66, 70, 7, axis=(0, -1, -.3), across=(1, 0, 0), label='foot' + n),
            s.ring(X(254, 8, 128), 88, 92, 7, axis=(0, -1, 0), across=(1, 0, 0), label='foot' + n)]
    s.bridge(ankle, sole[0], MID); s.bridge(sole[0], sole[1], MID); s.cap(sole[1], DARK_)
    for dx, far in ((-50, 0), (2, -22), (54, 0)):
        s.limb([(X(254 + dx, 34, 70), 34, 34), (X(254 + dx * 1.28, 24, 26 + far), 25, 24), (X(254 + dx * 1.42, 2, -8 + far), 5, 5)], MID,
               ridge=(0, 1, 0), sides=5, stagger=False, labels=['foot' + n] * 3, crest=.14, hollow=0)

# ---------------------------------------------------------------- three broad tones by form: what looks up is lit, what looks down is dark, the rest between
def tones():
    F = s._oriented()
    mine = [i for i, f in enumerate(F) if s.part_of[i] in ('body', 'arm', 'leg', 'hand', 'finger', 'foot') and s.alpha[i] != 255]
    want, area = {}, {}
    for i in mine:
        a, b, c = (V(*s.P[j]) for j in F[i]); n = np.cross(b - a, c - a); l = np.linalg.norm(n) or 1
        area[i] = l; want[i] = float(n[1] / l)
    edges = {}
    for i in mine:
        for k in range(3): edges.setdefault(frozenset((F[i][k], F[i][(k + 1) % 3])), []).append(i)
    near = {i: [] for i in mine}
    for v in edges.values():
        if len(v) == 2: near[v[0]].append(v[1]); near[v[1]].append(v[0])
    for _ in range(3):                                  # how far up it looks, averaged over what it touches
        want = {i: (want[i] * area[i] * 1.5 + sum(want[j] * area[j] for j in near[i])) / (area[i] * 1.5 + sum(area[j] for j in near[i])) for i in mine}
    tone = {i: 2 if want[i] > .2 else 0 if want[i] < -.17 else 1 for i in mine}
    for _ in range(2):                                  # a face alone among another tone takes it
        for i in mine:
            t = [tone[j] for j in near[i]]
            if t and tone[i] not in t: tone[i] = max(set(t), key=t.count)
    for i in mine:                                      # fingers and feet are cold slag, a tone down
        t_ = tone[i]
        if s.part_of[i] in ('arm', 'hand'):
            a_, b_, c_ = (V(*s.P[j]) for j in F[i]); n_ = np.cross(b_ - a_, c_ - a_)
            if n_[1] / (np.linalg.norm(n_) or 1) < -.3: t_ = 2       # under sides are painted LIGHT: the game lights him at rest, and in the slam they face the player
            t_ = max(1, t_)
        s.C[i] = (DARK_, MID, LIT_)[max(0, t_ - (s.part_of[i] in ('finger', 'foot', 'hand')))]


tones()
# and the fire he is slag round: fissures that open on the breast, a shoulder, round the working wrist, down a thigh and a calf
HOT3, WARM3 = (CRACK_HOT, CRACK, CRACK_DEEP), (CRACK, CRACK, CRACK_DEEP)
BURN = cracks(s, [
    ([(8, 590, -110), (-34, 535, -140), (26, 488, -120), (-6, 440, -70), (10, 405, -20)], 24, HOT3),
    ([(-70, 540, -138), (-130, 505, -110), (-190, 540, -80), (-240, 520, -40)], 17, HOT3),
    ([(60, 500, -128), (125, 500, -112), (170, 462, -80)], 14, WARM3),
    ([(330, 586, -40), (392, 540, -10), (430, 486, -20), (420, 440, 0)], 18, HOT3),
    ([(-520, 290, 40), (-545, 236, -40), (-470, 208, -110), (-428, 172, -130)], 20, HOT3),
    ([(505, 250, -30), (470, 196, -90), (425, 150, -125)], 13, WARM3),
    ([(245, 372, 40), (300, 300, 30), (340, 244, 20), (330, 190, 40)], 18, HOT3),
    ([(-300, 200, 40), (-330, 160, 100), (-290, 110, 130)], 14, WARM3),
    ([(-60, 420, 170), (10, 388, 185), (70, 350, 190)], 16, WARM3),
])

# ---------------------------------------------------------------- brass collar where the pipe leaves him, and the pipe: it swells, narrows, flares to hold the bulb
s.part('collar', 'chest')
ring = lambda c, r, n=10, ax=(0, 1, -.7), lab='chest': s.ring(c, r, r, n, axis=ax, across=(1, 0, 0), label=lab)
loft(s, [ring((0, 540, -36), 96), ring((0, 562, -52), 104), ring((0, 574, -62), 70)], [BRASS, BRASS2], cap1=BRASSD)
s.part('pipe', 'pipe1')
P = [((0, 560, -52), 58, 'pipe1', (0, .75, -.65)), ((0, 596, -92), 36, 'pipe1', (0, .7, -.7)), ((0, 626, -126), 32, 'pipe1', (0, .7, -.72)), ((0, 628, -128), 32, 'pipe2', (0, .7, -.72)),
     ((0, 658, -156), 34, 'pipe2', (0, .8, -.6)), ((0, 678, -170), 46, 'pipe2', (0, .9, -.4)), ((0, 692, -178), 70, 'head', (0, .95, -.3))]
loops = [ring(c, r, 10, ax, lab) for c, r, lab, ax in P]
loft(s, loops, lambda i, k: [BRASSD, BRASS, BRASSD, BRASS, BRASS2, BRASS2][i] if k % 5 else BRASS2)
s.cap(loops[-1], FLAME[4])

# ---------------------------------------------------------------- the bellows on its back: boards and five folds of leather, narrow end up toward the pipe
B0 = V(0, 452, 128); BK = 1.2; D = V(0, .34, .94); D /= np.linalg.norm(D); UP = np.cross(D, V(1, 0, 0)); UP = UP / np.linalg.norm(UP)
if UP[1] < 0: UP = -UP
OUT = [(0, 226), (24, 196), (50, 124), (112, 36), (146, -48), (122, -112), (60, -142), (0, -150)]
OUTLINE = OUT + [(-x, y) for x, y in OUT[-2:0:-1]]


def board(depth, k, label, lift=0.):
    return [s.v(*(B0 + D * depth + V(x * k * BK, 0, 0) + UP * (y * k * BK + lift)), label=label, new=True) for x, y in OUTLINE]


s.part('bellows', 'chest')
loft(s, [board(-30, .92, 'chest'), board(24, 1.02, 'chest')], WOOD)
FOLD = [(24, 1.02, 'chest'), (50, .72, 'pl1'), (76, 1.08, 'pl2'), (102, .72, 'pl3'), (128, 1.10, 'pl4'), (154, .72, 'pl5'), (180, 1.0, 'board')]
rings = [board(d, k, lab, (d - 24) * .06) for d, k, lab in FOLD]
loft(s, rings, lambda i, k: OX2 if i % 2 == 0 and abs(k - 7) > 3 else OX if i % 2 == 0 else OXD, centre=None)
s.part('board', 'board')
b0 = rings[-1]
b1 = board(188, 1.12, 'board', 10); b2 = board(222, 1.12, 'board', 10); b3 = board(232, .86, 'board', 10)
loft(s, [b0, b1, b2, b3], lambda i, k: (BRASSD if i == 0 else WOOD2 if i == 1 else BRASS), cap1=None)
b4 = board(244, .34, 'board', -8)
loft(s, [b3, b4], lambda i, k: WOOD2 if k in (0, 1, 12, 13) else WOOD)
v = [s.v(*(B0 + D * 262 + V(math.sin(math.tau * i / 6) * 40, 0, 0) + UP * (-10 + math.cos(math.tau * i / 6) * 40)), label='board', new=True) for i in range(6)]
s.bridge(b4, v, WOOD2)
hub = s.v(*(B0 + D * 274 + UP * -10), label='board', new=True)
for i in range(6): tri_out(s, v[i], v[(i + 1) % 6], hub, BRASS2 if i < 3 else BRASS, B0 + D * 180)
for k in range(0, len(b2), 1):
    if k in (0,): continue
    p_ = V(*s.P[b2[k]]); n_ = D * 16
    a_ = [s.v(*(p_ + n_ * .2 + V(dx, dy, 0)), label='board', new=True) for dx, dy in ((-13, -13), (13, -13), (13, 13), (-13, 13))]
    t_ = s.v(*(p_ + n_), label='board', new=True)
    for i_ in range(4): tri_out(s, a_[i_], a_[(i_ + 1) % 4], t_, BRASS2 if i_ < 2 else BRASS, p_ - D * 40)
# the handle of the free board, out behind and down, with a brass grip
s.part('handle', 'board')
h0 = tuple(B0 + D * 214 + UP * -146); h1 = tuple(B0 + D * 302 + UP * -200); h2 = tuple(B0 + D * 340 + UP * -220)
s.limb([(h0, 34, 22), (h1, 20, 16), (h2, 30, 26)], lambda g, k: WOOD2 if g == 0 else BRASS2, ridge=(0, 1, 0), sides=6, stagger=False, labels=['board'] * 3, crest=.1, hollow=0)

# ---------------------------------------------------------------- the head: the flame, the man in it, and the bulb round them
HC = (0, 842, -204)
flame(s, (HC[0], HC[1] - 14, HC[2] - 4), 130, root=(0, 684, -172))
man(s, (0, 832, -196))
glass(s, HC, 176)
# the gob he gathers before he throws it: unseen until then
s.glow('gob', 250); s.part('gob', 'gob')
GOB = (0, 556, -462)
def _ring(u_, r_): return [s.v(GOB[0] + r_ * math.sin(math.tau * i / 8), GOB[1] + u_, GOB[2] + r_ * math.cos(math.tau * i / 8), label='gob', new=True) for i in range(8)]
loft(s, [_ring(-56, 32), _ring(-24, 68), _ring(22, 60), _ring(60, 22)], lambda i, k: [FLAME[4], FLAME[5], FLAME[6]][i], cap0=FLAME[3], cap1=FLAME[6])
s.glow()
s.glow('body', 0); BODY = s.glows['body']; s.glow()
for i in range(len(s.F)):
    if s.alpha[i] != 255: s._glowed.setdefault(i, BODY)

UPPER = {'collar', 'pipe', 'bellows', 'board', 'handle', 'flame', 'man', 'manface', 'manpipe', 'glass', 'gob'}
up_ = {v for i, f in enumerate(s.F) if s.part_of[i] in UPPER for v in f}
for v in up_:
    x, u, bk = s.P[v]; s.P[v] = (x, u + UPL, bk)

# ---------------------------------------------------------------- skeleton
R = Rig('gaffer')
R.joint('hips', None, (0, 352, 132))
R.joint('belly', 'hips', (0, 404, 90))
R.joint('chest', 'belly', (0, 462, 56))
R.joint('pipe1', 'chest', (0, 556 + UPL, -48))
R.joint('pipe2', 'pipe1', (0, 627 + UPL, -127))
R.joint('head', 'pipe2', (0, 692 + UPL, -178))
R.joint('flame', 'head', (0, 724 + UPL, -190))
for i, (name, x, u) in enumerate((('tongue1', -70, 935), ('tongue2', 92, 905), ('tongue3', -80, 900))): R.joint(name, 'flame', (x, u + UPL, -190))
R.joint('man', 'head', (0, 770 + UPL, -196))
R.joint('manworn', 'head', (0, 770 + UPL, -196))
R.joint('glass', 'head', (0, 700 + UPL, -180))
R.joint('gob', 'head', (GOB[0], GOB[1] + UPL, GOB[2]))
for i, (d, _, lab) in enumerate(FOLD[1:]):
    R.joint(lab, 'chest', tuple(B0 + D * d + V(0, UPL, 0)))
for q, n in ((1, 'L'), (-1, 'R')):
    R.joint('shou' + n, 'chest', (q * 270, 524, 8))
    R.joint('hip' + n, 'hips', (q * 132, 334, 134))
    R.joint('arm' + n, 'chest', (q * 270, 524, 8))
    R.joint('fore' + n, 'arm' + n, (q * 418, 306, 42))
    R.joint('hand' + n, 'fore' + n, (q * 395, 124, -104))
    R.joint('leg' + n, 'hips', (q * 132, 334, 134))
    R.joint('shin' + n, 'leg' + n, (q * 268, 234, 34))
    R.joint('foot' + n, 'shin' + n, (q * 247, 62, 166))

s.P = [tuple(int(round(c * K)) for c in p) for p in s.P]; s._at = {}
for j in R.J.values(): j['pivot'] = tuple(round(c * K, 1) for c in j['pivot'])
s.grain(('collar', 'pipe'), along=(0, 1, -.6), share=.14, step=3, run=4, seed=4, only=(BRASS, BRASS2))
s.grain(('bellows',), along=(0, 1, 0), share=.2, step=2, run=2, seed=3, only=(OX, OX2))
R.pins(s)
for name in ('glass', 'flame', 'man', 'gob', 'body'): R.fade(name, [s.glows[name]])


def made():
    m = s.finish(R.numbers())
    if os.environ.get('EVEN', '0') == '1':
        m.even(3, spare=[R.numbers()[n] for n in ('glass', 'flame', 'tongue1', 'tongue2', 'tongue3', 'man', 'manworn', 'gob')])
    return m


m = made()
m.save('model.bin')
# the same boss from half his health on: the fire has worn thin and the old man can be made out in it. Same skeleton, same face labels, so every clip plays on
# it (the fades are relative: the special still takes the fire right away and shows him whole). The plugin swaps the npc (low/asset.json).
WORN = {s.glows['man']: 8, s.glows['flame']: 96}
was, paint_ = list(s.alpha), list(s.C)
for i, g_ in s._glowed.items():
    if g_ in WORN and s.alpha[i] != 255: s.alpha[i] = WORN[g_]
    if g_ == s.glows['man'] and s.C[i] in (RAG, RAG2, BONE2, BONE3): s.C[i] = SHADE          # a dark shape in the fire, the pale of his head and pipe
    if g_ == s.glows['flame']:                                                             # worn thinnest where one looks in: the front
        a_, b_, c_ = (V(*s.P[j]) for j in s.F[i]); n_ = np.cross(b_ - a_, c_ - a_); mid_ = (a_ + b_ + c_) / 3 - V(0, 884, -208)
        if n_ @ mid_ < 0: n_ = -n_
        if -n_[2] / (np.linalg.norm(n_) or 1) > .3: s.alpha[i] = 40 if s.C[i] in (PUP, HOLE, FRIM, FDARK, FDARK2) else 168
labels_ = list(s.L)
s.L[:] = ['manworn' if l == 'man' else l for l in s.L]
made().save('model_low.bin')
s.alpha[:] = was; s.C[:] = paint_; s.L[:] = labels_
if pathlib.Path('clips.py').exists() and '--still' not in sys.argv:
    import clips
    clips.make(R, s, K)
    # 22 December, evening: a real one's hips, chest and head laid under the big moves (osrskit.onto); names, lengths and hits as they were
    from osrskit.onto import onto
    LM = [(a + n, b + n, c + n) for a, b, c in (('leg', 'shin', 'foot'), ('arm', 'fore', 'hand')) for n in 'LR']; way = dict(pelvis='hips', between=['belly'], neck=['pipe1', 'pipe2'], head='head', limbs=LM, stand=30)
    print(onto(R, s, ['slam_warn', 'slam', 'slam_up'], 'chop4', 96, 524 * K, k=.5, late=2, **way)); print(onto(R, s, ['breath_warn', 'breath', 'reblow'], 'gore', 156, 524 * K, k=.6, rock=14, late=2, **way))
    # what the live client taught (22 and 23 December): the signs were too short to answer. The same keys, longer; the blows as quick as they were
    R.longer('gather_warn', 90); R.longer('slam_warn', 150); R.longer('breath_warn', 210)          # three ticks, five, seven
    R.write('clips')
