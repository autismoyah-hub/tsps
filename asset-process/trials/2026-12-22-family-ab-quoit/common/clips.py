"""idle, walk, attack, death for the three Quoits. One set of functions; the old one plays the GROWN one's idle and walk
poses (same joints in the same places) with longer key holds, and has its own attack (the scythes) and death."""
import math
import numpy as np
from osrskit import rig as rigmod
from osrskit.rig import gait, carriage, strike, more, key, fall

S, C, TAU = math.sin, math.cos, math.tau
GROWN_SCALE, OLD_SCALE = 116, 144                      # asset.json: the client moves 4 world units a cycle, so the model's own step is bigger or smaller


def close_ring(R, F, p, weld=True):
    """The grown and old tail is grown into the shoulders: turn it about the rump (and a little at its end) until its end is
    where the shoulders have carried the join to."""
    if not weld: return p
    ring = F['ring']; at = np.array(ring[-1][0], float); base = p.get('tail1', (0, 0, 0))
    want = R.world(p, 'chest', at)
    def miss(d):
        p['tail1'] = (base[0] + d, base[1], base[2]); return np.linalg.norm(R.world(p, 'tail4', at) - want)
    lo, hi = -40., 40.
    for _ in range(30):
        a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if miss(a) < miss(b): hi = b
        else: lo = a
    miss((lo + hi) / 2); return p


def keep_up(R, s, p, scythes=False):
    """Chin, tusks and scythe points stay on the floor, not under it: the neck lifts (and the scythes level) until they do."""
    for _ in range(12):
        low = R.low(p, s, ['neck', 'head', 'jaw'])
        if low >= -2: break
        p['neck'] = tuple(np.add(p.get('neck', (0, 0, 0)), (min(5, -low * .35), 0, 0)))
    if scythes:
        for j in ('scytheL', 'scytheR'):
            for _ in range(20):
                if R.low(p, s, [j]) >= -2: break
                p[j] = tuple(np.add(p.get(j, (0, 0, 0)), (2.5, 0, 0)))
    return p


def holds(total, n):
    q = [round((i + 1) * total / n) - round(i * total / n) for i in range(n)]; return q


def legs_on(R, legs, p, shift=None):
    for leg, foot, _, bend in legs:
        o = (shift or {}).get(leg[0], (0, 0, 0))
        R.plant(p, leg, foot, (foot[0] + o[0], foot[1] + o[1], foot[2] + o[2]), bend)
    return p


# ------------------------------------------------------------------ the grown one (and, for idle and walk, the old)
def grown_idle(R, F, legs):
    def f(t):
        u = t / 96; br = S(TAU * u * 2); look = key(t, (0, 0), (20, 0), (32, 1), (52, 1), (64, -.6), (80, -.6), (96, 0))
        p = {'pelvis.move': (0, -1.6 - 1.4 * br, 0), 'chest': (1.6 * br, 0, 0), 'neck': (-2 * br, 9 * look, 0), 'head': (2.4 * S(TAU * u * 2 - 1.1), 11 * look, -4 * look),
             'jaw': (-4 - 6 * max(0, S(TAU * u * 4)), 0, 0), 'earL': (0, 0, key(t, (0, 0), (38, 0), (42, -22), (46, 0), (96, 0))), 'earR': (0, 0, key(t, (0, 0), (70, 0), (74, 22), (78, 0), (96, 0))),
             'tail1': (1.5 * S(TAU * u * 2 - .8), 2.5 * S(TAU * u), 0), 'tail2': (1.0 * S(TAU * u * 2 - 1.6), 2 * S(TAU * u - .7), 0), 'tail3': (0, 2 * S(TAU * u - 1.4), 0),
             'scytheL': (1.5 * S(TAU * u * 2 - .5), 2 * br, 0), 'scytheR': (1.5 * S(TAU * u * 2 - .5), -2 * br, 0)}
        close_ring(R, F, p)
        return legs_on(R, legs, p)
    return f


