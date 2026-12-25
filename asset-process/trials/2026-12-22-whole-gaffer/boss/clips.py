"""The Gaffer moves. Idle: he pumps the bellows on his back and every squeeze makes the fire leap. Walk: knuckles and short legs.
gather_warn/gather (throws glass: pray), slam_warn/slam/slam_up (both fists: step out), breath_warn/breath/reblow (the bulb swells until the old man
shows in it, bursts, and he blows a new one: get in under him), block, death."""
import math
import numpy as np
from osrskit.rig import key, rot

S, C, TAU = math.sin, math.cos, math.tau


def unit(v): v = np.array(v, float); return tuple(v / np.linalg.norm(v))


def make(R, s, K):
    ARM = {n: ('arm' + n, 'fore' + n, 'hand' + n) for n in 'LR'}; LEG = {n: ('leg' + n, 'shin' + n, 'foot' + n) for n in 'LR'}; Q = {'L': 1, 'R': -1}
    P = lambda j: np.array(R.J[j]['pivot'], float)
    HAND = {n: P('hand' + n) for n in 'LR'}; FOOT = {n: P('foot' + n) for n in 'LR'}
    ELB = {n: np.array(R.elbow({}, ARM[n]), float) for n in 'LR'}
    B0 = np.array((0, 508, 128), float) * K; D = np.array((0, .34, .94)); D /= np.linalg.norm(D); UP = np.cross(D, (1., 0, 0)); UP /= np.linalg.norm(UP)
    if UP[1] < 0: UP = -UP
    HINGE = B0 + UP * 185 * K
    LAYER = [('pl1', 1 / 6), ('pl2', 2 / 6), ('pl3', 3 / 6), ('pl4', 4 / 6), ('pl5', 5 / 6), ('board', 1.)]

    def bellows(p, b):
        """b: -1 squeezed shut, 0 at rest, 1 full. The free board swings from the top, the folds follow by their share."""
        b = max(-1.0, b)
        for j, f in LAYER:
            o = P(j); turn = (-13 * b * f, 0, 0); A = rot(*turn)
            move = A @ (o - HINGE) + HINGE - o + D * (34 * b * f) * K
            p[j] = turn; p[j + '.move'] = tuple(move)

    def legs(p, at={}):
        for n in 'LR':
            to = FOOT[n] + np.array(at.get(n, (0, 0, 0)), float)
            R.plant(p, LEG[n], tuple(FOOT[n]), tuple(to), bend=-1)
            R.share(p, 'leg' + n, 'hip' + n)

    def arms(p, at={}, poles={}, turns={}, loose=0.):
        for n in 'LR':
            to = np.array(at.get(n, HAND[n]), float); pole = unit(poles.get(n, ELB[n]))
            r = R.reach(p, ARM[n], tuple(to), pole)
            R.share(p, 'arm' + n, 'shou' + n)
            R.put(p, 'hand' + n, None, turns.get(n, (0, 0, 0))); p['hand' + n + '.move'] = (0, 0, 0)
            if loose: p['hand' + n] = tuple(a * (1 - loose) for a in p['hand' + n])

    def fire(p, size=1.0, tall=1.0, t=0.0, lick=1.0):
        """the flame: its size, how far it stretches up, and the three tongues licking each on its own"""
        p['flame.scale'] = (size * (1 - .03 * (tall - 1)), size * tall, size)
        for i, j in enumerate(('tongue1', 'tongue2', 'tongue3')):
            w = S(TAU * (t / 24 * (1 + .25 * i)) + 2.1 * i)
            p[j + '.scale'] = (1 - .06 * w * lick, 1 + .18 * w * lick + .25 * (tall - 1), 1 - .06 * w * lick)
            p[j] = (7 * w * lick, 0, 5 * C(TAU * t / 32 + i) * lick)

    def base(p, t=0.):
        """what every pose starts from: nothing shown that should be hidden"""
        p.setdefault('glass.fade', 0); p.setdefault('flame.fade', 0); p.setdefault('man.fade', 0); p.setdefault('gob.fade', 0); p.setdefault('body.fade', 0)
        p.setdefault('glass.scale', (1, 1, 1)); p.setdefault('man.scale', (1, 1, 1)); p.setdefault('gob.scale', (1, 1, 1))

    # ------------------------------------------------ idle: two breaths. The board fills slowly, shuts hard; the fire leaps at the squeeze
    IL = 96

    def pump(t, n=48): return key(t % n, (0, -.55), (28, .75), (34, .8), (42, -.75), (n, -.55))

    def idle(t):
        b = pump(t); hot = key(t % 48, (0, .12), (28, 0.), (36, 0.), (46, 1.), (48, .12)); br = key(t % 48, (0, -.3), (30, 1.), (44, -1.), (48, -.3))
        look = key(t, (0, 0.), (16, 0.), (34, 1.), (50, 1.), (68, -.8), (80, -.8), (96, 0.))
        p = {'hips.move': (0, -2 * br, 0), 'belly': (.8 * br, 0, 0), 'chest': (1.8 * br, 2.0 * look, 0), 'chest.move': (0, 4 * br, 0),
             'pipe1': (-2.0 * br, 3 * look, 0), 'pipe2': (1.5 * S(TAU * t / 48 - 1.2), 4 * look, 0), 'head': (0, 5 * look, -2.5 * look)}
        bellows(p, b); fire(p, 1 + .10 * hot, 1 + .22 * hot, t); base(p)
        legs(p); arms(p)
        return p

    R.sampled('idle', idle, IL, 4)
    I0 = idle(0)

    # ------------------------------------------------ walk: hind foot, then the fist of that side, then the other side. One breath a stride
    CY, DUTY = 84, .64; HALF = 4.0 * CY * DUTY / 2

    def step(u, lift):
        w = u % 1
        if w < DUTY: return (-HALF + 2 * HALF * w / DUTY, 0.)
        f = (w - DUTY) / (1 - DUTY); e = f * f * (3 - 2 * f)
        return (HALF - 2 * HALF * e, lift * S(math.pi * f) ** .8)

    def walk(t):
        u = t / CY; a = TAU * u
        p = {'hips.move': (-16 * S(a), -14 + 10 * C(2 * a - .5), 4 * S(2 * a)), 'hips': (1.5 * C(2 * a), 4 * C(a), 3.5 * S(a)), 'belly': (1.2 * C(2 * a - .4), 2 * C(a), 1.5 * S(a)),
             'chest': (-2 + 3 * C(2 * a - .9), -12 * C(a), -6.5 * S(a - .3)), 'pipe1': (-2 + 2.5 * C(2 * a - 1.6), 5 * C(a - .3), 3 * S(a - .6)),
             'pipe2': (3 * C(2 * a - 2.3), 3 * C(a - .6), 3 * S(a - 1.0)), 'head': (0, 2 * C(a - .9), -2 * S(a - 1.2))}
        bellows(p, .6 * S(2 * a)); fire(p, 1 + .04 * max(0, -C(2 * a)), 1.04 + .08 * max(0, -C(2 * a)), t); base(p)
        at, lg, turns = {}, {}, {}
        for n, ph in (('L', 0.), ('R', .5)):
            z, y = step(u + ph, 56); lg[n] = (Q[n] * .25 * y, y, z)
            z2, y2 = step(u + ph - .40, 118); at[n] = HAND[n] + (Q[n] * .55 * y2, y2, z2 - 4); turns[n] = (-.5 * y2 if y2 > 0 else 0, 0, 0)
        legs(p, lg); arms(p, at, {}, turns)
        return p

    R.sampled('walk', walk, CY, 4)

    def clip(name, holds, f, **kw):
        ts = [sum(holds[:i]) for i in range(len(holds))]
        keys = {t: f(t) for t in ts}
        R.clip(name, sum(holds), keys, hold=holds, ease='hold', **kw)
        return keys

    def settle(p, t, L, d=14, out=True):
        """start from the idle's first pose over the first d cycles, and go back to it over the last"""
        w = key(t, (0, 1.), (d, 0.), (L - d, 0.), (L, 1. if out else 0.))
        if w <= 0: return p
        for j, x in I0.items():
            y = p.get(j, (1, 1, 1) if j.endswith('.scale') else 0 if j.endswith('.fade') else (0, 0, 0))
            p[j] = tuple(np.array(y, float) * (1 - w) + np.array(x, float) * w) if np.ndim(x) else y * (1 - w) + x * w
        return p

    def hands(t, *pts):
        """both wrists along a path: pts (time, (x, up, back)) for the +x side"""
        return {n: np.array(key(t, *[(a, (Q[n] * v[0], v[1], v[2])) for a, v in pts])) for n in 'LR'}

    H0 = tuple(HAND['L'])

    # ------------------------------------------------ gather: the breath goes into one gob before the bulb (pray)
    def gather_pose(rear, fill, gob, t):
        """rear 0..1: up and back; fill: the bellows; gob: size of the drop, 0 none"""
        tr = 2.2 * S(t * 1.7) * max(0, rear - .7) / .3
        p = {'hips.move': (0, -14 * rear, 52 * rear), 'belly': (8 * rear, 0, 0), 'chest': (13 * rear + .5 * tr, 0, .6 * tr), 'pipe1': (13 * rear, 0, 0),
             'pipe2': (9 * rear, 0, 0), 'head': (-16 * rear, 0, tr)}
        bellows(p, fill); fire(p, 1 + .16 * rear, 1 + .25 * rear, t, 1 + rear); base(p)
        if gob > .02:
            p['gob.fade'] = -1; p['gob.scale'] = (gob, gob, gob); p['gob'] = (0, (t * 9) % 360, 0); p['gob.move'] = (0, -40 * rear, -10 * gob)
        else:
            p['gob.scale'] = (.05, .05, .05)
        legs(p); arms(p, hands(rear, (0, H0), (1, (H0[0] + 40, H0[1], H0[2] - 20))))
        return p

    W, L = 60, 42
    # the two clips are ONE movement cut in two, because the server plays them one after the other: he draws the breath in, rearing further and further back over the gob; at 6 of the second clip
    # he throws himself down over his fist and it is gone (the way of Callisto's swat, osrskit.follow). Before 22 December, evening, he stood frozen for a second
    from osrskit.rig import strike, more
    LIMBS = [(ARM[n], (HAND[n][0], 0, HAND[n][2]), None, unit(ELB[n])) for n in 'LR'] + [(LEG[n], (FOOT[n][0], 0, FOOT[n][2]), None, -1) for n in 'LR']
    A = strike(R, LIMBS, float(P('armL')[1]), 'swat', length=W + L, hit=W + 3, k=.9, flex=1.2, pelvis='hips', between=['belly'], neck=['pipe1', 'pipe2'], head='head', stand=I0, names=['FL', 'FR', 'HL', 'HR'], reach=1.)
    print('gather', A.gather, A.top, A.hit, 'reach', round(A.reach, 2), A.worst)

    def whole(t):
        k = lambda *q: key(t, (0, 0.), *q, (W + L, 0.)); p = A(t); snap = k((W + 2, 0), (W + 6, 1), (W + 14, .8), (W + 34, 0)); rear = k((10, .7), (24, 1), (W, 1), (W + 6, 0))
        bellows(p, key(t, (0, -.55), (22, 1.), (30, .5), (52, 1.15), (W, 1.2), (W + 6, -1.), (W + 20, -.9), (W + L, -.55))); fire(p, 1 + .16 * rear + .2 * snap, 1 + .25 * rear + .2 * snap, t, 1 + rear + snap); base(p)
        gob = key(t, (0, 0.), (4, 0.), (7, .6), (24, 1.45), (48, 1.95), (W, 2.1))
        if t >= W + 6 or gob <= .02: p['gob.scale'] = (.05, .05, .05)
        elif t < W: p['gob.fade'] = -1; p['gob.scale'] = (gob, gob, gob); p['gob'] = (0, (t * 9) % 360, 0); p['gob.move'] = (0, -40 * rear, -10 * gob)
        else: u = t - W; g = 2.1 - .14 * u; p['gob.fade'] = -1; p['gob.scale'] = (g * .8, g * .8, g * 1.4); p['gob.move'] = (0, -30 * u, -60 * u)          # it leaves him in two keys, growing thin
        for n in 'LR': R.share(p, 'leg' + n, 'hip' + n)
        lift = {n: key(t, (0, 0.), (a, 0.), (a + 6, 70.), (a + 11, 0.), (b, 0.), (b + 5, 60.), (b + 10, 0.), (W + L, 0.)) for n, a, b in (('L', 8, W + 24), ('R', W - 4, W + 30))}; fwd = {'L': key(t, (0, 0.), (8, 0.), (19, 50.), (W + 24, 50.), (W + 34, 0.)), 'R': key(t, (0, 0.), (W - 4, 0.), (W + 7, -95.), (W + 30, -95.), (W + 40, 0.))}
        arms(p, {n: HAND[n] + (Q[n] * .4 * lift[n], lift[n], fwd[n]) for n in 'LR'}, {}, {n: (-.4 * lift[n], 0, 0) for n in 'LR'})          # one fist goes back to brace, the other comes down in front as he lets go
        return settle(p, t, W + L, 8) if t < 8 or t > W + L - 8 else p

    def gather_warn(t): return whole(t)

    clip('gather_warn', [3] * 20, gather_warn, priority=6)

    def gather(t): return whole(W + t)

    clip('gather', [3] * 14, gather, priority=7)

    # ------------------------------------------------ cullet slam: up on the hind legs with both fists over the bulb, then both down (step out)
    def slam_pose(up, down, t):
        tr = 2.6 * S(t * 1.9) * max(0, up - .75) / .25
        p = {'hips': (10 * up - 6 * down, 0, 0), 'hips.move': (0, 34 * up - 26 * down, 30 * up - 40 * down), 'belly': (13 * up - 10 * down, 0, .4 * tr),
             'chest': (17 * up - 15 * down + .6 * tr, 0, tr), 'pipe1': (-9 * up + 6 * down, 0, 0), 'pipe2': (-12 * up + 10 * down, 0, -tr), 'head': (-14 * up + 8 * down, 0, 0)}
        bellows(p, up * 1.1 - down * 1.1 - .3); fire(p, 1 + .1 * up, 1 + .3 * up - .2 * down, t, 1 + up); base(p)
        legs(p)
        return p

    W = 90

    def slam_warn(t):
        up = key(t, (0, 0.), (9, .12), (24, .85), (36, 1.), (W, 1.03))
        p = slam_pose(up, 0, t)
        at = hands(t, (0, H0), (8, (H0[0] + 30, H0[1] + 20, H0[2] + 20)), (21, (430 * K, 580 * K, -60 * K)), (33, (385 * K, 870 * K, -20 * K)), (48, (368 * K, 920 * K, 10 * K)), (W, (372 * K, 940 * K, 26 * K)))
        arms(p, at, {n: (Q[n] * 1, .1, .45) for n in 'LR'}, loose=key(t, (0, 0.), (30, 1.)))
        return settle(p, t, W + 100, 9, False)

    clip('slam_warn', [3] * 30, slam_warn, priority=6)
    TOP = (372 * K, 940 * K, 26 * K)
    LAND = (300 * K, 126 * K, -290 * K)

    def slam(t):
        up = key(t, (0, 1.03), (3, .7), (6, 0.), (30, 0.)); down = key(t, (0, 0.), (3, .35), (6, 1.15), (9, .92), (14, 1.0), (30, .95))
        p = slam_pose(up, down, t)
        at = hands(t, (0, TOP), (3, (360 * K, 620 * K, -300 * K)), (6, LAND), (9, (LAND[0], LAND[1] + 26, LAND[2])), (13, LAND), (30, LAND))
        arms(p, at, {n: (Q[n] * 1, .25, .35) for n in 'LR'}, loose=key(t, (0, 1.), (6, 0.), (30, 0.)))
        p['glass.scale'] = tuple(key(t, (0, (1, 1, 1)), (6, (1, 1, 1)), (9, (1.14, .86, 1.14)), (15, (.95, 1.06, .95)), (22, (1, 1, 1)), (30, (1, 1, 1))))
        return p

    clip('slam', [3] * 10, slam, priority=7)

    def slam_up(t):
        L = 42; w = key(t, (0, 0.), (10, .1), (30, 1.), (L, 1.))
        p = slam_pose(0, .95 * (1 - w), t)
        at = hands(w, (0, LAND), (.5, ((LAND[0] + H0[0]) / 2 + 20, H0[1] + 80, (LAND[2] + H0[2]) / 2)), (1, H0))
        arms(p, at, {n: unit(np.array((Q[n], .25, .35)) * (1 - w) + ELB[n] * w) for n in 'LR'})
        return settle(p, t, L, 12) if t > L - 12 else p

    clip('slam_up', [3] * 14, slam_up, priority=7)

    # ------------------------------------------------ the full breath: three pumps, the bulb swells three times, the fire thins away and there is the man
    def seat(m):
        """where the old man goes to sit on the lip of the pipe, his own pipe into it"""
        return np.array((0, -78 + 24 * m, 18 + 62 * m)) * K

    def breath_pose(brace, fill, swell, show, t, stretch=1.0):
        tr = 2.4 * S(t * 2.1) * brace * max(0, swell - 1.3)
        p = {'hips.move': (0, -34 * brace, 16 * brace), 'belly': (-4 * brace, 0, 0), 'chest': (-7 * brace + 5 * fill * brace, 0, .4 * tr),
             'chest.move': (0, 10 * max(0, fill), 0), 'pipe1': (6 * brace, 0, 0), 'pipe2': (7 * brace, 0, .4 * tr), 'pipe2.move': (0, 46 * brace * min(1, swell - 1), -10 * brace),
             'head': (-9 * brace, 0, tr * .5)}
        bellows(p, fill); base(p)
        g = swell
        p['glass.scale'] = (g, g * stretch, g)
        fire(p, 1 + .55 * max(0, swell - 1) * (1 - show), 1 + .15 * brace, t, 1 + 2 * brace)
        p['flame.fade'] = show; p['man.fade'] = -show
        m = 1 + .7 * min(1, max(0, (swell - 1) / 1.1))
        p['man.scale'] = (m, m, m); p['man.move'] = (0, 8 * (m - 1) * K, 0); p['man'] = (3 * S(t * .5) * show, 0, 0)
        legs(p, {n: (Q[n] * 26 * brace, 0, -6 * brace) for n in 'LR'})
        arms(p, {n: HAND[n] + (Q[n] * 62 * brace, 0, 6 * brace) for n in 'LR'}, {n: unit(ELB[n] + np.array((Q[n] * .4 * brace, .35 * brace, 0))) for n in 'LR'})
        return p

    W = 150                                                             # five ticks: three breaths in

    def breath_warn(t):
        brace = key(t, (0, 0.), (18, .8), (36, 1.), (W, 1.))
        fill = key(t, (0, -.55), (27, 1.0), (39, -.9), (42, -1.), (72, 1.2), (84, -.9), (87, -1.), (126, 1.35), (W, 1.5))
        swell = key(t, (0, 1.), (33, 1.0), (45, 1.34), (57, 1.3), (78, 1.32), (90, 1.74), (102, 1.68), (123, 1.72), (135, 2.3), (141, 2.22), (W, 2.3))
        show = key(t, (0, 0.), (81, 0.), (105, .55), (120, .65), (135, 1.), (W, 1.))
        return settle(breath_pose(brace, fill, swell, show, t), t, W + 100, 9, False)

    clip('breath_warn', [3] * 50, breath_warn, priority=8)

    def breath(t):
        burst = key(t, (0, 0.), (3, 1.), (30, 1.))
        p = breath_pose(1, key(t, (0, 1.5), (6, -1.1), (30, -.8)), 2.3, 1, t)
        p['glass.scale'] = tuple(key(t, (0, (2.3, 2.3, 2.3)), (3, (2.95, 2.95, 2.95)), (30, (3.0, 3.0, 3.0)))) if t < 6 else (.2, .2, .2)
        p['glass.fade'] = key(t, (0, 0.), (3, .55), (6, 1.), (30, 1.))
        kick = key(t, (0, 0.), (6, 1.), (12, .7), (30, .25))
        p['hips.move'] = (0, -34 - 22 * kick, 16 + 34 * kick); p['chest'] = (-7 + 14 * kick, 0, 0); p['pipe1'] = (6 + 9 * kick, 0, 0); p['head'] = (-9 + 6 * kick, 0, 0)
        drop = key(t, (0, 0.), (3, .1), (9, 1.), (30, 1.)); m = p['man.scale'][0]
        p['man.move'] = tuple(np.array(p['man.move']) * (1 - drop) + seat(m) * drop)
        p['man'] = (-14 * kick, 0, 0)
        arms(p, {n: HAND[n] + (Q[n] * 62, 0, 6 + 30 * kick) for n in 'LR'}, {n: unit(ELB[n] + np.array((Q[n] * .4, .35, 0))) for n in 'LR'})
        legs(p, {n: (Q[n] * 26, 0, -6) for n in 'LR'})
        return p

    clip('breath', [3] * 10, breath, priority=8)

    def reblow(t):
        L = 90
        brace = key(t, (0, 1.), (48, .8), (L - 8, 0.), (L, 0.))
        fill = key(t, (0, -.8), (15, .9), (33, -.9), (48, .9), (66, -.9), (L, -.55))
        new = key(t, (0, .12), (15, .14), (33, .52), (48, .56), (66, 1.07), (73, .96), (80, 1.), (L, 1.))
        fade = key(t, (0, 1.), (15, 1.), (21, 0.), (L, 0.))
        back = key(t, (0, 0.), (54, 0.), (75, 1.), (L, 1.))                     # the fire takes hold again and hides him
        p = breath_pose(brace, fill, 1.0, 1 - back, t)
        p['glass.scale'] = (new, new, new); p['glass.fade'] = fade
        p['man.scale'] = tuple(key(t, (0, (1.65, 1.65, 1.65)), (54, (1.45, 1.45, 1.45)), (75, (1., 1., 1.)), (L, (1., 1., 1.))))
        p['man.move'] = tuple(seat(p['man.scale'][0]) * (1 - key(t, (0, 0.), (75, 0.), (84, 1.), (L, 1.))))
        p['man'] = (6 * max(0, -fill) * (1 - back), 0, 0)
        f = key(t, (0, .1), (54, .15), (72, 1.15), (81, .97), (L, 1.))
        fire(p, f, f, t, 1.2)
        return settle(p, t, L, 12) if t > L - 12 else p

    clip('reblow', [3] * 30, reblow, priority=8)

    # ------------------------------------------------ being hit: the bulb is knocked back, the fire gutters, the bellows coughs
    def block(t):
        L = 48; h = key(t, (0, 0.), (6, 1.), (12, .85), (22, -.18), (32, .08), (L, 0.))
        p = {'hips.move': (0, -6 * max(0, h), 18 * h), 'belly': (5 * h, -3 * h, 0), 'chest': (9 * h, -5 * h, 2 * h), 'pipe1': (10 * h, 4 * h, 0), 'pipe2': (12 * h, 3 * h, -5 * h), 'head': (6 * h, 0, -6 * h)}
        bellows(p, -.55 - .45 * h if h > 0 else -.55 - 1.4 * h); fire(p, 1 - .22 * max(0, h), 1 - .2 * max(0, h), t, 1 + h); base(p)
        p['glass.scale'] = (1 + .10 * h, 1 - .09 * h, 1 + .10 * h)
        legs(p); arms(p)
        return settle(p, t, L, 9)

    clip('block', [3] * 16, block, priority=6)

    # ------------------------------------------------ death: he rears for one more breath; the bulb cracks and goes; the fire sinks to nothing; the old man lowers
    # his pipe; the brute pitches onto his chest; all of it fades
    def death(t):
        L = 210
        up = key(t, (0, 0.), (12, .5), (30, 1.), (48, 1.05), (60, .9), (66, 0.), (L, 0.))
        fall = key(t, (0, 0.), (60, 0.), (69, .55), (78, 1.0), (84, .93), (92, 1.0), (L, 1.0))
        fill = key(t, (0, -.55), (30, 1.4), (48, 1.5), (60, 1.2), (78, -1.0), (96, -.55), (108, -1.15), (L, -1.15))
        tr = 4 * S(t * 1.9) * key(t, (0, 0.), (24, 0.), (36, 1.), (54, 1.), (60, 0.))
        p = {'hips': (13 * up - 9 * fall, 0, 0), 'hips.move': (0, 30 * up - 108 * fall, 34 * up - 30 * fall), 'belly': (12 * up - 13 * fall, 0, tr),
             'chest': (15 * up - 17 * fall, 3 * fall, tr + 4 * fall), 'pipe1': (8 * up - 24 * fall, 0, 3 * fall), 'pipe2': (10 * up - 26 * fall, 0, 8 * fall), 'head': (-12 * up - 8 * fall, 0, 10 * fall)}
        bellows(p, fill); base(p)
        swell = key(t, (0, 1.), (30, 1.25), (39, 1.18), (48, 1.5), (54, 1.45))
        p['glass.scale'] = (swell,) * 3 if t < 54 else tuple(key(t, (54, (1.45, 1.45, 1.45)), (60, (2.4, 2.4, 2.4)), (L, (2.4, 2.4, 2.4))))
        p['glass.fade'] = key(t, (0, 0.), (54, 0.), (60, 1.), (L, 1.))
        ember = key(t, (0, 1.), (30, 1.45), (48, 1.2), (60, 1.0), (90, .55), (120, .45), (138, .08), (L, .08))
        fire(p, ember, 1 + .3 * up - .25 * fall, t, key(t, (0, 1.), (30, 2.5), (90, 1.2), (138, 0.), (L, 0.)))
        p['flame.fade'] = key(t, (0, 0.), (54, 0.), (66, .5), (114, .6), (141, 1.), (L, 1.))
        p['man.fade'] = -key(t, (0, 0.), (54, 0.), (66, 1.), (L, 1.))
        m = key(t, (0, 1.), (54, 1.35), (L, 1.35)); p['man.scale'] = (m, m, m); p['man.move'] = tuple(seat(m) * key(t, (0, 0.), (57, 0.), (75, 1.), (L, 1.)))
        p['man'] = (key(t, (0, 0.), (105, 0.), (141, -38.), (L, -38.)), 0, key(t, (0, 0.), (105, 0.), (141, 8.), (L, 8.)))
        p['body.fade'] = key(t, (0, 0.), (156, 0.), (198, 1.), (L, 1.))
        for n in ('man', 'gob'): pass
        gone = key(t, (0, 0.), (162, 0.), (198, 1.), (L, 1.))
        p['man.fade'] = p['man.fade'] * (1 - gone) + gone          # +1 at the end, not 0: the worn model has him showing at rest
        legs(p, {n: (Q[n] * 40 * fall, 0, 14 * fall) for n in 'LR'})
        at = {}
        for n in 'LR':
            rest = HAND[n]
            high = np.array((Q[n] * 430 * K, 640 * K, -90 * K)); lie = np.array((Q[n] * 500 * K, 118 * K, -180 * K))
            at[n] = np.array(key(t, (0, tuple(rest)), (12, tuple(rest)), (30, tuple(high)), (54, tuple(high + (0, 40, 0))), (60, tuple(high)), (75, tuple(lie)), (84, tuple(lie + (0, 30, 0))), (93, tuple(lie)), (L, tuple(lie))))
        arms(p, at, {n: unit(ELB[n] * (1 - up) + np.array((Q[n], .1, .45)) * up) for n in 'LR'})
        return settle(p, t, 2 * L, 9, False)

    clip('death', [3] * 70, death, priority=10, loop_frames=1)

    # ------------------------------------------------ what is not seen is not there: a part hidden at alpha 250 still shows as a speck on bright ground, so wherever
    # the gob or the old man is not in use he is faded right out, shrunk to a point and put inside the trunk. The worn form (model_low) has its old man on
    # `manworn`, which keeps the full motion: there he is meant to be made out at rest.
    for name, clip_ in R.clips.items():
        for t, p in clip_['keys'].items():
            for k in ('', '.move', '.scale'):
                if 'man' + k in p: p['manworn' + k] = p['man' + k]
                else: p['manworn' + k] = (1, 1, 1) if k == '.scale' else (0, 0, 0)
            inside = R.world(p, 'chest')
            for part in ('man', 'gob'):
                if p.get(part + '.fade', 0) >= -.001:
                    R.put(p, part, inside)
                    p[part + '.scale'] = (.02, .02, .02)
                    p[part + '.fade'] = max(p.get(part + '.fade', 0), .04)

