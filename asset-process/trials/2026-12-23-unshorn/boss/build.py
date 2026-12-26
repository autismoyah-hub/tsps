"""The Unshorn: the white hill in the sheep field, got up. `osrs.py build boss`; LOW=1 makes him shorn, as he is below half health. (x, up, back), head toward -back."""
import math, os, sys, pathlib, random
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from osrskit.sculpt import Skin
from parts import *
from rig_ram import rig, LEGS, BACK
LOW = bool(os.environ.get('LOW')); CAP = os.environ.get('CAP', '1') == '1'
s = Skin(); s.glow('body', 0); R_ = rig(); rnd = random.Random(12)
sin, cos, tau = math.sin, math.cos, math.tau


def wl(z): return 'wC' if z < -105 else 'wM' if z < 15 else 'wL' if z < 130 else 'wP'
def tl(z): return 'chest' if z < -55 else 'mid' if z < 35 else 'loin' if z < 130 else 'pelvis'


if not LOW:
    # ------------------------------------------------------------ the fleece: one skin; a hump over the shoulders, a dip, a broad rump, skirts to the knee; its rows are matted folds of unequal depth
    #     back, ridge, widest, where the skirt ends. A coat in two layers: the upper one hangs over the lower in a step that goes up and down from fold to fold, all of it one skin
    ROWS = [(-276, 548, 140, 322), (-236, 644, 220, 286), (-176, 716, 284, 246), (-104, 716, 306, 232), (-28, 668, 286, 246), (46, 620, 258, 256), (124, 602, 256, 246), (206, 580, 252, 250), (276, 512, 198, 288), (324, 418, 120, 320)]          # one great mass over the shoulders, falling away to the rump
    # Long wool as the game's own shaggy sheep wear it (examples/fleece, craft/creature.md): a curtain that falls straight from the edge of the back, a tone a height, three rows of locks of one face each in the tone above them.
    # The field is the topmost tone: it lies on his back, and its grass hangs over the wool as the wool hangs over itself
    RAW = np.array(ROWS, float); t1 = np.linspace(0, len(RAW) - 1, 15); ROWS = [[float(np.interp(t, np.arange(len(RAW)), RAW[:, c])) for c in range(4)] for t in t1]; N_ = len(ROWS); S = []; W = [W1, W2, W3, W4, LIN]
    for i, (z, top, w, low) in enumerate(ROWS):
        s.part('wool', wl(z)); low -= 6; H_ = top - low; e_ = 0 if i in (0, N_ - 1) else 1; d_ = (17 if i % 2 else -17) * e_; j = (0, 14, -9, 11, -14, 6, 15, -11, 8, -13, 10, -6, 13, -9, 0)[i]
        S.append(s.cut([(0, top + (5 if i % 2 else -4) * e_, z), (w * .60, top - .045 * H_ + j * .5, z), (w * .96, top - .23 * H_ - d_, z + j * .5), (w * 1.03, top - .50 * H_ + d_, z), (w * 1.0, top - .76 * H_ - d_, z + j * .3), (w * .95, low - d_ * .6, z - j * .5), (w * .60, low + 40, z), (0, low + 58, z)], label=wl(z)))
    n_ = len(S[0]); GRASS = lambda i, q: CAP and (1 <= i <= 12 and (q > 0 or i <= 8 or i == 11))          # whole on his left; on the right haunch it was torn off
    for i, (a, b) in enumerate(zip(S, S[1:])):
        s.part('wool', wl((ROWS[i][0] + ROWS[i + 1][0]) / 2))
        def tone(k, i=i):
            q, m_ = (1, k) if k < n_ // 2 else (-1, n_ - 1 - k); g_ = GRASS(i, q)
            if m_ == 0: return TURF2 if g_ or CAP and 1 <= i <= 12 else W[0]
            if m_ == 1: return TURF if g_ and i % 4 != 3 else W[0]
            return (W[0] if i % 3 == 1 else W[1], W[2], W[3], W[4], W[4])[min(m_ - 2, 4)]
        n0_ = len(s.F); s.between(a, b, tone, both=False)
        for q, ks in ((1, (0, 1)), (-1, (n_ - 1, n_ - 2))):          # where the wool comes up through the grass it comes in a point, not in a square: the upper half of that square is grass
            if GRASS(i, q) and i % 4 == 3:
                F2 = [f for f in range(n0_, len(s.F)) if s.C[f] == W[0] and np.sign(np.mean([s.P[v][0] for v in s.F[f]])) == q]; F2 = sorted(F2, key=lambda f: -np.mean([s.P[v][1] for v in s.F[f]])); s.C[F2[0]] = TURF
    s.part('wool', 'wP'); s.fan(S[-1], (0, 340, 346), lambda k: [W[0], W[1], W[1], W[2], W[3], W[4], W[4]][min(k, n_ - 1 - k) % 7]); s.part('wool', 'wC'); s.fan(S[0][::-1], (0, 410, -284), W[2])
    TIPS = []
    for q in (1, -1):
        row = lambda k: [t[k if q > 0 else -k] for t in S]; R1, R2, R3, R4 = row(1), row(2), row(3), row(5)
        def hang(R_, lengths, col, **kw):
            for a, L in enumerate(lengths):          # one at a time: each belongs to the part of the coat it hangs on
                if L: s.part('wool', wl((ROWS[a][0] + ROWS[a + 1][0]) / 2)); TIPS.extend((t, wl(ROWS[a][0])) for t in s.shag(R_[a:a + 2], [L], col[a % len(col)], **kw))
        if CAP:          # the grass over the wool: long over the shoulder, short behind; nothing where the sod is gone
            G2 = [0, 118, 0, 96, 142, 70, 0, 128, 88, 0, 104, 62, 84, 0]; G1 = [0, 0, 104, 0, 0, 0, 120, 0, 0, 96, 0, 0, 0, 0]; hang(R2, [L if GRASS(i, q) and i % 4 != 3 else 0 for i, L in enumerate(G2)], [TURF], out=.16); hang(R1, [L if GRASS(i, q) and i % 4 == 3 else 0 for i, L in enumerate([0, 0, 0, 104, 0, 0, 0, 122, 0, 0, 0, 96, 0, 0])], [TURF], out=.20)
        has = [CAP and GRASS(i, q) and i % 4 != 3 and G2[i] for i in range(14)] if CAP else [0] * 14; hang(R2, [0 if has[i] or i and has[i - 1] and i % 4 != 3 else L for i, L in enumerate([70, 84, 96, 104, 80, 92, 116, 98, 78, 98, 88, 110, 76, 84])], [W[0], W[0], W[1]], out=.13)          # no lock of wool over a blade of grass: it left slivers of green
        hang(R3, [0, 92, 118, 0, 80, 124, 0, 96, 132, 0, 88, 112, 74, 100], [W[1], W[2], W[1]], out=.10)
        hang(R4, [40, 96, 0, 70, 112, 36, 0, 88, 52, 118, 0, 64, 102, 44], [W[2], W[3], W[3]], out=.03, lining=W[4])          # the hem
        side = lambda t: [t[k if q > 0 else -k] for k in range(1, 6)]
        s.part('hem', 'wC'); TIPS.extend((t, 'wC') for t in s.shag(side(S[0]), [66, 88, 74, 92], [W[0], W[1], W[2], W[3]], out=.12)); s.part('hem', 'wP'); TIPS.extend((t, 'wP') for t in s.shag(side(S[-1]), [78, 104, 86, 98], [W[1], W[1], W[2], W[3]], out=.12))
    for t, l in TIPS: s.L[t] = 's' + l[1]          # their tips are joints of their own: they stand up when his wool stands on end
