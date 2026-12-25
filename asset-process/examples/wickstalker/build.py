"""Wickstalker: a moor beast that wears on its antlers the lanterns of those it has run down.
Geometry in design units (x, up, back; head toward -back), then shifted and scaled once (K) before the skeleton goes in."""
import math, os
import numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from osrskit.colour import hsl as h
import clips

K, SHIFT = 0.92, 24

HIDE, HIDE_L, HIDE_D = h(5, 3, 21), h(5, 3, 21), h(4, 3, 15)
MOSS, MOSS_D, LICHEN = {'moss': (h(13, 3, 29), h(13, 3, 23), h(15, 2, 42)), 'olive': (h(11, 2, 29), h(11, 2, 23), h(12, 2, 40)),
                        'grey': (h(20, 1, 34), h(20, 1, 27), h(19, 1, 48))}[os.environ.get('COAT', 'olive')]
FACE, FACE_D = h(7, 1, 74), h(7, 2, 58)
EYE, BLACK, NOSE = h(8, 7, 68), h(4, 2, 7), h(2, 1, 13)
MOUTH, TOOTH, CLAW = h(0, 4, 17), h(8, 2, 80), h(7, 1, 52)
HORN, HORN_D, TIP = h(6, 2, 34), h(5, 2, 24), h(7, 2, 60)
IRON, GLASS, GLASS_L, DEAD = h(4, 1, 17), h(6, 7, 54), h(8, 7, 74), h(20, 1, 34)

s = Skin()
s.glow('body', 0)                                   # every face can fade out at the end of the death
def body_glow(): s.glow('body', 0)


def sect(back, rows, label):
    return s.cut([(r[0], r[1], back + (r[2] if len(r) > 2 else 0)) for r in rows], label)


# ------------------------------------------------------------------ trunk
s.part('body', 'chest')
#            ridge        upper          shoulder        side           low            belly          keel
NB = sect(-112, [(0, 200), (20, 195), (35, 177), (41, 150), (33, 123), (19, 107), (0, 101)], 'neck')
S1 = sect(-84, [(0, 232, -3), (30, 224), (63, 197, 2), (75, 156), (57, 115), (27, 91), (0, 85)], 'chest')
S2 = sect(-46, [(0, 240), (35, 232, 2), (72, 201, -3), (81, 152), (61, 105), (29, 83), (0, 77)], 'chest')
MA = sect(-12, [(0, 225, 16), (32, 217, 0), (68, 190, 18), (70, 148, 4), (52, 108), (25, 89), (0, 85)], 'chest')
MB = sect(-4, [(0, 202), (23, 194), (46, 172), (54, 142), (43, 112), (21, 98), (0, 94)], 'loin')
V = sect(24, [(0, 184), (20, 176), (39, 161), (45, 138), (36, 116), (18, 108), (0, 106)], 'loin')
H1 = sect(62, [(0, 181), (27, 174, -3), (52, 153), (59, 130), (46, 106), (22, 95), (0, 93)], 'hip')
H2 = sect(94, [(0, 171), (27, 165), (50, 147, 3), (55, 126), (41, 106), (19, 97), (0, 95)], 'hip')
RU = sect(124, [(0, 143), (15, 139), (30, 129), (34, 114), (26, 100), (12, 94), (0, 92)], 'hip')
coat = [MOSS_D, MOSS, MOSS, HIDE, HIDE, HIDE_D]
bare = [HIDE_L, HIDE, HIDE, HIDE, HIDE_D, HIDE_D]
s.between(NB, S1, coat); s.between(S1, S2, coat, skip=(3, 4)); s.between(S2, MA, coat)
s.between(MA, MB, [MOSS_D, MOSS_D, MOSS_D, HIDE_D, HIDE_D, HIDE_D])
s.between(MB, V, bare); s.between(V, H1, bare); s.between(H1, H2, bare, skip=(3, 4)); s.between(H2, RU, bare)

