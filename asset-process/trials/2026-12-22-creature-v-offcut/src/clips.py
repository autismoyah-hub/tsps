"""Idle, walk, attack (rear, gape, snap), being hit, death (it flops like a landed fish). One set of functions for both forms; K scales distances."""
import math
from osrskit.rig import gait, key, more

S, TAU = math.sin, math.tau
ARM = {n: (f'arm{n}', f'fore{n}', f'fin{n}') for n in 'LR'}
BEND = {'L': (1.0, .55, .25), 'R': (-1.0, .55, .25)}          # the elbow goes out, up and a little back
SPINE = ('spine1', 'spine2', 'spine3', 'tail')


def make(R, s, FOOT, K):
    reach = {}
    cur = ['']

    def plant(p, n, d=(0, 0, 0), tip=0.):
        f = FOOT[n]; at = (f[0] + d[0] * K, f[1] + d[1] * K, f[2] + d[2] * K)
        C = R.J[f'fin{n}']['pivot']
        cy, sy = math.cos(math.radians(tip)), math.sin(math.radians(tip))
        du, db = C[1] - f[1], C[2] - f[2]
        wrist = (at[0] + C[0] - f[0], at[1] + du * cy - db * sy, at[2] + du * sy + db * cy)
        r = R.reach(p, ARM[n], wrist, BEND[n])
        R.put(p, f'fin{n}', wrist, (tip, 0, 0)); p[f'fin{n}.move'] = (0, 0, 0)
        reach[cur[0], n] = max(reach.get((cur[0], n), 0), float(r))

    def move(x=0, up=0, back=0): return (x * K, up * K, back * K)

    def spine(p, pitch=(0, 0, 0, 0), yaw=(0, 0, 0, 0), roll=(0, 0, 0, 0)):
        for j, a, b, c in zip(SPINE, pitch, yaw, roll): p[j] = (a, b, c)

    def off_floor(p):
        """Turn the backbone up (pitch -) link by link until nothing of it lies under the floor."""
        for i, j in enumerate(SPINE):
            chain = list(SPINE[i:])
            for _ in range(30):
                lo = R.low(p, s, chain)
                if lo >= -1: break
                a = p[j]; q = dict(p); q[j] = (a[0] - 2.5, a[1], a[2])
                if R.low(q, s, chain) <= lo + .01:                     # rolled on its side: turn it out sideways instead
                    c = dict(p); c[j] = (a[0], a[1] + 3, a[2]); d = dict(p); d[j] = (a[0], a[1] - 3, a[2])
                    q = max((c, d), key=lambda z: R.low(z, s, chain))
                    if R.low(q, s, chain) <= lo + .01: break
                p[j] = q[j]
        return p

    def play(name, holds, f, floor=True, **seq):
        cur[0] = name; t, keys = 0, {}
        for h in holds: keys[t] = off_floor(f(t)) if floor else f(t); t += h
        R.clip(name, t, keys, hold=holds, ease='hold', **seq)

    # ------------------------------------------------------------ idle: a fish out of water: it gulps, slaps its tail, looks about
    N = 120
    def idle(t):
        u = t / N; br = S(TAU * u * 3)
        look = key(t, (0, 0), (20, 0), (34, 14), (52, 14), (70, -12), (92, -12), (108, 0), (N, 0))
        gulp = key(t, (0, 0), (12, 0), (20, 1), (28, 0), (72, 0), (80, .8), (86, 0), (N, 0))
        p = {'body.move': move(0, 1.8 * br, 0), 'body': (1.5 * br + 5 * gulp, look, look * .2),
             'jaw': (-4 - 3 * br - 17 * gulp, 0, 0), 'crest': (4 * S(TAU * u * 2), 0, 3 * S(TAU * u * 3 - 1)),
             'lure1': (6 * S(TAU * u * 2 + .6), 0, 6 * S(TAU * u - .4)), 'lure2': (10 * S(TAU * u * 2 - .5), 0, 8 * S(TAU * u - 1.3))}
        slap = key(t, (0, 0), (40, 0), (52, 1), (58, 0), (64, .2), (70, 0), (N, 0))          # the tail lifts and slaps the floor once
        sw = S(TAU * u * 2)
        spine(p, (-2 * br - 9 * slap, -13 * slap, -15 * slap, -17 * slap), (6 * sw - look * .5, 7 * S(TAU * u * 2 - .8), 8 * S(TAU * u * 2 - 1.6), 9 * S(TAU * u * 2 - 2.4)))
        for n in 'LR': plant(p, n)
        return p
    play('idle', [5] * 24, idle)

    # ------------------------------------------------------------ walk: it hauls itself on the two fins, the head rolling over the planted one, the backbone swimming behind
    CYCLE, DUTY, HOLD = 24, .56, 2
    def body(u):
        a = TAU * u
        return {'body.move': (0, (5.5 * S(2 * a + 1.3) - 1) * K, 0), 'body': (-4 + 7 * S(2 * a - .2), 12 * S(a + .3), 10 * S(a + 1.9)),
                'jaw': (-7 - 5 * S(2 * a - 1.5), 0, 0), 'crest': (6 * S(2 * a - 2), 0, -9 * S(a + .9)),
                'lure1': (10 * S(2 * a - 1.4), 0, -9 * S(a + .9)), 'lure2': (16 * S(2 * a - 2.4), 0, -12 * S(a + .2)),
                'spine1': (-1, -13 * S(a + .3), 0), 'spine2': (2 * S(2 * a - 1), -16 * S(a - .7), 0), 'spine3': (3 * S(2 * a - 1.8), 17 * S(a - .3), 0), 'tail': (4 * S(2 * a - 2.6), 21 * S(a - 1.5), 0)}
    legs = [(ARM['L'], FOOT['L'], 0.0, BEND['L']), (ARM['R'], FOOT['R'], 0.5, BEND['R'])]
    cur[0] = 'walk'
    g = gait(R, legs, CYCLE, 4.0, DUTY, 21 * K, body, tip=34)
    R.sampled('walk', lambda t: off_floor(g(t)), CYCLE, HOLD)
    reach['walk', 'gait'] = float(g.reach)

    # ------------------------------------------------------------ attack: crouch, rear up gaping, POUNCE off both fins and snap shut as it lands, hop back
    def attack(t):
        k = lambda *p: key(t, *p)
        high = k((0, 0), (6, -10), (14, 14), (22, 16), (26, 40), (30, -9), (36, -7), (42, 9), (48, 0), (54, 0))
        fwd = k((0, 0), (6, -6), (14, -10), (22, -11), (26, 17), (30, 30), (36, 27), (48, 0), (54, 0))
        pitch = k((0, 0), (6, -10), (14, 36), (22, 40), (26, 4), (30, -22), (36, -14), (42, 8), (48, 0), (54, 0))
        gape = k((0, 0), (6, .2), (14, .9), (22, 1.0), (26, 1.05), (30, -.14), (34, .25), (38, -.04), (54, 0))
        shake = k((0, 0), (30, 0), (33, 1), (36, -1), (39, .5), (42, 0), (54, 0))
        p = {'body.move': move(0, high, -fwd), 'body': (pitch, 12 * shake, 9 * shake),
             'jaw': (-4 - 40 * gape, 0, 0), 'crest': (k((0, 0), (14, 20), (22, 22), (30, -24), (36, -14), (54, 0)), 0, 8 * shake),
             'lure1': (k((0, 0), (14, 24), (24, 34), (30, -30), (36, 12), (46, -6), (54, 0)), 0, 0), 'lure2': (k((0, 0), (16, 20), (26, 40), (32, -44), (38, 24), (48, -8), (54, 0)), 0, 0)}
        air = k((0, 0), (22, 0), (26, 1), (30, 0), (54, 0))
        lash = k((0, 0), (14, -.3), (22, -.4), (26, .3), (31, 1.0), (38, .7), (54, 0))                 # the backbone flicks up as it lands
        spine(p, (-20 * max(0, pitch) / 30 - 14 * lash + 6 * air, -6 * max(0, pitch) / 30 - 15 * lash, -17 * lash, -20 * lash), (10 * shake, -12 * shake, 12 * shake, -12 * shake))
        for n, sd in (('L', 1), ('R', -1)):
            out = k((0, 0), (6, 4), (14, 6), (22, 6), (26, 10), (30, 5), (36, 4), (48, 0), (54, 0))
            step = k((0, 0), (22, 0), (26, -2), (30, -25), (36, -25), (39, -24), (46, 0), (54, 0))
            lift = k((0, 0), (22, 0), (26, 33), (30, 0), (38, 0), (42, 11), (47, 0), (54, 0))
            plant(p, n, (sd * out, lift, step), tip=28 * air)
        return p
    play('attack', [3, 3, 3, 3, 4, 4, 2, 2, 2, 2, 2, 2, 3, 3, 4, 4, 4, 4], attack, priority=6)

    # ------------------------------------------------------------ being hit: knocked back on its spine, mouth open, one fin off the floor
    def defend(t):
        k = lambda *p: key(t, *p)
        a = k((0, 0), (4, .8), (8, 1.0), (14, .8), (30, 0))
        p = {'body.move': move(5 * a, 4 * a, 19 * a), 'body': (27 * a, 24 * a, -18 * a), 'jaw': (-4 - 26 * a, 0, 0), 'crest': (-28 * a, 0, -10 * a),
             'lure1': (k((0, 0), (4, -30), (12, 18), (20, -8), (30, 0)), 0, 0), 'lure2': (k((0, 0), (6, -36), (14, 26), (22, -10), (30, 0)), 0, 0)}
        curl = k((0, 0), (4, -.3), (10, 1), (18, .6), (30, 0))
        spine(p, (-14 * a - 4 * curl, -10 * curl, -14 * curl, -18 * curl), (-16 * curl, -18 * curl, -18 * curl, -16 * curl))
        plant(p, 'L', (6 * a, 14 * k((0, 0), (5, 1), (10, .8), (18, 0), (30, 0)), 7 * a))
        plant(p, 'R', (0, 0, 2 * a))
        return p
    play('defend', [2, 2, 2, 2, 3, 3, 4, 4, 4, 4], defend, priority=6)

    # ------------------------------------------------------------ death: like a landed fish: it leaps, flops, thrashes and ends belly up, gaping, then fades
    def dying(t):
        k = lambda *p: key(t, *p)
        roll = k((0, 0), (8, -12), (18, 80), (24, 58), (30, 126), (38, 100), (46, 172), (52, 152), (58, 164), (120, 164))
        hop = k((0, 0), (8, 18), (18, 0), (24, 22), (30, 0), (38, 15), (46, 0), (52, 5), (58, 0), (120, 0))
        lie = k((0, 0), (30, 0), (52, 1), (120, 1))
        p = {'body.move': move(k((0, 0), (18, 8), (30, 18), (46, 26), (120, 26)), 0, k((0, 0), (8, 9), (30, 4), (120, 4))),
             'body': (k((0, 0), (8, 30), (18, -8), (24, 14), (30, -6), (38, 9), (46, -8), (58, -10), (120, -10)), k((0, 0), (18, -14), (30, 12), (46, 24), (120, 24)), roll),
             'jaw': (k((0, -4), (8, -40), (18, -10), (24, -38), (30, -8), (38, -34), (46, -12), (58, -42), (66, -22), (76, -44), (86, -28), (96, -38), (120, -38)), 0, 0),
             'crest': (k((0, 0), (8, 24), (18, -20), (38, 40), (46, 80), (120, 80)), 0, 0),
             'lure1': (k((0, 0), (8, -34), (20, 30), (32, -60), (46, -84), (58, -88), (120, -88)), 0, k((0, 0), (40, 0), (58, -30), (120, -30))),
             'lure2': (k((0, 0), (10, -40), (22, 34), (34, -30), (50, 10), (68, -6), (84, 4), (120, 4)), 0, k((0, 0), (48, 0), (70, -20), (120, -20)))}
        wh = k((0, 0), (8, -.8), (18, 1), (24, -1), (30, .9), (38, -.8), (46, .5), (58, -.1), (66, .16), (74, 0), (86, .08), (96, 0), (120, 0))      # the backbone thrashes
        over = k((0, 0), (30, 0), (52, 1), (58, 1.06), (66, 1), (120, 1))            # belly up, the backbone's droop points at the sky: it lies back down
        spine(p, (18 * wh - 36 * over, 20 * wh - 15 * over, 18 * wh - 6 * over, 16 * wh), (13 * wh + 3 * lie, 16 * wh - 8 * lie, 18 * wh + 9 * lie, 20 * wh + 16 * lie))
        lo = R.low(p, s, ['body', 'jaw'])                          # whatever way up it is, the head lies on the floor
        x, up, b = p['body.move']
        p['body.move'] = (x, up - lo + (hop - 2 * lie) * K, b)
        for pass_ in range(3):                                                       # rolling over an arm, the head rides up onto it
            for n, sd in (('L', 1), ('R', -1)):
                C = R.J[f'fin{n}']['pivot']
                go = k((0, 0), (8, .3), (18, .6), (30, .8), (46, 1), (120, 1))
                flail = k((0, 0), (8, 1), (18, -.3), (24, 1), (30, -.2), (38, .8), (46, .1), (60, 0), (72, .28), (80, 0), (120, 0))
                top = R.world(p, 'body', R.J[f'arm{n}']['pivot'])
                jerk = k((0, 0), (62, 0), (68, 1), (74, 0), (82, .5), (88, 0), (120, 0))     # the last twitches of the fins in the air
                end = (top[0] - sd * 33 * K, top[1] + (10 if n == 'L' else 5) * K + 7 * K * jerk, top[2] + (3 if n == 'L' else 16) * K)    # limp fins in the air, the sides changed over
                w = [C[i] + (end[i] - C[i]) * go for i in range(3)]
                w = (w[0] + (top[0] - w[0]) * .15 * abs(flail), w[1] + 30 * K * max(0, flail), w[2] - 8 * K * flail)
                piv = R.J[f'arm{n}']['pivot']                                           # the elbow stays outward of the body however it has rolled
                side = R.world(p, 'body', (piv[0] + sd * 40, piv[1], piv[2] + 8))
                w = (w[0], max(9 * K, w[1]), w[2])
                R.reach(p, ARM[n], w, ((side[0] - top[0]) / 40, max(.5, (side[1] - top[1]) / 40 + .6 * go), (side[2] - top[2]) / 40 + .15))
                R.put(p, f'fin{n}', w, (22 * flail + (-40 if n == 'L' else -14) * go * go, (-sd * 70) * go, sd * 55 * go + 16 * sd * jerk)); p[f'fin{n}.move'] = p.get(f'fin{n}.move', (0, 0, 0))
            for _ in range(16):                                                          # the dead tail comes to rest on the floor, not above it
                if t < 58 or R.low(p, s, ['tail']) <= 2 or R.low(p, s, ['spine2', 'spine3', 'tail']) <= 0: break
                a = p['spine1']; p['spine1'] = (a[0] - 2, a[1], a[2])
            lo = R.low(p, s, ['armL', 'armR', 'foreL', 'foreR', 'finL', 'finR'])
            if lo >= -3 or pass_ == 2: break
            x, up, b = p['body.move']; p['body.move'] = (x, up - lo - 2, b)
        for chain in (list(SPINE), list(SPINE[1:]), list(SPINE[2:]), ['tail'], ['lure1', 'lure2']):   # the thrashing stays on the floor, whichever way up
            j = chain[0]
            for _ in range(24):
                lo = R.low(p, s, chain)
                if lo >= -2: break
                a = p[j]; tries = []
                for d in ((3, 0, 0), (-3, 0, 0), (0, 3, 0), (0, -3, 0)):
                    q = dict(p); q[j] = tuple(x + y for x, y in zip(a, d)); tries.append(q)
                best = max(tries, key=lambda q: R.low(q, s, chain))
                if R.low(best, s, chain) <= lo + .01: break
                p[j] = best[j]
        p['body.fade'] = k((0, 0), (86, 0), (108, 1), (120, 1))
        if 'bulb' in s.glows: p['bulb.fade'] = k((0, 0), (52, 0), (56, .7), (60, .1), (66, .8), (70, .25), (80, 1), (120, 1))
        return p
    play('death', [2] * 8 + [3] * 14 + [4] * 4 + [3] * 2 + [4] * 6 + [6] * 2 + [4] * 0, dying, floor=False, loop_frames=1, priority=6)

    print('reach over 1', {a: round(b, 3) for a, b in reach.items() if b > 1})
    for n in ('idle', 'walk', 'attack', 'defend', 'death'):
        c = R.clips[n]; lo = {}
        for t, p in c['keys'].items():
            for j in R.J:
                v = R.low(p, s, j)
                if v < lo.get(j, (0, 0))[0]: lo[j] = (v, t)
        print(n, c['length'], 'under floor:', {j: (round(v), t) for j, (v, t) in lo.items() if v < -3})
