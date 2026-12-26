"""Step 3 blockouts of the GROWN Quoit: three body plans, three paints, ~350 faces. usage: blockout.py A|B|C"""
import math, sys, json
from pathlib import Path
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h

HIDE, PALE, HORN = h(3, 2, 34), h(7, 2, 68), h(8, 3, 52)
V = sys.argv[1]


def body(s, rows):
    """rows: (back, ridge, keel, half width)"""
    cuts = []
    for back, top, bot, w in rows:
        H = top - bot
        cuts.append(s.cut([(0, top, back), (w * .6, top - .12 * H, back), (w, bot + .5 * H, back), (w * .7, bot + .14 * H, back), (0, bot, back)]))
    for a, b in zip(cuts, cuts[1:]): s.between(a, b, [HIDE, HIDE, PALE, PALE])
    return cuts


def tube(s, path, col, n=6, flat=1.0):
    R = []
    for i, (p, r) in enumerate(path):
        a = path[max(0, i - 1)][0]; z = path[min(len(path) - 1, i + 1)][0]
        R.append(s.ring(p, r * flat, r / flat ** .5, n, axis=tuple(z[k] - a[k] for k in range(3)), across=(1, 0, 0)))
    s.tube(R, col); s.cap(R[0], col if isinstance(col, int) else col[0])
    return R


def leg(s, q, pts, col):
    s.limb([((q * p[0], p[1], p[2]), p[3], p[4]) for p in pts], col, sides=4, stagger=False)


s = Skin(); s.part('body')
if V == 'A':      # stocky, round upright hoop from rump to shoulders
    cuts = body(s, [(-95, 120, 70, 26), (-60, 138, 48, 52), (-10, 120, 55, 40), (40, 112, 58, 38), (85, 118, 62, 44), (112, 104, 80, 20)])
    ring = [((0, 100, 92), 19), ((0, 148, 112), 14), ((0, 196, 86), 12), ((0, 214, 36), 12), ((0, 198, -14), 13), ((0, 160, -40), 15), ((0, 122, -46), 20)]
    head = (-95, 100); fl, hl = -58, 72
elif V == 'B':    # long and low, hoop sweeping forward low over the neck
    cuts = body(s, [(-110, 96, 60, 24), (-75, 108, 40, 46), (-20, 92, 42, 36), (40, 88, 44, 34), (95, 92, 48, 38), (128, 82, 64, 18)])
    ring = [((0, 80, 104), 17), ((0, 120, 136), 13), ((0, 160, 108), 11), ((0, 170, 40), 11), ((0, 160, -30), 11), ((0, 130, -62), 14), ((0, 98, -64), 18)]
    head = (-110, 78); fl, hl = -74, 88
elif V not in 'YO':             # hyena slope: high shoulders, tall narrow hoop standing on the withers
    cuts = body(s, [(-85, 150, 86, 24), (-55, 170, 56, 50), (-10, 140, 60, 38), (35, 112, 62, 32), (75, 100, 62, 34), (100, 90, 72, 16)])
    ring = [((0, 88, 84), 14), ((0, 140, 88), 11), ((0, 200, 56), 10), ((0, 250, 10), 11), ((0, 246, -30), 12), ((0, 200, -52), 14), ((0, 156, -44), 20)]
    head = (-85, 120); fl, hl = -52, 66
if V in ('D', 'E', 'F', 'G', 'H'):
    cuts = body(s, [(-88, 140, 76, 30), (-52, 162, 46, 56), (-8, 138, 52, 42), (35, 112, 62, 32), (78, 108, 58, 40), (104, 100, 72, 18)])
    ring = [((0, 96, 86), 24), ((0, 138, 108), 17), ((0, 190, 92), 13), ((0, 224, 48), 11), ((0, 222, -4), 11), ((0, 192, -40), 14), ((0, 150, -46), 24)]
    head = (-86, 112); fl, hl = -52, 70
    if V in 'GH':
        k = 1.0 if V == 'G' else 1.45
        ring = [((round(x * k), y, z), r) for x, ((_, y, z), r) in zip([0, 30, 36, 14, -18, -34, 0], ring)]
    if V == 'D': ring = [((round((y - 96) * .42), y, z), r) for (x, y, z), r in ring]
    if V == 'F': ring = [((round(34 * math.sin(math.pi * i / 6)), y, z), r) for i, ((x, y, z), r) in enumerate(ring)]
SC = 128
if V == 'Y':
    cuts = body(s, [(-30, 60, 30, 16), (-12, 68, 20, 26), (12, 62, 22, 22), (32, 58, 24, 22), (48, 50, 34, 10)])
    ring = [((0, 48, 40), 13), ((0, 72, 56), 11), ((0, 100, 46), 9), ((6, 112, 22), 8), ((4, 106, 0), 6), ((0, 92, -6), 3)]
    head = (-30, 54); fl, hl = -18, 32
