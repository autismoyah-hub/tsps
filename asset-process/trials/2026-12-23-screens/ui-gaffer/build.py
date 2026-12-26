"""The boss bar of the Gaffer: beside his health stands the bulb he is blowing, and it grows too large for its box.

He strikes five times (gob, gob, fists, gob, fists) and then breathes, always; nothing in the fight says so, and whoever stands far off when it comes cannot reach his feet in time.
After every blow the bulb is one size larger. At its largest somebody looks out of it: he breathes. Then it bursts and he begins again. No word, no number: how near it is, is how big it is."""
import bulb
from osrskit.ui import *
bulb.make()
HP = 700; LOOKS = [f'bulb{k}' for k in range(7)] + ['burst', 'cold']


def hud(hp, look):
    glass = Swap('glass', {n: Drawing(n + '.bin', bulb.S, bulb.S) for n in LOOKS}, look if isinstance(look, str) else f'bulb{look}')
    bar = Box('hud', Row([Spacer(44, 1), Col([Title('The Gaffer'), Bar(hp, HP, 118)], 1)], 2), (3, 3, 3, 3), 170, 42)
    return Hud(None, Place(174, 60, [(4, 9, bar), (-2, 0, glass)]), at=(2, 16), pad=(0, 0, 0, 0), box=False)


save(30980, start=hud(700, 0), one=hud(668, 1), two=hud(641, 2), three=hud(603, 3), four=hud(566, 4), five=hud(530, 5), full=hud(512, 6), burst=hud(512, 'burst'), again=hud(498, 0), late=hud(221, 4), dead=hud(0, 'cold'))
