"""The five clips of the Gulper. Turns are (pitch, yaw, roll): pitch + lifts what points forward, yaw + turns to +x, roll + leans the top to +x."""
import math
import numpy as np
from osrskit.rig import gait, carriage, more, key, rot
from osrskit.onto import strut
from osrskit.down import course

S, T = math.sin, math.tau
LEGS = [([f'thigh_{n}', f'leg_{n}', f'foot_{n}'], (q * 50, 0, 30), None, (0, 0, 1)) for q, n in ((1, 'l'), (-1, 'r'))]
NECK = ['neck', 'neck2']
NOD = .5
HANG = 122                                                  # hip to ankle of a leg that hangs
OUT, LIFT, RISE, ROLL = 33, 14, 4, 6                      # the walk's step: outward, up; the body's height and its roll over the standing leg
BACK = 235                                                  # the shoulders
HEAD = ['head', 'jaw', 'pouch', 'shin_l', 'calf_l', 'boot_l', 'shin_r', 'calf_r', 'boot_r']


def feet(R, p, off=None, tips=None, s=None):
    """off: {'l': (out to +x, up, forward)}"""
    worst = 0
    for leg, at, _, bend in LEGS:
        n = leg[0][-1]; x, u, f = (off or {}).get(n, (0, 0, 0))
        turn = (tips or {}).get(n, 0); turn = turn if isinstance(turn, tuple) else (turn, 0, 0)
        ankle = np.array((at[0] + x, at[1] + u, at[2] - f)) + rot(*turn) @ np.array((0., 17, 0))
        if s is not None and turn[0] < 0: q = {}; R.put(q, leg[2], ankle, turn); ankle[1] += max(0, -R.low(q, s, ['foot_' + n, 'toes_' + n]))          # up on its toes, not through them
        worst = max(worst, R.reach(p, leg, ankle, bend)); R.put(p, leg[2], ankle, turn)          # it stands where it stands, whatever the hips do
    return worst


def belly(R, s, p, gap=3):
    """The trunk rests on the floor, it does not go in."""
    lo = R.low(p, s, ['hips', 'spine', 'chest'])
    if lo < gap: x, u, b = p['hips.move']; p['hips.move'] = (x, u + gap - lo, b)
    return p


def boots(l, r, spread=0., toe=0.):
    """His legs: l and r lift (+) or drop (-) them; the knee follows with half of it, the foot flaps against it."""
    return {'shin_l': (l, spread, 0), 'calf_l': (l * .6, spread * .5, 0), 'boot_l': (-l * .5 + toe, 0, 0),
            'shin_r': (r, -spread, 0), 'calf_r': (r * .6, -spread * .5, 0), 'boot_r': (-r * .5 + toe, 0, 0)}


def spare(p, much=.85, from_=2.):
    """When the head nods against the chest the pouch would go into the breast: it swings forward instead, and the legs stay in the bill."""
    nod = -sum(p[j][0] for j in NECK + ['head'] if j in p) - from_
    if nod > 0: d = much * nod; more(p, pouch=(d, 0, 0), shin_l=(-.55 * d, 0, 0), shin_r=(-.55 * d, 0, 0))
    return p


def wings(open_, tip=None, back=0.):
    t = open_ * .35 if tip is None else tip
    return {'wing_l': (back, 0, -open_), 'wingtip_l': (0, 0, -t), 'wing_r': (back, 0, open_), 'wingtip_r': (0, 0, t)}


def act(R, name, f, holds, **seq):
    ts = [sum(holds[:i]) for i in range(len(holds))]
    R.clip(name, sum(holds), {t: f(t) for t in ts}, hold=holds, ease='hold', **seq)


