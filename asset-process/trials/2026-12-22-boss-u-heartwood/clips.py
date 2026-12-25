"""The Heartwood's clips. Angles (pitch, yaw, roll), moves (x, up, back); q = +1 the +x half, -1 the other.
Opening the split is trunk roll +q; an arm goes outward with roll -q; a half turns to the middle with yaw -q."""
import math
from osrskit.rig import gait, key

SIDES = (1, -1)
FOOT = {q: (q * 136, 0, -14) for q in SIDES}
LEG = {q: (f'thigh{q}', f'shin{q}', f'foot{q}') for q in SIDES}
OFF = {'veins.fade': -1}


def legs(R, p, step={1: (0, 0), -1: (0, 0)}):
    """Both soles where they belong: step = {q: (lift, back)}."""
    for q in SIDES:
        up, back = step[q]
        back += p.get(f'hip{q}.move', (0, 0, 0))[2]                   # a half that has walked off takes its foot with it
        R.plant(p, LEG[q], FOOT[q], (FOOT[q][0], up, FOOT[q][2] + back), -1)
    return p


def curve(t, pts): return key(t, *pts)


def heart_beat(t, period=45, big=.16):
    """lub-dub: two knocks and a rest."""
    u = (t % period) / period
    return key(u, (0, 1.0), (.12, 1.0 + big), (.24, 1.02), (.36, 1.0 + big * .7), (.55, 1.0), (1, 1.0))


def hands(R, p, e, to, wrist=0.):
    """Both boughs by their wrists: e 0 leaves the pose as it is, 1 puts the wrist at to(q). Easier than turning a shoulder far round."""
    if e <= 0: return p
    for q in SIDES:
        arm = (f'sho{q}', f'fore{q}', f'hand{q}')
        rest = R.world(dict(p), f'hand{q}')
        at = tuple(rest[i] + (to(q)[i] - rest[i]) * e for i in range(3))
        el = R.elbow(p, arm); pole = tuple(el[i] * (1 - e) + (q * 1.0, -.15, .35)[i] * e for i in range(3))
        R.reach(p, arm, at, pole, wrist=(wrist, 0, 0))
    return p


def channels(t, ch):
    p = {}
    for name, pts in ch.items(): p[name] = curve(t, pts)
    return p


def both(ch, name, pts):
    """A channel for both halves; pts given for q and mirrored by the function."""
    for q in SIDES: ch[name.format(q=q)] = [(t, v(q) if callable(v) else v) for t, v in pts]


Z = (0, 0, 0)
ONE = (1, 1, 1)


def idle(t, rage=False, length=90):
    w = .5 - .5 * math.cos(math.tau * t / length)
    lag = .5 - .5 * math.cos(math.tau * (t / length - .12))
    p = {'core.move': (0, -7 * w, 0)}
    k = heart_beat(t, 30 if rage else 45, .26 if rage else .16)
    p['heart.scale'] = (k, k, k)
    p['heart.move'] = (0, 4 * w, 0)
    for q in SIDES:
        p[f'trunk{q}'] = (q * 2.5 * math.sin(math.tau * t / length), 0, q * ((8 + 6 * w) if rage else 8 * w))
        p[f'top{q}'] = ((2.5 + (3 if rage else 0)) * lag, q * (5 if rage else 0), q * 1.5 * lag)
        p[f'sho{q}'] = (-4 * lag + (10 if rage else 0), 0, -q * (3 * lag + (14 if rage else 0)))
        p[f'fore{q}'] = (7 * lag + (12 if rage else 0), 0, 0)
        p[f'hand{q}'] = (-10 * math.sin(math.tau * t / length - q * .8), 0, 0)
        p[f'root{q}'] = (0, q * 5 * math.sin(math.tau * t / length), 0)
    if rage: p.update(OFF)
    return p