# ------------------------------------------------------------------ neck and head
s.part('head', 'head')
NK = sect(-128, [(0, 204), (21, 199), (37, 181), (42, 154), (33, 126), (19, 110), (0, 106)], 'neck')
P = sect(-146, [(0, 203), (18, 199), (34, 183), (39, 158), (32, 134), (19, 121), (0, 118)], 'head')
BR = sect(-168, [(0, 199, -2), (22, 198, -5), (43, 178, -3), (43, 154), (31, 135), (17, 124), (0, 121)], 'head')
EY = sect(-180, [(0, 181), (13, 179), (24, 169), (28, 149), (23, 133), (14, 124), (0, 122)], 'head')
MZ = sect(-200, [(0, 171), (10, 168), (18, 158), (21, 143), (18, 130), (11, 124), (0, 122)], 'head')
NO = sect(-226, [(0, 162), (9, 159), (15, 151), (17, 139), (14, 130), (9, 125), (0, 123)], 'head')
s.between(NB, NK, [MOSS_D, MOSS, MOSS, HIDE, HIDE, HIDE_D])
s.between(NK, P, [HIDE_D, HIDE, HIDE, HIDE, HIDE_D, HIDE_D], skip=(1,))
s.between(P, BR, [FACE_D, FACE, HIDE_D, HIDE, HIDE, MOUTH])
s.between(BR, EY, [FACE, FACE, BLACK, FACE_D, HIDE, MOUTH], skip=(2,))
s.between(EY, MZ, [FACE, FACE, FACE, FACE_D, HIDE_D, MOUTH])
s.between(MZ, NO, [FACE, FACE, FACE_D, FACE_D, HIDE_D, MOUTH])
nt = [NOSE, NOSE, FACE_D, HIDE_D, MOUTH, MOUTH]
s.fan(NO, (0, 144, -236), lambda i: nt[min((i - 1) % 12, 11 - (i - 1) % 12)])
for q in (1, -1):
    s.part('eye', 'head')
    o = s.opening(q, [BR, EY], 2)
    rim = s.pts([(q * 35, 175, -172), (q * 24, 167, -179), (q * 28, 153, -178), (q * 39, 161, -171)])
    s.bridge(o, rim, BLACK)
    s.tri(rim[0], rim[1], rim[2], BLACK); s.tri(rim[0], rim[2], rim[3], BLACK)
    s.glow('eyes', 0)                               # the lit eye lies a unit proud of a dark one, and goes out when it dies
    lit = [s.v(s.P[i][0] + q * 1.4, s.P[i][1], s.P[i][2] - 1.8, new=True) for i in rim]
    s.tri(lit[0], lit[1], lit[2], EYE); s.tri(lit[0], lit[2], lit[3], h(6, 7, 50))
    body_glow()
    # brow: a heavy dark shelf over the eye
    s.part('brow', 'head')
    s.blade((q * 14, 180, -186), (q * 50, 191, -154), 11, (q * .4, 1, -.45), HIDE_D, thick=5, belly=.45, bend=3)
    s.part('ear', 'head')
    o = s.opening(q, [NK, P], 1)
    e = s.pts([(q * 34, 199, -133), (q * 45, 192, -129), (q * 46, 182, -139), (q * 37, 186, -144)], label=f'ear{"L" if q > 0 else "R"}')
    s.bridge(o, e, HIDE)
    tip = s.v(q * 68, 203, -104, label=f'ear{"L" if q > 0 else "R"}')
    s.fan(e, tip, [HIDE_L, HIDE, MOUTH, HIDE])
    # upper fangs and a row of side teeth under the lip
    s.part('tooth', 'head')
    for base, pt, r in (((q * 11, 129, -218), (q * 13, 103, -224), 4.5), ((q * 17, 130, -196), (q * 19, 117, -196), 3.5), ((q * 21, 133, -182), (q * 23, 122, -180), 3)):
        a = s.ring(base, r, r, 4, axis=tuple(pt[i] - base[i] for i in range(3))); s.fan(a, pt, TOOTH)

