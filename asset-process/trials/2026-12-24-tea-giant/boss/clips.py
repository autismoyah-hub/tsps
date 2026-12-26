"""Tannin's clips. The arm that holds the small mug is a chain of four pieces and is led along a curve (`wind`); everything else is the kit's.
wait (cold, holding the mug out), rise (his first drink: the wrong way round), idle, walk, attack = slap_warn + slap (pray melee), fling_warn + fling (pray missiles),
dregs_warn + dregs (step off the leaves), drink_warn + drink (get behind him), half (the milk goes in), block, death (he sinks into his mug)."""
import math, os
import numpy as np
from osrskit.rig import Rig, key, more, between, gait, carriage, blow, rot
from osrskit.onto import strut, onto

TAU, S, C = math.tau, math.sin, math.cos
WRAP = os.environ.get('WRAP', 'neck')          # 'neck': the mug goes round behind him at the height of his ears; 'over': over his head, as filed on 24 December
ARMR, ARML = ('armR', 'foreR', 'handR'), ('armL', 'foreL', 'handL')
CH = ['armR', 'armR2', 'foreR', 'foreR2', 'handR']
LEGS = [(('thigh' + n, 'shin' + n, 'foot' + n), (q * 60, 0, 2), None, -1) for q, n in ((1, 'L'), (-1, 'R'))]
SOLE = {n: (q * 60, 0, 2) for q, n in ((1, 'L'), (-1, 'R'))}
unit = lambda v: np.array(v, float) / np.linalg.norm(v)
smooth = lambda a: 3 * a * a - 2 * a ** 3 if 0 < a < 1 else float(a >= 1)


def onto_(a, b):          # the least turn that takes direction a to b
    a, b = unit(a), unit(b); v = np.cross(a, b); c = float(a @ b)
    if c < -.9995: v = unit(np.cross(a, (1., .2, .3))); return 2 * np.outer(v, v) - np.eye(3)
    K = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0))); return np.eye(3) + K + K @ K / (1 + c)


def turn_y(deg):          # what looks back turns toward his left (+x)
    a = math.radians(deg); return np.array(((C(a), 0, S(a)), (0, 1, 0), (-S(a), 0, C(a))))


def tip(deg):          # the rim comes toward him
    a = math.radians(deg); return np.array(((1, 0, 0), (0, C(a), -S(a)), (0, S(a), C(a))))


def roll(deg):          # the rim falls to his left
    a = math.radians(deg); return np.array(((C(a), S(a), 0), (-S(a), C(a), 0), (0, 0, 1)))


