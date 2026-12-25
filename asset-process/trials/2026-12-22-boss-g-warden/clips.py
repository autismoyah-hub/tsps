"""The Warden's motion (craft/motion.md): a heavy watchman who drags his cell, swings it, and drops it over you. exec'd by build.py
after the model: R, s, ARM, LEG, CELL_TOP, HAND are body.py's."""
import math, numpy as np
from types import SimpleNamespace
from osrskit.rig import gait, key, rot
sn, cs, T = math.sin, math.cos, math.tau
P = lambda j: np.array(R.J[j]['pivot'], float)
WR, WL = P('handR'), P('handL')                                    # wrists at rest
HAFT_END = V(*HAND) + V(-20, -20, -46)                             # where the chain leaves the haft (rest)
RING = CELL_TOP + V(0, 16, 0)                                       # where it takes hold of the cell (rest)
CPIV = P('cell'); D0 = (RING - HAFT_END) / np.linalg.norm(RING - HAFT_END); L0 = float(np.linalg.norm(RING - HAFT_END))
FEET = {'L': (('thL', 'shL', 'ftL'), (LEG[1][2][0], 0, LEG[1][2][2])), 'R': (('thR', 'shR', 'ftR'), (LEG[-1][2][0], 0, LEG[-1][2][2]))}


def stand(p, L=(0, 0, 0), R_=(0, 0, 0)):
    for n, o in (('L', L), ('R', R_)):
        leg, f = FEET[n]; R.plant(p, leg, f, (f[0] + o[0], f[1] + o[1], f[2] + o[2]), -1)
    return p


def rest_pole(side):
    """The way the elbow already points at rest, so that a reach to the resting hand changes nothing."""
    a, b, c = P('arm' + side), P('fore' + side), P('hand' + side); d = (c - a) / np.linalg.norm(c - a); e = b - a; e = e - d * (e @ d); return e / np.linalg.norm(e)


RPOLE = {n: rest_pole(n) for n in 'LR'}


def pm(t, side, pole, end, ease_in=14, ease_out=16):
    """An elbow direction for an action: from the resting one to `pole` and back."""
    w = ss(t, 0, ease_in) * (1 - ss(t, end - ease_out, end)); v = np.array(pole, float); return RPOLE[side] * (1 - w) + v / np.linalg.norm(v) * w


def arm(p, side, hand, pole=None, wrist=(0, 0, 0)):
    r = R.reach(p, ('arm' + side, 'fore' + side, 'hand' + side), hand, pole if pole is not None else RPOLE[side], wrist)
    a = p['arm' + side]; o = p.get('pad' + side, (0, 0, 0))                 # the pauldron rides the upper arm, part of the way
    p['pad' + side] = tuple(b + max(-32, min(32, .5 * ((v + 180) % 360 - 180))) for v, b in zip(a, o))
    return r


def ss(t, a, b): x = min(1, max(0, (t - a) / (b - a))); return x * x * (3 - 2 * x)


def lay(p, joints, floor=2):
    """Turn each of these joints (cloth, feet) until what hangs on it and after it is above the floor."""
    for n, j in enumerate(joints):
        group = joints[n:] if j.startswith('cape') else [j]
        for _ in range(60):
            lo = R.low(p, s, group)
            if lo >= floor: break
            best = None
            for d in (3., -3.):
                a, b, c = p.get(j, (0, 0, 0)); q = dict(p); q[j] = (a + d, b, c); v = R.low(q, s, group)
                if best is None or v > best[0]: best = (v, q[j])
            if best[0] <= lo + .01: break
            p[j] = best[1]


def turn_to(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); w = np.cross(a, b); c = a @ b
    if c < -.999: return rot(180, 0, 0)
    S = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]); return np.eye(3) + S + S @ S / (1 + c)


