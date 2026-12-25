"""How the Last Canary moves. He holds his breath: the throat strains behind the bars. When he lets go the wings fly open, the inside of them burns, and he screams."""
import math
import numpy as np
from osrskit.rig import key, gait, more, between, euler, carriage
import rigdef
from rigdef import QA, HOLD, root
S, C, PI, T = math.sin, math.cos, math.pi, math.tau
V = lambda *a: np.array(a, float)
unit = lambda v: V(*v) / np.linalg.norm(v)
SIDE = {'L': 1, 'R': -1}; LEGS = rigdef.LEGS; FOOT = {'L': V(86,0,24), 'R': V(-86,0,24)}
def bump(t, a, b, c, d): return 0. if t <= a or t >= d else key(t, (a, 0.), (b, 1.), (c, 1.), (d, 0.))
def damp(t, t0, per, life): return 0. if t < t0 else math.exp(-(t - t0) / life) * S(T * (t - t0) / per)
def turn(axis, deg):
    a = math.radians(deg); x = unit(axis); K = np.array(((0, -x[2], x[1]), (x[2], 0, -x[0]), (-x[1], x[0], 0))); return np.eye(3) + S(a) * K + (1 - C(a)) * K @ K
def frame(v, d): v = unit(v); d = V(*d); d = unit(d - v * (d @ v)); return np.stack((v, d, np.cross(v, d)), 1)
DIR = {(q, i): V(q * S(math.radians(a)), 0, -C(math.radians(a))) for q in (1, -1) for i, (a, _) in enumerate(QA)}
def animate(R, s):
    R.fade('body', [s.glows['body']]); R.fade('song', [s.glows['song']]); R.fade('lit', [s.glows['lit']]); BARS = {n: [f'q{i}{n}' for i in range(5)] for n in 'LR'}
    TAIL = ['t0', 't1', 't2']; TOP = {}
    def bars(p, n, out=0., swing=0., each=()):
        """the bars of one wing: out > 0 tips away from him, swing > 0 tips toward his front; each: {i: (out, swing)} more for one bar"""
        q = SIDE[n]; e = dict(each)
        for i in range(5):
            d = DIR[q, i]; side = np.cross(V(0, 1, 0), d); o, w = e.get(i, (0, 0)); p[f'q{i}{n}'] = tuple(float(x) for x in euler(turn(side, -(out + o)) @ turn(d, (swing + w) * q)))
        return p
    def spread(p, n, w, arm=((.80, .52, -.16), (.93, .34, -.12), (.96, .10, -.26)), fan=((.98, .10, -.2), (.88, -.38, -.12), (.68, -.70, -.06), (.42, -.90, .02), (.16, -.98, .1))):
        """the wing thrown open: its arm along `arm` in the world, the bars fanned out along `fan`, their inside to the front; w 0 shut .. 1 open"""
        q = SIDE[n]; o = {k: v for k, v in p.items()}; rest = [R.J[f'w{k}{n}']['pivot'] for k in (1, 2, 3)] + [tuple(V(*R.J[f'w3{n}']['pivot']) + V(-q * 88, -54, -77))]
        for k in (1, 2, 3): R.aim(o, f'w{k}{n}', V(*rest[k]) - V(*rest[k-1]), V(q * arm[k-1][0], *arm[k-1][1:]))
        for i in range(5): M = frame(V(q * fan[i][0], *fan[i][1:]), (0, .1, 1)) @ frame((0, -1, 0), DIR[q, i]).T; R.put(o, f'q{i}{n}', R.world(o, f'q{i}{n}'), M); o[f'q{i}{n}.move'] = (0, 0, 0)
        for k in (1, 2, 3): o[f'w{k}{n}.move'] = (0, 0, 0)
        J = [f'w{k}{n}' for k in (1, 2, 3)] + BARS[n]; b = between({j: p.get(j, (0, 0, 0)) for j in J}, {j: o[j] for j in J}, max(0, min(1, w))); p.update({j: b[j] for j in J}); return p
    def clear(p, gap=1, who='LR'):
        """the tips of the bars stay out of the floor: the arm lifts them"""
        for n in who:
            for _ in range(90):
                if R.low(p, s, BARS[n]) >= gap: break
                a = p.get('w1'+n, (0, 0, 0)); p['w1'+n] = (a[0], a[1], a[2] - SIDE[n] * 1.4)
        for _ in range(30):
            if R.low(p, s, TAIL) >= gap: break
            a = p.get('tail', (0, 0, 0)); p['tail'] = (a[0] - 2, a[1], a[2])
        return p
    def feet(p, off={}, tip={}):
        for l, f, _, b in LEGS: n = l[0][-1]; R.plant(p, l, f, tuple(V(*f) + V(*off.get(n, (0, 0, 0)))), b, tip=tip.get(n, 0.))
        return p
    def throat(p, k, tall=1.): p['sac.scale'] = (k, (1 + (k - 1) * .5) * tall, k); return p
    def action(name, f, holds, **kw):
        times = [sum(holds[:i]) for i in range(len(holds))]; K = {t: f(t) for t in times}; L = [(round(min(R.low(K[t], s, [j]) for j in R.J if j != 'sac')), t) for t in times]; print(name, sum(holds), 'lowest', min(L)); R.clip(name, sum(holds), K, hold=list(holds), ease='hold', **kw)
    J2 = lambda t, *q: key(t, *q, f=lambda z: min(1, z * 2))                      # a bird's head: there in half the time, then still

    # ---- idle: he does not breathe. The throat strains and trembles; one bar after the other lifts and drums on the floor
    def idle(t):
        u = t / 96; a = S(T * u); st = bump(t, 58, 70, 76, 90); tr = S(T * t / 8) * .008; y = J2(t, (0, 0.), (12, 0.), (16, 24.), (36, 24.), (40, -20.), (62, -20.), (68, 0.), (96, 0.))
        p = {'hip.move': (3 * a, -2 - 2 * S(T * u * 2), 0), 'chest': (2.5 * st, 0, 1.2 * a), 'neck': (1.5 * S(T * u * 2) + 5 * st, .3 * y, 0), 'head': (6 * st + J2(t, (0, 0.), (12, 0.), (16, -5.), (36, -5.), (40, 4.), (62, 4.), (68, 0.)), y, .35 * y)}
        throat(p, 1 + .02 * S(T * u * 2 - 1) + tr + .13 * st)
        drum = {i: 13 * bump(t, 22 + 7 * i, 26 + 7 * i, 27 + 7 * i, 30 + 7 * i) for i in range(4)}
        bars(p, 'L', 1.5 * S(T * u - 1) + 5 * st, 0, {i: (drum[i], 0) for i in drum}); bars(p, 'R', 1.5 * S(T * u - 1.6) + 5 * st, 0)
        p['tail'] = (3 * a, 3 * S(T * u - 1), 0); return clear(feet(p))
    R.sampled('idle', idle, 96, 4)

    # ---- walk: two legs inside a cage; he lifts it a hand's breadth and it sways round him, the bars late, the throat later
    CY = 60; base = carriage(LEGS, 420, 'biped', pelvis='hip', chest='chest', neck=['neck'], head=None, bob=.05, side=.06, roll=5, low=.03)
    def wbody(u):
        p = base(u); stay = S(2 * T * u + .5); p['head'] = (-3 * stay, 0, 0); p['neck.move'] = (0, 0, 13 * S(2 * T * u + 1.1)); p['tail'] = (6 * S(2 * T * u), 7 * S(T * u - .6), 0); return throat(p, 1 + .05 * S(2 * T * u - 1.3), 1 - .06 * S(2 * T * u - .4))
    g = gait(R, LEGS, CY, 4.0, .6, 54, wbody, tip=26)
    def walk(t):
        u = t / CY; p = g(t)
        for n in 'LR': q = SIDE[n]; p['w1'+n] = (3 * S(2 * T * u), 5 * S(T * u), -q * (4 + 2.5 * S(2 * T * u - .6))); bars(p, n, 4 + 5 * S(2 * T * u - 1.4), 11 * S(2 * T * u - .2 + .3), {i: (4 * S(T * u * 2 - 1.6 - .5 * i) + q * 5 * S(T * u - 1.2), 0) for i in range(5)})
        return clear(p, 6)
    R.sampled('walk', walk, CY, 3); print('walk reach', round(g.reach, 3))

    # ---- attack, the peck: he ducks into his cage and cocks his head; one wing opens, then the other, he rears over his heels with his bill wide; strikes down across to the floor with the wings
    # flung up behind him; tears loose with a twist, shakes till the bars rattle, and shuts himself in. 66 cycles, blow at 34
    def attack(t):
        k = lambda *q: key(t, (0, 0.), *q, (66, 0.)); st = idle(0); sh = damp(t, 47, 7, 9)
        p = {'hip.move': (k((9, 16), (19, -20), (28, -10), (34, 14), (46, 26), (56, -10)), k((9, -58), (19, -6), (28, 24), (34, -66), (40, -58), (47, -30), (56, -22)), k((9, 14), (19, 24), (28, 44), (34, -84), (40, -78), (47, -30), (56, 8))), 'hip': (k((9, -8), (19, 10), (28, 21), (34, -25), (40, -22), (47, 2), (56, 5)), k((9, 12), (19, -16), (28, -10), (34, 15), (47, -12), (56, 6)), k((9, 7), (19, -9), (34, 5), (47, -8), (56, 4))),
             'chest': (k((9, -10), (19, 8), (28, 17), (34, -27), (40, -24), (47, 9), (56, -5)), k((9, 10), (19, -14), (28, -4), (34, 13), (47, -16), (56, 7)), k((9, 6), (19, -8), (28, 5), (47, -9), (56, 5))),
             'neck': (k((9, -20), (19, 12), (28, 32), (34, -36), (40, -30), (47, 20), (56, -6)), k((9, 10), (19, -10), (34, 8), (47, -14)), 0), 'head': (k((9, 16), (19, -6), (28, -20), (34, 24), (40, 20), (47, -16), (56, 8)), k((9, -24), (19, 14), (28, 4), (34, -8), (47, 26)) + 16 * sh, k((9, 20), (19, -16), (34, 0), (47, 18)) + 14 * sh), 'neck.move': (0, k((9, -46), (28, 14), (34, -34), (40, -30), (52, 0)), k((9, 22), (28, 10), (34, -34), (40, -30), (52, 0))),
             'jaw': (k((17, -4), (27, -40), (34, 0), (41, 0), (48, -16), (57, 0)), 0, 0), 'tail': (k((9, -18), (28, 22), (34, -30), (40, -34), (50, 16), (58, -6)), k((19, 14), (34, -16), (47, 14)), 0)}
        p = more(st, p); throat(p, 1 + k((9, -.06), (28, .16), (34, -.14), (40, -.10), (56, .06)))
        W = {'L': k((8, 0), (19, .62), (27, .46), (34, .86), (40, .80), (50, .26), (58, 0)), 'R': k((13, 0), (22, .22), (29, .58), (34, .74), (40, .84), (48, .44), (59, 0))}
        for n in 'LR':
            q = SIDE[n]; d = 7 * damp(t, 47, 6, 9); bars(p, n, k((9, -13), (19, 8), (34, 14), (47, 8), (57, -8)) + d, k((9, 10), (28, 12), (34, -16), (47, 8)), {i: (3 * damp(t, 47 + i, 6, 9), 0) for i in range(5)}); up = k((28, 0), (34, 1), (40, 1), (52, 0))
            mix = lambda A, B: tuple(tuple(float(x + (y - x) * up) for x, y in zip(a, b)) for a, b in zip(A, B))
            spread(p, n, W[n], mix(((.76, .56, -.10), (.84, .44, -.20), (.70, .16, -.55)), ((.46, .74, .48), (.30, .62, .72), (.10, .34, .93))), mix(((.50, .0, -.86), (.74, -.26, -.60), (.80, -.50, -.20), (.66, -.72, .16), (.40, -.88, .26)), ((.16, .66, .74), (.26, .36, .90), (.34, .06, .94), (.34, -.26, .90), (.22, -.58, .78))))
        fl = k((9, 0), (17, 1), (46, 1), (54, 0)); fr = k((30, 0), (35, 1), (50, 1), (59, 0))
        return clear(feet(p, {'L': (8 * fl, 40 * (bump(t, 9, 13, 13, 17) + bump(t, 46, 50, 50, 54)), 46 * k((9, 0), (17, 1), (30, 1), (35, -.7), (46, -.7), (54, 0))), 'R': (-6 * fr, 50 * (bump(t, 30, 33, 33, 36) + bump(t, 50, 54, 54, 59)), -74 * fr)}))
    action('attack', attack, [3, 3, 3, 3, 3, 4, 4, 4, 2, 2, 3, 3, 3, 3, 3, 3, 3, 4, 3, 3, 4], priority=6)

    # ---- attack2, the cage: he drops his shoulder and turns his side to you; one wing goes up with all its bars, then the other over it, he stands on his toes; both come down, the first a beat ahead,
    # and are set round what stands before him; he looks in from one side and the other, tears the bars out of the floor one wing after the other. 76 cycles, blow at 38
    def cage(t):
        k = lambda *q: key(t, (0, 0.), *q, (76, 0.)); st = idle(0)
        p = more(st, {'hip.move': (k((11, 24), (22, -8), (32, -16), (38, 8), (48, -12), (58, 14)), k((11, -56), (22, -2), (32, 32), (38, -50), (46, -36), (54, -44), (64, -14)), k((11, 22), (22, 26), (32, 30), (38, -92), (46, -82), (56, -54), (66, 6))), 'hip': (k((11, -7), (22, 8), (32, 15), (38, -20), (46, -14), (58, 3)), k((11, 16), (22, -10), (32, -15), (38, 9), (48, -9), (58, 8)), k((11, 8), (22, -8), (32, 4), (48, -6), (58, 5))),
             'chest': (k((11, -10), (22, 6), (32, 18), (38, -25), (46, -18), (58, 5)), k((11, 13), (22, -16), (32, -6), (38, 10), (48, -14), (58, 10)), k((11, 9), (22, -11), (32, 6), (48, -8), (58, 6))), 'neck': (k((11, -10), (22, 8), (32, 20), (38, 2), (48, -10), (60, 6)), k((11, -8), (32, 8), (46, 12), (56, -12)), 0),
             'head': (k((11, 8), (32, -8), (38, 12), (46, -14), (54, -10), (62, 4)), k((11, -20), (22, 12), (38, 0), (46, 26), (55, -26), (64, 0)), k((11, 12), (22, -8), (46, 16), (55, -16), (64, 0))), 'jaw': (k((22, -10), (32, -30), (38, -2), (50, -12), (60, 0)), 0, 0), 'tail': (k((11, -16), (32, 22), (38, -30), (48, -14), (60, 8)), k((22, 12), (38, -12), (56, 10)), 0)})
        throat(p, 1 + k((11, -.05), (32, .16), (38, -.10), (50, .03)))
        W = {'L': k((9, .12), (22, .92), (31, 1), (36, .05), (38, 0)), 'R': k((14, .05), (26, .55), (33, 1), (39, .04), (41, 0))}; G = {'L': k((34, 0), (38, 1), (50, 1), (58, 0)), 'R': k((36, 0), (41, 1), (57, 1), (66, 0))}
        for n in 'LR':
            q = SIDE[n]; g_ = G[n]; tug = bump(t, *((50, 54, 55, 60) if n == 'L' else (57, 61, 62, 67))); p['w1'+n] = (30 * g_, -q * 26 * g_, -q * 12 * tug); bars(p, n, k((11, -8)) - 10 * g_ + 15 * tug, 22 * g_ - 8 * tug, {i: (3 * damp(t, 38 + i, 6, 8), 0) for i in range(5)})
            spread(p, n, W[n], ((.80, .58, -.14), (.74, .56, -.38), (.36, .42, -.83)), ((.12, -.22, -.95), (.44, -.26, -.86), (.80, -.26, -.50), (.95, -.26, .0), (.86, -.30, .40)))
        f, f2 = k((33, 0), (38, 1), (52, 1), (60, 0)), k((8, 0), (15, 1), (33, 1), (39, -.5), (60, -.5), (67, 0))
        return clear(feet(p, {'L': (6 * f, 40 * (bump(t, 33, 35, 36, 38) + bump(t, 52, 56, 56, 60)), -66 * f), 'R': (-6 * f, 34 * (bump(t, 8, 11, 12, 15) + bump(t, 34, 36, 37, 39) + bump(t, 60, 63, 63, 67)), 40 * f2)}))
    action('attack2', cage, [4, 4, 3, 4, 4, 4, 4, 3, 3, 3, 2, 2, 3, 3, 3, 4, 3, 3, 3, 4, 3, 3, 4], priority=6)

    # ---- the song, the warning (four ticks): silence. The bars draw shut, he sinks; three times the throat swells and forces them apart, and lights up from inside
    def heave(t): return sum(h * key(t, (a, 0.), (a + 12, 1.)) for a, h in ((14, .20), (46, .22), (78, .24)))
    def warn(t):
        e = key(t, (0, 0.), (12, 1.)); hv = heave(t); tr = S(T * t / 5) * key(t, (0, 0.), (30, .25), (112, 1.)); up = key(t, (0, 0.), (60, .3), (108, 1.)); push = sum(bump(t, a + 2, a + 12, a + 15, a + 30) for a in (14, 46, 78))
        p = {'hip.move': (1.5 * tr, -46 * e - 10 * push + 10 * up, 14 * up), 'hip': (5 * up, 0, 0), 'chest': (9 * up + 2 * push, 0, 1.2 * tr), 'neck': (-10 * e + 24 * up, 0, 0), 'head': (-10 * e + 30 * up, 3 * tr, 3 * tr), 'jaw': (0, 0, 0), 'neck.move': (0, -16 * e + 22 * up, 0), 'tail': (-8 * e + 5 * push, 0, 0)}
        throat(p, 1 - .06 * e + hv * 1.0 + .014 * tr)
        for n in 'LR': q = SIDE[n]; p['w1'+n] = (0, 0, -q * (3 * e + 10 * up)); bars(p, n, -15 * e + 11 * push + 20 * up + 1.4 * tr, 7 * e - 3 * up, {i: (1.6 * S(T * t / 5 + i), 0) for i in range(5)})
        p['lit.fade'] = -min(1., .10 * key(t, (14, 0.), (24, 1.)) + .28 * key(t, (46, 0.), (58, 1.)) + .5 * key(t, (78, 0.), (92, 1.)) + .12 * key(t, (104, 0.), (118, 1.)))
        return clear(feet(p, {n: (SIDE[n] * 20 * e, 0, 0) for n in 'LR'}))
    # only the throat may light before he sings: the inside of the wings is still shut away, seen as slits of light between the bars
    action('song_warning', warn, [4] * 30, priority=7)

    # ---- the song, from the damage tick: everything flies open at once; 44 cycles of scream; the throat runs empty; then he gathers his bars round him again
    def song(t):
        END = 90; k = lambda *q: key(t, *q); op = k((0, 0.), (4, 1.12), (10, 1.), (46, .94), (74, 0.), (END, 0.)); tr = S(T * t / 4) * k((0, 0.), (5, 1.), (44, .7), (52, 0.)); fw = k((0, 0.), (5, 1.), (44, .85), (70, 0.), (END, 0.)); w0 = warn(119.9) if t < 1 else None
        if w0: return w0
        p = {'hip.move': (2 * tr, k((0, -36.), (5, 14.), (12, 0.), (44, -8.), (66, -14.), (END, 0.)), k((0, 14.), (5, -30.), (44, -22.), (70, 0.))), 'hip': (k((0, 5.), (5, -9.), (44, -7.), (70, 0.)), 0, 0), 'chest': (k((0, 9.), (5, -13.), (44, -10.), (70, 2.), (END, 0.)), 0, 1.5 * tr), 'neck': (k((0, 14.), (5, -20.), (44, -16.), (70, 4.), (END, 0.)), 2 * tr, 0), 'neck.move': (0, k((0, 6.), (5, 16.), (44, 8.), (70, 0.)), -22 * fw), 'head': (k((0, 20.), (5, 26.), (44, 20.), (56, -14.), (74, 4.), (END, 0.)), 3 * tr, 2 * tr),
             'jaw': (k((0, 0.), (4, -46.), (44, -40.), (54, -6.), (62, 0.)) + 4 * tr, 0, 0), 'tail': (k((0, 0.), (5, 44.), (44, 36.), (72, 0.)), 0, 0)}
        throat(p, k((0, 1.6), (6, 1.42), (44, .62), (54, .60), (74, .94), (END, 1.)) + .03 * tr, k((0, 1.), (44, .8), (74, 1.)))
        # one wing before the other, and he beats them while he screams
        for n in 'LR': late_ = max(0., t - (0. if n == 'L' else 5.)); beat = key(t, (0, 0.), (12, 0.), (18, 1.), (44, 1.), (54, 0.), (END, 0.)) * (.5 - .5 * C(T * (t - 12) / 17 + (0 if n == 'L' else 1.1))); op_ = key(late_, (0, 0.), (4, 1.12), (10, 1.), (46, .94), (74, 0.), (END, 0.)) * (1 - .34 * beat); p['w1'+n] = (0, 0, 0); bars(p, n, k((0, 4.), (60, 12.), (74, 8.), (END, 0.))); spread(p, n, op_); [p.__setitem__(j, tuple(V(*p[j]) + V(0, 0, 2.2 * tr * SIDE[n]))) for j in BARS[n]]
        p['song.fade'] = -k((0, .6), (4, 1.), (46, 1.), (58, .5), (68, 0.), (END, 0.)); p['lit.fade'] = -k((0, 1.), (36, 1.), (52, .3), (60, 0.), (END, 0.)); return clear(feet(p, {n: (SIDE[n] * k((0, 20.), (60, 20.), (78, 0.)), 0, 0) for n in 'LR'}))
    action('song', song, [2, 2, 2, 2, 3, 3, 3, 3] + [3] * 9 + [4] * 10 + [3], priority=7)

    # ---- being hit: he draws his head down into the cage and the bars slam shut round it. 48 cycles
    def defend(t):
        k = lambda v, w=None: key(t, (0, 0.), (5, v), (15, v * .9 if w is None else w), (48, 0.)); j = damp(t, 5, 8, 9)
        p = {'hip.move': (0, k(-40), k(16)), 'hip': (k(5), 0, 0), 'chest': (k(-4), 5 * j, 4 * j), 'neck.move': (0, k(-86), k(34)), 'neck': (k(-6), 0, 0), 'head': (k(-8), 9 * j, 7 * j), 'tail': (k(-12), 0, 0)}; throat(p, 1 + k(-.12), 1)
        for n in 'LR': bars(p, n, k(-17) + 5 * j, k(8), {i: (3 * damp(t, 5 + i, 7, 8), 0) for i in range(5)})
        return clear(feet(p))
    action('defend', defend, [2, 3, 3, 3, 4] + [4] * 6 + [3, 3, 3], priority=5)

    # ---- death: he opens his bill for the song and only air comes; the throat runs empty; the legs go; the hoop comes down round him and the bars fall open one after another, like a hand
    HD = [3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4, 5, 6, 8, 8, 8] + [4] * 9 + [6]; END = sum(HD)
    def death(t):
        k = lambda *q: key(t, (0, 0.), *q); go = lambda a, b: key(t, (a, 0.), (b, 1.), f=lambda z: z * z); sink = go(48, 66); reb = S(PI * max(0, min(1, (t - 66) / 9))); gasp = bump(t, 10, 20, 36, 48); tr = S(T * t / 5) * gasp
        p = {'hip.move': (0, k((8, 14), (20, 4), (46, -26)) * (1 - sink) + (-190 + 9 * reb) * sink, k((8, 26), (24, 6), (48, 0)) - 10 * sink), 'hip': (k((8, 9), (24, 3)) * (1 - sink) - 12 * sink, 0, 5 * sink), 'chest': (k((8, 13), (22, 8), (46, -6)) * (1 - sink) - 20 * sink, 0, 1.5 * tr + 4 * sink), 'neck': (k((8, 18), (22, 12), (46, -20)) * (1 - sink) - 52 * go(52, 72), 0, 0), 'neck.move': (0, -10 * sink, -16 * sink),
             'head': (k((8, 20), (22, 26), (46, -8)) * (1 - sink) + 30 * go(52, 72) + 8 * reb, 2 * tr + 24 * go(70, 86), 38 * go(66, 84)), 'jaw': (k((8, -20), (14, -44), (40, -40), (48, -10), (72, -18), (86, -26)), 0, 0), 'tail': (-56 * sink, 0, 0)}
        throat(p, k((0, 1.), (8, 1.22), (14, 1.2), (44, .58), (66, .46)) if t > 0 else 1., k((0, 1.), (44, .8), (66, .55)) if t > 0 else 1.)
        for n in 'LR':
            q = SIDE[n]; bars(p, n, k((8, 14), (24, -4), (46, 6)) + 2 * tr); p['w1'+n] = (0, 0, -q * k((8, 8), (24, 0), (46, -3)))
            if sink > 0:
                o = {a: b for a, b in p.items()}; lie = {}
                rest = [R.J[f'w{k_}{n}']['pivot'] for k_ in (1, 2, 3)] + [tuple(V(*R.J[f'w3{n}']['pivot']) + V(-q * 88, -54, -77))]
                for k_, v in ((1, (.82, -.30, -.05)), (2, (.55, -.04, -.82)), (3, (.0, -.03, -1.))): R.aim(o, f'w{k_}{n}', V(*rest[k_]) - V(*rest[k_-1]), V(q * v[0], *v[1:]))
                p.update(between({f'w{k_}{n}': p.get(f'w{k_}{n}', (0, 0, 0)) for k_ in (1, 2, 3)}, {f'w{k_}{n}': o[f'w{k_}{n}'] for k_ in (1, 2, 3)}, sink))
                for i, (vx, vz) in enumerate(((.42, -.90), (.86, -.50), (.99, .06), (.80, .60), (.42, .90))):
                    a0 = 60 + (2, 5, 9, 14, 7)[i] + (3 if q < 0 else 0); w = key(t, (a0, 0.), (a0 + 15, 1.), f=lambda z: z * z) - .07 * S(PI * max(0, min(1, (t - a0 - 15) / 8))); nm = f'q{i}{n}'; o2 = dict(p); y = R.world(p, nm)[1]
                    L = 470 * QA[i][1]; dz = -min(.6, max(0, (y - 12)) / L); M = frame((q * vx, dz, vz), (0, 1, 0)) @ frame((0, -1, 0), DIR[q, i]).T; R.put(o2, nm, R.world(p, nm), M); b = between({nm: p[nm]}, {nm: o2[nm]}, max(0, w)); p[nm] = b[nm]
        off = {'L': (70 * sink, 0, -110 * sink), 'R': (-80 * sink, 0, -60 * sink)}; feet(p, off)
        for _ in range(60):
            lo = R.low(p, s, ['hip', 'chest'])
            if lo >= 0: break
            x = p['hip.move']; p['hip.move'] = (x[0], x[1] - lo + 1, x[2])
        feet(p, off)
        for n in 'LR':
            for _ in range(14):
                if R.low(p, s, ['S'+n, 'T'+n]) >= -2: break
                o = off[n]; off[n] = (o[0] + SIDE[n] * 6, o[1] + 5, o[2] - 8); feet(p, off)
        for _ in range(40):
            if R.low(p, s, ['head', 'jaw']) >= 0: break
            a = p['neck']; p['neck'] = (a[0] + 2, a[1], a[2])
        for n in 'LR':
            for i in range(5):
                for _ in range(24):
                    if R.low(p, s, [f'q{i}{n}']) >= -1: break
                    nm = f'q{i}{n}'; M = R.frame(p, nm)[0]; q = SIDE[n]; d = M @ V(0, -1, 0); ax = np.cross(d, V(0, 1, 0)); R.put(p, nm, R.world(p, nm), turn(ax, 2.5) @ M); p[nm + '.move'] = (0, 0, 0)
        for _ in range(40):
            if R.low(p, s, TAIL) >= 0: break
            a = p['tail']; p['tail'] = (a[0] - 3, a[1], a[2])
        p['song.fade'] = 0; p['body.fade'] = key(t, (0, 0.), (END - 40, 0.), (END - 8, 1.)); return p
    action('death', death, HD, priority=10, loop_frames=1)