else:
    # ------------------------------------------------------------ shorn: a lean long trunk, withers, ribs, a tucked belly, hips that stand out
    ROWS = [(-262, 432, 74, 270, 350), (-206, 478, 112, 226, 340), (-140, 492, 132, 204, 330), (-66, 470, 128, 206, 330), (14, 452, 118, 228, 334), (90, 456, 104, 262, 350), (150, 474, 122, 270, 372), (212, 462, 126, 268, 366), (268, 420, 86, 296, 352)]
    S = []
    for z, top, w, low, wide in ROWS: s.part('body', tl(z)); S.append(s.cut([(0, top, z), (w * .34, top - 10, z), (w * .80, wide + (top - wide) * .46, z), (w, wide, z), (w * .86, low + (wide - low) * .40, z), (w * .46, low + 8, z), (0, low, z)], label=tl(z)))
    for i, (a, b) in enumerate(zip(S, S[1:])): s.part('body', tl((ROWS[i][0] + ROWS[i + 1][0]) / 2)); s.between(a, b, [C1, C1 if i in (1, 2, 5, 6) else C2, C3 if i in (0, 3, 4, 7) else S0, S1 if i not in (3, 4) else S2, S2, S3], skip=(3, 4) if i in (1, 2) or i in (5, 6) else ())
    s.part('body', 'pelvis'); s.fan(S[-1], (0, 360, 292), S2)
    for q in (1, -1): s.mass((q * 108, 400, -140), up=16, dip=2, part='body'); s.mass((q * 110, 404, 196), up=18, dip=2, part='body'); s.mass((q * 60, 470, 168), up=12, dip=1, part='body')
    # what the shears never reached: rags still in the skin, on the haunches, the withers and under the belly
    for a_, b_ in (((92, 440, 236), (150, 352, 262)), ((108, 420, 176), (152, 340, 180)), ((-92, 440, 236), (-148, 356, 266)), ((40, 494, -150), (74, 516, -96)), ((-44, 492, -120), (-86, 508, -60)), ((14, 206, -110), (18, 150, -84)), ((-20, 208, -40), (-22, 160, -14))): s.spike(a_, b_, col=W2, side=W3, part='body')
    s.part('shears', 'chest')          # and the pair that broke in him: the bow and one blade stand out of the left shoulder
    s.limb([((74, 470, -96), 9, 5), ((118, 540, -84), 17, 5), ((140, 582, -78), 15, 5)], lambda i, k: STEEL if k == 0 else STEEL2, sides=4, stagger=False)
    s.limb([((60, 478, -70), 9, 5), ((88, 530, -40), 17, 5), ((112, 586, -40), 14, 5)], lambda i, k: STEEL if k == 0 else STEEL2, sides=4, stagger=False)
    s.limb([((140, 576, -80), 9, 9), ((166, 628, -84), 9, 9), ((170, 664, -58), 9, 9), ((146, 656, -34), 9, 9), ((110, 580, -40), 9, 9)], lambda i, k: RUST if k == 0 else RUST2, sides=4, stagger=False)

