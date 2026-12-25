"""B: the moth mage. Hood with feathered antennae, a pale wing mantle with eye spots down the back."""
import sys; sys.path.insert(0, '..')
from common import *
BODY = ladder(20, 3, (36, 48, 60, 74)); FUR = ladder(8, 2, (60, 76, 92, 108)); EYE = hsl(50, 4, 40); DARK = hsl(20, 2, 18)

def hood():
    s = Skin(); s.part('hood', 1)
    R = lathe(s, [(166, 9, 10, -4), (176, 12, 13, -4), (188, 13, 14, -5), (197, 9, 11, -4)], 10, [BODY[1], BODY[2], BODY[3]]); s.fan(R[-1], (0, 201, -2), BODY[2])
    for sd in (1, -1):
        a = lathe
        s.lock((sd * 5, 196, -12), (sd * 27, 224, -6), 8, (0, 0, -1), FUR[2], FUR[0])
    return s

def wing():
    s = Skin(); s.part('wing', 8)
    rows = [(162, 4, 14), (148, 2, 28), (126, 3, 32), (108, 7, 22), (84, 12, 24), (66, 17, 20)]
    R = [s.pts(((a, h, 12 + (162 - h) * .09), ((a + e) / 2, h, 15 + (162 - h) * .1), (e, h, 11 + (162 - h) * .07))) for h, a, e in rows]
    for i, (p, q) in enumerate(zip(R, R[1:])):
        s.quad(p[0], p[1], q[1], q[0], EYE if i == 2 else BODY[2], 0); s.quad(p[1], p[2], q[2], q[1], BODY[3], 1)
    return s

for sex in 'mf':
    h = Donor(21018, sex).clear(); h.add(hood(), 'own', priority=6)
    if sex == 'f': fem_head(h)
    b = Donor(21021, sex); b.paint(b.near(), BODY[1]); b.paint(b.near(up=(147, 180)), FUR[2])
    b.add(wing(), 'own', priority=3, mirror=True, lining=(DARK, 0), tag='wing')
    l = Donor(26245, sex); l.paint(l.near(), BODY[1]); l.paint(l.near(up=(-10, 40)), FUR[1])
    for n, d in (('head', h), ('body', b), ('legs', l)): d.save(f'{n}-{sex}.bin')
    if sex == 'm':
        for n, d in (('head', h), ('body', b), ('legs', l)): d.save_inventory(f'{n}-i.bin')
