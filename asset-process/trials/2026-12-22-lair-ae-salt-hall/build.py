"""The lair of the Weeping Seam, by taking away. Run: python osrs.py run build.py [eight|five|deltas]"""
import json, shutil, random, sys
from parts import *
from ae import *
import land

FIGURE = sys.argv[1] if len(sys.argv) > 1 else 'eight'
shutil.rmtree('pieces', ignore_errors=True)
L = Lair(21, land.ground, light=(15, 25))
FLAT = dict(ambient=30, contrast=8); WET = dict(ambient=30, contrast=0)


def static(f, name, title, cell=4, **k):
    p = L.piece(); f(p, random.Random(sum(map(ord, name)))); L.scatter(p, name, title, cell=cell, **k)


static(lambda p, R: (ground_floor(p, random.Random(41), FIGURE), floor_figure(p, R, FIGURE), rim_salt(p, random.Random(43), FIGURE)), 'floor', 'Where he weeps', cell=3, **FLAT)
static(lip, 'lip', 'Salt shelf', cell=3, ambient=14, contrast=30)
static(brine, 'brine', 'Brine', cell=5, **WET)
static(rock, 'rock', 'Rock salt', cell=5, ambient=-48, contrast=25)
static(planks, 'way', 'Gangway', cell=5, ambient=-4, contrast=30)
static(way_rocks, 'gate', 'Gallery', cell=6, ambient=-38, contrast=20)
static(dark_beyond, 'beyond', 'Rock', cell=7, ambient=-50, contrast=5)

p = L.piece(); lamp(p, random.Random(5)); dusk(p, LAMP_AT, -9, .1); L.put(p, 'lamp', 'Lamp', rots=(0, 1, 2, 3), most=2, ambient=44, contrast=20)
q = L.piece(); lamp(q, random.Random(5), False); dusk(q, LAMP_AT, -9, .1); L.state('lamp', 'dark', q)
p = L.piece(); lamp_light(p, random.Random(5)); L.put(p, 'glow', 'Lamplight', rots=(0, 1, 2, 3), most=1, solid=False, ambient=64, contrast=0)

for i, (t, var, side) in enumerate(RING):
    p = L.piece(); face(p, t, random.Random(60 + i), var, 'shut', side); dusk(p, t, -16, .1); L.put(p, f'face{i}', 'Weeping face', most=3, ambient=-9 + {112.5: 6, 157.5: 22, 202.5: 30, 247.5: 26}.get(t, 0), contrast=45)      # the client's light comes from one side: the south-west faces would be black
    for mood in ('open', 'rest'):
        p = L.piece(); face(p, t, random.Random(60 + i), var, mood, side); dusk(p, t, -16, .1); L.state(f'face{i}', mood, p)
    p, g = L.flow(), Rig(f'weep{i}'); face_weeps(p, g, t, random.Random(70 + i), var, side); L.put(p, f'weep{i}', 'Weeping seam', rig=g, most=1, ambient=60, contrast=0)

p = L.piece(); pithead(p, random.Random(9)); L.put(p, 'pithead', 'The pit head', most=5, ambient=18, contrast=45)

spawn = {}
for name, title, make, k in (('scar', 'Salt', scar, dict(ambient=34, contrast=20)), ('remains', 'What is left', remains, dict(ambient=26, contrast=30))):
    p = L.piece(); make(p, random.Random(90)); n = len(L.rows); L.put(p, name, title, solid=False, **k); spawn[name] = L.rows[n]; del L.rows[n:]

L.save('Where the Seam weeps', spawn=spawn, floor_tiles=8.9, look_at=[10.5, 10.5], actors=[{'use': 'boss', 'at': [8, 8], 'angle': 0}], players=[{'at': [10, 4], 'angle': 1024}])
