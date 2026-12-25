"""Cliff Filcher: a lean slayer stalker of the salt-lake cliffs that robs you with the hand on the end of its tail.
Two tiles, own skeleton. build.py makes the skin and the rig, clips.py the motion. Run: python kit/osrs.py build ."""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from osrskit.colour import hsl as h

# paints: ink hide (two tones), bone pale (mask, throat, tail hand, claws), rust lining, gold loot
INK, INK2, INK3 = h(43, 3, 27), h(43, 3, 21), h(43, 2, 33)
PALE, PALE2 = h(6, 1, 80), h(6, 2, 66)
HAND, HAND2 = PALE, PALE2
RUST, RUST2 = h(2, 5, 36), h(2, 5, 28)
GOLD, GOLD2, GEM = h(8, 7, 58), h(7, 7, 44), h(0, 7, 44)
EYE, PUPIL, NOSE, MASK = h(9, 7, 72), h(0, 0, 4), h(43, 2, 9), h(43, 3, 14)

s = Skin(); s.glow('body', 0)

LEGX = 38
BANGLE_SIDE = -1                                  # the one named difference: a stolen bangle on this forearm


def C(rows, label): return s.cut(rows, label)


# ---------------- trunk: ridge, upper back, shoulder, widest, low side, belly, keel
def sec(back, top, w, bot, label, hump=0, lean=0):
    hh = top - bot
    return C([(0, top, back + lean), (w * .42, top - 2 + hump, back + lean * .8), (w * .84, top - hh * .2 + hump, back + lean * .4), (w, top - hh * .46, back),
              (w * .84, top - hh * .72, back - lean * .3), (w * .46, bot + hh * .06, back - lean * .6), (0, bot, back - lean)], label)


s.part('body', 'chest')
T0 = sec(-60, 181, 20, 134, 'chest', lean=-3)
T1 = sec(-44, 194, 33, 111, 'chest', hump=3)
T2 = sec(-22, 190, 37, 101, 'chest', hump=3)
T3 = sec(-3, 174, 28, 112, 'chest')
T4 = sec(14, 168, 19, 128, 'loin')
T5 = sec(32, 167, 27, 118, 'pelvis', hump=2)
T6 = sec(56, 163, 26, 116, 'pelvis', hump=2)
T7 = sec(73, 152, 12, 130, 'pelvis')

back = [MASK, INK, INK3, INK, INK2, INK2]                # a dark ridge stripe, a lit flank, shade under
chest = [MASK, INK, INK3, INK, PALE2, PALE]              # the pale breast that shows from the front
s.between(T0, T1, chest)
s.between(T1, T2, chest, skip=(2, 3))
s.between(T2, T3, [MASK, INK, INK3, INK, INK2, PALE2])
s.between(T3, T4, back)
s.part('body', 'loin'); s.between(T4, T5, back)
s.part('body', 'pelvis'); s.between(T5, T6, back, skip=(2, 3)); s.between(T6, T7, back)

# ---------------- neck: an S that carries the head forward and up
s.part('neck', 'neck')
N1 = C([(0, 189, -72), (8, 186, -73), (14, 176, -74), (15, 164, -75), (13, 154, -76), (7, 147, -74), (0, 146, -73)], 'neck')
N2 = C([(0, 201, -84), (7, 199, -85), (11, 191, -86), (12, 181, -87), (10, 172, -89), (6, 166, -89), (0, 165, -89)], 'neck2')
nk = [INK2, INK, INK, INK, PALE2, PALE]
s.between(T0, N1, nk); s.between(N1, N2, nk)

