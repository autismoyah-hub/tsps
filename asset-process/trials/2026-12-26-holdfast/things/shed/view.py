"""Ours as the painting sees it, and near by from other sides: view.png"""
import sys
from PIL import Image
from osrskit import stage
from osrskit.scenery import tag, Ground, run
from osrskit.overlay import Overlay
from osrskit.asset import Asset
o = Overlay(); a = Asset('.'); lid = tag(o, a)[0]; G = Ground(o); G.put(lid, G.station(0, False), [4, 2], 0, 10); s = G.scene(); G.aim(s, G.station(0, False))
V = {'paint': (80, 68), 'play': (100, 230), 'left': (1850, 180), 'back': (1100, 180), 'low': (1980, 40), 'stern': (420, 200)}
for k, v in V.items(): s.shoot(k, v, [0], (4, 2), 4 if k == 'paint' else 3, only=[], near=6, up=112, dist=1500 if k == 'paint' else 850)
r = run(s); W, H = 640, 470; c = Image.new('RGB', (W * 3, H * 2)); cut = lambda im: im.crop((im.width // 2 - 400, im.height // 2 - 294, im.width // 2 + 400, im.height // 2 + 293)).resize((W, H), 1)
for i, k in enumerate(V): im = r[k][0]; im = cut(im.resize((im.width * 7 // 5, im.height * 7 // 5), 1) if k == 'paint' else im); c.paste(im, (i % 3 * W, i // 3 * H))
c.save('view.png')
