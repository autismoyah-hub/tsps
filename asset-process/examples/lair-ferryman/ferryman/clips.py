"""idle, walk (goes on its wings, one after the other), slap (a wing thrown out and brought down), sting (bows and the tail comes over),
warn + slam (stands up to its full height, wings wide, face bare; falls flat on you), block (being hit), death (falls the same way, and stays)."""
import json, math
import numpy as np
from osrskit.rig import key, more, ease

S, C, TAU = math.sin, math.cos, math.tau
unit = lambda v: tuple(np.array(v, float) / np.linalg.norm(v))


def make(R, s, k):
    ARM = {n: ('arm' + n, 'fore' + n, 'hand' + n) for n in 'LR'}; Q = {'L': 1, 'R': -1}
    REST = {n: np.array(R.J['hand' + n]['pivot'], float) for n in 'LR'}
    POLE = {n: (Q[n] * .85, .15, .50) for n in 'LR'}
    TAIL = [f'tail{i}' for i in range(1, 6)]; reach = {}; NOW = ['', 0]

    def arms(p, at={}, poles={}, tips={}, share=.5):
        for n in 'LR':
            to = np.array(at.get(n, REST[n]), float); r = R.reach(p, ARM[n], tuple(to), unit(poles.get(n, POLE[n])))
            tip = tips.get(n, (0, 0, 0)); R.put(p, 'hand' + n, None if r > 1 else tuple(to), tip if isinstance(tip, tuple) else (tip, 0, 0)); p['hand' + n + '.move'] = (0, 0, 0)
            if r > reach.get(NOW[0], (0,))[0]: reach[NOW[0]] = (round(float(r), 2), n, NOW[1])
            R.share(p, 'arm' + n, 'web' + n, share)
        return p

    def feet(p, at={}):
        """the small feet stay on the floor, turned level, whatever the hips do. at: {side: (up, back)} away from rest"""
        for n in 'LR':
            A = np.array(R.J['leg' + n]['pivot'], float); B = np.array(R.J['foot' + n]['pivot'], float); u, b = at.get(n, (0, 0)); W = R.world(p, 'leg' + n); to = B + (0, u, b)
            v0, v = B - A, to - W; a0, a = math.atan2(v0[2], -v0[1]), math.atan2(v[2], -v[1]); t = math.degrees(a - a0); R.put(p, 'leg' + n, tuple(W), (-t, 0, 0)); p['leg' + n + '.move'] = (0, 0, 0)
            R.put(p, 'foot' + n, tuple(to) if np.linalg.norm(R.world(p, 'foot' + n) - to) < 40 else None, (0, 0, 0))
        return p

    def tail(p, up=(0,) * 5, side=(0,) * 5):
        for j, a, b in zip(TAIL, up, side): p[j] = (a, b, 0)
        return p

    def hem(p, f, w=0.):
        p['hemL'] = (f, w, 0); p['hemR'] = (f, -w, 0); return p

    clip = lambda name, hold, f, **kw: (NOW.__setitem__(0, name), R.clip(name, sum(hold), {t: (NOW.__setitem__(1, t), f(t))[1] for t in [sum(hold[:i]) for i in range(len(hold))]}, hold=hold, ease='hold', **kw))

    # ------------------------------------------------ idle: it breathes through the holes that are not its eyes; looks along the floor; the hook of the tail sways like a cat's
    IL = 128

    def idle(t):
        u = t / IL; br = S(TAU * u * 2); look = key(t % IL, (0, 0.), (20, 0.), (44, 1.), (70, 1.), (92, -.6), (108, -.6), (IL, 0.))
        p = {'hips.move': (0, 1.5 * br, 0), 'chest.move': (0, 3.5 * br, -1.5 * br), 'chest': (1.8 * br, 2.5 * look, 0), 'loin': (.8 * br, 1.5 * look, 0),
             'hood': (2.4 * S(TAU * u * 2 - .8) - 2, 8 * look, -5 * look), 'jaw': (5 * max(0, br), 0, 0), 'jaw.move': (0, -2 - 6 * max(0., S(TAU * u * 2 - .6)), 0)}
        tail(p, up=[2 * S(TAU * u - .5 * i) for i in range(5)], side=[(1.8 + 1.3 * i) * S(TAU * u - .75 * i) for i in range(5)]); hem(p, 5 * S(TAU * u * 2 - 1.2))
        return feet(arms(p))

    NOW[0] = 'idle'; R.sampled('idle', idle, IL, 4)
    I0 = idle(0)

    def out_of(p, t, L, back=True, d=12):
        """an action starts from the idle's first pose and goes back to it: that pose, let go of over the first d cycles and taken up again over the last"""
        i = key(t, (0, 1.), (d, 0.), (L - d, 0.), (L, 1. if back else 0.))
        for j, x in I0.items():
            if j[:3] in ('tai', 'hem', 'che', 'loi') or j[:4] in ('hood', 'jaw', 'jaw.'): p[j] = tuple(np.array(p.get(j, (0, 0, 0)), float) + np.array(x, float) * i)
        return p

    def clear(p):
        """the hem of the cloak is turned, no more than it must be, until it is out of the floor"""
        for n in 'LR':
            x, y = p.get('hem' + n, (0, 0, 0)), p.get('web' + n, (0, 0, 0)); best = None
            for b in (0, 8, -8, 16, -16, 24, -24):
                for a in (0, 8, -8, 16, -16, 24, -24, 34, -34, 44, -44):
                    q = dict(p); q['hem' + n] = (x[0] + a, x[1], x[2]); q['web' + n] = (y[0] + b, y[1], y[2]); lo = min(0, R.low(q, s, ['hem' + n, 'web' + n]) + 3); v = -4 * lo + .3 * abs(a) + .8 * abs(b)
                    if best is None or v < best[0]: best = v, q['hem' + n], q['web' + n]
                if best[0] == 0: break
            p['hem' + n], p['web' + n] = best[1:]
        return p

    # ------------------------------------------------ walk: hand over hand on its wings, the body swinging between them, the feet pattering twice a stride under the skirt
    CY, DUTY = 72, .60; HALF = 4.0 * CY * DUTY / 2

    def walk(t):
        NOW[1] = t; u = t / CY; a = TAU * u
        p = {'hips.move': (-7 * S(a - .3), -14 + 5 * C(2 * a - .6), 4 * S(2 * a)), 'hips': (2 * C(2 * a), 6 * C(a), 3 * S(a - .3)), 'loin': (1.5 * C(2 * a - .4), 3 * C(a), 1.5 * S(a)),
             'chest': (-3 + 2 * C(2 * a - .9), -13 * C(a), 5 * S(a - .2)), 'hood': (-4 + 3 * C(2 * a - 1.7), 8 * C(a - .3), -5 * S(a - .5)), 'jaw.move': (0, -3 - 3 * S(2 * a), 0)}
        tail(p, up=[2.5 * C(2 * a - .6 * i) for i in range(5)], side=[-(6 + 2.5 * i) * C(a - .7 * i - .3) for i in range(5)])
        at, tips, poles = {}, {}, {}
        for n, ph in (('L', 0.), ('R', .5)):
            q, w = Q[n], (u + ph) % 1; foot = REST[n] * (1, 0, 1)
            if w < DUTY: z, y, x, tp, f = -HALF + 2 * HALF * w / DUTY, 0., 0., 0., 0.
            else:
                f = (w - DUTY) / (1 - DUTY); e = f * f * (3 - 2 * f); z, y, x = HALF - 2 * HALF * e, 52 * S(math.pi * f) ** .8, q * 26 * S(math.pi * f); tp = -34 * S(math.pi * min(1, f * 1.6)) if f < .62 else 16 * S(math.pi * (f - .62) / .38)
            at[n] = REST[n] + (x, y, z - 8); tips[n] = tp; o = S(math.pi * f); poles[n] = np.array(POLE[n]) + np.array((q * .2, .1, -.3)) * o; p['hem' + n] = (-14 * o + 6 * S(a + ph * TAU), 0, 0)
        arms(p, at, poles, tips); leg = {}
        for n, ph in (('L', .25), ('R', .75)):
            w = (2 * u + ph) % 1; h = 4.0 * CY / 2 * .6 / 2
            leg[n] = (0, -h + 2 * h * w / .6) if w < .6 else (16 * S(math.pi * (w - .6) / .4), h - 2 * h * ease((w - .6) / .4))
        return feet(p, leg)

    NOW[0] = 'walk'; R.sampled('walk', walk, CY, 4)

    # ------------------------------------------------ slap: leans over on one wing, the other is flung out and up like a cloak, then slammed across the front
    hold = [4, 4, 4, 4, 4, 4, 4, 3, 2, 2, 4, 4, 4, 4, 5, 5, 5, 4]; AL = sum(hold); G, TOP, HIT = 12, 28, 35; v = lambda t, *q: key(t, (0, 0.), *q, (AL, 0.))

    def slap(t):
        p = {'hips.move': (v(t, (G, 10), (TOP, 26), (31, 24), (HIT, -22), (46, -20)), v(t, (G, -10), (TOP, 6), (31, 6), (HIT, -14), (46, -12)), v(t, (G, 14), (TOP, 20), (31, 14), (HIT, -46), (46, -40))),
             'hips': (v(t, (G, -2), (TOP, 6), (HIT, -8), (46, -7)), v(t, (G, -6), (TOP, -12), (31, -10), (HIT, 14), (46, 12)), v(t, (TOP, 6), (31, 5), (HIT, -4), (46, -3))),
             'loin': (v(t, (TOP, 4), (HIT, -6), (46, -5)), v(t, (G, -4), (TOP, -8), (HIT, 8), (46, 7)), 0), 'chest': (v(t, (G, -4), (TOP, 6), (31, 6), (HIT, -14), (46, -12)), v(t, (G, -8), (TOP, -20), (31, -18), (HIT, 20), (46, 17)), v(t, (TOP, 14), (31, 12), (HIT, -8), (46, -6))),
             'hood': (v(t, (G, -4), (TOP, 6), (HIT, -4), (39, -10), (48, -4)), v(t, (G, 8), (TOP, 20), (31, 20), (HIT, -8), (46, -8)), v(t, (TOP, -8), (HIT, 6), (46, 4))),
             'jaw.move': (0, v(t, (G, -4), (TOP, -24), (HIT, -26), (42, -4)), 0)}
        w = v(t, (G, 1), (TOP, -1.6), (HIT, .3), (40, 1.6), (50, -.6)); tail(p, up=[-3 * abs(w)] * 5, side=[(4 + 2 * i) * w for i in range(5)])
        up = np.array((-318, 372, -20.)); mid = np.array((-300, 250, -250.)); down = np.array((-60, REST['R'][1], -330.)); r0 = REST['R']; lift = r0 + (-46, 110, 40)
        at = {'R': np.array(key(t, (0, tuple(r0)), (6, tuple(r0)), (16, tuple(lift)), (TOP, tuple(up)), (31, tuple(up + (6, 16, 10))), (HIT - 2, tuple(mid)), (HIT, tuple(down)), (47, tuple(down)), (54, tuple((down + r0) / 2 + (-20, 40, 0))), (AL - 4, tuple(r0)), (AL, tuple(r0))))}
        a = key(t, (0, 0), (10, 0), (TOP, 1), (31, 1), (HIT, .2), (47, .2), (AL - 4, 0)); poles = {'R': np.array(POLE['R']) * (1 - a) + np.array((-.2, .9, .35)) * a}
        p['hemR'] = (v(t, (G, -10), (TOP, -30), (31, 10), (HIT, 34), (42, -10), (52, 6)), 0, 0); p['hemL'] = (v(t, (TOP, -8), (HIT, 34), (46, 28)), 0, 0)
        return clear(feet(arms(out_of(p, t, AL), at, poles, {'R': (key(t, (0, 0), (8, 0), (15, -20), (TOP, 50), (31, 60), (HIT, 0), (AL, 0)), key(t, (0, 0), (TOP, 20), (HIT, 40), (47, 40), (AL - 4, 0)), 0)})))

    clip('slap', hold, slap, priority=6)

    # ------------------------------------------------ sting: bows low, so that you see its back and its real eyes; the tail comes over it and stabs
    hold2 = [4, 4, 4, 4, 4, 4, 4, 4, 2, 2, 4, 4, 4, 5, 5, 5, 5]; BL = sum(hold2); T2, H2 = 32, 36; v2 = lambda t, *q: key(t, (0, 0.), *q, (BL, 0.))

    def sting(t):
        b = v2(t, (10, .35), (22, 1), (T2, 1.0), (H2, 1.12), (48, 1.08)); p = {'hips.move': (0, v2(t, (10, -6), (22, 10), (T2, 12), (H2, 2), (48, 2)), v2(t, (10, 16), (22, 6), (T2, 10), (H2, -34), (48, -30))),
             'hips': (-16 * b, 0, 0), 'loin': (-10 * b, 0, 0), 'chest': (-14 * b, 0, 0), 'hood': (12 * b, 0, 0), 'jaw.move': (0, -10 * b, 0)}
        # the tail: coiled back, raised over the body like a question mark, then thrown forward over the hood
        COIL, HIGH, STAB = (10, 6, 6, 4, 0), (-59, 32, 19, -1, 21), (-80, 17, 4, 14, 43); O = (0,) * 5; q = key(t, (0, 0), (H2, 0), (39, 5), (43, -3), (47, 0), (BL, 0))
        up = key(t, (0, O), (8, COIL), (24, HIGH), (T2, tuple(np.array(HIGH) + (5, 3, 3, 2, -6))), (H2, STAB), (48, STAB), (58, tuple(np.array(HIGH) * .6)), (BL, O))
        tail(p, up=[x + q * i for i, x in enumerate(up)], side=[0] * 5); hem(p, v2(t, (22, -10), (H2, 16), (48, 6)))
        at = {n: REST[n] + (Q[n] * v2(t, (22, 20), (48, 20)), 0, v2(t, (22, -20), (T2, -20), (H2, -20), (48, -20))) for n in 'LR'}
        for n in 'LR': at[n][1] += 24 * S(math.pi * max(0, min(1, (t - (8 if n == 'L' else 12)) / 10))) + 20 * S(math.pi * max(0, min(1, (t - (54 if n == 'L' else 57)) / 9)))
        return clear(feet(arms(out_of(p, t, BL), at)))

    clip('sting', hold2, sting, priority=6)

    # ------------------------------------------------ the special. warn: 120 cycles, four ticks. It gathers, stands up, throws both wings wide and shows its face; hangs there; in the last 8 cycles it falls.
    # the pose that lies flat on its face, found by search (diag.py) and kept as numbers: hips loin chest hood | up back | hand x back | web | hem
    FX = json.load(open('flat.json')); FX[4] += 9

    WIDE = {n: np.array((Q[n] * 372, 330, -30.)) for n in 'LR'}; FLAT = {n: np.array((Q[n] * FX[6], 44, FX[7] - 120)) for n in 'LR'}

    AHEAD = 120                                          # how far it throws itself forward

    def lie(p, f, w=1.):
        """the wing sheet of the fallen body, mixed in after the arms are solved"""
        for n in 'LR':
            for j, a in (('web', FX[8:11]), ('hem', FX[11:14])):
                a = np.array(a) * (1, Q[n], Q[n]); p[j + n] = tuple(np.array(p.get(j + n, (0, 0, 0)), float) * (1 - f) + a * f)
        return p

    def body(w, f, tr=0.):
        """w: how far it has stood up (0..1); f: how far it has fallen (0..1)"""
        p = {'hips.move': (0, 34 * w * (1 - f) + FX[4] * f, 14 * w * (1 - f) + (FX[5] - AHEAD) * f), 'hips': (18 * w * (1 - f) + FX[0] * f, 0, 0), 'loin': (8 * w * (1 - f) + FX[1] * f, 0, 0), 'chest': (8 * w * (1 - f) + FX[2] * f, 0, tr),
             'hood': (14 * w * (1 - f) + FX[3] * f, 0, -tr), 'jaw.move': (0, -46 * w * (1 - .6 * f), 4 * w), 'jaw': (8 * w, 0, 0)}
        return tail(p, up=[a * w * (1 - f) + b * f for a, b in zip((-6, 10, 14, 10, 6), (30, 6, -10, -12, -10))])

    hw = [5, 5, 5, 5, 4, 4, 4, 4, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 5, 5, 4, 3, 3, 2, 2]; WL = sum(hw); assert WL == 120, WL

    def warn(t):
        g = key(t, (0, 0), (18, 1), (30, 0)); w = key(t, (0, 0), (16, -.12), (38, 1), (106, 1.06), (112, 1.12), (118, 1)); f = key(t, (0, 0), (112, 0), (120, 1), f=lambda e: e * e); tr = 1.6 * S(t * .9) * key(t, (38, 0), (60, 1), (108, 1.6), (112, 0))
        p = body(w, f, tr); more(p, {'hips.move': (0, -16 * g, 10 * g)}, chest=(-8 * g, 0, 0), hood=(-8 * g, 0, 0)); fl = S(t / 24 * TAU) * key(t, (36, 0), (48, 1), (106, 1), (112, 0))
        hem(p, 9 * fl - 26 * key(t, (18, 0), (34, 1), (44, .2), (112, .2), (118, -1))); o = key(t, (0, 0), (20, 0), (38, 1), (112, 1)); at, poles, tips = {}, {}, {}
        for n in 'LR':
            wide = WIDE[n] + (0, 10 * S(t / 24 * TAU - .6) * o, 0); hang = REST[n] * (1 - o) + wide * o + (0, 60 * S(math.pi * o) * (o < 1), 0); at[n] = hang * (1 - f) + FLAT[n] * f
            poles[n] = np.array(POLE[n]) * (1 - o) + np.array((Q[n] * .1, .95 - .65 * f, .25 - 1.2 * f)) * o; tips[n] = (50 * o * (1 - f), -Q[n] * 35 * o, 0)
        return feet(arms(out_of(p, t, WL, back=False), at, poles, tips)) if f <= 0 else feet(lie(arms(p, at, poles, tips), f))

    clip('warn', hw, warn, priority=6)
    hs = [2, 3, 3, 4, 6, 6, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 4]; SL = sum(hs)

    def slam(t):
        """starts on the tick it lands: a bounce, it lies there a moment, a great spotted lid with two eyes; then it heaves itself up"""
        b = key(t, (0, 0), (3, 1), (8, 0), (11, .3), (14, 0)); f = key(t, (0, 1), (30, 1), (54, .25), (70, 0)); w = key(t, (0, 1), (28, 1), (56, .1), (70, 0)); p = body(w, f); more(p, {'hips.move': (0, 12 * b, 0)}, tail1=(-14 * b, 0, 0), tail3=(-14 * b, 0, 0), chest=(4 * b, 0, 0), hood=(5 * key(t, (16, 0), (22, 1), (34, 1), (50, 0)), 0, 0))
        k5 = key(t, (0, 0), (5, 1), (9, 1), (20, 0)); tail(p, up=[p[j][0] + a * k5 for j, a in zip(TAIL, (-40, -10, 4, 8, 20))], side=[0] * 5)
        hem(p, 26 * (1 - key(t, (0, 0), (10, 1))) - 14 * b); at, poles, tips = {}, {}, {}
        for n, d in (('L', 0), ('R', 5)):
            o = key(t, (0, 0), (34 + d, 0), (48 + d, 1)); at[n] = FLAT[n] * (1 - o) + REST[n] * o + (0, 26 * S(math.pi * o) + 16 * b, 0); e = key(t, (0, 1), (30, 1), (48 + d, 0)); poles[n] = np.array(POLE[n]) * (1 - e) + np.array((Q[n] * .1, .3, -.95)) * e; tips[n] = (0, -Q[n] * 35 * (1 - o), 0)
        if t > 40: out_of(p, t, SL)
        return feet(lie(arms(p, at, poles, tips), f))

    clip('slam', hs, slam, priority=6)

    # ------------------------------------------------ being hit
    hb = [2, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 4]; HL = sum(hb)

    def hit(t):
        w = key(t, (0, 0), (2, .7), (5, 1), (12, .85), (22, .42), (34, .12), (HL, 0)); p = {'hips.move': (12 * w, -14 * w, 30 * w), 'hips': (6 * w, 6 * w, 0), 'loin': (3 * w, 4 * w, 0), 'chest': (6 * w, 10 * w, 7 * w), 'hood': (15 * w, 16 * w, 12 * w), 'jaw.move': (0, -26 * w, 0)}
        l = key(t, (0, 0), (5, 1), (13, -.8), (21, .45), (29, -.2), (HL, 0)); tail(p, up=[-5 * abs(l)] * 5, side=[-(5 + 3 * i) * l for i in range(5)]); hem(p, -22 * l); st = key(t, (0, 0), (2, 0), (11, 1), (28, 1), (40, 0), (HL, 0)); hop = key(t, (0, 0), (2, 0), (6, 1), (11, 0), (28, 0), (34, 1), (40, 0), (HL, 0))
        return feet(arms(out_of(p, t, HL, d=8), {'L': REST['L'] + (14 * st, 34 * hop, 62 * st)}))

    clip('block', hb, hit, priority=7)

    # ------------------------------------------------ death: struck, it stands up once more as if to fall on you; the wings give way one after the other; it comes down in a heap on its face, and this time it stays. The tail falls last.
    hd = [3, 4, 5, 5, 5, 5, 5, 6, 6, 4, 3, 3, 3, 2, 3, 4, 4, 5, 5, 5, 5, 6, 6, 6, 6, 6, 6, 6, 6, 6]; DL = sum(hd)

    DROP = [36, 44, 44, 38, 66]
    for _ in range(80):                                  # let the root of the tail down until something of it touches the floor
        if R.low(tail(body(0, 1), up=DROP, side=(6, 12, 16, 18, 8)), s, TAIL) <= 3: break
        DROP[0] += 1.5
    print('tail lies at', DROP[0])

    def death(t):
        w = key(t, (0, 0), (7, .25), (30, .72), (44, .66), (60, .3), (150, .12)); f = key(t, (0, 0), (46, 0), (54, .35), (62, 1), f=lambda e: e * e if e < 1 else 1); tw = key(t, (0, 0), (20, .4), (44, 1), (62, .7), (90, .8)); b = key(t, (62, 0), (65, 1), (70, 0), (73, .3), (76, 0)); si = key(t, (76, 0), (120, 1)); r = key(t, (0, 0), (7, 1), (20, 0))
        p = body(w, f); more(p, {'hips.move': (-20 * tw * (1 - f), 10 * b - 4 * si, 20 * r)}, hips=(0 * si, -8 * tw, -9 * tw * (1 - .5 * f)), chest=(6 * r - 0 * si, -8 * tw, -8 * tw * (1 - .6 * f)), hood=(14 * r + 6 * (1 - si) * f, -10 * tw, 10 * tw * (1 - f)))
        ta = key(t, (0, 0), (30, -.4), (60, -.5), (74, .1), (94, 1), f=lambda e: e * e); tail(p, up=[x * ta * f + y * w * (1 - f) for x, y in zip(DROP, (-6, 10, 14, 10, 6))], side=[x * key(t, (0, 0), (30, .3), (70, .4), (96, 1)) for x in (6, 12, 16, 18, 8)])
        hem(p, 14 * b - 18 * (1 - f) * w + 6 * si); at, poles, tips = {}, {}, {}; rl, rr = REST['L'], REST['R']
        wl = np.array(key(t, (0, tuple(rl)), (8, tuple(rl)), (24, (300, 190, -170)), (44, (286, 120, -210)), (60, tuple(FLAT['L'])), (120, tuple(FLAT['L'] + (6, 0, 8))))); wr = np.array(key(t, (0, tuple(rr)), (40, tuple(rr)), (46, (-262, 30, -120)), (60, tuple(FLAT['R'] + (24, 0, 60))), (120, tuple(FLAT['R'] + (20, 0, 70)))))
        at = {'L': wl + (0, 12 * b, 0), 'R': wr}; e = key(t, (0, 0), (46, 0), (60, 1)); poles = {n: np.array(POLE[n]) * (1 - e) + np.array((Q[n] * .1, .3, -.95)) * e for n in 'LR'}; tips = {'L': (key(t, (0, 0), (8, 0), (24, 30), (44, 30), (60, 0)), -30 * e, 0), 'R': (0, 25 * e, 0)}
        if t < 20: out_of(p, t, DL, back=False)
        return feet(lie(arms(p, at, poles, tips), f))

    clip('death', hd, death, priority=10, loop_frames=1)
    clip('dead', [600], lambda t: death(DL - 1), priority=10, loop_frames=1)      # for the film of the lair: it stays down
    print('reach', reach)
    for n, f, ts in (('warn', warn, (38, 118)), ('slam', slam, (0, 20)), ('death', death, (62, 140)), ('sting', sting, (22, 36)), ('slap', slap, (28, 35))):
        for t in ts: p = f(t); print(n, t, 'low trunk', round(R.low(p, s, ['hips', 'loin', 'chest', 'hood', 'webL', 'webR', 'hemL', 'hemR'])), 'arms', round(R.low(p, s, ['armL', 'armR', 'foreL', 'foreR'])), 'hands', round(R.low(p, s, ['handL', 'handR'])), 'tail', round(R.low(p, s, TAIL)), 'feet', round(R.low(p, s, ['footL', 'footR'])))
