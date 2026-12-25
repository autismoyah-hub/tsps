"""The last landing. python osrs.py run build.py   writes pieces/ and ensemble.json"""
import shutil
from parts import *
import land
shutil.rmtree('pieces', ignore_errors=True); L = Lair(27, land.ground, light=(15, 40)); R = random.Random(5); FLAT = dict(ambient=26, contrast=70); WET = dict(ambient=64, contrast=0)
def sided(p, name, title, cell, contrast=45, base=0):
    """each eighth its own ambient: the game's light comes from one side only"""
    A = (4, 8, 14, 24, 34, 34, 24, 10); g = {}; P = np.array(p.P, float)
    for s in p.shells(): c = P[[i for f in s for i in p.F[f]]].mean(0); g.setdefault(int(((math.degrees(math.atan2(c[0], c[2])) + 382.5) % 360) // 45), []).extend(s)
    for k, f in sorted(g.items()): L.scatter(p.only(f), f'{name}{k}', title, cell=cell, ambient=A[k] + base, contrast=contrast)
p = L.piece(); back(p, R); g = {}
for i, f in enumerate(p.F): c = np.mean([p.P[j] for j in f], 0); g.setdefault((int(c[0] // 640), int(c[2] // 640)), []).append(i)
for (i, j), f in sorted(g.items()): L.put(p.only(f), f'back{i + 3}_{j + 3}', 'The landing', most=1, **FLAT)
p = L.piece(); marks(p, R); L.scatter(p, 'mark', 'Worn places', cell=4, **FLAT)
p = L.piece(); fares(p, R); L.scatter(p, 'fare', 'Fares nobody took', cell=4, ambient=30, contrast=40)
p = L.piece(); rim(p, R); L.scatter(p, 'rim', 'The edge of the landing', cell=4, ambient=30, contrast=50)
p = L.piece(); tail(p, R); L.scatter(p, 'tail', 'The way in', cell=4, ambient=26, contrast=50)
p = L.piece(); knob(p, R); L.scatter(p, 'knob', 'Two boulders', cell=5, ambient=20, contrast=40)
p, g = L.flow(), Rig('eyes'); eyes(p, g); L.put(p, 'eyes', 'Two boulders', most=2, rig=g, idle='asleep', random_start=False, states={'open': 'open', 'shut': 'shut'}, ambient=30, contrast=40)
p = L.piece(); black(p); L.put(p, 'black', 'The end of the river', box=(13, 13, 1, 1), **WET)
p, g = L.flow(), Rig('glow'); glow(p, g); L.put(p, 'glow', 'Lamplight on the water', rig=g, box=(12, 14, 1, 1), random_start=False, states={'low': 'low', 'away': 'away'}, **WET)
Q = lamps(R)
for k in range(8):
    q = [x for x in Q if x[0] == k]
    if q: p, g = L.flow(), Rig(f'lamps{k}'); lamp_piece(p, g, q, k, R); L.put(p, f'lamps{k}', 'Lamps for the dead', rig=g, most=1, random_start=False, states={'low': 'low', 'away': 'away'}, ambient=50, contrast=20)
print(len(Q), 'lamps')
p = L.piece(); waiters(p, R); sided(p, 'waiter', 'One who waited', 4)
p = L.piece(); cave(p, R); sided(p, 'cave', 'The cave', 6)
p = L.piece(); reach(p, R); L.scatter(p, 'reach', 'The river', cell=6, ambient=24, contrast=45)
WHEN = {'special': [[0, 'pieces/lamps*', 'low'], [0, 'pieces/glow', 'low'], [30, 'pieces/eyes', 'open'], [120, 'pieces/eyes', 'shut'], [210, 'pieces/lamps*', None], [210, 'pieces/glow', None]],
        'death': [[0, 'pieces/lamps*', None], [0, 'pieces/glow', None], [0, 'pieces/eyes', 'open'], [120, 'pieces/eyes', 'shut'], [210, 'pieces/lamps*', 'away'], [210, 'pieces/glow', 'away']]}          # what the room does in a fight, for film.py and a server: osrskit.lair.when
L.save('The last landing', when=WHEN, floor_tiles=9.5, look_at=[13.5, 13.5], actors=[{'use': 'ferryman', 'at': [11, 11], 'angle': 0}], players=[{'at': [13, 8], 'angle': 1024}])