def grown_walk(R, F, legs, cycle=40):
    base = carriage(legs, 112, 'heavy', between=['loin'], neck=['neck'], head='head', low=.085, bob=.06, nod=8)

    def body(u):
        a = TAU * u
        p = more(base(u), jaw=(-5 - 2 * C(2 * a), 0, 0), tail1=(0, 3 * S(a - .6), 2.5 * S(a - .9)), tail2=(2.2 * S(2 * a - 1.6), 2 * S(a - 1.4), 0),
                 tail3=(1.8 * S(2 * a - 2.4), 1.5 * S(a - 2.1), 0), earL=(3 * S(2 * a - 2.8), 0, 0), earR=(3 * S(2 * a - 2.8), 0, 0),
                 scytheL=(2.5 * S(2 * a - 2.2), 0, 0), scytheR=(2.5 * S(2 * a - 2.2), 0, 0))
        return close_ring(R, F, p)
    return gait(R, legs, cycle, 4.0 * 128 / GROWN_SCALE, .6, 18, body, tip=18)


def grown_attack(R, F, legs, idle0):
    a = strike(R, legs, 112, 'maul', hit=36, side=-1, k=.95, loose=1.5, between=['loin'], stand=idle0, neck=['neck'], head='head')
    lag = lambda t, i, f=1.: (lambda d: (f * d[0], .3 * f * d[1], .3 * f * d[2]))(a.drag(t, link=i, period=24 + 3 * i))          # the ring is grown into the shoulders: it may swing up and down, hardly aside, or it tears off

    def f(t):
        p = a(t); T = a.length
        k = lambda *q: key(t, (0, 0), *q, (T, 0))
        wave = lambda late, big: k((a.gather + late, .35 * big), (a.top + late, -big), (a.hit + 8 + late, .8 * big), (a.hit + 18 + late, -.25 * big))          # the heavy tail comes after
        more(p, jaw=(k((a.gather, -10), (a.top - 4, -34), (a.hit, -36), (a.hit + 4, -3), (a.hit + 12, -14)), 0, 0),
             earL=(k((a.gather, -24), (a.hit, -26), (a.hit + 10, -8)), 0, 0), earR=(k((a.gather, -24), (a.hit, -26), (a.hit + 10, -8)), 0, 0),
             tail1=lag(t, 0), tail2=lag(t, 1), tail3=lag(t, 2, .8))
        return close_ring(R, F, p)
    return a, f