def flail(p, direction=None, length=None, axis=None, ring=None, floor=2, scale=1.0, yaw=0.):
    """The cell on its chain. direction: from the haft to the cell's ring; axis: which way the cell hangs below its ring (default the
    chain's way); ring: stand the ring at a world point instead. The chain follows."""
    E = R.world(p, 'haft', HAFT_END)
    d = np.array(D0 if direction is None else direction, float); d /= np.linalg.norm(d)
    at = np.array(ring, float) if ring is not None else E + d * (L0 if length is None else length)
    a = np.array(d if axis is None else axis, float); a /= np.linalg.norm(a)
    M = turn_to(np.array((0, -1., 0)), a) @ rot(0, yaw, 0)
    pivot = at + M @ ((CPIV - RING) * scale)
    R.put(p, 'cell', pivot, M)
    if scale != 1: p['cell.scale'] = (scale,) * 3
    else:
        for _ in range(3):                                          # never through the floor: the chain gives
            low = R.low(p, s, ['cell'])
            if low >= floor: break
            pivot = pivot + np.array((0, floor - low, 0)); R.put(p, 'cell', pivot, M)
    end = R.world(p, 'cell', RING)
    R.hang(p, ['c1', 'c2', 'c3', 'c4', 'c5'], end - d * 12, start='haft')
    return p


def rest_flail(p, lift=0., swing=0.):
    """Standing: the cell on the floor beside him."""
    return flail(p, ring=RING + V(0, lift, swing), axis=(0, -1, swing * .002))


def fire(p, t, big=1.0, speed=1.0):
    """The prisoner burns: two sets of tongues that lick and stretch out of step."""
    for j, ph in (('flameA', 0.), ('flameB', 2.1)):
        w = t * T / 20 * speed + ph
        p[j] = (5 * sn(w * .7), 6 * sn(w * .5 + ph), 6 * sn(w))
        p[j + '.scale'] = ((1 + .06 * sn(w + 1)) * big ** .5, (1 + .17 * sn(w * 1.3)) * big, (1 + .06 * sn(w)) * big ** .5)
    return p


def cloth(p, a1=0, a2=0, a3=0, roll=0, front=(0, 0)):
    p['cape1'] = (a1, 0, roll); p['cape2'] = (a2, 0, roll * .6); p['cape3'] = (a3, 0, roll * .8)
    p['flap1'] = (front[0], 0, 0); p['flap2'] = (front[1], 0, 0); return p


# ------------------------------------------------------------------ idle: a watchman. Breathes, and slowly looks along the cells
def idle(t):
    u = t / 120; b = sn(T * u * 2); look = key(t, (0, 0), (16, 0), (34, 1), (54, 1), (72, -1), (92, -1), (112, 0), (120, 0))
    p = {'pelvis.move': (0, -4 - 4 * b, 0), 'waist': (.8 * b, 1 * look, 0), 'chest': (2.2 * b, 1.5 * look, 0), 'neck': (-1.5 * b, 5 * look, 0),
         'head': (1.5 * sn(T * u * 2 - 1), 8 * look, 3 * look), 'jaw': (-3 - 3 * sn(T * u * 4), 0, 0), 'lock': (4 * sn(T * u * 2 - 1.3), 0, -8 * look + 3 * sn(T * u * 4)),
         'padL': (0, 0, 2.5 * b), 'padR': (0, 0, -2.5 * b)}
    stand(p); fire(p, t)
    cloth(p, -1.2 * b, -2 * sn(T * u * 2 - .8), -3 * sn(T * u * 2 - 1.6), 1.2 * sn(T * u), (1.5 * b, 2 * sn(T * u * 2 - 1)))
    arm(p, 'R', WR + V(0, 4 * sn(T * u * 2 - .6), 0)); arm(p, 'L', WL + V(3 * b, 7 * sn(T * u * 2 - .5), -4 * b), wrist=(6 * max(0, sn(T * u * 3)), 0, 0))
    return rest_flail(p)


R.sampled('idle', idle, 120, 5)

