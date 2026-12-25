"""Snig's health: the game's own bar, and at its left a slot with the thing that is coming lying in it.
The slot answers 'what now?', in a fight where each thing has its own answer; at half health its frame cracks."""
import signs
from osrskit.ui import *
signs.make()
HP = 240                                                 # the same number as the fight's (fight/make_fight.py)


def hud(hp, look):
    sign = Swap('sign', {n: Drawing(n + '.bin', signs.S, signs.S) for n in signs.NAMES}, look)
    bar = Box('hud', Row([Spacer(46, 1), Col([Title('Snig'), Bar(hp, HP, 118, name='hp')], 1)], 2), (3, 3, 3, 3), 172, 42)
    return Hud(None, Place(176, 56, [(4, 7, bar), (0, 2, sign)]), at=(2, 16), pad=(0, 0, 0, 0), box=False)


save(30990, start=hud(240, 'eel'), hook=hud(229, 'hook'), lead=hud(201, 'lead'), trap=hud(161, 'trap'), after=hud(143, 'none'),
     half=hud(119, 'eel_split'), hook2=hud(101, 'hook_split'), lead2=hud(80, 'lead_split'), net=hud(51, 'net_split'), dead=hud(0, 'eel_split'))
