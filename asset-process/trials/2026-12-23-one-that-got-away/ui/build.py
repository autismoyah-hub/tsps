"""The boss bar of the One That Got Away: beside his health hangs the board that hung over the hearth, and on it the fish as long as it is by now.

He snaps, he spits, and then he does the great thing; nothing in the fight says so. After every blow the fish on the board is longer. When it no longer fits, the sea comes. No word, no number."""
import fish, runpy
from osrskit.ui import *
runpy.run_path('fish.py', run_name='__main__'); HP = 620; LOOKS = [n for n, _ in fish.SIZES]+['gone']
def hud(hp, look):
    b = Swap('board', {n: Drawing(n+'.bin', 88, 40) for n in LOOKS}, look); bar = Box('hud', Row([Spacer(60,1), Col([Title('The One That Got Away'), Bar(hp, HP, 126)], 1)], 2), (3,3,3,3), 196, 42)
    return Hud(None, Place(220, 58, [(20,8,bar), (7,9,b)]), at=(0,16), pad=(0,0,0,0), box=False)
save(30990, start=hud(620,'fish0'), one=hud(560,'fish1'), two=hud(498,'fish2'), fell=hud(430,'fish4'), three=hud(240,'fish3'), over=hud(170,'fish5'), sea=hud(120,'fish6'), dead=hud(0,'gone'))
