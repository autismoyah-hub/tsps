"""Skeleton and clips of the Knellkeeper."""
import math
import numpy as np
from osrskit.rig import Rig, gait, carriage, more, key, rot

S, T = math.sin, math.tau
K = 1.1                                                     # the feet stand this much wider than drawn


def rig():
    R = Rig('knellkeeper')
    J = R.joint
    J('pelvis', None, (0, 135, 20)); J('waist', 'pelvis', (0, 158, 9)); J('chest', 'waist', (0, 176, 2))
    J('bell', 'chest', (0, 228, 4)); J('neck', 'chest', (0, 214, -36)); J('head', 'neck', (0, 216, -54)); J('jaw', 'head', (0, 194, -68))
    J('tail1', 'pelvis', (0, 134, 46)); J('tail2', 'tail1', (0, 108, 74))
    for q, n in ((1, 'L'), (-1, 'R')):
        J('ear' + n, 'head', (q * 32, 232, -66))
        J('sh' + n, 'chest', (q * 66, 208, -18)); J('arm' + n, 'chest', (q * 68, 208, -18)); J('fore' + n, 'arm' + n, (q * 114, 154, -12)); J('hand' + n, 'fore' + n, (q * 128, 97, -43))
        J('thigh' + n, 'pelvis', (q * 42, 130, 18)); J('shin' + n, 'thigh' + n, (q * 55, 82, -24)); J('foot' + n, 'shin' + n, (q * 51, 39, 30))
    R.fade('body', [1]); R.fade('knell', [2])
    return R


FOOT = {n: (q * 55 * K, 2, -16 * K) for q, n in ((1, 'L'), (-1, 'R'))}
LEGS = [([f'thigh{n}', f'shin{n}', f'foot{n}'], FOOT[n], None, -1) for n in ('L', 'R')]
# the fist at rest: from the wrist to its middle
FIST = np.array((-3., -32, -19)); FL = float(np.linalg.norm(FIST)); D0 = FIST / FL
# the bell: the middle of its mouth, the way its crown points (17 degrees to the head), and the place on the lip where he strikes it, on his right and a little behind
TILT = math.radians(17); BAXIS = np.array((0, math.cos(TILT), -math.sin(TILT))); BACK = np.array((0, math.sin(TILT), math.cos(TILT))); O = np.array((0., 116, 26)); MOUTH = O - BAXIS * 8
def lip(deg, up=12, off=0.):
    a = math.radians(deg); return O + BAXIS * up + np.array((-1., 0, 0)) * math.cos(a) * (114 + off) + BACK * math.sin(a) * (99 + off)


def unit(v):
    v = np.array(v, float); return v / np.linalg.norm(v)


def turn_to(a, b):
    """Rotation matrix taking direction a to direction b."""
    a, b = unit(a), unit(b); v = np.cross(a, b); c = float(a @ b)
    K_ = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0)))
    return np.eye(3) + K_ + K_ @ K_ / max(1e-6, 1 + c)


def plant(R, p, offs=None, tips=None):
    """offs: {'L': (x, up, fwd)}: fwd is toward the head."""
    for leg, at, _, bend in LEGS:
        n = leg[0][-1]; x, u, f = (offs or {}).get(n, (0, 0, 0))
        R.plant(p, leg, at, (at[0] + x, at[1] + u, at[2] - f), bend, tip=(tips or {}).get(n, 0))
    return p


def carried(R, p, point, joint='chest'):
    M, t = R.frame(p, joint); return M @ np.array(point, float) + t


def hand_r(R, p, wrist, D, pole=None):
    """The clapper fist at world `wrist`, the clapper pointing along D."""
    R.reach(p, ('armR', 'foreR', 'handR'), wrist, pole)
    R.put(p, 'handR', R.world(p, 'handR'), turn_to(D0, D))
    R.share(p, 'armR', 'shR')


def hand_l(R, p, wrist, pole=None):
    R.reach(p, ('armL', 'foreL', 'handL'), wrist, pole)
    R.share(p, 'armL', 'shL')