def make(R, s, out):
    R.sampled('idle', lambda t: legs(R, idle(t)), 90, 5, priority=5)
    R.sampled('idle2', lambda t: legs(R, idle(t, True, 60)), 60, 4, priority=5)

    # ---------------- walk: the two halves grind past one another, a shoulder at a time
    walk_legs = [(LEG[q], FOOT[q], None, -1) for q in SIDES]
    def body(u, rage=False):
        a, b = math.sin(math.tau * u), math.cos(math.tau * u)
        p = {'core.move': (6 * a, -13 + 6 * math.cos(2 * math.tau * u), 0), 'core': (-2, 2.5 * b, 3 * a), 'heart.move': (0, 5 * math.cos(2 * math.tau * u - 1), 0)}
        k = heart_beat(u * 56, 28, .12); p['heart.scale'] = (k, k, k)
        for q in SIDES:
            p[f'hip{q}.move'] = (0, 0, q * 18 * b)
            p[f'trunk{q}'] = (0, 0, q * (3 + 2.5 * math.cos(2 * math.tau * u - .6) + (7 if rage else 0)))
            p[f'top{q}'] = (-3 + 2 * math.cos(2 * math.tau * u - 1.2), 0, 0)
            p[f'sho{q}'] = (-q * 13 * b + (10 if rage else 0), 0, -q * (6 + (18 if rage else 0)))
            p[f'fore{q}'] = (10 - q * 10 * math.cos(math.tau * u - .7) + (12 if rage else 0), 0, 0)
            p[f'hand{q}'] = (-q * 12 * math.cos(math.tau * u - 1.4), 0, 0)
            p[f'root{q}'] = (0, 8 * math.sin(math.tau * u - 1.2), 0)
        if rage: p.update(OFF)
        return p
    g = gait(R, walk_legs, 56, 4.0, .6, 30, body, tip=10)
    R.sampled('walk', g, 56, 4, priority=5)
    g2 = gait(R, walk_legs, 56, 4.0, .6, 30, lambda u: body(u, True), tip=10)
    R.sampled('walk2', g2, 56, 4, priority=5)
    print('walk reach', round(g.reach, 2))

    # ---------------- attack: the bite. Gapes wide and draws back, then the whole tree falls on you and claps shut
    c = {}
    c['core.move'] = [(0, Z), (10, (14, -26, 34)), (22, (24, -6, 74)), (29, (22, 4, 82)), (34, (-14, -34, -96)), (39, (-18, -22, -84)), (45, (-14, -36, -90)), (57, (6, -4, 10)), (66, Z)]
    c['core'] = [(0, Z), (10, (6, 15, -4)), (22, (17, 25, -6)), (29, (19, 27, -7)), (34, (-16, -13, 5)), (39, (-9, -9, 3)), (45, (-15, -12, 5)), (57, (7, 6, -3)), (66, Z)]          # the whole tree turns away and leans back over one root before it falls: before 22 December, evening, it slid
    c['heart.move'] = [(0, Z), (24, (0, 14, -26)), (30, (0, 14, -30)), (34, (0, -16, -20)), (46, (0, -10, -16)), (66, Z)]
    c['heart.scale'] = [(0, ONE), (24, (1.35, 1.35, 1.35)), (30, (1.45, 1.45, 1.45)), (34, (.9, .9, .9)), (66, ONE)]
    both(c, 'trunk{q}', [(0, Z), (9, lambda q: (0, q * 5, q * 9)), (24, lambda q: (0, q * 15, q * 24)), (30, lambda q: (0, q * 17, q * 27)), (34, lambda q: (0, 0, -q * 1.5)), (39, lambda q: (0, 0, q * 7)), (45, lambda q: (0, 0, -q * 1)), (55, lambda q: (0, 0, q * 5)), (66, Z)])
    both(c, 'top{q}', [(0, Z), (10, (-8, 0, 0)), (24, (18, 0, 0)), (30, (24, 0, 0)), (34, (-14, 0, 0)), (39, (-22, 0, 0)), (46, (-12, 0, 0)), (57, (8, 0, 0)), (66, Z)])
    both(c, 'sho{q}', [(0, Z), (9, lambda q: (-14, 0, -q * 22)), (24, lambda q: (-30, 0, -q * 40)), (30, lambda q: (-34, 0, -q * 44)), (34, lambda q: (50, -q * 14, -q * 10)), (46, lambda q: (44, -q * 12, -q * 8)), (66, Z)])
    both(c, 'fore{q}', [(0, Z), (24, (34, 0, 0)), (30, (40, 0, 0)), (34, (4, 0, 0)), (46, (8, 0, 0)), (66, Z)])
    both(c, 'hand{q}', [(0, Z), (30, (-20, 0, 0)), (34, (6, 0, 0)), (38, (20, 0, 0)), (66, Z)])
    both(c, 'root{q}', [(0, Z), (12, lambda q: (0, -q * 14, 0)), (30, lambda q: (-6, -q * 18, 0)), (38, lambda q: (0, q * 26, 0)), (47, lambda q: (0, -q * 12, 0)), (57, lambda q: (0, q * 7, 0)), (66, Z)])
    LAG = {'top1': 1, 'top-1': 3, 'trunk-1': 2, 'heart.move': 1.5, 'root1': 3, 'root-1': 5}
    def attack(t):
        step = key(t, (0, 0), (25, 0), (34, -96), (50, -96), (60, 0)); lift = key(t, (0, 0), (24, 0), (30, 50), (34, 0), (50, 0), (55, 28), (60, 0)); brace = key(t, (0, 0), (8, 0), (17, 40), (29, 40), (37, 0)); up = key(t, (0, 0), (8, 0), (12, 26), (17, 0), (29, 0), (33, 20), (37, 0))
        d = key(t, (0, 0), (5, 1), (58, 1), (66, 0)); p = {n: curve(max(0, t - d * LAG.get(n, 0)), pts) for n, pts in c.items()}
        # the boughs fly out and back with the gape, one before the other, then are driven into the floor either side of the bite
        for q in SIDES:
            u = max(0, t - (2.5 * d if q < 0 else 0)); e = key(u, (0, 0), (9, .5), (24, 1), (46, 1), (56, .5), (66 - (2.5 * d if q < 0 else 0), 0))
            to = lambda s: key(u, (0, (s * 380, 300, 40)), (12, (s * 330, 190, 60)), (24, (s * 420, 420, 90)), (30, (s * 410, 470, 90)), (34, (s * 220, 30, -285)), (40, (s * 236, 90, -262)), (46, (s * 222, 34, -275)), (66, (s * 290, 200, -60)))
            one = {k: v for k, v in p.items()}; hands(R, one, e, to, key(u, (0, 0), (30, -35), (34, 45), (50, 30), (66, 0))); p.update({k: v for k, v in one.items() if k.split('.')[0] in (f'sho{q}', f'fore{q}', f'hand{q}')})
        return legs(R, p, {1: (up, brace), -1: (lift, step)})
    R.clip('attack', 66, {t: attack(t) for t in (0, 3, 6, 9, 12, 16, 20, 24, 27, 30, 32, 34, 36, 38, 42, 46, 50, 54, 58, 62, 66)},
           hold=[3, 3, 3, 3, 4, 4, 4, 3, 3, 2, 2, 2, 2, 4, 4, 4, 4, 4, 4, 4], ease='hold', priority=6)

    # ---------------- second attack: the amber shot. Both boughs go up over its head, the heart swells out of the split and is snapped forward
    c = {}
    c['core.move'] = [(0, Z), (30, (0, -14, 26)), (44, (0, -16, 32)), (48, (0, -10, -44)), (58, (0, -8, -36)), (78, Z)]
    c['heart.move'] = [(0, Z), (30, (0, 34, -44)), (44, (0, 42, -58)), (48, (0, 30, -150)), (52, (0, 0, 0)), (78, Z)]
    c['heart.scale'] = [(0, ONE), (30, (1.5, 1.5, 1.5)), (38, (1.4, 1.4, 1.4)), (44, (1.85, 1.85, 1.85)), (48, (1.0, 1.0, 1.6)), (52, (.55, .55, .55)), (60, (.6, .6, .6)), (78, ONE)]
    both(c, 'trunk{q}', [(0, Z), (30, lambda q: (0, q * 8, q * 16)), (44, lambda q: (0, q * 10, q * 19)), (48, lambda q: (0, 0, q * 5)), (78, Z)])
    both(c, 'top{q}', [(0, Z), (30, (12, 0, 0)), (44, (17, 0, 0)), (48, (-20, 0, 0)), (58, (-12, 0, 0)), (78, Z)])
    def spit(t):
        p = channels(t, c)
        # the boughs by their hands: up beside the two heads like a crown, then flung down as the amber goes
        e = key(t, (0, 0), (8, .25), (24, 1), (44, 1), (49, 1), (60, .8), (78, 0))
        to = lambda q: key(t, (0, (q * 330, 470, -40)), (24, (q * 320, 600, -30)), (44, (q * 300, 640, 0)), (46, (q * 300, 640, 0)), (49, (q * 250, 250, -230)), (60, (q * 260, 250, -200)), (78, (q * 290, 230, -90)))
        hands(R, p, e, to, key(t, (0, 0), (30, -30), (49, 25), (78, 0)))
        return legs(R, p)
    R.clip('spit', 78, {t: spit(t) for t in (0, 4, 8, 12, 16, 20, 25, 30, 34, 38, 41, 44, 46, 48, 51, 54, 58, 63, 68, 73, 78)},
           hold=[4, 4, 4, 4, 4, 5, 5, 4, 4, 3, 3, 2, 2, 3, 3, 4, 5, 5, 5, 5], ease='hold', priority=6)

    # ---------------- the special: it comes apart. 150 cycles of warning (5 ticks), the two halves stand off and clap shut on the lane between them
    W, F = 250, -384                                             # how far each half stands off, and how far forward: three tiles, round the player
    c = {}
    both(c, 'hip{q}.move', [(0, Z), (22, lambda q: (-q * 4, 0, 0)), (30, lambda q: (q * 6, 0, 0)), (44, lambda q: (q * W * .7, 150, F * .5)), (58, lambda q: (q * W, 0, F)), (132, lambda q: (q * (W + 16), 0, F)), (140, lambda q: (q * (W + 26), 14, F)), (145, lambda q: (q * W * .62, 64, F)), (150, lambda q: (0, 0, F))])
    both(c, 'hip{q}', [(0, Z), (30, Z), (58, lambda q: (0, -q * 24, 0)), (132, lambda q: (0, -q * 30, 0)), (150, Z)])
    both(c, 'trunk{q}', [(0, Z), (8, lambda q: (0, 0, q * 7)), (13, lambda q: (0, 0, -q * 1)), (18, lambda q: (0, 0, q * 10)), (30, lambda q: (0, 0, q * 3)), (44, lambda q: (0, 0, q * 12)), (58, lambda q: (0, 0, -q * 3)), (70, lambda q: (0, 0, q * 5)), (132, lambda q: (0, 0, q * 13)), (140, lambda q: (0, 0, q * 17)), (145, lambda q: (0, 0, q * 4)), (150, lambda q: (0, 0, -q * 7))])
    both(c, 'top{q}', [(0, Z), (30, (10, 0, 0)), (58, (-8, 0, 0)), (132, lambda q: (8, -q * 4, q * 5)), (140, lambda q: (12, -q * 6, q * 8)), (150, (-10, 0, 0))])
    both(c, 'sho{q}', [(0, Z), (20, lambda q: (8, 0, -q * 16)), (44, lambda q: (10, 0, -q * 70)), (58, lambda q: (34, 0, -q * 56)), (90, lambda q: (44, -q * 18, -q * 84)), (132, lambda q: (58, -q * 26, -q * 108)), (140, lambda q: (56, -q * 24, -q * 118)), (150, lambda q: (62, -q * 44, -q * 14))])
    both(c, 'fore{q}', [(0, Z), (44, (24, 0, 0)), (132, lambda q: (36, 0, q * 8)), (150, (14, 0, 0))])
    both(c, 'hand{q}', [(0, Z), (58, (-14, 0, 0)), (132, (-28, 0, 0)), (150, (20, 0, 0))])
    both(c, 'root{q}', [(0, Z), (44, lambda q: (0, -q * 16, 0)), (58, lambda q: (0, q * 12, 0)), (70, Z), (150, Z)])
    c['heart.move'] = [(0, Z), (30, (0, 8, -20)), (44, (0, 110, F * .5)), (58, (0, 66, F + 130)), (132, (0, 100, F + 130)), (150, (0, 0, F))]
    c['strand.move'] = list(c['heart.move'])
    c['strand.scale'] = [(0, ONE), (30, ONE), (44, (8.5, 1.2, 1.2)), (58, (15, 1.5, 1)), (132, (16.5, 1.0, .9)), (140, (17, .7, .8)), (145, (10, 1, 1)), (150, ONE)]
    def warn(t):
        p = channels(t, c)
        beat = key(t, (0, 1.0), (10, 1.35), (16, 1.1), (30, 1.4), (58, 1.5))
        if t > 58: beat = 1.45 + .32 * max(0, math.sin(math.tau * (t - 58) / key(t, (58, 24), (140, 12)))) + key(t, (58, 0), (140, .25))
        if t >= 147: beat = 1.0
        p['heart.scale'] = (beat, beat, beat)
        p['veins.fade'] = -min(1, max(0, (t - 6) / 24))
        lift = key(t, (0, 0), (30, 0), (44, 150), (58, 0), (132, 0), (140, 14), (145, 64), (150, 0))
        e = key(t, (0, 0), (44, 0), (66, 1), (150, 1))
        sway = lambda q: (lambda u: (0, 26 * math.sin(u / 9 - 1.3 - q) * math.exp(-u / 60) + 10 * math.sin(u / 13 + q), 38 * math.sin(u / 9 - 2.0 - q) * math.exp(-u / 55) + 14 * math.sin(u / 13 - .8 + q)))(max(0, t - 58)) if 58 < t < 140 else (0, 0, 0)
        aim = lambda q: key(t, (58, (q * 590, 270, F - 40)), (66, (q * 590, 260, F - 40)), (132, (q * 500, 610, F + 30)), (142, (q * 500, 640, F + 50)), (146, (q * 420, 520, F - 60)), (150, (q * 150, 250, F - 210)))
        to = lambda q: tuple(a + b for a, b in zip(aim(q), sway(q)))
        # each half is on ONE leg: it comes down on it, sinks, catches itself; the hip goes over the foot and the side with no leg sags
        on = key(t, (30, 0), (58, 1), (136, 1), (150, 0))
        land = max(0, t - 58); dip = 40 * math.sin(land / 7.0) * math.exp(-land / 16) if 58 < t < 112 else 0
        for q in SIDES:
            bal = math.sin((t - 58) / 13.0 + (0 if q > 0 else 2.2))
            h_ = p.get(f'hip{q}', (0, 0, 0))
            p[f'hip{q}'] = (h_[0] - 3 * bal * on, h_[1], h_[2] - q * (11 + 3.5 * bal + .15 * dip) * on)
            p[f'thigh{q}'] = (0, 0, q * 19 * on)
            x, u, b = p.get(f'hip{q}.move', (0, 0, 0)); p[f'hip{q}.move'] = (x, u - max(0, dip), b)
        hands(R, p, e, to, key(t, (58, 0), (132, -30), (142, -35), (150, 40)))
        legs(R, p, {1: (lift, 0), -1: (lift, 0)})
        if on > 0:                                                   # the sole on the floor again after all that leaning
            for q in SIDES:
                lo = R.low(p, s, [f'foot{q}']) - (lift - 19 if lift else 0)
                x, u, b = p[f'hip{q}.move']; p[f'hip{q}.move'] = (x, u - (lo + 0) * on if lift == 0 else u, b)
                legs(R, p, {1: (lift, 0), -1: (lift, 0)})
        return p
    R.sampled('warn', warn, 150, 3, loop=False, priority=8)

    # ---------------- the clap, from the damage tick, and the slow drawing apart and together after it
    c = {}
    F = -384
    c['core.move'] = [(0, (0, -30, 0)), (6, (0, -10, 0)), (12, (0, -26, 0)), (36, (0, -20, 0)), (78, Z)]
    home = [(0, (0, 0, F)), (40, (0, 0, F)), (52, (0, 130, F * .5)), (64, Z), (78, Z)]
    # two stone slabs do not stick: they bounce off each other once, and again smaller
    both(c, 'hip{q}.move', [(0, (0, 0, F)), (5, lambda q: (q * 58, 14, F)), (10, lambda q: (q * 4, 0, F)), (15, lambda q: (q * 26, 5, F)), (21, (0, 0, F))] + home[1:])
    c['heart.move'] = list(home); c['strand.move'] = list(home)
    both(c, 'trunk{q}', [(0, lambda q: (0, 0, -q * 3)), (5, lambda q: (0, 0, q * 9)), (10, lambda q: (0, 0, -q * 2)), (15, lambda q: (0, 0, q * 3)), (20, lambda q: (0, 0, -q * 3)), (36, lambda q: (0, 0, -q * 2)), (58, lambda q: (0, 0, q * 9)), (78, Z)])
    both(c, 'top{q}', [(0, (-24, 0, 0)), (6, (-10, 0, 0)), (12, (-18, 0, 0)), (36, (-16, 0, 0)), (58, (6, 0, 0)), (78, Z)])
    both(c, 'sho{q}', [(0, lambda q: (66, -q * 46, -q * 12)), (8, lambda q: (52, -q * 34, -q * 16)), (36, lambda q: (46, -q * 30, -q * 12)), (58, lambda q: (-6, 0, -q * 18)), (78, Z)])
    both(c, 'fore{q}', [(0, (14, 0, 0)), (36, (18, 0, 0)), (78, Z)])
    both(c, 'hand{q}', [(0, (26, 0, 0)), (8, (6, 0, 0)), (78, Z)])
    def clap(new):
        t = key(new, (0, 0), (20, 20), (23, 40), (44, 66), (60, 78), f=lambda u: u)
        p = channels(t, c)
        k = key(t, (0, .8), (6, 1.3), (20, 1.0), (78, 1.0)); p['heart.scale'] = (k, k, k)
        p['veins.fade'] = key(t, (0, -1), (30, -1), (60, 0))
        lift = key(t, (0, 0), (42, 0), (52, 130), (64, 0))
        return legs(R, p, {1: (lift, 0), -1: (lift, 0)})
    R.clip('clap', 60, {t: clap(t) for t in (0, 3, 5, 7, 10, 12, 15, 18, 21, 23, 26, 29, 32, 35, 38, 41, 44, 48, 53)},
           hold=[3, 2, 2, 3, 2, 3, 3, 3, 2, 3, 3, 3, 3, 3, 3, 3, 4, 5, 7], ease='hold', priority=8)

    # ---------------- struck: the stone cracks open for a moment
    c = {}
    c['core.move'] = [(0, Z), (8, (0, -12, 46)), (20, (0, -8, 34)), (54, Z)]
    c['heart.scale'] = [(0, ONE), (8, (.62, .62, .62)), (20, (1.3, 1.3, 1.3)), (54, ONE)]
    both(c, 'trunk{q}', [(0, Z), (8, lambda q: (0, q * 6, q * 13)), (20, lambda q: (0, q * 2, q * 4)), (54, Z)])
    both(c, 'top{q}', [(0, Z), (8, lambda q: (17 + q * 5, q * 8, 0)), (24, (8, 0, 0)), (54, Z)])
    both(c, 'sho{q}', [(0, Z), (8, lambda q: (-20 - q * 8, 0, -q * 24)), (24, lambda q: (-6, 0, -q * 8)), (54, Z)])
    both(c, 'fore{q}', [(0, Z), (11, (26, 0, 0)), (54, Z)])
    def hurt(t):
        back = key(t, (0, 0), (10, 52), (30, 52), (48, 0)); lift = key(t, (0, 0), (5, 22), (10, 0), (30, 0), (39, 18), (48, 0))
        return legs(R, channels(t, c), {1: (lift, back), -1: (0, 0)})
    R.clip('hurt', 54, {t: hurt(t) for t in (0, 3, 5, 8, 11, 15, 20, 26, 30, 35, 39, 44, 48, 54)},
           hold=[3, 2, 3, 3, 4, 5, 6, 4, 5, 4, 5, 4, 6], ease='hold', priority=6)

    # ---------------- the second state: it staggers, the stone splits into seams of light, it gapes and stays lit
    c = {}
    c['core.move'] = [(0, Z), (10, (0, -34, 30)), (36, (0, -40, 26)), (48, (0, -4, -20)), (80, (0, -4, -16)), (105, (0, -3, 0))]
    c['heart.move'] = [(0, Z), (48, (0, 24, -50)), (80, (0, 24, -50)), (105, Z)]
    both(c, 'trunk{q}', [(0, Z), (10, lambda q: (0, 0, q * 9)), (22, lambda q: (0, 0, -q * 3)), (36, lambda q: (0, 0, -q * 4)), (48, lambda q: (0, q * 16, q * 27)), (80, lambda q: (0, q * 14, q * 24)), (105, lambda q: (0, 0, q * 7))])
    both(c, 'top{q}', [(0, Z), (10, (8, 0, 0)), (36, (-26, 0, 0)), (48, lambda q: (20, q * 6, 0)), (80, lambda q: (16, q * 6, 0)), (105, lambda q: (0, q * 5, 0))])
    both(c, 'sho{q}', [(0, Z), (36, lambda q: (34, -q * 30, -q * 6)), (48, lambda q: (16, 0, -q * 96)), (80, lambda q: (14, 0, -q * 88)), (105, lambda q: (10, 0, -q * 14))])
    both(c, 'fore{q}', [(0, Z), (36, (30, 0, 0)), (48, (44, 0, 0)), (80, (38, 0, 0)), (105, (12, 0, 0))])
    def phase(t):
        p = channels(t, c)
        k = key(t, (0, 1.0), (10, .7), (36, .7), (48, 1.9), (80, 1.7), (105, 1.0))
        if 48 < t < 84:                                    # it does not hold still while it roars
            k += .18 * math.sin(math.tau * t / 12)
            for q in SIDES:
                a, y, r = p[f'top{q}']; p[f'top{q}'] = (a + 3.5 * math.sin(math.tau * t / 9 + q), y, r + q * 2.5 * math.sin(math.tau * t / 12))
        p['heart.scale'] = (k, k, k)
        hands(R, p, key(t, (0, 0), (36, 0), (48, 1), (80, 1), (105, 0)), lambda q: key(t, (36, (q * 300, 260, -150)), (48, (q * 450, 480, -60)), (80, (q * 440, 455, -60))), -20)
        p['veins.fade'] = key(t, (0, 0), (12, 0), (18, -.75), (24, -.25), (30, -.85), (36, -.5), (45, -1), (105, -1))
        return legs(R, p)
    R.sampled('phase', phase, 105, 3, loop=False, priority=9)

    # ---------------- death, one thing and then what follows from it: the amber goes out; with nothing holding them the two halves part, and each goes over to its own side like a felled
    # trunk, slowly at first, the second a moment after the first, the split side up; then they fade. Each half is a body of its own and is laid down as one (osrskit.down.lay).
    from osrskit.down import Body, course, lay
    from osrskit.rig import more
    L, T0 = 210, 78
    PARTS = ('hip', 'trunk', 'top', 'clav', 'sho', 'fore', 'hand', 'thigh', 'shin', 'foot', 'root')

    def dying(t):
        """Up to the moment they part: struck, the light goes, the knees sag, the arms droop."""
        p = {}
        k = key(t, (0, 1.0), (6, 1.55), (12, .75), (18, 1.3), (24, .7), (30, 1.1), (36, .75), (44, .9), (60, .8), (L, .8)); p['heart.scale'] = (k, k, k)
        p['heartlight.fade'] = key(t, (0, 0), (40, 0), (58, 1)); p['eyes.fade'] = key(t, (0, 0), (20, 0), (23, .6), (27, 0), (36, 0), (40, .6), (44, .2), (58, 1))
        p['veins.fade'] = key(t, (0, 0), (6, -1), (14, -.4), (20, -.9), (28, -.3), (34, -.6), (44, 0)); p['body.fade'] = key(t, (0, 0), (170, 0), (L - 4, 1))
        jolt = key(t, (0, 0), (8, 1), (18, .7), (32, .1), (40, 0)); droop = key(t, (30, 0), (64, .7), (T0, 1)); sag = key(t, (0, 0), (40, 0), (62, .6), (T0, 1))
        p['core.move'] = (0, -8 * min(1, t / 10) - 26 * sag, key(t, (0, 0), (8, 42), (20, 30), (44, 8), (70, 0)))
        for q in SIDES:
            p[f'trunk{q}'] = (0, 0, q * key(t, (0, 0), (8, 9), (20, 4), (44, -3), (66, -2), (T0, 3))); p[f'top{q}'] = (16 * jolt - 13 * droop, 0, 0)
            p[f'sho{q}'] = (-28 * jolt + 9 * droop, 0, -q * (38 * jolt + 2 * droop)); p[f'fore{q}'] = (26 * jolt + 16 * droop, 0, 0); p[f'hand{q}'] = (-20 * jolt + 24 * droop, 0, 0)
        d = key(t, (0, 0), (T0, 0), (T0 + 14, 1)); p['strand.scale'] = (1 - .95 * d,) * 3; p['strand.move'] = (0, -200 * d, -60 * d)
        fall = key(t, (T0 + 2, 0), (T0 + 20, 1), f=lambda u: u * u); p['heart.move'] = (0, -300 * fall + 26 * math.sin(math.pi * min(1, max(0, (t - T0 - 20) / 11))) * (t > T0 + 20), -60 * fall)
        legs(R, p)
        for q in SIDES:                                                               # the dragging root stays on the floor, not in it
            for _ in range(6):
                lo = R.low(p, s, [f'root{q}'])
                if lo >= -2: break
                x, u, b = p.get(f'root{q}.move', (0, 0, 0)); p[f'root{q}.move'] = (x, u - 1.2 * lo, b)
        return p

    S0 = dying(T0); go = {}
    for q in SIDES:
        own = [f'{a}{q}' for a in PARTS]; B = Body(R, s, own); mine = lambda p, own=own: {j: v for j, v in p.items() if j.split('.')[0] in own}
        share = lambda p, q=q: R.share(p, f'sho{q}', f'clav{q}'); E = dict(S0); [E.pop(k, None) for k in list(mine(E))]
        E.update({f'hip{q}': (0, 0, q * 84), f'hip{q}.move': (q * 95, 0, 0), f'sho{q}': (26, 0, -q * 96), f'thigh{q}': (8, 0, 0), f'shin{q}': (-14, 0, 0)})
        print('half', q, lay(R, E, s, {f'hip{q}': (12, 14, 16), f'trunk{q}': (14, 14, 12), f'top{q}': (16, 16, 14), f'sho{q}': (50, 50, 50), f'fore{q}': (45, 40, 45), f'hand{q}': (40, 40, 40), f'thigh{q}': (30, 25, 30), f'shin{q}': (35, 15, 15), f'foot{q}': (35, 15, 20), f'root{q}': (50, 50, 60)},
                               {f'hip{q}': 1., f'trunk{q}': 1.2, f'top{q}': 1.2, f'sho{q}': .5, f'fore{q}': .5, f'hand{q}': .5, f'thigh{q}': .6, f'shin{q}': .5, f'foot{q}': .4, f'root{q}': .5}, root=f'hip{q}', body=B, then=share, rounds=4000))
        a = T0 + (0 if q > 0 else 7); b = a + (28 if q > 0 else 26); hop = more(dict(E), {f'hip{q}.move': (0, 9, 0), f'top{q}': (0, 0, -q * 5), f'sho{q}': (0, 0, -q * 6)})
        go[q] = course(R, s, [(0, S0), (a, S0), (b, E, 'fall'), (b + 4, hop), (b + 8, E, 'fall'), (L, E)], f'hip{q}', late={f'fore{q}': 2, f'hand{q}': 4, f'root{q}': 3}, body=B, then=share), mine

    def dead(t):
        p = dying(t)
        if t <= T0: return p
        c = S0['core.move']; p['core.move'] = c
        for q in SIDES: f, mine = go[q]; [p.pop(k) for k in list(mine(p))]; p.update(mine(f(t)))
        return p
    ts = [0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36, 40, 44, 48, 52, 58, 64, 71, 78, 83, 87, 91, 94, 97, 100, 103, 106, 108, 110, 112, 114, 116, 119, 122, 126, 132, 170, 176, 182, 188, 194, 200, 206]
    R.clip('death', L, {t: dead(t) for t in ts}, hold=[b - a for a, b in zip(ts, ts[1:])] + [L - ts[-1]], ease='hold', priority=10, loop_frames=1)
    for name, clip in R.clips.items():
        for p in clip['keys'].values():
            for q in SIDES:
                R.share(p, f'sho{q}', f'clav{q}')
                if name != 'death':                                  # the dragging root stays on the floor, not in it
                    lo = R.low(p, s, [f'root{q}'])
                    for _ in range(3):
                        if lo >= -4: break
                        x, u, b = p.get(f'root{q}.move', (0, 0, 0)); p[f'root{q}.move'] = (x, u - 1.3 * lo, b); lo = R.low(p, s, [f'root{q}'])
    # 22 December, evening: a real one's hips, chest and head laid under the big moves (osrskit.onto); names, lengths and hits as they were
    from osrskit.onto import onto
    print(onto(R, s, ['spit'], 'cast', 48, 430, pelvis='core', chest=None, limbs=[LEG[q] for q in SIDES], k=.4, turn=.75, hang={f'top{q}': 26 for q in SIDES} | {f'root{q}': 22 for q in SIDES}))
    import time; t0 = time.time(); R.write(out); print('T write', round(time.time() - t0))