# lower jaw: its own closed piece, hinged under the eye
s.part('jaw', 'jaw')
def jsect(back, rows): return s.cut([(x, u, back) for x, u in rows], 'jaw')
J0 = jsect(-152, [(0, 122), (22, 127), (28, 114), (21, 102), (0, 98)])
J1 = jsect(-182, [(0, 114), (17, 119), (20, 108), (14, 100), (0, 97)])
J2 = jsect(-212, [(0, 111), (13, 118), (15, 109), (11, 101), (0, 99)])
s.between(J0, J1, [MOUTH, HIDE, HIDE_D, FACE_D]); s.between(J1, J2, [MOUTH, HIDE, FACE_D, FACE_D])
s.cap(J0, HIDE_D); s.fan(J2, (0, 108, -222), [MOUTH, HIDE, FACE_D, FACE_D, FACE_D, FACE_D, HIDE, MOUTH])
for q in (1, -1):
    for base, pt, r in (((q * 13, 113, -210), (q * 21, 143, -214), 5.5), ((q * 17, 113, -192), (q * 20, 127, -192), 3.5)):
        a = s.ring(base, r, r, 4, axis=tuple(pt[i] - base[i] for i in range(3))); s.fan(a, pt, TOOTH)

# a bigger head: scaled about the back of the skull
used = {v for i, f in enumerate(s.F) if s.part_of[i] in ('head', 'eye', 'brow', 'ear', 'tooth', 'jaw') for v in f}
for v in used:
    if s.L[v] != 'neck':
        x, u, b = s.P[v]; k = 1.13
        s.P[v] = (round(x * k), round(160 + (u - 160) * k), round(-140 + (b + 140) * k))
s._at = {}; [s._at.setdefault(p, i) for i, p in enumerate(s.P)]

# ------------------------------------------------------------------ tail: a long wet brush
s.part('tail', 'tail1')
t1 = s.ring((0, 128, 138), 12, 14, 6, axis=(0, -.6, 1), label='tail1')
t2 = s.ring((0, 108, 152), 11, 13, 6, axis=(0, -1, .5), turn=30, label='tail2')
t3 = s.ring((0, 78, 160), 19, 20, 6, axis=(0, -1, .1), label='tail2')
t4 = s.ring((0, 58, 160), 14, 15, 6, axis=(0, -1, 0), turn=30, label='tail3')
s.bridge(RU, t1, [HIDE, HIDE_D]); s.tube([t1, t2, t3, t4], [HIDE, HIDE_D, MOSS_D], close=None); s.fan(t4, (0, 26, 152), [MOSS_D, MOSS])

# ------------------------------------------------------------------ legs
def claw(q, base, tip, r, lab):
    s.part('claw', lab); a = s.ring(base, r, r * 1.2, 4, axis=tuple(tip[i] - base[i] for i in range(3)), turn=45); s.fan(a, tip, CLAW)

LEGS = {}
for q, n in ((1, 'L'), (-1, 'R')):
    fu, fl, fp, hu, hl, hp = (f'{a}{n}' for a in ('fu', 'fl', 'fp', 'hu', 'hl', 'hp'))
    s.part('foreleg', fu)
    o = s.opening(q, [S1, S2], 3, 2)
    path = [((q * 68, 142, -63), 27, 39), ((q * 74, 112, -45), 24, 28), ((q * 74, 93, -38), 22, 24), ((q * 74, 68, -55), 29, 30), ((q * 73, 32, -72), 18, 19), ((q * 73, 17, -82), 27, 31), ((q * 73, 1, -82), 29, 36)]
    s.limb(path, lambda i, k: (HIDE_L if k in (0,) else HIDE) if i < 3 else (HIDE_D if i < 5 else HIDE_D), exact=False, ridge=(q * .5, 0, 1), sides=6, labels=[fu, fu, fl, fl, fl, fp, fp], start=o)
    for dx, dz, dy in ((-14, -108, 0), (1, -117, 1), (16, -108, 0)):
        claw(q, (q * 72 + q * dx * .9, 10, -108), (q * 72 + q * dx * 1.15, dy, dz - 14), 5.5, fp)
    s.part('hindleg', hu)
    o = s.opening(q, [H1, H2], 3, 2)
    path = [((q * 55, 114, 80), 25, 37), ((q * 58, 87, 68), 19, 25), ((q * 58, 61, 113), 15, 18), ((q * 58, 47, 122), 15, 16), ((q * 58, 21, 104), 13, 14), ((q * 58, 13, 91), 22, 27), ((q * 58, 1, 91), 24, 32)]
    s.limb(path, lambda i, k: HIDE if i < 2 else HIDE_D, exact=False, ridge=(q * .4, 0, -1), sides=6, labels=[hu, hu, hu, hl, hl, hp, hp], start=o)
    for dx, dz in ((-10, 56), (1, 49), (12, 56)):
        claw(q, (q * 58 + q * dx * .9, 8, 72), (q * 58 + q * dx * 1.1, 0, dz), 4.5, hp)