# ---------------------------------------------------------------- four legs, black, long, clean: they come out of the wool like posts
for q, n in ((1, 'L'), (-1, 'R')):
    t3 = lambda a, b, c: lambda i, k: (a if k == 0 else b if k == 1 else c)
    s.part('leg', f'F{n}0'); P = [((q * 112, 306, -164), 44, 62), ((q * 122, 226, -156), 34, 44), ((q * 124, 176, -146), 32, 35), ((q * 122, 150, -148), 25, 29), ((q * 122, 72, -158), 22, 25), ((q * 122, 44, -162), 29, 31), ((q * 122, 28, -172), 24, 27)]
    s.limb(P, t3(B1, B2, B3), ridge=(0, 0, -1), sides=6, stagger=False, labels=[f'F{n}x', f'F{n}0', f'F{n}1', f'F{n}1', f'F{n}1', f'F{n}2', f'F{n}2'], start=s.opening(q, S[1:4], 3, 2) if LOW else None, crest=.22, hollow=.1)
    s.part('leg', f'H{n}0'); P = [((q * 108, 330, 182), 58, 86), ((q * 130, 246, 158), 46, 62), ((q * 130, 176, 218), 32, 40), ((q * 128, 150, 222), 25, 32), ((q * 128, 74, 208), 22, 26), ((q * 128, 44, 202), 29, 31), ((q * 128, 28, 192), 24, 27)]
    s.limb(P, t3(B1, B2, B3), ridge=(0, 0, -1), sides=6, stagger=False, labels=[f'H{n}x', f'H{n}0', f'H{n}1', f'H{n}1', f'H{n}1', f'H{n}2', f'H{n}2'], start=s.opening(q, S[5:8], 3, 2) if LOW else None, crest=.22, hollow=.1)
    for m_, z in (('F', -176), ('H', 188)):          # cloven: two toes, their points a little apart
        for e in (1, -1):
            s.part('hoof', f'{m_}{n}2'); x = q * (122 if m_ == 'F' else 128) + e * 15; a = s.cut([(0, 0, 0)]) if False else None; T = [s.v(x - 13, 34, z + 22, new=True), s.v(x + 13, 34, z + 22, new=True), s.v(x + 12, 36, z - 12, new=True), s.v(x - 12, 36, z - 12, new=True)]; B_ = [s.v(x - 17, 0, z + 28, new=True), s.v(x + 17, 0, z + 28, new=True), s.v(x + 14 + 3 * e, 0, z - 40, new=True), s.v(x - 14 + 3 * e, 0, z - 40, new=True)]
            for k in range(4): s.quad(B_[k], B_[(k + 1) % 4], T[(k + 1) % 4], T[k], HOOF if k == 2 else HOOF2)
            s.quad(*T[::-1], HOOF); s.quad(*B_, HOOF2)

