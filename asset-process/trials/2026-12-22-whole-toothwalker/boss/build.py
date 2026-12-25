"""The Toothwalker: a beast so old on his headland that his two tusks reached the ground, and he walks on them.
One welded skin (trunk, neck, head, hind legs, tail); the tusks, the lower jaw and his few small teeth are their own pieces.
Author space (x, up, back), head toward -back. `python osrs.py build boss`; LOW=1 makes the form worn below half health."""
import math, os, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from osrskit.sculpt import Skin
from parts import *

LOW = bool(os.environ.get('LOW'))
s = Skin(); s.glow('body', 0)

# ---------------------------------------------------------------- trunk to snout: sections (back, up, half width, up radius, down radius, label)
# half a profile from the ridge (0) to the keel (180): a flat back, a full shoulder, a flank that turns under, a flat belly
PROF = [(0, .97), (30, 1.02), (62, 1.0), (96, 1.04), (124, 1.0), (152, .93), (180, .9)]


def sec(back, up, rx, ry0, ry1, label, lean=0., prof=PROF):
    s.part('body', label); half = []
    for t, k in prof:
        a = math.radians(t); ry = ry0 if t < 90 else ry1
        half.append((rx * k * math.sin(a), up + ry * k * math.cos(a), back + lean * math.cos(a)))
    return s.cut(half, label=label)


#   the rump is small and low; the hump stands over the shoulders; two heavy folds of old skin behind the head
S = [sec(238, 232, 30, 24, 22, 'pelvis'),
     sec(196, 246, 80, 58, 56, 'pelvis'),
     sec(140, 268, 112, 88, 80, 'pelvis', lean=-6),
     sec(80, 288, 116, 108, 92, 'loin'),
     sec(22, 330, 158, 150, 122, 'mid', lean=8),
     sec(-42, 368, 170, 176, 136, 'chest', lean=14),
     sec(-84, 372, 150, 150, 130, 'wither', lean=18),
     sec(-93, 368, 124, 122, 112, 'neck', lean=18),          # the valley of the fold
     sec(-112, 366, 144, 126, 120, 'neck', lean=16),         # one heavy fold of old skin
     sec(-126, 362, 108, 92, 96, 'neck', lean=12),
     sec(-146, 362, 118, 94, 90, 'nape', lean=8),            # the back of the skull
     sec(-182, 350, 112, 90, 66, 'head', lean=4),            # the brow: wider than what is under it
     sec(-196, 334, 94, 70, 52, 'head'),                     # the step under the brow, where the eye sits
     sec(-224, 316, 104, 58, 46, 'head', lean=-4),           # the muzzle pads, swelling again
     sec(-256, 302, 80, 48, 38, 'head', lean=-8),
     sec(-270, 294, 44, 26, 24, 'head', lean=-6)]
# paint by strip, ridge to keel: a darker saddle, the hide, a pale belly with its border along the body
SADDLE = os.environ.get('LOWER', LOWER_DEFAULT) == '1'
trunk = [BACK, BACK, HIDE, HIDE, BELLY, BELLY]
for i, (A, B) in enumerate(zip(S, S[1:])):
    if i in (1, 2): s.between(A, B, trunk, skip=(3, 4))       # the hind legs grow out of here
    elif i == 6: s.between(A, B, [BACK, BACK, FOLD, FOLD, BELLY, BELLY])
    elif i == 8: s.between(A, B, [BACK, BACK, FOLD, FOLD, BELLY, BELLY])
    elif i == 10: s.between(A, B, [BACK, BACK, HIDE, HIDE, BELLY, BELLY])
    elif i == 11: s.between(A, B, [BACK, FOLD, FOLD, HIDE, MUZZLE2, MUZZLE2])      # shade under the brow
    elif i == 12: s.between(A, B, [HIDE, HIDE, HIDE, MUZZLE, MUZZLE, MUZZLE2], skip=(1,))
    elif i == 13: s.between(A, B, [MUZZLE, MUZZLE, MUZZLE, MUZZLE, MUZZLE, MUZZLE2])
    elif i == 14: s.between(A, B, [MUZZLE2, MUZZLE, MUZZLE, MUZZLE, MUZZLE2, MUZZLE2])
    else: s.between(A, B, trunk)
s.fan(S[-1], (0, 292, -276), MUZZLE2)
s.fan(S[0][::-1], (0, 224, 252), HIDE)

