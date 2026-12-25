"""The Knellkeeper: a bat-eared warden of the burial galleries that is his own bell: it is his back and trunk, and he rings himself with his fist.
Three tiles, own skeleton; idle, walk, attack (clapper), special (the toll), defend, death.
Build: python <kit>/osrs.py build .   (clips.py holds the skeleton and the clips)
Author space (x, up, back); the head points to negative back; +x is its own left."""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import clips

# ---- paints
SKIN, SKIN_D, SKIN_L = h(38, 1, 36), h(38, 1, 32), h(38, 1, 39)
SKIN_X = h(39, 1, 25)                                                    # the dark of hands and feet, a cuff across each limb
BELLY, BELLY_D = h(38, 1, 50), h(38, 1, 50)               # the pale of the belly, the throat and the inside of arms and legs
MUZ, NOSE, PINK, PINK_D = h(38, 1, 46), h(38, 1, 20), h(0, 2, 34), h(0, 2, 26)
SOCKET = h(38, 2, 16)
EYE_D = h(7, 7, 50)
EYE, PUPIL, MOUTH = h(9, 7, 64), h(0, 0, 8), h(0, 4, 14)
CLAW, TOOTH = h(8, 2, 66), h(8, 2, 78)
BRZ, BRZ_D, BRZ_L, GOLD = h(6, 3, 34), h(6, 3, 29), h(6, 3, 34), h(7, 3, 46)
VERD, VERD_L = h(29, 2, 36), h(29, 2, 43)
HOLLOW, HOLLOW_L = h(5, 2, 9), h(5, 2, 14)
IRON, IRON_L, IRON_D = h(0, 0, 24), h(0, 0, 33), h(0, 0, 16)
ROPE, ROPE_D = h(7, 3, 46), h(7, 3, 36)

HORN, HORN_D, HORN_L = h(6, 4, 29), h(6, 4, 14), h(6, 4, 33)
HORN_D2 = h(6, 4, 25)
TILT_, ORIGIN, N = 17, (0., 116, 26), 14
WAVE = [1.0, .97, 1.02, .98, 1.03, .97, 1.02, .97, 1.0, .97, 1.02, .98, 1.02, .97]
DROP_ = [0, 3, -2, 1, 5, 26, 9, 0, 2, 4, 1, 3, 2, 4]          # one bite out of the lip, behind on his right
ARCH = [8, 0, 0, 0, 0, 0, 0, 8, 26, 44, 52, 52, 44, 26]      # and it rises before his knees, so that he can walk
PROFILE = [(-8, 112, 97, 1., 1.), (6, 116, 101, 1., 1.), (22, 101, 89, .8, 1.), (27, 93, 82, .7, 1.), (44, 84, 75, .5, .72), (72, 76, 69, .3, .3), (106, 71, 64, .2), (128, 69, 63, .1), (134, 60, 55, .1), (158, 50, 47, .1), (176, 28, 27, .1)]
INNER = [(4, 97, 83, 1., 1.), (46, 60, 52, 0., .6)]; STEPS = (2, 7); TOPP = 183
R = clips.rig()
s = Skin(); s.glow('body', 0)                                   # one face label: the whole beast can fade in death


# ---- the trunk: horizontal sections from the back (ridge) round the +x side to the front (keel)
def sec(u, b, rx, rz, label, fx=.86):
    return s.cut([(0, u, b + rz), (rx * .62, u, b + rz * .84), (rx, u, b + rz * .16), (rx * fx, u, b - rz * .56), (rx * .46, u, b - rz * .93), (0, u, b - rz)], label)


s.part('body', 'pelvis')
P0 = sec(112, 22, 22, 20, 'pelvis'); P1 = sec(130, 22, 41, 32, 'pelvis'); P2 = sec(150, 16, 36, 29, 'pelvis')
s.part('body', 'waist'); P3 = sec(164, 8, 31, 27, 'waist')
s.part('body', 'chest')
P4 = sec(184, -5, 52, 40, 'chest'); P5 = sec(205, -16, 64, 47, 'chest'); P6 = sec(225, -18, 50, 36, 'chest'); P7 = sec(238, -26, 24, 22, 'chest')
back = [SKIN_D, SKIN_D, SKIN, BELLY_D, BELLY]                   # ridge, upper back, side, front side, front
s.fan(P0, (0, 104, 22), SKIN_D)
s.between(P0, P1, [SKIN_D, SKIN_D, SKIN, BELLY, BELLY], skip=(1, 2))
s.between(P1, P2, [SKIN_D, SKIN_D, SKIN, BELLY, BELLY], skip=(1, 2))
s.between(P2, P3, back); s.between(P3, P4, back)
s.between(P4, P5, back, skip=(1, 2)); s.between(P5, P6, back, skip=(1, 2)); s.between(P6, P7, [SKIN_D, SKIN_D, SKIN, SKIN, SKIN])
s.fan(P7, (0, 246, -24), SKIN_D)


