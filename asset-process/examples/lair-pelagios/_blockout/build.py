"""Three places for Pelagios, crude: what IS it. light = a lighthouse fallen on the sea bed; hole = a hole in the sea; moult = inside the skin it has outgrown."""
import sys, os, json, math, random
sys.path.insert(0, '..')
import types; sys.modules['land'] = types.SimpleNamespace(tile=lambda x, y: {'high': 0})          # the blockouts took no account of the ground's height
from world import *
R = random.Random(4)
BOSS = {'use': '../../../pelagios', 'at': [7, 7], 'angle': 0}
def write(name, land, pieces):
    open(f'{name}/land.py', 'w').write(land); json.dump({'name': name, 'room': [ROOM, ROOM], 'land': 'land.py', 'pieces': pieces, 'actors': [BOSS], 'players': [{'at': [9, 3], 'angle': 1024}], 'look_at': [9.5, 8]}, open(f'{name}/ensemble.json', 'w'), indent=0)
def rel(rows, name): return [{**r, 'use': r['use'].split('/', 1)[1]} for r in rows]
for n in ('light', 'hole', 'moult'): os.makedirs(n, exist_ok=True)

# ------------------------------------------------ hole
WET, WET2, FOAM, D1, D2, D3 = h(5,2,30), h(5,2,25), h(33,2,100), h(35,4,24), h(35,4,34), h(33,4,48)
P = []
for i in range(12):
    p = Big(); p.part('sea'); A = [i * 30 + k * 6 for k in range(6)]
    def prof(t):
        w = .25 * math.sin(math.radians(t * 5)) + .15 * math.sin(math.radians(t * 11)); hh = 26 * math.sin(math.radians(t * 7))
        return [(11.6 + w, 0), (12 + w, 60), (12.2 + w, 250 + hh), (11.8 + w, 380 + hh), (11.7 + w, 420 + hh), (12.6 + w, 440 + hh), (13.6, 400), (14.2, 392), (14.2, 0)]
    p.sweep(prof, A, lambda b, k: [FOAM, D1 if b % 2 else D2, D2 if b % 2 else D3, D3, FOAM, D3, D2, D1, D1][k]); P += rel(p.emit(f'hole/sea{i}', 'Sea wall'), 'hole')
p = Big(); p.part('ship'); W1, W2, W3 = h(5,3,24), h(5,3,31), h(6,3,42)
L = []
for z, w, lo, hi in ((9.0, .1, 330, 560), (10, .9, 210, 520), (11.5, 1.6, 150, 490), (14, 2.1, 120, 470)):
    L.append([(-w*T, hi, z*T), (-w*.8*T, (lo+hi)/2, z*T), (0, lo, z*T), (w*.8*T, (lo+hi)/2, z*T), (w*T, hi, z*T)])
p.solid(L, lambda b, k: [W2, W1, W1, W2, W3][k]); p.beam((0, 520, 9.4*T), (0, 640, 6.6*T), 26, 26, W3, taper=.5); P += rel(p.emit('hole/ship', 'Bow'), 'hole')
p = Big(); p.part('spiral')
for s in range(3):
    pts = [(s * 120 + a, 2.2 + 7.0 * a / 330) for a in range(0, 331, 15)]
    for (a, r), (b, q) in zip(pts, pts[1:]):
        w = .16; p.apart = True; v = p.pts([at(a, r - w, 3), at(b, q - w, 3), at(b, q + w, 6), at(a, r + w, 6)]); p.apart = False; p.quad(*v, WET2)
P += rel(p.emit('hole/spiral', 'Combed sand'), 'hole')
write('hole', '''import math
def tile(x, y):
    dx, dy = x - 9.5, y - 9.5; r = math.hypot(dx, dy); t = {'rgb': '4a3a30', 'high': 0}
    if r > 13.2: t['high'] = 400
    if math.hypot(dx + .5, dy + .5) > 13: t['over'] = 576
    return t
''', P)

# ------------------------------------------------ light
P = []; ST, ST2, ST3 = h(26,1,34), h(26,1,28), h(24,1,44); LAMP = h(8,6,86)
p = Big(); p.part('floor')
for k, (r0, r1, n) in enumerate(((0.01, 2, 8), (2, 4.2, 14), (4.2, 6.6, 20), (6.6, 9, 26))):
    for i in range(n):
        a, b = 360 / n * i + 1 + k * 7, 360 / n * (i + 1) - 1 + k * 7; p.apart = True; v = p.pts([at(a, r0 + .05, 5), at(b, r0 + .05, 5), at(b, r1 - .05, 5), at(a, r1 - .05, 5)]); p.apart = False; p.quad(*v, (ST, ST2)[(i + k) % 2])
