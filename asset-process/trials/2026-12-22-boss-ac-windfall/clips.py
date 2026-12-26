"""The Windfall's clips. One function makes a pose from a few numbers a player would notice (how wide the bite is, where the
hands are, what the grub does); each clip is a list of those numbers over time."""
import math
import numpy as np
from osrskit.rig import key, more

TAU = math.tau
ARM = {1: ('armL', 'foreL', 'handL'), -1: ('armR', 'foreR', 'handR')}
LEG = {1: ('thighL', 'shinL', 'footL'), -1: ('thighR', 'shinR', 'footR')}
WRIST = {1: (258, 72, -48), -1: (-258, 72, -48)}
FOOT = {1: (128, 0, -12), -1: (-128, 0, -12)}
Z = (0, 0, 0)
SKIN = []
# x/up/back of the hips, pitch/roll/yaw of the apple, open: how far the bite gapes (degrees), tp/ty: grub tongue up/sideways,
# out: how far the grub pushes out of the mouth, tail: tail swing, sp/sr: stalk, hl/hr: hands (dx, dup, dback), fl/fr: feet,
BASE = dict(x=0, up=0, back=0, pitch=0, roll=0, yaw=0, open=0, tp=0, ty=0, out=0, tail=0, tu=0, sp=0, sr=0, hl=Z, hr=Z, fl=Z, fr=Z)


def pose(R, v, lag=None, t=0.):
    lag = lag or v
    p = {'hips.move': (v['x'], v['up'], v['back']), 'hips': (0, v['yaw'], 0), 'body': (v['pitch'], 0, v['roll']),
         'top': (v['open'], 0, 0),
         'g1': (v['tp'] * .5, v['ty'] * .5, 0), 'g2': (v['tp'], lag['ty'] * .9, 0), 'g3': (lag['tp'] * .9, -lag['ty'] * .6, lag['ty'] * .5),
         'g1.move': (0, 0, -v['out']),
         't1': (lag['tu'] * .5, v['tail'], 0), 't2': (lag['tu'], lag['tail'] * 1.3, 0), 't3': (lag['tu'], -lag['tail'], 0),
         'stalk': (lag['sp'], 0, lag['sr']), 'leaf': (lag['sp'] * .8, 0, lag['sr'] * 1.6)}
    for q, hk, fk in ((1, 'hl', 'fl'), (-1, 'hr', 'fr')):
        at = tuple(a + b for a, b in zip(WRIST[q], v[hk]))
        R.reach(p, ARM[q], at, (q * 1, .35, .45))
        turn = (min(60, max(-10, v[hk][1] * .12)), 0, q * min(30, max(0, v[hk][1] * .1)))
        R.put(p, ARM[q][2], at, turn)
        lo = R.low(p, SKIN[0], [ARM[q][2]])
        if lo < 0:                                                              # the knuckles rest on the grass, never in it
            at = (at[0], at[1] - lo, at[2])
            R.reach(p, ARM[q], at, (q * 1, .35, .45))
            R.put(p, ARM[q][2], at, turn)
        R.plant(p, LEG[q], FOOT[q], tuple(a + b for a, b in zip(FOOT[q], v[fk])), -1)
    return p


def mix(t, keys):
    """keys: [(cycle, {numbers})]; a number not named keeps BASE (not the last key)"""
    out = {}
    for n, b in BASE.items():
        pts = [(c, d.get(n, b)) for c, d in keys]
        if isinstance(b, tuple):
            out[n] = tuple(key(t, *[(c, x[i]) for c, x in pts]) for i in range(3))
        else:
            out[n] = key(t, *pts)
    return out


