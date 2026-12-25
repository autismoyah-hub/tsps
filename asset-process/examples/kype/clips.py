"""Idle (gasping), walk (hauls itself arm over arm, tail swimming behind), attack (rears and comes down jaws first),
block (being hit) and death (a landed fish: rears, flops, thrashes, rolls, fades)."""
import math
import types
import numpy as np
from osrskit.rig import gait, key, more, strike

S, C, TAU = math.sin, math.cos, math.tau


BACK, KIND, MORE = 190, 'flop', dict(k=.55, flex=1.6, hit=36)          # a cave lizard's: up on its tail, one arm flung out after the other, and down on its belly (it was the bear's `maul` before)          # it struck at 32 before: the same tick


def make(R, s, FEET, k):
    m_ = k / .9                                                                    # world places below were found at .9 of the sketch
    ARM = {n: (f'arm{n}', f'fore{n}', f'hand{n}') for n in 'LR'}
    SIDE = {'L': 1, 'R': -1}
    REST = {n: np.array(R.J['hand' + n]['pivot'], float) for n in 'LR'}           # the wrist where it stands
    POLE = {n: (SIDE[n] * .80, .03, .60) for n in 'LR'}                              # the elbows point out and back
    BODY = ['hips', 'loin', 'chest', 'neck', 'head', 'jaw']
    TAIL = ['tail1', 'tail2', 'tail3']
    reach = {}
    NOW = [0]

    def arms(p, name, lift={}, tips={}, at={}, poles={}):
        """Each wrist at its rest place moved by lift, or at a world place `at`; the elbow toward the pole."""
        for n in 'LR':
            to = np.array(at[n], float) if n in at else REST[n] + np.array(lift.get(n, (0, 0, 0)), float)
            r = R.reach(p, ARM[n], tuple(to), poles.get(n, POLE[n]))
            R.put(p, 'hand' + n, tuple(to), (tips.get(n, 0), 0, 0))
            p['hand' + n + '.move'] = (0, 0, 0)
            if r > reach.get(name, (0,))[0]:
                reach[name] = (float(r), n, NOW[0])
            R.share(p, 'arm' + n, 'shld' + n, .4)
        return p

    def gills(p, f):
        p['gillL'] = (0, -f, 0); p['gillR'] = (0, f, 0)

    def tail(p, a, b, c, up=(0, 0, 0)):
        p['tail1'] = (up[0], a, 0); p['tail2'] = (up[1], b, 0); p['tail3'] = (up[2], c, 0)

    # ------------------------------------------------ idle: it gasps. Two pumps of the gill covers, one slow look, one slap of the tail.
    IL = 128

    def idle(t):
        NOW[0] = t
        u = t / IL
        br = S(TAU * u * 3)                                   # three breaths a loop
        gasp = max(0, br)
        look = key(t, (0, 0), (24, 0), (44, 1), (68, 1), (88, -.7), (106, -.7), (IL, 0))
        flick = key(t, (0, 0), (76, 0), (84, 1), (90, -.7), (98, .25), (106, 0), (IL, 0))
        p = {'hips.move': (0, -1.0 * br, 0), 'chest.move': (0, 2.6 * br, 0), 'chest': (1.6 * br, 2 * look, 0),
             'neck': (1.5 * br, 7 * look, 0), 'head': (2.2 * S(TAU * u * 3 - .9), 9 * look, -5 * look),
             'jaw': (-3 - 13 * gasp, 0, 0), 'dorsal': (key(t, (0, 0), (40, 0), (50, -14), (66, -12), (80, 0), (IL, 0)), 0, 3 * S(TAU * u * 2))}
        gills(p, 3 + 19 * max(0, S(TAU * u * 3 - .7)))
        tail(p, 3 * S(TAU * u) + 4 * flick, 5 * S(TAU * u - .8) + 11 * flick, 8 * S(TAU * u - 1.6) + 26 * flick, up=(0, -2 * abs(flick), -8 * abs(flick)))
        return arms(p, 'idle')

    R.sampled('idle', idle, IL, 4)

    # ------------------------------------------------ walk: a crutching haul, as a mudskipper goes. Both arms reach and plant, the front end vaults up over them,
    # the hands come free, the belly flops to the stones while the arms swing through; the tail beats once to push.
    CY, DUTY = 48, .56

    def haul(u):
        a = TAU * u
        st = min(1., u / DUTY)                                # through the time the hands are down
        sw = max(0., (u - DUTY) / (1 - DUTY))                 # through the time they are in the air
        vault = S(math.pi * st) if u < DUTY else 0.
        flop = S(math.pi * sw) if u >= DUTY else 0.
        pitch = key(u, (0, 5.), (.16, 11.), (.36, 4.), (DUTY, -8.), (.80, -10.), (.92, -1.), (1, 5.))
        p = {'hips.move': (6 * S(a), -8 + 22 * vault - 17 * flop, -key(u, (0, -8.), (.28, 0.), (DUTY, 12.), (.82, 2.), (1, -8.))),
             'hips': (.35 * pitch, 3 * S(a), 0),
             'loin': (.3 * pitch, 2 * S(a - .5), 1.5 * S(a)), 'chest': (pitch, 4 * S(a - .9), 4 * S(a - .4)),
             'neck': (-.45 * pitch + 3 * flop, -4 * S(a), 0), 'head': (-.6 * pitch + 2 * S(a - 2.6), -2 * S(a - 1.2), -2 * S(a - 1.4)),
             'jaw': (-5 - 13 * flop, 0, 0), 'dorsal': (key(u, (0, 0.), (.2, -16.), (DUTY, 6.), (.85, 18.), (1, 0.)), 0, 6 * S(a - 1.0))}
        gills(p, 5 + 15 * flop)
        tail(p, 8 * S(a - .3), 14 * S(a - 1.2), 22 * S(a - 2.1),
             up=(-12 - 3 * vault - 3 * flop, -4 - 8 * flop, -3 - 14 * flop))
        return p

    HALF, LIFT, OUT, LEAD = 4.0 * CY * DUTY / 2, 46, 26, 20          # half the hand's way on the floor: no slip at the client's 4 units a cycle

    def walk(t):
        NOW[0] = t
        u = (t / CY) % 1
        p = haul(u)
        for n, ph in (('L', 0.), ('R', .04)):                        # both arms together, the right a hair late
            q, w = SIDE[n], (u + ph) % 1
            foot = np.array(FEET[n], float)
            if w < DUTY:
                z, y, x, tp, over = -HALF + 2 * HALF * w / DUTY, 0., 0., 0., 0.
            else:                                                    # swung forward WIDE of the flank, so no forearm passes through the body
                f = (w - DUTY) / (1 - DUTY)
                over = S(math.pi * f)
                z, y, x = HALF - 2 * HALF * f * f * (3 - 2 * f), LIFT * over ** .8, q * OUT * over
                tp = -36 * S(math.pi * min(1, f * 1.6)) if f < .62 else 18 * S(math.pi * (f - .62) / .38)
            c, sn = C(math.radians(tp)), S(math.radians(tp))
            d = REST[n] - foot
            wrist = foot + np.array((d[0], d[1] * c - d[2] * sn, d[1] * sn + d[2] * c)) + (x, y, LEAD + z)
            pole = np.array(POLE[n]) * (1, 1, 1) + np.array((q * .9, .1, -.25)) * over
            r = R.reach(p, ARM[n], tuple(wrist), tuple(pole / np.linalg.norm(pole)))
            R.put(p, 'hand' + n, tuple(wrist), (tp, 0, 0))
            p['hand' + n + '.move'] = (0, 0, 0)
            reach['walk'] = max(reach.get('walk', (0,))[0], float(r)), n, t
            R.share(p, 'arm' + n, 'shld' + n, .4)
        return p

    R.sampled('walk', walk, CY, 3)

    # ------------------------------------------------ attack: coils back, heaves its front end off the ground with the jaws gaping, comes down on you.
    A = strike(R, [(ARM[n], FEET[n], None, POLE[n]) for n in 'LR'], BACK, KIND, names=['FL', 'FR'], length=72, pelvis='hips', between=['loin'], neck=['neck'], head='head', tail=TAIL, stand=arms(idle(0), 'stand'), **MORE)

    def attack(t):
        k = lambda *q: key(t, (0, 0), *q, (A.length, 0)); T_, H_ = A.top, A.hit; p = A(t)
        more(p, jaw=(k((A.gather, 4), (T_ - 6, -30), (T_, -44), (H_ - 2, -40), (H_ + 2, 5), (H_ + 9, -14), (H_ + 15, 2)), 0, 0), dorsal=A.drag(t, 'chest', period=16, much=1.2))
        gills(p, 3 + 24 * k((A.gather, 0), (T_, 1), (H_, .2), (H_ + 8, .7)))
        for n in 'LR': R.share(p, 'arm' + n, 'shld' + n, .4)
        return p

    R.clip('attack', A.length, {t: attack(t) for t in A.times}, hold=A.hold, ease='hold', priority=6); print('attack', A.gather, A.top, A.hit, 'reach', round(A.reach, 2), A.worst, 'slid', round(A.slid, 2))

    # ------------------------------------------------ block (being hit): the whole front is knocked up and round, one arm steps back, slow return.
    bh = [2, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 4]
    BL = sum(bh)
    bt = [sum(bh[:i]) for i in range(len(bh))]

    def hit(t):
        NOW[0] = t
        w = key(t, (0, 0), (2, .65), (5, 1.0), (12, .85), (22, .45), (34, .14), (BL, 0))
        p = {'hips.move': (-10 * w, -14 * w, 26 * w), 'hips': (2 * w, -7 * w, 0), 'loin': (2 * w, -4 * w, 0), 'chest': (6 * w, -8 * w, -8 * w),
             'neck': (9 * w, -14 * w, -8 * w), 'head': (14 * w, -18 * w, -14 * w), 'jaw': (-30 * w, 0, 0),
             'dorsal': (-18 * w, 0, 12 * w)}
        gills(p, 26 * w)
        lash = key(t, (0, 0), (5, 1), (13, -.8), (21, .45), (29, -.2), (BL, 0))
        tail(p, 9 * lash, 17 * lash, 27 * lash, up=(-5 * abs(lash), -6 * abs(lash), -16 * abs(lash)))
        x0, y0, z0 = REST['R']
        step = key(t, (0, 0), (2, 0), (11, 1), (26, 1), (38, 0), (BL, 0))
        hop = key(t, (0, 0), (2, 0), (6, 1), (11, 0), (26, 0), (32, 1), (38, 0), (BL, 0))
        return arms(p, 'block', lift={'R': (-12 * step, 30 * hop, 58 * step)})

    R.clip('block', BL, {t: hit(t) for t in bt}, hold=bh, ease='hold', priority=7)

    # ------------------------------------------------ death: a landed fish. It rears gasping, falls flat, bucks twice, rolls half over, and fades.
    TR = ['hips', 'loin', 'chest']
    ALL = BODY + TAIL + ['dorsal', 'gillL', 'gillR', 'armL', 'armR', 'foreL', 'foreR', 'handL', 'handR']

    def grounded(p, joints, gap=0):
        """Lower or raise the whole body so that the lowest of these lies on the floor."""
        low = R.low(p, s, joints)
        m = p.get('hips.move', (0, 0, 0))
        p['hips.move'] = (m[0], m[1] - low + gap, m[2])
        return p

    def lift_head(p, gap=0):
        for _ in range(60):
            if R.low(p, s, ['neck', 'head', 'jaw']) >= gap:
                break
            for j, a in (('neck', 1.0), ('head', 1.2)):
                val = p.get(j, (0, 0, 0)); p[j] = (val[0] + a, val[1], val[2])
        return p

    def lay_tail(p, gap=0):
        for _ in range(60):
            if R.low(p, s, TAIL) >= gap:
                break
            for j, a in (('tail1', -.9), ('tail2', -.6), ('tail3', -.4)):
                val = p.get(j, (0, 0, 0)); p[j] = (val[0] + a, val[1], val[2])
        return p

    DL = 150
    # Where it lies is searched (osrskit.down.lay: floor, stretched skin and parts in each other at once), what happens between is told: rears gasping, slams down on its belly, bucks, and
    # flips over on its back, white belly up like any dead fish; one more slap of the tail, then nothing. It fades.
    from osrskit.down import Body, course, grounded, lay
    from osrskit.rig import between
    B = Body(R, s)
    share = lambda p: [R.share(p, 'arm' + n, 'shld' + n, .4) for n in 'LR'] and p
    FREE = {'loin': (8, 10, 8), 'chest': (10, 12, 10), 'neck': (24, 22, 14), 'head': (30, 26, 18), 'dorsal': (20, 0, 60), 'tail1': (30, 34, 14), 'tail2': (30, 38, 14), 'tail3': (34, 44, 14),
            **{f'arm{n}': (50, 45, 60) for n in 'LR'}, **{f'fore{n}': (55, 45, 60) for n in 'LR'}, **{f'hand{n}': (60, 40, 60) for n in 'LR'}}
    LIES = {'hips': 1., 'loin': 1., 'chest': 1., 'neck': 1., 'head': 1.2, 'tail1': .8, 'tail2': .8, 'tail3': .8, **{f'{a}{n}': .5 for n in 'LR' for a in ('arm', 'fore', 'hand')}}
    D0 = idle(0); D1 = hit(5)
    D2 = {'hips.move': (0, 20, 22), 'hips': (14, 0, 0), 'loin': (8, 0, 0), 'chest': (15, 0, -6), 'neck': (14, -8, 0), 'head': (20, -10, -10), 'jaw': (-48, 0, 0), 'dorsal': (-22, 0, 0)}
    gills(D2, 22); tail(D2, 6, 12, 18, up=(-10, -6, 6))
    arms(D2, 'death', at={'L': np.array((140, 74, -96)) * m_, 'R': np.array((-156, 118, -70)) * m_}, poles={'L': (.9, -.2, .4), 'R': (-.9, -.2, .4)})

    def guess(roll, bow=0):
        p = {'hips': (bow, 0, roll), 'loin': (-3, 0, 0), 'chest': (-8, 0, 0), 'neck': (0, 4, 0), 'head': (6, 4, 0), 'jaw': (-26, 0, 0)}; gills(p, 14); tail(p, -8, -10, -12)
        return p

    D3 = guess(4, -24); print('belly', lay(R, arms(D3, 'death', at={n: np.array((SIDE[n] * 172, 22, -96)) * m_ for n in 'LR'}, poles={n: (SIDE[n] * .9, .3, .3) for n in 'LR'}), s, {**FREE, 'hips': (18, 0, 6)}, LIES, root='hips', body=B, then=share, keep=.4))
    D6 = guess(172, 24); D6.update(armL=(0, 0, -30), armR=(0, 0, 30), jaw=(-34, 0, 0)); tail(D6, 0, 0, 0, up=(20, 16, 0)); print('side', lay(R, D6, s, {**FREE, 'hips': (26, 0, 14), 'loin': (12, 22, 8), 'chest': (14, 22, 10)}, LIES, root='hips', body=B, then=share, keep=.4, rounds=4500))
    # the buck: tail and head flung up, the belly still down; and the last slap, lying
    D4 = more(dict(D3), {'hips': (-9, 0, 14), 'chest': (9, 0, 0), 'neck': (10, 0, 0), 'head': (14, -8, 0), 'jaw': (-20, 0, 0), 'tail1': (-22, 10, 0), 'tail2': (-24, 16, 0), 'tail3': (-26, 22, 0)})
    grounded(R, s, D4, 'hips', B); hop = more(dict(D3), {'hips.move': (0, 8, 0), 'chest': (3, 0, 0), 'tail2': (-8, 0, 0), 'tail3': (-10, 0, 0)}); D5 = more(dict(D6), {'tail1': (0, -14, 0), 'tail2': (0, -22, 0), 'tail3': (0, -30, 0), 'head': (4, -9, 0), 'jaw': (-18, 0, 0)})
    D7 = more(dict(D6), {'jaw': (5, 0, 0)})
    go = course(R, s, [(0, D0), (7, D1), (24, D2), (30, D2), (37, D3, 'fall'), (40, hop), (44, D3, 'fall'), (54, D4), (64, D6, 'fall'), (72, D5), (77, D6, 'fall'), (96, D7), (DL, D7)], 'hips',
                late={'tail2': 2, 'tail3': 4, 'jaw': 2, 'gillL': 3, 'gillR': 3, 'dorsal': 3}, body=B, then=share)

    def death(t):
        p = go(t); tw = key(t, (90, 0), (95, 1), (100, 0), (108, .6), (114, 0)); more(p, {'gillL': (0, -9 * tw, 0), 'gillR': (0, 9 * tw, 0), 'jaw': (-8 * tw, 0, 0)}); p['body.fade'] = key(t, (0, 0), (DL - 42, 0), (DL - 12, 1)); return p

    dh = [3, 4, 4, 4, 4, 5, 3, 3, 4, 3, 3, 4, 3, 3, 4, 4, 3, 3, 4, 4, 3, 2, 3, 4, 5, 5, 5, 5, 5, 5, 5, 6, 6, 6, 6]
    dh[-1] += DL - sum(dh)
    assert dh[-1] > 0, sum(dh)
    R.fade('body', [s.glows['body']])
    R.clip('death', DL, {t: death(t) for t in [sum(dh[:i]) for i in range(len(dh))]}, hold=dh, ease='hold', priority=10, loop_frames=1)
    for n, D in (('slam', D3), ('buck', D4), ('side', D7)):
        print(n, 'low: trunk', round(R.low(D, s, TR)), 'head', round(R.low(D, s, ['head', 'jaw'])), 'tail', round(R.low(D, s, TAIL)), 'arms', round(R.low(D, s, ['armL', 'armR', 'foreL', 'foreR'])),
              'hands', round(R.low(D, s, ['handL', 'handR'])))
    print('arm reach', {n: (round(a, 2), b, c) for n, (a, b, c) in reach.items()})