def tones(crest, side, under, n=6):
    def f(k):
        d = min(k, n - k)
        return crest if d == 0 else side if d < n / 2 else under
    return f


# ---- legs: big thigh, pinched knee forward, hock back, long foot
def leg(q, sfx):
    s.part('leg', 'thigh' + sfx)
    o = s.opening(q, [P0, P1, P2], 1, 2)
    path = [((q * 46, 122, 14), 21, 30), ((q * 53, 104, -6), 21, 27), ((q * 55, 88, -24), 13, 16), ((q * 56, 76, -24), 13, 15),
            ((q * 54, 60, 0), 14, 18), ((q * 51, 44, 30), 9, 11), ((q * 51, 34, 30), 9, 10), ((q * 54, 14, 4), 11, 9), ((q * 55, 8, -6), 17, 8)]
    lab = [f'thigh{sfx}'] * 3 + [f'shin{sfx}'] * 3 + [f'foot{sfx}'] * 3
    col = [tones(SKIN_L, SKIN, SKIN_D), tones(SKIN_L, SKIN, SKIN_D), tones(SKIN_D, SKIN_D, SKIN_D), tones(SKIN_L, SKIN, SKIN_D), tones(SKIN_L, SKIN, SKIN_D),
           tones(SKIN_D, SKIN_D, SKIN_D), tones(SKIN_D, SKIN_X, SKIN_X), tones(SKIN_D, SKIN_X, SKIN_X), tones(SKIN_D, SKIN_X, SKIN_X)]
    s.limb(path, lambda i, k: col[min(i, 8)](k), ridge=(0, 0, -1), sides=[6, 6, 5, 5, 5, 4, 4, 4, 5], stagger=False, labels=lab, start=o)
    # three toes and a heel spur, each a pointed finger ending in a claw
    x = q * 55
    s.part('toes', 'foot' + sfx)
    for dx, ln, sp in ((-11, 24, -9), (0, 30, 0), (11, 24, 10)):
        a = s.ring((x + q * dx, 8, -6), 7, 7, 4, axis=(q * sp * .03, -.1, -1), turn=45)
        b = s.ring((x + q * (dx + sp * .7), 7, -6 - ln * .72), 5, 5, 4, axis=(q * sp * .03, -.2, -1), turn=45)
        s.tube([a, b], SKIN_X, close=None); s.cap(a, SKIN_X)
        s.fan(b, (x + q * (dx + sp), 1, -6 - ln - 6), CLAW)


leg(1, 'L'); leg(-1, 'R')


# ---- arms: deltoid, thin elbow, a forearm thicker than the upper arm, a big hand
def arm(q, sfx):
    s.part('arm', 'arm' + sfx)
    o = s.opening(q, [P4, P5, P6], 1, 2)
    path = [((q * 70, 207, -18), 20, 27), ((q * 92, 188, -14), 21, 23), ((q * 110, 160, -10), 12, 13), ((q * 119, 148, -13), 13, 14),
            ((q * 125, 128, -26), 21, 22), ((q * 127, 108, -38), 13, 14), ((q * 128, 97, -43), 11, 11)]
    lab = [f'sh{sfx}', f'arm{sfx}', f'arm{sfx}', f'fore{sfx}', f'fore{sfx}', f'fore{sfx}', f'fore{sfx}']
    inner = lambda out, k: BELLY if k in (2, 3, 4) else out                    # the three planes that face the body
    col = [lambda k: inner(SKIN, k)] * 7
    col[4] = col[5] = col[6] = lambda k: SKIN_X
    return s.limb(path, lambda i, k: col[min(i, 6)](k), ridge=(q, .4, 0), sides=[6] * 7, stagger=False, labels=lab, start=o, end=None)[-1]


WL, WR = arm(1, 'L'), arm(-1, 'R')


def finger(base, mid, tip, r, col=SKIN_X):
    a = s.ring(base, r, r, 4, axis=tuple(np.subtract(mid, base)), turn=45); b = s.ring(mid, r * .75, r * .75, 4, axis=tuple(np.subtract(tip, base)), turn=45)
    s.tube([a, b], col, close=None); s.cap(a, col); s.fan(b, tip, CLAW)


