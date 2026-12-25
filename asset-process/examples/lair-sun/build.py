"""The lair of the Grasping Sun. Run: python osrs.py run build.py   writes pieces/ and ensemble.json"""
from parts import *
import land, shutil
shutil.rmtree('pieces', ignore_errors=True); L = Lair(21, land.ground, light=(10, 40)); R = random.Random(11)
FLAT = dict(ambient=26, contrast=70); WET = dict(ambient=64, contrast=0)
p = L.piece(); floor(p, R); L.scatter(p, 'floor', 'The mould of the sun', cell=3, **FLAT)
p = L.piece(); rim(p, R); L.scatter(p, 'rim', 'The rim of the disc', cell=3, **FLAT)
HANDS = [dict(side=1), dict(side=-1), dict(side=1, lost=(2, 3), lift=-6), dict(side=-1, spread=1.08), dict(side=1), dict(side=-1, lost=(1,)), dict(side=1, spread=1.05), dict(side=-1)]
PHASE = (1, .5, 0, -.5, -1, -.5, 0, .5); rest_ = 900
for k, q in enumerate(HANDS):
    t = 22.5 + 45 * k; sd = q['side']; p, g = L.flow(), hand_rig(f'hand{k}', t); hand(p, t, R, phase=PHASE[k], **q); g.clip('grip', 160, {c: grip(t, c, sd) for c in range(0, 80, 2)}, False, [2] * 40 + [80], 'hold', loop_frames=1)
    if k in (1, 7): g.clip('idle', rest_ + 220, {0: {}, **{rest_ // 2 + c: shift(t, c, sd) for c in range(0, 124, 4)}, rest_ // 2 + 124: {}}, True, [rest_ // 2] + [4] * 31 + [rest_ // 2 + 96], 'hold')      # these two shift their grip once in 22 seconds
    L.put(p, f'hand{k}', 'A hand of the moon', most=2, rig=g, idle='idle' if k in (1, 7) else None, states={'grip': 'grip'}, ambient=(-4, -2, 6, 14, 16, 14, 8, 0)[k], contrast=70)
p, e = L.piece(), L.flow(); face(p, R, e); L.put(p, 'face', 'The sleeping moon', most=4, ambient=5, contrast=50); L.put(e, 'eyes', 'Her eyes', most=2, rig=eyes_rig(), idle='asleep', states={'waking': 'waking'}, ambient=5, contrast=50)
p = L.piece(); water(p); L.put(p, 'water', 'Water', box=(10, 10, 1, 1), **WET)
p = L.piece(); glints(p, R); L.scatter(p, 'glint', 'Water', cell=5, **WET)
p = L.piece(); shade(p); L.scatter(p, 'shade', 'Shade', cell=4, ambient=0, contrast=0)
def sided(p, name, title, cell, contrast=70):
    """The light in the game always comes from one side, so half a round wall would be black. Each eighth of it gets an ambient of its own; the piers hide where they meet."""
    S = [[] for _ in range(8)]; P = np.array(p.P, float)
    for f in p.shells(): c = P[[i for q in f for i in p.F[q]]].mean(0); S[int(deg(math.atan2(c[0], c[2])) % 360 // 45)] += f
    for k, f in enumerate(S):
        if f: L.scatter(p.only(f), f'{name}{k}', title, cell=cell, ambient=SIDES[k], contrast=contrast)
SIDES = [0, 4, 16, 34, 40, 34, 20, 6]
p = L.piece(); shaft(p, R); sided(p, 'wall', 'The shaft', 4)
p = L.piece(); falls(p, R); sided(p, 'fall', 'Where it fell in', 4)
p = L.piece()
for k, f in enumerate((1, 0, -.5, -.8, -1, -.8, -.5, 0)):
    if k != 4: buttress(p, 45 * k, f, R)
sided(p, 'pier', 'A phase of the moon', 5)
p = L.piece()
for k in range(36):
    a = R.uniform(0, 360); u0 = R.uniform(600, 680); u1 = R.choice((-10, 60, 200, 330)) + R.uniform(-30, 60)
    if abs(a - 180) < 62 or gone(a, 500) > -.1: continue
    p.part('root'); q = root(p, a, 99, u0, u1, R.uniform(16, 34), R)
    if R.random() < .6: i = R.choice((1, 2, 3)); root(p, a + R.choice((-1, 1)) * R.uniform(1, 2), 99, q[i][1], max(-10, q[i][1] - R.uniform(150, 300)), 11, R)
L.scatter(p, 'root', 'Roots', cell=4, ambient=10, contrast=50)
p = L.piece(); causeway(p, R); L.scatter(p, 'way', 'The way in', cell=4, ambient=10, contrast=40)
p = L.piece(); scar(p, 135, 5.7, 18, .1, R); L.put(p, 'scar', 'Where he fell', most=2, **FLAT)
p = L.piece(); scar(p, 270, 5.9, -24, .6, R); L.put(p, 'scar-old', 'Where he fell long ago', most=2, **FLAT)
p = L.piece(); lip(p, R, land.ground); L.scatter(p, 'jungle', 'The jungle', cell=7, ambient=10, contrast=40)
p = L.piece(); ledges(p, R); sided(p, 'ferns', 'What grows on the wall', 4)
p = L.piece(); lilies(p, R)
p.part('fallen')
for _ in range(22): rubble(p, R.uniform(20, 340) + 180 * 0, R.uniform(13.4, 14.5), 4, R.uniform(34, 74), R, [WALL[2], WALL[2], WALL[1], WALL[0]])
for a, r, s in ((108, 8.15, 40), (117, 8.0, 36), (121, 9.9, 50), (240, 8.2, 38), (252, 8.05, 34)): rubble(p, a, r, U + 14 if r < 9 else 4, s, R, HAND, sunk=0)
litter(p, R); L.scatter(p, 'litter', 'What fell', cell=4, ambient=15, contrast=40)
p, g = L.flow(), Rig('tears'); tears(p, g); L.put(p, 'tears', 'She weeps in her sleep', rig=g, most=1, ambient=60, contrast=0)
for k in range(2): p, g = L.flow(), Rig(f'ripple{k}'); ripples(p, g, 22.5 + 45 * k, 13.2, 175); L.put(p, f'ripple{k}', 'Ripples', rots=(0, 1, 2, 3), rig=g, most=1, ambient=60, contrast=0)
p, g = L.flow(), Rig('ripple-moon'); ripples(p, g, 0, 12.5, 250, 200); L.put(p, 'ripple-moon', 'Ripples', rig=g, most=1, ambient=60, contrast=0)
p, g = L.flow(), Rig('fireflies'); fireflies(p, g, R); L.put(p, 'fireflies', 'Lights over the water', rig=g, box=(10, 9, 1, 1), ambient=60, contrast=0)
p, g = L.flow(), Rig('print-hot'); freshprint(p, g); n = len(L.rows); L.put(p, 'print-hot', 'His face, burnt in', rig=g, box=(9, 9, 3, 3), ambient=40, contrast=0); PRINT = L.rows[n]; del L.rows[n:]
SUN = '../grasping-sun' if Path('../grasping-sun').is_dir() else '../U/examples/grasping-sun'
WHEN = {'special': [[250, 'pieces/print-hot', None, 'mark'], [1450, 'pieces/scar', None, 'mark']],           # what the room does in a fight, for film.py and a server: osrskit.lair.when
        'death': [[135, 'pieces/hand*', 'grip'], [210, 'pieces/eyes', 'waking']]}
L.save('The moon still holds the dish', spawn=[PRINT], when=WHEN, floor_tiles=8.4, look_at=[10.5, 10.5], actors=[{'use': SUN, 'at': [8, 8], 'angle': 0}], players=[{'at': [10, 4], 'angle': 1024}])