# ------------------------------------------------------------------ walk: slow, heavy, the cell carried low and swinging late
CYC = 72
legs = [(FEET['L'][0], (LEG[1][2][0] - 10, 0, 2), 0., -1), (FEET['R'][0], (LEG[-1][2][0] + 10, 0, 2), .5, -1)]


def trunk(u):
    a, b2 = sn(T * u), sn(T * 2 * u)
    return {'pelvis.move': (9 * sn(T * u + .3), -20 + 9 * sn(2 * T * u + 1.9), 0), 'pelvis': (0, 5 * a, 2.5 * sn(T * u + .3)), 'waist': (-3 - 1.5 * b2, -5 * a, -1.5 * sn(T * u)),
            'chest': (-4 - 2 * sn(2 * T * u - .5), -7 * a, -3 * sn(T * u - .3)), 'neck': (2 * sn(2 * T * u - 1), 4 * a, 0), 'head': (3 + 3 * sn(2 * T * u - 1.6), 4 * a, 2 * sn(T * u)),
            'padL': (6 * sn(T * u + 3.4), 0, 3 * b2), 'padR': (6 * sn(T * u + .3), 0, -3 * b2), 'jaw': (-4 - 4 * sn(2 * T * u - 1), 0, 0), 'lock': (14 * sn(2 * T * u - 2), 0, 8 * sn(T * u - 1))}


g = gait(R, legs, CYC, 4.0, .64, 34, trunk, tip=16)


def walk(t):
    u = (t / CYC) % 1; p = g(t); fire(p, t * 1.25, 1.02)
    p['tasL'] = (p['thL'][0] * .55, 0, 0); p['tasR'] = (p['thR'][0] * .55, 0, 0)
    fr = max(p['thL'][0], p['thR'][0], 0)
    cloth(p, -5 - 3 * sn(2 * T * u), -6 - 5 * sn(2 * T * u - 1), -8 - 8 * sn(2 * T * u - 2), 3 * sn(T * u - .8), (fr * .7, fr * .25 - 4 * sn(2 * T * u - 1.5)))
    sw = sn(T * u)
    arm(p, 'L', WL + V(-6, 16 * sn(2 * T * u + 1), 70 * sn(T * u)))                     # his free arm swings against the left leg
    arm(p, 'R', WR + V(-4, 10 * sn(2 * T * u - .5), -18 * sn(T * u)))
    hop = 26 * max(0, sn(2 * T * u - 1.2))
    return rest_flail(p, lift=6 + hop * .8, swing=14 + 30 * sn(T * u - 1.2))


R.sampled('walk', walk, CYC, 4)


MADE = {}


def action(name, f, holds, **kw):
    K, t = {}, 0
    for h_ in holds: K[t] = f(t); t += h_
    R.clip(name, t, K, False, holds, 'hold', **kw)
    MADE[name] = (K, holds)
    return t


# ------------------------------------------------------------------ the basic attack: the cell drawn back on the right, swung across
def kv(t, *pts): return np.array(key(t, *[(a, tuple(b)) for a, b in pts]), float)