# ---------------------------------------------------------------- neck and the long black face: a ram's, bowed along the nose, narrow at the lips
def hd(rows, label='head', part='head'): s.part(part, label); return s.cut(rows, label=label)


NK = [(0, 474, -246), (48, 464, -246), (86, 404, -240), (74, 332, -236), (40, 296, -236), (0, 286, -236)] if LOW else [(0, 566, -226), (70, 550, -228), (132, 446, -228), (122, 330, -224), (66, 250, -222), (0, 232, -222)]
N = [hd(NK, 'neck', 'neck'), hd([(0, 540, -326), (46, 532, -324), (84, 478, -316), (78, 404, -306), (44, 358, -300), (0, 346, -300)], 'head', 'neck')]
MN = None if LOW else hd([(0, 584, -286), (64, 570, -284), (118, 470, -276), (112, 356, -270), (62, 296, -266), (0, 280, -264)], 'neck', 'neck')
H = [N[1], hd([(0, 562, -362), (50, 554, -362), (90, 504, -358), (84, 430, -350), (50, 372, -344), (0, 360, -344)]), hd([(0, 556, -404), (46, 550, -404), (88, 512, -396), (72, 452, -390), (48, 384, -384), (0, 370, -384)]),
     hd([(0, 534, -430), (36, 528, -430), (60, 496, -424), (66, 446, -416), (46, 384, -410), (0, 370, -410)]), hd([(0, 492, -478), (30, 486, -478), (47, 458, -472), (50, 420, -464), (38, 378, -456), (0, 366, -456)]),
     hd([(0, 434, -522), (30, 428, -522), (43, 404, -518), (44, 380, -510), (32, 358, -504), (0, 350, -502)]), hd([(0, 396, -540), (20, 392, -540), (29, 376, -538), (29, 364, -532), (20, 354, -526), (0, 350, -524)])]