# ------------------------------------------------------------------ the coat: ragged wet locks, wide at the root and pointed
def tuft(root, tip, wide, face, col=MOSS, edge=None, lab=None, thick=6, bend=4.0):
    s.part('coat', lab); a, e, f = (np.array(v, float) for v in (root, tip, face)); d = e - a; f -= d * (f @ d) / (d @ d); f /= np.linalg.norm(f); q = np.cross(d / np.linalg.norm(d), f); edge = col if edge is None else edge
    ring = lambda c, w, th: [s.v(*(c + q * w)), s.v(*(c + f * th)), s.v(*(c - q * w)), s.v(*(c - f * th * .5))]
    r0, r1 = ring(a, wide, thick), ring(a + d * .5 + f * bend, wide * .62, thick * .8); t = s.v(*e)
    s.cap(r0, col)
    for k in range(4):
        j = (k + 1) % 4; c = edge if k == 1 else col; s.quad(r0[k], r0[j], r1[j], r1[k], c); s.tri(r1[k], r1[j], t, c)

for q, n in ((1, 'L'), (-1, 'R')):
    m = f'mantle{n}'
    # the mantle is the body's own dome; only its edge is ragged. One hem over the shoulder, one lying back over the loin
    side = [(q * 30, 158, -124), (q * 52, 174, -108), (q * 70, 176, -84), (q * 78, 174, -56), (q * 76, 176, -28), (q * 62, 186, -8)]
    s.part('coat', m); s.hem(side, lambda p: (q * .16, -1, .22 + (p[2] + 120) * .003), [46, 66, 54, 72, 50], lambda k: [MOSS, MOSS_D, LICHEN, MOSS, MOSS_D][k], MOUTH, notch=.5, slant=.25)
    back = [(q * 62, 188, -8), (q * 40, 208, -4), (q * 18, 220, -2), (0, 224, -2)]
    s.part('coat', 'chest'); s.hem(back, (q * .1, -.42, 1), [52, 66, 46], lambda k: [MOSS, LICHEN, MOSS_D][k], MOUTH, notch=.5)
    # ruff, cheek, elbow, haunch
    tuft((q * 34, 165, -126), (q * 50, 98, -104), 13, (q, 0, -.4), col=HIDE, edge=HIDE_L, lab='beard')
    tuft((q * 32, 188, -120), (q * 66, 160, -82), 13, (q, .5, -.2), col=MOSS_D, edge=MOSS, lab='beard')
    tuft((q * 33, 146, -160), (q * 50, 112, -134), 10, (q, 0, -.4), col=HIDE, edge=HIDE_L, lab='head', thick=4)
    tuft((q * 73, 108, -38), (q * 80, 68, -10), 10, (q, 0, .1), col=HIDE_D, edge=HIDE, lab=f'fl{n}', thick=4)
    tuft((q * 48, 146, 98), (q * 57, 92, 130), 17, (q, .1, .4), col=HIDE, edge=HIDE_L, lab='hip')
    tuft((q * 27, 164, 104), (q * 34, 122, 152), 14, (q * .6, .5, .6), col=HIDE_D, edge=HIDE, lab='hip')
