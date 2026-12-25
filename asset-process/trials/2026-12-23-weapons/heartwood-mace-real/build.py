"""The Heartwood's burning heart as a mace, begun on a real weapon's mesh (the Inquisitor's mace, 576 faces): its eight iron petals are turned up and in and made unequal, so they are the stone fingers of a root closed
round a flame; the rose spike is drawn up into the flame; haft, collar and pommel stay where they were, for they say "mace". Every paint is ours.
(First, on the Sarachnis cudgel, a leaning burl with the fire in its splits: found 2 of 3, "a muddled lump on a crooked stick".)
The paint is planned like the real one: see below."""
import numpy as np
from osrskit.gear import Held, up, lay_flat
from osrskit.colour import hsl as h
w = Held(24417); m = w.model; V = up(m.V).astype(float); C0 = m.C.copy(); T = V[:, 1].copy(); r = np.hypot(V[:, 0], V[:, 2]); a = np.arctan2(V[:, 2], V[:, 0]); cen = T[m.F].mean(1); hsv = lambda c: (c >> 10, c >> 7 & 7, c & 127)
# which of the eight petals a point is on (they stand 45 degrees apart), and how that one is made
k = np.rint((a - .28) / (np.pi / 4)).astype(int) % 8; TALL = np.array([1.35, .55, 1.0, .5, 1.2, .6, .85, .5])[k]
pet = (T > 57) & (r > 10.5); q = np.clip((r - 11) / 14, 0, 1); lift = np.where(pet, q * 26 * TALL, 0); pull = np.where(pet, 1 - .34 * q * np.minimum(TALL, 1.1), 1)
core = (T > 63.5) & (r < 9); tip = T > 80
R = r * pull * np.where(T > 47, 1.10, 1); R[core & ~tip] = r[core & ~tip] * 1.15
V[:, 0], V[:, 2] = R * np.cos(a), R * np.sin(a); V[:, 1] = T + lift; V[tip] = (1, 101, 1)
# the paint keeps the real one's plan, only its hue is ours: neutral at the haft and the fingers' outer sides, and one hue, growing in saturation and in light toward the core, so that the fire belongs to the stone
# (a flat bright orange spike in neutral stone was found 3 of 3)
C = []
for c, t in zip(C0.tolist(), cen):
    H, S, L = hsv(c)
    C.append(h(3, 3, 17) if H in (3, 5) else h(0, 0, L + 1) if S == 0 else h(4, 2, L + 1) if S == 1 else h(3, 4, L + 2) if S == 2 else h(4, 6, 35) if t > 62 else h(3, 5, 25))
m.d['vertices'] = up(np.rint(V)).astype(int).tolist(); m.d['colors'] = C
for x in 'mf': w.put(m, x).save(f'weapon-{x}.bin')
lay_flat(m).save('weapon-i.bin')