if V == 'O':
    SC = 192
    cuts = body(s, [(-88, 146, 68, 36), (-52, 178, 38, 68), (-8, 148, 48, 46), (35, 114, 60, 32), (78, 110, 56, 42), (104, 100, 72, 18)])
    ring = [((0, 96, 86), 26), ((30, 148, 118), 20), ((40, 214, 100), 15), ((16, 252, 46), 13), ((-22, 248, -14), 13), ((-36, 212, -50), 16), ((0, 158, -46), 30)]
    head = (-86, 112); fl, hl = -52, 70
s.fan(cuts[0], (0, head[1], cuts and s.P[cuts[0][0]][2] - 4), HIDE); s.fan(cuts[-1], (0, s.P[cuts[-1][0]][1] - 10, s.P[cuts[-1][0]][2] + 8), HIDE)
s.part('ring')
tube(s, ring, [HIDE] * 2 + [HORN] * 3 if V == 'Y' else [HIDE] * 2 + [HORN] * 2 + [HIDE] * 2, flat=2.0 if V == 'E' else 1.6 if V in 'GHOY' else 1.25)
s.part('head')
b, y = head
rows = [(b + 6, y + 30, y - 8, 24), (b - 26, y + 24, y - 22, 34), (b - 52, y + 8, y - 24, 24), (b - 76, y - 6, y - 24, 14)]
if V in 'DEFGHO': rows = [(b + 6, y + 36, y - 12, 30), (b - 28, y + 30, y - 30, 42), (b - 56, y + 10, y - 32, 30), (b - 84, y - 8, y - 32, 18)]
if V == 'Y': rows = [(b + 4, y + 30, y - 8, 22), (b - 18, y + 26, y - 20, 30), (b - 36, y + 10, y - 20, 22), (b - 50, y - 4, y - 18, 12)]
hc = body(s, rows)
s.fan(hc[0], (0, y + 10, b + 16), HIDE); s.fan(hc[-1], (0, y - 20, b - 94 if V in 'DEFGHO' else b - 56 if V == 'Y' else b - 84), HORN)
for q in (1, -1):
    s.part('ear'); s.blade((q * 22, y + 22, b - 14), (q * 50, y + 42, b + 6), 12, (q * .3, 0, -1), HIDE, thick=6)
    if V != 'Y': s.part('tusk'); s.bar([(q * 12, y - 20, b - 62), (q * 18, y - 24, b - 76), (q * 20, y - 6, b - 82)], 4, PALE, n=3, w2=1)
    s.part('leg')
    if V == 'Y':
        leg(s, q, [(14, 46, -16, 9, 12), (20, 26, -12, 7, 8), (20, 9, -20, 6, 7), (20, 4, -23, 8, 10), (20, 0, -24, 8, 11)], HIDE)
        leg(s, q, [(14, 46, 30, 10, 15), (20, 26, 20, 7, 9), (20, 14, 38, 5, 7), (20, 4, 26, 8, 10), (20, 0, 25, 8, 11)], HIDE); continue
    if V == 'O':
        s.part('horns'); tube(s, [((q * 26, 150, -50), 17), ((q * 58, 172, -82), 14), ((q * 74, 164, -130), 11), ((q * 66, 130, -168), 8), ((q * 48, 92, -178), 2)], PALE, n=5)
        s.part('leg')
    top = 90 if V in 'AB' else 122
    leg(s, q, [(30, top, fl, 16, 24), (44, 52, fl + 10, 11, 14), (44, 16, fl - 2, 9, 10), (45, 6, fl - 6, 12, 15), (45, 0, fl - 8, 12, 17)], HIDE)
    leg(s, q, [(28, 92 if V in 'AB' else 80, hl, 18, 30), (40, 50, hl - 18, 11, 15), (38, 24, hl + 10, 8, 10), (40, 6, hl - 4, 12, 15), (40, 0, hl - 6, 12, 17)], HIDE)
s.shadow(*((34, 54, 0) if V == 'Y' else (72, 140, -10)))
m = s.finish()
d = Path(__file__).resolve().parent / ('b' + V); d.mkdir(exist_ok=True)
m.save(d / 'model.bin')
(d / 'asset.json').write_text(json.dumps(dict(name='Block ' + V, kind='creature', size=dict(Y=1, O=3).get(V, 2), scale=[SC, SC], ambient=25, contrast=25, models=['model.bin'], peers=dict(Y=[13028, 12980, 12977], O=[4005, 15625, 13812]).get(V, [13004, 16233, 3426]), clips={})))
print(V, len(m.F))