def attack(t):
    wind = key(t, (0, 0), (8, .35), (26, 1), (30, 1.04), (33, 0), (80, 0)); hit = key(t, (0, 0), (30, 0), (33, 1), (50, 1.04), (80, 0))
    p = {'pelvis.move': (-34 * wind + 24 * hit, -18 * wind - 40 * hit, 26 * wind - 54 * hit), 'pelvis': (0, -12 * wind + 12 * hit, 0),
         'waist': (5 * wind - 9 * hit, -18 * wind + 20 * hit, 0), 'chest': (8 * wind - 13 * hit, -24 * wind + 28 * hit, 7 * wind - 6 * hit),
         'neck': (0, 16 * wind - 14 * hit, 0), 'head': (-5 * wind + 6 * hit, 20 * wind - 16 * hit, 0), 'jaw': (key(t, (0, -3), (24, -24), (33, -32), (44, -26), (60, -4), (80, -3)), 0, 0),
         'padL': (10 * hit, 0, 8 * wind), 'padR': (22 * wind + 10 * hit, 0, -10 * wind), 'lock': (key(t, (0, 0), (30, -14), (36, 34), (48, -16), (60, 8), (80, 0)), 0, key(t, (0, 0), (33, 20), (50, -10), (80, 0)))}
    stand(p, R_=(-26 * max(wind, hit * .6), 0, 34 * max(wind, hit * .6)), L=(0, key(t, (0, 0), (20, 0), (27, 40), (32, 0), (80, 0)), -52 * key(t, (0, 0), (20, 0), (32, 1), (56, 1), (80, 0))))
    fire(p, t, 1 + .25 * wind + .15 * hit, 1.6)
    hand = kv(t, (0, WR), (8, WR + (-40, 60, 30)), (26, (-372, 590, 40)), (30, (-384, 604, 55)), (31.5, (-330, 470, -200)), (33, (-90, 370, -300)), (40, (40, 340, -260)), (50, (36, 344, -250)), (64, (-190, 340, -170)), (80, WR))
    arm(p, 'R', hand, pole=pm(t, 'R', (-1, -.2, .6) if t < 31 else (-.8, -.6, .2) if t < 52 else (-.45, -.25, 1), 80))
    arm(p, 'L', kv(t, (0, WL), (26, (150, 450, -240)), (30, (150, 450, -240)), (33, (330, 440, 90)), (50, (320, 430, 80)), (80, WL)), pole=pm(t, 'L', (.6, -.4, .8), 80))
    cloth(p, key(t, (0, 0), (28, 4), (36, -2), (52, 10), (80, 0)), key(t, (0, 0), (30, 6), (40, -14), (58, 4), (80, 0)), key(t, (0, 0), (32, 8), (44, -22), (62, 6), (80, 0)),
          key(t, (0, 0), (28, -7), (38, 12), (56, -4), (80, 0)), (key(t, (0, 0), (33, 26), (60, 8), (80, 0)), key(t, (0, 0), (36, 18), (66, -6), (80, 0))))
    p['tasL'] = (p['thL'][0] * .5, 0, 0); p['tasR'] = (p['thR'][0] * .5, 0, 0)
    d = kv(t, (0, D0), (10, (-.6, -.7, .2)), (26, (-.85, .1, .5)), (30, (-.86, .3, .42)), (31.5, (-.95, -.05, -.25)), (33, (.12, -.3, -.95)), (38, (.8, -.45, -.4)), (46, (.75, -.65, 0)), (52, (.6, -.8, .05)), (66, (-.3, -.95, -.1)), (80, D0))
    L = key(t, (0, L0), (26, 115), (31.5, 150), (33, 165), (40, 145), (60, 100), (80, L0))
    w = ss(t, 2, 16) * (1 - ss(t, 58, 70))
    return flail(p, d, L, axis=np.array((0, -1., 0)) * (1 - w) + d / np.linalg.norm(d) * w) if 3 <= t < 70 else rest_flail(p)


n = action('attack', attack, [4, 4, 4, 4, 4, 3, 3, 2, 2, 2, 3, 3, 3, 4, 4, 4, 4, 5, 6, 6, 6], priority=6)

# ------------------------------------------------------------------ the big attack: LOCKUP. Warning 4 ticks, impact 1, recovery
UPHAND = V(-318, 668, -96); POINT = V(176, 560, -300)          # the cell is held HIGH AND OUT, where the camera sees it
BIG = 1.55