# ---------------- head: poll, brow, eye, muzzle, nose
s.part('head', 'head')
HB = C([(0, 219, -92), (14, 215, -92), (22, 203, -93), (23, 190, -92), (17, 179, -91), (9, 172, -92), (0, 170, -93)], 'head')
HR = C([(0, 222, -109), (15, 219, -110), (25, 207, -112), (21, 195, -111), (15, 185, -110), (8, 179, -110), (0, 178, -110)], 'head')
HE = C([(0, 214, -127), (8, 212, -127), (12, 204, -130), (11, 193, -130), (10, 186, -127), (6, 181, -126), (0, 180, -126)], 'head')
HM = C([(0, 203, -141), (6, 201, -141), (10, 196, -142), (10, 190, -141), (9, 185, -140), (5, 182, -140), (0, 182, -140)], 'head')
HZ = C([(0, 199, -155), (4, 198, -155), (7, 194, -155), (7, 189, -154), (5, 186, -153), (3, 184, -152), (0, 184, -152)], 'head')
s.between(N2, HB, [INK2, INK, INK, INK, PALE2, PALE])
s.between(HB, HR, [INK, INK, MASK, MASK, PALE, PALE])          # one dark bandit band from the nose back to the ear
s.between(HR, HE, [PALE, MASK, MASK, MASK, PALE, PALE], skip=(2,))
s.between(HE, HM, [PALE, PALE, MASK, PALE, PALE, PALE2])
s.between(HM, HZ, [PALE, PALE, PALE, PALE, PALE2, PALE2])
s.fan(HZ, (0, 192, -161), [NOSE, NOSE, NOSE, PALE2, PALE2, PALE2, PALE2, PALE2, PALE2, NOSE, NOSE, NOSE])
for q in (1, -1):
    # eye: two faces of the head's own skin, a slanted wedge under the brow
    s.part('eye', 'head'); o = s.opening(q, [HR, HE], 2)
    br = s.pts([(q * 22, 207, -114), (q * 10, 203, -126), (q * 10, 193, -127), (q * 19, 196, -114)])
    s.bridge(o, br, MASK)
    s.tri(br[0], br[1], br[2], EYE); s.tri(br[0], br[2], br[3], PUPIL)

# upper teeth: two fangs a side hang outside the jaw
for q in (1, -1):
    s.part('teeth', 'head')
    s.teeth([(q * 6, 184, -148), (q * 9, 183, -136), (q * 11, 183, -122)], (q * .25, -1, -.1), [13, 7, 5], PALE, wide=.3, sink=2)

# lower jaw
s.part('jaw', 'jaw')
j1 = s.ring((0, 171, -104), 12, 7, 6, axis=(0, 0, -1), turn=30); j2 = s.ring((0, 172, -127), 9, 6, 6, axis=(0, 0, -1), turn=30); j3 = s.ring((0, 176, -145), 5, 4, 6, axis=(0, 0, -1), turn=30)
s.tube([j1, j2, j3], [INK, INK2], close=None); s.cap(j1, INK2); s.fan(j3, (0, 179, -151), PALE2)
s.paint('jaw', lambda c, n, col: RUST2 if n[1] > .55 else None)

# ears: tall, swept back and out, rust inside; drawn out of the skull
for q, nm in ((1, 'earL'), (-1, 'earR')):
    s.part('ear', nm)
    o = s.hole((q * 16, 214, -93), 10, part='head', sides=6)
    s.limb([((q * 24, 227, -91), 9, 7), ((q * 36, 246, -82), 17, 11), ((q * 46, 264, -72), 11, 8), ((q * 52, 282, -62), 1.5, 1.5)],
           lambda seg, k: RUST if seg in (1, 2, 3) and k in (0, 1, 5) else INK2, ridge=(0, -.15, -1), sides=6, stagger=False, start=o, end='cap', crest=-.35, hollow=0, labels=[nm] * 4)

# ---------------- hands and feet: a flat palm in rings, every digit drawn from its end
def palm(start, W, F, U, rings, fingers, col, claw, label, name, thumb=None, tips=None):
    """W wrist, F forward, U up (both directions); rings [(forward, half width, half height)]; fingers [(path)] in (forward, up, side, radius)."""
    W, F, U = np.array(W, float), np.array(F, float), np.array(U, float)
    F /= np.linalg.norm(F); U -= F * (U @ F); U /= np.linalg.norm(U); S = np.cross(F, U)
    at = lambda f, u, sd: tuple(W + F * f + U * u + S * sd)
    s.part(name, label)
    R = []
    for f, w, hh in rings:
        top = [s.v(*at(f, hh * (1 if abs(t) < .5 else .7), w * t)) for t in (-1, -1 / 3, 1 / 3, 1)]
        bot = [s.v(*at(f, -hh * (1 if abs(t) < .5 else .7), w * t)) for t in (1, 1 / 3, -1 / 3, -1)]
        R.append(top + bot)
    s.bridge(start, R[0], col)
    for i, (a, b) in enumerate(zip(R, R[1:])):
        for k in range(8):
            if thumb and i == 0 and k == 7: continue
            j = (k + 1) % 8; s.quad(a[k], a[j], b[j], b[k], col, k % 2)
    E = R[-1]
    for i, path in enumerate(fingers):
        loop = [E[i], E[i + 1], E[6 - i], E[7 - i]]
        P = [(at(f, u, sd), r, r) for f, u, sd, r in path]
        s.limb(P, lambda seg, k, n=len(P): claw if seg >= n - 1 else col, ridge=tuple(U), sides=4, stagger=False, start=loop, crest=0, hollow=0, labels=[label] * len(P) if not tips else [label] * 2 + [tips] * (len(P) - 2))
    if thumb:
        loop = [R[0][7], R[0][0], R[1][0], R[1][7]]
        P = [(at(f, u, sd), r, r) for f, u, sd, r in thumb]
        s.limb(P, lambda seg, k, n=len(P): claw if seg >= n - 1 else col, ridge=tuple(U), sides=4, stagger=False, start=loop, crest=0, hollow=0, labels=[label] * len(P))


