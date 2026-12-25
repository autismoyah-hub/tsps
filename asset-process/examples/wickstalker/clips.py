"""Idle, walk, rack sweep (attack), rear-and-slam (special), death."""
import math
from osrskit.rig import gait, key, carriage, strike, more

S, TAU = math.sin, math.tau
LAMPS = ('lamp1', 'lamp2', 'lamp3', 'lamp4')


def make(R, s, FEET, HIND, K, SHIFT):
    front = {n: (f'fu{n}', f'fl{n}', f'fp{n}') for n in 'LR'}
    hind = {n: (f'hu{n}', f'hl{n}', f'hp{n}') for n in 'LR'}
    hook = {l: R.J[l]['pivot'] for l in LAMPS}
    reach = {}
    cur = ['idle']

    def plant(p, leg, foot, d=(0, 0, 0), tip=0.):
        r = R.plant(p, leg, foot, (foot[0] + d[0], foot[1] + d[1], foot[2] + d[2]), 1, tip=tip)
        reach[cur[0], leg[0]] = max(reach.get((cur[0], leg[0]), 0), r)

    def stand(p, ff={}, hf={}):
        for n in 'LR':
            plant(p, front[n], FEET[n], ff.get(n, (0, 0, 0))); plant(p, hind[n], HIND[n], hf.get(n, (0, 0, 0)))
        return p

    def lamps(p, swing):
        """Each lantern hangs where its hook has gone and stays upright but for its swing: swing(i) -> (pitch, roll)."""
        yaw = sum(p.get(j, (0, 0, 0))[1] for j in R.chain('head'))
        for i, l in enumerate(LAMPS):
            pitch, roll = swing(i)
            R.put(p, l, R.world(p, 'head', hook[l]), (pitch, yaw, roll))
        return p

    def play(name, holds, f, **seq):
        t, keys = 0, {}
        cur[0] = name
        for h in holds: keys[t] = f(t); t += h
        R.clip(name, t, keys, hold=holds, ease='hold', **seq)

    # ------------------------------------------------------------ idle: breathing, searching the dark for a light
    def idle(t):
        u = t / 160; br = S(TAU * u * 3)
        look = key(t, (0, 0), (10, 0), (44, -13), (62, -13), (108, 11), (126, 11), (158, 0), (160, 0))
        p = {'hip.move': (0, -1.2 - 1.2 * br, 0), 'loin': (.8 * br, 0, 0), 'chest.move': (0, 1.6 * br, 0), 'chest': (1.2 * br, look * .15, 0),
             'neck': (-2 + 3 * S(TAU * u + .5) - .8 * br, look * .55, 0), 'head': (key(t, (0, 0), (44, 7), (70, 4), (96, -5), (124, 8), (160, 0)), look * .55, look * .25),
             'jaw': (-3 - 3 * br - key(t, (0, 0), (104, 0), (114, 16), (128, 0), (160, 0)), 0, 0),
             'beard': (3 * S(TAU * u * 3 - 1.2), 0, 2 * S(TAU * u - .8)), 'mantleL': (0, 0, -2 * S(TAU * u * 3 - .7)), 'mantleR': (0, 0, 2 * S(TAU * u * 3 - .7)),
             'tail1': (2 * br, 9 * S(TAU * u * 2), 0), 'tail2': (0, 9 * S(TAU * u * 2 - .9), 0), 'tail3': (0, 10 * S(TAU * u * 2 - 1.8), 0),
             'earL': (0, 0, key(t, (0, 0), (30, 0), (34, 22), (40, -4), (46, 0), (160, 0))), 'earR': (0, 0, key(t, (0, 0), (110, 0), (115, -22), (122, 3), (128, 0), (160, 0))),
             'flame2.fade': key(t, (0, 0), (60, 0), (64, .45), (68, .05), (72, .35), (78, 0), (160, 0))}
        stand(p)
        return lamps(p, lambda i: (3.5 * S(TAU * u * 3 + i * 1.9), 5 * S(TAU * u * 2 + i * 1.4)))
    play('idle', [5] * 32, idle)

    # ------------------------------------------------------------ walk: heavy, low, the lanterns knocking
    legs = [(front[n], FEET[n], None, 1) for n in 'LR'] + [(hind[n], HIND[n], None, 1) for n in 'LR']; BACK, CYCLE = 219, 48
    base = carriage(legs, BACK, 'heavy', pelvis='hip', between=['loin'], neck=['neck'], head='head', tail=['tail1', 'tail2', 'tail3'], duty=.62, low=.07, bob=.075)
    def body(u):
        a = TAU * u
        return more(base(u), {'neck': (-4, 0, 0), 'jaw': (-6 - 4 * S(2 * a - 1.4), 0, 0), 'beard': (13 * S(2 * a - 1.6), 0, 8 * S(a - 1.2)), 'mantleL': (0, 0, -4 - 7 * S(2 * a - 1.5)), 'mantleR': (0, 0, 4 + 7 * S(2 * a - 1.5)),
                    'earL': (0, 0, 9 * S(2 * a - 2)), 'earR': (0, 0, -9 * S(2 * a - 2))})
    g = gait(R, legs, CYCLE, 4.0, .62, 27, body, tip=28)
    def walk(t):
        p = g(t); a = TAU * t / CYCLE
        return lamps(p, lambda i: (19 * S(2 * a - 1.4 - i * .7), 17 * S(a - 1.0 - i * 1.3)))
    R.sampled('walk', walk, CYCLE, 3)
    from osrskit.onto import strut          # 22 December, evening: a real walker's hips, chest and head under the walk; the feet on the floor as they were
    print(strut(R, R.skin, 'walk', 'drake', BACK, pelvis='hip', between=['loin'], neck=['neck'], head='head', limbs=[l[0] for l in legs], k=1.2, flex=1.4, lift=1.6, hang=dict(tail1=20, tail2=16)))
    reach['walk', 'gait'] = g.reach

    # ------------------------------------------------------------ attack: head down to one side, then the whole rack swept up and across
    # The body sinks back and shoots out over a fore foot, one hind leg trailing (strike); neck, head and all that hangs on them are its own
    A = strike(R, legs, BACK, 'lunge', 78, .385, pelvis='hip', between=['loin'], stand=idle(0))
    def rack(t):
        k = lambda *p: key(t, *p)
        p = A(t); more(p, {'hip.move': (k((0, 0), (22, -14), (26, -12), (30, 12), (44, 9), (78, 0)), 0, 0), 'loin': (0, k((0, 0), (22, -5), (30, 6), (78, 0)), 0), 'chest': (0, k((0, 0), (22, -8), (30, 9), (78, 0)), k((0, 0), (22, -3), (30, 4), (78, 0)))})
        p.update({'neck': (k((0, -2), (10, -18), (22, -28), (26, -18), (30, 27), (44, 21), (62, 2), (78, -2)), k((0, 0), (10, -24), (22, -44), (26, -20), (30, 26), (44, 22), (78, 0)), k((0, 0), (22, -12), (30, 14), (44, 10), (78, 0))),
             'head': (k((0, 0), (10, -6), (22, -12), (26, -4), (30, 22), (44, 15), (62, 0), (78, 0)), k((0, 0), (22, -22), (26, -8), (30, 14), (44, 11), (78, 0)), k((0, 0), (22, -26), (26, -10), (30, 30), (44, 22), (64, -4), (78, 0))),
             'jaw': (k((0, -3), (10, -14), (22, -6), (28, -6), (32, -30), (44, -26), (56, -2), (64, -12), (78, -3)), 0, 0),
             'beard': (k((0, 0), (22, -6), (30, -20), (36, 26), (46, -12), (58, 7), (78, 0)), 0, k((0, 0), (22, 10), (34, -18), (48, 10), (60, -4), (78, 0))),
             'mantleL': (0, 0, k((0, 0), (20, -13), (26, -13), (32, 6), (40, -10), (52, 0), (78, 0))), 'mantleR': (0, 0, k((0, 0), (20, 13), (26, 13), (32, -6), (40, 10), (52, 0), (78, 0))),
             'tail1': (k((0, 0), (22, 22), (34, -6), (44, 10), (78, 0)), k((0, 0), (22, 24), (34, -28), (48, 14), (78, 0)), 0), 'tail2': (k((0, 0), (24, 18), (38, -10), (78, 0)), k((0, 0), (26, 22), (40, -28), (56, 12), (78, 0)), 0),
             'tail3': (k((0, 0), (28, 16), (44, -12), (78, 0)), k((0, 0), (30, 20), (46, -26), (62, 10), (78, 0)), 0),
             'earL': (0, 0, k((0, 0), (16, -26), (44, -18), (78, 0))), 'earR': (0, 0, k((0, 0), (16, 26), (44, 18), (78, 0)))})
        sw = lambda i: (k((0, 0), (22, 8), (28, 12), (32, -52 - 6 * i), (40, 34), (50, -20), (62, 10), (78, 0)), k((0, 0), (22, 16), (28, 20), (34, -55 + 7 * i), (44, 36), (56, -18), (68, 7), (78, 0)))
        return lamps(p, sw)
    play('attack', A.hold, rack, priority=6); reach['attack', 'strike'] = A.reach

    # ------------------------------------------------------------ special: rears up bellowing, every flame gutters, and comes down on you
    def rear(t):
        k = lambda *p: key(t, *p)
        up = k((0, 0), (8, .2), (34, 1.0), (58, 1.06), (62, .85), (66, 0), (120, 0))        # how far reared
        dn = k((0, 0), (60, 0), (66, 1.0), (80, .9), (108, .12), (120, 0))                   # how far slammed
        shake = S(TAU * (t - 36) / 10) if 34 <= t <= 58 else 0
        p = {'hip.move': (0, -1 - 26 * up - 19 * dn, k((0, 0), (10, 14), (34, 22), (60, 18), (66, -30), (82, -26), (110, -4), (120, 0))),
             'hip': (27 * up - 2.5 * dn, 0, 0), 'loin': (15 * up - 3 * dn, 3 * shake, 0), 'chest': (10 * up - 6 * dn, 3 * shake, 2 * shake),
             'neck': (-2 + k((0, 0), (10, -22), (24, -6), (36, 2), (58, 6), (62, 18), (66, -11), (80, -10), (104, 0), (120, 0)), 12 * shake, 0),
             'head': (k((0, 0), (10, -10), (28, 2), (36, 8), (58, 10), (66, 17), (80, 10), (120, 0)) - 24 * up, 9 * shake, 10 * shake),
             'jaw': (k((0, -3), (10, -4), (26, -8), (34, -38), (58, -36), (64, -10), (68, -18), (84, -14), (100, -3), (120, -3)), 0, 0),
             'beard': (-30 * up + k((0, 0), (64, 0), (70, 24), (80, -14), (92, 7), (120, 0)), 0, 6 * shake),
             'mantleL': (0, 0, -15 * up - 5 * abs(shake) + k((0, 0), (64, 0), (70, -14), (82, 5), (96, 0), (120, 0))),
             'mantleR': (0, 0, 15 * up + 5 * abs(shake) - k((0, 0), (64, 0), (70, -14), (82, 5), (96, 0), (120, 0))),
             'tail1': (k((0, 0), (34, -58), (58, -56), (68, 26), (86, 6), (120, 0)), 10 * shake, 0), 'tail2': (k((0, 0), (38, -12), (62, -10), (72, 26), (92, 0), (120, 0)), 10 * shake, 0),
             'tail3': (k((0, 0), (42, -8), (66, -6), (76, 24), (98, 0), (120, 0)), 8 * shake, 0),
             'earL': (0, 0, -24 * up), 'earR': (0, 0, 24 * up)}
        for i in range(3):                      # the flames gutter while it bellows
            p[f'flame{i + 1}.fade'] = (.7 if (t // 4 + i) % 3 == 0 else .2 if (t // 4 + i) % 3 == 1 else 0) if 30 <= t < 58 else 0
        air = k((0, 0), (8, 0), (22, 1), (58, 1), (66, 0), (120, 0))
        for n, sd in (('L', 1), ('R', -1)):
            plant(p, hind[n], HIND[n])
            if air > 0:                          # forelegs leave the ground and paw at the air, one after the other
                paw = S(TAU * (t - 20) / 24 + (0 if sd > 0 else math.pi)) if 22 <= t <= 58 else 0
                q = dict(p); keep = cur[0]; cur[0] = 'air'; plant(q, front[n], FEET[n]); cur[0] = keep
                curl = ((34 + 16 * paw, 0, -sd * 9 * air), (-52 - 20 * paw, 0, 0), (28 + 8 * paw, 0, 0))
                for j, c in zip(front[n], curl): p[j] = tuple(a + (b - a) * air for a, b in zip(q[j], c))
            else:
                plant(p, front[n], FEET[n], (sd * 4 * dn, 0, -14 * dn))
        sw = lambda i: (k((0, 0), (20, 24), (34, -18 + 9 * i), (46, 20), (58, -14), (62, 10), (68, -60 - 5 * i), (78, 40), (90, -24), (104, 9), (120, 0)) + 14 * shake * (-1) ** i,
                        18 * shake * (1 if i % 2 else -1) + k((0, 0), (64, 0), (72, (-1) ** i * 34), (84, -(-1) ** i * 22), (98, (-1) ** i * 9), (120, 0)))
        return lamps(p, sw)
    play('special', [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 2, 2, 2, 3, 3, 4, 4, 4, 4, 4, 5, 5, 5, 6], rear, priority=6)

    # ------------------------------------------------------------ death: it goes down on its chest, the lanterns spill and go out one by one
    REST = [(132, 22, -196), (-148, 22, -150), (168, 20, -82), (-96, 16, -236)]
    REST = [(x * K, u * K, (b + SHIFT) * K) for x, u, b in REST]
    LIE = [(8, -86), (-30, 94), (40, -90), (-80, 72)]

    def dying(t, drop=None):
        k = lambda *p: key(t, *p)
        fall = k((0, 0), (14, 0), (26, .28), (34, .30), (52, 1.04), (58, .96), (64, 1.0), (200, 1.0))          # the body to the floor
        rear_ = k((0, 0), (24, 0), (40, .15), (60, 1.04), (66, .97), (72, 1.0), (200, 1.0))                    # hips later than chest
        p = {'hip.move': (k((0, 0), (14, -6), (40, 4), (64, 12), (200, 12)), -2 - 31 * fall - 31 * rear_, k((0, 0), (10, 20), (30, 8), (60, -6), (200, -6))),
             'hip': (k((0, 0), (10, 7), (30, -4), (50, -3), (66, 0), (200, 0)), 0, k((0, 0), (40, 0), (66, -7), (200, -7))),
             'loin': (k((0, 0), (10, 4), (50, -2), (200, 0)), 0, k((0, 0), (40, 0), (66, -3), (200, -3))),
             'chest': (k((0, 0), (10, 8), (24, -5), (52, -3), (66, 1), (200, 1)), k((0, 0), (64, 6), (200, 6)), k((0, 0), (44, 2), (66, -4), (200, -4))),
             'neck': (k((0, -2), (10, 26), (20, 18), (36, -6), (56, -10), (64, -17), (74, -26), (86, -30), (200, -30)), k((0, 0), (10, -8), (20, 10), (40, 6), (66, 26), (200, 26)), k((0, 0), (44, 0), (68, 24), (76, 18), (86, 22), (200, 22))),
             'head': (k((0, 0), (10, 18), (20, 10), (40, -4), (56, 4), (66, 14), (78, 10), (88, 14), (200, 14)), k((0, 0), (20, 8), (66, 14), (200, 14)), k((0, 0), (36, -6), (60, 28), (74, 44), (82, 36), (92, 42), (200, 42))),
             'jaw': (k((0, -3), (10, -36), (24, -14), (40, -14), (58, -2), (66, -16), (90, -4), (200, -4)), 0, 0),
             'beard': (k((0, 0), (10, -20), (30, 10), (56, 34), (72, 52), (200, 52)), 0, 0), 'beard.move': (0, 48 * fall, 0),
             'mantleL': (0, 0, k((0, 0), (10, -14), (50, 4), (62, -16), (78, -9), (200, -9))), 'mantleR': (0, 0, k((0, 0), (10, 14), (50, -4), (62, 16), (78, 9), (200, 9))),
             'tail1': (k((0, 0), (10, 24), (40, -10), (60, -52), (68, -44), (76, -50), (200, -50)), k((0, 0), (60, 0), (80, 34), (200, 34)), 0),
             'tail2': (k((0, 0), (14, 24), (50, -6), (74, -12), (200, -12)), k((0, 0), (66, 0), (88, 30), (200, 30)), 0),
             'tail3': (k((0, 0), (20, 20), (60, -6), (84, 8), (200, 8)), k((0, 0), (72, 0), (94, 26), (200, 26)), 0),
             'earL': (0, 0, k((0, 0), (10, -28), (60, 10), (200, 14))), 'earR': (0, 0, k((0, 0), (10, 28), (60, -10), (200, -14)))}
        fwd, out = k((0, 0), (30, 0), (56, 1), (200, 1)), k((0, 0), (40, 0), (66, 1), (200, 1))
        for n, sd in (('L', 1), ('R', -1)):
            plant(p, front[n], FEET[n], (0, 0, -42 * fwd)); plant(p, hind[n], HIND[n], (0, 0, 24 * out))
            for j, amt in ((front[n][0], 16 * fwd), (hind[n][0], 26 * out)): p[j] = (p[j][0], p[j][1], p[j][2] - sd * amt)
        for n in (1, 2, 3):                                             # one flame after another: gutter, flare, out
            a = 60 + 24 * n
            p[f'flame{n}.fade'] = k((0, 0), (a - 14, 0), (a - 11, .6), (a - 8, 0), (a - 5, .7), (a - 3, .15), (a, 1), (200, 1))
        p['eyes.fade'] = k((0, 0), (136, 0), (140, .7), (142, .2), (148, 1), (200, 1))
        p['body.fade'] = k((0, 0), (146, 0), (169, 1), (200, 1))
        yaw = sum(p.get(j, (0, 0, 0))[1] for j in R.chain('head'))
        for i, l in enumerate(LAMPS):                                    # spill: off the hook, onto the floor, on their sides
            a = 34 + 5 * i; w = k((0, 0), (a, 0), (a + 20, 1), (200, 1)); w2 = w * w
            hk = R.world(p, 'head', hook[l]); rx, ru, rb = REST[i]
            bounce = k((0, 0), (a + 20, 0), (a + 25, 11), (a + 30, 0), (200, 0))
            at = [hk[0] + (rx - hk[0]) * w, hk[1] + (ru - hk[1]) * w2 + bounce, hk[2] + (rb - hk[2]) * w]
            pitch, roll = LIE[i]
            turn = (pitch * w + 26 * S(t / 4 + i) * max(0, 1 - t / 50), yaw * (1 - w), roll * w2 + 18 * S(t / 5 + 2 * i) * max(0, 1 - t / 40))
            R.put(p, l, at, turn)
            low = R.low(p, s, l)
            if low < 1: R.put(p, l, (at[0], at[1] + 1 - low, at[2]), turn)
        return p
    holds = [3] * 24 + [4] * 6 + [4, 4, 4, 4, 4, 4, 4, 4] + [5] * 6 + [6] * 2
    play('death', holds, dying, loop_frames=1, priority=6)

    print('reach over 1', {a: round(float(b), 3) for a, b in reach.items() if b > 1 and a[0] != 'air'})
    for n in ('idle', 'walk', 'attack', 'special', 'death'):
        c = R.clips[n]; lo = {}
        for t, p in c['keys'].items():
            for j in R.J:
                v = R.low(p, s, j)
                if v < lo.get(j, (0, 0))[0]: lo[j] = (v, t)
        print(n, 'under floor:', {j: (round(v), t) for j, (v, t) in lo.items() if v < -3})
    last = R.clips['death']['keys']; t = max(last)
    print('death end lows', {j: round(R.low(last[t], s, j)) for j in ('chest', 'loin', 'hip', 'head', 'jaw', 'tail3', 'fuL', 'flL', 'huL')})