# eyes: round, pale round a black pupil, set in the step under the brow (nobody of ours has had these: no slits)
for q in (1, -1):
    s.part('eye', 'head')
    o = s.opening(q, [S[12], S[13]], 1)
    c = np.mean([s.P[i] for i in o], 0); n = np.array((q * .83, .42, -.37)); n /= np.linalg.norm(n)
    u = np.cross(n, (0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(u, n)
    rim = [s.v(*(c + n * 4 + u * 15 * math.cos(a) + w * 13 * math.sin(a))) for a in np.arange(8) * math.tau / 8]
    s.bridge(o, rim, FOLD)
    iris = [s.v(*(c + n * 9 + u * 9 * math.cos(a) + w * 8 * math.sin(a))) for a in np.arange(6) * math.tau / 6]
    s.bridge(rim, iris, EYE); s.fan(iris, tuple(c + n * 12), PUPIL)

# nostrils: two dark slits high on the muzzle
for q in (1, -1):
    s.part('nostril', 'head')
    s.decal([(q * 16, 353, -240), (q * 36, 348, -236), (q * 28, 340, -258), (q * 18, 343, -258)], DARK, (0, .8, -.6), lift=3)

# ---------------------------------------------------------------- tail: a short flat flap
s.part('tail', 'tail')
t1 = s.ring((0, 232, 240), 26, 18, 6, axis=(0, -.5, 1)); t2 = s.ring((0, 196, 274), 40, 10, 6, axis=(0, -.8, .6))
s.tube([t1, t2], HIDE, close=None); s.fan(t2, (0, 168, 286), BACK); s.fan(t1[::-1], (0, 236, 226), HIDE)

# ---------------------------------------------------------------- hind legs: short and very thick, a flat three-nailed foot
for q, n in ((1, 'L'), (-1, 'R')):
    s.part('hind', f'H{n}0'); o = s.opening(q, S[1:4], 3, 2)

    def col(seg, k, n=0):
        return HIDE if seg < 3 else BACK
    path = [((q * 128, 236, 122), 58, 84), ((q * 170, 170, 88), 58, 66, 9), ((q * 162, 124, 76), 40, 46), ((q * 156, 72, 144), 30, 36), ((q * 158, 40, 138), 36, 40)]
    R = s.limb(path, col, ridge=(0, 0, 1), sides=[8, 7, 6, 6, 6], stagger=False, labels=[f'H{n}x', f'H{n}0', f'H{n}1', f'H{n}1', f'H{n}2'], start=o, end=None, crest=.12, hollow=.06)
    s.part('foot', f'H{n}2')
    a = s.ring((q * 160, 18, 126), 52, 60, 6, turn=30); z = s.ring((q * 162, 1, 120), 60, 72, 6, turn=30)
    s.bridge(R[-1], a, FOLD); s.tube([a, z], FOLD, close=None); s.cap(z, DARK)
    for dx in (-28, 0, 28):
        s.part('nail', f'H{n}2')
        root = s.ring((q * 162 + dx * 1.15, 13, 54 + abs(dx) * .35), 13, 11, 4, axis=(0, 0, -1)); s.fan(root, (q * 162 + dx * 1.45, 1, 25 + abs(dx) * .6), NAIL); s.fan(root[::-1], (q * 162 + dx, 18, 70), NAIL)

# ---------------------------------------------------------------- the lower jaw: its own piece, short, between the two great teeth
s.part('jaw', 'jaw')


def jawsec(back, up, rx, ry, col):
    return s.cut([(0, up + ry * .3, back), (rx * .72, up + ry, back), (rx, up, back), (rx * .7, up - ry * .85, back), (0, up - ry, back)], label='jaw')


J = [jawsec(-138, 268, 52, 30, 0), jawsec(-196, 240, 56, 24, 0), jawsec(-246, 228, 38, 18, 0)]
s.between(J[0], J[1], [MAW, FOLD, BELLY, BELLY]); s.between(J[1], J[2], [MAW, MUZZLE2, BELLY, BELLY])
s.fan(J[2], (0, 228, -262), MUZZLE2); s.fan(J[0][::-1], (0, 266, -116), FOLD)
# his small teeth: unequal pegs along the front of the jaw
for x, back, hh, lean in ((-36, -226, 24, -6), (-14, -250, 36, -2), (10, -252, 27, 3), (33, -228, 40, 7)):
    s.part('teeth', 'jaw'); b = s.ring((x, 243, back), 10, 9, 4); s.fan(b, (x + lean, 243 + hh, back - 4), IVORY); s.fan(b[::-1], (x, 236, back), IVORY2)
# the roof of the mouth, seen when the jaw drops
s.part('mouth', 'head')
s.decal([(-58, 280, -140), (-64, 272, -200), (-40, 268, -244), (40, 268, -244), (64, 272, -200), (58, 280, -140)], MAW, (0, -1, 0), lift=2)
# the upper lip is two pads: a dark parting down the middle
s.part('lip', 'head'); s.decal([(-2, 340, -262), (3, 340, -262), (7, 300, -278), (2, 270, -268), (-3, 270, -268), (-8, 300, -278)], DARK, (0, .2, -1), lift=4)

# ---------------------------------------------------------------- THE TEETH HE WALKS ON
# (point, half width, half depth): out of the lips, outward, straight down, the worn point turned in. Not quite a pair.
TUSK = {1: [((52, 296, -228), 34, 34), ((92, 250, -268), 39, 40), ((122, 170, -288), 32, 34), ((126, 88, -278), 26, 27), ((114, 36, -252), 19, 20), ((100, 4, -222), 8, 9)],
        -1: [((-52, 296, -228), 34, 34), ((-90, 252, -266), 39, 40), ((-116, 172, -284), 33, 35), ((-122, 90, -272), 27, 28), ((-112, 36, -244), 20, 22), ((-102, 4, -210), 9, 11)]}
for q, n in ((1, 'L'), (-1, 'R')):
    path = TUSK[q]; label = f'tusk{n}'
    s.part('tusk', label)
    R = s.limb(path, lambda seg, k: [STAIN, IVORY2, IVORY, IVORY, IVORY, IVORY2][min(5, seg)], ridge=(0, 0, -1), sides=[7, 7, 6, 6, 5, 4], stagger=False, end=None, crest=.14, hollow=.05)
    tip = (q * (88 if q > 0 else 93), 0, -196 if q > 0 else -188)
    s.fan(R[-1], tip, IVORY2); s.fan(R[0][::-1], (q * 40, 316, -200), STAIN)
    # the gum round the root
    s.part('gum', 'head')
    a = s.ring((q * 54, 302, -222), 44, 44, 7, axis=(q * .55, -.65, -.52)); b = s.ring((q * 74, 279, -243), 46, 46, 7, axis=(q * .55, -.65, -.52)); c = s.ring((q * 78, 272, -250), 38, 39, 7, axis=(q * .55, -.65, -.52))
    s.tube([a, b, c], [GUM, GUM], close=None)

# ---------------------------------------------------------------- below half health: what he has kept shut all this time
if LOW:
    # the throat: a great coral sac that hangs out under the jaw, and a ring of little teeth round a gullet nobody has seen
    s.part('sac', 'sac')
    rows = [((0, 270, -58), 96, 44), ((0, 214, -50), 182, 78), ((0, 142, -54), 170, 92), ((0, 82, -54), 88, 56)]
    R = []
    for i, (c, rx, rz) in enumerate(rows):
        R.append(s.ring(c, rx, rz, 12, turn=i * 3, shape=lambda k, a: (1., 1.) if k % 2 else (.86, .86)))       # pleats: a throat that has been folded up a long while
    for a, b in zip(R, R[1:]): s.between(a, b, lambda k: SAC if k % 2 else SAC2, both=False)
    s.fan(R[-1], (0, 60, -52), SAC2); s.fan(R[0][::-1], (0, 286, -58), SAC2)
    # the maw: a second row of small teeth round the dark, hung on the dropped jaw and the roof
    s.part('fang', 'head')
    for x, back, hh in ((-46, -214, 30), (-24, -238, 22), (2, -244, 34), (27, -236, 24), (48, -212, 30)):
        b = s.ring((x, 276, back), 8, 8, 4); s.fan(b, (x * 1.05, 276 - hh, back - 3), IVORY); s.fan(b[::-1], (x, 282, back), IVORY2)

from rig_toothwalker import rig
if os.environ.get('HALVE', HALVE_DEFAULT) == '1': s.halve(62, .7, spare=('eye', 'lip', 'teeth', 'tusk', 'nail', 'nostril', 'gum', 'mouth'))

# ---- the hide: a lit, a side and a shaded tone laid by which way each face looks, creases that go round him, and the pores of his lip
PAINT = os.environ.get('PAINT', PAINT_DEFAULT)
TONES = PAINTS[PAINT]
LIT, MID, SHD, BEL, BEL2 = TONES
HIDES = {HIDE, BACK, FOLD}
import random as _rnd
_r = _rnd.Random(5)


def by_plane(c, n, col):
    if col == BELLY: return BEL if n[1] > -.55 else BEL2
    if col not in HIDES: return None
    if col == FOLD: return SHD
    y = n[1]
    # countershading: one second big field, from the throat along the flank to the inside of the legs, its border a line along him
    if os.environ.get('TWO', TWO_DEFAULT) == '1' and c[1] < 300 - .22 * c[2] and y < .42: return BEL if y > -.6 else BEL2
    return LIT if y > .62 else MID if y > -.05 else SHD


if os.environ.get('PLANES', '0') == '1': s.paint(('body', 'hind', 'foot', 'tail', 'jaw'), by_plane)
else:
    # clean fields along the form: a dark saddle, the hide, a paler flank, the pale belly; borders lie on edges of the sections
    s.paint(None, lambda c, n, col: {BACK: SHD, HIDE: MID, FOLD: SHD, BELLY: BEL}.get(col))
for q in (1, -1):
    s.part('pore', 'head')
    for x_, u_, b_ in ((30, 322, -262), (48, 312, -256), (34, 303, -268), (58, 300, -246), (46, 292, -262), (66, 316, -238), (24, 292, -270)):
        s.decal([(q * x_ - 3, u_, b_), (q * x_, u_ + 4, b_ - 1), (q * x_ + 3, u_, b_), (q * x_, u_ - 3, b_)], PORE, (q * .3, .15, -1), lift=4)

# ---- what an old sea beast carries in its own skin: a ridge of horny knobs down the back (no two alike), a crust of barnacles on one shoulder, stiff bristles on the lip
def knob(base, tip, r, col, col2, label, n=5):
    s.part('knob', label)
    base, tip = np.array(base, float), np.array(tip, float); w = tip - base; w /= np.linalg.norm(w)
    ring = s.ring(tuple(base - w * 6), r, r * 1.25, n, axis=tuple(w), across=(1, 0, 0))
    mid = s.ring(tuple(base + (tip - base) * .45), r * .62, r * .8, n, axis=tuple(w), across=(1, 0, 0), turn=18)
    s.between(ring, mid, col, both=False); s.fan(mid, tuple(tip), col2)


def top_of(back, labels=None):
    """the highest point of the skin on the middle line near this back"""
    best = max((p for p in s.P if abs(p[0]) < 14 and abs(p[2] - back) < 22), key=lambda p: p[1], default=None)
    return best


for back_, high, r_, lab in [] if os.environ.get('KNOBS', '0') != '1' else ((-108, 26, 20, 'neck'), (-62, 46, 30, 'wither'), (-12, 62, 34, 'chest'), (34, 38, 26, 'mid'), (84, 28, 22, 'loin'), (142, 18, 16, 'pelvis'), (192, 12, 12, 'pelvis')):
    p_ = top_of(back_)
    if p_: knob((0, p_[1] - 4, p_[2]), (0, p_[1] + high, p_[2] + high * .55), r_, HORN2, HORN, lab)
# barnacles: little open cones in a clump, on his left shoulder and nowhere else
for x_, u_, b_, r_ in [] if os.environ.get('KNOBS', '0') != '1' else ((96, 462, -52, 17), (120, 440, -30, 12), (104, 446, -10, 9), (80, 486, -30, 11), (132, 418, -58, 14), (112, 470, -74, 8)):
    # stand it on the skin: the nearest point of the surface
    near = min(range(len(s.P)), key=lambda i: sum((a_ - b__) ** 2 for a_, b__ in zip(s.P[i], (x_, u_, b_))) if s.L[i] in ('chest', 'wither', 'mid') else 1e12)
    p_ = np.array(s.P[near], float); nrm = p_ - np.array((0, 340, p_[2])); nrm /= np.linalg.norm(nrm)
    s.part('barnacle', s.L[near])
    ring = s.ring(tuple(p_ - nrm * 5), r_, r_, 6, axis=tuple(nrm)); lip = s.ring(tuple(p_ + nrm * r_ * .9), r_ * .52, r_ * .52, 6, axis=tuple(nrm), turn=20)
    s.between(ring, lip, SHELL, both=False); s.fan(lip, tuple(p_ + nrm * r_ * .45), PIT)
for q in (1, -1):
    for x_, u_, b_, ln in ((22, 318, -270, 18), (44, 326, -258, 22), (62, 312, -244, 24), (38, 300, -272, 16), (60, 294, -250, 20), (20, 292, -278, 14)):
        s.part('bristle', 'head'); ring = s.ring((q * x_, u_, b_ + 6), 4, 4, 3, axis=(q * .4, -.3, -1)); s.fan(ring, (q * (x_ + ln * .55), u_ - ln * .5, b_ - ln * .6), BRISTLE); s.fan(ring[::-1], (q * x_, u_, b_ + 10), BRISTLE)
R_ = rig()
if LOW:
    # he wears his jaw hanging: the lower jaw and its teeth stand open at rest
    from osrskit.rig import rot
    piv = np.array(R_.pivot_of('jaw'), float); M = rot(-44, 0, 0)
    for i, lab in enumerate(list(s.L)):
        if lab == 'jaw':
            p0 = np.array(s.P[i], float); d = M @ (p0 - piv) + piv - p0
            s.move([i], x=d[0], up=d[1], back=d[2])
R_.pins(s)
m = s.finish(R_.numbers())
name = ('model_low.bin' if LOW else 'model.bin') if 'OUT' not in os.environ else os.environ['OUT']
m.save(name)
if not LOW and not os.environ.get('NOCLIPS') and 'OUT' not in os.environ:
    from clips import clips
    clips(R_, s)
