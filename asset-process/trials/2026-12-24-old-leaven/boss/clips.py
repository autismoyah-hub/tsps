"""Old Leaven's clips. A body of dough: it squashes and stretches, the head comes late.
idle, walk, attack (plain blow), lob_warn+lob (pray missiles), knead_warn+knead (step off your tile), prove_warn+prove (come in close),
steam_warn+steam (baked only: get away), half (the oven takes him), block, death."""
import math
import numpy as np
from osrskit.rig import key, ease

S, C, TAU = math.sin, math.cos, math.tau
SIGN = 1
ARM = {n: ('arm' + n, 'fore' + n, 'hand' + n) for n in 'LR'}; Q = {'L': 1, 'R': -1}


def make(R, s):
    REST = {n: np.array(R.J['hand' + n]['pivot'], float) for n in 'LR'}
    reach = {}

    def pose(v, name='', t=0):
        """v: a dict of numbers and triples; see BASE"""
        p = {}
        sq, sw = v['sq'], v['sw']                      # height and width of the big loaf
        p['belly.scale'] = (sw, sq, sw)
        p['belly'] = (v['lean'] * .5, v['turn'] * .38, v['roll'] * .5)
        p['chest'] = (v['lean'] * .4, v['turn'] * .34, v['roll'] * .4)
        p['head'] = tuple(.5 * a for a in v['head'])          # the loaf has no neck: what was a nod is a shift of its top
        p['head.move'] = (0, v['headup'], v['headfwd'])
        hs = v['hs']; p['head.scale'] = (hs / sw ** .5, hs / sq ** .35, hs / sw ** .5)          # the crown gives with the rest: he is one lump
        p['jaw'] = (-.62 * v['jaw'], 0, 0)
        p['base.scale'] = (v['foot'], 1, v['foot'])
        p['base.move'] = v['move']
        p['peel'] = (v['peel'], 0, v['peel'] * .5)
        for n in 'LR':
            to = REST[n] + np.array(v['arm' + n], float) + np.array(v['move'], float)
            r = R.reach(p, ARM[n], tuple(to), (Q[n] * .9, .25, .35))
            if r > reach.get((name, n), 0): reach[(name, n)] = round(float(r), 2)
            p['hand' + n] = v['wr' + n]
        if v['lump'] is not None:
            R.put(p, 'lump', v['lump'][:3], (t * 9 % 360, 0, 0)); p['lump.scale'] = (v['lump'][3],) * 3
        else:
            p['lump.scale'] = (.02,) * 3; p['lump.move'] = v['move']                   # nothing of it is left to see in him
        if name != 'death':
            for k in range(6): p[f'cut{k}.scale'] = (.02,) * 3; p[f'cut{k}.move'] = v['move']          # the slices of his end: folded away
        if v['slim'] != 1:
            for n in 'LR': p['arm' + n + '.scale'] = (v['slim'],) * 3
        return p

    BASE = dict(sq=1., sw=1., lean=0., turn=0., roll=0., head=(0., 0., 0.), headup=0., headfwd=0., hs=1., jaw=0., foot=1., move=(0., 0., 0.), peel=0.,
                armL=(0., 0., 0.), armR=(0., 0., 0.), wrL=(0., 0., 0.), wrR=(0., 0., 0.), slim=1., lump=None)

    def mix(keys, t):
        """keys: [(cycle, {changes from BASE})]; each value eased between the keys that stand"""
        ks = [(c, dict(BASE, **d)) for c, d in keys]
        out = {}
        for f, b in BASE.items():
            if f == 'lump':
                out[f] = None
                for (c0, a), (c1, b1) in zip(ks, ks[1:]):
                    if c0 <= t <= c1 and (a[f] is not None or b1[f] is not None):
                        x = a[f] if a[f] is not None else b1[f]; y = b1[f] if b1[f] is not None else a[f]
                        u = 0 if c1 == c0 else (t - c0) / (c1 - c0)
                        out[f] = tuple(np.array(x, float) * (1 - u) + np.array(y, float) * u)
                continue
            pts = [(c, k[f]) for c, k in ks]
            out[f] = key(t, *pts) if len(pts) > 1 else pts[0][1]
        return out

    def clip(name, length, keys, hold=3, extra=None, **kw):
        def f(t):
            v = mix(keys, t)
            if extra: extra(t, v)
            return pose(v, name, t)
        times = list(range(0, length, hold))
        R.clip(name, length, {t: f(t) for t in times}, hold=hold, ease='hold', **kw)

    def idle_v(t):
        u = t / 120; br = S(TAU * u * 2)
        return dict(sq=1 + .028 * br, sw=1 - .014 * br, head=(1.5 * S(TAU * u * 2 - 1.1), 7 * S(TAU * u), 2.5 * S(TAU * u - .8)), headup=5 * S(TAU * u * 2 - 1.3),
                    jaw=5 + 4 * S(TAU * u * 2 - .5), armL=(0, 20 + 6 * S(TAU * u * 2 - .9), 0), armR=(0, 20 + 6 * S(TAU * u * 2 - 1.6), 0), peel=2 * S(TAU * u * 2 - 2))

    def idle(t): return pose(dict(BASE, **idle_v(t % 120)), 'idle', t)
    R.sampled('idle', idle, 120, 4)
    I = idle_v(0)

    # walk: throws its weight forward in a heave, the paws drag it, the sag follows
    def walk(t):
        u = t / 60; a = TAU * u
        v = dict(BASE, sq=1 + .075 * S(2 * a), sw=1 - .04 * S(2 * a), foot=1 - .06 * S(2 * a - .9), lean=-9 - 5 * S(2 * a - .5), roll=7 * S(a), turn=9 * C(a), head=(5 * S(2 * a - 1.6), -7 * C(a), -5 * S(a - .4)),
                 headup=9 * S(2 * a - 1.8), jaw=10 + 6 * S(2 * a - 1), peel=6 * S(2 * a - 2), move=(14 * S(a), 0, 0),
                 armL=(0, 45 + 110 * max(0, S(a)), -90 * C(a) - 20), armR=(0, 45 + 110 * max(0, -S(a)), 90 * C(a) - 20))
        return pose(v, 'walk', t)
    R.sampled('walk', walk, 60, 3)

    # the plain blow: the right paw up and back, then down flat in front
    # the plain blow, at a real blow's pace: he sinks and twists away, the right paw goes up and back, the whole loaf comes over with it, lies long, comes back past the stand
    back = dict(turn=-42, lean=22, roll=-12, sq=1.24, sw=.86, armR=(-90, 430, 190), armL=(-30, 90, -150), head=(16, 24, -12), headup=16, jaw=30, wrR=(50, 0, 0), peel=14)
    down = dict(turn=38, lean=-36, roll=12, sq=.7, sw=1.22, armR=(150, -10, -230), armL=(90, 150, 110), head=(-28, -22, 12), headup=-26, jaw=40, foot=1.1, peel=-20)
    clip('attack', 72, [(0, I), (9, dict(sq=.78, sw=1.14, lean=-18, turn=14, head=(-18, 10, 0), armR=(10, -20, 50), armL=(0, -10, 30), jaw=2)), (24, back), (30, dict(back, turn=-46, sq=1.28, roll=-14)),
                        (36, down), (45, dict(down, sq=.74, turn=42, head=(-16, -18, 8), headup=-10, jaw=18)), (57, dict(turn=-8, lean=8, sq=1.08, sw=.96, head=(8, 6, -3), armR=(20, 40, -40), jaw=10)), (72, I)],
         priority=6, sound=[(32, 2577, 12, 5)])
    # the same blow with its sign drawn out, as the fight plays it: up and held (swat_warn), down (swat)
    clip('swat_warn', 90, [(0, I), (12, dict(sq=.8, sw=1.12, lean=-18, turn=16, head=(-18, 10, 0), armR=(10, -20, 50), jaw=2)), (42, back), (90, dict(back, turn=-48, sq=1.3, lean=26, armR=(-80, 470, 200), jaw=38))], priority=6)
    clip('swat', 48, [(0, dict(back, turn=-48, sq=1.3, lean=26, armR=(-80, 470, 200), jaw=38)), (9, down), (21, dict(down, sq=.76, head=(-16, -18, 8), jaw=18)), (33, dict(turn=-8, lean=8, sq=1.08, sw=.96, armR=(20, 40, -40), jaw=10)), (48, I)],
         priority=6, sound=[(7, 2577, 12, 5)])

    # THROW (pray missiles): the left paw pinches a lump off his own belly, winds back, holds it up
    lump_at = lambda x, u, b, k=1.: (x, u, b, k)
    clip('lob_warn', 120, [(0, I), (24, dict(armL=(-200, 150, -40), turn=-6, head=(-14, -16, 0), jaw=8, sq=.96, sw=1.03, lump=lump_at(110, 225, -210, .5))),
                           (42, dict(armL=(-190, 170, -60), head=(-12, -14, 0), lump=lump_at(120, 250, -250, 1.1))),
                           (70, dict(armL=(40, 450, 90), turn=28, lean=12, sq=1.07, sw=.95, head=(8, -18, 6), jaw=22, armR=(-20, 80, -120), lump=lump_at(325, 610, -80, 1.5))),
                           (120, dict(armL=(50, 470, 120), turn=32, lean=14, sq=1.09, sw=.94, head=(10, -20, 7), jaw=30, armR=(-20, 90, -130), lump=lump_at(335, 640, -55, 1.7)))],
         extra=lambda t, v: v.update(headup=v['headup'] + (4 * S(t * .5) if t > 70 else 0)), priority=6)
    clip('lob', 60, [(0, dict(armL=(50, 470, 120), turn=32, lean=14, sq=1.09, sw=.94, head=(10, -20, 7), jaw=30, armR=(-20, 90, -130), lump=lump_at(335, 640, -55, 1.7))),
                     (9, dict(armL=(-110, 250, -230), turn=-24, lean=-22, sq=.88, sw=1.08, head=(-12, 14, -5), jaw=34, armR=(-40, 20, 60))),
                     (30, dict(armL=(-120, 120, -200), turn=-20, lean=-16, sq=.93, sw=1.04, head=(-8, 10, -3), jaw=12)), (60, I)], priority=6, sound=[(2, 2702, 12, 5)])

    # KNEAD (step off your tile): both paws high, he works the air as on a board, faster
    def kneading(t, v):
        if 36 <= t < 180:
            w = S((t - 36) * TAU / 30) ; v['armL'] = tuple(np.array(v['armL']) + (0, 75 * w, 0)); v['armR'] = tuple(np.array(v['armR']) + (0, -75 * w, 0))
            v['roll'] += 7 * w; v['headup'] += 6 * abs(w)
    up = dict(armL=(-20, 440, -60), armR=(20, 440, -60), lean=8, sq=1.12, sw=.92, head=(12, 0, 0), jaw=26)
    clip('knead_warn', 180, [(0, I), (36, up), (180, dict(up, lean=14, sq=1.18, sw=.89, armL=(-30, 520, 0), armR=(30, 520, 0), jaw=34, head=(16, 0, 0)))], extra=kneading, priority=6,
         sound=[(36, 2577, 10, 4), (66, 2577, 10, 4), (96, 2577, 10, 4), (126, 2577, 10, 4), (156, 2577, 10, 4)])
    down = dict(armL=(-40, -10, -190), armR=(40, -10, -190), lean=-30, sq=.74, sw=1.17, head=(-20, 0, 0), jaw=36, foot=1.1)
    clip('knead', 66, [(0, dict(up, lean=14, sq=1.18, sw=.89, armL=(-30, 520, 0), armR=(30, 520, 0), jaw=34, head=(16, 0, 0))), (9, down), (30, dict(down, sq=.79, sw=1.12, jaw=16)), (66, I)],
         priority=6, sound=[(6, 3905, 14, 6)])

    # PROVE (come in close): he rises and swells to half as big again
    def quake(t, v):
        if t > 80:
            a = min(1, (t - 80) / 120); v['roll'] += 3.5 * a * S(t * .9); v['sw'] += .018 * a * S(t * .55)
    big = dict(sw=1.5, sq=1.4, foot=1.34, slim=.9, hs=1.08, armL=(70, 330, 40), armR=(-70, 330, 40), lean=20, head=(30, 0, 0), headup=20, jaw=36, peel=14)
    crouch = dict(sq=.66, sw=1.2, lean=-22, turn=-24, head=(-30, -18, 8), headup=-26, jaw=0, armL=(-200, -10, 0), armR=(200, -10, 0), foot=1.1, peel=-20)
    # he knots himself down and away, then comes up through it, twisting, arms last, and stands swollen with his head back
    clip('prove_warn', 240, [(0, I), (36, crouch), (56, dict(crouch, sq=.6, sw=1.24, turn=-30)), (92, dict(sq=1.28, sw=.86, lean=8, turn=30, head=(6, 22, -8), jaw=14, armL=(20, 120, -120), armR=(-20, 120, -120), headup=10)),
                             (132, dict(big, turn=14, roll=8, sq=1.36, sw=1.3, armL=(60, 420, 20), armR=(-30, 260, -40))), (172, dict(big, turn=-14, roll=-9, sw=1.42, armL=(30, 260, -40), armR=(-60, 420, 20))),
                             (212, dict(big, turn=4, sw=1.52)), (240, dict(big, sw=1.58, sq=1.48, lean=24, hs=1.12))], extra=quake, priority=6)
    flat = dict(sw=1.3, sq=.56, hs=.94, armL=(110, -40, -80), armR=(-110, -40, -80), head=(-22, 0, 0), headup=-30, jaw=38, foot=1.35)
    clip('prove', 90, [(0, dict(big, sw=1.58, sq=1.48, lean=24, hs=1.12)), (6, flat), (30, dict(flat, sq=.64, jaw=20)), (60, dict(sq=1.09, sw=.95, headup=8)), (90, I)], priority=6, sound=[(2, 1045, 14, 6), (4, 3905, 14, 6)])

    # STEAM (baked: get away from him): he draws himself tight and shakes like a lid
    def lid(t, v):
        if t > 30:
            a = min(1, (t - 30) / 140); v['roll'] += 6 * a * S(t * 1.25); v['headup'] += 16 * a * max(0, S(t * .8)); v['turn'] += 3 * a * S(t * .63)
    tight = dict(sw=.86, sq=.86, armL=(-120, 130, -130), armR=(120, 130, -130), lean=-12, head=(-22, 0, 0), jaw=0, headup=-14, foot=.9)
    clip('steam_warn', 210, [(0, I), (36, tight), (210, dict(tight, sw=.82, sq=.82, lean=-18))], extra=lid, priority=6, sound=[(40, 1045, 10, 4)])
    boom = dict(sw=1.2, sq=1.2, hs=1.06, armL=(80, 320, 60), armR=(-80, 320, 60), lean=16, head=(30, 0, 0), headup=40, jaw=44, foot=1.12, peel=25)
    clip('steam', 78, [(0, dict(tight, sw=.82, sq=.82, lean=-18)), (6, boom), (36, dict(boom, headup=18, sw=1.12, sq=1.12, jaw=30)), (78, I)], priority=6, sound=[(2, 1053, 14, 6)])

    # HALF: the oven takes him: he reels, sinks almost flat, and heaves up again (changed on the server while he is low)
    def writhe(t, v):
        if t < 90: v['roll'] += 12 * S(t * .3) * min(1, t / 20); v['turn'] += 10 * S(t * .19)
    clip('half', 150, [(0, I), (18, dict(lean=18, head=(24, 0, 0), jaw=40, armL=(80, 300, 0), armR=(-80, 300, 0), sq=1.1, sw=.94)),
                       (54, dict(sq=.7, sw=1.18, head=(-24, 0, 0), headup=-20, jaw=30, armL=(60, -20, -40), armR=(-60, -20, -40), foot=1.2)),
                       (90, dict(sq=.6, sw=1.24, head=(-30, 0, 0), headup=-30, jaw=16, armL=(70, -30, -20), armR=(-70, -30, -20), foot=1.28)),
                       (120, dict(sq=1.2, sw=.9, head=(16, 0, 0), headup=20, jaw=34, armL=(20, 260, -80), armR=(-20, 260, -80))), (150, I)], extra=writhe, priority=8, sound=[(4, 1045, 14, 6)])

    clip('block', 36, [(0, I), (9, dict(sq=.93, sw=1.05, lean=10, head=(16, 6, 6), jaw=22, armL=(30, 40, 30), armR=(-30, 40, 30), peel=10)), (21, dict(sq=1.03, sw=.98, head=(-4, 0, 0))), (36, I)], priority=5)

    # RISE: he was the dough in the trough. He heaves up in it, pours over the front rim and stands. (The trough is 4 tiles behind where he fights.)
    low = dict(sq=.22, sw=.9, hs=.55, headup=-40, armL=(120, -40, 120), armR=(-120, -40, 120), foot=.5, peel=-40)
    clip('rise', 210, [(0, dict(low, move=(0, 70, 595))), (24, dict(low, sq=.45, sw=1.0, move=(0, 105, 595))), (36, dict(low, sq=.3, sw=1.06, move=(0, 95, 595))),
                       (66, dict(sq=.9, sw=.92, hs=.9, head=(8, 0, 0), jaw=6, armL=(40, -30, 40), armR=(-40, -30, 40), foot=.7, move=(0, 150, 570))),
                       (96, dict(sq=1.16, sw=.86, lean=-22, head=(-16, 0, 8), jaw=30, armL=(-30, 100, -120), armR=(30, 100, -120), foot=.7, move=(0, 200, 360))),
                       (120, dict(sq=.62, sw=1.22, lean=-10, head=(-22, 0, 0), headup=-20, jaw=20, armL=(40, -20, -90), armR=(-40, -20, -90), foot=1.25)),
                       (150, dict(sq=1.2, sw=.94, hs=1.06, lean=14, head=(30, 0, 0), headup=26, jaw=44, armL=(80, 330, 20), armR=(-80, 330, 20), peel=18)),
                       (180, dict(sq=1.16, sw=.96, hs=1.05, lean=12, head=(26, 0, -6), headup=20, jaw=40, armL=(90, 300, 10), armR=(-90, 300, 10), peel=-8)), (210, I)],
         priority=10, sound=[(30, 1045, 12, 5), (114, 3905, 14, 6), (146, 1053, 14, 6)])

    # DEATH: he goes up once, comes down as a loaf that stands quite still, and is SLICED: six slices go over backwards one after another, their crumb up to whoever cut them; the peel drops out of him
    for g in ('body', 'peel', 'slices', 'shade'): R.fade(g, [s.glows[g]])
    still = dict(sq=1.0, sw=1.0, armL=(20, -30, 0), armR=(-20, -30, 0), jaw=0)
    dk = [(0, I), (24, dict(sq=1.26, sw=.92, head=(26, 0, 0), headup=26, jaw=48, armL=(20, 300, 40), armR=(-20, 300, 40), lean=10, peel=10)), (36, dict(sq=1.28, sw=.91, head=(30, 0, 8), headup=30, jaw=44, armL=(40, 290, 40), armR=(-40, 310, 40), lean=12, peel=-6)),
          (48, dict(sq=.84, sw=1.08, head=(-16, 0, 0), headup=-10, jaw=6, armL=(40, -30, -30), armR=(-40, -30, -30))), (57, dict(still, sq=1.03)), (63, still), (270, still)]
    CUTS, LIE = 66, (40, 44, 48, 52, 57, 87)

    def death(t):
        p = pose(mix(dk, t), 'death', t); cut = t >= CUTS
        p['body.fade'] = 1. if cut else 0.; p['shade.fade'] = key(t, (0, 0.), (243, 0.), (264, 1.))
        p['slices.fade'] = 0. if not cut else -key(t, (0, 1.), (243, 1.), (264, 0.))
        p['peel.fade'] = key(t, (0, 0.), (243, 0.), (264, 1.))
        for k in range(6):
            p[f'cut{k}.scale'] = (1,) * 3 if cut else (.02,) * 3; t0 = CUTS + 6 + (5 - k) * 8; u = max(0., min(1., (t - t0) / 20)); a = LIE[k] * u * u
            if t > t0 + 20: a -= 5 * math.exp(-(t - t0 - 20) / 6) * abs(S((t - t0 - 20) * .35))
            p[f'cut{k}'] = (a * SIGN, 0, (1.5, -2, 1, 2.5, -1.5, 3)[k] * u); p[f'cut{k}.move'] = ((-6, 9, -3, 8, -8, 5)[k] * u, 0, 0)
        if cut:          # nothing holds the peel any more
            u = min(1., (t - CUTS) / 27); p['peel'] = (30 * SIGN * u, 0, -88 * u); p['peel.move'] = (330 * u, -432 * u * u, -250 * u)
        return p
    R.clip('death', 270, {t: death(t) for t in range(0, 270, 3)}, hold=3, ease='hold', priority=10, loop_frames=1, sound=[(48, 3905, 14, 6), (CUTS + 26, 2577, 12, 5), (CUTS + 42, 2577, 12, 5), (CUTS + 58, 2577, 12, 5)])
    R.write('clips')
    print('reach over 1:', {k: v for k, v in reach.items() if v > 1.02})