# ------------------------------------------------------------------ deaths
def death_of(R, s, F, legs, form):
    """Recoil, the forelegs give, the hips follow, the body rolls a little onto its brisket, the chin goes down, fade."""
    old = form == 'old'; young = form == 'young'
    T = 120 if young else 156 if not old else 186
    k = .55 if young else 1.0
    drop = 22 if young else 46 if not old else 40
    G = []
    def pose(t):
        u = t / T * 100
        rec = key(u, (0, 0), (8, 1), (16, .7), (26, 0), (100, 0))                    # thrown back
        fr = key(u, (0, 0), (14, 0), (30, 1), (100, 1))                              # front down
        hd = key(u, (0, 0), (30, 0), (48, 1.06), (54, .97), (60, 1), (100, 1))       # hips down, a small bounce
        chin = key(u, (0, 0), (44, 0), (60, 1.08), (66, .98), (72, 1), (100, 1))
        roll = key(u, (0, 0), (36, 0), (56, 1), (100, 1))
        big = 1.0 if young else 1.0 if not old else .8
        p = {'pelvis.move': (10 * k * roll, -drop * (.35 * fr + .65 * hd), 14 * k * rec),
             'pelvis': (-9 * fr * (1 - hd), 0, 31 * big * roll), 'loin': (-2 * fr * (1 - hd), 0, 8 * big * roll),
             'chest': ((14 if not old else 24) * rec - 5 * fr * (1 - hd), 3 * roll, 9 * big * roll),
             'neck': (24 * rec - 12 * chin, 10 * chin, 4 * roll), 'head': (16 * rec - (3 if not young else 0) * chin, 10 * chin, 14 * chin),
             'jaw': (-34 * rec - 16 * chin * (1 - key(u, (0, 0), (74, 0), (86, 1), (100, 1))) - 6 * chin, 0, 0),
             'earL': (-24 * fr, 0, 26 * chin), 'earR': (-24 * fr, 0, -26 * chin)}
        if young:
            flop = key(u, (0, 0), (10, -.35), (34, 0), (62, 1.08), (70, .96), (78, 1), (100, 1))
            p['tail1'] = (-34 * flop, 14 * flop, 20 * flop); p['tail2'] = (-16 * flop, 10 * flop, 12 * flop); p['tail3'] = (12 * flop, 8 * flop, 0); p['tail4'] = (24 * flop, 0, 0); p['tail5'] = (14 * flop, 0, 0)
        else:
            sag = key(u, (0, 0), (40, 0), (68, 1.1), (76, .95), (84, 1), (100, 1))
            p['tail1'] = (0, 4 * sag, 12 * sag); p['tail2'] = (0, 4 * sag, 8 * sag); p['tail3'] = (0, 0, 5 * sag)
            close_ring(R, F, p)
        if old:
            spread = key(u, (0, 0), (10, 1), (28, .6), (52, -.3), (62, -.1), (100, -.1))
            p['scytheL'] = (10 * rec + 5 * chin, -16 * spread, 0); p['scytheR'] = (10 * rec + 5 * chin, 16 * spread, 0)
        # the feet slide out as the body settles: forefeet forward, hind feet back and aside
        for leg, foot, _, _ in legs:
            front = leg[0][0] == 'F'; q = 1 if foot[0] > 0 else -1
            e = fr if front else hd
            rest = np.array(R.J[leg[2]]['pivot'], float)
            # the leg under the fall folds in, the upper one stretches out past the body
            at = rest + np.array((q * (10 if front else 14) * k * e + 16 * k * roll, (10 * k * roll if q < 0 else 0), (-34 if front else 14) * k * e))
            R.reach(p, leg, tuple(at), (0, 0, 1)); R.put(p, leg[2], tuple(at), ((-25 if front else 30) * e, 0, 16 * roll)); p[leg[2] + '.move'] = (0, 0, 0)
        fade = key(u, (0, 0), (72, 0), (100, 1))
        if fade > 0: p['body.fade'] = round(float(fade), 3)
        return p
    times = list(range(0, T, 4)) + [T]
    keys = {}
    for t in times:
        p = pose(t)
        # nothing under the floor: lift the whole beast or the head where they sink
        for _ in range(5):
            low = R.low(p, s, ['pelvis', 'loin', 'chest'])
            if low < -2: p['pelvis.move'] = tuple(np.add(p.get('pelvis.move', (0, 0, 0)), (0, -low * .8, 0)))
            low2 = R.low(p, s, ['neck', 'head', 'jaw'])
            if low2 < -1: p['neck'] = tuple(np.add(p.get('neck', (0, 0, 0)), (min(6, -low2 * .4), 0, 0)))
            if low >= -2 and low2 >= -1: break
        keys[t] = p
    for p in keys.values(): p.setdefault('body.fade', 0)
    return T, keys


