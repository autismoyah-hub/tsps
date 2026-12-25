"""Motion. Run from build.py (R, s, LEGS, ARMS are its). idle, walk, attack (the tail hand lashes over its head),
filch (it tosses its crown, snatches with the empty hand, and catches the crown again), death."""
import math
import numpy as np
from osrskit.rig import gait, key, rot

S, T = math.sin, math.tau
TAILS = ['tail1', 'tail2', 'tail3', 'tail4', 'tail5']
REACH = {}
PALM = (30, 295, 74)                                    # where the loot sits in the hand
HELD = 45                                               # the skin rests with the hand raised this far, the crown shown off


def add(p, j, pitch=0, yaw=0, roll=0):
    a = p.get(j, (0, 0, 0)); p[j] = (a[0] + pitch, a[1] + yaw, a[2] + roll)


def tail(p, pitch=(0, 0, 0, 0, 0), yaw=(0, 0, 0, 0, 0)):
    for j, a, b in zip(TAILS, pitch, yaw): add(p, j, a, b)


def chain_pitch(p, j):
    return sum(p.get(k, (0, 0, 0))[0] for k in R.chain(j))


def chain_of(p, j, i):
    return sum(p.get(k, (0, 0, 0))[i] for k in R.chain(j))


def level(p, tilt=0, yaw=0, roll=0, grip=0):
    """Turn the hand so that it lies level in the world (plus tilt: + lifts the fingers), and the crown sits in it."""
    p['thand'] = (0, 0, 0)
    p['thand'] = (tilt - HELD - chain_pitch(p, 'thand'), yaw - chain_of(p, 'thand', 1), roll - chain_of(p, 'thand', 2))
    p['grip'] = (grip, 0, 0)
    p['crown'] = (0, 0, 0)


def stand(p, name, feet=None, tip=0.):
    for leg, foot, ph, b in LEGS:
        at = feet.get(leg[0], foot) if feet else foot
        r = R.plant(p, leg, foot, at, b, tip=tip); REACH[name] = max(REACH.get(name, 0), r)
    return p


def root_of(p):
    a = p.get('tail1', (0, 0, 0)); p = dict(p); p['tail0'] = tuple(v * .5 for v in a); p['tail1'] = tuple(v * .5 for v in a)
    return p


# ---------------- idle: breathes, looks about, rubs its hands, turns the crown to admire it
IDLE = 120


def idle(t):
    u = t / IDLE; br = S(T * u * 2)
    look = key(t, (0, 0), (16, 0), (32, 1), (50, 1), (68, -.8), (92, -.8), (108, 0), (IDLE, 0))
    rub = key(t, (0, 0), (38, 0), (48, 1), (86, 1), (96, 0), (IDLE, 0))
    admire = key(t, (0, 0), (52, 0), (62, 1), (82, 1), (96, 0), (IDLE, 0))
    p = {'pelvis.move': (0, -3 - 2 * br, 0), 'chest': (1.6 * br, 0, 0), 'chest.move': (0, 1.5 * br, 0),
         'neck': (-1.5 * br, 9 * look, 0), 'neck2': (0, 9 * look, 0), 'head': (2 * S(T * u * 2 + .8) - 4 * rub, 10 * look, -9 * look),
         'jaw': (-5 * max(0, S(T * u * 6)), 0, 0),
         'earL': (key(t, (0, 0), (48, 0), (52, -22), (58, 4), (64, 0), (IDLE, 0)), 0, 3 * br),
         'earR': (key(t, (0, 0), (8, 0), (12, -22), (18, 4), (24, 0), (IDLE, 0)), 0, -3 * br)}
    for n, q in (('L', 1), ('R', -1)):
        flick = S(T * t / 10 + (0 if q > 0 else math.pi))
        p['arm' + n] = (-2 * br + rub * (5 + 6 * flick), -q * 9 * rub, 0)
        p['fore' + n] = (rub * (10 - 7 * flick), -q * 6 * rub, 0)
        p['hand' + n] = (rub * 12 * flick, 0, 0)
    w = T * u * 2
    tail(p, (1.2 * S(w), 1.2 * S(w - .5), 1.5 * S(w - 1), 2 * S(w - 1.5), 2 * S(w - 2)),
         (4 * S(T * u), 4 * S(T * u - .6), 4 * S(T * u - 1.2), 3 * S(T * u - 1.8), 2 * S(T * u - 2.4)))
    level(p, tilt=HELD + 3 * S(w), roll=16 * admire * S(T * t / 34), yaw=-10 * admire)
    hop = abs(S(math.pi * (t - 56) / 16)) if 56 <= t <= 88 else 0                  # twice it tosses the crown in its palm, weighing it
    p['crown'] = (0, 0, 0); p['crown.move'] = (0, 26 * hop, -6 * hop)
    return stand(p, 'idle')