s.part('neck', 'neck'); s.between(N[0], N[1], [C2, S1, S1, S2, S3]) if LOW else (s.between(N[0], MN, [W1, W1, W2, W3, W4]), s.between(MN, N[1], [W1, W2, W2, W3, W4])); s.cap(N[0][::-1], S2 if LOW else W3) if True else None
HC = [[B1, B1, B2, B3, B4], [B1, B1, B2, B3, B4], [B1, B1, B2, B3, B4], [B0, B1, B2, B3, B4], [M3b, B0, M3, B2, B3], [M2, M2, M3, M3, M3]]
s.part('head', 'head')
for a, b, c in zip(H, H[1:], HC): s.between(a, b, c)
s.fan(H[-1], (0, 372, -546), lambda k: M2 if min(k, 9 - k) < 2 else M3)
J_ = [hd(r, 'jaw', 'jaw') for r in ([(0, 372, -400), (44, 378, -400), (40, 346, -394), (0, 326, -388)], [(0, 364, -462), (34, 370, -462), (28, 344, -458), (0, 332, -454)], [(0, 350, -508), (24, 354, -508), (19, 336, -504), (0, 328, -500)])]
for a, b in zip(J_, J_[1:]): s.between(a, b, [MAW, M2 if a is not J_[0] else B2, B3])
s.fan(J_[-1], (0, 334, -520), B3); s.fan(J_[0][::-1], (0, 350, -386), B4)
for q in (1, -1):          # a sheep's eye: pale, the pupil a bar that lies level
    e = np.array((q * 74, 497, -413)); f = np.array((q * .62, .28, -.74)); f /= np.linalg.norm(f); u = np.cross((0, 1, 0), f); u /= np.linalg.norm(u); v = np.cross(f, u); at = lambda a, b: tuple(e + u * a + v * b)
    s.part('eye', 'head'); s.decal([at(-13, -1), at(-5, 5), at(9, 5), at(15, -1), at(5, -8), at(-6, -7)], EYE, tuple(f), lift=3); s.decal([at(-3, 4), at(4, 4), at(4, -6), at(-3, -6)], PUP, tuple(f), lift=4.5)
    s.part('brow', 'head'); W5 = [np.array(at(*u_)) for u_ in ((-30, 4), (-10, 21), (14, 20), (32, 4))]; IN = [s.v(*(w - f * 14)) for w in W5]; OUT = [s.v(*(w + f * o_ - v * d_)) for w, o_, d_ in zip(W5, (4, 15, 14, 3), (5, 9, 9, 5))]; UPP = [s.v(*(w - f * 10 + v * 12)) for w in W5]
    for k in range(3):
        for a1, b1, c1, d1, col in ((UPP[k], UPP[k + 1], OUT[k + 1], OUT[k], B1), (OUT[k], OUT[k + 1], IN[k + 1], IN[k], B4)): s.quad(*((a1, b1, c1, d1) if q > 0 else (d1, c1, b1, a1)), col)
    s.part('nostril', 'head'); s.decal([(q * 12, 398, -541), (q * 24, 396, -540), (q * 28, 382, -540), (q * 16, 380, -542)], PUP, (q * .3, .25, -1), lift=3)
    s.part('ear', f'ear{"L" if q > 0 else "R"}'); s.limb([((q * 80, 480, -354), 17, 10), ((q * 122, 468, -366), 33, 8), ((q * 166, 436, -374), 24, 7), ((q * 192, 412, -376), 6, 4)], lambda i, k: B1 if k == 0 else B2, ridge=(0, 1, 0), sides=6, stagger=False)
# the horns: as thick as his face where they leave it, one turn and a third, ridged; they stand wider than his shoulders
for q in (1, -1):
    s.part('horn', 'head'); n_ = 13; C = []
    for i in range(n_):
        a = i / (n_ - 1); ph = -.52 + a * 7.3; r = 126 - 36 * a; C.append(((q * (40 + 66 * min(1, a * 3.2) + 128 * a ** 1.25), 442 + r * cos(ph) * .98, -296 + r * sin(ph) * 1.04), (46 - 38 * a ** 1.35) * (1.09 if i % 2 else .95), (42 - 34 * a ** 1.35) * (1.09 if i % 2 else .95)))
    s.limb(C, lambda i, k: ((HORN2, HORN3, HORN4) if i < 4 else (HORN, HORN2, HORN3) if i < 8 else (HORN0, HORN, HORN2))[min(k, 2)], ridge=(q, .2, -.2), sides=6, stagger=False, crest=.12, hollow=.04)