def act(R, name, length, keys, hold=3, late=4, extra=None, **seq):
    holds = [hold] * (length // hold) + ([length % hold] if length % hold else [])
    ks, t = {}, 0
    for h in holds:
        v = mix(t, keys)
        p = pose(R, v, mix(max(0, t - late), keys), t)
        if extra:
            extra(t, p, v)
        ks[t] = p
        t += h
    R.clip(name, length, ks, hold=holds, ease='hold', **seq)


def make(R, s):
    SKIN[:] = [s]
    # ---------------------------------------------------------------- idle: it breathes by its bite; the grub looks about
    def idle(t):
        u = t / 96 * TAU
        v = dict(BASE, up=-4 + 5 * math.sin(2 * u), open=1 + 7 * math.sin(2 * u - .6), ty=16 * math.sin(u), tp=6 * math.sin(2 * u + 1),
                 out=8 + 14 * math.sin(u + .7), tail=12 * math.sin(u + 2), tu=5 * math.sin(2 * u), sp=4 * math.sin(2 * u - 1), sr=6 * math.sin(u),
                 roll=1.5 * math.sin(u))
        return v
    R.sampled('idle', lambda t: pose(R, idle(t), idle(t - 8), t), 96, 4)

    # ---------------------------------------------------------------- walk: it rolls along on its knuckles, hand with the far foot
    C, D = 60, .6
    half = 4 * 128 / 100 * C * D / 2          # the client carries it 4 a cycle; drawn at scale 100 that is this much of the model

    def step(u, lift):
        w = u % 1
        if w < D:
            return (0, 0, -half + 2 * half * w / D)
        s_ = (w - D) / (1 - D)
        e = s_ * s_ * (3 - 2 * s_)
        return (0, lift * math.sin(math.pi * s_) ** .8, half - 2 * half * e)

    def walk(t):
        u = t / C
        return dict(BASE, up=-14 + 9 * math.cos(2 * TAU * (u - .05)), roll=6 * math.sin(TAU * u + .5), yaw=5 * math.sin(TAU * u),
                    pitch=-3 + 2 * math.sin(2 * TAU * u), open=3 + 6 * math.sin(2 * TAU * u - 1.2), ty=14 * math.sin(TAU * u),
                    tp=8 * math.sin(2 * TAU * u), out=12, tail=18 * math.sin(TAU * u - 1), tu=6 * math.sin(2 * TAU * u),
                    sp=8 * math.sin(2 * TAU * u - 1.5), sr=10 * math.sin(TAU * u - 1),
                    fl=step(u, 34), fr=step(u + .5, 34), hl=step(u + .55, 52), hr=step(u + .05, 52))
    R.sampled('walk', lambda t: pose(R, walk(t), walk(t - 6), t), C, 3)

    # ---------------------------------------------------------------- attack: the Bite. rears back gaping, hurls itself on you, snaps
    gape = dict(back=55, up=-22, pitch=13, open=36, out=-55, tp=30, sp=-22, tail=-14, hl=(30, 60, 30), hr=(-30, 60, 30))
    act(R, 'attack', 66, [
        (0, {}), (9, gape), (21, dict(gape, back=68, open=40, up=-26)),
        (26, dict(back=-70, up=26, pitch=-4, open=42, out=-20, hl=(-30, 130, -110), hr=(30, 130, -110), fl=(0, 30, -60), sp=26)),
        (30, dict(back=-128, up=-8, pitch=2, open=-12, out=-108, hl=(-62, -6, -150), hr=(62, -6, -150), fl=(0, 0, -100), fr=(0, 0, -30), sp=34, tu=-24)),
        (33, dict(back=-132, up=-16, pitch=0, open=-15, out=-108, hl=(-62, -6, -150), hr=(62, -6, -150), fl=(0, 0, -100), fr=(0, 0, -30), sp=-12, tu=14)),
        (40, dict(back=-130, up=-10, pitch=1, open=-4, out=-95, ty=22, hl=(-62, -6, -150), hr=(62, -6, -150), fl=(0, 0, -100), fr=(0, 0, -30))),
        (48, dict(back=-80, up=-4, pitch=2, open=-12, out=-95, ty=-4, hl=(-20, 60, -75), hr=(62, -6, -150), fl=(0, 0, -100), fr=(0, 0, -30))),
        (56, dict(back=-30, open=6, out=30, hr=(20, 60, -70), fl=(0, 26, -40))),
        (66, {})], hold=3, priority=6)

    # ---------------------------------------------------------------- warn: Windfall. it hauls itself back up where it fell from, and hangs
    squat = dict(up=-46, open=-11, out=-108, sp=22, tail=-8, hl=(40, 0, -10), hr=(-40, 0, -10))

    def hung(a):
        return dict(up=215 + a, pitch=-16, open=30, out=40, tp=-34, sp=-18, tail=10, tu=30,
                    hl=(30, 540 + a, 40), hr=(-30, 540 + a, 40), fl=(-14, 200 + a, 14), fr=(14, 200 + a, 14))
    keys = [(0, {}), (10, squat), (22, dict(squat, up=-58)),
            (27, dict(up=70, open=8, sp=30, hl=(10, 190, -20), hr=(-10, 190, -20), fl=(0, 30, 0), fr=(0, 30, 0))),
            (36, hung(14))]
    keys += [(c, dict(hung(10 if i % 2 else -8), roll=(7 if i % 2 else -7), ty=(26 if i % 2 else -26), sr=(14 if i % 2 else -14),
                      open=30 + i, tail=(20 if i % 2 else -20))) for i, c in enumerate(range(48, 106, 11))]
    keys += [(108, dict(hung(34), open=42)),                                      # one last heave up: now
             (114, dict(up=120, pitch=-6, open=24, sp=40, hl=(60, 300, 0), hr=(-60, 300, 0), fl=(0, 100, 0), fr=(0, 100, 0), tu=-30)),
             (120, dict(up=-44, open=14, sp=44, hl=(62, -4, -20), hr=(-62, -4, -20), fl=(24, 0, -6), fr=(-24, 0, -6)))]

    def shade(t, p, v):
        f = key(t, (0, 1), (22, 1.12), (36, .42), (60, .55), (108, 1.25), (120, 1.3))
        p['shadow.scale'] = (f, 1, f)
    act(R, 'warn', 120, keys, hold=3, late=3, extra=shade, priority=7)

    # ---------------------------------------------------------------- slam: it lands, splays and wobbles back into shape
    down = dict(up=-44, open=14, sp=44, hl=(62, 24, -20), hr=(-62, 24, -20), fl=(24, 0, -6), fr=(-24, 0, -6))

    def squash(t, p, v):
        a = key(t, (0, 1.26), (3, 1.30), (9, .90), (15, 1.08), (21, .98), (27, 1), (48, 1))
        b = key(t, (0, .72), (3, .68), (9, 1.14), (15, .93), (21, 1.02), (27, 1), (48, 1))
        p['body.scale'] = (a, b, a)
        f = key(t, (0, 1.3), (30, 1), (48, 1))
        p['shadow.scale'] = (f, 1, f)
    act(R, 'slam', 48, [(0, down), (3, dict(down, up=-52, open=40, out=50, sp=-30, tu=40)), (9, dict(down, up=10, open=-18, out=-90, sp=30, tu=-10)),
                        (18, dict(down, up=-30, open=12, roll=6, ty=24)), (28, dict(down, up=-26, open=4, roll=-6, ty=-24)),
                        (36, dict(up=-6, hl=(20, 40, -10))), (48, {})], hold=3, late=3, extra=squash, priority=7)

    # ---------------------------------------------------------------- block: struck. it rocks back on its heels, the lid flaps, the grub squeals
    hurt = dict(back=50, up=-12, pitch=17, open=28, out=60, tp=36, ty=14, sp=-34, sr=16, tail=24, roll=-7,
                hl=(46, 90, 20), hr=(-20, 30, 40), fr=(0, 0, 54))
    act(R, 'block', 48, [(0, {}), (6, hurt), (12, dict(hurt, open=-14, sp=30, ty=-24)), (21, dict(hurt, back=36, open=6, sp=-10, tail=-10)),
                         (34, dict(back=12, hr=(0, 0, 14), fr=(0, 26, 24))), (48, {})], hold=3, priority=5)

    # ---------------------------------------------------------------- death: it reels, topples onto its back, and the grub walks out
    keys = [(0, {}), (9, dict(hurt)), (24, dict(back=-22, up=-20, pitch=-12, open=-6, roll=8, out=-30, sp=20, hl=(30, 0, -30), hr=(-30, 0, -30))),
            (40, dict(back=20, up=-62, pitch=6, open=14, roll=-9, sp=-16, hl=(40, 0, 0), hr=(-40, 0, 0))),
            (58, dict(back=70, up=-40, pitch=44, open=26, sp=-24, hl=(30, 250, 60), hr=(-30, 230, 60), fl=(10, 70, -90), fr=(-10, 50, -80))),
            (68, dict(back=104, up=-72, pitch=72, open=36, sp=30, tu=40, hl=(70, 30, 120), hr=(-70, 20, 120), fl=(18, 120, -100), fr=(-18, 90, -90))),
            (76, dict(back=100, up=-62, pitch=64, open=26, hl=(70, 50, 120), hr=(-70, 40, 120), fl=(20, 140, -90), fr=(-20, 110, -80))),
            (86, dict(back=104, up=-74, pitch=73, open=40, hl=(96, -64, 120), hr=(-96, -64, 120), fl=(24, 70, -110), fr=(-24, 60, -100), tail=20)),
            (180, dict(back=104, up=-74, pitch=73, open=40, hl=(96, -64, 120), hr=(-96, -64, 120), fl=(24, 40, -120), fr=(-24, 34, -112), tail=26, sp=12))]

    def leave(t, p, v):
        p['t1'] = (-key(t, (0, 0), (58, 20), (68, 66), (180, 66)), v['tail'], 0)
        p['t2'] = (-key(t, (0, 0), (68, 30), (180, 34)), v['tail'], 0)
        p['t3'] = (0, v['tail'], 0)
        if t >= 92:                                                               # the grub climbs out over the lip and makes off
            m = R.world(p, 'g1')
            way = [(92, tuple(m)), (102, (0, 290, 20)), (112, (10, 210, -70)), (124, (22, 80, -140)), (132, (30, 30, -190)), (148, (80, 30, -260)), (180, (160, 30, -320))]
            at = tuple(key(t, *[(c, x[i]) for c, x in way]) for i in range(3))
            turn = key(t, (92, 40), (102, 0), (112, -40), (124, -55), (132, 0), (180, 0))
            yaw = key(t, (92, 0), (128, 10), (144, 40), (180, 46))
            R.put(p, 'g1', at, (turn, yaw, 0))
            w = math.sin(t / 5.)
            p['g2'] = (8 * w, 14 * w, 0)
            p['g3'] = (-10 * w, -18 * w, 0)
        if t > 30:                                                                # on its back it lies ON the grass, not in it
            lo = R.low(p, s, ['body', 'top', 't1', 't2', 't3'])
            if lo < 0:
                x, y, z = p['hips.move']
                p['hips.move'] = (x, y - lo, z)
                for q, hk in ((1, 'hl'), (-1, 'hr')):
                    pass
        p['shadow.scale'] = (1.1, 1, 1.1) if t > 60 else (1, 1, 1)
        p['shadow.move'] = (0, 0, key(t, (0, 0), (40, 0), (70, 90), (180, 90)))
        p['body.fade'] = key(t, (0, 0), (146, 0), (177, 1), (180, 1))
    act(R, 'death', 180, keys, hold=3, late=3, extra=leave, priority=8, loop_frames=1) if False else act(R, 'death', 180, keys, hold=3, late=3, extra=leave, priority=8)
