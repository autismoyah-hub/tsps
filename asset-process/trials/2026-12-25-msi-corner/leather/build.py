"""Eelskin: what a fen eel-catcher wears. A coif with a skinned eel's blunt head for its peak and the tail hanging behind,
a jerkin with a pale belly panel and a whole eel slung from hip over shoulder, chaps bound below the knee with willow withies.
Built on the game's coif (1169), snakeskin body (6322) and chaps (6324), so that fit and labels are theirs. Run: osrs.py build."""
import numpy as np
from osrskit.gear import Donor, ladder, horn
from osrskit.sculpt import Skin
from osrskit.colour import hsl

EEL = ladder(10, 2, (8, 11, 15, 20, 26, 32))          # wet eel back
BELLY = ladder(9, 3, (30, 40, 50, 60))                # eel belly
CORD = ladder(6, 3, (40, 52, 64))                     # peeled willow withy
DARK = ladder(8, 3, (6, 9, 12, 16, 20, 24))           # the slung eel's back: a wet black-brown, apart from the jerkin
GOLD = hsl(7, 3, 62)                                  # the yellow eel's belly
EYE, PUPIL = hsl(9, 5, 72), hsl(0, 0, 6)


def eel_tube(s, pts, radii, n=6, belly_i=(0, 1), back=EEL, pale=BELLY[2]):
    """A length of eel: dark on the back, pale on the faces turned to the front."""
    cols = [[pale if i in belly_i else back[(3, 3, 3, 4, 2, 1)[i % 6]] for i in range(n)] for _ in radii[:-1]]
    horn(s, pts, radii[:-1], cols + [back[1]], n)


def peak():
    """The eel's head over the brow (flat, blunt, two eyes on top), and its tail down the back of the coif."""
    s = Skin(); s.part('eelhead', 1, priority=8)
    ring = lambda up, w, h, z: s.pts(((0, up + h, z), (w * .72, up + h * .75, z), (w, up, z), (w * .6, up - h * .55, z), (-w * .6, up - h * .55, z), (-w, up, z), (-w * .72, up + h * .75, z)))
    R = [ring(196, 9, 3.6, -7), ring(196.5, 9.6, 4, -13), ring(196, 7.5, 3.2, -19), ring(194.5, 4.6, 2, -24)]
    for k, (a, b) in enumerate(zip(R, R[1:])):
        for i in range(7):
            j = (i + 1) % 7
            c = [EEL[4], EEL[3], BELLY[1], BELLY[0], BELLY[1], EEL[3], EEL[4]][i]
            s.quad(a[i], a[j], b[j], b[i], c, i % 2)
    s.fan(R[-1], (0, 194, -26), EEL[2]); s.fan(R[0], (0, 197, -3), EEL[3])
    for sd in (1, -1):                                                     # eyes: a pale bead with a black middle, on top of the snout
        a, b, c, d = s.v(sd * 4, 199.6, -17), s.v(sd * 7.4, 198, -16), s.v(sd * 6, 199, -13), s.v(sd * 3.6, 200, -14.5)
        t = s.v(sd * 5.6, 200.8, -15.5)
        for p, q in ((a, b), (b, c), (c, d), (d, a)): s.tri(p, q, t, EYE)
        s.tri(s.v(sd * 5, 200.6, -16.4), s.v(sd * 6.4, 200.2, -15.6), s.v(sd * 5.4, 201.2, -14.8), PUPIL)
    s.part('eeltail', 1, priority=7)
    eel_tube(s, [(0, 197, -2), (0, 195, 8), (0, 183, 12), (1, 170, 14), (4, 159, 16), (8, 151, 17)], [6.5, 6, 4.5, 3.2, 2, .6], 6, belly_i=(5,))
    return s


def sling(sex):
    """One whole eel worn over the left shoulder: its head lies on the right hip, its tail hangs behind."""
    s = Skin(); s.part('sling', 8, priority=9)
    k = 1. if sex == 'm' else .9
    front = -14. if sex == 'm' else -16.
    pts = [(-17 * k, 116, -10), (-13 * k, 121, front), (-3, 131, front - .5), (8 * k, 143, front), (15 * k, 156, -11), (17 * k, 165, -1), (14 * k, 160, 11), (6, 144, 14), (-4, 128, 13), (-9, 116, 12)]
    eel_tube(s, pts, [3.8, 4.8, 4.8, 4.5, 4.1, 3.8, 3.4, 2.7, 1.8, .8], 6, belly_i=(0, 1), back=DARK, pale=GOLD)
    return s


def head(sex):
    d = Donor(1169, sex)
    cloth = d.near(colour_is=lambda h, s, l: h in (8, 42, 0))
    d.ramp(lambda *c: True, EEL[1:5], cloth)
    d.add(peak(), 'own', priority=7)
    return d


def body(sex):
    d = Donor(6322, sex)
    hide = d.near(colour_is=lambda h, s, l: h == 10)
    d.ramp(lambda *c: True, EEL[1:], hide)
    d.ramp(lambda *c: True, BELLY, d.near(x=(0, 7), front=True, up=(104, 150), colour_is=lambda h, s, l: h == 10))   # the pale belly panel
    d.add(sling(sex), 'nearest', priority=9)
    return d


def legs(sex):
    d = Donor(6324, sex)
    d.ramp(lambda *c: True, EEL[1:], d.near(colour_is=lambda h, s, l: h == 10))
    for h in (44, 37, 30):
        d.band((0, h, 0), (0, 1, 0), 3, CORD[1 if h != 37 else 2])
    return d


for sex in 'mf':
    for n, d in (('head', head(sex)), ('body', body(sex)), ('legs', legs(sex))):
        d.save(f'{n}-{sex}.bin')
        if sex == 'm':
            d.delete(d.near(colour_is=lambda h, s, l: h in (4, 5) and s >= 2 and l > 30))   # the wearer's own skin has no place in the bag
            if n == 'head':                                                    # the bag's model is seen tiny on brown: lighter, and the eel's head stands out
                d.ramp(lambda *c: True, ladder(10, 3, (20, 26, 32, 40, 48)), d.near(colour_is=lambda h, s, l: h == 10))
            d.save_inventory(f'{n}-i.bin')