def animate(R, s):
    # ------------------------------------------------ idle: it breathes and sulks; once it gulps, and whoever is in there objects
    def idle(t, L=120):
        u = t / L; br = S(T * 2 * u); late = S(T * 2 * u - .9); sl = S(T * u)
        gulp = key(t, (0, 0.), (44, 0.), (52, 1.), (60, -.35), (68, 0.), (L, 0.))
        kick = lambda a: sum(key(t, (0, 0.), (a + d, 0.), (a + d + 4, h), (a + d + 9, 0.), (L, 0.)) for d, h in ((0, 1.), (14, .7)))
        p = {'hips.move': (3 * sl, -5 - 2.2 * br, 0), 'hips': (.8 * br, 0, .8 * sl), 'spine': (.6 * br, 0, 0), 'chest.move': (0, 2.6 * br, 0), 'chest': (1.2 * br, 2 * sl, -1.2 * sl),
             'neck': (-1.6 * br + 7 * gulp, 3 * sl, 0), 'neck2': (-1 * late + 5 * gulp, 3 * sl, 0), 'head': (1.6 * late + 6 * gulp, 4 * S(T * u - .5), -2.5 * sl),
             'jaw': (-2 - 1.5 * late - 7 * max(0, gulp), 0, 0), 'pouch': (1.5 * late - 5 * gulp, 0, 1.5 * S(T * u * 2 - 1.5)), 'crest': (2 * late + 5 * gulp, 0, 0),
             'tail': (2 * br, 7 * S(T * 3 * u) * (t > 80), 0), **wings(1.5 + 1.5 * late, 1 + late)}
        more(p, boots(3 * S(T * 2 * u - 1.6) + 17 * kick(56), 3 * S(T * 2 * u - 2.4) + 17 * kick(63), 1.5 * late))
        feet(R, p)
        return p
    R.sampled('idle', idle, 120, 4)

    # ------------------------------------------------ walk: a waddle; the boots nod after every step
    C = 48
    base = carriage(LEGS, BACK, 'biped', pelvis='hips', between=['spine'], neck=NECK, head='head', tail=['tail'], low=.06, roll=13, side=.13, hips=16, shoulders=18)

    def body(u):
        c = lambda lag: math.cos(T * (u - lag)); s2 = lambda lag: S(T * 2 * (u - lag))
        p = more(base(u), {'jaw': (-3 - 2 * s2(.2), 0, 0), 'pouch': (3.5 * s2(.24), 0, 5 * c(.25)), 'crest': (6 * s2(.3), 0, 0), **wings(4 + 3 * s2(.18), 2 + 2 * s2(.25))})
        return spare(more(p, boots(9 * s2(.27) + 5 * c(.1), 9 * s2(.31) - 5 * c(.1), 2 * c(.2))))
    g = gait(R, LEGS, C, 4.0, .6, 28, body, tip=19)
    R.sampled('walk', g, C, 3)
    print('walk reach', round(g.reach, 3), strut(R, s, 'walk', 'demon', BACK, pelvis='hips', between=['spine'], neck=NECK, head='head', limbs=[tuple(l[0]) for l in LEGS], k=.7, clear=['jaw', 'pouch'], lift=1.2, nod=NOD))

    K = R.clips['walk']['keys']; ts = sorted(t for t in K if t < C); was = {t: dict(K[t]) for t in ts}      # the demon jerks its head every key: a heavy bill does not
    for i, t in enumerate(ts):
        for j in ['chest'] + NECK + ['head']: K[t][j] = tuple(sum(w * was[ts[(i + d) % len(ts)]][j][a] for d, w in ((-1, .25), (0, .5), (1, .25))) for a in range(3))
    # the feet once more, round the belly and not through it: a low step, forward early, outward as it passes; the body high and rolled over the standing leg
    half, far = 4.0 * C * .6 / 2, 0
    def step(w):
        if w < .6: return (0, 0, half - 2 * half * w / .6), 0
        q = (w - .6) / .4; e = q ** .8; e = e * e * (3 - 2 * e); return (OUT * S(math.pi * q), LIFT * S(math.pi * q) ** .8, -half + 2 * half * e), -13 * S(math.pi * min(1, q * 1.7)) if q < .59 else 5 * S(math.pi * (q - .59) / .41)
    for t in ts:
        u = t / C; p = K[t]; x, y, z = p['hips.move']; lean = math.cos(T * (u - .3)); p['hips.move'] = (x + 4 * lean, .45 * y + RISE, z); more(p, {'hips': (0, 0, ROLL * lean), 'chest': (0, 0, -.5 * ROLL * lean), 'neck': (0, 0, -.4 * ROLL * lean)})
        (lf, lt), (rf, rt) = step(u % 1), step((u + .5) % 1); far = max(far, feet(R, p, {'l': lf, 'r': (-rf[0], *rf[1:])}, {'l': lt, 'r': rt}, s))
    print('walk, feet round the belly: reach', round(far, 3))
    if C in K: K[C] = dict(K[0])

    # ------------------------------------------------ attack: it ducks away, throws its head right back with a leg up, then hurls itself forward and stamps you with its dinner's boots
    END, HIT = 60, 30

    def attack(t):
        k = lambda *q: key(t, (0, 0.), *q, (END, 0.)); H = HIT
        p = more(idle(0), {
            'hips.move': (k((6, 10), (18, 12), (H, 0), (40, -7), (50, 5)), k((6, -11), (14, 0), (20, -2), (22, -4), (24, 22), (26, 62), (28, 46), (H, -14), (H + 3, -20), (H + 7, 2), (H + 11, -4), (H + 16, 0), (H + 22, -7)), k((6, 27), (17, 44), (22, 22), (24, -8), (26, -44), (28, -78), (H, -100), (H + 3, -100), (H + 7, -80), (H + 11, -60), (H + 17, -16), (H + 23, 10))),
            'hips': (k((6, -7), (15, 12), (21, 15), (24, 8), (H, -24), (H + 3, -22), (H + 7, -12), (H + 11, -8), (H + 17, 3), (H + 23, 6)), k((6, 8), (19, 12), (H, -4), (H + 9, -8), (H + 17, 5)), k((6, 5), (19, 7), (H, -3), (H + 10, -8), (H + 18, 6))),
            'spine': (k((6, -5), (16, 6), (21, 8), (H, -12), (H + 3, -11), (H + 7, -4), (H + 12, -6), (H + 18, 3)), k((19, 4), (H, -2)), 0),
            'chest': (k((6, -10), (17, 8), (22, 9), (H, -16), (H + 3, -15), (H + 7, -2), (H + 12, -2), (H + 18, 5)), k((6, 9), (19, 13), (H, -5), (H + 11, -9), (H + 19, 4)), k((19, -6), (H, 4), (H + 10, 6), (H + 19, -4))),
            'neck': (k((6, -7), (18, -4), (23, -9), (H, -4), (H + 3, -6), (H + 7, 9), (H + 12, 1), (H + 19, 8)), k((19, -15), (24, -13), (H, 2), (H + 12, 8)), 0),
            'neck.move': (0, k((8, 0), (19, 18), (24, 22), (H, 5), (H + 8, 0)), k((19, -4), (24, -6), (H, -4), (H + 8, 0))), 'neck2.move': (0, k((8, 0), (19, 12), (24, 15), (H, 3), (H + 8, 0)), k((19, -3), (24, -4), (H, 0))),
            'neck2': (k((6, -4), (18, 5), (23, 12), (H, -2), (H + 3, -4), (H + 7, 10), (H + 12, 1), (H + 19, 7)), k((19, -14), (24, -12), (H, 2), (H + 12, 9)), 0),
            'head': (k((6, -6), (18, 22), (24, 42), (H, -4), (H + 3, -2), (H + 7, 13), (H + 12, 3), (H + 19, 8)), k((19, -20), (24, -17), (H, 2), (H + 8, -9), (H + 13, 15), (H + 18, -13), (H + 23, 7)), k((19, -7), (H, 2), (H + 13, -10), (H + 18, 8))),
            'jaw': (k((6, -2), (19, -20), (24, -19), (H, 0), (H + 5, -14), (H + 10, -4), (H + 16, -9)), 0, 0),
            'pouch': (k((8, 6), (19, -9), (H - 1, 8), (H + 4, -9), (H + 9, 6), (H + 17, -4)), 0, k((19, 5), (H + 6, -6), (H + 14, 6), (H + 20, -3))),
            'crest': (k((8, 12), (19, -14), (H, 24), (H + 5, -16), (H + 11, 10), (H + 18, -6)), 0, 0),
            'tail': (k((8, 14), (19, -20), (H + 1, 26), (H + 8, 4), (H + 19, -8)), k((19, 12), (H + 12, -14), (H + 20, 8)), 0)})
        w = k((6, 8), (14, 44), (20, 70), (24, 58), (H + 1, 12), (H + 6, 40), (H + 12, 16), (H + 17, 24), (H + 23, 3)); more(p, wings(w, k((8, -2), (15, 8), (22, 36), (H + 1, 28), (H + 6, 2), (H + 13, 14)), k((8, 2), (18, -20), (H, -14), (H + 14, -4))))
        # the boots: flung behind the throw, straight at the blow, and a beat after it they kick on their own, one and then the other
        more(p, boots(k((8, 10), (15, 6), (19, 40), (23, 18), (H, -9), (H + 3, -4), (H + 7, 52), (H + 11, 2), (H + 16, 38), (H + 21, -4), (H + 26, 6)), k((8, 6), (16, 26), (20, 14), (24, 34), (H, -9), (H + 5, 0), (H + 11, 50), (H + 16, 0), (H + 21, 28), (H + 26, -2)), k((19, 7), (H, 0), (H + 9, 6))))
        lf = key(t, (0, (0, 0, 0)), (8, (0, 0, 0)), (16, (16, 24, 50)), (22, (16, 20, 64)), (24, (14, 10, 60)), (H, (12, 0, 70)), (H + 8, (12, 0, 70)), (H + 13, (18, 12, 40)), (H + 18, (0, 0, 0)), (END, (0, 0, 0)))
        rf = key(t, (0, (0, 0, 0)), (22, (0, 0, 0)), (H, (-10, 0, 40)), (H + 16, (-10, 0, 40)), (H + 21, (-16, 12, 20)), (H + 26, (0, 0, 0)), (END, (0, 0, 0)))
        tl = key(t, (0, 0.), (12, -8.), (19, 12.), (24, 0.), (26, -34.), (28, -26.), (H, 0.), (H + 9, 0.), (H + 13, -14.), (H + 18, 0.), (END, 0.)); tr = key(t, (0, 0.), (22, 0.), (24, -22.), (26, -40.), (28, -24.), (H, 0.), (H + 16, 0.), (H + 20, -14.), (H + 26, 0.), (END, 0.))
        air = key(t, (0, 0.), (22, 0.), (24, .6), (26, 1.), (28, .85), (H, 0.), (END, 0.))              # off the floor: both feet hang whole under him, toes down
        spare(p); belly(R, s, p, 10)
        # nothing of the head goes into the ground: on the blow the boots stand ON it
        def low(): return R.low(p, s, HEAD)
        lo = low()
        for _ in range(60):
            want = 0
            if 0 <= t - HIT <= 3 and lo > 3: d = -1.
            elif lo < want: d = 1.
            else: break
            p['neck'] = (p['neck'][0] + .4 * d, *p['neck'][1:]); p['neck2'] = (p['neck2'][0] + .3 * d, *p['neck2'][1:]); p['head'] = (p['head'][0] + .6 * d, *p['head'][1:]); lo = low()
        if air > 0:
            for q, n, o in ((1, 'l', lf), (-1, 'r', rf)):
                h = R.world(p, 'thigh_' + n); hang = np.array((h[0] + q * 12 - q * 50, max(0, h[1] - HANG - 17), 30 - (h[2] + (16 if n == 'l' else 34)))); w = np.array(o) * (1 - air) + hang * air
                if n == 'l': lf = tuple(w)
                else: rf = tuple(w)
        r = feet(R, p, {'l': lf, 'r': rf}, {'l': tl, 'r': tr}, s); attack.reach = max(attack.reach, r)
        if t == HIT: print('the blow lands', np.round(R.world(p, 'boot_l')), 'lowest', round(lo, 1), 'turns', {j: round(p[j][0]) for j in ('neck', 'neck2', 'head')})
        return p
    attack.reach = 0
    act(R, 'attack', attack, [3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2] + [3, 2, 2, 2, 3] + [3] * 6, priority=6)
    print('attack reach', round(attack.reach, 3))

    # ------------------------------------------------ being hit: the head snaps back and aside, the boots kick, it shakes itself
    def block(t):
        END = 48; k = lambda *q: key(t, (0, 0.), *q, (END, 0.)); shake = S(T * (t - 14) / 11) * key(t, (0, 0.), (14, 0.), (18, 1.), (38, 0.), (END, 0.))
        p = more(idle(0), {
            'hips.move': (k((5, -12), (16, -5), (26, 3)), k((5, -12), (10, -20), (22, -4)), k((5, 24), (10, 28), (24, 4))), 'hips': (k((5, 9), (11, 4), (22, -3)), k((5, -9), (20, 2)), k((5, -5), (18, 3))),
            'spine': (k((5, 5), (13, -3)), 0, 0), 'chest': (k((5, 9), (13, -9), (26, 1)), k((5, -12), (18, 4)), k((5, -5), (18, 3))),
            'neck': (k((5, 17), (13, -4), (26, 2)), k((5, -13), (16, 2)) + 5 * shake, 0), 'neck2': (k((5, 15), (14, -4), (27, 2)), k((5, -12), (16, 2)) + 6 * shake, 0),
            'head': (k((4, 20), (13, -5), (27, 2)), k((5, -16), (16, 0)) + 12 * shake, k((5, 14), (15, -4)) - 8 * shake), 'jaw': (k((5, -17), (12, -3), (18, -9), (30, -2)), 0, 0),
            'pouch': (k((6, -9), (13, 9), (22, -4)), 0, 6 * shake), 'crest': (k((6, -20), (13, 16), (22, -4)), 0, 0), 'tail': (k((6, -14), (14, 10)), 10 * shake, 0)})
        more(p, wings(k((6, 34), (13, 12), (20, 16), (32, 2)), k((7, 12), (16, 2)), k((6, -14), (16, 0))))
        more(p, boots(k((3, 8), (7, 44), (13, 2), (18, 28), (24, -2)), k((5, -6), (11, 42), (17, 2), (24, 22), (31, -2)), k((7, 9), (20, 2))))
        spare(p); feet(R, p, tips={'l': k((5, 8), (12, 0)), 'r': 0})
        return p
    act(R, 'block', block, [2, 2, 3, 3, 3] + [3, 3, 3, 3, 3] + [4] * 5, priority=5)

    death(R, s, idle)


