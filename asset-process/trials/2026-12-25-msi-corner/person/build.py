"""Nan Tansy, the eel-wife: the game's own parts in fen paints, and one thing of our own, a string of smoked eels in her fist."""
import math, pathlib
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
HERE = pathlib.Path(__file__).parent
SKIN_, BELLY, CORD = h(5, 3, 15), h(7, 4, 36), h(7, 2, 62)      # smoked: near-black bronze back, amber belly, pale twine
s = Skin()
HAND = 27          # the right hand's label: what is in it goes where it goes
x0, u0, b0 = -35, 93, 0
s.part('cord', HAND)
s.limb([((x0, u0 + 8, b0), 2.4, 2.4), ((x0 - 1, u0 - 12, b0), 2.0, 2.0)], CORD, sides=4, crest=0, hollow=0)
s.limb([((x0 - 14, u0 - 12, b0), 1.8, 1.8), ((x0 + 11, u0 - 12, b0), 1.8, 1.8)], CORD, ridge=(0, 1, 0), sides=4, crest=0, hollow=0)
for i, (dx, db, le, bend) in enumerate(((-13, 2, 54, -7), (0, -4, 66, 4), (12, 3, 48, 6))):
    s.part(f'eel{i}', HAND)
    top = u0 - 11
    # thick fish bodies, so they read as eels and not as sticks: a blunt head over the cord, a heavy belly, the tail flicked
    path = [((x0 + dx + 3, top + 8, b0 + db - 8), 2.6, 2.8), ((x0 + dx, top + 5, b0 + db - 2), 7.2, 7.6), ((x0 + dx, top - 5, b0 + db), 5.4, 5.6),
            ((x0 + dx + bend * .6, top - le * .36, b0 + db - 1), 7.4, 6.6), ((x0 + dx - bend * .5, top - le * .68, b0 + db + 1), 5.6, 4.8), ((x0 + dx, top - le * .9, b0 + db + 2), 2.8, 2.4), ((x0 + dx + bend * 1.3, top - le, b0 + db - 1), 1.0, 1.0)]
    s.limb(path, lambda seg, k: BELLY if k in (0, 5) else SKIN_, ridge=(0, 0, -1), sides=6, crest=.08, hollow=0, stagger=False)
m = s.finish({p: HAND for p in ['cord', 'eel0', 'eel1', 'eel2']})
m.save(str(HERE / 'eels.bin')); print(len(s.F), 'faces in the eels')

# A clay pipe in the corner of her mouth and a madder-red kerchief knotted at the throat: what a player remembers of her.
CLAY, EMBER, RED, RED2 = h(6, 1, 88), h(3, 7, 52), h(0, 5, 34), h(0, 5, 26)


def kerchief(s, top, tip, w, out):
    """A triangle of cloth: its two corners at `top`, its point at `tip`, bellied `out` towards the front."""
    a, b, c = s.v(-w, top[0], top[1]), s.v(w, top[0], top[1]), s.v(0, tip[0], tip[1])
    m = s.v(0, (top[0] * 2 + tip[0]) / 3, (top[1] * 2 + tip[1]) / 3 - out)          # a shallow closed wedge: seen from any side
    s.tri(a, b, m, RED); s.tri(b, c, m, RED2); s.tri(c, a, m, RED); s.tri(a, c, b, RED2)


def pipe(s, mouth, bowl, r):
    s.limb([((mouth[0], mouth[1], mouth[2]), r * .42, r * .42), ((bowl[0], bowl[1] - r, bowl[2]), r * .42, r * .42)], CLAY, sides=4, crest=0, hollow=0)
    s.limb([((bowl[0], bowl[1] - r * 1.6, bowl[2]), r * .8, r * .8), ((bowl[0], bowl[1] + r * 1.3, bowl[2]), r, r)], lambda seg, k: CLAY, ridge=(0, 0, -1), sides=6, crest=0, hollow=0)
    s.limb([((bowl[0], bowl[1] + r * 1.2, bowl[2]), r * .6, r * .6), ((bowl[0], bowl[1] + r * 1.7, bowl[2]), r * .2, r * .2)], EMBER, ridge=(0, 0, -1), sides=5, crest=0, hollow=0)


t = Skin(); t.part('pipe', 15); pipe(t, (8, -15, -41), (24, -25, -64), 5.2)
t.part('kerchief', 15); kerchief(t, (-36, -17), (-57, -30), 22, 6)
t.finish({'pipe': 15, 'kerchief': 15}).save(str(HERE / 'head.bin'))
b = Skin(); b.part('pipe', 1); pipe(b, (2.4, 175.5, -12.5), (6.5, 172.5, -19), 1.7)
b.part('kerchief', 8); kerchief(b, (163, -10), (148, -17), 7.5, 1.5)
b.finish({'pipe': 1, 'kerchief': 8}).save(str(HERE / 'pipe.bin'))