# left hand: open, three long claws and a thumb
s.part('hand', 'handL')
k1 = s.ring((131, 76, -52), 19, 12, 6, axis=(.1, -1, -.45), across=(1, 0, 0))
s.bridge(WL, k1, SKIN_D); s.cap(k1, SKIN_X)
for dx, dz in ((-12, -2), (1, -4), (14, 0)):
    finger((131 + dx, 78, -53 + dz), (132 + dx * 1.25, 58, -63 + dz), (133 + dx * 1.4, 38, -60 + dz), 7)
finger((118, 86, -54), (110, 72, -68), (108, 56, -68), 7)
# right hand: a heavy closed fist, the thing he rings himself with
s.part('hand', 'handR')
f0 = s.ring((-130, 88, -47), 15, 14, 6, axis=(0, -1, -.45), across=(1, 0, 0)); f1 = s.ring((-131, 76, -54), 25, 22, 6, axis=(0, -1, -.45), across=(1, 0, 0)); f2 = s.ring((-133, 54, -64), 23, 21, 6, axis=(0, -1, -.45), across=(1, 0, 0))
s.bridge(WR, f0, SKIN_X); s.tube([f0, f1], SKIN_X, close=None); s.tube([f1, f2], SKIN_X, close=None); s.fan(f2, (-133, 46, -67), SKIN_X)
for dx in (-15, 0, 15):
    a = s.ring((-132 + dx, 74, -74), 8.5, 8, 4, axis=(0, -.5, -1), turn=45); b = s.ring((-132 + dx, 66, -87), 8, 8, 4, axis=(0, -1, -.2), turn=45); c = s.ring((-132 + dx * .9, 50, -82), 7, 7, 4, axis=(0, -1, .5), turn=45)
    s.tube([a, b, c], SKIN_X, close=None); s.cap(a, SKIN_X); s.fan(c, (-132 + dx * .8, 44, -70), CLAW)

s.glow('body', 0)
# ---- head: broad bat face; brow wider than the eye line, short upturned snout, hinged underbite
s.part('head', 'head')
def H(b, rows): return s.cut([(x, u, b) for x, u in rows], 'head')
H0 = H(-46, [(0, 242), (19, 239), (31, 228), (32, 208), (24, 196), (0, 190)])
H1 = H(-74, [(0, 252), (25, 249), (45, 236), (43, 212), (28, 198), (0, 194)])      # the brow, wide: the face hangs in under it
H2 = H(-86, [(0, 236), (13, 236), (21, 229), (22, 211), (19, 199), (0, 196)])      # in a long step, so the eyes look forward
H3 = H(-102, [(0, 226), (9, 225), (16, 219), (20, 209), (18, 200), (0, 197)])
H4 = H(-114, [(0, 222), (9, 221), (13, 216), (13, 208), (10, 202), (0, 200)])
s.fan(H0, (0, 216, -34), SKIN_D)
s.between(H0, H1, [SKIN_D, SKIN, SKIN, SKIN_D, SKIN_D])
s.between(H1, H2, [SKIN, SKIN_D, SKIN_D, SKIN_D, MOUTH], skip=(2,))
s.between(H2, H3, [SKIN_L, SKIN_L, MUZ, MUZ, MOUTH])
s.between(H3, H4, [SKIN_L, MUZ, MUZ, MUZ, MOUTH])
# a turned-up pink nose pad round one middle point
s.fan(H4, (0, 214, -122), [NOSE, NOSE, NOSE, NOSE, MOUTH, MOUTH, NOSE, NOSE, NOSE, NOSE])
for q in (1, -1):
    pass
    # eye: a slanted wedge of the face itself, deep under the brow
    s.part('eye', 'head'); o = s.opening(q, [H1, H2], 2)
    br = s.pts([(q * 38, 230, -81), (q * 24, 222, -86), (q * 26, 214, -85), (q * 39, 220, -80)])
    s.bridge(o, br, SKIN_D)
    s.tri(br[0], br[1], br[2], EYE); s.tri(br[0], br[2], br[3], PUPIL)
    # upper fangs
    s.part('fang', 'head')
    s.teeth([(q * 17, 200, -98), (q * 12, 201, -108)], (q * .1, -1, -.1), [19, 9], TOOTH, wide=.3)
    # ears: tall, cupped, pink inside, swept out past the rim of the bell
    s.part('ear', 'ear' + ('L' if q > 0 else 'R'))
    def er(c, w, t, back_off):
        c = np.array((q * c[0], c[1], c[2]), float); ax = np.array((q * .86, .5, -.1)); ax /= np.linalg.norm(ax)
        up = np.cross(ax, (0, 0, 1.)) * q; up /= np.linalg.norm(up)
        return [s.v(*(c + up * w)), s.v(*(c + up * w * .45 + (0, 0, -t))), s.v(*(c + (0, 0, back_off))), s.v(*(c - up * w * .45 + (0, 0, -t))), s.v(*(c - up * w)), s.v(*(c + (0, 0, t * 2.2 + back_off)))]
    e0 = er((30, 232, -62), 13, 6, 0); e1 = er((60, 250, -74), 22, 4, 4); e2 = er((88, 262, -86), 16, 3, 2)
    if q > 0: s.move(e1[0], x=6, up=-17)                      # the left ear is torn
    for a, b, inner in ((e0, e1, 1), (e1, e2, 0)):
        for k in range(6):
            j = (k + 1) % 6
            c = (PINK if inner else PINK_D) if k in (1, 2) else SKIN if k in (0, 3) else SKIN_D
            s.quad(a[k], a[j], b[j], b[k], c)
    s.cap(e0, SKIN_D)
    s.fan(e2, (q * 120, 284, -94), [SKIN, PINK_D, PINK_D, SKIN, SKIN_D, SKIN_D])