R = Rig('filcher')
J = R.joint
J('pelvis', None, (0, 140, 46)); J('loin', 'pelvis', (0, 142, 20)); J('chest', 'loin', (0, 143, -2))
J('neck', 'chest', (0, 165, -60)); J('neck2', 'neck', (0, 179, -79)); J('head', 'neck2', (0, 192, -93))
J('jaw', 'head', (0, 179, -103)); J('earL', 'head', (19, 217, -94)); J('earR', 'head', (-19, 217, -94))

# ---------------- arms: short, held at the chest like a sneak's
ARMS = []
for q, n in ((1, 'L'), (-1, 'R')):
    a, f, hd = 'arm' + n, 'fore' + n, 'hand' + n
    s.part('arm', a); o = s.opening(q, [T1, T2], 2, 2)
    bang = q == BANGLE_SIDE
    path = [((q * 36, 152, -37), 11, 20), ((q * 47, 133, -27), 11, 13), ((q * 50, 114, -19), 6, 7), ((q * 51, 107, -24), 6, 6),
            ((q * 49, 102, -38), 8, 8), ((q * 44, 93, -57), 9 if bang else 5, 9 if bang else 5), ((q * 42, 90, -64), 9 if bang else 4.5, 9 if bang else 5), ((q * 41, 88, -68), 4.5, 5)]
    lab = [a, a, a, f, f, f, f, hd]

    def col(seg, k, bang=bang):
        side = math.cos(math.tau * k / 6)
        if bang and seg == 6: return GOLD if side > -.3 else GOLD2
        if seg >= 4: return INK2
        return INK if side > -.3 else INK2
    rings = s.limb(path, col, ridge=(q * .7, 0, 1), sides=[7, 6, 6, 6, 6, 6, 6, 6], stagger=False, start=o, end=None, labels=lab, crest=.16, hollow=.08)
    d = lambda sd: [(14, 2, sd * 9, 3.5), (22, -5, sd * 12, 3), (26, -14, sd * 13, 1)]
    palm(rings[-1], (q * 40, 86, -72), (0, -.62, -.8), (0, .8, -.62), [(0, 6, 4), (10, 10, 4)],
         [d(-1), d(0), d(1)], INK2, PALE, hd, 'fore-hand')
    J(a, 'chest', (q * 33, 152, -36)); J(f, a, (q * 50, 110, -20)); J(hd, f, (q * 41, 89, -68))
    ARMS.append((a, f, hd))

# ---------------- legs: a bird's, knee forward, hock back
LEGS = []
for q, n in ((1, 'L'), (-1, 'R')):
    th, sh, ta = 'thigh' + n, 'shin' + n, 'tars' + n
    s.part('leg', th); o = s.opening(q, [T5, T6], 2, 2)
    path = [((q * 30, 137, 45), 13, 27), ((q * 38, 114, 30), 13, 23), ((q * 39, 93, 11), 7.5, 10), ((q * 39, 80, 11), 7, 8.5),
            ((q * 39, 68, 23), 8, 9.5), ((q * 39, 47, 47), 6.5, 7.5), ((q * 39, 35, 52), 6, 7.5), ((q * 39, 18, 41), 5.5, 6), ((q * 39, 10, 34), 7, 7)]
    lab = [th, th, th, sh, sh, sh, ta, ta, ta]

    def col(seg, k):
        side = math.cos(math.tau * k / 6)
        if seg >= 4: return INK2 if side > -.3 else MASK
        return INK if side > -.3 else INK2
    rings = s.limb(path, col, ridge=(0, 0, -1), sides=[8, 7, 6, 6, 6, 5, 5, 5, 6], stagger=False, start=o, end=None, labels=lab, crest=.18, hollow=.08)
    toe = lambda sd: [(16, 0, sd * 13, 4.5), (27, -1, sd * 19, 3.5), (37, -5, sd * 22, 1)]
    palm(rings[-1], (q * 39, 8, 29), (0, -.05, -1), (0, 1, 0), [(0, 8, 6), (9, 12, 5)],
         [toe(-1), [(18, 0, 0, 4.5), (31, -1, 0, 3.5), (42, -5, 0, 1)], toe(1)], MASK, PALE2, ta, 'foot')
    # the hind toe, a spur
    s.part('foot', ta); sp = s.limb([((q * 39, 8, 36), 3.5, 3.5), ((q * 39, 5, 47), 2.5, 2.5), ((q * 39, 1, 53), 1, 1)], [MASK, PALE2], sides=4, stagger=False, labels=[ta] * 3); s.cap(sp[0], MASK)
    J(th, 'pelvis', (q * 31, 136, 44)); J(sh, th, (q * 39, 86, 10)); J(ta, sh, (q * 39, 41, 50))
    LEGS.append(((th, sh, ta), (q * 39, 0, 26), .0 if q > 0 else .5, -1))