# a crest over the withers, three sizes
tuft((0, 231, -86), (0, 250, -48), 10, (1, 0, 0), col=MOSS_D, edge=MOSS, lab='chest', thick=12, bend=0)
tuft((0, 234, -62), (0, 258, -12), 11, (1, 0, 0), col=MOSS_D, edge=LICHEN, lab='chest', thick=14, bend=0)
tuft((0, 230, -36), (0, 240, 8), 10, (1, 0, 0), col=MOSS_D, edge=MOSS, lab='chest', thick=12, bend=0)
# beard under the throat and chest
tuft((0, 110, -150), (0, 56, -138), 13, (0, 0, -1), col=HIDE_D, edge=HIDE, lab='beard')
tuft((9, 110, -118), (14, 44, -102), 15, (.2, 0, -1), col=HIDE, edge=HIDE_L, lab='beard')
tuft((-12, 108, -120), (-20, 66, -110), 12, (-.2, 0, -1), col=HIDE_D, edge=HIDE, lab='beard')
tuft((3, 94, -82), (5, 42, -56), 14, (0, -.1, -1), col=HIDE, edge=HIDE_L, lab='beard')

# ------------------------------------------------------------------ antlers: bog oak
s.part('antler', 'head')
def bough(path, w, w2, cols): s.bar(path, w, cols, n=4, w2=w2)
for q in (1, -1):
    base = (q * 17, 188, -156)
    A, B_, C, D = (q * 52, 236, -152), (q * 102, 262, -122), (q * 132, 302, -84), (q * 134, 346, -58)
    bough([base, A, B_], 12.5, 8.5, [HORN_D, HORN])
    bough([B_, C, D], 8.5, 2.5, [HORN, TIP])
    bough([A, (q * 56, 278, -182), (q * 70, 304, -196)], 7, 2, [HORN, TIP])
    bough([B_, (q * 98, 310, -126), (q * 84, 342, -112)], 6.5, 2, [HORN, TIP])
    if q > 0: bough([C, (q * 168, 314, -60), (q * 186, 334, -50)], 5.5, 2, [HORN, TIP])
    else: bough([C, (q * 160, 310, -66)], 6, 4.5, [TIP])          # snapped off short: the one difference

# ------------------------------------------------------------------ lanterns, each from someone else
def lantern(i, hook, w, hh, n, cord, glass, lit=True, belly=1.0):
    lab = f'lamp{i}'; x, u, b = hook; top = u - cord - 9
    body_glow(); s.part('lantern', lab)
    s.bar([(x, u + 4, b), (x, top + 6, b)], 2.2, IRON, n=3, ends=False)
    cap = s.ring((x, top, b), w * 1.25, w * 1.25, n, turn=45, label=lab)
    s.fan(cap, (x, top + 12, b), IRON); s.cap(cap, IRON)
    lo = top - hh
    base_t = s.ring((x, lo, b), w * .98, w * .98, n, turn=45, label=lab)
    base_b = s.ring((x, lo - 7, b), w * .66, w * .66, n, turn=45, label=lab)
    s.between(base_t, base_b, IRON, both=False); s.cap(base_b, IRON); s.cap(base_t, IRON)
    for k in range(n):                                      # the frame: a post at each corner
        a = math.tau * k / n + math.radians(45)
        px = lambda r: (x + r * math.cos(a), 0, b - r * math.sin(a))
        p0, p1 = px(w * 1.16), px(w * 1.04)
        s.bar([(p0[0], top, p0[2]), (p1[0], lo, p1[2])], 2.0, IRON, n=3, ends=False)
    s.bar([(x, lo, b), (x, lo + hh * .45, b)], 2.6, BLACK, n=3)        # the wick, seen when the flame is gone
    if lit: s.glow(f'flame{i}', 0)
    else: body_glow()
    g0 = s.ring((x, top - 2, b), w * .9, w * .9, n, turn=45, label=lab)
    g1 = s.ring((x, top - hh * .55, b), w * .9 * belly, w * .9 * belly, n, turn=45, label=lab)
    g2 = s.ring((x, lo + 1, b), w * .82, w * .82, n, turn=45, label=lab)
    for k in range(n):
        j = (k + 1) % n
        c_hi, c_lo = (glass[0], glass[1])
        s.quad(g0[k], g0[j], g1[j], g1[k], c_hi); s.quad(g1[k], g1[j], g2[j], g2[k], c_lo)
    body_glow()

