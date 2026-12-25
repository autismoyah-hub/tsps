"""Rushweave: what a fen reed-seer wears against the weather. A peaked hat of plaited rush, a short rain-cape of laid reeds
over a slate-blue gown, and a skirt with a band of the same reed above the hem. Cloth from nothing but the top, which is the
game's (infinity top 6916) repainted. Run: osrs.py build."""
import numpy as np
from osrskit.gear import Donor, ladder, skirt
from osrskit.sculpt import Skin

CLOTH = ladder(34, 2, (14, 19, 24, 29, 34))           # fen water slate
REED = ladder(9, 4, (28, 36, 44, 52, 60))             # dry rush
CORD = ladder(4, 4, (20, 28, 34))                     # red-brown tie

N = 16; OUT = np.where(np.arange(N) % 2, 1., -1.)
ROWS = [(114, 13, 8, 8), (107, 15, 11.5, 11), (97, 16.5, 12.5, 13), (60, 20 + .7 * OUT, 14 + .5 * OUT, 16 + .7 * OUT), (47, 22 + OUT, 15 + .7 * OUT, 19 + OUT),
        (30, 25 + 1.3 * OUT, 16.5 + OUT, 22 + 1.3 * OUT), (22, 27 + 1.4 * OUT, 17.5 + OUT, 23 + 1.4 * OUT), (13, 27.5 + 1.4 * OUT, 18 + OUT, 24 + 1.4 * OUT)]


def paint(row, i):
    if row == 0: return CORD[i % 2 + 1]                                            # the tie at the waist
    if row == 5: return REED[2 + 2 * (i % 2)]                                      # the plaited band
    if row == 6: return CLOTH[0]
    if i in (0, N - 1) and row > 0: return CORD[0]                                 # the front opening's facing
    return CLOTH[(3 if i % 2 else 1) - (row > 3)]


def raincape():
    """Reeds laid side by side from the neck over the shoulders: two tiers, each reed its own tone, the lower edge uneven."""
    s = Skin(); s.part('capelet', 8, priority=10); n = 20; t = (np.arange(n) + .5) * np.pi * 2 / n; c, q = np.cos(t), np.sin(t)
    jag = np.array([0, 3, -1, 4, 1, 2.5, -2, 4, 0, 2] * 2, float)
    back = (c < 0) * np.abs(c)                                                     # longer behind: a rain cape
    ring = lambda up, w, f, b: [s.v(x, u, z) for x, u, z in zip(w * q, np.broadcast_to(up, n), -np.where(c > 0, f, b) * np.sign(c) * np.abs(c) ** .75)]
    R = [ring(165, 8, 8.5, 7.5), ring(159 - 2 * np.abs(c), 24, 13, 12.5), ring(146 - 4 * back, 31, 15, 15.5), ring(134 - jag - 14 * back, 32, 16.5, 19), ring(139 - jag - 12 * back, 29, 13.5, 15)]
    for k, (a, b) in enumerate(zip(R, R[1:])):
        for i in range(n):
            j = (i + 1) % n
            col = [CORD[1 + i % 2], REED[(3, 1, 2)[i % 3]], REED[(2, 0, 3, 1)[i % 4]], CLOTH[0]][k]
            s.quad(a[i], a[j], b[j], b[i], col, i % 2)
    return s


def hat():
    """A broad plaited rush hat, low crown drawn up to a knot."""
    s = Skin(); s.part('hat', 1, priority=10); n = 14; t = (np.arange(n) + .5) * np.pi * 2 / n
    ring = lambda up, r, dz=0.: [s.v(r * np.sin(a), up, -r * np.cos(a) * 1.05 + dz) for a in t]
    R = [ring(188, 11, -2), ring(187.5, 24, -1), ring(190, 23, -1), ring(196, 14, -1), ring(201, 8, -.5), ring(206, 3, 1)]
    for k, (a, b) in enumerate(zip(R, R[1:])):
        for i in range(n):
            j = (i + 1) % n
            col = [REED[0], REED[1], REED[3 + (i % 2)] if i % 2 else REED[2], REED[2 + 2 * (i % 2)], CORD[1 + i % 2]][k]
            s.quad(a[i], a[j], b[j], b[i], col, i % 2)
    s.fan(R[-1], (0, 210, 2), REED[1])
    return s


for sex in 'mf':
    h = Donor(1169, sex).clear(); h.add(hat(), 'own', priority=10)
    if sex == 'f': h.move(h.verts(), up=-3)
    legs = Donor(26245, sex).clear(); legs.add(skirt(ROWS, paint, points=N, dark=CLOTH[0]), priority='own', like='skirt')
    body = Donor(6916, sex); body.ramp(lambda h, s, l: True, CLOTH[1:])
    body.move(body.verts(where=lambda P: (np.abs(P[:, 0]) > 12) & (P[:, 1] > (150 if sex == 'm' else 145))), up=-6)
    body.add(raincape(), priority='own', like='capelet')
    for n, d in (('head', h), ('body', body), ('legs', legs)):
        d.save(f'{n}-{sex}.bin')
        if sex == 'm': d.save_inventory(f'{n}-i.bin')