# ------------------------------------------------------------------ the old one's own blow: the scythes open wide, then shut
def old_attack(R, F, legs, idle0):
    # all four leave the floor: it gathers low, springs, and lands on its points as they shut
    keep = rigmod.STRIKES['leap']
    rigmod.STRIKES['leap'] = dict(keep, fwd=(-.26, -.18, .66, .60), up=(-.15, .10, -.05, -.07), hips=(-4, 14, -5, -4), spine=(4, 10, -7, -5))
    try: a = strike(R, legs, 112, 'leap', length=84, hit=.54, between=['loin'], stand=idle0, k=1.0)
    finally: rigmod.STRIKES['leap'] = keep

    def f(t):
        p = a(t)
        # open: tips out and up at the top of the wind-up; shut: in front of the face, at the hit
        out = key(t, (0, 0), (a.gather, .6), (a.top, 1), (a.top + 2, 1), (a.hit, -1), (a.held, -.85), (a.length, 0))
        lift = key(t, (0, 0), (a.gather, .5), (a.top, 1), (a.hit, -.8), (a.held, -.65), (a.length, 0))
        more(p, scytheL=(26 * lift, -44 * out if out > 0 else -28 * out, 0), scytheR=(26 * lift, 44 * out if out > 0 else 28 * out, 0),
             neck=(key(t, (0, 0), (a.gather, 8), (a.top, 18), (a.hit, -6), (a.held, -4), (a.length, 0)), 0, 0),
             head=(key(t, (0, 0), (a.gather, 6), (a.top, 14), (a.hit, -4), (a.hit + 4, 0), (a.length, 0)), 0, 0),
             jaw=(key(t, (0, 0), (a.gather, -18), (a.top, -38), (a.hit, -30), (a.hit + 3, -2), (a.held, -12), (a.length, 0)), 0, 0),
             tail2=(key(t, (0, 0), (a.top, -5), (a.hit, 3), (a.hit + 5, 10), (a.held, 3), (a.length, 0)), 0, 0))
        return close_ring(R, F, p)
    return a, f


# ------------------------------------------------------------------ the young
def young(R, s, F, legs):
    def idle(t):
        u = t / 72; br = S(TAU * u * 3)
        look = key(t, (0, 0), (12, 0), (20, 1), (34, 1), (42, -1), (58, -1), (68, 0), (72, 0))
        p = {'pelvis.move': (0, -.8 - .7 * br, 0), 'neck': (-2 * br, 12 * look, 0), 'head': (3 * S(TAU * u * 3 - 1), 14 * look, -9 * look), 'jaw': (-5 - 6 * max(0, br), 0, 0),
             'earL': (0, 0, key(t, (0, 0), (26, 0), (30, -30), (34, 0), (72, 0))), 'earR': (0, 0, key(t, (0, 0), (50, 0), (54, 30), (58, 0), (72, 0))),
             'tail1': (2 * S(TAU * u * 3 - .8), 13 * S(TAU * u * 2), 0), 'tail2': (3 * S(TAU * u * 3 - 1.5), 8 * S(TAU * u * 2 - .8), 0), 'tail3': (0, 8 * S(TAU * u * 2 - 1.6), 0),
             'tail4': (4 * S(TAU * u * 3 - 2.4), 8 * S(TAU * u * 2 - 2.4), 0)}
        return legs_on(R, legs, p)

    R.sampled('idle', idle, 72, 4)
    base = carriage(legs, 58, 'light', between=['loin'], neck=['neck'], head='head', low=.14, bob=.12, side=.07, hips=11, shoulders=16, nod=14, roll=4)

    def body(u):
        a = TAU * u
        return more(base(u), {'pelvis.move': (0, 1.5 * S(2 * a - .4), 0)}, jaw=(-1, 0, 0), tail1=(10 * S(2 * a - 1.0), 15 * S(a - .6), 0), tail2=(10 * S(2 * a - 1.8), 11 * S(a - 1.4), 0),
                    tail3=(8 * S(2 * a - 2.6), 6 * S(a - 2.2), 0), tail4=(9 * S(2 * a - 3.4), 0, 0), earL=(9 * S(2 * a - 2.4), 0, 0), earR=(9 * S(2 * a - 2.4), 0, 0))
    g = gait(R, legs, 22, 4.0 * 128 / 104, .5, 16, body, tip=30); R.sampled('walk', g, 22, 2)
    print('young walk reach', round(g.reach, 2))
    a = strike(R, legs, 58, 'leap', length=48, hit=.46, between=['loin'], stand=idle(0), k=1.2)

    def attack(t):
        p = a(t)
        whip = key(t, (0, 0), (a.gather, -.4), (a.top, -.6), (a.hit, .85), (a.hit + 3, 1.15), (a.held, 1.0), (a.length, 0))
        more(p, tail1=(-40 * whip, 0, 0), tail2=(-22 * whip, 0, 0), tail3=(10 * whip, 0, 0), tail4=(22 * whip, 0, 0), tail5=(14 * whip, 0, 0),
             neck=(key(t, (0, 0), (a.gather, 10), (a.top, 14), (a.hit, -14), (a.held, -8), (a.length, 0)), 0, 0),
             head=(key(t, (0, 0), (a.gather, -8), (a.top, 8), (a.hit, -10), (a.length, 0)), 0, 0),
             jaw=(key(t, (0, 0), (a.gather, -8), (a.top, -34), (a.hit, -30), (a.hit + 3, -2), (a.length, 0)), 0, 0),
             earL=(key(t, (0, 0), (a.top, -30), (a.held, -30), (a.length, 0)), 0, 0), earR=(key(t, (0, 0), (a.top, -30), (a.held, -30), (a.length, 0)), 0, 0))
        return p
    R.clip('attack', a.length, {t: keep_up(R, s, attack(t)) for t in a.times}, hold=a.hold, ease='hold', priority=6)
    print('young strike reach', round(a.reach, 2), a.worst, 'hit', a.hit)