R.sampled('idle', lambda t: root_of(idle(t)), IDLE, 4)

# ---------------- walk: a quick sneak on bird legs
CYCLE = 28


def walkbody(u):
    a, b = S(T * u), S(2 * T * u)
    p = {'pelvis.move': (6 * a, -14 + 7 * S(2 * T * u + .9), 0), 'pelvis': (2 * S(2 * T * u + 2), 6 * a, 3 * a), 'loin': (0, -3 * a, -1.5 * a),
         'chest': (-2.5 * S(2 * T * u + 2.4), -8 * a, -3 * a),
         'neck': (-12 + 6 * S(2 * T * u + 3.4), 5 * a, 0), 'neck2': (2 * S(2 * T * u + 3.8), 2 * a, 0), 'head': (10 - 6 * S(2 * T * u + 3.2), 3 * a, 3 * a),
         'jaw': (-3 - 2 * b, 0, 0), 'earL': (-9 + 10 * S(2 * T * u + 1.2), 0, 5 * a), 'earR': (-9 + 10 * S(2 * T * u + 1.2), 0, 5 * a)}
    for n, q in (('L', 1), ('R', -1)):
        sw = S(T * u + (0 if q > 0 else math.pi))
        p['arm' + n] = (9 + 11 * sw, 0, -q * 7); p['fore' + n] = (13 + 11 * S(T * u + (0 if q > 0 else math.pi) - .8), 0, 0); p['hand' + n] = (10 * sw, 0, 0)
    tail(p, (3 * S(2 * T * u), 3 * S(2 * T * u - .7), 3 * S(2 * T * u - 1.4), 4 * S(2 * T * u - 2.1), 3 * S(2 * T * u - 2.8)),
         (5 * S(T * u + .4), 4 * S(T * u - .3), 3 * S(T * u - 1), 2 * S(T * u - 1.7), 1.5 * S(T * u - 2.4)))
    level(p, tilt=HELD + 4 * S(2 * T * u - 3), roll=4 * S(T * u - 2.8))
    return p


g = gait(R, LEGS, CYCLE, 4.0, .6, lift=22, body=walkbody, tip=26, lead=2)
R.sampled('walk', lambda t: root_of(g(t)), CYCLE, 2)
print('walk reach', round(g.reach, 3))


def mix(a, b, w):
    return {k: tuple(x + (y - x) * w for x, y in zip(a.get(k, (0, 0, 0)), b.get(k, (0, 0, 0)))) for k in set(a) | set(b)}


def along(t, *keys):
    """keys: (cycle, pose); eases between the poses."""
    if t <= keys[0][0]: return dict(keys[0][1])
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            w = (t - t0) / (t1 - t0); return mix(a, b, w * w * (3 - 2 * w))
    return dict(keys[-1][1])


def root(p):
    a = p.get('tail1', (0, 0, 0)); p['tail0'] = tuple(v * .5 for v in a); p['tail1'] = tuple(v * .5 for v in a)
    return p


def clip(name, f, holds, **seq):
    L = sum(holds); times = [sum(holds[:i]) for i in range(len(holds))]
    R.clip(name, L, {t: root(f(t)) for t in times}, hold=holds, ease='hold', **seq)


