"""Eel gleave: the fen's eel spear, made to be fought with. Four broad barbed tines side by side, forged off one iron yoke,
on a peeled ash pole bound with withies where the hands go. Authored up the pole from the hand (up 0), tines in the plane the
edge faces; then held exactly as the game's dragon spear is held. Run: osrs.py build."""
import numpy as np
from osrskit.gear import bind_like, ladder, lay_flat, plate
from osrskit.sculpt import Skin
from osrskit.colour import hsl

REF = 1249
IRON = ladder(8, 0, (16, 26, 36, 46, 56, 68))        # dark forge iron, bright at the points
ASH = ladder(6, 3, (22, 30, 38, 46))                  # peeled ash
CORD = ladder(9, 4, (26, 36, 46))                     # withy binding
RAG = ladder(10, 2, (14, 22))                         # eel-skin grip

s = Skin(); s.part('pole', 50)
rows = [(-104, 2.8), (-100, 4.2), (-94, 3.5), (-57, 3.5), (-20, 3.5), (-18, 4.4), (-4, 4.1), (10, 4.4), (12, 3.5), (39, 3.5), (66, 3.5), (68, 4.4), (74, 4.4), (76, 3.8), (84, 3.8), (86, 5.2), (92, 4.8)]
cols = [IRON[2], IRON[1], ASH[1], ASH[1], ASH[2], RAG[1], RAG[0], RAG[1], ASH[1], ASH[1], ASH[2], CORD[1], CORD[2], CORD[0], CORD[1], IRON[3]]
R = [s.ring((0, u, 0), r, r, 6) for u, r in rows]; s.cap(R[0], IRON[1]); s.tube(R, cols, None); s.cap(R[-1], IRON[2])

# the yoke: a short curved crossbar the tines rise from
s.part('yoke', 50)
plate(s, [(89, -31), (95, -33), (99, -21), (101, 0), (99, 21), (95, 33), (89, 31), (93, 17), (94, 0), (93, -17)], 6.4, IRON[2], IRON[3], 2.4, edge=1.4)

def tine(b, lean, top, barb):
    """One flat tine from the yoke at `b` to its point at height `top`, leaning out by `lean`, with a hooked barb toward `barb`."""
    base = 98 - abs(b) * .17; tip = b + lean
    at = lambda u: b + lean * (u - base) / (top - base)
    O = [(base, b - 3.8), (top - 19, at(top - 19) - 3.5), (top, tip), (top - 19, at(top - 19) + 3.5), (base, b + 3.8)]
    plate(s, O, 4.6, IRON[3], IRON[4], 2.6, edge=.8)
    u = top - 15
    plate(s, [(u + 4, at(u + 4) + 2 * barb), (u - 13, at(u - 13) + 10 * barb), (u - 6, at(u - 6) + 3 * barb)], 3.4, IRON[3], IRON[4], 1.8, edge=.5)


s.part('tines', 50)
tine(-28, -7, 144, 1); tine(-9.5, -2, 158, 1); tine(9.5, 2, 158, -1); tine(28, 7, 144, -1)

m = s.finish()
for x in 'mf':
    w = bind_like(m, REF, (0, 0, 0), x, axes=((0, 1, 0), (0, 0, -1))); w.save(f'weapon-{x}.bin')
    if x == 'm':
        # the bag picture, as the game's own often are: the same weapon with a short haft and a big head, so that the tines are told apart at 36 by 32
        i = m.copy(); V = np.array(i.d['vertices'], float); up = -V[:, 1]; head = up > 88
        V[head, 0] *= 1.55; V[head, 1] = -(88 + (up[head] - 88) * 1.35); V[~head & (up < 0), 1] *= .55; V[~head, 0] *= 1.5; V[~head, 2] *= 1.5
        i.d['vertices'] = np.rint(V).astype(int).tolist(); i.d['colors'] = [c + 22 if c >> 10 == 6 else c + 24 if c >> 10 == 10 else c + 30 if c >> 10 == 9 else c for c in i.d['colors']]; lay_flat(i, edge=(1, 0, 0)).save('weapon-i.bin')