def arms(R, p, dl=(0, 0, 0), dr=(0, 0, 0), D=None):
    """Both arms where they hang at rest, carried by the chest, plus offsets (x, up, back)."""
    hand_l(R, p, carried(R, p, R.J['handL']['pivot']) + np.array(dl, float))
    hand_r(R, p, carried(R, p, R.J['handR']['pivot']) + np.array(dr, float), D0 if D is None else D)
    return p


def bump(t, a, b, c, d):
    """0 before a, 1 from b to c, 0 after d."""
    return key(t, (a, 0.), (b, 1.), (c, 1.), (d, 0.))


def times(holds):
    return [sum(holds[:i]) for i in range(len(holds))]


def action(R, name, f, holds, **seq):
    R.clip(name, sum(holds), {t: f(t) for t in times(holds)}, hold=holds, ease='hold', **seq)


def animate(R, s):
    # ---------------- idle: it breathes, the bell settles on each breath, it cocks its head to listen and flicks an ear
    def idle(t):
        u = t / 96; br = S(T * u * 2); late = S(T * u * 2 - 1.1); listen = bump(t, 34, 44, 66, 76); swing = S(T * u * 2 - 1.9)
        p = {'pelvis.move': (4 * S(T * u), -4 - 4 * br, 0), 'chest.move': (0, 4.5 * br, 0), 'chest': (2.4 * br, 4 * S(T * u), 0),
             'bell': (2.8 * late, 0, 2.4 * S(T * u - .6)), 'neck': (-3 * br, 6 * S(T * u + 1), 0),
             'head': (3 * late - 7 * listen, 24 * listen - 6 * S(T * u), -13 * listen), 'jaw': (-5 - 5 * late - 8 * bump(t, 80, 84, 86, 92), 0, 0),
             'earL': (0, 0, 20 * bump(t, 52, 55, 56, 61) + 16 * bump(t, 62, 64, 65, 69) + 6 * listen), 'earR': (0, 0, -18 * bump(t, 18, 21, 23, 29) - 4 * listen),
             'tail1': (0, 16 * S(T * u), 0), 'tail2': (0, 24 * S(T * u - .9), 0)}
        plant(R, p)
        arms(R, p, dl=(3 * br, 5 * late, -5 * br), dr=(-2 * swing, 4 * late, 9 * swing), D=D0 + np.array((0, .07 * swing, .24 * swing)))
        return p
    R.sampled('idle', idle, 96, 4)

    # ---------------- walk: heavy two-legged stride, the clapper swung behind the leg's step, the bell rocking after the back
    CYC = 56
    base = carriage(LEGS, 255, 'biped', pelvis='pelvis', between=['waist'], chest='chest', neck=['neck'], head='head', tail=['tail1', 'tail2'], k=1.0, bob=.065, side=.075, low=.055, roll=7)
    g = gait(R, LEGS, CYC, 4.0, .62, 40, base, tip=28)

    def walk(t):
        p = g(t); u = t / CYC
        c = lambda lag: math.cos(T * (u - lag)); s2 = lambda lag: S(T * 2 * (u - lag))
        p['bell'] = (3 * s2(.12), 2.5 * c(.2), 4.5 * c(.22))
        p['bell.move'] = (0, 4 * s2(.2), 0)
        p['earL'] = (0, 0, -5 - 7 * s2(.18)); p['earR'] = (0, 0, 5 + 7 * s2(.18))
        p['jaw'] = (-5 - 4 * s2(.1), 0, 0)
        arms(R, p, dl=(3, 6 * abs(c(0)), 28 * c(0)), dr=(-4, 8 + 8 * abs(c(0)), -18 * c(.04)), D=D0 + np.array((0, -.03 + .08 * c(.1), .2 * c(.16))))
        return p
    R.sampled('walk', walk, CYC, 3)
    print('walk reach', round(g.reach, 3))

    # ---------------- attack: the clapper goes up behind the bell as the far knee lifts, then clapper, foot and chest come down together
    def attack(t):
        G, TOP, H, HELD, END = 13, 25, 30, 44, 70
        k = lambda *q: key(t, (0, 0.), *q, (END, 0.))
        kv = lambda *q: np.array(key(t, *q))
        p = {'pelvis.move': (k((G, 10), (TOP, 16), (H, -4), (HELD, -4)), k((G, -18), (TOP, -6), (H, -44), (H + 4, -38), (HELD, -38)), k((G, 10), (TOP, 20), (H, -48), (HELD, -46))),
             'pelvis': (k((TOP, 7), (H, -8), (HELD, -7)), k((TOP, -10), (H, 8), (HELD, 7)), 0),
             'waist': (k((G, -4), (TOP, 9), (H, -9), (HELD, -8)), k((TOP, -10), (H, 8), (HELD, 7)), 0),
             'chest': (k((G, -5), (TOP, 17), (H, -22), (H + 4, -18), (HELD, -19)), k((G, -16), (TOP, -24), (H, 18), (HELD, 15)), k((TOP, 8), (H, -7), (HELD, -6))),
             'neck': (k((TOP, -8), (H, 8), (HELD, 6)), k((TOP, 14), (H, -10), (HELD, -8)), 0),
             'head': (k((G, -6), (TOP, -10), (H, 24), (H + 4, 14), (HELD, 16)), k((TOP, 18), (H, -12), (HELD, -10)), k((TOP, -8), (H, 0))),
             'jaw': (k((G, -10), (TOP, -28), (H, -34), (H + 6, -20), (HELD, -12)), 0, 0),
             'earL': (0, 0, k((TOP, -10), (H, 16), (H + 6, -14), (HELD, -4))), 'earR': (0, 0, k((TOP, 10), (H, -16), (H + 6, 14), (HELD, 4))),
             'neck.move': (0, k((H, 4), (HELD, 4)), k((TOP, 6), (H, -26), (HELD, -24))),
             'bell': (k((G, 3), (TOP, -6), (H, 17), (H + 3, 7), (H + 8, 23), (H + 13, 14), (H + 18, 18), (HELD, 18)), k((H + 3, 4), (H + 9, -4), (H + 16, 2)), k((TOP, -5), (H + 3, 7), (H + 9, -5), (H + 15, 2))),
             'bell.move': (0, k((TOP, 4), (H, 5), (H + 3, -5), (H + 8, 8), (H + 14, 0)), k((H, 9), (HELD, 9))),
             'tail1': (k((TOP, -18), (H, 26), (H + 8, 10)), 0, 0), 'tail2': (k((TOP, -10), (H + 4, 30), (H + 12, 6)), 0, 0)}
        lf = key(t, (0, (0, 0, 0)), (G, (0, 4, 0)), (TOP, (8, 52, 20)), (H, (8, 0, 62)), (HELD, (8, 0, 62)), (HELD + 8, (6, 22, 34)), (HELD + 16, (0, 0, 0)), (END, (0, 0, 0)))
        rf = key(t, (0, (0, 0, 0)), (TOP, (-8, 0, -4)), (HELD, (-8, 0, -4)), (END, (0, 0, 0)))
        plant(R, p, {'L': lf, 'R': rf}, {'L': key(t, (0, 0), (TOP, -22), (H, 0), (END, 0)), 'R': key(t, (0, 0), (TOP, 0), (H, -6), (HELD, -6), (HELD + 14, 0), (END, 0))})
        w0 = carried(R, p, R.J['handR']['pivot'])
        wrist = kv((0, tuple(w0)), (G, (-225, 215, 5)), (TOP, (-200, 372, 5)), (H - 3, (-140, 340, -110)), (H, (-72, 74, -196)), (HELD, (-72, 74, -196)), (END - 8, tuple(w0)), (END, tuple(w0)))
        D = kv((0, tuple(D0)), (G, (-.82, -.15, .55)), (TOP, (-.45, .4, .8)), (H - 3, (.05, .9, -.4)), (H, (.1, -.6, -.8)), (HELD, (.1, -.6, -.8)), (END - 8, tuple(D0)), (END, tuple(D0)))
        pole = kv((0, (-.6, -.3, .7)), (TOP, (-1, 0, .3)), (H, (-1, .1, .5)), (END, (-.6, -.3, .7)))
        w = bump(t, 0, 8, HELD, END - 6)
        hand_r(R, p, wrist * 1.0, D, tuple(pole) if w > .5 else None)
        lo = R.low(p, s, ['handR'])                          # on the way back up the ball must not cut the floor
        if lo < 0: hand_r(R, p, wrist + (0, -lo, 0), D, tuple(pole) if w > .5 else None)
        l0 = carried(R, p, R.J['handL']['pivot'])
        left = kv((0, tuple(l0)), (G, (170, 190, -110)), (TOP, (128, 235, -175)), (H, (195, 150, 20)), (HELD, (190, 140, 20)), (END - 8, tuple(l0)), (END, tuple(l0)))
        hand_l(R, p, left)
        return p
    action(R, 'attack', attack, [3] * 8 + [3, 2] + [4, 4, 4, 4, 4] + [3] * 6, priority=6)

    # ---------------- special, the toll. He covers one ear, draws the fist far back, and strikes himself on the lip: the bell kicks out from under the fist and swings
    # on, less and less; his head rings after it, first fast, then he sways. 120 cycles, four ticks; the sound is at 36
    def toll(t):
        G, TOP, H, OFF, END = 14, 29, 36, 41, 120
        k = lambda *q: key(t, (0, 0.), *q, (END, 0.)); kv = lambda *q: np.array(key(t, *q))
        ring = lambda lag=0, per=17, die=27: 0. if t < H + lag else math.exp(-(t - H - lag) / die) * S(T * (t - H - lag) / per)
        head = lambda lag=2: ring(lag, 8.5, 20); daze = bump(t, 66, 78, 96, 114)
        p = {'pelvis.move': (k((G, 12), (TOP, 22), (H, 2), (OFF, 10), (62, 4)) + 5 * ring(1), k((G, -14), (TOP, -6), (H, -26), (OFF, -22), (70, -12), (96, -8)), k((TOP, 6), (H, -4), (OFF, -4))),
             'pelvis': (0, k((G, -8), (TOP, -14), (H, 7), (OFF, 6), (70, 0)), k((TOP, 4), (H, -4), (OFF, -4), (70, 0))),
             'waist': (k((TOP, 5), (H, -5), (OFF, -4), (70, -3)), k((G, -8), (TOP, -14), (H, 7), (OFF, 6), (70, 0)), k((TOP, 5), (H, -5), (OFF, -5), (70, 0)) + 2 * ring(2)),
             'chest': (k((TOP, 8), (H, -6), (OFF, -5), (70, -5)), k((G, -9), (TOP, -17), (H, 9), (OFF, 8), (70, 0)), k((TOP, 7), (H, -7), (OFF, -7), (70, 0)) + 4 * ring(2)),
             'neck': (k((TOP, -2), (H, -10), (OFF, -6), (56, 4), (80, -8)), k((TOP, 12), (H, -6), (56, 0)), 5 * head(3)),
             'head': (k((G, 2), (TOP, 6), (H - 1, -10), (H + 4, 16), (58, 12), (80, -6)) + 9 * S(T * t / 24) * daze, k((TOP, 18), (H, -4), (52, 0)) + 24 * head(2) + 15 * S(T * t / 24 + 1.5) * daze, 20 * head(4) + 16 * S(T * t / 24) * daze),
             'jaw': (k((TOP, -4), (H, 0), (H + 5, -40), (64, -34), (80, -14), (100, -10)) + 6 * head(3), 0, 0),
             'earL': (0, k((G, 26), (OFF, 28), (56, 6)), k((TOP, -6), (H, 10), (56, -14), (90, -16)) + 30 * head(4)), 'earR': (0, k((G, -10), (H, -24), (56, -4)), k((TOP, 6), (H, -10), (56, 14), (90, 16)) + 30 * head(5)),
             'bell': (6 * ring(3) + k((TOP, 3), (H, 0)), k((TOP, 3), (H, 0)) - 9 * ring(1), k((TOP, 5), (H, 0)) - 27 * ring(0)), 'bell.move': (9 * ring(0), 3 * abs(ring(2)), 0)}
        lf = key(t, (0, (0, 0, 0)), (G - 4, (0, 0, 0)), (G + 4, (12, 20, 2)), (TOP - 4, (20, 0, 4)), (84, (20, 0, 4)), (94, (10, 16, 2)), (104, (0, 0, 0)), (END, (0, 0, 0)))
        rf = key(t, (0, (0, 0, 0)), (TOP, (0, 0, 0)), (TOP + 4, (-10, 22, -4)), (H, (-22, 0, -6)), (98, (-22, 0, -6)), (107, (-10, 14, -2)), (END - 4, (0, 0, 0)), (END, (0, 0, 0)))
        plant(R, p, {'L': lf, 'R': rf})
        # the striking arm: out, back and high; then in one sweep onto the lip, the fist stays a moment with the bell, is thrown off by it and hangs
        w0 = carried(R, p, R.J['handR']['pivot']); sh = R.world(p, 'armR'); far = sh + unit((-.70, .42, .58)) * 137
        spot = carried(R, p, lip(24, 12, 20), 'bell'); want = unit(carried(R, p, lip(24, 12, -20), 'bell') - spot); want = unit(want + np.array((0, -.75, -.25))); at_ = spot - want * FL
        out = sh + unit((-.80, -.05, .35)) * 122
        wrist = kv((0, tuple(w0)), (G, tuple(sh + unit((-.8, -.25, .1)) * 128)), (TOP, tuple(far)), (H - 3, tuple(sh + unit((-.86, -.02, .5)) * 140)), (H, tuple(at_)), (OFF, tuple(at_)), (OFF + 9, tuple(out)), (76, tuple(w0 + np.array((-22., 4, 4)))), (104, tuple(w0)), (END, tuple(w0)))
        D = kv((0, tuple(D0)), (G, (-.8, -.5, -.2)), (TOP, (-.5, .55, .6)), (H - 3, (-.6, -.5, .5)), (H, tuple(want)), (OFF, tuple(want)), (OFF + 9, (-.7, -.6, .1)), (76, tuple(D0)), (END, tuple(D0)))
        hand_r(R, p, wrist, D, (-.55, .35, .75) if TOP - 8 < t < OFF + 8 else None)
        # the free hand lies over the ear until the worst is past
        l0 = carried(R, p, R.J['handL']['pivot']); M_, t_ = R.frame(p, 'head'); ear = M_ @ (np.array(R.J['earL']['pivot']) + np.array((66., 6, -20))) + t_
        w = bump(t, 2, 13, 60, 80); hand_l(R, p, l0 * (1 - w) + ear * w + np.array((40., -10, -20)) * S(math.pi * w), (1, -.15, -.35) if w > .25 else None)
        return p
    action(R, 'special', toll, [3] * 9 + [4, 3, 2] + [2] * 12 + [3] * 8 + [4] * 6 + [4, 4, 4], priority=6)

    # ---------------- defend: knocked back on its heels, the bell clanking behind its head
    def defend(t):
        END = 48
        k = lambda v, v2=None: key(t, (0, 0.), (6, v), (13, v * .85 if v2 is None else v2), (END, 0.))
        shake = 0. if t < 6 else math.exp(-(t - 6) / 13) * S(T * (t - 6) / 13)
        p = {'pelvis.move': (k(-7), k(-20), k(28)), 'pelvis': (k(5), k(-6), 0), 'waist': (k(7), k(-5), 0),
             'chest': (k(13), k(-12), k(-7)), 'neck': (k(2), k(-6), 0), 'head': (k(4, 2), k(-14), k(-18)), 'jaw': (k(-32), 0, 0),
             'earL': (0, 0, k(24)), 'earR': (0, 0, k(-24)),
             'bell': (5 * shake + k(4, 2), 6 * shake, 9 * shake), 'bell.move': (0, k(1), k(3)),
             'tail1': (k(-20), 12 * shake, 0), 'tail2': (k(-14), 18 * shake, 0)}
        plant(R, p)
        arms(R, p, dl=(k(30), k(36), k(12)), dr=(k(-26), k(30), k(20)))
        return p
    action(R, 'defend', defend, [3, 3, 3, 4] + [4] * 5 + [5] * 3, priority=5)

    death(R, s)