def planted(p, name, step=None):
    """Feet stay where they stand however the hips turn: the leg is solved in the world, the foot held flat. step: {side: (up, back)}."""
    for (leg, foot, ph, b), q in zip(LEGS, (1, -1)):
        ankle = np.array(R.J[leg[2]]['pivot'], float) + (0, *(step or {}).get(q, (0, 0)))
        r = R.reach(p, leg, tuple(ankle), pole=(q * .25, 0, -1)); REACH[name] = max(REACH.get(name, 0), r)
        R.put(p, leg[2], tuple(ankle), (0, 0, 0))
    return p


REST = idle(0)
TRUNKKEYS = [k for k in REST if not k.startswith(('thigh', 'shin', 'tars'))]
base = {k: REST[k] for k in TRUNKKEYS}


def body(**kw):
    """A pose of everything but the legs: idle's first, with these joints replaced. move: pelvis.move; tp/ty: tail pitch/yaw."""
    p = dict(base); tp = kw.pop('tp', None); ty = kw.pop('ty', None); tilt = kw.pop('tilt', HELD); grip = kw.pop('grip', 0); hroll = kw.pop('hroll', 0); hyaw = kw.pop('hyaw', 0)
    if 'move' in kw: p['pelvis.move'] = kw.pop('move')
    for k, v in kw.items(): p[k] = v if isinstance(v, tuple) else (v, 0, 0)
    if tp is not None or ty is not None:
        for j in TAILS: p[j] = (0, 0, 0)
        tail(p, tp or (0,) * 5, ty or (0,) * 5)
    level(p, tilt=tilt, grip=grip, roll=hroll, yaw=hyaw)
    return p


def arms(p, up=0, out=0, fore=0, hand=0):
    for n, q in (('L', 1), ('R', -1)):
        p['arm' + n] = (up, q * out * .5, -q * out * .7); p['fore' + n] = (fore, 0, 0); p['hand' + n] = (hand, 0, 0)
    return p


# ---------------- attack: it gathers back on its haunches and the tail hand comes over its head like a scorpion's sting
A0 = body()
A1 = arms(body(move=(0, -18, 14), pelvis=4, chest=6, neck=12, neck2=6, head=-14, jaw=-10, earL=-18, earR=-18,
               tp=(-8, -4, 8, 22, 16), tilt=30, grip=-30), up=-8, out=24, fore=26)
A2 = arms(body(move=(0, -26, 24), pelvis=7, chest=9, neck=16, neck2=8, head=-18, jaw=-18, earL=-30, earR=-30,
               tp=(-12, -8, 12, 32, 26), tilt=55, grip=-45), up=-14, out=38, fore=40)
# the lash: body thrown forward and down, the head ducked, the hand far out in front
A3 = arms(body(move=(-14, -8, -34), pelvis=(-4, -52, 0), loin=(-2, -6, 0), chest=(-2, -4, 0), neck=(0, 26, 0), neck2=(2, 20, 0), head=(10, 14, -8), jaw=-34, earL=(20, 0, -10), earR=(20, 0, 0),
               tp=(-130, -40, 38, 46, 46), ty=(69, -13, -8, -8, 1), tilt=-15, grip=18), up=30, out=36, fore=-20, hand=20)
A4 = dict(A3); A4.update({'jaw': (-6, 0, 0), 'earL': (-12, 0, 0), 'earR': (-12, 0, 0), 'head': (16, 20, 10)})


# it coils away to the other side first, a foot comes up; the hand lashes over, runs on past the mark, is dragged back and swings behind it once more
B1 = arms(body(move=(8, -30, 16), pelvis=(4, 14, 4), loin=(3, 6, 0), chest=(8, 12, 6), neck=(12, -10, 0), neck2=(4, -10, 0), head=(-16, -14, 6), jaw=-6, earL=-18, earR=-18,
               tp=(10, 6, 2, 8, 6), ty=(-14, -10, -8, -6, -4), tilt=20, grip=-20), up=-10, out=20, fore=30)
