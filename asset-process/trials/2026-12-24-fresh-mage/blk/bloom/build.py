"""C: the foxglove mage. A hanging bell flower for a hood, petals for a collar and a skirt."""
import sys; sys.path.insert(0, '..')
from common import *
PETAL = ladder(50, 4, (28, 40, 52, 66)); LIP = ladder(56, 2, (60, 78, 96)); LEAF = ladder(19, 4, (16, 24, 34, 44))

def bell():
    s = Skin(); s.part('bell', 1)
    R = lathe(s, [(181, 21, 23, -5), (186, 15, 16, -5), (197, 12, 13, -3), (208, 8, 9, 0), (215, 3, 3, 5)], 10, [PETAL[3], PETAL[2], PETAL[2], PETAL[1]])
    s.fan(R[-1], (0, 214, 12), LEAF[2])
    lathe(s, [(184, 13, 14, -5), (181, 20, 22, -5)], 10, [LIP[1]])
    return s

for sex in 'mf':
    h = Donor(21018, sex).clear(); h.add(bell(), 'own', priority=6)
    if sex == 'f': fem_head(h)
    b = Donor(6916, sex); b.paint(b.near(), LEAF[2]); b.paint(b.near(up=(143, 180)), PETAL[2])
    l = Donor(6924, sex); l.paint(l.near(), PETAL[1]); l.paint(l.near(up=(-10, 40)), PETAL[3]); l.paint(l.near(up=(80, 120)), LEAF[1])
    for n, d in (('head', h), ('body', b), ('legs', l)): d.save(f'{n}-{sex}.bin')
    if sex == 'm':
        for n, d in (('head', h), ('body', b), ('legs', l)): d.save_inventory(f'{n}-i.bin')
