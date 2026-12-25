"""Gravel's clips. Asleep he has no neck of his own: the head comes last and hangs. Pitch below nought leans forward. Times in client cycles, 30 a tick."""
import math
import numpy as np
from osrskit.rig import key, ease
from osrskit.down import Body
S, C, TAU = math.sin, math.cos, math.tau
Q = {'L': 1, 'R': -1}; ARM = {n: ('arm' + n, 'fore' + n, 'hand' + n) for n in 'LR'}; LEG = {n: ('thigh' + n, 'shin' + n, 'foot' + n) for n in 'LR'}


def make(R, s, only=None):
    HAND = {n: np.array(R.J['hand' + n]['pivot'], float) for n in 'LR'}; FOOT = {n: np.array(R.J['foot' + n]['pivot'], float) for n in 'LR'}
    GRIP = np.array(R.J['club']['pivot'], float); HEADC = np.array((-105., 33, -200)); REST = HEADC - GRIP; LONG = np.linalg.norm(REST); far = {}
    for k in range(3): R.fade(f'z{k}', [s.glows[f'z{k}']])
    R.fade('stone', [s.glows['stone']])
    B = dict(move=(0., 0., 0.), hips=(0., 0., 0.), belly=(0., 0., 0.), chest=(0., 0., 0.), neck=(0., 0., 0.), head=(0., 0., 0.), jaw=0., ear=(0., 0., 0.), hL=(0., 0., 0.), hR=(0., 0., 0.), eL=(.9, .1, .5), eR=(-.9, .1, .5), fL=(0., 0., 0.), fR=(0., 0., 0.), tL=0., tR=0., yL=0., yR=0., club=(-105., 33., -200.), twist=0., wL=(0., 0., 0.), keys=0., pin=0., breath=1.)
    ASLEEP = dict(hips=(0., 0., 0.), belly=(-1., 0., 4.), chest=(-3., 0., 6.), neck=(-3., 0., 9.), head=(-2., 6., 17.), jaw=-5., hL=(10., -12., -22.), hR=(6., -6., -10.), move=(0., -7., 0.))
    AWAKE = dict(hips=(0., 0., 0.), belly=(4., 0., 0.), chest=(5., 0., 0.), neck=(4., 0., 0.), head=(4., 0., 0.), jaw=-4., hL=(16., 6., -26.), hR=(0., 24., -26.), club=(-120., 90., -225.))

    def pose(v, name, t):
        p = {k: tuple(v[k]) for k in ('hips', 'belly', 'chest', 'neck', 'head')}; p['hips.move'] = tuple(v['move']); p['jaw'] = (v['jaw'], 0, 0); b = v['breath']; p['belly.scale'] = (1, 1, 1)
        del p['belly.scale']
        for n in 'LR': p['ear' + n] = (v['ear'][0], Q[n] * v['ear'][1], Q[n] * v['ear'][2])
        if not v['pin']:
            for n in 'LR':
                r = R.reach(p, ARM[n], tuple(HAND[n] + np.array(v['h' + n]) + np.array(v['move'])), v['e' + n]); far[name, 'arm' + n] = max(far.get((name, 'arm' + n), 0), r)
                p['foot' + n] = (0, 0, 0); r = R.plant(p, LEG[n], tuple(FOOT[n]), tuple(FOOT[n] + np.array(v['f' + n])), bend=-1, tip=v['t' + n]); far[name, 'leg' + n] = max(far.get((name, 'leg' + n), 0), r)
            p['handL'] = tuple(np.array(p.get('handL', (0, 0, 0))) + np.array(v['wL'])); g = R.world(p, 'club'); R.aim(p, 'club', tuple(REST), tuple(np.array(v['club']) - g), v['twist'])
        held = name == 'hurl_warn' and t >= 39 or name == 'hurl' and t < 6; p['stone.scale'] = (1,) * 3 if held else (.02,) * 3; p['stone.fade'] = -1 if held else 0; return p

    def mix(keys, t):
        ks = [(c, dict(B, **d)) for c, d in keys]
        return {f: key(t, *[(c, k[f]) for c, k in ks]) if len(ks) > 1 else ks[0][1][f] for f in B}

    def zeds(p, t, T, at=None):
        """three Z's that rise off his mouth one after another; none: they are not there"""
        for k in range(3):
            if T is None: p[f'z{k}.fade'] = 0; p[f'z{k}.scale'] = (.02,) * 3; continue
            u = (t / T + k / 3) % 1; m = R.world(p, 'head', (0, 400, -60)); p[f'z{k}.move'] = tuple(m - np.array((0, 400, -60)) + np.array((44 + 34 * u + 9 * S(TAU * u * 1.5), 82 * u - 6, -24))); p[f'z{k}.fade'] = -.72 * min(1, u * 6) * (1 if u < .72 else max(0, (1 - u) / .28)); q = .55 + .5 * u; p[f'z{k}.scale'] = (q if abs(p[f'z{k}.fade']) > .04 else .02,) * 3

    def add(v, **k):
        v = dict(v)
        for f, d in k.items(): v[f] = tuple(np.array(v[f], float) + np.array(d, float)) if isinstance(v[f], (tuple, list)) else v[f] + d
        return v

    def clip(name, L, keys, hold=3, extra=None, z=None, **kw):
        if only and name not in only: return
        out = {}
        for t in range(0, L, hold):
            v = mix(keys, t); v = extra(t, v) or v if extra else v; p = pose(v, name, t); zeds(p, t, z); out[t] = p
        R.clip(name, L, out, hold=hold, ease='hold', **kw)

    def doze(t, T=180):
        """a long breath: the belly first, the shoulders after it, the head last; twice in it he nods"""
        a = TAU * t / T; b = S(a); v = dict(B, **ASLEEP)
        return add(v, belly=(2.2 * b, 0, 1.5 * S(a - .4)), chest=(3.2 * S(a - .5), 0, 1.6 * S(a - .7)), neck=(2.5 * S(a - 1.), 0, 0), head=(4.5 * S(a - 1.5), 2 * S(a), 2.5 * S(a - 1.2)), jaw=-6 * max(0, S(a - .9)), move=(3 * S(a - .4), 2.4 * b, 0), hL=(2 * S(a - .8), 5 * S(a - .7), 4 * S(a - 1.2)), hR=(0, 2 * S(a - .7), 0), ear=(3 * S(a - 1.9), 0, 4 * S(a - 1.9)), keys=3 * S(a - 1))
    I = doze(0)
    clip('idle', 180, [(0, {})], hold=5, extra=lambda t, v: doze(t), z=180, loop=False)

    def stand(t, T=120):
        a = TAU * t / T; v = dict(B, **AWAKE)
        return add(v, belly=(1.5 * S(a), 0, 0), chest=(2.5 * S(a - .5), 0, 1.2 * S(a / 1 + 1)), head=(2 * S(a - 1.2), 5 * S(a), 0), hL=(0, 5 * S(a - .6), 0), hR=(0, 4 * S(a - .6), 0), club=(0, 5 * S(a - .6), 0), move=(0, 1.8 * S(a), 0), ear=(3 * S(a * 2), 0, 3 * S(a * 2 - 1)))
    W = stand(0)
    clip('idle_awake', 120, [(0, {})], hold=4, extra=lambda t, v: stand(t))

    def walk(t, T, asleep):
        a = TAU * t / T; v = dict(B, **(ASLEEP if asleep else AWAKE)); st = 64 if asleep else 60; up = 20 if asleep else 28
        def foot(ph):
            u = (t / T + ph) % 1
            return (0, 0, -st + 2 * st * (u / .62)) if u < .62 else (0, up * S(math.pi * (u - .62) / .38), st - 2 * st * ease((u - .62) / .38))
        fl, fr = foot(0), foot(.5); w = 10 if asleep else 5
        v = add(v, fL=fl, fR=fr, move=(15 * S(a - .5) if asleep else 9 * S(a - .5), -13 + 7 * C(2 * a + .5), 0), hips=(-3, 11 * C(a), 6 * S(a - .6)), belly=(-2, 0, -w * S(a - .8)), chest=(-3, -12 * C(a - .3), -w * S(a - 1.1)), neck=(0, 0, w * S(a - 1.6)), head=((7 if asleep else 3) * S(2 * a - 1.4), 0, (13 if asleep else 2) * S(a - 2)), jaw=-3 * S(2 * a - 1), ear=(6 * S(2 * a - 2), 0, 6 * S(2 * a - 2)), hL=(0, 8 + 8 * S(2 * a), 42 * C(a - .4)), keys=9 * S(2 * a - 1))
        if asleep: v = add(v, hR=(0, 4 * S(2 * a), -22 * C(a - .4)), club=(16 * S(a - 1), 0, -34 * C(a - .5)))
        else: v = add(v, hR=(0, 0, -18 * C(a - .5)), club=(0, 6 * S(2 * a), -20 * C(a - .5)))
        return v
    clip('walk', 60, [(0, {})], extra=lambda t, v: walk(t, 60, True), z=60)
    clip('walk_awake', 48, [(0, {})], extra=lambda t, v: walk(t, 48, False))

    # SWIPE (Protect from Melee): something tickles him; the club comes up and round behind him, hangs there, and comes across
    away = dict(ASLEEP, hips=(4, -16, 0), belly=(5, -14, -4), chest=(6, -20, -6), neck=(-6, 14, 4), head=(-18, 24, 12), jaw=-14, hR=(-30, 170, 92), hL=(-24, 60, -96), club=(-150, 420, 190), eR=(-.9, -.2, .4), move=(-8, 2, 10))
    over = dict(ASLEEP, hips=(-8, 18, 0), belly=(-10, 16, 4), chest=(-16, 24, 8), neck=(-6, -8, 4), head=(-8, -14, 8), jaw=-20, hR=(118, 26, -118), hL=(30, 20, 40), club=(140, 40, -260), eR=(-.9, .4, .1), move=(10, -16, -34), fR=(-6, 0, -62), tL=14, ear=(10, 0, 12))
    fly = dict(away, fR=(-4, 10, 14), tR=-8, chest=(8, -25, -8), belly=(6, -17, -5), hR=(-34, 184, 100), club=(-160, 440, 196))
    clip('swipe_warn', 120, [(0, I), (24, dict(ASLEEP, chest=(-13, 6, 8), head=(-22, 0, 20), hR=(10, 4, -14), move=(4, -10, 0))), (66, away), (120, dict(fly, fR=(0, 0, 0), tR=0))], z=None, priority=6)
    clip('swipe', 72, [(0, dict(fly, fR=(0, 0, 0), tR=0)), (3, fly), (7, dict(over, hR=(50, 90, -70), club=(-60, 180, -260), chest=(-6, 4, 0), belly=(-4, 4, 0), hips=(-3, 4, 0), fR=(-6, 34, -34))), (12, over), (24, dict(over, chest=(-18, 32, 10), hR=(126, 14, -100), club=(200, 34, -200), head=(-20, -20, 14))), (44, dict(ASLEEP, chest=(-12, 8, 8), hR=(40, 0, -40), club=(-20, 34, -230), fR=(-6, 0, -58), move=(8, -14, -20))), (56, dict(ASLEEP, fR=(-3, 16, -28), move=(4, -9, -8), chest=(-6, 3, 7))), (72, I)], z=None, priority=6)
    clip('attack', 84, [(0, I), (12, dict(ASLEEP, chest=(-13, 6, 8), move=(4, -10, 0))), (33, away), (39, fly), (43, dict(over, hR=(50, 90, -70), club=(-60, 180, -260), chest=(-6, 4, 0), fR=(-6, 34, -34))), (48, over), (58, dict(over, chest=(-18, 32, 10), hR=(126, 14, -100), club=(200, 34, -200))), (70, dict(ASLEEP, fR=(-3, 16, -28), move=(4, -9, -8), chest=(-6, 3, 7))), (84, I)], z=None, priority=6)

    # SNORE (Protect from Missiles): he draws his breath in, his back goes up and up, his head falls back; out comes the grit
    full = dict(ASLEEP, tL=12, tR=12, hips=(3, 0, 0), belly=(9, 0, 0), chest=(17, 0, 0), neck=(16, 0, 4), head=(26, 0, 8), jaw=-30, move=(0, 8, 14), hL=(34, 40, 20), hR=(-10, 12, -4), ear=(-16, 0, -10))
    def quiver(t, v): return add(v, jaw=5 * S(t * 1.7), head=(1.6 * S(t * 1.3), 0, 0), belly=(1.2 * S(t * 1.1), 0, 0)) if t > 18 else v
    clip('snore_warn', 120, [(0, I), (18, dict(ASLEEP, chest=(-12, 0, 6), head=(-22, 6, 18))), (96, full), (120, dict(full, chest=(19, 0, 0), head=(30, 0, 6), move=(0, 11, 17)))], extra=quiver, z=None, priority=6, sound=[(20, 11267, 12, 5), (62, 11267, 12, 5)])
    out = dict(ASLEEP, fL=(6, 0, -40), hips=(-6, 0, 0), belly=(-14, 0, 0), chest=(-20, 0, 0), neck=(6, 0, 0), head=(14, 0, 0), jaw=-38, move=(0, -10, -20), hL=(24, 10, 30), ear=(30, 0, 34))
    clip('snore', 84, [(0, dict(full, chest=(19, 0, 0), head=(30, 0, 6), move=(0, 11, 17))), (3, dict(full, fL=(4, 22, -14), chest=(4, 0, 0), jaw=-34, head=(24, 0, 4))), (6, out), (36, dict(out, chest=(-16, 0, 2), head=(4, 0, 6), jaw=-24)), (84, I)], extra=lambda t, v: add(v, jaw=8 * S(t * 1.6), ear=(0, 0, 12 * S(t * 1.9))) if t < 40 else v, z=None, priority=6, sound=[(2, 10768, 14, 6)])

    # TOPPLE (step out of his way): he nods deeper, rocks back on his heels, forward, back, and goes over like a door
    def rock(t, v): k = min(1, t / 50); return add(v, hL=(26 * k, 40 * k, 30 * k * S(t * .16)))
    fro = dict(ASLEEP, hips=(-7, 0, 0), belly=(-9, 0, 0), chest=(-12, 0, 0), head=(-26, 4, 14), move=(0, -8, -22), jaw=-12); back = dict(ASLEEP, hips=(8, 0, -2), belly=(7, 0, 0), chest=(6, 0, 0), neck=(-14, 0, 6), head=(-30, 8, 18), move=(0, 0, 26), jaw=-10, tL=10, tR=10)
    clip('topple_warn', 180, [(0, I), (30, fro), (66, back), (102, dict(fro, move=(0, -10, -30))), (150, dict(back, hips=(12, 0, -3), move=(0, 2, 38), tL=16, tR=16)), (180, dict(back, hips=(9, 0, -3), move=(0, 1, 32), tL=12, tR=12))], extra=rock, z=None, priority=6)
    start = dict(back, hips=(9, 0, -3), move=(0, 1, 32), tL=12, tR=12)
    P0 = pose(rock(180, mix([(0, start)], 0)), 'topple', 0); P1 = pose(I, 'topple', 0)
    BODY = Body(R, s, joints=[j for j in R.J if j[0] != 'z'])
    # flat on his belly: the whole of him turned over his toes
    FLAT = {'stone.scale': (.02,) * 3, 'hips': (-84, 0, 0), 'hips.move': (0, -58, -190), 'belly': (-3, 0, 0), 'chest': (4, 0, 0), 'neck': (14, 0, 6), 'head': (24, 22, 12), 'jaw': (-6, 0, 0), 'armL': (-26, 0, 46), 'foreL': (-30, 0, 20), 'armR': (-50, 0, -40), 'foreR': (-34, 0, -14), 'handL': (0, 0, 0), 'handR': (0, 0, 0), 'thighL': (4, 0, 6), 'thighR': (0, 0, -8), 'shinL': (6, 0, 0), 'shinR': (12, 0, 0), 'footL': (-40, 0, 0), 'footR': (-46, 0, 0), 'earL': (0, 0, 20), 'earR': (0, 0, -6), 'club': (0, 0, 0)}
    if only is None or 'topple' in only:
        print('flat', R.lay(FLAT, s, {'hips': (8, 0, 0), 'belly': (6, 0, 0), 'chest': (8, 0, 0), 'neck': (14, 8, 6), 'head': (16, 10, 8), 'armL': (30, 20, 30), 'foreL': (30, 0, 20), 'armR': (30, 20, 30), 'foreR': (30, 0, 20), 'club': (50, 30, 30), 'thighL': (8, 0, 8), 'thighR': (8, 0, 8), 'shinL': (12, 0, 0), 'shinR': (12, 0, 0), 'footL': (24, 0, 0), 'footR': (24, 0, 0)}, down={'belly': 2, 'chest': 1, 'head': 1, 'foreL': 1, 'foreR': 1, 'club': 1, 'shinL': 1, 'shinR': 1}, rounds=2500, body=BODY, root='hips'))
        a, b = R.world(FLAT, 'armL'), R.world(FLAT, 'armR'); print('shoulders on the floor', a.round(), b.round())          # his arms flung out before him, the club ahead of the right one
        R.reach(FLAT, ARM['L'], (float(a[0]) + 66, 46, float(a[2]) - 128), (1, .5, .2)); R.reach(FLAT, ARM['R'], (float(b[0]) - 62, 46, float(b[2]) - 96), (-1, .5, .2)); g = R.world(FLAT, 'club'); R.aim(FLAT, 'club', tuple(REST), tuple(np.array((-250., 38, float(b[2]) - 190)) - g))
    from osrskit.rig import between, more as more_; more = lambda p, e=None, **k: more_(dict(p), e, **k)
    LEGS = Body(R, s, joints=['hips', 'belly'] + [a + n for a in ('thigh', 'shin', 'foot') for n in 'LR'])
    def up(p):
        """nothing of his legs under the floor: he is lifted by as much"""
        lo = float(LEGS.points(p)[:, 1].min()); m = p['hips.move']; p['hips.move'] = (m[0], m[1] - min(0, lo), m[2]); return p
    def across(A, B, w):
        """from one pose on the floor to another: hands and club go over the ground, not through it"""
        p = up(between(A, B, w)); p['stone.scale'] = (.02,) * 3; W_ = lambda q, j, at=None: np.array(R.world(q, j, at)); arc = 26 * S(math.pi * w)
        for n in 'LR': a = W_(A, 'hand' + n); b = W_(B, 'hand' + n); c = a + (b - a) * w; c[1] = max(c[1] + arc, 58); R.reach(p, ARM[n], tuple(c), (Q[n] * .8, .5, .3))
        g = W_(p, 'club'); a = W_(A, 'club', HEADC); b = W_(B, 'club', HEADC); c = a + (b - a) * w; c[1] = max(c[1] + arc, 36); R.aim(p, 'club', tuple(REST), tuple(c - g)); return p
    def topple(t):
        if t < 12: p = up(between(P0, FLAT, (t / 12) ** 2))
        elif t < 20: p = more(FLAT, {'hips.move': (0, 16 * S(math.pi * (t - 12) / 8), 0), 'head': (8 * S(math.pi * (t - 12) / 8), 0, 0)})
        elif t < 96: b = S(TAU * (t - 20) / 76); p = more(FLAT, {'belly': (1.5 * b, 0, 0), 'chest': (-2 * b, 0, 0), 'head': (0, 0, 2 * b)})
        else:
            u = (t - 96) / 84; K = dict(ASLEEP, hips=(-52, 0, 0), belly=(-6, 0, 0), chest=(8, 0, 0), neck=(10, 0, 0), head=(-10, 0, 10), move=(0, -56, -16), hL=(20, 46, -150), hR=(-10, 40, -130), club=(-130, 34, -330), fL=(0, 0, 10), fR=(0, 0, 40), tL=20, tR=30)
            MID = pose(mix([(0, K)], 0), 'topple', 0); p = across(FLAT, MID, ease(min(1, u / .5))) if u < .5 else between(MID, P1, ease((u - .5) / .5))
        zeds(p, t, 180 if 20 < t < 100 else None); return p          # flat on his belly he snores on; while he strikes nobody sees a Z (six judges of six named it over a troll who stands and strikes)
    if only is None or 'topple' in only: R.clip('topple', 180, {t: topple(t) for t in range(0, 180, 3)}, hold=3, ease='hold', priority=6, sound=[(9, 3905, 15, 7)])

    # AWAKE. HURL (Protect from Missiles): a stone off the floor, back over the shoulder, thrown left-handed
    pick = dict(AWAKE, hips=(-26, 0, 0), belly=(-20, 10, 0), chest=(-22, 12, 6), neck=(18, 0, 0), head=(20, 0, 0), hL=(26, 2, -104), move=(0, -40, 6)); wind = dict(AWAKE, hips=(6, 18, 0), belly=(8, 16, 0), chest=(12, 26, 0), head=(0, -34, 0), jaw=-16, hL=(56, 226, 70), eL=(.9, -.3, .3), move=(0, 2, 12), ear=(-10, 0, 10))
    clip('hurl_warn', 120, [(0, W), (33, pick), (42, pick), (90, wind), (120, dict(wind, chest=(14, 31, 0), hL=(58, 236, 82)))], priority=6)
    thrown = dict(AWAKE, hips=(-10, -14, 0), belly=(-10, -14, 0), chest=(-16, -26, 0), head=(4, 26, 0), jaw=-26, hL=(-70, 60, -150), eL=(.9, .2, .2), move=(0, -8, -18))
    clip('hurl', 60, [(0, dict(wind, chest=(14, 31, 0), hL=(58, 236, 82))), (9, thrown), (24, dict(thrown, hL=(-90, 20, -130))), (60, W)], priority=6)
    # POUND (get away from him): both hands to the club, up over his head, and down
    high = dict(AWAKE, tL=16, tR=16, hips=(8, 0, 0), belly=(10, 0, 0), chest=(16, 0, 0), neck=(6, 0, 0), head=(10, 0, 0), jaw=-32, hR=(96, 254, -10), hL=(-92, 238, -30), eR=(-.9, .2, .1), eL=(.9, .2, .1), club=(-10, 560, 150), move=(0, 8, 16), ear=(-20, 0, 10))
    low = dict(AWAKE, fL=(16, 0, -36), fR=(-16, 0, -30), hips=(-20, 0, 0), belly=(-18, 0, 0), chest=(-26, 0, 0), neck=(18, 0, 0), head=(20, 0, 0), jaw=-34, hR=(96, -6, -170), hL=(-90, 16, -150), eR=(-.9, .2, .1), eL=(.9, .2, .1), club=(-6, 36, -345), move=(0, -34, -26), ear=(20, 0, -20))
    clip('pound_warn', 210, [(0, W), (36, dict(AWAKE, belly=(-8, 0, 0), chest=(-10, 0, 0), hR=(80, 20, -70), hL=(-70, 10, -60), club=(-20, 60, -250), move=(0, -10, 0))), (96, high), (210, dict(high, chest=(20, 0, 0), club=(-6, 560, 190), hR=(96, 262, 2), hL=(-92, 246, -18)))], extra=lambda t, v: add(v, club=(6 * S(t * 1.1), 0, 0), jaw=4 * S(t * .9)) if t > 100 else v, priority=6)
    clip('pound', 84, [(0, dict(high, chest=(20, 0, 0), club=(-6, 560, 190), hR=(96, 262, 2), hL=(-92, 246, -18))), (9, low), (15, dict(low, hR=(96, 4, -170), hL=(-90, 26, -150), club=(-6, 48, -345), move=(0, -30, -26))), (21, low), (42, low), (84, W)], priority=6, sound=[(6, 3905, 15, 7)])
    clip('swing', 84, [(0, W), (30, dict(away, **{k: (0., 0., 0.) for k in ('neck',)}, head=(4, 30, 0), jaw=-20)), (36, dict(fly, head=(4, 34, 0), neck=(0, 0, 0), jaw=-24)), (41, dict(over, hR=(50, 90, -70), club=(-60, 180, -260), chest=(-6, 4, 0), fR=(-6, 34, -34), head=(4, 6, 0), neck=(0, 0, 0))), (45, dict(over, head=(4, -16, 0), neck=(0, 0, 0))), (57, dict(over, chest=(-18, 32, 10), hR=(126, 14, -100), club=(200, 34, -200), head=(4, -20, 0), neck=(0, 0, 0))), (70, dict(AWAKE, fR=(-3, 16, -28), move=(4, -9, -8))), (84, W)], priority=6)
    clip('swing_warn', 120, [(0, W), (54, dict(away, neck=(0, 0, 0), head=(4, 30, 0), jaw=-20)), (120, dict(fly, neck=(0, 0, 0), head=(4, 34, 0), jaw=-26, fR=(0, 0, 0), tR=0))], priority=6)
    clip('swung', 60, [(0, dict(fly, neck=(0, 0, 0), head=(4, 34, 0), jaw=-26, fR=(0, 0, 0), tR=0)), (5, dict(over, hR=(50, 90, -70), club=(-60, 180, -260), chest=(-6, 4, 0), fR=(-6, 34, -34), head=(4, 6, 0), neck=(0, 0, 0))), (9, dict(over, neck=(0, 0, 0), head=(4, -16, 0))), (21, dict(over, chest=(-18, 32, 10), hR=(126, 14, -100), club=(200, 34, -200), head=(4, -20, 0), neck=(0, 0, 0))), (45, dict(AWAKE, fR=(-3, 16, -28), move=(4, -9, -8))), (60, W)], priority=6)

    # HE WAKES: a start, the head comes up, he looks one way and the other, sees whoever it is, and bawls
    clip('wake', 180, [(0, I), (15, dict(ASLEEP, chest=(-14, 0, 6), head=(-24, 6, 20))), (24, dict(AWAKE, chest=(12, 0, 0), head=(18, 0, 0), jaw=-20, move=(0, 14, 8), hL=(40, 60, 10), ear=(-20, 0, 20))), (51, dict(AWAKE, head=(6, 38, 6), neck=(4, 14, 0))), (66, dict(AWAKE, head=(6, 38, 6), neck=(4, 14, 0))), (90, dict(AWAKE, head=(6, -38, -6), neck=(4, -14, 0))), (102, dict(AWAKE, head=(6, -38, -6), neck=(4, -14, 0))),
                       (117, dict(AWAKE, head=(-4, 0, 0), chest=(-4, 0, 0), jaw=0, move=(0, -10, 0))), (132, dict(AWAKE, hips=(6, 0, 0), chest=(14, 0, 0), head=(20, 0, 0), jaw=-42, hL=(60, 80, 10), hR=(-30, 60, -20), club=(-190, 200, -160), ear=(24, 0, 20))), (159, dict(AWAKE, hips=(5, 0, 0), chest=(12, 0, 0), head=(18, 0, 0), jaw=-40, hL=(62, 84, 6), hR=(-32, 62, -20), club=(-192, 204, -160), ear=(24, 0, 20))), (180, W)],
         extra=lambda t, v: add(v, jaw=5 * S(t * 1.7), head=(0, 3 * S(t * 1.4), 0)) if 132 < t < 160 else v, priority=8, sound=[(126, 11268, 14, 6)])
    clip('block', 36, [(0, I), (9, add(I, chest=(8, 6, 0), head=(8, 0, -8), hL=(20, 20, 0))), (36, I)], z=None, priority=5)
    clip('block_awake', 36, [(0, W), (9, add(W, chest=(8, 6, 0), head=(8, 0, -8), hL=(20, 20, 0))), (36, W)], priority=5)

    # LYING: on the side the gravel sticks to, knees drawn up, his cheek on the club
    SIDE = {'stone.scale': (.02,) * 3, 'hips': (0, 0, 90), 'hips.move': (0, -70, 10), 'belly': (-3, 0, 0), 'chest': (-5, 0, 0), 'neck': (-4, 0, 0), 'head': (-4, 0, -4), 'jaw': (-7, 0, 0), 'thighL': (28, 0, 0), 'thighR': (52, 0, 6), 'shinL': (-40, 0, 0), 'shinR': (-66, 0, 0), 'footL': (0, 0, 0), 'footR': (6, 0, 0), 'armL': (70, 0, 10), 'foreL': (60, 0, 0), 'armR': (58, 0, 20), 'foreR': (50, 0, 0), 'handL': (0, 0, 0), 'handR': (0, 0, 0), 'earL': (0, 0, 0), 'earR': (0, 0, 0), 'club': (0, 0, 0)}
    make.side = SIDE
    if only is None or {'lie', 'rise', 'death'} & set(only):
        SIDE = make.lie = lying(R, s, SIDE); T = 180
        def lie(t): a = TAU * t / T; p = more(SIDE, {'belly': (2.5 * S(a), 0, 1.5 * S(a)), 'chest': (3 * S(a - .5), 0, 2 * S(a - .4)), 'armR': (3 * S(a - .6), 0, -3 * S(a - .4)), 'head': (1.5 * S(a - 1), 0, 0), 'jaw': (-7 * max(0, S(a - .9)), 0, 0)}); return p
        def z_(p, t): zeds(p, t, T); return p
        R.clip('lie', T, {t: z_(lie(t), t) for t in range(0, T, 5)}, hold=5, ease='hold', sound=[(30, 11267, 9, 3)], loop_frames=T // 5)          # round and round by itself: he sleeps in it
        SIT = pose(mix([(0, dict(ASLEEP, hips=(-40, 0, 6), belly=(-10, 0, 4), chest=(-6, 0, 4), neck=(4, 0, 0), head=(-12, 0, 16), move=(24, -62, 10), hL=(24, 50, -120), hR=(-6, 44, -110), club=(-130, 34, -300), fL=(0, 0, 0), fR=(0, 0, 26), tL=8, tR=24))], 0), 'rise', 0); FLAT0 = lie(0)
        def rise(t):
            if t < 36: p = more(FLAT0, {'armR': (-14 * S(math.pi * t / 36), 0, 8 * S(math.pi * t / 36)), 'head': (6 * S(math.pi * t / 18), 0, 0)})
            elif t < 96: p = across(FLAT0, SIT, ease((t - 36) / 60))
            elif t < 108: p = more(SIT, {'head': (-5 * S(math.pi * (t - 96) / 12), 0, 0)})
            else:
                u = (t - 108) / 72; p = between(SIT, pose(doze(0), 'rise', 0), ease(u)) if u < 1 else pose(add(doze(0), move=(10 * S(math.pi * (t - 180) / 30), 0, 0), chest=(0, 0, 5 * S(math.pi * (t - 180) / 30)), head=(-6 * S(math.pi * (t - 180) / 30), 0, 0)), 'rise', t)
            zeds(p, t, 180); return p
        R.clip('rise', 210, {t: rise(t) for t in range(0, 210, 3)}, hold=3, ease='hold', priority=10)
        # THE END: he yawns, has had enough, kneels, lays his club down, his cheek on it, and sleeps
        yawn = pose(mix([(0, dict(AWAKE, belly=(8, 0, 0), chest=(16, 0, 0), neck=(10, 0, 0), head=(22, 0, 8), jaw=-46, hL=(20, 190, -90), eL=(.9, -.2, .2), move=(0, 6, 10), ear=(-10, 0, -30)))], 0), 'death', 0); droop = pose(mix([(0, dict(ASLEEP, move=(4, -10, 0)))], 0), 'death', 0); W0 = pose(W, 'death', 0)
        def death(t):
            for (t0, a), (t1, b) in zip(D, D[1:]):
                if t <= t1: p = (across if t0 >= 174 else between)(a, b, ease((t - t0) / (t1 - t0))); break
            else: p = lie(t - D[-1][0])
            if t > 60 and t < 78: p = more(p, {'jaw': (4 * S(t * 1.1), 0, 0)})
            zeds(p, t, None if t < 215 else 180); return p
        D = [(0, W0), (12, more(W0, {'chest': (-8, 0, 0), 'head': (-10, 0, 0)})), (48, yawn), (78, yawn), (114, droop), (165, SIT), (174, SIT), (219, lie(0))]
        R.clip('death', 399, {t: death(t) for t in range(0, 399, 3)}, hold=3, ease='hold', priority=10, loop_frames=60, sound=[(45, 11267, 12, 5), (210, 3905, 10, 3), (270, 11267, 10, 4)])
    R.write('clips'); print('reach over 1:', {k: round(float(v), 2) for k, v in far.items() if v > 1.01})


def lying(R, s, G):
    """found by the kit: his left side on the floor, the club under his cheek"""
    p = dict(G); print('lying', R.lay(p, s, {'hips': (0, 0, 12), 'belly': (10, 6, 10), 'chest': (12, 6, 12), 'neck': (14, 6, 14), 'head': (14, 8, 14), 'thighL': (20, 0, 14), 'thighR': (24, 0, 20), 'shinL': (20, 0, 0), 'shinR': (24, 0, 0), 'footL': (20, 0, 0), 'footR': (24, 0, 0), 'armL': (30, 20, 30), 'foreL': (40, 0, 20), 'armR': (30, 20, 30), 'foreR': (40, 0, 20)}, down={'hips': 2, 'belly': 2, 'chest': 1, 'armL': 1, 'thighL': 1, 'shinL': 1, 'footL': 1}, rounds=3000, root='hips', body=Body(R, s, joints=[j for j in R.J if j[0] != 'z' and j not in ('club',)])))
    # the club lies on the floor before him, its head where his cheek comes down; one hand still on it, the other under his chin
    w = lambda j, q=None: np.array(R.world(p, j, q)); cheek = w('head', (30, 330, -100)); hip = w('hips'); q = 1 if cheek[0] > hip[0] else -1
    wool = np.array((cheek[0] + 6 * q, 44, cheek[2] - 8)); grip = np.array((wool[0] - q * 128, 30, wool[2] - 26)); hand = grip + np.array((-14 * q, 36, 6))
    print('cheek', cheek.round(), 'hip', hip.round(), 'shoulders', w('armL').round(), w('armR').round())
    R.reach(p, ('armR', 'foreR', 'handR'), tuple(hand), (0, .8, -.6)); R.reach(p, ('armL', 'foreL', 'handL'), tuple(np.array((cheek[0] - q * 40, 62, cheek[2] + 20))), (0, .2, -1))
    g = w('club'); R.aim(p, 'club', (21, -39, -164), tuple(wool - g)); return p