B2 = arms(body(move=(16, -44, 40), pelvis=(12, 30, 8), loin=(6, 10, 0), chest=(14, 22, 10), neck=(18, -22, 0), neck2=(10, -20, 0), head=(-20, -22, 10), jaw=-22, earL=-34, earR=-34,
               tp=(-26, -14, 10, 34, 34), ty=(-20, -14, -10, -6, 0), tilt=62, grip=-45), up=-24, out=50, fore=52)
B3 = arms(body(move=(-18, -30, -50), pelvis=(-8, -58, -6), loin=(-6, -10, 0), chest=(-12, -12, -8), neck=(6, 32, 0), neck2=(8, 22, 0), head=(14, 18, -10), jaw=-38, earL=(26, 0, -10), earR=(26, 0, 0),
               tp=(-130, -44, 34, 40, 38), ty=(75, -13, -8, -8, 1), tilt=-22, grip=22), up=44, out=30, fore=-6, hand=24)
B4 = arms(body(move=(-20, -36, -44), pelvis=(-10, -64, -10), loin=(-6, -12, 0), chest=(-11, -16, -12), neck=(-2, 38, 6), neck2=(4, 26, 0), head=(4, 24, -18), jaw=-6, earL=(34, 0, -14), earR=(34, 0, 8),
               tp=(-120, -30, 44, 58, 60), ty=(75, -30, -26, -22, -10), tilt=-50, grip=30), up=30, out=44, fore=14, hand=30)
B5 = arms(body(move=(-6, -30, 4), pelvis=(2, -30, 0), loin=(0, -6, 0), chest=(2, -14, 2), neck=(8, 16, 0), neck2=(6, 12, 0), head=(6, 22, 14), jaw=-14, earL=-22, earR=-20,
               tp=(-60, -34, -6, 24, 40), ty=(38, 8, 10, 10, 8), tilt=40, grip=-20), up=6, out=34, fore=24)
B6 = arms(body(move=(4, -10, 8), pelvis=(3, 8, 0), chest=(4, 6, 0), neck=(4, -8, 0), neck2=(2, -8, 0), head=(2, -14, -10), jaw=-4, earL=8, earR=6,
               tp=(14, 10, 6, -6, -14), ty=(-10, -8, -8, -6, -4), tilt=52, grip=10), up=-6, out=10, fore=12)
LATE = {'loin': .5, 'chest': 1, 'neck': 2, 'neck2': 2.5, 'head': 3, 'jaw': 0, 'earL': 5, 'earR': 6, 'armL': 2, 'armR': 3, 'foreL': 3, 'foreR': 4, 'handL': 4, 'handR': 5, 'tail2': 1, 'tail3': 2, 'tail4': 3, 'tail5': 4, 'thand': 3, 'grip': 4}


def attack(t):
    way = lambda u: along(max(0, u), (0, A0), (8, B1), (17, B2), (25, mix(B2, B1, -.12)), (30, B3), (37, B4), (50, B5), (62, B6), (72, A0), (74, A0))
    p, late = way(t), {}
    for j, d in LATE.items():
        if j in p: d *= key(t, (0, 0), (6, 1), (66, 1), (74, 0)); late[d] = late.get(d) or way(t - d); p[j] = late[d][j]
    go = lambda a, b, c, d, far, up: (key(t, (a, 0), ((a + b) / 2, up), (b, 0), (c, 0), ((c + d) / 2, up * .7), (d, 0)), key(t, (a, 0), (b, far), (c, far), (d, 0)))
    st = {1: go(6, 16, 44, 56, 20, 26), -1: go(22, 31, 50, 64, -78, 44)}                # one foot goes back to brace, the other comes down with the blow
    return planted(p, 'attack', st)


clip('attack', attack, [4, 4, 4, 4, 4, 4, 2, 2, 3, 2, 3, 4, 5, 5, 4, 4, 4, 4, 4, 4], priority=6)

# ---------------- filch: it looks away, flips the crown into the air, the empty hand shoots out and takes, and the crown drops back in
F0 = body()
F1 = arms(body(move=(0, -8, 8), pelvis=2, chest=4, neck=(8, 16, 0), neck2=(6, 16, 0), head=(10, 20, -16), earL=(-10, 0, 0), earR=(-10, 0, 0),
               tp=(-4, 0, 4, 10, 8), tilt=-18, grip=-10), up=10, out=-6, fore=22)
