"""Each play view of the room, twice the size, and the same of the like real house, for the handover."""
import sys
from pathlib import Path
from osrskit import scenery, stage
R = scenery.Room('ensemble.json'); s = R.scene()
V = ('behind', 'high', 'diagonal', 'side')
for v in V: R.aim(s, v, v, [1], 2)
r = scenery.run(s); Path('views').mkdir(exist_ok=True)
for v in V: r[v][1].save(f'views/room-{v}.png')
s = stage.Scene(None, (2818, 3556, 0)); s.home = s.at
for v in V: s.shoot(v, scenery.PLAY[v], [1], 1, 2, up=60, dist=None)
r = scenery.run(s)
for v in V: r[v][1].save(f'views/real-{v}.png')
stage.grid([[__import__('PIL.Image').Image.open(f'views/{k}-{v}.png') for v in ('behind', 'diagonal')] for k in ('room', 'real')], 'views/beside-real.png', ['OURS', "REAL, Sherpa's hut"], ['behind', 'diagonal'])