def raised(t, e, burn):
    """The pose at e (0..1) of the way into the warning's held shape, at time t."""
    sh = sn(T * t / 10) * burn
    p = {'pelvis.move': (-14 * e, -34 * e, 20 * e), 'waist': (6 * e, -7 * e, 3 * e), 'chest': (9 * e + 1.2 * sh, -10 * e, 6 * e), 'neck': (5 * e, 3 * e, 0), 'head': (5 * e + 2 * sh, 6 * e, 2.5 * sh),
         'jaw': (-3 - 36 * e + 4 * sh, 0, 0), 'padL': (16 * e, 0, 6 * e), 'padR': (0, 0, -22 * e), 'lock': (-22 * e + 6 * sh, 0, 10 * sh)}
    stand(p, L=(14 * e, 0, -46 * e), R_=(-30 * e, 0, 14 * e)); fire(p, t, 1 + .75 * burn + .12 * e, 1.4 + burn)
    cloth(p, -5 * e, -8 * e + 3 * sh, -10 * e + 5 * sh, 4 * e + 2 * sh, (8 * e, 4 * sh)); p['tasL'] = (p['thL'][0] * .5, 0, 0); p['tasR'] = (p['thR'][0] * .5, 0, 0)
    return p


def held(p, t):
    """The cell hanging from the raised fist, swinging wider and faster, swelling, filling with fire."""
    size = key(t, (0, 1), (30, 1.08), (96, BIG), (120, BIG))
    w = T * (t / 30 + max(0, t - 60) ** 2 / 3600)
    amp = key(t, (0, 0), (36, 0), (56, .16), (100, .34), (108, .1), (120, 0)); back = key(t, (0, 0), (104, 0), (116, 1), (120, 1))
    d = kv(t, (0, D0), (10, (-.8, -.5, .2)), (20, (-.9, .2, .3)), (36, (-.35, -.93, -.1)), (120, (-.35, -.93, -.1)))
    d = d + np.array((amp * cs(w) * .5 - .3 * back, .42 * back, amp * sn(w) + .8 * back))
    ax = kv(t, (0, (0, -1, 0)), (20, (-.8, -.3, .2)), (36, (0, -1, 0)), (120, (0, -1, 0))) + np.array((amp * cs(w) * .8 - .3 * back, .25 * back, amp * sn(w) * 1.2 + .8 * back))
    return flail(p, d, key(t, (0, L0), (34, 96), (120, 96)), axis=ax, scale=size, yaw=key(t, (20, 0), (112, 90))) if t >= 20 else flail(p, d, L0, axis=ax)


