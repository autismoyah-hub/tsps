"""How Rimeglass moves: an old tortoise. He bites, stamps, draws in his head, falls. One thing is his own: he lies down over the light in him, and it comes on in his windows, one row after another."""
import math, os
import numpy as np
from osrskit.rig import key, gait, more
import rigdef
from rigdef import LEGS, FEET
S, C, PI, T = math.sin, math.cos, math.pi, math.tau
V = lambda *a: np.array(a, float); NECK = ['neck1', 'neck2', 'neck3', 'head']
def bump(t, a, b, c, d): return 0. if t <= a or t >= d else key(t, (a, 0.), (b, 1.), (c, 1.), (d, 0.))
def damp(t, t0, per, life): return 0. if t < t0 else math.exp(-(t - t0) / life) * S(T * (t - t0) / per)
def animate(R, s):
    for g in s.glows: R.fade(g, [s.glows[g]])
    def light(p, *w):
        """the four rows of windows from behind forward: how far each is lit"""
        for g, x in zip((3, 2, 1, 0), w): p[f'l{g}.fade'] = -max(0., min(1., x))
        return p
    def neck(p, out=0., up=0., yaw=0., nod=0., roll=0., arch=0.):
        """out: how far the head is put forward (units, minus: drawn in under the shell); up: degrees the neck lifts; the head stays level but for nod"""
        p['neck1.move'] = (0, 0, -out * .45); p['neck2.move'] = (0, 0, -out * .30); p['neck3.move'] = (0, 0, -out * .25)
        p['neck1'] = (up * .5 + arch, yaw * .3, 0); p['neck2'] = (up * .3 - arch * .3, yaw * .35, roll * .3); p['neck3'] = (up * .2 - arch * .9, yaw * .35, roll * .3); p['head'] = (-up * .8 + nod - arch * .2, yaw * .3, roll * .5); return p
    LONG = {l[0]: math.dist(R.J[l[0]]['pivot'], R.J[l[1]]['pivot']) + math.dist(R.J[l[1]]['pivot'], R.J[l[2]]['pivot']) for l, *_ in LEGS}
    def near(p, l, at):
        """a foot in the air goes no further from the hip than the leg is long"""
        A = R.world(p, l[0]); d = V(*at) - A; n = np.linalg.norm(d); m = .985 * LONG[l[0]]; return tuple(A + d * min(1., m / n))
    def feet(p, off={}, but=()):
        """feet stand where they rest, moved by off[n] = (x, up, back, toes). What stands must reach: the shell comes to it (no leg is drawn longer than it is); what is in the air is kept near. but: feet that are put elsewhere"""
        L_ = []
        for l, f, _, b in LEGS:
            n = l[0][:2]
            if n in but: continue
            o = tuple(off.get(n, ())) + (0,) * 4; L_.append((l, V(*R.J[l[2]]['pivot']) + V(*o[:3]), o, b))
        for _ in range(40):
            g = [(at - R.world(p, l[0]), LONG[l[0]]) for l, at, o, b in L_ if o[1] < 16]; g = [(d, np.linalg.norm(d) - .985 * m) for d, m in g]; g = [(d / np.linalg.norm(d), x) for d, x in g if x > .5]
            if not g: break
            v = sum(d * x for d, x in g); x_ = p.get('shell.move', (0, 0, 0)); p['shell.move'] = tuple(a + .6 * c for a, c in zip(x_, v))
        for _ in range(60):                                                     # but not into the floor
            if R.low(p, s, ['shell']) >= -1: break
            x_ = p['shell.move']; p['shell.move'] = (x_[0], x_[1] + 3, x_[2])
        for l, at, o, b in L_:
            if o[1] < 16:                                                       # what still stands too far out is drawn in over the floor
                A = R.world(p, l[0]); d = V(*at) - A; h_ = math.hypot(d[0], d[2]); m = math.sqrt(max(0., (.985 * LONG[l[0]]) ** 2 - d[1] ** 2)); g = min(1., m / max(1., h_)); at = V(A[0] + d[0] * g, at[1], A[2] + d[2] * g)
            at = near(p, l, at); R.reach(p, l, at, b); R.put(p, l[2], at, (o[3], 0, 0)); p[l[2] + '.move'] = (0, 0, 0)
        for _ in range(24):                                                     # the tail trails on the floor, not in it
            if R.low(p, s, ['tail1', 'tail2']) >= 0: break
            x = p.get('tail1', (0, 0, 0)); p['tail1'] = (x[0] - 3, x[1], x[2])
        return p
    def rest(p, on=1):
        """the shell and the head may touch the floor, not go into it"""
        for _ in range(80):
            if R.low(p, s, ['shell']) >= on: break
            x = p['shell.move']; p['shell.move'] = (x[0], x[1] + 2, x[2])
        for _ in range(60):
            if R.low(p, s, ['head', 'jaw', 'neck3']) >= on: break
            a = p['neck1']; p['neck1'] = (a[0] + 1.5, a[1], a[2])
        return p
    def step(t, a, b, d, up=34, toe=-14):
        """a foot goes by d between a and b"""
        w = key(t, (a, 0.), (b, 1.)); m = (a + b) / 2; h = bump(t, a, m, m, b); return V(d[0] * w, up * h, d[1] * w, toe * h)
    # ---- idle: breath lifts the shell a little; he looks about, slowly, and blinks a long neck to one side
    def idle(t):
        u = t / 132; b = S(T * u * 2); b1 = S(T * u * 2 - 1.); y = key(t, (0, 0.), (26, 0.), (44, 13.), (70, 13.), (92, -9.), (112, -9.), (132, 0.))
        p = {'shell.move': (3 * S(T * u), -5 - 5 * b, 0), 'shell': (.7 * b1, 0, .8 * S(T * u - .6)), 'jaw': (-2 - 1.6 * b1, 0, 0), 'tail1': (0, 6 * S(T * u - 1), 0), 'tail2': (0, 7 * S(T * u - 1.7), 0)}
        return feet(neck(p, 7 * b1 + 12 * bump(t, 30, 46, 66, 84), 3 * S(T * u * 2 - 1.6) + 7 * bump(t, 76, 94, 108, 128), y, 1.5 * b, .25 * y))
    R.sampled('idle', idle, 132, 6)
    if os.environ.get('PET'):                                                   # for his pet (../pet/build.py) and nothing else: the stand, and once in it the light comes on in him, row by row, and goes
        lit = lambda t, x, y: key(t, (x, 0.), (x + 10, 1.), (y, 1.), (y + 16, 0.)); R.clips.clear(); R.sampled('petidle', lambda t: light(idle(t), *[lit(t % 132, x, y) for x, y in ((16, 86), (30, 93), (44, 100), (58, 107))]), 132, 6); return
    # ---- walk: a load on four pillars: it rolls over the foot that stands, dips as a foot comes down, and the head goes out and in against it
    CY = 72
    def body(u):
        a, b = S(T * (u - .06)), S(2 * T * (u - .10))
        p = {'shell.move': (15 * a, -10 + 6 * b, 6 * S(2 * T * (u - .3))), 'shell': (2.2 * S(2 * T * (u - .22)), 4.5 * S(T * (u - .20)), -4.2 * a), 'jaw': (-3, 0, 0), 'tail1': (0, 13 * S(T * (u - .3)), 0), 'tail2': (0, 14 * S(T * (u - .42)), 0)}
        return neck(p, 14 * S(2 * T * (u - .34)), 4 + 4.5 * S(2 * T * (u - .4)), -9 * S(T * (u - .28)), 4 * S(2 * T * (u - .5)), 4 * a)
    g = gait(R, LEGS, CY, 4.0, .64, 44, body, tip=16); R.sampled('walk', g, CY, 4); print('walk reach', round(g.reach, 3))
    def action(name, f, holds, **kw):
        ts = [sum(holds[:i]) for i in range(len(holds))]; K = {t: f(t) for t in ts}; print(name, sum(holds), 'lowest', min((round(R.low(K[t], s, ['shell', 'head', 'jaw', 'neck3', 'FL2', 'FR2', 'HL2', 'HR2'])), t) for t in ts)); R.clip(name, sum(holds), K, hold=list(holds), ease='hold', **kw)
    # ---- attack, fourth drawing: ONE FORE LEG STRIKES. The whole of a real blow lies under it (the Maxilla beast's swipe: head and paw go up and away to one side, then across and past the mark), but the shell hardly
    # turns: what goes is the leg, the neck the other way about, and the tail. The right fore foot steps out first and carries him; the left goes up beside his head, hangs there (22 to 32), comes down across at 36,
    # rakes back over the floor to 52, and he gathers his feet one by one. 72 cycles
    from osrskit.rig import strike
    SW = strike(R, LEGS, 330, 'swipe', length=72, hit=36, side=-1, pelvis='shell', chest=None, stand=idle(0), neck=['neck1', 'neck2', 'neck3'], head='head', tail=['tail1', 'tail2'], skin=s, k=.45, turn=.36, nod=1.)
    PAW, HIP = V(*R.J['FL2']['pivot']), V(*R.J['FL0']['pivot'])
    def attack(t):
        k = lambda *q: key(t, (0, 0.), *q, (72, 0.)); far = dict(R.far); p = {j: tuple(x) if isinstance(x, (tuple, list, np.ndarray)) else x for j, x in SW(t).items()}; R.far = far
        for l, *_ in LEGS:
            for j in l: p.pop(j, None); p.pop(j + '.move', None)
        w = lambda *q: key(t, *q)
        p = more(p, {'shell.move': (k((10, -30), (24, -40), (32, -38), (37, 14), (52, 24)), k((10, -34), (22, 6), (32, 10), (37, -40), (46, -58), (54, -40), (63, -12)), k((10, 30), (24, 20), (32, 14), (37, -76), (46, -80), (54, -44), (63, -6))), 'shell': (k((10, -4), (24, 6), (32, 7), (37, -9), (47, -11), (58, 3)), 0, k((10, 6), (24, 12), (32, 12), (38, -10), (50, -8), (63, 2))),
                     'jaw': (key(t, (0, 0), (14, -10), (24, -36), (34, -44), (38, -4), (47, -10), (56, -26), (72, 0)), 0, 0)})
        q = neck({}, k((9, -46), (22, -70), (32, -62), (38, 40), (47, 34), (56, 4), (64, -8)), k((9, -8), (22, 22), (32, 26), (38, -15), (47, -12), (56, 12), (65, 4)), k((9, -12), (22, -30), (32, -34), (39, 30), (47, 24), (56, -8), (65, -4)), k((22, -8), (38, 4), (52, 0)), k((22, -16), (32, -20), (40, 16), (52, 4)), k((10, 8), (24, 20), (38, 0), (56, 16)))
        for j, v in q.items(): p[j] = tuple(a + b for a, b in zip(p.get(j, (0, 0, 0)), v))
        rest(p); feet(p, {'FR': step(t, 3, 10, (-22, -44), 40) - step(t, 60, 69, (-22, -44), -32), 'HR': step(t, 30, 37, (-6, -50), 36) - step(t, 64, 71, (-6, -50), -26), 'HL': step(t, 33, 41, (10, -66), 46) - step(t, 54, 62, (10, -66), -30)}, ('FL',))
        # the striking foot, by its way: up beside the head, held, across and down past the middle, raked back
        h = R.world(p, 'FL0'); top = h + V(96, 44 + 8 * S(t * .5), -196); hit = PAW + V(-176, 0, -164); rake = PAW + V(-70, 0, -96); up = w((4, 0.), (25, 1.))
        if t <= 32: at = PAW + (top - PAW) * up + V(34 * bump(t, 4, 11, 15, 25), 0, 0); a = (58 * up, -20 * up, 24 * up)
        elif t <= 36: z = ((t - 32) / 4) ** 1.6; at = top + (hit - top) * z + V(0, 40 * S(PI * z), -30 * S(PI * z)); a = (58 * (1 - z), -20 + 44 * z, 24 * (1 - z))
        elif t <= 53: z = w((39, 0.), (54, 1.)); at = hit + (rake - hit) * z; a = (0, 24, 0)
        else: z = w((53, 0.), (62, 1.)); at = rake + (PAW - rake) * z + V(0, 44 * bump(t, 53, 57, 58, 62), 0); a = (-14 * bump(t, 53, 57, 58, 62), 24 * (1 - z), 0)
        at = near(p, LEGS[0][0], at); R.reach(p, LEGS[0][0], tuple(at), (.9, .5, -.2)); R.put(p, 'FL2', tuple(at), a); p['FL2.move'] = (0, 0, 0)
        return p
    action('attack', attack, [3, 3, 3, 3, 3, 3, 4, 4, 6, 2, 2, 2, 3, 4, 4, 4, 3, 3, 3, 3, 3, 3, 1], priority=6)
    # ---- THE LIGHT, warning, four ticks (120): he lets himself down, first behind, then before, draws the head in to the eyes, and lies there; the windows come on row by row from behind, a row a tick
    def lw(t):
        a, b = key(t, (4, 0.), (22, 1.)), key(t, (14, 0.), (36, 1.)); tr = S(T * t / 6) * key(t, (30, 0.), (60, .4), (116, 1.)); br = S(T * (t - 36) / 30) * key(t, (36, 0.), (50, 1.)); st = idle(0)
        p = more(st, {'shell.move': (12 * bump(t, 2, 10, 14, 26) + 1.6 * tr, -52 * a - 54 * b + 5 * br, 20 * a), 'shell': (9 * bump(t, 2, 14, 20, 38) - 1.5 * b + 1.2 * br, 0, -5 * bump(t, 2, 11, 16, 28) + 3 * bump(t, 16, 26, 30, 40) + .9 * tr), 'jaw': (4 * b, 0, 0), 'tail1': (-16 * a, 8 * br, 0)})
        q = neck({}, 26 * bump(t, 0, 8, 12, 24) - 178 * b - 6 * br, 8 * bump(t, 0, 8, 12, 24) - 3 * b, 10 * bump(t, 4, 12, 16, 30) + 1.5 * tr, 4 * b)
        for j, v in q.items(): p[j] = tuple(x + y for x, y in zip(p.get(j, (0, 0, 0)), v))
        fl = .84 + .16 * S(t * .9); return light(feet(p, {'FL': (22 * b, 0, -14 * b), 'FR': (-22 * b, 0, -14 * b), 'HL': (20 * a, 0, 16 * a), 'HR': (-20 * a, 0, 16 * a)}), *[key(t, (x, 0.), (x + 12, 1.)) * fl for x in (22, 50, 80, 106)])
    action('light_warning', lw, [4] * 30, priority=7); LW = lw(120)
    # ---- it breaks out (third drawing: the peaks are held): he heaves himself forward over his fore feet, brow to the floor and rump and hind feet in the air, and STAYS so while it pours out of the back that is turned on you;
    # it throws him back on his haunches, fore feet pawing, the head flung up, and he stays there while row by row it goes; he comes down heavily and is still
    def lh(t):
        if t < 1: return LW
        k = lambda *q: key(t, *q); st = idle(0); d = damp(t, 58, 8, 7); pour = S(t * 2.1) * bump(t, 5, 8, 18, 21)
        p = more(st, {'shell.move': (k((0, 0.), (6, -14.), (19, -10.), (30, 34.), (44, 30.), (57, 6.), (66, 0.)) + 3 * pour, k((0, -106.), (3, -40.), (7, 26.), (19, 16.), (25, 10.), (32, 56.), (45, 46.), (55, -46.), (66, 0.)), k((0, 20.), (3, -40.), (7, -128.), (19, -116.), (31, 66.), (45, 58.), (56, 6.), (66, 0.))),
             'shell': (k((0, -1.), (3, -14.), (7, -33.), (19, -29.), (31, 31.), (45, 25.), (55, -9.), (66, 0.)) + pour + 1.5 * d, k((0, 0.), (7, -7.), (19, -4.), (31, 13.), (45, -10.), (57, 4.), (66, 0.)), k((0, 0.), (7, 6.), (19, -4.), (31, -9.), (45, 9.), (57, -3.), (66, 0.)) + 2 * d),
             'jaw': (k((0, 4.), (5, 0.), (18, -6.), (26, -30.), (31, -42.), (45, -34.), (54, -4.), (66, 0.)), 0, 0), 'tail1': (k((0, -16.), (7, 48.), (19, 40.), (31, -28.), (47, -10.), (56, 20.), (66, 0.)), k((0, 0.), (12, 12.), (30, -26.), (46, 24.), (66, 0.)), 0), 'tail2': (k((0, 0.), (9, 28.), (30, -14.), (66, 0.)), k((0, 0.), (32, -26.), (48, 24.), (66, 0.)), 0)})
        q = neck({}, k((0, -178.), (4, -70.), (8, 14.), (19, 20.), (30, 30.), (45, 52.), (56, 20.), (66, 0.)), k((0, -3.), (7, -20.), (19, -18.), (31, 48.), (45, 42.), (55, -12.), (66, 0.)), k((0, 0.), (18, 0.), (32, 18.), (45, -24.), (57, 6.), (66, 0.)), k((0, 4.), (7, -24.), (19, -20.), (31, 12.), (45, 4.), (66, 0.)), k((0, 0.), (31, -14.), (45, 18.), (57, -4.), (66, 0.)), k((0, 0.), (30, 30.), (45, 20.), (57, 4.), (66, 0.)))
        for j, v in q.items(): p[j] = tuple(x + y for x, y in zip(p.get(j, (0, 0, 0)), v))
        rest(p); e = k((0, 1.), (4, .5), (44, .5), (56, 0.)); w = 1 - .35 * abs(S(t * 1.4)) * bump(t, 5, 8, 18, 24); hd = lambda a, b, c, d_, h: bump(t, a, b, c, d_) * h
        return light(feet(p, {'FL': V(22 * e, hd(24, 31, 46, 55, 92), -14 * e - hd(24, 31, 46, 55, 40), -hd(24, 31, 46, 55, 34)) + step(t, 2, 7, (28, -60), 22) - step(t, 24, 34, (28, -60), -4), 'FR': V(-22 * e, hd(23, 30, 43, 54, 124), -14 * e - hd(23, 30, 43, 54, 52), -hd(23, 30, 43, 54, 44)) + step(t, 2, 7, (-20, -40), 18) - step(t, 24, 34, (-20, -40), -4),
                              'HL': V(20 * e, hd(2, 7, 18, 26, 92), 16 * e - hd(2, 7, 18, 26, 66), hd(2, 7, 18, 26, 52)), 'HR': V(-20 * e, hd(3, 8, 17, 25, 70), 16 * e - hd(3, 8, 17, 25, 54), hd(3, 8, 17, 25, 44))}), *[w * k((0, 1.), (x, 1.), (x + 12, 0.)) for x in (28, 34, 40, 46)])
    action('light', lh, [2, 2, 2, 2, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 1, 2], priority=7)
    # ---- the ice, warning, five ticks (150): he gets up on his toes, as high as he can, one corner after the other, head and all, and stands there swaying over you; then everything is drawn in at once and he drops
    HI = {'FL': (6, 18), 'HR': (16, 30), 'FR': (26, 40), 'HL': (36, 50)}
    def iw(t):
        a = key(t, (0, 0.), (10, 1.), (22, .3), (50, 0.)); c = {n: key(t, (x, 0.), (y, 1.)) for n, (x, y) in HI.items()}; ft = {n: bump(t, a_, a_ + 8, a_ + 17, a_ + 24) for n, a_ in (('FR', 48), ('HL', 79), ('FL', 110), ('HR', 999))}; ln_ = ft['FR'] + ft['HR'] - ft['FL'] - ft['HL']; pt_ = ft['FR'] + ft['FL'] - ft['HR'] - ft['HL']; r_ = sum(c.values()) / 4; sw = key(t, (48, 0.), (64, 1.)); s1, s2 = S(T * (t - 48) / 52) * sw, S(T * (t - 48) / 37 + .6) * sw; gz = key(t, (134, 0.), (150, 1.)); st = idle(0)
        fr, bk = (c['FL'] + c['FR']) / 2, (c['HL'] + c['HR']) / 2; lf, rt_ = (c['FL'] + c['HL']) / 2, (c['FR'] + c['HR']) / 2
        p = more(st, {'shell.move': (16 * s1 + 14 * (rt_ - lf) + 44 * ln_, -44 * a + 82 * r_ + 5 * s2 + 14 * gz, 18 * a + 14 * s2 - 8 * (fr - bk)), 'shell': (-6 * a + 15 * (fr - bk) + 4 * s2 + 11 * pt_ + 12 * gz, 5 * s1 - 8 * ln_, 13 * (rt_ - lf) * -1 + 3 * s1 + 13 * ln_), 'jaw': (-9 * r_ - 6 * s2 - 10 * gz, 0, 0), 'tail1': (14 * r_ + 5 * s2, -14 * s1, 0)})
        q = neck({}, -44 * a + 44 * r_ + 14 * s2 + 20 * gz, 20 * r_ + 6 * s2, -16 * s1 + 16 * bump(t, 12, 26, 30, 46), -20 * r_, 6 * s1, 10 * r_ - 6 * s2)
        for j, v in q.items(): p[j] = tuple(x + y_ for x, y_ in zip(p.get(j, (0, 0, 0)), v))
        return feet(p, {n: (0, 13 * c[n] + 112 * ft[n], (-34 if n[0] == 'F' else 6) * ft[n], -11 * c[n] - 34 * ft[n]) for n in HI})
    action('ice_warning', iw, [5] * 30, priority=7); IW = iw(150)
    # ---- he comes down (third drawing: the peaks are held): on his breast first, the neck thrown out along the floor, the rump and both hind feet high in the air, and hangs there; the rump falls after; he lies spread out on his belly,
    # rolled to one side, head on the floor, and shakes himself; then gets up, one foot after another
    def ih(t):
        if t < 1: return IW
        k = lambda *q: key(t, *q); st = idle(0); I = IW['shell.move']; J = IW['shell']; sh = S(T * (t - 28) / 7) * bump(t, 27, 31, 39, 44)
        p = more(st, {'shell.move': (k((0, I[0]), (4, -20.), (13, -14.), (20, 24.), (40, 30.), (54, -14.), (68, 0.)), k((0, I[1] + 5), (1, 70.), (4, -46.), (7, -30.), (13, -44.), (19, -122.), (22, -112.), (26, -122.), (42, -118.), (54, -44.), (68, 0.)), k((0, I[2]), (4, -110.), (13, -104.), (20, -10.), (42, 4.), (55, 22.), (68, 0.))),
             'shell': (k((0, J[0]), (1, 8.), (4, -34.), (7, -31.), (13, -33.), (19, 6.), (23, -3.), (28, 0.), (42, 2.), (52, 13.), (60, -4.), (68, 0.)), k((0, J[1]), (4, 10.), (13, 12.), (21, -9.), (42, -12.), (56, 7.), (68, 0.)) + 5 * sh, k((0, J[2]), (4, 9.), (13, 5.), (21, -15.), (28, -9.), (42, -11.), (55, 8.), (68, 0.)) + 4 * sh),
             'jaw': (k((0, -26.), (4, 5.), (14, -4.), (19, -30.), (42, -8.), (52, -26.), (60, -6.), (68, 0.)), 0, 0), 'tail1': (k((0, 14.), (4, 50.), (13, 42.), (19, -30.), (24, 10.), (42, -16.), (68, 0.)), k((0, 0.), (12, -14.), (24, 24.), (42, -18.), (68, 0.)) + 18 * sh, 0), 'tail2': (k((0, 0.), (5, 30.), (13, 20.), (20, -20.), (68, 0.)), k((0, 0.), (24, 22.), (42, -20.), (68, 0.)), 0)})
        q = neck({}, k((0, 64.), (4, 40.), (13, 46.), (20, 60.), (42, 66.), (54, 0.), (68, 0.)), k((0, 20.), (2, 30.), (4, -10.), (13, -14.), (19, 12.), (24, -8.), (42, -8.), (53, 34.), (68, 0.)), k((0, 0.), (13, -8.), (22, 14.), (42, 26.), (56, -12.), (68, 0.)) + 16 * sh, k((0, -20.), (4, -14.), (13, -16.), (20, 0.), (42, 2.), (53, 8.), (68, 0.)), k((0, 0.), (13, 10.), (21, -20.), (42, -12.), (68, 0.)) + 16 * sh, k((0, 10.), (4, 0.), (42, 6.), (53, 24.), (68, 0.)))
        for j, v in q.items(): p[j] = tuple(x + y for x, y in zip(p.get(j, (0, 0, 0)), v))
        rest(p); o = {}
        for n, qx, qz, t0, t1 in (('FL', 84, -52, 42, 51), ('FR', -96, -40, 46, 55), ('HL', 92, 62, 52, 60), ('HR', -80, 74, 57, 65)): h_ = n[0] == 'H'; w = (k((0, 0.), (3, .4), (6, 1.)) if not h_ else k((0, 0.), (14, .2), (20, 1.))) * (1 - key(t, (t0, 0.), (t1, 1.))); m = (t0 + t1) / 2; air = bump(t, 1, 5, 13, 19) if h_ else 0; o[n] = (qx * w, 13 * (1 - k((0, 0.), (3, 1.))) + 36 * bump(t, t0, m, m, t1) + (104 if n == 'HL' else 86) * air, qz * w - 50 * air, 54 * air - 11 * (1 - k((0, 0.), (3, 1.))))
        return feet(p, o)
    action('ice', ih, [1, 1, 2, 3, 3, 3, 2, 2, 2, 3, 3] + [3] * 5 + [3] * 8 + [2, 2], priority=7)
    # ---- being hit: the head is in before the blow has done; the shell drops on one side; one eye comes out again
    def block(t):
        k = lambda v, w=None: key(t, (0, 0.), (5, v), (15, v * .8 if w is None else w), (52, 0.)); j = damp(t, 5, 11, 10); st = idle(0)
        p = more(st, {'shell.move': (k(18), k(-52), k(46)), 'shell': (k(6) + 2 * j, k(-7), k(-9) + 3 * j), 'jaw': (k(6), 0, 0), 'tail1': (k(-18), k(16), 0)}); q = neck({}, key(t, (0, 0.), (4, -140.), (18, -146.), (30, -70.), (38, -78.), (52, 0.)), key(t, (0, 0.), (26, 0.), (36, 7.), (52, 0.)), 7 * j + 14 * bump(t, 24, 32, 36, 48))
        for i, v in q.items(): p[i] = tuple(x + y for x, y in zip(p.get(i, (0, 0, 0)), v))
        return feet(p, {'FL': step(t, 1, 7, (16, 40), 30) - step(t, 34, 42, (16, 40), -26)})
    action('block', block, [2, 3, 3, 3, 4] + [4] * 6 + [4, 4, 5], priority=5)
    # ---- death: his head goes up as far as it goes and all the windows with it; the light gutters; the knees give, before, then behind on the other side; he is down on his belly, tips, rocks, lies askew; the neck runs out
    # along the floor; one last row glows and is gone
    HD = [3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4, 5, 6, 8, 8] + [4] * 16 + [6]; END = sum(HD)
    def death(t):
        k = lambda *q: key(t, (0, 0.), *q); g1 = key(t, (44, 0.), (56, 1.), f=lambda z: z * z); g2 = key(t, (52, 0.), (66, 1.), f=lambda z: z * z); rk = damp(t, 66, 20, 15); st = idle(0); ext = key(t, (56, 0.), (74, 1.), f=lambda z: z * z)
        p = more(st, {'shell.move': (k((14, 8), (32, -14), (46, 10)) * (1 - g2) - 10 * g2, k((12, 22), (26, 10), (42, -30)) * (1 - g2) - 86 * g1 * (1 - g2) - 128 * g2 + 7 * bump(t, 66, 70, 71, 77), k((12, 34), (30, 10), (46, -14)) * (1 - g2) - 26 * g2), 'shell': (k((12, 13), (28, 9), (42, 2)) - 13 * g1 + 9 * g2 - .6 * rk, k((14, -5), (34, 7), (56, 4)), k((16, -4), (34, 8), (48, -6)) * (1 - g2) - 9 * g2 + 5 * rk), 'jaw': (k((8, -14), (16, -36), (40, -24), (56, -6), (74, -20)), 0, 0), 'tail1': (k((12, 20), (44, -6)) - 24 * g2, 12 * g2, 0)})
        q = neck({}, k((12, 70), (28, 90), (44, 30)) * (1 - ext) + 96 * ext, k((12, 40), (28, 54), (44, 14)) * (1 - ext) - 6 * ext, k((20, -16), (36, 18), (50, 0)) + 26 * ext, k((12, -8), (30, -16), (48, 0)) + 4 * ext, 24 * ext)
        for j, v in q.items(): p[j] = tuple(x + y for x, y in zip(p.get(j, (0, 0, 0)), v))
        for _ in range(60):
            if R.low(p, s, ['shell']) >= 0: break
            x = p['shell.move']; p['shell.move'] = (x[0], x[1] + 2, x[2])
        for _ in range(70):                                                     # the neck lies on the floor, not in it
            if R.low(p, s, ['head', 'jaw', 'neck3', 'neck2']) >= 0: break
            a = p['neck1']; p['neck1'] = (a[0] + 1.2, a[1], a[2]); h = p['head']; p['head'] = (h[0] - .7, h[1], h[2])
        for _ in range(60):
            if ext < 1 or R.low(p, s, ['head', 'jaw']) <= 3: break
            a = p['neck1']; p['neck1'] = (a[0] - 1., a[1], a[2]); h = p['head']; p['head'] = (h[0] + .5, h[1], h[2])
        feet(p, {'FL': (64 * g2, 0, -40 * g1), 'FR': (-46 * g2, 0, -66 * g1), 'HL': (54 * g2, 0, 46 * g2), 'HR': (-66 * g2, 0, 22 * g2)})
        fl = .6 + .4 * S(t * 1.1) * S(t * .37); up = bump(t, 5, 14, 30, 62); light(p, up * fl, up * (1.2 - fl), up * fl, up); 
        if t > 62: w = bump(t, 62, 84, 96, 128); light(p, 0, .8 * w, 0, 0)
        p['body.fade'] = key(t, (0, 0.), (END - 40, 0.), (END - 8, 1.)); return p
    action('death', death, HD, priority=10, loop_frames=1)
    # ---- the change, once, at half his health: he drops, the light races through the rows in less than a tick, and he breaks out as in `light`; worn by the second form, so it comes on in the other colour. 90 cycles
    R.longer('ice_warning', 180)          # six ticks for the five it was drawn in: two tiles want two ticks more than the answer (live, 23 December: of those who walk 14 of 16 got out, before it 4 of 17). The blow is as quick as it was
    action('half', lambda t: lw(t * 5) if t < 24 else lh(t - 24), [2] * 12 + [2, 2, 2, 2, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 1, 2], priority=9)