# ---------------- the tail: up over the back, a hand on the end
s.part('tail', 'tail1')
tpath = [((0, 141, 88), 12.5, 13.5, 'tail0'), ((3, 135, 107), 11, 12.5, 'tail1'), ((6, 133, 123), 10.5, 11.5, 'tail2'), ((10, 136, 143), 9.5, 10, 'tail2'),
         ((15, 146, 161), 9.5, 10, 'tail3'), ((20, 167, 175), 8.5, 9, 'tail3'), ((25, 197, 182), 8, 8.5, 'tail4'), ((28, 228, 173), 7.5, 7.5, 'tail4'),
         ((30, 251, 151), 6.5, 7, 'tail5'), ((30, 263, 131), 6, 6, 'tail5'), ((30, 266, 118), 6.5, 6.5, 'tail5'),
         ((30, 266, 115), 10, 10, 'tail5'), ((30, 267, 104), 10, 10, 'tail5'), ((30, 267, 101), 6.5, 6.5, 'thand')]


def tcol(seg, k):
    side = math.cos(math.tau * k / 6)
    if seg == 12: return GOLD if side > -.3 else GOLD2          # the bangle at the wrist
    if seg >= 10: return INK2 if seg == 10 else GOLD2 if seg == 11 else HAND2
    if seg in (4, 8, 9): return MASK                         # ringed like a thief's
    return INK if side > -.3 else INK2


tr = s.limb([(p, rx, ry) for p, rx, ry, _ in tpath], tcol, ridge=(0, 1, .2), sides=6, stagger=False, start=T7, end=None, labels=[l for *_, l in tpath], crest=.2, hollow=.06, exact=False)
fing = lambda sd, lift: [(40, 0, sd * 21, 8), (60, 3, sd * 29, 7.5), (70 + 2 * (sd == 0), 16 + lift, sd * 30, 6.5), (66 + 3 * (sd == 0), 29 + lift, sd * 27, 2)]
palm(tr[-1], (30, 266, 98), (0, 0, -1), (0, 1, 0), [(0, 9, 8), (13, 19, 9), (28, 25, 8)],
     [fing(-1, 0), fing(0, 6), fing(1, 0)], HAND, MASK, 'thand', 'tailhand',
     thumb=[(8, 2, 27, 8), (20, 10, 37, 7), (36, 22, 33, 2)], tips='grip')
J('tail0', 'pelvis', (0, 142, 76)); J('tail1', 'tail0', (2, 137, 100)); J('tail2', 'tail1', (6, 133, 119)); J('tail3', 'tail2', (15, 144, 158)); J('tail4', 'tail3', (24, 190, 182))
J('tail5', 'tail4', (30, 244, 160)); J('thand', 'tail5', (30, 267, 101)); J('grip', 'thand', (30, 312, 57)); J('crown', 'thand', (30, 305, 82))
J('coins', None, (30, 250, 60))


# ---------------- the stolen crown, seated in the palm
def crown(c, r, hi, n=8):
    x, u, b = c
    s.part('loot', 'crown')
    ring = lambda rr, y: [s.v(x + rr * math.cos(math.tau * i / n), y, b + rr * math.sin(math.tau * i / n), new=True) for i in range(n)]
    a, t = ring(r * .9, u), ring(r, u + hi)
    ai, ti = ring(r * .72, u + 1), ring(r * .8, u + hi)
    for i in range(n):
        j = (i + 1) % n
        s.quad(a[i], a[j], t[j], t[i], GOLD); s.quad(ai[j], ai[i], ti[i], ti[j], GOLD2)
        s.quad(a[j], a[i], ai[i], ai[j], GOLD2)
    for i in range(0, n, 2):
        j = (i + 1) % n
        ang = math.tau * (i + .5) / n
        tip = s.v(x + r * 1.08 * math.cos(ang), u + hi + 19, b + r * 1.08 * math.sin(ang), new=True)
        s.tri(t[i], t[j], tip, GOLD); s.tri(t[j], ti[j], tip, GOLD2); s.tri(ti[j], ti[i], tip, GOLD2); s.tri(ti[i], t[i], tip, GOLD2)
        k = (j + 1) % n
        s.quad(t[j], t[k], ti[k], ti[j], GOLD)
    for i in (1, 5):                                              # two red stones
        ang = math.tau * (i + .5) / n
        o = lambda da, y: (x + r * 1.05 * math.cos(ang + da), y, b + r * 1.05 * math.sin(ang + da))
        s.decal([o(-.2, u + hi * .5), o(0, u + 2), o(.2, u + hi * .5), o(0, u + hi - 1)], GEM, (math.cos(ang), 0, math.sin(ang)))


