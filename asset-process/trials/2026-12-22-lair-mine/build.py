"""The lowest hall of the flooded salt mine, the lair of the Weeping Seam. Run: python osrs.py run build.py   writes pieces/ and ensemble.json"""
import json, shutil, random
from parts import *
import land

shutil.rmtree('pieces', ignore_errors=True)
L = Lair(21, land.ground, light=(15, 25)); R = random.Random(17)
FLAT = dict(ambient=34, contrast=8); WET = dict(ambient=64, contrast=0); STONE = dict(ambient=14, contrast=45)


def static(f, name, title, cell=4, seed=None, **k):
    p = L.piece(); f(p, random.Random(seed if seed is not None else sum(map(ord, name)))); L.scatter(p, name, title, cell=cell, **k)


def state_of(name, key, make, rigname):
    """The dark twin of an animated piece: same bones, same clip, another mesh."""
    p, g = L.flow(), Rig(rigname); make(p, g); cx, up, cz = L.moved[name]
    p.P = [(q[0] - cx, q[1] - up, q[2] - cz) for q in p.P]
    for j in g.J.values(): x, y, z = j['pivot']; j['pivot'] = (x - cx, y - up, z - cz)
    f = L.out / name; p.done(g).save(str(f / f'{key}.bin')); d = json.loads((f / 'asset.json').read_text()); d.setdefault('states', {})[key] = {'models': [f'{key}.bin']}; (f / 'asset.json').write_text(json.dumps(d))


static(floor, 'floor', 'Salt pan', cell=3, **FLAT)
static(marks, 'marks', 'Salt pan', cell=4, **FLAT)
static(litter, 'litter', 'Broken salt', cell=4, **STONE)
static(rim, 'shelf', 'Salt shelf', cell=3, **STONE)
static(icicles, 'icicle', 'Salt drips', cell=5, ambient=40, contrast=20)
static(shelf_salt, 'cry', 'Salt crystals', cell=4, ambient=30, contrast=40)
static(rails, 'rails', 'Rails', cell=5, **STONE)
static(tubs, 'tubs', 'Tubs of salt', cell=4, **STONE)
static(shelf_things, 'things', "Miners' gear", cell=4, **STONE)
static(brine, 'brine', 'Brine', cell=5, **WET)
static(glints, 'glint', 'Brine', cell=6, **WET)
static(shade, 'shade', 'Brine', cell=6, ambient=0, contrast=0)
static(floes, 'floe', 'Salt floes', cell=5, ambient=30, contrast=20)
static(wall, 'wall', 'Rock salt', cell=4, ambient=4, contrast=60)
static(ashlar, 'cut', 'Cut salt', cell=4, ambient=42, contrast=40)
static(wall_dress, 'dress', 'Rock salt', cell=5, ambient=22, contrast=40)
static(adits, 'adit', 'Old working', cell=5, **STONE)
static(walkway, 'walk', "Miners' walk", cell=5, ambient=24, contrast=35)
static(way, 'way', 'Gangway', cell=4, ambient=18, contrast=35)
static(south_mouth, 'gate', 'Gallery', cell=5, **STONE)
static(far_works, 'farworks', 'Old timber', cell=6, ambient=30, contrast=20)
static(beyond, 'beyond', 'Rock', cell=7, ambient=0, contrast=50)

