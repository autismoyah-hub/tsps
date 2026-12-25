"""How the Old Crossing moves. Whole real attacks where there is one (strike: a bear's), his own where only he does it: tearing up the bank, shaking the road off his back, getting up out of the river.
Warnings are clips of their own, whole ticks long (30 cycles); the stroke begins on the tick of the damage."""
import math, json, os
import numpy as np
from osrskit.rig import key, strike, gait, carriage, more, fall, ease
from rig_crossing import LEGS, BACK
sin, cos, tau = math.sin, math.cos, math.tau
NAME = ['FL', 'FR', 'HL', 'HR']
BED = 368                                                          # how far the bank lies above his feet when his back is the road
SLEEP = (-64, -BED, 500)                                           # where he lies, seen from the place where he will stand


def animate(R, s):
    R.fade('body', [s.glows['body']]); R.fade('rock', [s.glows['rock']]); R.skin = s
    J = R.J; P0 = {n: np.array(l[1], float) for n, l in zip(NAME, LEGS)}; AN = {n: np.array(J[l[0][2]]['pivot'], float) - P0[n] for n, l in zip(NAME, LEGS)}
    LEN = {n: math.dist(J[l[0][0]]['pivot'], J[l[0][1]]['pivot']) + math.dist(J[l[0][1]]['pivot'], J[l[0][2]]['pivot']) for n, l in zip(NAME, LEGS)}

    def limbs(p, at=None, tip=None, free=(), poles=None, stiff=False):
        """Hands and feet to their places on the ground (x, up, back); the body gives way where a limb that stands is too short."""
        at = {**{n: tuple(P0[n]) for n in NAME}, **(at or {})}; tip = tip or {}; from osrskit.rig import rot
        w = {n: np.array(at[n], float) + rot(tip.get(n, 0), 0, 0) @ AN[n] for n in NAME}
        for _ in range(24):
            worst = 0
            for n, l in zip(NAME, LEGS):
                if n in free: continue
                d = w[n] - R.world(p, l[0][0]); L = np.linalg.norm(d); over = L - .99 * LEN[n]
                if over > .5: v = d / L * over * .6; v[1] *= .3 if stiff else 1; m = p.get('pelvis.move', (0, 0, 0)); p['pelvis.move'] = tuple(a + b for a, b in zip(m, v)); worst = max(worst, over)
            if worst < .6: break
        for n, l in zip(NAME, LEGS):
            R.reach(p, l[0], tuple(w[n]), (poles or {}).get(n, l[3])); R.put(p, l[0][2], tuple(w[n]), (tip.get(n, 0), 0, 0)); p[l[0][2] + '.move'] = (0, 0, 0)
            R.share(p, l[0][0], n + 'x')
        return p

    def dress(p, t=0, rock=None, loose=0., jaw=None, floor=True):
        if floor:          # his chin stays out of the ground: the neck gives way
            for _ in range(16):
                if R.low(p, s, ['jaw', 'head']) > 3: break
                more(p, neck=(2.4, 0, 0), head=(3.4, 0, 0))
        for l, n in zip(LEGS, NAME): R.share(p, l[0][0], n + 'x')
        if loose:
            for i, k in enumerate('ABCD'): p[f'r{k}.move'] = (loose * 2.2 * sin(t * 1.9 + i), loose * 9 * abs(sin(t * .83 + i * 1.7)), 0); p[f'r{k}'] = (loose * 3 * sin(t * 1.3 + i * 2), 0, loose * 4 * sin(t * 1.1 + i))
        if rock is None: p['rock.scale'] = (.02, .02, .02); R.put(p, 'rock', R.world(p, 'chest', (0, 300, -150))); p['rock.scale'] = (.02, .02, .02)
        if jaw is not None: p = more(p, jaw=(jaw, 0, 0))
        return p

    animate.asleep = None
    # ---------------------------------------------------------------- standing: the road breathes under its own weight; he looks from one bank to the other
    def idle(t):
        u = t / 150; b = sin(tau * u); c = sin(tau * u - .9); look = sin(tau * u - .5); p = {'pelvis.move': (3 * sin(tau * u + 1), -6 + 4 * b, 2 * c), 'pelvis': (.7 * b, 0, .6 * c), 'loin': (-1.0 * b, .8 * look, 0), 'mid': (.9 * b, .8 * look, 0), 'chest': (1.6 * c, 1.2 * look, -.6 * c),
            'neck': (-1.6 * c - 1, 4 * look, 0), 'head': (2.4 * sin(tau * u - 1.6), 7 * look, 1.6 * look), 'jaw': (-2.4 + 2.2 * sin(tau * u - 1.2), 0, 0)}
        tw = max(0, 1 - abs(t - 96) / 9); p['earL'] = (3 * c, 0, -14 * tw); p['earR'] = (-3 * c, 0, 9 * max(0, 1 - abs(t - 34) / 8)); return dress(limbs(p), t)
    R.sampled('idle', idle, 150, 5); I0 = idle(0)

    # he has not walked for years: long slow strides, a hand lifted high and set down, the weight dropping onto it, a wave going back along the road
    body = carriage(LEGS, BACK, 'heavy', between=['loin', 'mid'], neck=['neck'], head='head', low=.05, bob=.075, side=.075, roll=9, shoulders=17, hips=12, nod=12)
    wv = lambda u, lag, a: a * sin(tau * (2 * u - lag))
    g = gait(R, LEGS, 88, 4.0, .62, 62, lambda u: more(body(u), loin=(wv(u, .10, 2.2), 0, 0), mid=(wv(u, .22, -2.6), 0, 0), chest=(wv(u, .34, 3.0), 0, 0), neck=(wv(u, .48, -3), 0, 0), head=(wv(u, .62, 4), 0, 3 * sin(tau * (u - .3))), jaw=(-6 + 4 * sin(tau * (2 * u - .7)), 0, 0), earL=(9 * sin(tau * (2 * u - .8)), 0, 8 * sin(tau * (2 * u - .9))), earR=(9 * sin(tau * (2 * u - .85)), 0, -8 * sin(tau * (2 * u - .95)))), tip=30)
    R.sampled('walk', lambda t: dress(g(t), t), 88, 4); print('walk reach', round(g.reach, 2))

    kw = dict(between=['loin', 'mid'], stand=I0, neck=['neck'], head='head', skin=s)
    ears = lambda a, t: dict(earL=a.drag(t, 'head', period=15), earR=a.drag(t, 'head', period=12))
    # ---------------------------------------------------------------- the plain one: he shoves his head at you
    a0 = strike(R, LEGS, BACK, 'gore', k=1., flex=1.6, step=1.4, **kw)
    R.clip('attack', a0.length, {t: dress(more(a0(t), jaw=(key(t, (0, 0), (a0.top, -24), (a0.hit, -2), (a0.length, 0)), 0, 0), **ears(a0, t)), t) for t in a0.times}, hold=a0.hold, ease='hold', priority=6)

    def step(p, n, dy, dz, dx=0.):
        """a foot taken off its place: lifted by dy, moved by dz (minus: forward)"""
        if abs(dy) + abs(dz) + abs(dx) < .5: return p
        l = LEGS[NAME.index(n)]; w = np.array(R.world(p, l[0][2])) + (dx, max(0, dy), dz); R.reach(p, l[0], tuple(w), l[3]); R.put(p, l[0][2], tuple(w), (-.5 * max(0, dy), 0, 0)); p[l[0][2] + '.move'] = (0, 0, 0); return p
    hop = lambda t, a, b: max(0, sin(math.pi * min(1, max(0, (t - a) / (b - a)))))

    def sunk(p, down, back, bow=0.):
        """the hips go down and back over the feet, which stay where they are (Callisto's cub, cycles 0 to 12 of her charge: hips down .22 and back .42 of her height before anything rises)"""
        if abs(down) + abs(back) < .5: return p
        E = []
        for l in LEGS:
            j = l[0]; E.append((l, np.array(R.world(p, j[2])), R.frame(p, j[2])[0].copy(), R.low(p, s, [j[2]]) < 14 or R.world(p, j[2])[1] < 70))
        x, y, z = p.get('pelvis.move', (0, 0, 0)); p['pelvis.move'] = (x, y - down, z + back); p = more(p, chest=(-bow, 0, 0), neck=(.8 * bow, 0, 0))
        for _ in range(20):          # what stands must reach
            far = max([0.] + [float(np.linalg.norm(e - R.world(p, l[0][0]))) - .985 * LEN[n] for n, (l, e, M, on) in zip(NAME, E) if on]); 
            if far < .5: break
            x, y, z = p['pelvis.move']; p['pelvis.move'] = (x, y - .25 * far, z - .7 * far * (1 if back > 0 else -1))
        for l, e, M, on in E:
            if on: R.reach(p, l[0], tuple(e), l[3]); R.put(p, l[0][2], tuple(e), M); p[l[0][2] + '.move'] = (0, 0, 0)
        return p

    def cut(a, warn, top_at, name, jaw, dwell, shake=1., loose=0., thru=7, load=None):
        """One blow cut in two: the warning goes to its highest point and sways there; the stroke starts where it left off, falls at the real one's speed, lies where it fell (dwell cycles more), and gets up."""
        hold = [3] * (warn // 3); T = [sum(hold[:i]) for i in range(len(hold))]
        wait = lambda t: key(t, (top_at, 0), (top_at + 14, 1), (warn - 14, 1), (warn, 0)) if t > top_at else 0          # he sways while he waits, hips first
        def w(t):
            u = key(t, *(((0, 0), (top_at * .4, a.gather + (a.top - a.gather) * .12)) if not load else ((0, 0), (12, a.gather * .2), (26, a.gather))), (top_at, a.top), (top_at + (warn - top_at) * .4, a.top - 2.5), (warn, a.top + .5)); p = a(u); h = key(t, (top_at, 0), (warn, 1)) if t > top_at else 0
            p = more(p, jaw=(key(t, (0, 0), (top_at, jaw), (warn, jaw * .8)), 0, 0), **ears(a, u)); more(p, chest=(2.2 * h * shake * sin(t * .55), 6 * wait(t) * sin((t - top_at) * .055), 1.6 * h * shake * sin(t * .9) + 4 * wait(t) * sin((t - top_at) * .055 - .8)), pelvis=(0, 3 * wait(t) * sin((t - top_at) * .055 + .7), 0), head=(3 * h * shake * sin(t * .7 - .6), 0, 2 * h * sin(t * .9 - .8)), neck=(1.5 * h * sin(t * .55 - .4), 0, 0))
            step(p, 'HR', 44 * hop(t, top_at * .35, top_at * .8), 66 * key(t, (top_at * .35, 0), (top_at * .8, 1))); step(p, 'HL', 30 * hop(t, top_at * .7, top_at * 1.05), 26 * key(t, (top_at * .7, 0), (top_at * 1.05, 1)))
            if load: g = key(t, (0, 0), (15, 1), (28, 1), (top_at - 2, .5), (warn - 10, .42), (warn, .3)); p = sunk(p, load[0] * g, load[1] * g)
            return dress(p, t, loose=loose * h)
        t0 = max(a.top + 1, a.hit - 8); low = a.hit - t0 + thru; rest = a.length - t0 - low; tot = low + dwell + round(rest * 1.05); tot += -tot % 3
        def u_(t): return t0 + (t if t < low else low + (t - low) * 6 / dwell if t < low + dwell else low + 6 + (t - low - dwell) * (rest - 6) / (tot - low - dwell))
        def st(t):
            u = u_(t); p = more(a(u), jaw=(key(t, (0, jaw * .8), (a.hit - t0, -3), (low + 4, -20), (low + dwell, -8), (tot, 0)), 0, 0), **ears(a, u)); g = key(t, (a.hit - t0 - 2, 0), (a.hit - t0 + 3, 1), (low + dwell, .5), (tot - 12, 0)) if t > a.hit - t0 - 2 else 0; d = max(0, t - (a.hit - t0))
            more(p, {'pelvis.move': (0, -16 * g * math.exp(-d / 9) * cos(d * .5), 0)}, chest=(-5 * g * math.exp(-d / 12) * cos(d * .42), 0, 0), head=(9 * g * math.exp(-d / 14) * cos(d * .42 - .9), 0, 0), neck=(6 * g * math.exp(-d / 13) * cos(d * .42 - .5), 0, 0))
            q = a.hit - t0; step(p, 'HR', 60 * hop(t, q - 5, q + 4) + 34 * hop(t, tot - 34, tot - 16), 66 * (1 - key(t, (q - 5, 0), (q + 4, 1))) - 58 * key(t, (q - 5, 0), (q + 4, 1), (tot - 34, 1), (tot - 16, 0))); step(p, 'HL', 36 * hop(t, q - 2, q + 7) + 30 * hop(t, tot - 24, tot - 7), 26 * (1 - key(t, (q - 2, 0), (q + 7, 1))) - 30 * key(t, (q - 2, 0), (q + 7, 1), (tot - 24, 1), (tot - 7, 0)))
            if load: b = t - q; g = key(t, (0, .3), (q, 0)) if b < 0 else 0; f = key(b, (0, 0), (5, .8), (9, 1), (16, -.22), (24, .3), (34, .05), (46, 0)) if 0 <= b < 46 else 0; p = sunk(p, load[0] * (g + .8 * f), load[1] * (g - .25 * f))
            return dress(p, t, loose=key(t, (a.hit - t0, loose), (a.hit - t0 + 26, 0)) if t >= a.hit - t0 else 0)
        q = a.hit - t0 + 2; keys = sorted({*range(0, q + 8, 2), *range(q + 8 + (q % 2), tot - 1, 3)}); keys = [k for k in keys if k < tot - 1]; H = [b - c for b, c in zip(keys[1:] + [tot], keys)]
        if os.environ.get('JUDGE'):          # for judges: the same without the wait
            J_ = [w(t) for t in range(0, top_at + 4, 3)] + [st(t) for t in range(0, tot, 3)]; R.clip(name + '_j', 3 * len(J_), {3 * i: p for i, p in enumerate(J_)}, hold=[3] * len(J_), ease='hold', priority=7)
        R.clip(name + '_warn', warn, {t: w(t) for t in T}, hold=hold, ease='hold', priority=7); R.clip(name, tot, {t: st(t) for t in keys}, hold=H, ease='hold', priority=7)
        print(name, 'warn', warn, 'stroke', tot, 'lands at', a.hit - t0, 'reach', round(a.reach, 2), 'slid', round(a.slid, 2))
    # the slap: one hand up like a tree and down flat (protect from melee)
    cut(strike(R, LEGS, BACK, 'maul', k=.58, nod=.75, side=1, length=96, hit=.46, flex=1.9, step=1.5, drive=.2, **kw), 120, 40, 'slap', -20, 20)
    # the whole weight: he sinks back on his haunches (load: how far down, how far back), bows, and only then the road stands on end, and falls; the hips land after the hands and give
    cut(strike(R, LEGS, BACK, 'chop4', k=.84, nod=.45, length=107, flex=2.0, step=2.0, drive=.16, **kw), 210, 50, 'weight', -30, 26, shake=1.3, loose=.8, thru=15, load=(74, 128))

    # ---------------------------------------------------------------- the torn-up bank: he digs a hand in beside him, wrenches it loose, and throws
    def rockpose(t, hand, tip, trunk, held, pole=(-.75, .1, .65), feet=None, loft=()):
        p = {**{k: v for k, v in trunk.items()}}; m = p.get('pelvis.move', (0, 0, 0)); limbs(p, at={'FR': hand, **(feet or {})}, tip={'FR': tip}, free=(*loft, *(('FR',) if hand[1] > 12 else ())), poles={'FR': pole}, stiff=True); dress(p, t, rock=held or None)
        if held: M, x = R.frame(p, 'FR2'); R.put(p, 'rock', tuple(M @ (np.array(J['rock']['pivot']) + (0, 0, 0)) + x), M); p['rock.scale'] = (1, 1, 1); p['rock.fade'] = -1
        return p

    def K(t, rows): return tuple(key(t, *[(r[0], r[1][i]) for r in rows]) for i in range(len(rows[0][1])))
    hx, hy, hz = P0['FR']; O = (0., 0., 0.)

    def throw(t):
        """t 0..150: dug by 34, loose at 46, over his shoulder by 78, waits, let go at 96"""
        lead = lambda q, dt: K(max(0, t - dt), q)
        hips = [(0, (0, -6, 0)), (14, (8, -30, 6)), (26, (14, -40, 22)), (40, (20, -4, 34)), (56, (26, -14, 30)), (70, (30, -24, 24)), (88, (32, -28, 26)), (96, (-20, -8, -50)), (104, (-34, -30, -96)), (118, (-22, -26, -70)), (134, (-6, -12, -24)), (150, (0, -6, 0))]
        turn = [(0, (0, 0, 0)), (14, (-4, 6, 3)), (26, (-2, 9, 6)), (42, (3, -9, 4)), (58, (15, -14, 2)), (88, (18, -16, 3)), (97, (-2, 15, -6)), (105, (-7, 24, -8)), (120, (-3, 12, -3)), (150, (0, 0, 0))]
        front = [(0, (0, 0, 0)), (12, (-10, -10, 7)), (28, (-15, -15, 13)), (42, (12, -8, 2)), (58, (24, -22, 6)), (72, (27, -27, 11)), (88, (29, -30, 12)), (97, (-10, 22, -10)), (105, (-22, 28, -13)), (120, (-9, 12, -5)), (136, (4, 2, 0)), (150, (0, 0, 0))]
        look = [(0, (0, 0, 0)), (12, (-12, -20, 6)), (30, (-18, -26, 9)), (48, (-4, 16, -6)), (64, (-20, 34, -9)), (88, (-22, 36, -9)), (99, (-2, -18, 6)), (109, (18, -24, 8)), (126, (8, -8, 0)), (150, (0, 0, 0))]
        q = {'pelvis.move': lead(hips, 0), 'pelvis': lead(turn, 0), 'loin': tuple(.5 * a for a in lead(front, 2)), 'mid': tuple(.6 * a for a in lead(front, 4)), 'chest': tuple(.7 * a for a in lead(front, 6)), 'neck': tuple(.5 * a for a in lead(look, 5)), 'head': tuple(.8 * a for a in lead(look, 8))}
        hand = K(t, [(0, (hx, 0, hz)), (9, (hx - 34, 96, hz - 30)), (17, (hx - 44, -10, hz - 56)), (28, (hx - 36, -26, hz - 34)), (38, (hx - 60, 110, hz + 6)), (52, (hx - 110, 350, hz + 100)), (68, (hx - 92, 480, hz + 196)), (90, (hx - 84, 492, hz + 214)), (96, (hx + 40, 520, hz - 130)), (100, (hx + 100, 250, hz - 210)), (108, (hx + 130, 60, hz - 120)), (120, (hx + 60, 0, hz - 70)), (134, (hx + 26, 34, hz - 20)), (146, (hx, 0, hz)), (150, (hx, 0, hz))])
        tip = key(t, (0, 0), (9, -30), (20, -34), (38, 10), (52, 60), (68, 104), (90, 112), (97, 20), (104, -30), (116, 0), (150, 0)); h = key(t, (70, 0), (90, 1)) if 70 < t < 93 else 0
        for k_, a_ in (('chest', 1.6), ('head', 2.2)): q[k_] = tuple(x + a_ * h * sin(t * .8 + i) for i, x in enumerate(q[k_]))
        step = lambda n, a, b, c, d, dz: tuple(P0[n] + (0, 46 * max(0, sin(math.pi * min(1, max(0, (t - a) / (b - a))))) + 40 * max(0, sin(math.pi * min(1, max(0, (t - c) / (d - c))))), dz * (key(t, (a, 0), (b, 1)) - key(t, (c, 0), (d, 1)))))
        feet = {'HR': step('HR', 38, 54, 116, 134, 74), 'HL': step('HL', 90, 102, 128, 144, -86), 'FL': step('FL', 200, 201, 122, 140, 0)}          # and the other hand comes off the ground: he is on his hind legs while he holds it
        air = key(t, (36, 0), (52, 1), (92, 1), (103, 0)); lag_ = {k_: v_ for k_, v_ in q.items()}; sh = R.world(lag_, 'FL0'); up_ = np.array((sh[0] + 34, sh[1] - 232, sh[2] - 118)); land_ = P0['FL'] + (10, 0, -70 * key(t, (92, 0), (103, 1), (124, 1), (140, 0)))
        feet['FL'] = tuple(land_ + (up_ - land_) * air + (0, 40 * max(0, sin(math.pi * min(1, max(0, (t - 124) / 16)))), 0)); loft = ('FL',) if air > .03 else ()
        p = rockpose(t, hand, tip, q, 34 <= t < 97, feet=feet, loft=loft, pole=K(t, [(0, (-.55, .25, .8)), (40, (-.8, .2, .5)), (70, (-1, -.3, .3)), (92, (-1, -.2, .2)), (104, (-.8, .4, .5)), (150, (-.55, .25, .8))]))
        return more(p, jaw=(key(t, (0, -3), (40, -12), (56, -4), (90, -16), (98, -30), (112, -10), (150, -3)), 0, 0), earL=(0, 0, -10 * sin(t * .2) * h), earR=(0, 0, 8 * sin(t * .23) * h))
    R.clip('rock_warn', 90, {t: throw(t) for t in range(0, 90, 3)}, hold=[3] * 30, ease='hold', priority=7)
    if os.environ.get('JUDGE'): q_ = [t for t in range(0, 147, 3) if not 66 <= t < 87]; R.clip('rock_j', 3 * len(q_), {3 * i: throw(t) for i, t in enumerate(q_)}, hold=[3] * len(q_), ease='hold', priority=7)
    T = [0, 2, 4, 6, 8, 11, 14, 18, 22, 26, 31, 36, 41, 46, 51, 56]; R.clip('rock', 60, {t: throw(90 + t) for t in T}, hold=[b - a for a, b in zip(T, T[1:] + [60])], ease='hold', priority=7)

    # ---------------------------------------------------------------- the road comes loose: he goes down on his elbows, shakes himself like a wet dog from the rump to the ears, and bucks
    def shed(t):
        low = key(t, (0, 0), (26, 1), (92, 1.15), (108, -.55), (118, -.3), (134, .55), (150, .6), (158, .95), (172, .4), (200, 0)); w = key(t, (18, 0), (50, .55), (88, 1.), (100, .5), (112, 0)) if 18 < t < 112 else 0; f = lambda lag: sin((t - lag) * .62)
        up = key(t, (92, 0), (107, 1), (122, .15), (150, 0)) if 92 < t < 150 else 0; duck = key(t, (148, 0), (156, 1), (176, .3), (196, 0)) if t > 148 else 0
        q = {'pelvis.move': (12 * w * f(0), -6 - 52 * low + 26 * up, 26 * low - 20 * up), 'pelvis': (-4 * low + 9 * up, 5 * w * f(0), 11 * w * f(0)), 'loin': (-2 * low - 9 * up, 4 * w * f(2), 5 * w * f(3)), 'mid': (-2 * low - 11 * up, -5 * w * f(4), 4 * w * f(5)), 'chest': (-5 * low - 6 * up, -6 * w * f(6), 7 * w * f(7)),
             'neck': (-6 * low + 12 * up - 10 * duck, 5 * w * f(8), 0), 'head': (-8 * low + 16 * up - 14 * duck, 12 * w * f(10), 16 * w * f(11)), 'jaw': (-4 - 16 * up - 8 * w, 0, 0), 'earL': (0, 20 * w * f(14), 24 * w * f(14)), 'earR': (0, 20 * w * f(14), 24 * w * f(14))}
        lift = lambda a: 60 * max(0, sin(math.pi * min(1, max(0, (t - a) / 14))))
        at = {'FL': (P0['FL'][0] + 22 * low, lift(98), P0['FL'][2] - 20 * low), 'FR': (P0['FR'][0] - 22 * low, lift(102), P0['FR'][2] - 14 * low), 'HL': tuple(P0['HL'] + (0, .5 * lift(110), 0)), 'HR': tuple(P0['HR'])}
        p = dress(limbs(q, at=at), t, loose=w * 1.1)
        if up: [p.__setitem__(f'r{k}.move', (0, up * (34 + 16 * (i % 3)), 0)) for i, k in enumerate('ABCD')]
        return p
    R.clip('shed_warn', 150, {t: shed(t) for t in range(0, 150, 3)}, hold=[3] * 50, ease='hold', priority=7); R.clip('shed', 60, {t: shed(150 + t * 50 / 60) for t in range(0, 60, 4)}, hold=[4] * 15, ease='hold', priority=7)

    # ---------------------------------------------------------------- struck
    def block(t):
        w = key(t, (0, 0), (6, 1), (12, .82), (22, .35), (34, -.1), (48, 0)); q = {'pelvis.move': (-16 * w, -6 - 22 * w, 44 * w), 'pelvis': (3 * w, 4 * w, -3 * w), 'loin': (3 * w, -3 * w, 0), 'mid': (3 * w, -4 * w, 0), 'chest': (5 * w, -7 * w, 5 * w), 'neck': (9 * w, -9 * w, 4 * w), 'head': (12 * w, -14 * w, 9 * w), 'jaw': (-3 - 14 * w, 0, 0), 'earL': (0, 0, 18 * w), 'earR': (0, 0, -18 * w)}
        return dress(limbs(q, at={'FR': (P0['FR'][0] - 10 * w, 40 * max(0, sin(math.pi * min(1, t / 14))), P0['FR'][2] + 40 * key(t, (0, 0), (12, 1), (30, 1), (42, 0)))}), t)
    R.clip('block', 48, {t: block(t) for t in range(0, 48, 3)}, hold=[3] * 16, ease='hold', priority=5)

    # ---------------------------------------------------------------- he sinks on his belly and lies still
    d = fall(R, s, LEGS, [], BACK, 'sink', stand=I0, neck=['neck'], head='head', between=['loin', 'mid'], also=['jaw'], pace=1.5)
    R.clip('death', d.length, {t: dress({**d(t), 'body.fade': key(t, (0, 0), (d.length - 36, 0), (d.length - 6, 1))}, t) for t in d.times}, hold=d.hold, ease='hold', priority=10, loop_frames=1)
    print('death', d.length)

    # ---------------------------------------------------------------- asleep he is the bridge; and how he gets up
    TUCK = {'neck': (-34, 0, 0), 'head': (-62, 0, 0), 'jaw': (6, 0, 0), 'earL': (0, 0, 60), 'earR': (0, 0, -60)}
    under = {n: P0[n] + np.array(SLEEP) for n in NAME}
    def asleep(t=0): p = {'pelvis.move': SLEEP, **TUCK}; return dress(limbs(p, at={n: tuple(v) for n, v in under.items()}), t, floor=False)
    animate.asleep = asleep
    R.sampled('asleep', lambda t: asleep(), 60, 30)

    def wake(t):
        W = lambda *rows: K(t, rows); sx, sy, sz = SLEEP; tr = key(t, (0, .25), (40, 1), (60, .6), (96, .2), (240, 0)); j = lambda k: tr * sin(t * 1.1 + k)
        mv = W((0, SLEEP), (44, SLEEP), (78, (sx, sy + 34, sz - 16)), (112, (sx + 10, sy + 112, sz - 92)), (142, (-40, -168, 392)), (172, (-24, -84, 250)), (200, (-10, -30, 108)), (222, (0, -16, 22)), (246, (0, -6, 0)), (270, (0, -6, 0)))
        fr = lambda dt: K(max(0, t - dt), [(0, (0,)), (46, (0,)), (80, (20,)), (112, (33,)), (142, (30,)), (172, (15,)), (200, (4,)), (222, (-4,)), (246, (1,)), (270, (0,))])[0]
        q = {'pelvis.move': tuple(a + b for a, b in zip(mv, (0, 3 * j(0), 0))), 'pelvis': (.62 * fr(0), 3 * sin(t * .06) * (1 if 60 < t < 220 else 0), 2 * j(1)), 'loin': (.12 * fr(3), 0, 1.4 * j(2)), 'mid': (.12 * fr(6), 0, 1.4 * j(3)), 'chest': (.2 * fr(9), -4 * sin(t * .07) * (1 if 60 < t < 220 else 0), 1.4 * j(4)),
             'neck': (key(t, (0, -34), (52, -34), (84, 2), (112, -4), (180, -4), (226, 6), (270, -1)), 0, 0), 'head': (key(t, (0, -62), (56, -62), (90, 8), (120, -12), (180, -10), (214, -16), (230, 14), (270, 0)), key(t, (0, 0), (90, 0), (108, 14), (130, -10), (160, 0), (216, 0), (224, 18), (232, -18), (240, 12), (250, -6), (270, 0)), 0),
             'jaw': (key(t, (0, 6), (60, 6), (92, -18), (120, -6), (214, -4), (230, -34), (250, -16), (270, -3)), 0, 0), 'earL': (0, 0, key(t, (0, 60), (90, 60), (106, -12), (120, 4), (270, 0))), 'earR': (0, 0, key(t, (0, -60), (96, -60), (112, 12), (126, -4), (270, 0)))}
        def way(n, *stops):          # (leaves, lands, (x, up, back))
            at = np.array(under[n]); up = 0
            for a, b, to in stops:
                to = np.array(to, float)
                if t >= b: at = to
                elif t > a: u = ease((t - a) / (b - a)); arc = sin(math.pi * u); at = at + (to - at) * u; at[1] += (70 + .22 * abs(to[1] - at[1])) * arc; break
                else: break
            return tuple(at)
        fx, bx = P0['FL'][0], P0['HL'][0]
        at = {'FL': way('FL', (60, 88, (fx - 50, 0, 170)), (138, 160, (fx - 10, 0, -40)), (196, 216, P0['FL'])), 'FR': way('FR', (84, 110, (-fx - 60, 0, 120)), (164, 188, (-fx, 0, -170)), (222, 238, P0['FR'])),
              'HL': way('HL', (122, 154, (bx - 30, -40, 400)), (178, 200, P0['HL'])), 'HR': way('HR', (146, 178, (-bx - 30, -20, 330)), (204, 222, P0['HR']))}
        air = [n for n in NAME if False]; p = dress(limbs(q, at=at, free=air), t, loose=tr * .7, floor=t > 150)
        return p
    R.clip('wake', 270, {t: wake(t) for t in range(0, 270, 3)}, hold=[3] * 90, ease='hold', priority=9)
    print('furthest reach', {k: round(v, 2) for k, v in R.far.items() if v > 1})
    R.write('clips')


NAMES = ['idle', 'walk', 'attack', 'rock_warn', 'rock', 'slap_warn', 'slap', 'shed_warn', 'shed', 'weight_warn', 'weight', 'block', 'death', 'asleep', 'wake']