def make(form, R, s, legs):
    import quoit
    F = quoit.FORMS[form]
    if form == 'young':
        young(R, s, F, legs); idle0 = R.clips['idle']['keys'][0]
    else:
        # the old one's idle and walk are computed on the GROWN rig: the same frames, held longer
        GR, glegs = (R, legs) if form == 'grown' else quoit.skeleton('grown')
        GF = quoit.GROWN
        fi = grown_idle(GR, GF, glegs); fw = grown_walk(GR, GF, glegs)
        ti, tw = (96, 40) if form == 'grown' else (120, round(40 * OLD_SCALE / GROWN_SCALE))
        ik = [fi(t) for t in range(0, 96, 4)]; wk = [fw(t) for t in range(0, 40, 4)]
        for name, poses, total in (('idle', ik, ti), ('walk', wk, tw)):
            h = holds(total, len(poses)); at = [sum(h[:i]) for i in range(len(h))]
            R.clip(name, total, dict(zip(at, poses)), loop=True, hold=h, ease='hold')
        print(form, 'walk reach', round(fw.reach, 2))
        idle0 = ik[0]
        a, f = (grown_attack if form == 'grown' else old_attack)(R, F, legs, idle0)
        R.clip('attack', a.length, {t: keep_up(R, s, f(t), form == 'old') for t in a.times}, hold=a.hold, ease='hold', priority=6)
        print(form, 'strike reach', round(a.reach, 2), a.worst, 'hit', a.hit)
    if form == 'old':                                                           # the ring is as tall as he is: once he staggers it carries him over
        d = fall(R, s, legs, [], 112, 'side', side=1, length=150, pace=1.35, between=['loin'], neck=['neck'], head='head', stand=idle0, also=['jaw', 'tail1', 'tail2', 'tail3', 'tail4', 'scytheL', 'scytheR'])
        def death(t):
            k = lambda *q: key(t, (0, 0), *q); open_ = k((d.up, 1), (d.down, .3), (d.rest, 0)); p = more(d(t), {'jaw': (k((d.up * .6, -34), (d.up + 5, -30), (d.down, -8), (d.rest, -4)), 0, 0), 'scytheL': (0, -14 * open_, 0), 'scytheR': (0, 14 * open_, 0), 'earL': (-20 * k((d.up, 1), (d.down, .4)), 0, 0), 'earR': (-20 * k((d.up, 1), (d.down, .4)), 0, 0)})
            p['body.fade'] = k((d.length - 36, 0), (d.length - 6, 1)); return close_ring(R, F, p)
        R.clip('death', d.length, {t: death(t) for t in d.times}, hold=d.hold, ease='hold', priority=10, precedence=0, loop_frames=1); print('death', d.up, d.down, d.rest, d.found); return
    T, keys = death_of(R, s, F, legs, form)
    R.clip('death', T, keys, hold=4, ease='linear', priority=10, precedence=0, loop_frames=1)