F2 = arms(body(move=(0, -20, 20), pelvis=4, chest=8, neck=(10, 24, 0), neck2=(8, 22, 0), head=(14, 24, -20), earL=(-4, 0, 0), earR=(-4, 0, 0),
               tp=(-10, -4, 6, 20, 24), tilt=40, grip=-55), up=16, out=-8, fore=30)
# the dart: low and long, along the ground to the side of the player
F3 = arms(body(move=(14, -24, -34), pelvis=(-8, 52, 0), loin=(-3, 6, 0), chest=(-4, 4, 0), neck=(-6, -26, 0), neck2=(2, -20, 0), head=(26, -12, 18), jaw=-10, earL=-14, earR=-14,
               tp=(-130, -46, 30, 42, 42), ty=(-75, 74, 3, -32, -12), tilt=-37, grip=-60), up=10, out=-6, fore=24)
F4 = dict(F3); F4.update({'grip': (34, 0, 0), 'head': (28, -18, 28), 'jaw': (-18, 0, 0)})
# the yank: it rears, the fist high and back
F5 = arms(body(move=(0, -2, 16), pelvis=10, loin=3, chest=10, neck=8, neck2=4, head=(-8, 0, 12), jaw=-30, earL=-26, earR=-26,
               tp=(-6, -2, 6, 14, 6), tilt=20, grip=34), up=30, out=30, fore=22, hand=-10)
F6 = arms(body(move=(0, -12, 4), pelvis=2, chest=3, head=(6, -10, -10), jaw=-4, tp=(-2, 0, 2, 4, 2), grip=14), up=22, out=-8, fore=30)

FT = [(0, F0), (10, F1), (18, F2), (24, F2), (30, F3), (34, F4), (38, F4), (47, F5), (58, F5), (70, F6), (80, F6), (96, F0)]
TOSS, CATCH = 18, 68


def carried(t):
    return along(t, *FT)


def filch(t):
    p = carried(t)
    if 24 <= t < 30: p['grip'] = (p['grip'][0], 0, 0)
    if 62 <= t <= 68: p['grip'] = (-20, 0, 0)
    if TOSS < t < CATCH:                                                  # the crown flies, spinning, and comes down into the hand
        w = (t - TOSS) / (CATCH - TOSS)
        a = R.world(carried(TOSS), 'crown'); b = R.world(carried(CATCH), 'crown')
        at = a + (b - a) * w; at[1] += 125 * 4 * w * (1 - w)
        R.put(p, 'crown', tuple(at), (-15 * S(math.pi * w), 720 * w, 25 * S(T * w)))
    # the take: coins in the fist from the moment it closes, spilling a little, gone before it settles
    if 34 <= t < 76:
        here = R.world(p, 'thand', PALM)
        R.put(p, 'coins', tuple(here + np.array([0, -10 if t > 62 else 0, 0])), (0, t * 9, 8 * S(t / 3)))
        p['coins.fade'] = key(t, (34, -1), (66, -1), (76, 0))
    else:
        R.put(p, 'coins', (30, 250, 60)); p['coins.fade'] = 0
    return planted(p, 'filch')


R.fade('coins', [s.glows['coins']])
clip('filch', filch, [4, 4, 3, 3, 4, 3, 3, 2, 2, 3, 3, 4, 3, 3, 4, 4, 4, 3, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5], priority=6)

# ---------------- death: a shriek, the crown leaps from the hand, the legs give, it lays its chin down, the hand opens, it fades
D0 = body()
D1 = arms(body(move=(0, -4, 22), pelvis=10, chest=12, neck=18, neck2=10, head=(14, 0, -14), jaw=-40, earL=-35, earR=-35,
               tp=(-14, -10, 0, 8, 10), ty=(6, 8, 10, 10, 8), tilt=50, grip=-60), up=60, out=40, fore=10, hand=-30)
