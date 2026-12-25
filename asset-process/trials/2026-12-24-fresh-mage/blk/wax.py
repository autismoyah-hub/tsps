"""A: the candle mage. Hat: a fat candle standing in its felt dish. Wax pooled on the shoulders."""
import sys; sys.path.insert(0, '..')
from common import *
ROBE = ladder(1, 4, (14, 20, 26, 34)); WAX = ladder(8, 3, (58, 72, 86, 100)); FLAME = hsl(7, 7, 74); HOT = hsl(9, 7, 104); IRON = ladder(8, 1, (16, 26, 36, 48))

def hat():
    s = Skin(); s.part('hat', 1)
    lathe(s, [(184, 12, 13, -5), (187, 27, 28, -5), (189, 26, 27, -5), (188, 11, 12, -5)], 12, [ROBE[1], IRON[3], ROBE[2]])
    top = lathe(s, [(187, 11.5, 12.5, -5), (196, 10, 10.5, -5), (208, 8.5, 9, -5), (218, 8, 8, -4), (220, 5, 5, -4)], 10, [WAX[1], WAX[2], WAX[2], WAX[3]])
    s.fan(top[-1], (0, 218, -4), WAX[1])
    f = lathe(s, [(219, 1, 1, -4), (224, 4, 4, -4), (230, 2.5, 2.5, -3)], 6, [FLAME, HOT]); s.fan(f[-1], (1, 237, -2), HOT)
    return s

for sex in 'mf':
    h = Donor(21018, sex).clear(); h.add(hat(), 'own', priority=6)
    if sex == 'f': fem_head(h)
    b = Donor(26243, sex); b.paint(b.near(), ROBE[2]); b.paint(b.near(label=(21, 25, 59, 60, 8), up=(146, 175)) & b.near(where=lambda c: (np.abs(c[:, 0]) > 8) | (c[:, 1] > 152)), WAX[2])
    l = Donor(26245, sex); l.paint(l.near(), ROBE[1]); l.paint(l.near(up=(-10, 42)), WAX[2]); l.paint(l.near(up=(42, 58), where=lambda c: (np.abs(c[:,0]) % 14 < 5)), WAX[2])
    for n, d in (('head', h), ('body', b), ('legs', l)): d.save(f'{n}-{sex}.bin')
    if sex == 'm':
        for n, d in (('head', h), ('body', b), ('legs', l)): d.save_inventory(f'{n}-i.bin')
