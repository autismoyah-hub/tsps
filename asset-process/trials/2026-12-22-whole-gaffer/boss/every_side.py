"""The boss beside real bosses from every side, one camera distance for all, nothing cut off (`board` cuts the top off a tall one).
python osrs.py run every_side.py"""
from pathlib import Path
from osrskit import stage
from osrskit.asset import Asset, game
from osrskit.overlay import Overlay

here = Path(__file__).resolve().parent
o = Overlay(); a = Asset(here); nid, clips = a.place(o)
cast = [('OURS The Gaffer', nid, clips['idle'], a.d['size'])]
for i in (14176, 7540, 12821):
    d = game().npc(i); cast.append((f"{i} {d['name']}", i, d['animations'][0], d['size']))
views = ('front34', 'side', 'rear34', 'front', 'front34b', 'rear34b')
s = stage.Scene(o.build(), 'sand')
who = [s.npc(c[1], c[3], c[2]) for c in cast]
for i, (c, h) in enumerate(zip(cast, who)):
    for v in views: s.shoot((i, v), v, [0], c[3], 2, only=[h], up=440, dist=1650, canvas=(512, 520))
    s.shoot((i, 'play'), 'play', [0], c[3], 2, only=[h], up=300, dist=1750, canvas=(512, 520))
r = s.run()
one = lambda x: list(x.values())[0]
cut = lambda im: im.crop((232, 130, 792, 870)).resize((380, 502))
stage.grid([[cut(one(r[i, v])) for v in views + ('play',)] for i in range(len(cast))], here / 'every-side.png', [c[0] for c in cast], list(views) + ['play camera'], gap=4)