D2 = arms(body(move=(-6, -50, 14), pelvis=(-4, 0, -6), chest=(-4, 0, -6), neck=-4, neck2=-4, head=(-8, 8, 10), jaw=-20, earL=-10, earR=-10,
               tp=(46, 30, 6, -10, -16), ty=(12, 14, 12, 8, 4), tilt=0, grip=-40), up=30, out=20, fore=30)
D3 = arms(body(move=(-20, -80, 4), pelvis=(-6, 0, -28), chest=(-2, 0, -16), neck=(-20, 30, -4), neck2=(-12, 26, -4), head=(14, 26, -16), jaw=-22, earL=(30, 0, 36), earR=(26, 0, -10),
               tp=(52, 34, 6, -12, -18), ty=(18, 22, 22, 16, 10), tilt=0, grip=-50), up=34, out=48, fore=10, hand=10)


D2['thand'] = (-8, 10, 20); D3['thand'] = (-10, 14, 40)


def lay(p, joints, limits, seed):
    R.settle(p, s, {j: limits for j in joints}, rounds=2200, floor=1, seed=seed)


# the resting pose is solved against the floor: trunk, then chin, then tail
D4 = dict(D3)
for leg, foot, ph, b in LEGS: R.plant(D4, leg, foot, (foot[0] * 1.5, 0, foot[2] - 6), b)
trunk = ['pelvis', 'loin', 'chest']
drop = R.low(D4, s, trunk) - 2
mv = D4['pelvis.move']; D4['pelvis.move'] = (mv[0], mv[1] - drop, mv[2])
DEADFEET = {'thighL': (118, 0, 84), 'thighR': (-118, 0, 34)}              # one leg kicked out behind, one folded under
for leg, foot, ph, b in LEGS: REACH['dead'] = max(REACH.get('dead', 0), R.plant(D4, leg, foot, DEADFEET[leg[0]], b))
for i in range(90):                                                       # head and arms clear of the floor
    if R.low(D4, s, ['head', 'jaw', 'neck2']) >= 0: break
    add(D4, 'neck', 1.0); add(D4, 'neck2', .7)
for i in range(120):
    if R.low(D4, s, ['armL', 'foreL', 'handL', 'armR', 'foreR', 'handR']) >= 0: break
    for n, q in (('L', 1), ('R', -1)): add(D4, 'arm' + n, .8, 0, q * .6); add(D4, 'fore' + n, .5)
R.settle(D4, s, {'tail1': (35, 20, 0), 'tail2': (45, 25, 0), 'tail3': (70, 25, 0), 'tail4': (90, 25, 0), 'tail5': (90, 25, 0), 'thand': (90, 20, 40), 'grip': (20, 0, 0)}, rounds=9000, floor=0, seed=5)
D4['grip'] = (-55, 0, 0)
print('dead: trunk', round(R.low(D4, s, trunk)), 'tail', round(R.low(D4, s, TAILS + ['thand', 'grip'])), 'head', round(R.low(D4, s, ['head', 'jaw'])))

LEGJ = [j for leg in LEGS for j in leg[0]]
DL = 156