def death(R, s):
    """It reels, its knees go, it sprawls, and the bell slides off its shoulders and comes down over it with a clang."""
    HOLD = [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 3, 3, 2, 2, 3, 3, 3, 3, 3, 3, 4, 4, 5, 5, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 4]
    END = sum(HOLD)
    DROP, LAND = 44, 56
    piv = np.array(R.J['bell']['pivot'], float)

    def bellpose(centre, pitch, roll=0):
        """Stand the bell with the middle of its mouth at `centre`, leaning `pitch` from upright (+ lifts the front of the lip)."""
        M = rot(pitch + 17, 0, roll); return centre + M @ (piv - MOUTH), M

    def body(t):
        k = lambda *q: key(t, (0, 0.), *q)
        p = {'pelvis.move': (k((12, -4), (30, 10), (52, 16)), k((8, 6), (20, -12), (34, -62), (50, -102), (56, -96), (62, -108)), k((8, 14), (20, 30), (34, 14), (52, -4), (62, 0))),
             'pelvis': (k((8, 8), (30, 2), (52, -16), (62, -20)), k((30, 8)), k((34, -5), (52, -8))),
             'waist': (k((8, 12), (24, -2), (40, -18), (54, -26), (62, -28)), 0, 0),
             'chest': (k((8, 18), (20, 8), (34, -16), (48, -34), (56, -30), (64, -36)), k((12, -14), (30, 12), (52, 6)), k((30, -8), (54, 4))),
             'neck': (k((8, 16), (28, -6), (48, -4), (58, 26), (68, 30)), 0, 0),
             'head': (k((8, 24), (20, 16), (34, -20), (52, 16), (58, 36), (66, 24), (74, 30)), k((10, 16), (22, -18), (34, 12), (60, 26)), k((52, 0), (66, 16))),
             'jaw': (k((8, -40), (20, -36), (32, -14), (52, -26), (58, -6), (70, -18)), 0, 0),
             'earL': (0, k((60, 16)), k((8, 18), (30, -10), (56, 10), (60, 44), (72, 32))), 'earR': (0, k((60, -16)), k((8, -18), (30, 10), (56, -10), (60, -44), (72, -32))),
             'tail1': (k((20, -20), (40, 0), (56, -34)), k((60, 20)), 0), 'tail2': (k((30, -14), (58, -10)), k((66, 30)), 0)}
        lf = key(t, (0, (0, 0, 0)), (14, (0, 0, 0)), (20, (8, 26, -24)), (28, (14, 0, -44)), (44, (16, 0, -44)), (58, (52, 0, -108)), (END, (52, 0, -108)))
        rf = key(t, (0, (0, 0, 0)), (34, (0, 0, 0)), (44, (-18, 14, -30)), (58, (-50, 0, -112)), (END, (-50, 0, -112)))
        plant(R, p, {'L': lf, 'R': rf}, {'L': key(t, (0, 0), (40, -10), (58, -62), (END, -62)), 'R': key(t, (0, 0), (40, -10), (58, -62), (END, -62))})
        l0 = carried(R, p, R.J['handL']['pivot'])
        left = np.array(key(t, (0, tuple(l0)), (8, (185, 245, -30)), (22, (175, 190, -90)), (36, (130, 150, -150)), (50, (120, 30, -175)), (58, (172, 34, -150)), (66, (178, 22, -156)), (END, (178, 22, -156))))
        hand_l(R, p, left)
        r0 = carried(R, p, R.J['handR']['pivot'])
        right = np.array(key(t, (0, tuple(r0)), (8, (-195, 250, -20)), (22, (-200, 180, -40)), (36, (-175, 130, -100)), (50, (-182, 46, -112)), (62, (-184, 28, -118)), (END, (-184, 28, -118))))
        D = np.array(key(t, (0, tuple(D0)), (8, (-.6, .5, -.6)), (22, (-.7, -.2, -.6)), (36, (-.4, -.7, -.5)), (END, (-.4, -.7, -.5))))
        hand_r(R, p, right, D)
        off = {'L': list(lf), 'R': list(rf)}; tips = {n: key(t, (0, 0), (40, -10), (58, -62), (END, -62)) for n in 'LR'}
        for _ in range(3):                                   # nothing under the floor: hips, feet, neck and hands give way upward
            low = R.low(p, s, ['chest', 'waist', 'pelvis', 'thighL', 'thighR', 'shinL', 'shinR'])
            if low < 0: p['pelvis.move'] = (p['pelvis.move'][0], p['pelvis.move'][1] - low, p['pelvis.move'][2])
            for n in 'LR':
                lo = R.low(p, s, ['foot' + n])
                if lo < 0: off[n][1] -= lo
            plant(R, p, off, tips)
            for _ in range(20):
                if R.low(p, s, ['head', 'jaw']) >= 0: break
                p['neck'] = (p['neck'][0] + 2.5, *p['neck'][1:]); p['head'] = (p['head'][0] + 1.5, *p['head'][1:])
            lo = R.low(p, s, ['handL', 'foreL'])
            if lo < 0: left = left + (0, -lo, 0)
            hand_l(R, p, left)
            lo = R.low(p, s, ['handR', 'foreR'])
            if lo < 0: right = right + (0, -lo, 0)
            hand_r(R, p, right, D)
        return p

    def f(t):
        p = body(t)
        # the bell: it sits on the chest till DROP, then it tips up off the shoulders, falls upright and lands over the body
        if t >= DROP:
            start = body(DROP); M0, t0 = R.frame(start, 'bell'); c0 = M0 @ MOUTH + t0
            a0 = M0 @ BAXIS; p0 = math.degrees(math.atan2(a0[2], a0[1]))          # its lean from upright when it breaks free
            u = min(1., (t - DROP) / (LAND - DROP))
            land = np.array((4., 4, -66))
            c = c0 * (1 - u) + land * u
            c[1] = c0[1] + (land[1] - c0[1]) * u ** 2 + 42 * S(math.pi * u) * (1 - u)
            lean = p0 * (1 - u) + 13 * u
            if t > LAND:
                d = t - LAND; w = math.exp(-d / 17)
                lean = 13 - 12 * (1 - math.exp(-d / 9)) + 17 * w * S(T * d / 19)
                roll = 12 * w * S(T * d / 15)
                c = land + np.array((0, abs(14 * w * S(T * d / 19)), 0))
            else:
                roll = -10 * S(math.pi * u)
            at, M = bellpose(c, lean, roll)
            R.put(p, 'bell', at, M)
            low = R.low(p, s, ['bell'])
            if low < 1: R.put(p, 'bell', at + (0, 1 - low, 0), M)
        # it is gone under the bell; the bell stays a while, then goes too
        p['body.fade'] = key(t, (0, 0.), (LAND + 6, 0.), (LAND + 36, 1.), (END, 1.))
        p['knell.fade'] = key(t, (0, 0.), (END - 32, 0.), (END - 6, 1.), (END, 1.))
        return p
    action(R, 'death', f, HOLD, priority=10, precedence=1)
    print('death', END, 'cycles')