s.part('head', 'head')
for q in (1, -1):
    pass
# the lower jaw: a heavy underbite with two tusks up
s.part('jaw', 'jaw')
J0 = s.cut([(0, 198, -66), (20, 196, -66), (26, 187, -66), (14, 179, -66), (0, 178, -66)], 'jaw')
J1 = s.cut([(0, 192, -92), (19, 193, -92), (24, 183, -92), (13, 175, -92), (0, 173, -92)], 'jaw')
J2 = s.cut([(0, 193, -112), (12, 194, -112), (16, 188, -112), (9, 181, -113), (0, 179, -113)], 'jaw')
s.between(J0, J1, [MOUTH, SKIN, BELLY, BELLY]); s.between(J1, J2, [MOUTH, MUZ, BELLY, BELLY])
s.fan(J0, (0, 188, -60), BELLY); s.fan(J2, (0, 187, -118), [MUZ] * 8)
for q in (1, -1):
    s.teeth([(q * 17, 192, -96), (q * 13, 193, -108)], (q * .15, 1, -.1), [20, 8], TOOTH, wide=.3)

# ---- the neck, out from the shoulders
s.part('neck', 'neck')
FWD = 18
n0 = s.ring((0, 216, -36), 25, 24, 8, axis=(0, .2, -1), across=(1, 0, 0), turn=22.5); n1 = s.ring((0, 214, -52 - FWD * .5), 22, 22, 8, axis=(0, .1, -1), across=(1, 0, 0), turn=22.5)
s.tube([n0, n1], SKIN_D, close=None); s.cap(n0, SKIN_D); s.cap(n1, SKIN_D)
# ---- the bell IS his back and trunk: dome over the shoulders, a flared lip round the hips; head, arms and legs come out of it
s.glow('knell', 0)
s.part('bell', 'bell')
TILT = math.radians(TILT_); A = np.array((0, math.cos(TILT), -math.sin(TILT))); M = np.array(ORIGIN); Zb = np.array((0, math.sin(TILT), math.cos(TILT)))
def ring(hh, rx, rz, wave=0., arch=0.):
    out = []
    for k in range(N):
        t = math.tau * k / N; w = 1 + (WAVE[k] - 1) * wave; c, z = math.cos(t), math.sin(t)      # k 0: his left, N/4: behind, 3N/4: before him
        out.append(s.v(*(M + A * (hh + DROP_[k] * wave + ARCH[k] * arch) + np.array((1., 0, 0)) * c * rx * w + Zb * z * rz * w)))
    return out
OUT = [ring(*p) for p in PROFILE]; INN = [ring(*p) for p in INNER]
for i, (a, b) in enumerate(zip(OUT, OUT[1:])): s.between(a, b, HORN_D if i in STEPS else (lambda k: HORN_L if i < 3 else [HORN, HORN, HORN_D2, HORN, HORN_D2][(k * 3) % 5] if i < 7 else HORN), both=False)
s.fan(OUT[-1], tuple(M + A * TOPP), HORN)
s.between(OUT[0], INN[0], HOLLOW_L, both=False)
for a, b in zip(INN, INN[1:]): s.between(a, b, HOLLOW, both=False)
s.fan(INN[-1], tuple(M + A * 84), HOLLOW)

s.glow('knell', 0)                                              # the shadow stays with the bell
#s.shadow(132, 124, 0)
s.glow(None)
R.pins(s)
print('knit saved', s.knit(('body', 'leg', 'arm'), 1.5))

m = s.finish(R.numbers())
m.even(2, hold=[(6, 4, 14), (38, 1, 50), (39, 1, 25)])
m.save('model.bin')
clips.animate(R, s)
R.write('clips')