crown((30, 278, 66), 23, 19)

# the take: a fistful of coins that is not there until it has been snatched
s.glow('coins', 250)
s.part('coins', 'coins')
for cx, cu, cb, tilt in ((22, 268, 52, .5), (40, 276, 62, -.6), (31, 286, 50, .1), (24, 282, 70, -.2), (42, 262, 46, .7)):
    cx, cu, cb = 30 + (cx - 30) * 1.7, 274 + (cu - 274) * 1.7, 60 + (cb - 60) * 1.7
    a = [s.v(cx + 13 * math.cos(math.tau * i / 6), cu + 13 * math.sin(math.tau * i / 6) * math.cos(tilt), cb + 13 * math.sin(math.tau * i / 6) * math.sin(tilt), new=True) for i in range(6)]
    front, back = s.v(cx, cu - 3 * math.sin(tilt), cb + 3 * math.cos(tilt), new=True), s.v(cx, cu + 3 * math.sin(tilt), cb - 3 * math.cos(tilt), new=True)
    for i in range(6): s.tri(a[i - 1], a[i], front, GOLD); s.tri(a[i], a[i - 1], back, GOLD)
s.glow('body', 0)

print('knit', s.knit(('body', 'neck', 'arm', 'leg', 'tail'), 1.5))
# the head stands an eighth bigger than it was cut: the face has to read at play size
for i, lab in enumerate(s.L):
    if lab in ('head', 'jaw', 'earL', 'earR'):
        x, u, b = s.P[i]; s.move([i], x=x * .12, up=(u - 190) * .12, back=(b + 93) * .12)
def turnabout(labels, piv, deg):
    c, sn = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    for i, lab in enumerate(s.L):
        if lab in labels:
            x, u, b = s.P[i]; du, db = u - piv[0], b - piv[1]
            s.move([i], up=du * c - db * sn - du, back=du * sn + db * c - db)
turnabout(('thand', 'grip', 'crown'), (267, 101), 45)
turnabout(('crown',), (299, 83), -28)
# tones by form: ridge dark, shoulder and haunch lit as whole masses, shade below
def mass(c, n, col):
    x, u, b = c
    if col not in (INK, INK2, INK3, MASK): return None
    out = n[0] * (1 if x >= 0 else -1)
    if n[1] > .7 and abs(x) < 16: return MASK
    if ((-50 < b < -16) or (30 < b < 64)) and u > 112 and out > .45: return INK3
    if n[1] < -.35: return INK2
    return INK
s.paint(('body', 'neck'), mass)
def limbs(c, n, col):
    x, u, b = c
    if col not in (INK, INK2, INK3, MASK): return None
    out = n[0] * (1 if x >= 0 else -1)
    if u > 92 and out > .2: return INK3
    if u < 72: return INK2
    return INK
s.paint(('leg', 'arm'), limbs)
# a thief's hands: bigger than the arm that carries them
for q, n in ((1, 'L'), (-1, 'R')):
    w = (q * 41, 89, -68)
    for i, lab in enumerate(s.L):
        x, u, b = s.P[i]
        if lab == 'hand' + n: s.move([i], x=(x - w[0]) * 0.350000, up=(u - w[1]) * 0.350000, back=(b - w[2]) * 0.350000)
        elif lab == 'fore' + n and 86 < u < 112 and b > -70:
            s.move([i], x=(x - q * 48) * 0.350000, back=(b + 40) * 0.350000 * .3)
s.shadow(62, 105, 14)
R.pins(s)
m = s.finish(R.numbers())
m.even(3, hold=[(43, 3, 14)])          # chosen by eye, 22 December: before-after.png
m.save('model.bin')

exec(open('clips.py', encoding='utf8').read()) if __import__('os').path.exists('clips.py') else None