def death(R, s, idle):
    """Struck it rears up, wings out; staggers to its right, then over its left foot, and goes down on its left side. The boots struggle on after it lies still, then they too go limp."""
    st = lambda j, off=None, tips=None: (lambda p: (print('stagger reach', round(feet(R, p, off, tips, s), 2)), p)[1])(spare(more(idle(0), j)))
    up = st({'hips.move': (6, 8, 26), 'hips': (13, 6, 3), 'spine': (8, 0, 0), 'chest': (13, 9, 3), 'neck': (17, 8, 0), 'neck2': (17, 8, 0), 'head': (22, 10, -8), 'jaw': (-22, 0, 0), 'crest': (-16, 0, 0), 'tail': (-14, 0, 0), **wings(58, 24)}, {'l': (0, 18, 16)}, {'l': 14})
    left = st({'hips.move': (44, -26, 0), 'hips': (-9, 4, 13), 'spine': (-5, 0, 3), 'chest': (-8, 12, 6), 'neck': (-10, 16, 0), 'neck2': (-6, 14, 0), 'head': (-8, 12, 14), 'jaw': (-8, 0, 0), 'crest': (12, 0, 0), **wings(26, 12)}, {'l': (52, 0, 16)}, {'r': -14})
    back = st({'hips.move': (-8, -24, 18), 'hips': (6, -8, -13), 'spine': (4, 0, -5), 'chest': (7, -12, -8), 'neck': (9, -12, 0), 'neck2': (10, -10, 0), 'head': (12, -10, -14), 'jaw': (-16, 0, 0), 'crest': (-10, 0, 0), **wings(40, 10)}, {'l': (52, 0, 16), 'r': (-20, 14, -8)}, {'l': 0, 'r': 0})
    over = st({'hips.move': (-60, -42, 10), 'hips': (2, -10, -34), 'spine': (0, 0, -8), 'chest': (2, -8, -10), 'neck': (4, 4, 6), 'neck2': (4, 4, 6), 'head': (6, 6, 8), 'jaw': (-12, 0, 0), **wings(34, 10)}, {'l': (0, 26, 14), 'r': (-40, 0, -8)}, {'l': 12, 'r': 0})
    guess = {'hips': (0, 0, -88), 'hips.move': (-120, 0, 4), 'spine': (0, 0, 0), 'chest': (0, -4, 0), 'neck': (0, -8, 0), 'neck2': (0, -8, 0), 'head': (0, -8, 0), 'jaw': (-5, 0, 0), 'wing_l': (0, 0, -8), 'wingtip_l': (0, 0, -8), 'wing_r': (0, 0, 4), 'wingtip_r': (0, 0, 0),
             'thigh_l': (24, 0, 0), 'leg_l': (-10, 0, 0), 'foot_l': (-34, 0, 0), 'thigh_r': (-8, 0, 0), 'leg_r': (14, 0, 0), 'foot_r': (-40, 0, 0), **boots(0, 0)}
    R.lay(guess, s, {'hips': (6, 0, 12), 'spine': (4, 6, 6), 'chest': (6, 10, 8), 'neck': (14, 16, 8), 'neck2': (14, 16, 8), 'head': (12, 16, 14), 'wing_r': (8, 8, 22), 'wingtip_r': (0, 0, 20), 'shin_r': (12, 12, 0)}, root='hips', down={'head': 2.})
    print('lies', {j: tuple(round(x) for x in v) for j, v in guess.items() if j in ('hips', 'spine', 'chest', 'neck', 'neck2', 'head', 'hips.move')})
    DOWN, REST, LIMP, END = 58, 66, 122, 180
    hop = more(dict(guess), {'hips.move': (-4, 12, 0), 'hips': (0, 0, 7), 'neck': (0, 7, 0), 'head': (0, 8, 0), 'wing_l': (0, 0, -30), 'wingtip_l': (0, 0, -16), 'thigh_l': (10, 0, 14), 'leg_l': (-14, 0, 0)})
    fresh = more(dict(guess), {'thigh_l': (2, 0, -8), 'leg_l': (-40, 0, 0), 'foot_l': (22, 0, 0), 'wing_l': (0, 0, -24), 'wingtip_l': (0, 0, -10)})                # as it lies when it has just come down
    half = more(dict(guess), {'thigh_l': (-8, 0, 2), 'leg_l': (-36, 0, 0), 'foot_l': (12, 0, 0), 'wing_l': (0, 0, -9), 'wingtip_l': (0, 0, -8), 'chest': (0, 0, 2)})
    limp = more(dict(guess), {'thigh_l': (-16, 0, 13), 'leg_l': (-32, 0, 0), 'foot_l': (2, 0, 0), 'wing_l': (0, 0, 5), 'wingtip_l': (0, 0, 4), 'chest': (0, 0, 1)})
    f = course(R, s, [(0, idle(0)), (5, st({'hips.move': (0, -14, 6), 'chest': (-6, -5, 0), 'neck': (-7, 0, 0), 'head': (-8, 0, 0)})), (15, up), (28, left), (41, back), (48, over), (DOWN, guess, 'fall'), (DOWN + 4, hop), (REST, fresh, 'fall'), (88, half), (118, limp), (END, limp)],
               'hips', late={'crest': 3, 'tail': 3, 'jaw': 2, 'wingtip_l': 2, 'wingtip_r': 2})

    def at(t):
        p = f(t); e = key(t, (0, 0.), (8, 1.), (DOWN - 4, 1.), (DOWN, .25), (REST, .4), (72, 1.), (96, .85), (LIMP - 8, .45), (LIMP, 0.), (END, 0.))       # how hard he struggles
        w = T * t / 13; twitch = key(t, (0, 0.), (LIMP + 6, 0.), (LIMP + 10, 1.), (LIMP + 16, 0.), (END, 0.))
        more(p, boots(4 * e + 27 * e * S(w) + 14 * twitch, 4 * e + 27 * e * S(w + 2.6), 3 * e))
        d = key(t, (0, 0.), (LIMP - 6, 0.), (LIMP + 4, 1.), (END, 1.)); more(p, {'shin_l': (-6 * d, -9 * d, 0), 'calf_l': (-8 * d, -10 * d, 0), 'boot_l': (-14 * d, -8 * d, 0), 'calf_r': (-9 * d, 0, 0), 'boot_r': (-12 * d, 0, 0), 'jaw': (-6 * d, 0, 0)})
        for _ in range(26):
            lo = R.low(p, s, HEAD)
            if t < DOWN or lo >= -3: break
            p['shin_r'] = (p['shin_r'][0], p['shin_r'][1] + 1.5, 0); p['shin_l'] = (p['shin_l'][0], p['shin_l'][1] + .5, 0)
        p['body.fade'] = key(t, (0, 0.), (END - 32, 0.), (END - 5, 1.), (END, 1.))
        return p
    def other(p):
        """The same to its left: the back, the face and the boots lie toward whoever looks from the front."""
        q = {}
        for j, v in p.items():
            b, dot, what = j.partition('.'); b = b[:-2] + {'_l': '_r', '_r': '_l'}[b[-2:]] if b[-2:] in ('_l', '_r') else b
            q[b + dot + what] = v if what == 'fade' else (-v[0], v[1], v[2]) if what == 'move' else (v[0], -v[1], -v[2])
        return q
    act(R, 'death', lambda t: other(at(t)), [3] * 5 + [4] * 6 + [3] * 7 + [4] * 21 + [6] * 6, priority=10, loop_frames=1)