# a forelock between the horns: the one place the shears never went, in either form
s.part('lock', 'head')
for a_, b_, w_ in (((-4, 566, -350), (-10, 500, -424), 30), ((22, 562, -344), (40, 514, -400), 22), ((-30, 562, -344), (-46, 520, -394), 22), ((6, 570, -330), (14, 540, -408), 26)): s.lock(a_, b_, w_, (0, .5, -1), W2 if w_ > 24 else W3, thick=11, bend=10)
AHEAD = -62; s.move([i for i, l in enumerate(s.L) if l in ('head', 'jaw', 'earL', 'earR')], back=AHEAD)          # the head stands clear of the wool
s.part('tail', 'tail')
if LOW: s.limb([((0, 420, 256), 26, 20), ((0, 384, 296), 23, 17), ((0, 330, 312), 15, 12)], S1, sides=5, stagger=False)
else: s.limb([((0, 440, 296), 44, 30), ((0, 384, 330), 46, 34), ((0, 306, 338), 26, 20)], lambda i, k: W2 if i < 1 else W3, sides=6, stagger=False)

# the clod he kicks up: unseen until it leaves the ground
s.glow('clod', 250); s.part('clod', 'clod'); C_ = np.array((150., 0., -240.)); rr = random.Random(4)
rows = [[s.v(*(C_ + (cos(a) * r_ * rr.uniform(.8, 1.15), y_, sin(a) * r_ * rr.uniform(.8, 1.15))), new=True) for a in np.arange(7) * tau / 7] for y_, r_ in ((4, 30), (30, 48), (54, 40))]
for (a, b), c in zip(zip(rows, rows[1:]), (lambda k: h(6, 4, 20) if k % 3 else h(6, 4, 16), lambda k: h(6, 4, 24))): s.between(a, b, c, both=False)
s.fan(rows[-1], tuple(C_ + (4, 66, 0)), lambda k: TURF if k % 2 else TURF2); s.fan(rows[0][::-1], tuple(C_ + (0, -6, 0)), h(6, 4, 14)); s.glow(None)
R_.pins(s); m = s.finish(R_.numbers()); name = os.environ.get('OUT') or ('low/model_low.bin' if LOW else 'model.bin'); m.save(name); print(name, len(s.F), 'faces')
if not LOW and os.path.exists('clips.py') and not os.environ.get('NOCLIPS'):
    import clips; clips.animate(R_, s)
if not LOW and os.path.exists('clips.py') and not os.environ.get('NOCLIPS'):          # the same body as he lies asleep, for the hill in the lair (lair/build.py), at the size of the definition
    p = clips.animate.asleep(); num = R_.numbers(); of = {}
    for lab, k in num.items():
        j_ = next((j for j, d in R_.J.items() if lab in d['own']), None)
        if j_: of.setdefault(int(k), j_)
    V, L = m.V, m.L; A = np.stack((V[:, 0], -V[:, 1], V[:, 2]), 1); W_ = A.copy()
    for k in set(L.tolist()):
        if k in of: M, x = R_.frame(p, of[k]); i = L == k; W_[i] = A[i] @ M.T + x
    np.savez('asleep.npz', part=np.array(['wool' if s_.split('.')[0] in ('wC', 'wM', 'wL', 'wP', 'sC', 'sM', 'sL', 'sP', 'tail') else 'other' for s_ in [of.get(int(k), '') for k in L[m.F[:, 0]]]]), P=W_, F=m.F, C=m.C, alpha=np.array(m.d['alpha'] or [0] * len(m.F)), pri=np.array(m.d['priorities'] or [0] * len(m.F)))
if not LOW and not os.environ.get('NOCLIPS'):          # the fleece as he stands, for the moment it comes off him (effects/shear)
    keep = np.array([s_.split('.')[0] in ('wC', 'wM', 'wL', 'wP', 'sC', 'sM', 'sL', 'sP') for s_ in [of.get(int(k), '') for k in L[m.F[:, 0]]]]); np.savez('fleece.npz', P=A, F=m.F[keep], C=np.array(m.C)[keep], J=np.array([of.get(int(k), 'wM').split('.')[0][-1] for k in L]))
