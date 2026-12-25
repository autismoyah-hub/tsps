"""The handover pictures of the room. run: osrs.py run views.py [ensemble file] [tag]
views/<tag>-<view>.png each play view enlarged, views/<tag>-all.png the four together."""
import sys
from osrskit import stage
from osrskit.scenery import Room, run, PLAY

R = Room(sys.argv[1] if len(sys.argv) > 1 else '.'); tag = sys.argv[2] if len(sys.argv) > 2 else 'room'
s = R.scene()
for v in PLAY: R.aim(s, v, v, [1], 2, at=(4, 4))
r = run(s)
for v in PLAY: r[v][1].save(f'views/{tag}-{v}.png')
ims = [r[v][1] for v in PLAY]
stage.grid([ims[:2], ims[2:]], f'views/{tag}-all.png', ['behind, high', 'diagonal, side'], ['', ''])