def dbody(t):
    p = along(t, (0, D0), (8, D1), (15, D1), (34, D2), (52, D3), (58, D3), (72, D4), (DL, D4))
    if t < 72:
        feet = {}
        for l, f, ph, b in LEGS:
            mid = np.array((f[0] * (1 + .9 * key(t, (15, 0), (36, 1))), 0, f[2] + (62 if l[0] == 'thighL' else 26) * key(t, (20, 0), (44, 1))))
            w = key(t, (52, 0), (72, 1)); feet[l[0]] = tuple(mid + (np.array(DEADFEET[l[0]], float) - mid) * w)
        stand(p, 'death', feet)
    if 8 <= t < 15: add(p, 'head', 0, 8 * S(t * 2.4), 0); add(p, 'chest', 0, 0, 4 * S(t * 2.1))
    low = R.low(p, s, trunk + ['head', 'jaw', 'thigh' + 'L', 'thighR', 'shinL', 'shinR'])
    if low < 0: mv = p.get('pelvis.move', (0, 0, 0)); p['pelvis.move'] = (mv[0], mv[1] - low, mv[2])
    for i in range(140):                                                  # the tail is lifted off the floor from its root
        lows = [R.low(p, s, [j]) for j in TAILS + ['thand', 'grip']]
        if min(lows) >= 0: break
        worst = int(np.argmin(lows)); add(p, TAILS[min(worst, 4)], -2.0); add(p, 'tail1', -1.0)
    for leg, foot, ph, b in LEGS:                                          # a leg the roll has pushed under swings out of the floor
        for i in range(60):
            v = R.low(p, s, list(leg))
            if v >= 0: break
            tries = []
            for d in ((0, 0, 2.5), (0, 0, -2.5), (2.5, 0, 0), (-2.5, 0, 0)):
                q2 = dict(p); add(q2, leg[0], *d); tries.append((R.low(q2, s, list(leg)), d))
            add(p, leg[0], *max(tries)[1])
    for n, q in (('L', 1), ('R', -1)):
        arm = ('arm' + n, 'fore' + n, 'hand' + n)
        w = key(t, (34, 0), (62, 1))                                       # the arms end flat on the ground, flung out ahead
        if w > 0:
            now = R.world(p, arm[2]); sh = R.world(p, arm[0])
            end = np.array((sh[0] + q * 46, 10, sh[2] - 74.))
            R.reach(p, arm, tuple(now + (end - now) * w), pole=(q, .35, .2))
            R.put(p, arm[2], tuple(R.world(p, arm[2])), (38 * w, -q * 25 * w, 0))
        for i in range(60):
            if R.low(p, s, list(arm)) >= 0: break
            tries = []
            for d in ((3, 0, 0), (-3, 0, 0), (0, 0, 3), (0, 0, -3)):
                q2 = dict(p); add(q2, arm[0], *d); tries.append((R.low(q2, s, list(arm)), d))
            add(p, arm[0], *max(tries)[1])
    return p


def death(t):
    p = dbody(t)
    if t > 8:                                                             # the crown: up and over, a bounce, a half roll, at rest
        a = R.world(dbody(8), 'crown'); end = np.array([-150., 0, -135.])
        w = min(1, (t - 8) / 30)
        turn = (100 * w - 12 * w, 160 * w, 14 * w)
        q = dict(p); R.put(q, 'crown', (0, 100, 0), turn); floor = 100 - R.low(q, s, ['crown'])
        y = a[1] + (floor - a[1]) * w * w + 110 * S(math.pi * w) + key(t, (38, 0), (43, 22), (48, 0), (52, 7), (56, 0))
        x, b = a[0] + (end[0] - a[0]) * w, a[2] + (end[2] - a[2]) * w
        roll = key(t, (38, 0), (64, 1))
        R.put(p, 'crown', (x - 18 * roll, y, b - 14 * roll), (turn[0], turn[1] + 70 * roll, turn[2]))
    p['body.fade'] = key(t, (0, 0), (108, 0), (DL - 10, 1))
    return p


R.fade('body', [s.glows['body']])
DH = [2, 2, 2, 2, 3, 4] + [3] * 7 + [2] * 9 + [3] * 6 + [4] * 4
DH += [4] * ((DL - sum(DH)) // 4)
if sum(DH) < DL: DH.append(DL - sum(DH))
clip('death', death, DH, priority=10, loop_frames=1)

R.write('clips')
print('reach', {k: round(float(v), 3) for k, v in REACH.items()})
for name, p in (('attack hit', attack(33)), ('gather', attack(22)), ('filch dart', filch(34)), ('idle', idle(0))):
    print(name, 'palm at', [int(v) for v in R.world(p, 'thand', PALM)], 'muzzle', [int(v) for v in R.world(p, 'head', (0, 192, -169))], 'low', int(R.low(p, s, ['tail1', 'tail2', 'tail3', 'tail4', 'tail5', 'thand', 'head', 'jaw', 'handL', 'handR'])))
