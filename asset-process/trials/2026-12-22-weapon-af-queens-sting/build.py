"""Queen's sting: the torn-out sting of an orchard's bee queen, her venom sac still on it. Three things: an amber sac with one dark band, a dark needle with
two hooked barbs, one pale edge along the needle. Authored up the grip from the hand (up 0): sac above (+up), needle below, curving toward the front (-back)."""
import math
import numpy as np
from osrskit.gear import bind_like, horn, lay_flat, plate
from osrskit.sculpt import Skin
from osrskit.colour import hsl

REF = 26219
TURN = 240
AMB, AMBL, AMBD = hsl(6, 7, 60), hsl(7, 7, 74), hsl(5, 7, 48)
BAND, BANDL = hsl(3, 3, 9), hsl(3, 3, 16)
CHIT, CHITL, CHITD, EDGE, EDGED = hsl(3, 5, 40), hsl(4, 5, 54), hsl(2, 4, 26), hsl(8, 4, 84), hsl(7, 4, 70)

def model(fat=1., short=1., sac=1.):
    s = Skin(); s.part('b', 50)
    # the sac: a soft pear, heavier at the back, lit on one front face
    N = 8
    def ring(u, r, back=0.): return s.ring((0, 8 + (u - 8) * sac, back), r * sac, r * sac, N, turn=22.5)
    rows = [(8, 4.5, 0), (13, 10.5, 0), (18, 13, .5), (24, 13.5, 1), (29, 12.5, 1.5), (35, 11, 2.5), (40, 8, 3.5), (47, 3, 5)]
    R = [ring(*r) for r in rows]; s.cap(R[0], AMBD)
    for i, (a, b) in enumerate(zip(R, R[1:])):
        band = i in (2, 4)                                                                        # two dark bands: it is what says bee
        cols = [BAND if (k + i) % 2 else BANDL for k in range(N)] if band else [AMBL if k in (3, 4, 5) else AMBD if k == 0 else AMB for k in range(N)]
        s.between(a, b, cols, both=False)
    s.cap(R[-1], AMB)
    # the torn root she left it by: one short bent stub
    horn(s, [(0, 8 + 38 * sac, 5), (0, 8 + 44 * sac, 7), (0, 8 + 46 * sac, 13)], [3.2 * sac, 2.1 * sac], [BAND, BANDL], n=5)
    # collar and grip
    def tube(rows, cols, n=6):
        T = [s.ring((0, u, 0), r * fat, r * fat, n) for u, r in rows]; s.cap(T[0], cols[0]); s.tube(T, cols, None); s.cap(T[-1], cols[-1])
    tube([(-8, 5), (-6, 3.6), (-2, 3.9), (2, 3.6), (6, 3.9), (8, 5.6), (10, 4)], [CHITD, CHIT, CHITD, CHIT, CHITD, CHITD])
    # the bulb of the sting under the fist, then the needle: round, tapering, one pale strip down its front
    tube([(-17, 4.6), (-13, 8.2), (-9, 7.4), (-7, 4.5)], [CHIT, CHITL, CHITD], 8)
    pts = [(0, -14 + (u + 14) * short, v) for u, v in [(-14, 0), (-30, -2), (-47, -6), (-63, -12), (-77, -20), (-90, -31)]]
    def side(i): return [CHIT, CHIT, CHITL, EDGE, CHITD, CHITL]          # seen faces (checked by colouring them apart): 2 the flank, 3 its pale edge, 5 the other flank
    needle = [side(i) for i in range(5)]
    horn(s, pts, [r * fat for r in (6.6, 5.4, 4.2, 3.0, 1.9)], needle, n=6, flat=.8)
    # two barbs on the back of it, pointing back at the hand: they are why it stays in
    plate(s, [(-14 + (u + 14) * short, v) for u, v in [(-72, -13), (-55, 4 * fat), (-61, -7), (-62, -10)]], 1.8, CHIT, CHITL, .9, edge=.5)
    plate(s, [(-14 + (u + 14) * short, v) for u, v in [(-53, -3), (-36, 12 * fat), (-42, 1), (-43, -3)]], 1.8, CHIT, CHITL, .9, edge=.5)

    return s.finish()

m = model()
for x in 'mf': bind_like(m, REF, (0, 0, 0), x, axes=((0, 1, 0), (0, 0, -1))).save(f'weapon-{x}.bin')
inv = lay_flat(model(1.5, .72, 1.25)); c, n = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))          # turned in the plane it is seen in, to lie on the icon's diagonal
inv.d['vertices'] = [[round(c * x - n * z), y, round(n * x + c * z)] for x, y, z in inv.d['vertices']]; inv.save('weapon-i.bin')