P += rel(p.emit('light/floor', 'Foundation'), 'light')
p = Big(); p.part('tower'); p.turned((0, 0, 14 * T), [(0, 330), (300, 280), (420, 270)], [ST2, ST3], 12)
p.turned((-5.5 * T, 170, 12.5 * T), [(0, 240), (400, 215), (900, 185)], [ST3, ST], 12, axis=(1, 0, -.35)); P += rel(p.emit('light/tower', 'Tower'), 'light')
p = Big(); p.part('lamp'); p.turned((1.6 * T, 40, 10.2 * T), [(0, 190), (40, 200), (60, 150), (260, 150), (280, 200), (380, 60)], [ST2, ST2, LAMP, ST2, ST2], 8, axis=(.25, .9, -.3)); P += rel(p.emit('light/lamp', 'Lantern', ambient=40), 'light')
for i in range(14):
    t = i * 360 / 14 + 12
    if abs((t + 180) % 360 - 180) < 28: continue
    p = Big(); p.part('kelp')
    for j in range(4):
        x, _, z = at(t + R.uniform(-7, 7), 10.6 + R.random() * 1.2); hh = R.randint(330, 560); p.beam((x, 0, z), (x + R.randint(-70, 70), hh, z + R.randint(-60, 60)), 34, 10, (h(17,4,22), h(15,4,28))[j % 2], taper=.4, roll=R.randint(0, 90))
    P += rel(p.emit(f'light/kelp{i}', 'Kelp', quiet=True), 'light')
write('light', '''import math
def tile(x, y):
    dx, dy = x - 9.5, y - 9.5; r = math.hypot(dx, dy); t = {'rgb': '24363c' if r > 9.5 else '3a4548', 'high': 80}
    if r > 10: t['high'] = 60 + 70 * math.sin(x * .5) * math.cos(y * .43) + max(0, r - 14) * 16
    return t
''', P)

# ------------------------------------------------ moult
P = []; S1, S2, S3, INK, RED = h(8,2,52), h(8,2,42), h(8,3,32), h(33,3,14), h(1,5,24)
for i in range(16):
    t = i * 22.5 + 11.25
    if i in (0, 15): continue
    p = Big(); p.part('rib'); big = 1 - .35 * (abs(t - 180) < 60); c = []
    for r, u, w, d in ((11.4, 0, 60, 50), (11.7, 200, 54, 44), (11.3, 400, 44, 34), (10.2, 560, 30, 22), (9.2, 620, 8, 8)):
        u *= big; o = at(t, r, u); a = math.radians(t); c.append([(o[0] + w * sx * math.cos(a) + d * sz * math.sin(a), o[1] - sz * d * .4 * (u > 0), o[2] - w * sx * math.sin(a) + d * sz * math.cos(a)) for sx, sz in ((-1, -.3), (0, -1), (1, -.3), (.8, 1), (-.8, 1))])
    p.solid(c, lambda b, k: (S2, S1, S1, S3, S2)[(k + b) % 5]); P += rel(p.emit(f'moult/rib{i}', 'Rib', quiet=True), 'moult')
p = Big(); p.part('mask')
def m(z, w, lo, hi): return [(-w*T, (lo+hi)/2, z*T), (-w*.7*T, hi*.94, z*T), (0, hi, z*T), (w*.7*T, hi*.94, z*T), (w*T, (lo+hi)/2, z*T), (w*.75*T, lo, z*T), (-w*.75*T, lo, z*T)]
p.solid([m(10.4, 2.4, 190, 380), m(11.2, 3.4, 170, 500), m(12.8, 4.0, 100, 600), m(14.5, 3.4, 0, 560)], lambda b, k: (S2, S1, S1, S2, S3, INK, S3)[k])
for s in (1, -1):
    p.solid([[(s*(1.1*T+x), 330+y, z*T) for x, y in ((-60, -10), (60, 50), (50, 8), (-30, -40))] for z in (10.5, 11.4)], INK)
    p.beam((s*2.6*T, 560, 11.6*T), (s*3.6*T, 600, 9.6*T), 22, 22, S3); p.beam((s*3.6*T, 600, 9.6*T), (s*3.6*T, 400, 9.2*T), 12, 12, S3); p.turned((s*3.6*T, 310, 9.2*T), [(0, 14), (40, 46), (90, 34), (110, 10)], h(6,5,40), 6)
    p.solid([m(10.2, .2, 60, 70)] and [[(s*x*T, u, z*T) for x, u, z in q] for q in (((3.3, 160, 13), (3.0, 90, 13), (3.4, 90, 14), (3.8, 160, 14)), ((2.2, 40, 9.8), (1.9, 0, 9.8), (2.4, 0, 10.4), (2.7, 60, 10.4)))], S3)
for i in range(9): x = (i - 4) * .5 * T; p.solid([[(x - 22, 200, 10.5*T), (x + 22, 200, 10.5*T), (x, 200, 10.8*T)], [(x - 2, 90 - (i % 2) * 30, 10.3*T), (x + 2, 90 - (i % 2) * 30, 10.3*T), (x, 90 - (i % 2) * 30, 10.35*T)]], h(8,2,76))
P += rel(p.emit('moult/mask', 'Old face'), 'moult')
write('moult', '''import math
def tile(x, y):
    dx, dy = x - 9.5, y - 9.5; r = math.hypot(dx, dy); t = {'rgb': '3c3436' if r < 10 else '26302e', 'high': 24}
    if r > 12: t['high'] = 24 + (r - 12) * 30 + 40 * math.sin(x * .7 + y * .4)
    return t
''', P)
