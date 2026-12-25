"""The work, filmed in the yard: three blows with the hammer, the clay bursting off, the mould's four states, the bare bell. Also the still of the place as a player sees it."""
import sys
from pathlib import Path
from osrskit import effects as E, stage
from osrskit.asset import Asset
from osrskit.scenery import Room
here = Path(__file__).resolve().parent; root = here.parent
view = sys.argv[1] if len(sys.argv) > 1 else 'behind'
R = Room(here)
start = 0 if view == 'still' else 180          # he walks in first
play = R.turns({'strike': start})
spots = {k: E.place(R.o, Asset(root / 'burst'), k)[0] for k in ('crown', 'waist', 'lip')}
s = R.scene(); play(s)
X, Y = R.x, R.y
# the player: in by the gate, up to the mould, three blows with the hammer
if view == 'still':
    s.add(f'player {X + 4} {Y + 2} 0 1024 1757,1061,1059,1337 stand=808 walk=819 seq=401@0')
else:
    s.add(f'player {X + 4} {Y - 3} 0 1024 1757,1061,1059,1337 stand=808 walk=819 seq=401@{start} seq=401@{start + 90} seq=401@{start + 180}')
    for i in range(5): s.add(f'walk p1 {X + 4} {Y - 2 + i} {i * 30} 1')
for k, t in (('crown', 16), ('waist', 106), ('lip', 196)):
    s.add(f'spot {spots[k]} {X + 4} {Y + 3} 0 {start + t}')
if view == 'still':
    for v in ('behind', 'high', 'diagonal'):
        R.aim(s, v, v, (22,), zoom=2, at=(4.8, 3.4))
    R.aim(s, 'near', (0, 300, 850), (22,), zoom=2, at=(4.6, 3.6))
    R.aim(s, 'place', (0, 320, 1050), (22,), zoom=2, at=(4.4, 3.2))
    out = s.run()
    for v, f in out.items(): f[22].save(here / f'still-{v}.png')
else:
    T = list(range(0, 450, 3))
    R.aim(s, 'work', (0, 280, 620) if view == 'behind' else view, T, zoom=1.6, at=(4.6, 3.6))
    out = s.run()['work']
    stage.film([out[t] for t in T], here / 'work.webp', step=3)
    stage.grid([[out[t] for t in (30, 120, 198, 204, 288, 294, 378, 447)][:4], [out[t] for t in (30, 120, 198, 204, 288, 294, 378, 447)][4:]], here / 'work-strip.png')