HOOKS = [(87, 253, -131), (-101, 260, -122), (150, 307, -72), (-62, 290, -188)]
lantern(1, HOOKS[0], 17, 38, 4, 12, (GLASS, GLASS_L))              # a square traveller's lantern
lantern(2, HOOKS[1], 17, 34, 6, 18, (GLASS_L, GLASS), belly=1.1)  # a round one, hung low
lantern(3, HOOKS[2], 11, 24, 4, 14, (GLASS, GLASS_L))              # a child's small one
lantern(4, HOOKS[3], 10, 26, 6, 6, (DEAD, DEAD), lit=False)        # the oldest: dark

s.shadow(108, 186, -20)
s.grain('body', along=(0, -.55, 1), share=.18, step=4, seed=5, only={HIDE})
s.grain('body', along=(0, -.75, 1), share=.24, step=4, seed=8, only={MOSS, MOSS_D})


# ------------------------------------------------------------------ shift and scale once, then the skeleton
def T(p): return (p[0] * K, p[1] * K, (p[2] + SHIFT) * K)
s.P = [tuple(int(round(c)) for c in T(p)) for p in s.P]
s._at = {}; [s._at.setdefault(p, i) for i, p in enumerate(s.P)]

R = Rig('wickstalker')
def J(name, parent, p): R.joint(name, parent, tuple(round(c, 2) for c in T(p)))
J('hip', None, (0, 140, 82)); J('loin', 'hip', (0, 150, 30)); J('chest', 'loin', (0, 158, -8))
J('neck', 'chest', (0, 168, -104)); J('head', 'neck', (0, 164, -140)); J('jaw', 'head', (0, 128, -152))
J('earL', 'head', (38, 192, -136)); J('earR', 'head', (-38, 192, -136))
J('beard', 'neck', (0, 140, -122))
J('mantleL', 'chest', (68, 168, -50)); J('mantleR', 'chest', (-68, 168, -50))
J('tail1', 'hip', (0, 132, 128)); J('tail2', 'tail1', (0, 110, 152)); J('tail3', 'tail2', (0, 62, 160))
for q, n in ((1, 'L'), (-1, 'R')):
    J(f'fu{n}', 'chest', (q * 66, 150, -62)); J(f'fl{n}', f'fu{n}', (q * 72, 100, -40)); J(f'fp{n}', f'fl{n}', (q * 72, 24, -76))
    J(f'hu{n}', 'hip', (q * 52, 130, 82)); J(f'hl{n}', f'hu{n}', (q * 58, 55, 119)); J(f'hp{n}', f'hl{n}', (q * 58, 16, 98))
for i, p in enumerate(HOOKS): J(f'lamp{i + 1}', None, (p[0], p[1] + 4, p[2]))
for i in (1, 2, 3): R.fade(f'flame{i}', [s.glows[f'flame{i}']])
R.fade('body', [s.glows['body']]); R.fade('eyes', [s.glows['eyes']])
FEET = {n: (round(q * 72 * K, 1), 0, round((-86 + SHIFT) * K, 1)) for q, n in ((1, 'L'), (-1, 'R'))}
HIND = {n: (round(q * 58 * K, 1), 0, round((89 + SHIFT) * K, 1)) for q, n in ((1, 'L'), (-1, 'R'))}

R.pins(s); m = s.finish(R.numbers())
m.even(3, hold=[(8, 7, 68), (6, 7, 50), (7, 2, 58), (8, 7, 74), (6, 7, 54)])          # chosen by eye, 22 December: before-after.png
m.save('model.bin')
clips.make(R, s, FEET, HIND, K, SHIFT)
R.write('clips')