# the four winders: one frame, one wheel, one lamp, turned about the hall
p = L.piece(); trestle(p, random.Random(5)); dusk(p, WIND, -11, -.02); L.put(p, 'winder', 'Winder', rots=(0, 1, 2, 3), most=3, ambient=14, contrast=45)
p, g = L.flow(), Rig('wheel'); wheel(p, g, random.Random(5)); dusk(p, WIND, -11, -.02); L.put(p, 'wheel', 'Great wheel', rots=(0, 1, 2, 3), rig=g, most=1, ambient=20, contrast=40)
p, g = L.flow(), Rig('glamp'); great_lamp(p, g, True, random.Random(5)); dusk(p, WIND, -4, -.02); L.put(p, 'greatlamp', 'Great lamp', rots=(0, 1, 2, 3), rig=g, most=1, ambient=44, contrast=20)
state_of('greatlamp', 'dark', lambda p, g: (great_lamp(p, g, False, random.Random(5)), dusk(p, WIND, -4, -.02)), 'glamp')
# what each great lamp throws on the salt: an object of its own on the floor, taken away when its lamp goes out
p = L.piece(); x, _, z = frame(WIND)(0, 0, 8.3 * T); glow_on_floor(p, (x, z), U + 11); L.put(p, 'glow', 'Lamplight', rots=(0, 1, 2, 3), most=1, solid=False, ambient=64, contrast=0)
p = L.piece(); gibbet_frame(p, random.Random(8)); L.put(p, 'gibbet', 'Lamp post', rots=(0, 2), most=2, ambient=14, contrast=45)
p, g = L.flow(), Rig('slamp'); small_lamp(p, g, True, random.Random(5)); L.put(p, 'lamp', 'Lamp', rots=(0, 2), rig=g, most=1, ambient=62, contrast=6)
state_of('lamp', 'dark', lambda p, g: small_lamp(p, g, False, random.Random(5)), 'slamp')

# the mother lamp on the axis, far bigger than him
p = L.piece(); headframe(p, random.Random(9)); L.put(p, 'headframe', 'The headframe', most=5, ambient=14, contrast=45)
p = L.piece(); glow_on_floor(p, (0, 7.6 * T), U + 11.5, 22); L.put(p, 'motherglow', 'Lamplight', most=1, solid=False, ambient=64, contrast=0)
p, g = L.flow(), Rig('mlamp'); mother_lamp(p, g, True, random.Random(5)); L.put(p, 'motherlamp', 'The mother lamp', rig=g, most=1, ambient=62, contrast=6)
state_of('motherlamp', 'dark', lambda p, g: mother_lamp(p, g, False, random.Random(5)), 'mlamp')

# life on the water
for k, (t, r, wide) in enumerate(((45, 12.25, 270), (90, 11.75, 180))):
    p, g = L.flow(), Rig(f'ripple{k}'); x, _, z = at(t, r); ripples(p, g, (x, z), wide, 144 + 16 * k); L.put(p, f'ripple{k}', 'Ripples', rots=(0, 1, 2, 3) if k == 0 else (0, 2), rig=g, most=1, ambient=60, contrast=0)
for k, (t, r, top) in enumerate(((20, 13.4, 300), (292, 13.3, 200))):
    p, g = L.flow(), Rig(f'drip{k}'); drips(p, g, t, r, top, random.Random(40 + k)); L.put(p, f'drip{k}', 'Dripping brine', rots=(0, 2), rig=g, most=1, ambient=60, contrast=0)

# the weeping faces (pieces seam0 and seam1, each turned four times), their two other moods, and the brine that runs from them
for k, t in enumerate(WEEPS):
    p = L.piece(); seam(p, t, k, random.Random(60 + k)); L.put(p, f'seam{k}', 'Weeping face', rots=(0, 1, 2, 3), most=2, ambient=34, contrast=40)
    for mood in ('open', 'rest'):
        p = L.piece(); seam(p, t, k, random.Random(60 + k), mood); L.state(f'seam{k}', mood, p)
    p, g = L.flow(), Rig(f'weep{k}'); weeping(p, g, t, k, random.Random(70 + k)); L.put(p, f'weep{k}', 'Weeping seam', rots=(0, 1, 2, 3), rig=g, most=1, ambient=60, contrast=0)

# what the fight leaves: not placed; the server (and film.py) puts them
spawn = {}
for name, title, make, k in (('scar', 'Salt', scar, dict(ambient=34, contrast=20)), ('remains', 'What is left', remains, dict(ambient=26, contrast=30))):
    p = L.piece(); make(p, random.Random(90)); n = len(L.rows); L.put(p, name, title, solid=False, **k); spawn[name] = L.rows[n]; del L.rows[n:]

L.save('Where the Seam weeps', spawn=spawn, floor_tiles=8.9, look_at=[10.5, 10.5], actors=[{'use': 'boss', 'at': [8, 8], 'angle': 0}], players=[{'at': [10, 4], 'angle': 1024}])