def make(R, s):
    G = np.array(R.J['mug']['pivot'], float); P0 = [np.array(R.J[j]['pivot'], float) for j in CH]; rest = [P0[i + 1] - P0[i] for i in range(4)]; far = [np.linalg.norm(v) for v in rest]
    TH = 90 if WRAP == 'over' else 48; CUP = G + (0, -46, -78); RIM_L = CUP + (-40 * S(math.radians(TH)), 88, 40 * C(math.radians(TH)))          # the middle of the small mug's foot; the lip that comes to his mouth once the mug is turned a quarter
    worst = {}; now = [0]

    def frame(p, j): return R.frame(p, j)

    def feet(p, at=None, bend=-1):
        for n in 'LR':
            q = SOLE[n] if at is None else tuple(np.array(SOLE[n]) + at.get(n, (0, 0, 0)))
            R.plant(p, ('thigh' + n, 'shin' + n, 'foot' + n), SOLE[n], q, bend=bend)
        return p

    def wind(p, way, cup=None, wrist=None, name='?'):
        """The right arm along `way`: four points in the chest's own rest place (they go with the chest). cup: (matrix, where the grip shall be in the world) or a matrix alone (it stays in the hand)."""
        A, t = frame(p, 'chest'); Q = [A @ np.array(q, float) + t for q in way]
        if cup is not None and isinstance(cup, tuple) and cup[1] is not None:
            Q[3] = np.array(cup[1], float) - unit(np.array(cup[1], float) - Q[2]) * 33; 
            S0 = R.world(p, 'armR'); Z = [S0]          # the pieces laid along the way, then drawn on until the hand is at the handle: a mug never floats
            for q_, l in zip(Q, far): Z.append(Z[-1] + unit(q_ - Z[-1]) * l)
            for _ in range(60):
                goal = np.array(cup[1], float) - unit(np.array(cup[1], float) - Z[3]) * 33; Z[4] = goal
                for i in (3, 2, 1): Z[i] = Z[i + 1] + unit(Z[i] - Z[i + 1]) * far[i]
                for i in range(4): Z[i + 1] = Z[i] + unit(Z[i + 1] - Z[i]) * far[i]
            Q = Z[1:]
        M = A
        for i, j in enumerate(CH[:4]):
            here = R.world(p, j); d = Q[i] - here; M = onto_(M @ rest[i], d) @ M; R.put(p, j, here, M)
        here = R.world(p, 'handR'); g = np.array(cup[1], float) if isinstance(cup, tuple) and cup[1] is not None else here + unit(here - R.world(p, 'foreR2')) * 33
        M = onto_(M @ (G - P0[4]), g - here) @ M; R.put(p, 'handR', here, M)
        if cup is not None: R.put(p, 'mug', g, cup[0] if isinstance(cup, tuple) else cup)
        off = np.linalg.norm(g - R.world(p, 'handR')) - 33
        if name != 'x' and off > worst.get(name, (0,))[0]: worst[name] = (round(float(off), 1), now[0])
        return p

    # places of the arm, in the chest's rest place: elbow half, elbow, fore half, wrist
    HOLD = [(-132, 362, -8), (-164, 276, -8), (-186, 262, -98), (-166, 296, -180)]
    OUTW = [(-148, 398, -30), (-226, 346, -60), (-262, 366, -138), (-262, 418, -208)]
    HIGH = [(-158, 522, 0), (-176, 626, 20), (-134, 720, 26), (-56, 778, 10)]
    BACK = [(-128, 545, 20), (-92, 636, 62), (4, 672, 84), (92, 622, 56)]
    ROUND = [(-54, 540, 34), (38, 592, 60), (138, 580, 22), (184, 536, -62)]
    WOUND = [(-34, 524, 38), (70, 556, 44), (148, 530, -26), (128, 488, -122)]
    DIP = [(-168, 372, -6), (-232, 292, 6), (-172, 338, -44), (-96, 330, -14)]

    def mix(ways, t): return [key(t, *[(c, tuple(w[k])) for c, w in ways]) for k in range(4)]

    PL = [np.array(R.J[j]['pivot'], float) for j in ('armL', 'armL2', 'foreL', 'foreL2', 'handL')]; restL = [PL[i + 1] - PL[i] for i in range(4)]; longL = [np.linalg.norm(v) for v in restL]

    def flow(p, goal):          # an arm of tea has no elbow: the one sharp bend `reach` makes is shared out over the four pieces, and the hand stays where it was told
        S0, E, H = (R.world(p, j) for j in ('armL', 'foreL', 'handL')); u, v = unit(E - S0), unit(H - E); c = float(np.clip(u @ v, -1, 1)); th = math.acos(c)
        if th < .15: return p
        ax = unit(np.cross(u, v)) if th < 3.1 else np.array((0., 0, 1)); per = np.cross(ax, u); at_ = lambda w_: u * C(th * w_) + per * S(th * w_); wide = min(1., 1.9 / th); W = [.5 - (.5 + .30 * wide), .5 - .20 * wide - .05, .5 + .20 * wide + .05, .5 + (.5 + .30 * wide)]
        D_ = [at_(w_) * l for w_, l in zip(W, longL)]; go = H - S0; T_ = onto_(sum(D_), go); D_ = [T_ @ d for d in D_]          # turned so that it ends in the right direction
        for _ in range(24):          # and drawn together or out, piece by piece, until it ends in the right place
            e = go - sum(D_); D_ = [unit(d + e / 4) * l for d, l in zip(D_, longL)]
        hold = R.frame(p, 'handL')[0]; M = frame(p, 'chest')[0]
        for d, r_, j in zip(D_, restL, ('armL', 'armL2', 'foreL', 'foreL2')): here = R.world(p, j); M = onto_(M @ r_, d) @ M; R.put(p, j, here, M)
        R.put(p, 'handL', R.world(p, 'handL'), hold); return p

    def left(p, to=None, pole=(1, .1, .35)):          # his left hand on his own handle, or anywhere
        A, t = frame(p, 'pelvis'); w = A @ np.array((178, 214, 74), float) + t if to is None else np.array(to, float); u = R.reach(p, ARML, tuple(w), pole); flow(p, w)
        if u > 1.01: worst['left'] = round(float(u), 2)
        R.plumb(p, 'steam', p.get('steam', (0, 0, 0))); return p

    def base(p=None, **k): return more(p or {}, **{a.replace('_move', '.move'): v for a, v in k.items()})

    # ---------------------------------------------------------------- standing
    def body_idle(t):
        a = TAU * t / 120
        return {'pelvis.move': (2 * S(a), -3 - 1.5 * C(2 * a), 0), 'pelvis': (0, 1.5 * S(a), -1.6 * S(a)), 'waist': (1.5 * S(2 * a - .5), 2 * S(a - .4), 2.2 * S(a - .3)), 'chest': (1.5 * S(2 * a - 1), 2 * S(a - .8), 1.8 * S(a - .6)),
                'neck': (-1.5 * S(2 * a - 1.3), 2 * S(a - 1.2), -1.5 * S(a - .9)), 'head': (-3 + 1.5 * S(2 * a - 1.6), 5 * S(a - 1.5), -2 * S(a - 1.2)), 'steam': (0, 12 * S(a), 5 * S(a + 1)), 'steam.move': (0, 4 * S(a), 0)}

    def idle(t):
        p = feet(body_idle(t)); a = TAU * t / 120
        wind(p, [(x, u + 5 * S(a - 1.2 - i * .3), b) for i, (x, u, b) in enumerate(HOLD)], turn_y(4 * S(a)) @ roll(3 * S(a - 1.5)), name='idle'); return left(p)
    R.sampled('idle', idle, 120, 4)
    I = idle(0)

    # cold: he sits, the mug on the ground, bent over, the small mug held out as it has been for a hundred years
    COLDW, HELD = [(-146, 366, -58), (-168, 302, -136), (-156, 296, -236), (-138, 292, -338)], np.array((-146, 221, -345.))          # the mug is held where the pot can reach it
    def cold(t):
        a = TAU * t / 180; p = {'pelvis.move': (0, -62, 0), 'waist': (-6 + S(a), 0, 4), 'chest': (-5 + 1.8 * S(a - .5), -8, 3), 'neck': (-4 + 1.2 * S(a - .8), 4, 4), 'head': (-3 + 2 * S(a - 1), 9, 11 + 1.5 * S(a - 1.4)), 'splash.scale': (1.04, .3, 1.04), 'browL.move': (0, -4, 0), 'browR.move': (0, -4, 0)}          # no splash on him any more
        for n, q in (('L', 1), ('R', -1)): R.plant(p, ('thigh' + n, 'shin' + n, 'foot' + n), SOLE[n], (q * 78, 14, -74), bend=-1)
        wind(p, COLDW, (np.eye(3), HELD), name='wait'); return left(p, None)
    R.sampled('wait', cold, 180, 6); c_ = R.world(cold(0), 'mug'); print('cold: the small mug stands at x', round(c_[0]), 'its lip', round(c_[1] + 44), 'high,', round(-c_[2] + 78), 'before him')

    # ---------------------------------------------------------------- the drink, the whole of it: `at` 0 holding, 1 wound with the lip at his mouth, tipped by `up` degrees
    HY = (38 if WRAP == 'over' else 26) * (1 if R.world({'head': (0, 20, 0)}, 'head', (0, 493, -146 + R.DZ))[0] < 0 else -1)          # the sense in which a turn of the head looks to his right

    def drinking(p, way, w, up, name, face=None):
        """w: how far the mug has turned from the hand's way of holding it to the mouth's"""
        H, th = frame(p, 'head'); f = H @ np.array((0, 0, -1.)); Y = turn_y(-math.degrees(math.atan2(f[0], -f[2]))); M1 = Y @ tip(up) @ turn_y(TH); mouth = H @ np.array((6, 493, -146 + R.DZ), float) + th; g1 = mouth - M1 @ (RIM_L - G)
        if w >= 1: return wind(p, way, (M1, g1), name=name)
        q = dict(p); wind(q, way, np.eye(3), name='x'); g0 = R.world(q, 'mug'); a = smooth(w); M = turn_y(90 * a); g = g0 + (g1 - g0) * a if a > 0 else None
        return wind(p, way, (Y @ tip(up * a) @ M if a > .5 else tip(up * a) @ M, g) if g is not None else M, name=name)

    # the road behind him: out to his right at the height of his ears, behind, in from the left. Z: how far behind him it must stay
    SIDE = [(-152, 362, -20), (-250, 330, -20), (-330, 340, 40), (-336, 372, 132)]
    BEHIND = [(-152, 388, 18), (-206, 394, 104), (-112, 404, 136), (-10, 410, 112)]; FROM = [(-156, 420, 28), (-88, 428, 114), (18, 432, 122), (120, 446, 84)]; NECK = [(-150, 418, 40), (-66, 432, 104), (40, 440, 94), (110, 450, 14)]

    def cr(t, pts):          # a smooth road through keyed places, without a stop at each
        if t <= pts[0][0]: return np.array(pts[0][1], float)
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if a[0] <= t <= b[0]:
                P, N = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 2)]; h_ = b[0] - a[0]; x = (t - a[0]) / h_; A_, B_ = np.array(a[1], float), np.array(b[1], float)
                ta = (B_ - np.array(P[1], float)) / max(1, b[0] - P[0]) * h_ if i else 0 * A_; tb = (np.array(N[1], float) - A_) / max(1, N[0] - a[0]) * h_ if i + 2 < len(pts) else 0 * A_
                return (2 * x ** 3 - 3 * x * x + 1) * A_ + (x ** 3 - 2 * x * x + x) * ta + (-2 * x ** 3 + 3 * x * x) * B_ + (x ** 3 - x * x) * tb
        return np.array(pts[-1][1], float)

    def road(t, K):          # -> the arm's way, and how far the mug has turned (a whole round and more: it goes with the hand)
        dip, side, back, wound, full, done, out = K; b1, b2 = (round(back + (wound - back) * w) for w in (.45, .72)); u1, u2, u3 = (round(done + (out - done) * w) for w in (.24, .46, .74))          # b1 to b2: the beat, the mug held out on the wrong side of him
        W = [(0, HOLD), (dip - 10, DIP), (dip, DIP), (side, SIDE), (back, BEHIND), (b1, FROM), (b2, FROM), (wound, NECK), (done, NECK), (u1, FROM), (u2, BEHIND), (u3, SIDE), (out, OUTW)]; Y_ = [(0, 0), (dip, 0), (side, 90), (back, 258), (b1, 304), (b2, 308), (wound, 360), (done, 360), (u1, 304), (u2, 262), (u3, 90), (out, 0)]
        return [cr(t, [(c, w[k]) for c, w in W]) for k in range(4)], float(cr(t, [(c, (y,)) for c, y in Y_])[0]), b2, u1

    def in_hand(q, near):          # the mug turns with the hand: its handle lies in the palm wherever the arm is
        d = R.world(q, 'handR') - R.world(q, 'foreR2')
        if math.hypot(d[0], d[2]) < 10: return near
        a = -math.degrees(math.atan2(d[0], -d[2])); return a + 360 * round((near - a) / 360)

    def round_him(p, t, K, up, name):
        way, yaw, b2, u1 = road(t, K); wound, done = K[3], K[5]; w = key(t, (b2, 0), (wound, 1)) if t < wound else 1 if t <= done else key(t, (done, 1), (u1, 0))
        H, th = frame(p, 'head'); f = H @ np.array((0, 0, -1.)); head_ = -math.degrees(math.atan2(f[0], -f[2])); mouth = H @ np.array((4, 493, -146 + R.DZ), float) + th
        M1 = turn_y(head_) @ tip(up) @ turn_y(TH); g1 = mouth - M1 @ (RIM_L - G)
        if w >= 1: return wind(p, way, (M1, g1), name=name)
        q = dict(p); wind(q, way, np.eye(3), name='x'); g0 = R.world(q, 'mug'); b_ = smooth((t - K[0] - 4) / 10.); yaw = yaw * (1 - b_) + in_hand(q, yaw) * b_
        if w <= 0: return wind(p, way, turn_y(yaw), name=name)
        on = (TH + head_ - yaw + 180) % 360 - 180; M = turn_y(yaw + on * w)
        return wind(p, way, (turn_y(head_ * w) @ tip(up * w) @ turn_y(-head_ * w) @ M, g0 * (1 - w) + g1 * w), name=name)

    def drink_pose(t, K, name):
        """K: the keys of one long drink: cycles at which he has looked, lifted, wound, tipped, emptied, unwound"""
        dip, lift, back, wound, full, done, out = K; hold = wound + round((full - wound) * .55)          # a beat with the arm crossed, before the sip
        lean = lambda *q: key(t, *q); g = lambda f: S(TAU * (t - wound) / 24) * f if full - 8 < t < done else 0
        p = {'pelvis.move': (lean((0, 0), (dip, 0), (back, -8), (wound, 0), (done, 6), (out, 0)), lean((0, -4), (dip, -10), (back, -2), (wound, -6), (out, -4)), lean((0, 0), (wound, 0), (full, 8), (done, 10), (out, 0))),
             'pelvis': (lean((0, 0), (dip, -5), (lift, 3), (wound, 0), (full, 6), (done, 7), (out, 2)), lean((0, 0), (lift, 8), (back, 14), (wound, -6), (done, -4), (out, 0)), lean((0, 0), (back, 5), (wound, -3), (out, 0))),
             'waist': (lean((0, 0), (dip, -7), (lift, 4), (wound, -2), (full, 6), (done, 7), (out, 4)), lean((0, 0), (dip, -6), (lift, 12), (back, 18), (wound, -10), (done, -8), (out, 0)), lean((0, 0), (dip, 0), (back, 9), (wound, -6), (out, 0))),
             'chest': (lean((0, 0), (dip, -6), (lift, 4), (wound, 0), (full, 5), (done, 6), (out, 5)), lean((0, 0), (dip, -8), (lift, 12), (back, 20), (wound, -14), (done, -12), (out, 0)), lean((0, 0), (back, 8), (wound, -9), (done, -8), (out, 0))),
             'neck': (lean((0, 0), (dip, -5), (lift, 0), (back, -14), (wound, -8), (hold, -8), (full, 5), (done, 8), (out, 5)) + g(1.5), HY * .5 * lean((0, 0), (back, .8), (wound, -1), (done, -.9), (out, 0)), lean((0, 0), (back, -8), (wound, 4), (out, 0))),
             'head': (lean((0, 0), (dip, -9), (lift, 2), (back, -8), (wound, -4), (hold, -5), (full, 8), (done, 13), (out, 7)) + g(2), HY * lean((0, 0), (dip, 0), (back, .6), (wound, -1), (done, -.9), (out, 0)), lean((0, 0), (back, -10), (wound, -9), (done, -7), (out, 0))),
             'jaw': (-lean((0, 0), (wound - 10, 2), (wound, 14), (done, 12), (done + 8, 0), (out, 0)), 0, 0), 'steam': (0, 0, lean((0, 0), (back, 14), (wound, -10), (out, 4)))}
        if WRAP == 'neck':
            b1, b2 = (round(back + (wound - back) * w_) for w_ in (.45, .72)); u1, u2, u3 = (round(done + (out - done) * w_) for w_ in (.24, .46, .74)); tw = lambda *q: float(cr(t, [(a_, (v_,)) for a_, v_ in q])[0])
            p['pelvis'] = (p['pelvis'][0], tw((0, 0), (dip, 0), (lift, 5), (back, 3), (wound, -3), (done, -2), (out, 0)), tw((0, 0), (lift, 3), (back, 0), (wound, -2), (out, 0))); p['waist'] = (lean((0, 0), (dip, -7), (lift, 2), (back, -3), (wound, 0), (full, 5), (done, 6), (out, 4)), tw((0, 0), (dip, -4), (lift, 12), (back, 6), (wound, -6), (done, -5), (out, 0)), tw((0, 0), (dip, 0), (lift, 5), (back, 1), (wound, -4), (out, 0)))
            p['chest'] = (lean((0, 0), (dip, -6), (lift, 2), (back, -4), (wound, 0), (full, 4), (done, 5), (out, 5)), tw((0, 0), (dip, -5), (lift, 12), (back, 4), (wound, -8), (done, -7), (out, 0)), tw((0, 0), (lift, 6), (back, 0), (wound, -6), (done, -5), (out, 0)))
            LK = ((0, 0), (dip, 0), (lift, 1), (back, .2), (b1, -1.35), (b2, -1.4), (wound, -1), (done, -.8), (u1, -.6), (u2, 0), (u3, .6), (out, 0)); p['neck'] = (lean((0, 0), (dip, -5), (lift, 0), (back, -6), (wound, -2), (hold, -2), (full, 4), (done, 7), (out, 5)) + g(1.5), HY * .5 * tw(*LK), tw((0, 0), (lift, 3), (back, 0), (wound, -3), (out, 0)))
            p['head'] = (lean((0, 0), (dip, -9), (lift, 0), (back, -7), (wound, -2), (hold, -3), (full, 9), (done, 14), (out, 7)) + g(2), HY * tw(*LK), tw((0, 0), (lift, 5), (back, 0), (wound, -7), (done, -6), (out, 0)))
        e = lean((0, 0), (back, 2), (wound, 10), (hold, 13), (full, 5), (done, 0), (out, 9)); p['browL.move'] = (0, e, 0); p['browR.move'] = (0, lean((0, 0), (back, 0), (wound, 3), (hold, 11), (full, 5), (done, 0), (out, 9)), 0)
        c = lean((0, 1), (wound, 1), (full, 1.08), (done, 1.24), (out, 1.36)) + max(0, g(.05)); p['cheek.scale'] = (c, 1 + (c - 1) * 1.1, 1 + (c - 1) * .5)
        way = mix([(0, HOLD), (dip - 10, DIP), (dip, DIP), (lift, OUTW), ((lift + back) // 2, HIGH), (back, BACK), ((back + wound) // 2, ROUND), (wound, WOUND), (done, WOUND), ((done * 2 + out) // 3, ROUND), ((done + out * 3) // 4, HIGH), (out, OUTW)], t)
        w = lean((0, 0), (back, 0), (wound, 1), (done, 1), ((done * 2 + out) // 3, 0), (out, 0)); up = lean((0, 0), (wound, 4), (hold, 8), (full, 48), (done, 74), (done + 8, 20), (out, 0))
        feet(p)
        if t < dip + 4:          # down into the great mug and up full
            a = smooth(min(1, t / max(1, dip - 10))) * (1 if t < dip else smooth((dip + 4 - t) / 4)); wind(p, way, tip(-34 * a) @ turn_y(-24 * a), name=name)
        elif WRAP == 'neck': round_him(p, t, K, up, name)
        else: drinking(p, way, w, up, name)
        return left(p, None if t < 1e9 else None)

    # DRINK (get behind him): eight ticks of it, and then what he has in his cheeks
    KW = (34, 54, 76, 104, 152, 190, 224) if WRAP == 'over' else (26, 42, 70, 130, 166, 196, 232)

    def drink_warn(t):
        now[0] = t
        p = drink_pose(min(t, KW[6]), KW, 'drink_warn'); a = smooth((t - 196) / 40)
        shake = 1.6 * S(t * 1.3) * a
        return more(p, head=(4 * a + shake, shake, 0), neck=(4 * a, 0, 0), waist=(4 * a, 0, 0))
    R.clip('drink_warn', 240, {t: drink_warn(t) for t in range(0, 240, 4)}, hold=4, ease='hold', priority=6, sound=[(30, 2401, 10, 4), (136, 2401, 12, 5), (156, 2401, 12, 5), (176, 2401, 12, 5)])
    last = drink_warn(236)

    def drink(t):
        L = lambda *q: key(t, *q); sw = 1.0
        p = {'pelvis.move': (0, L((0, -4), (6, -16), (54, -14), (90, -4)), L((0, 0), (6, -16), (54, -12), (90, 0))), 'pelvis': (L((0, 6), (5, -8), (54, -7), (90, 0)), L((0, 0), (12, 10), (36, -12), (60, 0), (90, 0)), 0),
             'waist': (L((0, 14), (6, -11), (54, -9), (90, 0)), L((0, 0), (12, 12), (36, -14), (60, 0), (90, 0)), 0), 'chest': (L((0, 14), (6, -9), (54, -7), (90, 0)), L((0, 0), (12, 14), (38, -16), (62, 0), (90, 0)), 0),
             'neck': (L((0, 14), (7, 3), (54, 4), (90, 0)), L((0, 0), (14, 12), (40, -14), (64, 0), (90, 0)), 0), 'head': (L((0, 20), (7, 9), (54, 8), (72, -6), (90, -3)), L((0, 0), (16, 16), (42, -18), (66, 0), (90, 0)), 0),
             'jaw': (-L((0, 0), (4, 34), (50, 30), (62, 0), (90, 0)), 0, 0), 'steam': (0, 0, 0), 'browL.move': (0, L((0, 9), (6, -3), (50, -3), (62, 6), (90, 0)), 0), 'browR.move': (0, L((0, 9), (6, -3), (50, -3), (62, 6), (90, 0)), 0)}
        c = L((0, 1.4), (6, 1.3), (50, 1.05), (90, 1)); p['cheek.scale'] = (c, 1 + (c - 1) * 1.1, 1 + (c - 1) * .5); feet(p)
        wind(p, mix([(0, OUTW), (8, [(-156, 404, 20), (-236, 372, 60), (-306, 404, 20), (-344, 448, -48)]), (54, OUTW), (90, HOLD)], t), turn_y(L((0, 0), (90, 0))), name='drink')
        return left(p, None)
    R.clip('drink', 90, {t: drink(t) for t in range(0, 90, 3)}, hold=3, ease='hold', priority=6, sound=[(1, 2401, 15, 7), (10, 1053, 14, 6)])

    # RISE: somebody has filled his mug. He looks into it, cannot believe it, and drinks it the only way he can; then he stands
    KR = (-40, 0, 66, 98, 146, 204, 250) if WRAP == 'over' else (-40, 62, 92, 146, 180, 214, 250)

    def rise(t):
        c0 = cold(0)
        if t < 60:          # he lifts his head and looks
            a = smooth(t / 24.); return more(c0, head=(18 * a, 0, -8 * a), neck=(8 * a, 0, 0), chest=(4 * a, 0, 0))
        u = t - 60; q = drink_pose(max(41, 41 + u * 1.) if u < 209 else 250, KR, 'rise')
        if u < 44:          # out of his sitting, the arm along its way
            a = smooth(u / 44.); c1 = more(c0, head=(18, 0, -8), neck=(8, 0, 0), chest=(4, 0, 0)); q = {k: v for k, v in between(c1, {k: v for k, v in q.items() if not k.startswith('mug')}, a).items() if not k.split('.')[0] in (*CH, 'mug')}
            if WRAP == 'neck':
                b_ = smooth(u / 25.); way, yaw = (mix([(0, COLDW), (25, SIDE)], u), 90 * b_) if u < 25 else road(41 + u, KR)[:2]; q_ = wind(dict(q), way, np.eye(3), name='x'); nat = R.world(q_, 'mug'); wind(q, way, (turn_y(in_hand(q_, yaw) * b_), HELD * (1 - b_) + nat * b_), name='rise'); return left(q)
            way = mix([(0, COLDW), (26, OUTW), (44, mix([(0, OUTW), (KR[2], OUTW), ((KR[2] + KR[3]) // 2, HIGH), (KR[3], BACK)], 85))], u); nat = R.world(wind(dict(q), way, np.eye(3), name='x'), 'mug'); b_ = smooth(u / 26.); wind(q, way, (np.eye(3), HELD * (1 - b_) + nat * b_), name='rise'); left(q)
        # after that the drink itself, from where the mug is up
        if u > 209:          # swallows, wipes his mouth, holds the mug out: thank you
            v = smooth((u - 209) / 31.); q = between(q, I, v); c = 1.36 + (1 - 1.36) * smooth((u - 209) / 14.); q['cheek.scale'] = (c, 1 + (c - 1) * 1.1, 1 + (c - 1) * .5); feet(q); q = left(q)
        return q
    POUR = 90; early = lambda t: more(cold(t), head=(14 * smooth((t - 36) / 30.), 0, -6 * smooth((t - 36) / 30.))) if t < POUR else None
    def rising(t):
        if t >= POUR: q = rise(t - POUR); return q if t - POUR >= 24 else between(early(POUR - 1), q, smooth((t - POUR) / 24.))
        return early(t)
    R.clip('rise', 390, {t: rising(t) for t in range(0, 390, 5)}, hold=5, ease='hold', priority=10, sound=[(30, 2401, 12, 5), (60, 2401, 12, 5), (154, 2401, 10, 4), (262, 2401, 12, 5), (286, 2401, 12, 5), (312, 2401, 12, 5)])

    # ---------------------------------------------------------------- walking: a waddle, the tea in him swinging after
    WC = 36
    WL = dict(back=430, between=['waist'], neck=['neck'], head='head')
    car = carriage(LEGS, 330, 'biped', between=['waist'], neck=['neck'], head='head', low=.05, k=.7)

    def rolling(u):          # a full mug on two short legs: it rocks right over the foot that stands, and the tea in him comes after
        a = TAU * u; return more(car(u), {'pelvis.move': (15 * S(a), 7 * abs(S(a)) - 7, 0)}, pelvis=(3 * S(2 * a), 9 * C(a), 10 * S(a)))
    f = gait(R, LEGS, WC, travel=4.0, duty=.55, lift=20, body=rolling, tip=14)

    def walk(t):
        a = TAU * t / WC; p = more(f(t), waist=(-6 + 5 * S(2 * a - .8), 8 * C(a - .5), -15 * S(a - .7)), chest=(-4 + 4 * S(2 * a - 1.3), 10 * C(a - .8), -11 * S(a - 1.1)), neck=(0, -8 * C(a - 1.), 8 * S(a - 1.4)), head=(5 * S(2 * a - 1.8), -8 * C(a - 1.2), 7 * S(a - 1.7)), splash=(6 * S(2 * a - 2.4), 0, 9 * S(a - 2.2)), sprig=(0, 0, 9 * S(a - 1.)))
        p['steam'] = (22, 0, 0)
        wind(p, [(x, u + (6 + 5 * i) * S(2 * a - 1 - .3 * i), b - (10 + 9 * i) * C(a - .3 * i)) for i, (x, u, b) in enumerate(HOLD)], turn_y(0) @ roll(11 * S(a - 1.6)) @ tip(5 * S(2 * a - 1.2)), name='walk')
        A, th = frame(p, 'chest'); return left(p, tuple(A @ np.array((190, 196 + 26 * S(2 * a - .6), -20 + 130 * C(a - .4)), float) + th), pole=(.6, 0, .8))
    R.sampled('walk', walk, WC, 3); print('walk reach', round(max(f.reach, 0), 2))

    # ---------------------------------------------------------------- the slap: the long left arm, wound up behind him (pray melee)
    LB, LBB, LM, LH, LF, LR = (250, 470, 190), (236, 560, 270), (380, 420, -40), (150, 176, -330), (-190, 214, -290), (178, 214, 74)          # his left hand, in the chest's rest place

    def slap_body(w, d=0., step=0., low=0.):          # w 1 wound up to his left and back, -1 right through; step: his left foot is lifted and set back; low: he sinks
        return feet({'pelvis.move': (14 * w, -5 - 7 * abs(w) - low, 14 * w + d), 'pelvis': (4 * w, 17 * w, 7 * w), 'waist': (8 * w - 4 * (w < 0) * abs(w) - low * .5, 25 * w, 9 * w), 'chest': (7 * w - 9 * (w < 0) * abs(w) - low * .5, 32 * w, 10 * w), 'neck': (-3 * w, -26 * w, -5 * w), 'head': (-4 * w, -34 * w, -5 * w), 'steam': (0, 0, -14 * w)},
                    at={'L': (10 * w, 34 * step, 26 * max(0, w))})

    def slap_at(t):          # 0 .. 42 wound up, 42 .. 51 the blow, to 96 back
        w = key(t, (0, 0), (10, -.22), (36, 1), (42, 1.06), (51, -.86), (60, -1), (74, -.7), (96, 0)); p = slap_body(w)
        wind(p, mix([(0, HOLD), (36, [(-150, 380, -40), (-190, 320, -110), (-150, 350, -190), (-90, 390, -250)]), (42, [(-150, 380, -40), (-190, 320, -110), (-150, 350, -190), (-90, 390, -250)]), (56, OUTW), (74, OUTW), (96, HOLD)], t), turn_y(0) @ roll(key(t, (0, 0), (36, -10), (51, 22), (70, -6), (96, 0))), name='slap')
        A, th = frame(p, 'chest'); g = key(t, (0, LR), (12, (210, 300, 60)), (26, LB), (42, LBB), (47, LM), (51, LH), (57, LF), (72, (-60, 280, -280)), (96, LR)); I_ = np.array(LR, float)
        if t == 0 or t >= 95: return left(p)
        to = A @ np.array(g, float) + th; h0 = R.world(left(dict(p)), 'handL'); a = min(smooth(t / 12.), 1 - smooth((t - 78) / 18.)); return left(p, tuple(h0 * (1 - a) + to * a), pole=key(t, (0, (1, .1, .35)), (26, (1, .5, .5)), (51, (1, .3, .2)), (96, (1, .1, .35))))
    R.clip('attack', 96, {t: slap_at(t) for t in range(0, 96, 3)}, hold=3, ease='hold', priority=6, sound=[(41, 2577, 12, 5)])
    def slap_sign(t):
        w = key(t, (0, 0), (18, -.42), (34, -.3), (66, .62), (84, .70), (120, 1.1)); p = slap_body(w, step=max(0, S(math.pi * (t - 36) / 34.)) if 36 < t < 70 else 0, low=key(t, (0, 0), (20, 16), (40, 10), (66, 0), (92, 9), (120, 0)))
        wind(p, mix([(0, HOLD), (20, [(-128, 372, -40), (-150, 300, -110), (-96, 330, -176), (-40, 300, -230)]), (66, [(-150, 380, -40), (-190, 320, -110), (-150, 350, -190), (-90, 390, -250)]), (120, [(-156, 404, -30), (-206, 372, -104), (-172, 420, -186), (-112, 468, -240)])], t), turn_y(0) @ roll(key(t, (0, 0), (20, 12), (66, -12), (92, 3), (120, -16))), name='slap')
        A, th = frame(p, 'chest'); g = np.array(key(t, (0, LR), (20, (150, 210, -90)), (44, (300, 300, 60)), (66, (330, 420, 150)), (92, (300, 470, 230)), (120, LBB)), float); to = A @ g + th; h0 = R.world(left(dict(p)), 'handL'); a = smooth(t / 16.)
        return left(p, tuple(h0 * (1 - a) + to * a), pole=key(t, (0, (1, .1, .35)), (44, (1, .3, .4)), (120, (1, .5, .5))))
    R.clip('slap_warn', 120, {t: slap_sign(t) if t < 117 else slap_at(42) for t in range(0, 120, 3)}, hold=3, ease='hold', priority=6)
    R.clip('slap', 54, {t: slap_at(42 + t) for t in range(0, 54, 3)}, hold=3, ease='hold', priority=6, sound=[(1, 2577, 12, 5)])

    # ---------------------------------------------------------------- the fling: a mugful over his shoulder (pray missiles)
    def fling_body(t, w):          # w 0 standing, 1 drawn right back, -1 thrown
        return feet({'pelvis.move': (0, -6 * abs(w), 14 * w), 'pelvis': (5 * w, -12 * w, 0), 'waist': (9 * w, -22 * w, 5 * w), 'chest': (9 * w, -26 * w, 7 * w), 'neck': (-4 * w, 18 * w, 0), 'head': (-5 * w, 24 * w, 0), 'steam': (0, 0, 14 * w)})
    BEHIND = [(-150, 470, 50), (-196, 530, 104), (-196, 612, 118), (-172, 676, 74)]; THROWN = [(-134, 470, -78), (-124, 452, -170), (-104, 436, -256), (-60, 420, -330)]

    LOW, FORE = [(-160, 360, 40), (-214, 280, 96), (-236, 216, 150), (-226, 190, 226)], [(-150, 430, -80), (-176, 420, -176), (-160, 470, -260), (-120, 540, -300)]
    def fling_warn(t):
        w = key(t, (0, 0), (20, -.55), (44, -.35), (72, .75), (90, .82), (120, 1.18)); p = fling_body(t, w); m = p['pelvis.move']; p['pelvis.move'] = (m[0] + key(t, (0, 0), (20, 6), (60, -10), (120, -14)), m[1] - key(t, (0, 0), (22, 12), (46, 0), (90, 8), (120, 0)), m[2])
        feet(p, at={'R': (0, 32 * (max(0, S(math.pi * (t - 48) / 26.)) if 48 < t < 74 else 0), 24 * smooth((t - 48) / 26.))}); a = 1 - smooth(abs(t - 22) / 14.)
        wind(p, mix([(0, HOLD), (18, DIP), (26, DIP), (46, FORE), (62, LOW), (84, [(-170, 440, 60), (-226, 430, 130), (-250, 470, 190), (-240, 540, 196)]), (120, BEHIND)], t), tip(-34 * a + key(t, (0, 0), (30, 0), (46, 14), (62, -30), (84, -8), (120, 20))) @ turn_y(-24 * a), name='fling')
        return left(p, tuple(np.array((178, 214, 74)) + np.array((10, 120, -190)) * smooth((t - 40) / 60.)))
    R.clip('fling_warn', 120, {t: fling_warn(t) for t in range(0, 120, 3)}, hold=3, ease='hold', priority=6)

    def fling(t):
        w = key(t, (0, 1.18), (9, -1.1), (24, -.95), (60, 0)); p = fling_body(t, w); feet(p, at={'R': (0, 20 * max(0, S(math.pi * t / 10.)) if t < 10 else 0, key(t, (0, 24), (9, -22), (30, -22), (60, 0)))}); wind(p, mix([(0, BEHIND), (5, HIGH), (9, THROWN), (24, THROWN), (60, HOLD)], t), tip(key(t, (0, 20), (5, 0), (9, -100), (24, -84), (60, 0))), name='fling'); return left(p, tuple(np.array((178, 214, 74)) + np.array((10, 120, -190)) * (1 - smooth(t / 30.))))
    R.clip('fling', 60, {t: fling(t) for t in range(0, 60, 3)}, hold=3, ease='hold', priority=6, sound=[(2, 2702, 12, 5)])

    # ---------------------------------------------------------------- the dregs: he swills them round over his head, looks, and turns the mug over (step off the leaves)
    def dregs_warn(t):
        a = smooth((t - 30) / 20.); sp = TAU * t / 36
        p = feet({'pelvis.move': (15 * C(sp) * a, -6 - 4 * a, 11 * S(sp) * a), 'pelvis': (5 * S(sp + .5) * a, 5 * S(sp) * a, 7 * C(sp + .5) * a), 'waist': (key(t, (0, 0), (40, 6), (210, 8)) + 5 * S(sp) * a, 0, 6 * C(sp) * a), 'chest': (key(t, (0, 0), (40, 6), (210, 8)) + 5 * S(sp - .5) * a, -6 * a, 6 * C(sp - .5) * a),
                  'neck': (8 * a, 0, 0), 'head': (key(t, (0, -3), (40, 16), (210, 20)), -8 * a, 0), 'steam': (0, 0, 10 * S(sp))})
        up = [(-150, 516, -30), (-176, 600, -60), (-150, 676, -96), (-116, 740, -130)]; r = 26 * a
        wind(p, [(x + r * (i + 1) / 4 * C(sp), u, b_ + r * (i + 1) / 4 * S(sp)) for i, (x, u, b_) in enumerate(mix([(0, HOLD), (18, OUTW), (40, up), (210, up)], t))], roll(14 * C(sp) * a) @ tip(-14 * S(sp) * a), name='dregs')
        A, th = frame(p, 'chest'); h0 = R.world(left(dict(p)), 'handL'); b_ = smooth((t - 16) / 34.); to = A @ np.array((306 - 34 * C(sp + .6), 400 + 34 * S(sp + .6) + 26 * smooth((t - 90) / 80.), -60 + 40 * S(sp)), float) + th; return left(p, tuple(h0 * (1 - b_) + to * b_), pole=(1, .1 + .4 * b_, .35))          # the other arm keeps the balance
    R.clip('dregs_warn', 180, {t: dregs_warn(t) for t in range(0, 180, 3)}, hold=3, ease='hold', priority=6, sound=[(40, 2401, 10, 4), (76, 2401, 10, 4), (112, 2401, 10, 4)])

    def dregs(t):
        w = key(t, (0, 0), (9, 1), (30, 1), (66, 0)); e = dregs_warn(177); ov = 5 * S(max(0, t - 9) * .5) * math.exp(-max(0, t - 9) / 9.) if t > 9 else 0; g = feet({'pelvis.move': (-8 * w, -20 * w - ov, -20 * w), 'pelvis': (-8 * w, -9 * w, 4 * w), 'waist': (8 - 26 * w + ov, -12 * w, 5 * w), 'chest': (8 - 24 * w + ov, -14 * w, 5 * w), 'neck': (0, 0, 0), 'head': (12 - 14 * w + ov, 10 * w, 0), 'steam': (0, 0, 0)}, at={'R': (-6 * w, 40 * S(math.pi * t / 9.) if t < 9 else 0, -26 * w)})
        up = [(-150, 516, -30), (-176, 600, -60), (-150, 676, -96), (-116, 740, -130)]
        wind(g, mix([(0, up), (9, THROWN), (30, THROWN), (66, HOLD)], t), tip(key(t, (0, 0), (9, -168), (30, -172), (66, 0))), name='dregs')
        A, th = frame(g, 'chest'); h0 = R.world(left(dict(g)), 'handL'); b_ = 1 - smooth((t - 34) / 28.); to = A @ np.array(key(t, (0, (300, 440, -60)), (9, (252, 470, 236)), (20, (270, 430, 200)), (40, (240, 300, 60)), (66, (200, 220, 60))), float) + th
        g = left(g, tuple(h0 * (1 - b_) + to * b_), pole=(1, .1 + .4 * b_, .35)); return between(e, g, smooth(t / 6.)) if t < 6 else g
    R.clip('dregs', 66, {t: dregs(t) for t in range(0, 66, 3)}, hold=3, ease='hold', priority=6, sound=[(4, 3905, 12, 5)])

    # ---------------------------------------------------------------- HALF: somebody has put the milk in. It goes through him from the top
    def half(t):
        a = smooth(t / 20.) * (1 - smooth((t - 110) / 30.)); sh = S(t * 1.1) * key(t, (0, 0), (30, 1), (80, 1), (110, 0))
        p = feet({'pelvis.move': (2 * sh, -8 * a, 0), 'pelvis': (0, 2 * sh, 0), 'waist': (10 * a, 3 * sh, 3 * sh), 'chest': (14 * a, 4 * sh, 3 * sh), 'neck': (14 * a, 0, 0), 'head': (24 * a, 5 * sh, 0), 'jaw': (-14 * a, 0, 0), 'steam': (0, 0, 0)})
        wind(p, mix([(0, HOLD), (24, OUTW), (110, OUTW), (150, HOLD)], t), turn_y(0) @ roll(4 * sh), name='half'); A, th = frame(p, 'chest')
        return left(p, tuple((1 - a) * np.array((178, 214, 74), float) + a * np.array((290, 520, -60))), pole=(1, .1 - .6 * a, .35))
    R.clip('half', 150, {t: half(t) for t in range(0, 150, 3)}, hold=3, ease='hold', priority=8, sound=[(4, 2401, 14, 6), (40, 1053, 14, 6)])

    R.clip('block', 36, {t: (lambda w: left(wind(feet({'pelvis.move': (0, -5 * w, 6 * w), 'waist': (8 * w, 5 * w, 0), 'chest': (9 * w, 8 * w, 0), 'neck': (-4 * w, 0, 0), 'head': (-10 * w, -8 * w, 5 * w)}), HOLD, tip(8 * w), name='block')))(key(t, (0, 0), (9, 1), (18, .3), (36, 0))) for t in range(0, 36, 3)}, hold=3, ease='hold', priority=5)

    # ---------------------------------------------------------------- DEATH: he sits, looks into his mug: empty; turns it over on the rim of the great one (no more, thank you) and goes down into his own tea
    for g_ in ('body', 'cups'):
        if g_ in s.glows: R.fade(g_, [s.glows[g_]])

    def death(t):
        L = lambda *q: key(t, *q); down = L((0, 0), (130, 0), (216, 1)); sit = L((0, 0), (18, -10), (42, 62), (300, 62))
        p = {'pelvis.move': (0, -max(sit, 0) - 4, 0), 'pelvis': (L((0, 0), (12, 5), (42, -3), (54, 0)), 0, L((0, 0), (42, -4), (54, 2), (66, 0))), 'waist': (L((0, 0), (12, 16), (42, -16), (70, -10), (130, -8), (165, 4), (300, 4)), 0, 0), 'chest': (L((0, 0), (12, 14), (42, -16), (70, -10), (130, -8), (165, 4), (300, 4)), 0, 0), 'neck': (L((0, 0), (12, 10), (42, -14), (130, -10), (170, 14), (300, 14)), 0, 0),
             'head': (L((0, 0), (12, 20), (42, -20), (60, -10), (120, -16), (300, -10)), L((0, 0), (60, -14), (96, -10), (120, 0)), 0), 'steam': (0, 0, 0), 'waist.move': (0, -300 * down, 0), 'jaw': (0, 0, 0)}
        for n_, q in (('L', 1), ('R', -1)):
            w = smooth(t / 40.); R.plant(p, ('thigh' + n_, 'shin' + n_, 'foot' + n_), SOLE[n_], (q * (60 + 18 * w), 14 * w, 2 - 76 * w), bend=-1)
        SET = [(-150, 370, -70), (-180, 300, -120), (-186, 232, -170), (-170, 168, -200)]; UP = np.array((-150, 45, -214), float)          # where the small mug is set down, its foot in the air
        w = smooth((t - 60) / 24.)
        if t <= 84: q = wind(dict(p), HOLD, turn_y(0), name='x'); g0 = R.world(q, 'mug'); wind(p, mix([(0, HOLD), (12, OUTW), (46, HOLD), (84, SET)], t), (tip(-180 * w + .01), g0 * (1 - w) + UP * w) if t >= 60 else np.eye(3), name='death')
        else: wind(p, mix([(84, SET), (96, SET), (130, HOLD)], t), None, name='death'); R.put(p, 'mug', UP, tip(-180.01))
        A, th = frame(p, 'pelvis'); left(p, tuple(np.array((178, 152, 74)) * (1 - down) + np.array((60, 140, 20)) * down))
        p['chest.scale'] = (1 - .3 * down,) * 3; p['steam.scale'] = p['msteam.scale'] = (max(.02, 1 - 2 * down),) * 3
        p['body.fade'] = L((0, 0), (186, 0), (212, 1), (300, 1)); p['cups.fade'] = L((0, 0), (276, 0), (290, 1), (300, 1))
        return p
    R.clip('death', 300, {t: death(t) for t in range(0, 300, 5)}, hold=5, ease='hold', priority=10, loop_frames=1, sound=[(40, 3905, 12, 5), (84, 2577, 10, 4), (130, 2401, 12, 5)])
    # what comes behind: his body is a liquid. Chest, neck and head go on after the hips have stopped; the splash, the sprig swing with all of it
    CH_ = ['pelvis', 'waist', 'chest', 'neck', 'head']; FT = [('thigh' + n, 'shin' + n, 'foot' + n) for n in 'LR']; HG = {'splash': (22, 1.0, 14), 'sprig': (30, 1.0, 12)}
    for names, hit in ((['slap_warn', 'slap'], 129), (['fling_warn', 'fling'], 129), (['dregs_warn', 'dregs'], 189), (['half'], None), (['block'], None)):
        R.follow(names, CH_, lag=[0, 2, 4, 6, 8], over=.08, hit=hit, feet=FT, hang=HG, skin=s)
    R.follow(['drink_warn', 'drink'], CH_, lag=0, soft=0, hit=247, feet=FT, hang=HG, skin=s)
    R.write('clips'); print('off the hand, units:', worst)
