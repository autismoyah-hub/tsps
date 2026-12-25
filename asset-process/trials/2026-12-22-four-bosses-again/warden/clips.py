"""How the Sand Warden moves: everything he does is done with the two hands and what is in them. Shut they are the cell. He opens them and it is out; he turns them over and they are shut on you."""
import math
import numpy as np
from osrskit.rig import key, gait, more, between, euler, carriage
import rigdef
from rigdef import C as CELL, FING, ARM, LEGS
S, C, PI, T = math.sin, math.cos, math.pi, math.tau
V = lambda *a: np.array(a, float)
SIDE = {'L': 1, 'R': -1}; CC = V(*CELL)
def bump(t, a, b, c, d): return 0. if t <= a or t >= d else key(t, (a, 0.), (b, 1.), (c, 1.), (d, 0.))
def damp(t, t0, per, life): return 0. if t < t0 else math.exp(-(t - t0) / life) * S(T * (t - t0) / per)
def turn(axis, deg):
    a = math.radians(deg); x = V(*axis) / np.linalg.norm(axis); K = np.array(((0, -x[2], x[1]), (x[2], 0, -x[0]), (-x[1], x[0], 0))); return np.eye(3) + S(a) * K + (1 - C(a)) * K @ K
def animate(R, s):
    R.fade('body', [s.glows['body']]); R.fade('light', [s.glows['light']]); W0 = {n: V(*R.J['hand'+n]['pivot']) for n in 'LR'}
    def fingers(p, n, out, curl=None, each={}):
        """out > 0: the fingers of this hand open away from the light; curl: their outer halves (default the same)"""
        q = SIDE[n]
        for i, (a, _, _) in enumerate(FING):
            t = math.radians(a); d = V(q * S(t), 0, -C(t)); side = np.cross(V(0, 1, 0), d); o, c = each.get(i, (0, 0)); p[f'f{i}{n}'] = tuple(float(x) for x in euler(turn(side, out + o))); p[f'g{i}{n}'] = tuple(float(x) for x in euler(turn(side, (out if curl is None else curl) + c)))
    def hands(p, at=(0, 0, 0), pitch=0., part=0., roll=0., yaw=0., pole=(.85, -.35, .35), only='LR'):
        """both hands as one cell: moved by `at` from where it is held, tipped by `pitch` (-180: upside down over what lies under it), drawn apart by `part`, each turned by `roll` (palms to the front) and yaw"""
        for n in only:
            q = SIDE[n]; M = turn((1, 0, 0), pitch) @ turn((0, 0, 1), -q * roll) @ turn((0, 1, 0), q * yaw); w = CC + V(*at) + turn((1, 0, 0), pitch) @ (W0[n] - CC) + V(q * part, 0, 0)
            R.reach(p, ARM[n], tuple(w), (q * pole[0], pole[1], pole[2])); R.put(p, 'hand'+n, tuple(R.world(p, 'hand'+n)), M); p['hand'+n+'.move'] = (0, 0, 0); R.share(p, 'arm'+n, 'sh'+n)
        return p
    def fire(p, t, at=(0, 0, 0), k=1., tall=1., lean=(0, 0)):
        """the prisoner: never still. at: from where he is held"""
        R.put(p, 'fire', tuple(CC + V(*at)), (lean[0], 0, lean[1])); f = 1 + .09 * S(T * t / 11) + .05 * S(T * t / 7 + 1); p['flame.scale'] = (k * (1.03 - .06 * S(T * t / 11)), k * tall * f, k * (1.03 - .06 * S(T * t / 11))); p['flame'] = (4 * S(T * t / 13), 7 * S(T * t / 24), 5 * S(T * t / 9)); return p
    def skirt(p):
        """the foot of the robe stands on the floor, follows half of what the foot under it does and half of what the hips do, and lies in folds when he sinks"""
        hip = R.world(p, 'pelvis') - V(*R.J['pelvis']['pivot'])
        for n in 'LR':
            f = R.world(p, 'foot'+n) - V(*R.J['foot'+n]['pivot']); o = V(*R.J['skirt'+n]['pivot']); R.put(p, 'skirt'+n, tuple(o + V(hip[0] * .4 + f[0] * .5, max(0, f[1]) * .35, hip[2] * .4 + f[2] * .5)), (0, 0, 0)); k = max(.22, min(1.06, 1 + hip[1] / 270)); p['skirt'+n+'.scale'] = (1 + .3 * max(0, 1 - k), k, 1 + .3 * max(0, 1 - k))
        return p
    def feet(p, off={}, tip={}):
        for l, f, _, b in LEGS: n = l[0][-1]; R.plant(p, l, f, tuple(V(*f) + V(*off.get(n, (0, 0, 0)))), b, tip=tip.get(n, 0.))
        return skirt(p)
    def held(p):                                          # where the cell rides when the trunk moves: with the chest, but level
        M, t = R.frame(p, 'chest'); return (M @ CC + t - CC)
    def action(name, f, holds, **kw):
        times = [sum(holds[:i]) for i in range(len(holds))]; K = {t: f(t) for t in times}; L = [(round(min(R.low(K[t], s, [j]) for j in R.J if j not in ('fire', 'flame'))), t) for t in times]; print(name, sum(holds), 'lowest', min(L)); R.clip(name, sum(holds), K, hold=list(holds), ease='hold', **kw); return K

    # ---- idle: he looks into his hands; now and then it leaps and he tightens them, finger after finger; then he looks at you
    def idle(t):
        u = t / 120; b = S(T * u * 2); b1 = S(T * u * 2 - .9); leap = bump(t, 58, 66, 70, 82); grip = bump(t, 64, 72, 84, 100); up = bump(t, 12, 22, 44, 56)
        p = {'pelvis.move': (4 * S(T * u), -3 - 3 * b, 0), 'waist': (.8 * b, 0, -.8 * S(T * u)), 'chest': (1.6 * b1 - 5 * grip, 2 * S(T * u), 0), 'neck': (9 * up - 5 * grip, 5 * up, 0), 'head': (12 * up - 7 * grip + 1.5 * b, 9 * up - 4 * leap, 4 * S(T * u - 1))}
        h = held(p) * .75 + V(3 * leap * S(T * t / 5), 3 * b1, 0)
        hands(feet(p), h, 0, 0)
        for n in 'LR': fingers(p, n, 2.5 * b1 + 7 * leap - 7 * grip, 1.5 * b1 + 5 * leap - 8 * grip, {i: (-6 * bump(t, 60 + 5 * i, 66 + 5 * i, 76 + 3 * i, 94), -8 * bump(t, 60 + 5 * i, 66 + 5 * i, 76 + 3 * i, 94)) for i in range(4)})
        return fire(p, t, h + V(0, 10 * leap, 0), 1 + .10 * leap - .08 * grip, 1 + .28 * leap)
    R.sampled('idle', idle, 120, 4)

    # ---- walk: long steps under the robe, bent over the light, which he carries level and which streams behind
    CY = 72; base = carriage(LEGS, 470, 'biped', pelvis='pelvis', between=['waist'], chest='chest', neck=['neck'], head='head', bob=.075, side=.085, roll=8, low=.045, k=1.35)
    g = gait(R, LEGS, CY, 4.0, .58, 62, base, tip=26)
    def walk(t):
        u = t / CY; p = g(t); p['neck'] = tuple(V(*p['neck']) + V(-3, 0, 0)); h = held(p) * V(.8, .7, .5) + V(22 * S(T * u - .7), 15 * S(2 * T * u - 1.2), 24 * S(2 * T * u - .3)); hands(p, h, 5 * S(2 * T * u - .8), 0, 0)
        for n in 'LR': fingers(p, n, 3 * S(2 * T * u - 1.4) + SIDE[n] * 2 * S(T * u - 1), 3 * S(2 * T * u - 1.9))
        skirt(p); return fire(p, t, h + V(0, 0, 6), 1., 1., (20 + 6 * S(2 * T * u - 1.2), 6 * S(T * u - 1)))
    R.sampled('walk', walk, CY, 3); print('walk reach', round(g.reach, 3))

    # ---- attack: he folds round the cell and winds it to his left hip, swings it up behind his shoulder and squeezes till it is nearly out, steps in and hurls it across you: every finger lets go and it
    # leaps out as far as it can; the far hand runs on, the near one catches it again; he gathers it finger after finger. 68 cycles, blow at 33
    def attack(t):
        k = lambda *q: key(t, (0, 0.), *q, (68, 0.)); out = k((29, 0), (33, 1), (40, .92), (49, .30), (56, 0)); sq = k((9, .5), (19, .8), (28, 1), (31, .6), (33, 0), (50, 0), (57, .7), (62, .2)); shk = S(T * t / 4) * (sq * .5 + out * .5)
        p = {'pelvis.move': (k((9, 26), (19, 34), (28, 22), (33, -14), (42, -40), (55, -8)), k((9, -48), (19, -12), (28, 14), (33, -54), (40, -48), (48, -26), (57, -20)), k((9, 20), (19, 34), (28, 40), (33, -66), (40, -62), (50, -14), (58, 6))), 'pelvis': (k((9, -3), (19, 5), (28, 9), (33, -9), (48, -2)), k((9, -14), (19, -20), (28, -17), (33, 11), (42, 19), (56, -5)), 0),
             'waist': (k((9, -13), (19, 4), (28, 14), (33, -17), (40, -14), (49, 3), (58, -4)), k((9, -14), (19, -18), (28, -13), (33, 13), (42, 18), (56, -6)), k((9, -8), (19, -6), (28, 5), (33, 5), (42, 9), (56, -4))), 'chest': (k((9, -17), (19, 6), (28, 18), (33, -19), (40, -15), (49, 5), (58, -7)), k((9, -12), (19, -17), (28, -10), (33, 14), (42, 18), (56, -7)), k((9, -9), (19, -10), (28, 6), (33, 6), (42, 11), (56, -5))),
             'neck': (k((9, -8), (19, 0), (28, -8), (33, 16), (48, 4), (58, -8)), k((9, 12), (28, 16), (33, -10), (42, -18), (56, 4)), 0), 'head': (k((9, -8), (19, 4), (28, -8), (33, 20), (48, 6), (58, -10)), k((9, 16), (28, 18), (33, -12), (42, -22), (56, 6)), 1.5 * shk + k((9, 8), (28, -7), (42, 9)))}
        at = V(k((9, 66), (19, 104), (28, 78), (33, -10), (42, -96), (55, -20)) + 2 * shk, k((9, -46), (19, 40), (28, 150), (33, 26), (42, -24), (50, 0), (58, 14)), k((9, 70), (19, 120), (28, 96), (33, -120), (42, -74), (52, 0), (58, 20)))
        fl, fr = k((8, 0), (16, 1), (29, 1), (34, 0)), k((29, 0), (34, 1), (48, 1), (56, 0)); feet(p, {'L': (18 * fl, 34 * (bump(t, 8, 12, 12, 16) + bump(t, 29, 32, 32, 35)), 58 * fl), 'R': (-6 * fr, 44 * (bump(t, 29, 32, 32, 35) + bump(t, 48, 52, 52, 56)), -112 * fr)})
        far = k((33, 0), (42, 1), (48, .7), (57, 0)); hands(p, at, k((9, 12), (19, 26), (28, 34), (33, -36), (42, -22), (52, 4)), 26 * out, 20 * out)
        hands(p, at + V(-88 * far, 62 * far, 34 * far), k((9, 12), (19, 26), (28, 34), (33, -36), (42, -8), (52, 4)), 26 * out, 20 * out + 30 * far, 0, only='R')
        for n in 'LR': u = far if n == 'R' else 0; fingers(p, n, -9 * sq + 50 * out + 16 * u, -10 * sq + 30 * out + 8 * u, {i: (-10 * bump(t, 47 + 3 * i, 51 + 3 * i, 55 + 3 * i, 62 + i), -8 * bump(t, 47 + 3 * i, 51 + 3 * i, 55 + 3 * i, 62 + i)) for i in range(4)})
        return fire(p, t, at + V(-24 * out, 6 * out, -110 * out), 1 - .26 * sq + .55 * out, 1 + .55 * out, (-64 * out, 30 * k((33, 0), (42, 1), (52, 0))))
    action('attack', attack, [3, 3, 3, 3, 3, 4, 4, 3, 2, 2, 3, 3, 4, 3, 3, 3, 3, 3, 3, 3, 3, 4], priority=6)

    # ---- the lock-up, warning (four ticks): the hands come apart; it is out. It climbs over his head and grows; the hands stand open to either side of you, every finger spread and trembling
    def warn(t):
        e = key(t, (0, 0.), (26, 1.)); r = key(t, (8, 0.), (44, .8), (112, 1.)); sh = S(T * t / 5) * key(t, (0, 0.), (30, .3), (112, 1.)); pl = sum(bump(t, a, a + 6, a + 12, a + 26) for a in (30, 60, 90)); last = key(t, (106, 0.), (120, 1.))
        p = {'pelvis.move': (sh, -10 * e + 26 * r - 6 * pl, 20 * e), 'pelvis': (2 * e, 0, 0), 'waist': (5 * e + 2 * pl, 0, 0), 'chest': (9 * e + 3 * pl + 4 * last, 0, .7 * sh), 'neck': (8 * r, 0, 0), 'head': (22 * r - 10 * last - 16 * bump(t, 60, 72, 104, 118), 0, 1.5 * sh)}
        hands(feet(p, {n: (SIDE[n] * 26 * e, 0, 0) for n in 'LR'}), (0, 20 * e + 150 * r + 34 * last + 8 * pl, 40 * e - 6 * r + 34 * last), -30 * r - 20 * last, 88 * e + 42 * r + 10 * pl + 1.5 * sh, 0, -16 * r)
        for n in 'LR': fingers(p, n, 24 * e + 8 * r + 7 * pl + 2 * sh, 14 * e + 5 * pl, {i: (2.5 * S(T * t / 6 + i), 0) for i in range(4)})
        return fire(p, t, (0, 60 * e + 330 * r, 60 * r), 1 + .30 * r + .16 * pl + .1 * last, 1 + .12 * pl)
    KW = action('lockup_warn', warn, [4] * 30, priority=8); W1 = warn(120)

    # ---- the hit (at 4): both hands are turned over and shut on what stands before him; the fire goes in with you
    DOWN = (0, -208, -246)
    def over(t, jolt=0., gr=0.):
        p = {'pelvis.move': (0, -98 + 8 * jolt, -128), 'pelvis': (-9, 0, 0), 'waist': (-20 + 2 * jolt, 0, 0), 'chest': (-27 + 3 * jolt, 0, 0), 'neck': (12, 0, 0), 'head': (4 - 4 * jolt, 0, 0)}
        feet(p, {'L': (8, 0, -180), 'R': (-8, 0, -10)}, {'R': 0}); hands(p, V(*DOWN) + V(0, 9 * jolt, 0), -180, 0, 0, 0, (.95, .35, .3))
        for n in 'LR': fingers(p, n, -3 - 5 * gr, -4 - 6 * gr)
        return fire(p, t, V(*DOWN) + V(0, -14, 0), .82, .8)
    def hit(t):
        if t < 4:
            a = between(W1, over(t), key(t, (0, .25), (2, .7), (4, 1.))); lift = 150 * (1 - t / 4) ** .7; w = t / 4
            for n in 'LR': fingers(a, n, 34 * (1 - w), 16 * (1 - w))
            hands(a, V(*DOWN) * w + V(0, lift + 40 * (1 - w), -120 * (1 - w)), -180 * (.35 + .65 * w), 120 * (1 - w), 0, 0, (.95, .1, .3)); return fire(a, t, V(0, 390 * (1 - w) - 222 * w, 60 - 306 * w), 1.4 - .58 * w)
        return over(t, damp(t, 4, 9, 7), key(t, (4, 0.), (20, 1.), (30, 1.)))
    action('lockup_hit', hit, [2, 2, 2, 2, 2, 2, 3, 3, 4, 4, 4], priority=8); O1 = over(30, 0, 1)

    # ---- he takes the cell up again, turns it over, shakes it, holds it to the hood and looks in
    def recover(t):
        w = key(t, (0, 0.), (22, 1.)); w2 = key(t, (0, 0.), (30, 1.)); sh = bump(t, 24, 28, 38, 46) * S(T * t / 7); lk = bump(t, 34, 44, 50, 66)
        if t < 1: return O1
        i0 = idle(0); p = between(O1, i0, w); p['neck'] = tuple(V(*p['neck']) + V(-9 * lk, 0, 0)); p['head'] = tuple(V(*p['head']) + V(-10 * lk, 7 * sh, 0)); feet(p, {'L': tuple(V(8, 0, -180) * (1 - key(t, (0, 0.), (8, 0.), (24, 1.))) + V(0, 26 * bump(t, 8, 14, 17, 24), 0)), 'R': tuple(V(-8, 0, -10) * (1 - w2))})
        at = V(*DOWN) * (1 - w2) + V(0, 90 * S(PI * w2) * .6, 0) + V(16 * sh, 10 * abs(sh) + 34 * lk, 40 * lk); hands(p, at, -180 * (1 - key(t, (2, 0.), (26, 1.))), 0, 0, 0, (.9, .35 - .7 * w, .33))
        for n in 'LR': fingers(p, n, -8 * (1 - w) - 7 * bump(t, 22, 28, 44, 62), -10 * (1 - w) - 8 * bump(t, 22, 28, 44, 62))
        return fire(p, t, at + V(-8 * sh, -14 * (1 - w), 0), .82 + .18 * w2 + .12 * abs(sh))
    action('lockup_recover', recover, [4] * 16 + [6], priority=8)

    # the three in one, only for filming with the effects
    HF = [4] * 30 + [2, 2, 2, 2, 2, 2, 3, 3, 4, 4, 4] + [4] * 16 + [6]; tm = [sum(HF[:i]) for i in range(len(HF))]
    R.clip('lockup_full', sum(HF), {t: warn(t) if t < 120 else hit(t - 120) if t < 150 else recover(t - 150) for t in tm}, hold=HF, ease='hold', priority=8)
    R.longer('lockup_warn', 150)          # five ticks for four: two steps out from between his hands want one more (played live since 22 December). lockup_full, only for filming, stays as it was

    # ---- being hit: he turns his shoulder to it and folds himself round the cell. 48 cycles
    def defend(t):
        k = lambda v, w=None: key(t, (0, 0.), (5, v), (15, v * .88 if w is None else w), (48, 0.)); j = damp(t, 5, 10, 9)
        p = {'pelvis.move': (k(-10), k(-34), k(24)), 'pelvis': (0, k(-9), 0), 'waist': (k(-6), k(-10), 0), 'chest': (k(-13), k(-16), k(-6) + 3 * j), 'neck': (k(-8), 0, 0), 'head': (k(-10), k(16) + 5 * j, k(8)), }
        at = held(p) * .8 + V(0, k(30), k(66)); hands(feet(p), at, k(10), 0, 0)
        for n in 'LR': fingers(p, n, k(-10), k(-12))
        return fire(p, t, at, 1 + k(-.2) + .1 * j)
    action('defend', defend, [2, 3, 3, 3, 4] + [4] * 6 + [3, 3, 3], priority=5)

    # ---- death: struck, he clutches the cell; one finger is forced up, then all; it is out, goes up past his face and is gone. He looks at his empty hands. Then there is nothing in the robe: it goes down on itself,
    # and the hands lie open on the floor before it
    HD = [3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 3, 3, 3, 4, 4, 5, 6, 8, 8] + [4] * 9 + [6]; END = sum(HD)
    def death(t):
        k = lambda *q: key(t, (0, 0.), *q); hurt = bump(t, 0, 6, 12, 26); st = key(t, (12, 0.), (34, 1.)); op = key(t, (34, 0.), (44, 1.)); gone = key(t, (38, 0.), (72, 1.), f=lambda z: z * z); look = bump(t, 60, 72, 84, 96); fall = key(t, (90, 0.), (113, 1.), f=lambda z: z ** 1.8); reb = S(PI * max(0, min(1, (t - 113) / 8))); tr = S(T * t / 4) * st * (1 - op)
        p = {'pelvis.move': (2 * tr, 8 * hurt - 20 * st * (1 - fall) - 236 * fall + 7 * reb, 22 * hurt + 16 * fall), 'pelvis': (4 * hurt - 4 * fall, 0, 0), 'waist': (6 * hurt - 7 * st + 12 * op - 30 * fall, 0, 5 * fall), 'chest': (12 * hurt - 8 * st + 17 * op - 9 * look - 22 * fall, 0, tr + 7 * fall), 'neck': (14 * hurt - 6 * st + 16 * op - 26 * look - 20 * fall, 0, 0), 'head': (16 * hurt - 8 * st + 28 * op - 40 * look - 26 * fall + 5 * reb, 0, 2 * tr + 16 * fall)}
        off = {'L': (30 * fall, 0, -40 * fall), 'R': (-34 * fall, 0, -10 * fall)}; feet(p, off)
        for _ in range(60):                                # his thighs lie on the floor, not in it
            if R.low(p, s, ['thighL', 'thighR', 'pelvis']) >= 0: break
            y = p['pelvis.move']; p['pelvis.move'] = (y[0], y[1] + 2, y[2]); feet(p, off)
        lay = V(0, -214, -74); at = V(3 * tr, 26 * hurt + 22 * st, 34 * hurt + 26 * st) * (1 - fall) + V(0, -10 * look, 0) * (1 - fall) + lay * fall
        lo = R.low(p, s, ['chest', 'waist', 'head', 'neck']); 
        for _ in range(60):
            if R.low(p, s, ['chest', 'waist', 'head', 'neck']) >= 0: break
            x = p['chest']; p['chest'] = (x[0] + 1, x[1], x[2]); y = p['pelvis.move']; p['pelvis.move'] = (y[0], y[1] + 2, y[2])
        hands(p, at, 8 * op * (1 - fall), 20 * op + 74 * fall, 0, -34 * fall, (.9, -.2 + .5 * fall, .4))
        one = key(t, (22, 0.), (30, 1.)) * (1 - op)
        for n in 'LR': fingers(p, n, -9 * st * (1 - op) + 42 * op - 14 * look + 22 * fall, -10 * st * (1 - op) + 20 * op - 22 * look - 4 * fall, {1 if n == 'L' else 2: (30 * one, 16 * one), 0: (0, -16 * fall), 3: (8 * fall, -20 * fall)})
        for n in 'LR':
            for _ in range(40):
                lo = R.low(p, s, ['hand'+n] + [f'f{i}{n}' for i in range(4)] + [f'g{i}{n}' for i in range(4)])
                if lo >= 0: break
                m = R.frame(p, 'hand'+n)[0]; w = R.world(p, 'hand'+n) + V(0, 1 - lo, 0); R.reach(p, ARM[n], tuple(w), (SIDE[n] * .9, .5, .4)); R.put(p, 'hand'+n, tuple(w), m); 
        fk = 1 + .25 * st * abs(S(T * t / 9)) + .5 * op; fire(p, t, tuple(at * (1 - gone) + V(30 * gone, 520 * gone, 90 * gone)), max(.02, fk * (1 - gone ** 3)), 1 + .9 * gone)
        if t >= 72: p['flame.scale'] = (.02, .02, .02); R.put(p, 'fire', tuple(R.world(p, 'chest')), (0, 0, 0))
        p['light.fade'] = key(t, (0, 0.), (42, 0.), (70, 1.), (END, 1.)); p['body.fade'] = key(t, (0, 0.), (END - 40, 0.), (END - 8, 1.)); return p
    action('death', death, HD, priority=10, loop_frames=1)