def warn(t):
    e = key(t, (0, 0), (10, .3), (34, 1), (120, 1)); burn = key(t, (0, 0), (24, 0), (96, 1), (120, 1))
    p = raised(t, e, burn)
    arm(p, 'R', kv(t, (0, WR), (10, WR + (-70, 130, -20)), (34, UPHAND), (104, UPHAND), (118, UPHAND + (6, 40, 60)), (120, UPHAND + (6, 40, 60))), pole=pm(t, 'R', (-1, -.6, .1), 999))
    arm(p, 'L', kv(t, (0, WL), (14, (260, 470, -90)), (40, POINT), (104, POINT), (118, POINT + (20, 20, 20)), (120, POINT + (20, 20, 20))), pole=pm(t, 'L', (.8, -.6, .2), 999), wrist=(key(t, (0, 0), (40, 34), (120, 34)), 0, 0))
    held(p, t)
    p['cellfire.fade'] = -(1 if t >= 104 else 1 if t >= 36 and (t // 10) % 2 == 0 else 0)
    return p


action('lockup_warn', warn, [4] * 30, priority=8)

LAND = 1.25
SLAM_RING = lambda k: V(-300, 4 + (RING[1] - 4) * LAND, -300)                          # his own cell lands by his front foot


def hit(t):
    k = key(t, (0, 0), (2, .55), (4, 1), (30, 1)); shake = sn(T * t / 8) * key(t, (0, 0), (4, 1), (20, 0), (30, 0))
    p = raised(120, 1 - k, 1 - k)
    p['pelvis.move'] = (-14 * (1 - k), -34 * (1 - k) - (62 - 8 * shake) * k, 20 * (1 - k) - 46 * k)
    for j, v in (('waist', (-16, 6, 0)), ('chest', (-22, 8, -4)), ('neck', (10, -3, 0)), ('head', (13, -5, 0))):
        p[j] = tuple(a + (b - a) * k for a, b in zip(p[j], v))
    p['chest'] = (p['chest'][0] + 2 * shake, p['chest'][1], p['chest'][2])
    stand(p, L=(14, 0, -46 - 22 * k), R_=(-30, 0, 14 + 20 * k)); fire(p, t, 1.85 - .5 * k, 2.4)
    hand = kv(t, (0, UPHAND + (6, 40, 60)), (2, (-310, 700, -230)), (4, (-290, 390, -250)), (30, (-290, 384, -250)))
    arm(p, 'R', hand, pole=(-1, -.2, .5)); arm(p, 'L', kv(t, (0, POINT + (20, 20, 20)), (4, (300, 330, 40)), (30, (298, 326, 36))), pole=(.7, -.2, 1))
    cloth(p, -5 * (1 - k) + 24 * k - 10 * sn(math.pi * min(1, t / 14)), -8 * (1 - k) + 8 * k - 12 * sn(math.pi * min(1, max(0, t - 2) / 16)), -10 * (1 - k) + 4 * k - 16 * sn(math.pi * min(1, max(0, t - 4) / 18)), 4 * shake, (20 * k, 14 * k)); p['tasL'] = (p['thL'][0] * .5, 0, 0); p['tasR'] = (p['thR'][0] * .5, 0, 0)
    if t < 2: held(p, 120)
    elif t < 4: flail(p, (-.15, .5, -.85), 120, axis=(-.1, .25, -.96), scale=BIG, yaw=90)
    else: flail(p, direction=(-.05, -.95, -.3), ring=SLAM_RING(k) + V(0, 16 * abs(shake), 0), axis=(0, -1, 0), scale=LAND, yaw=45)
    p['cellfire.fade'] = -1 if t < 20 or (t // 4) % 2 == 0 else 0
    return p


action('lockup_hit', hit, [2, 2, 2, 2, 2, 2, 3, 3, 4, 4, 4], priority=8)


def recover(t):
    k = key(t, (0, 0), (10, .04), (60, 1), (70, 1))
    a = hit(29); b = idle(0); p = {}
    for j in set(a) | set(b):
        if j.endswith('.fade') or j in ('cell', 'cell.move', 'cell.scale', 'c1', 'c2', 'c3', 'c4', 'c5', 'c1.move', 'c2.move', 'c3.move', 'c4.move', 'c5.move') or j[:3] in ('arm', 'for', 'han', 'thL', 'thR', 'shL', 'shR', 'ftL', 'ftR'): continue
        d = (1, 1, 1) if j.endswith('.scale') else (0, 0, 0); p[j] = tuple(x + (y - x) * k for x, y in zip(a.get(j, d), b.get(j, d)))
    stand(p, L=(14 * (1 - k), 30 * sn(math.pi * min(1, max(0, (t - 30) / 22))), -68 * (1 - k)), R_=(-30 * (1 - k), 30 * sn(math.pi * min(1, max(0, (t - 14) / 22))), 34 * (1 - k)))
    arm(p, 'R', kv(t, (0, (-290, 384, -250)), (16, (-296, 396, -240)), (40, (-300, 430, -160)), (66, WR), (70, WR)), pole=(-1, -.2, .7) if t < 50 else None)
    arm(p, 'L', kv(t, (0, (298, 326, 36)), (60, WL), (70, WL)), pole=(.6, -.25, 1))
    size = key(t, (0, LAND), (16, LAND), (46, 1.0), (70, 1.0))
    ring = kv(t, (0, SLAM_RING(1)), (14, (-300, 330, -300)), (30, (-340, 420, -290)), (46, (-350, 330, -300)), (60, RING + (0, 10, 0)), (70, RING))
    ax = kv(t, (0, (0, -1, 0)), (30, (-.2, -1, -.1)), (60, (0, -1, 0)), (70, (0, -1, 0)))
    if t < 62: flail(p, direction=(ring - R.world(p, 'haft', HAFT_END)), ring=ring, axis=ax, scale=size, yaw=45 * (1 - key(t, (0, 0), (20, 0), (56, 1))))
    else: rest_flail(p)
    return p


action('lockup_recover', recover, [4] * 16 + [6], priority=8)

# ------------------------------------------------------------------ death: a blow, the lock breaks, the prisoner gets out, the shell falls
BODYJ = ['pelvis', 'waist', 'chest', 'neck', 'head', 'jaw', 'padL', 'padR', 'armL', 'foreL', 'handL', 'armR', 'foreR', 'handR', 'tasL', 'tasR', 'flap1', 'flap2', 'cape1', 'cape2', 'cape3', 'thL', 'shL', 'ftL', 'thR', 'shR', 'ftR']


def death(t):
    jolt = key(t, (0, 0), (5, 1), (16, .55), (30, .7), (44, 0)); kneel = key(t, (0, 0), (36, 0), (50, .2), (72, 1), (78, .93), (86, 1))
    fall = key(t, (0, 0), (92, 0), (112, .16), (132, 1), (138, .95), (146, 1)); sway = sn(T * t / 26) * ss(t, 16, 30) * (1 - ss(t, 80, 96))
    p = {'pelvis.move': (10 * sway, -152 * kneel - 60 * fall, 26 * jolt + 40 * kneel - 20 * fall), 'pelvis': (14 * jolt - 72 * fall, 0, 3 * sway),
         'waist': (12 * jolt - 7 * kneel - 3 * fall, 4 * sway, 0), 'chest': (15 * jolt - 9 * kneel - 4 * fall, 0, 5 * sway + 4 * fall),
         'neck': (16 * jolt - 10 * kneel + 36 * fall, 0, 0), 'head': (22 * jolt - 14 * kneel + 30 * fall, -16 * fall, 6 * sway + 24 * fall),
         'jaw': (-36 * jolt - 12 * kneel - 10 * fall - 3, 0, 0), 'padL': (10 * jolt, 0, 10 * jolt + 12 * fall), 'padR': (10 * jolt, 0, -10 * jolt - 12 * fall)}
    # legs: the knees give and go to the floor, the shins lie back
    k2 = max(kneel, 0)
    stand(p)
    for n, q in (('L', 1), ('R', -1)):
        stood = [p['th' + n][0], p['sh' + n][0], p['ft' + n][0]]
        th = 34 if q > 0 else 24; pel = p['pelvis'][0]
        knl = [th - pel, -112 - th, 66]; lie = [-90 - pel, -3, 34]
        w = [a + (b - a) * k2 for a, b in zip(stood, knl)]; w = [a + (b - a) * fall for a, b in zip(w, lie)]
        p['th' + n] = (w[0], 0, q * 9 * k2); p['sh' + n] = (w[1], 0, 0); p['ft' + n] = (w[2], 0, 0)
    low = R.low(p, s, ['shL', 'shR', 'ftL', 'ftR', 'thL', 'thR'])
    if k2 > .02:
        x, u, b = p['pelvis.move']; p['pelvis.move'] = (x, u - (low - 3) * min(1, k2 * 2.5), b)
    ahead = -(1 - fall)
    arm(p, 'L', kv(t, (0, WL), (6, (340, 520, 30)), (30, (300, 420, -60)), (72, (300, 230, -110)), (96, (300, 210, -120)), (132, (330, 46, -330)), (170, (330, 44, -332))), pole=pm(t, 'L', (1, .2, .4), 999))
    arm(p, 'R', kv(t, (0, WR), (6, (-340, 540, 40)), (30, (-300, 430, -70)), (72, (-310, 250, -90)), (96, (-312, 230, -100)), (132, (-340, 64, -280)), (170, (-340, 62, -282))), pole=pm(t, 'R', (-1, .2, .4), 999))
    cloth(p, -4 * jolt + 16 * fall - 8 * kneel, -8 * jolt + 26 * fall - 20 * kneel, -12 * jolt + 30 * fall - 34 * kneel, 4 * sway, (34 * kneel - 20 * fall, 26 * kneel + 20 * fall))
    p['tasL'] = (p['thL'][0] * .4, 0, 0); p['tasR'] = (p['thR'][0] * .4, 0, 0)
    # the lock: rattles, breaks, drops
    g_ = ss(t, 30, 46); L_at = R.world(p, 'head', P('lock')); floor_at = V(96, 30, -330)
    if t < 30: p['lock'] = (26 * sn(T * t / 7) * ss(t, 6, 14), 0, 18 * sn(T * t / 9) * ss(t, 6, 14))
    else:
        at = L_at + (floor_at - L_at) * g_; at[1] = L_at[1] + (30 - L_at[1]) * min(1, ((t - 30) / 16) ** 2) + (26 * sn(math.pi * ss(t, 46, 60)))
        R.put(p, 'lock', at, (90 * g_, 40 * g_, 0))
    # the prisoner gets out: the fire stands up out of the cage, rises, thins and is gone
    out = ss(t, 40, 104); flare = 1 + .7 * ss(t, 4, 14) - .3 * ss(t, 26, 40)
    fire(p, t, flare, 2.2)
    for j, ph in (('flameA', 0.), ('flameB', 2.1)):
        base = R.world(p, 'head', P(j)); up = base + V(40 * sn(t / 9 + ph) * out, 330 * out, 30 * out)
        if out > 0:
            R.put(p, j, up, (0, 300 * out * (1 if ph else -1), 0)); sc = p[j + '.scale']; th = max(.04, 1 - .9 * ss(t, 70, 112)); p[j + '.scale'] = (sc[0] * th, sc[1] * (1 + .5 * out) * max(.04, 1 - .8 * ss(t, 88, 112)), sc[2] * th)
    p['fire.fade'] = ss(t, 76, 112)
    # the cell: the hand lets it go; it topples on to its side
    drop = ss(t, 60, 96)
    if t < 60:
        d = kv(t, (0, D0), (8, (-.9, -.3, .3)), (30, (-.4, -.9, .1)), (60, D0)); w = ss(t, 0, 10) * (1 - ss(t, 42, 58))
        flail(p, d, L0 + 40 * jolt, axis=np.array((0, -1., 0)) * (1 - w) + d / np.linalg.norm(d) * w)
    else:
        ring = kv(t, (60, RING + (0, 0, 0)), (78, (-400, 190, -200)), (96, (-300, 96, -200)), (170, (-300, 96, -200)))
        ax = (math.sin(math.radians(90 * drop)) * -1, -math.cos(math.radians(90 * drop)), 0)
        bounce = 30 * sn(math.pi * ss(t, 96, 110))
        flail(p, direction=ring - R.world(p, 'haft', HAFT_END), ring=ring + V(0, bounce, 0), axis=ax)
    if t >= 118:                                                                        # he lies: nothing under the floor
        low = R.low(p, s, ['pelvis', 'waist', 'chest', 'head', 'thL', 'thR', 'shL', 'shR'])
        x, u, b = p['pelvis.move']; p['pelvis.move'] = (x, u - (low - 2) * ss(t, 118, 132), b)
    lay(p, ['ftL']); lay(p, ['ftR']); lay(p, ['flap1', 'flap2']); lay(p, ['cape1', 'cape2', 'cape3'])
    return p


action('death', death, [3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 5, 5, 5, 5, 4, 4, 4, 3, 3, 3, 3, 4, 4, 4, 5, 6, 30], priority=10, loop_frames=1)
# the whole big attack in one piece, for filming it with its effects (a server plays the three parts)
K, holds, at = {}, [], 0
for n_ in ('lockup_warn', 'lockup_hit', 'lockup_recover'):
    k_, h_ = MADE[n_]; K.update({at + c: v for c, v in k_.items()}); holds += h_; at += sum(h_)
R.clip('lockup_full', at, K, False, holds, 'hold', priority=8)
print('walk reach', round(g.reach, 3)); R.write('clips')
