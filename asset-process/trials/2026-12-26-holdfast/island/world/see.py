import sys; sys.path.insert(0,'D:/work/_area/holdfast/world')
from island import *
for n,(f,_) in OURS.items(): P.folder(n, f) if hasattr(P,'folder') else None
P.map('D:/work/_area/holdfast/world/plan.png', px=14)
P.shot('all', (32, -14, 3400), (32, 30, 60), canvas=(760, 460), zoom=2)
P.shot('west', (12, 14, 1250), (12, 36, 180), zoom=2); P.shot('east', (50, 12, 1250), (50, 36, 30), zoom=2); P.shot('mid', (28, 8, 1300), (28, 31, 120), zoom=2)
r = P.stills(); [im.save(f'D:/work/_area/holdfast/world/see-{k}.png') for k, im in r.items()]
