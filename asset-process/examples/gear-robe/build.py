"""Cloth, and nothing but cloth: a robe below the belt and a capelet over a real top, for a man and a woman (craft/robe.md). Run by `osrs.py build`: twenty seconds.
Copy how it is built, not how it looks: a bell-ringer's plain habit, with a pale border and an open front."""
import numpy as np
from osrskit.gear import Donor, ladder, skirt
from osrskit.sculpt import Skin

CLOTH = ladder(24, 2, (12, 16, 20, 25, 30)); PALE = ladder(9, 2, (52, 62, 72)); CORD = ladder(7, 4, (30, 42)); INNER = ladder(6, 4, (18, 24))

# ---- the robe: sixteen points round, seven rows. Folds: every other point stands out, more toward the hem. The border is a ROW of the mesh:
# a clean band one step apart from fold to fold. (Ragged on purpose, as a wax hem, it was the first thing judges named.)
N = 16; OUT = np.where(np.arange(N) % 2, 1., -1.)
HEM = 14 + np.where(np.arange(N) % 2, 0, 1); BORDER = HEM + 8
ROWS = [(114, 13, 8, 8), (107, 15, 11.5, 11), (103, 15.4, 12, 12), (97, 16.5, 12.5, 13), (60, 21.5 + .8 * OUT, 14.5 + .6 * OUT, 17 + .8 * OUT), (47, 24.5 + 1.2 * OUT, 16 + .8 * OUT, 20 + 1.2 * OUT),
        (BORDER, 28 + 1.4 * OUT, 18 + OUT, 24 + 1.4 * OUT), (HEM, 30 + 1.6 * OUT, 19.5 + 1.2 * OUT, 26 + 1.6 * OUT)]


def paint(row, i):
    front = i in (0, N - 1)                                                       # the two faces beside the middle: the open front
    if row == 0: return CLOTH[2]
    if row == 1: return CORD[i % 2]
    if row == 6: return PALE[1 + i % 2]
    return INNER[row > 3] if front else CLOTH[(3 if i % 2 else 1) - (row > 4)]      # a fold is two tones, side by side; darker toward the floor


# ---- the capelet: four rings from the neck over the shoulders, and a lip turned in under the edge, so that nobody sees that it is thin
def capelet():
    s = Skin(); s.part('capelet', 8, priority=10); t = (np.arange(18) + .5) * np.pi / 9; c, q = np.cos(t), np.sin(t); wave = np.where(np.arange(18) % 2, 2., -1.)
    ring = lambda up, w, f, b: [s.v(x, u, z) for x, u, z in zip(w * q, np.broadcast_to(up, 18), -np.where(c > 0, f, b) * np.sign(c) * np.abs(c) ** .7)]
    R = [ring(164.5, 9, 9, 8), ring(165 - 5 * np.abs(c), 23.5, 14, 13), ring(156 - 4 * np.abs(c), 35, 17, 16), ring(146 + wave - 3 * np.abs(c), 37, 18.5, 17.5), ring(148 + wave - 3 * np.abs(c), 35, 16, 15)]
    for k, (a, b) in enumerate(zip(R, R[1:])):
        for i in range(18): j = (i + 1) % 18; s.quad(a[i], a[j], b[j], b[i], [CLOTH[3], CLOTH[4 if i % 2 else 3], PALE[1 + i % 2], CLOTH[0]][k], i % 2)
    return s


for sex in 'mf':
    legs = Donor(26245, sex).clear(); legs.add(skirt(ROWS, paint, points=N, dark=CLOTH[0]), priority='own', like='skirt'); legs.save(f'legs-{sex}.bin')
    body = Donor(6916, sex); body.ramp(lambda h, s, l: True, CLOTH[1:4])
    body.move(body.verts(where=lambda P: (np.abs(P[:, 0]) > 12) & (P[:, 1] > (150 if sex == 'm' else 145))), up=-6)          # the sleeve's puffed top goes down under the capelet: 1 unit below it came through as dark flecks
    body.add(capelet(), priority='own', like='capelet'); body.save(f'body-{sex}.bin')
    if sex == 'm': legs.save_inventory('legs-i.bin'); body.save_inventory('body-i.bin')
