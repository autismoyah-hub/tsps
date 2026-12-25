"""How Pelagios moves: all he does, he does by opening and shutting. Eyes come after the shell; shut, he draws them in."""
import math
import numpy as np
from osrskit.rig import key, gait, carriage, strike, more, between
import rigdef
S, C, PI, T = math.sin, math.cos, math.pi, math.tau
V = lambda *a: np.array(a, float)
LEGS = rigdef.LEGS; FEET = {l[0][0]: (l[0], l[1], l[3]) for l in LEGS}; BACK = 430
SHUT = -31                                             # the turn of the upper shell at which the lips meet
def bump(t, a, b, c, d): return 0. if t <= a or t >= d else key(t, (a, 0.), (b, 1.), (c, 1.), (d, 0.))
def damp(t, t0, per, life): return 0. if t < t0 else math.exp(-(t - t0) / life) * S(T * (t - t0) / per)
def animate(R, s):
    R.fade('body', [s.glows['body']])
    def stand(p, off={}, who=('FL0', 'FR0', 'HL0', 'HR0')):
        for n in who: l, f, b = FEET[n]; o = tuple(off.get(n, ())) + (0,) * 4; R.plant(p, l, f, tuple(a + c for a, c in zip(f, o[:3])), b, tip=o[3])
        return p
    def eyes(p, w, L=(0, 0, 0), RR=(0, 0, 0), l=(0, 0, 0), r=(0, 0, 0)):
        """the two stalks and lamps: turned by L, R and l, r; w 1 draws them down into the shell"""
        for n, a, b, q in (('L', L, l, 1), ('R', RR, r, -1)): p['stalk'+n] = tuple(x * (1 - w) for x in a); p['stalk'+n+'.move'] = (0, -112 * w, 46 * w); p['lamp'+n] = b; p['lamp'+n+'.move'] = (0, -20 * w, 0)
        return p
    def toes(p):
        """a hand that lifts bends its fingers up, not through the floor"""
        for l in ('FL2', 'FR2', 'HL2', 'HR2'):
            for _ in range(16):
                if R.low(p, s, [l]) >= -2: break
                a = p.get(l, (0, 0, 0)); p[l] = (a[0] + 4, a[1], a[2])
        return p
    def action(name, g, holds, **k):
        f = (lambda t: toes(g(t))) if name != 'death' else g; f = f
        return _action(name, f, holds, **k)
    def _action(name, f, holds, **k): R.clip(name, sum(holds), {sum(holds[:i]): f(sum(holds[:i])) for i in range(len(holds))}, hold=list(holds), ease='hold', **k)
    # an eye goes to a new place in one or two keys and stays there, each by itself
    def look(t, *q): return key(t, *q, f=lambda z: min(1, z * 1.0))

    def idle(t):
        u = t / 120; b = S(T * u * 2); b1 = S(T * u * 2 - .9); b2 = S(T * u * 2 - 1.8); tw = bump(t, 70, 74, 76, 88)
        p = {'hip.move': (5 * S(T * u), -5 - 4 * b, 0), 'hip': (.6 * b, 0, 0), 'chest': (1. * b1, 1.6 * S(T * u - .5), 0), 'upper': (4.5 * b1 - 15 * tw, 0, 1.2 * S(T * u))}
        y1 = look(t, (0, 0.), (22, 0.), (26, 26.), (52, 26.), (56, -16.), (68, -16.), (78, 0.), (120, 0.)); y2 = look(t, (0, 0.), (34, 0.), (38, 22.), (60, 22.), (64, -6.), (84, -6.), (90, -24.), (108, -24.), (112, 0.))
        return stand(eyes(p, .35 * tw, (3 * b2, .3 * y1, 4 * S(T * u - 1)), (3 * S(T * u * 2 - 2.3), .3 * y2, 4 * S(T * u - 1.6)), (2 * b2, y1, 0), (2 * b, y2, 0)))
    R.sampled('idle', idle, 120, 5)

    CY = 64; base = carriage(LEGS, BACK, 'heavy', pelvis='hip', chest='chest', duty=.62, low=.055)
    def body(u):
        p = more(base(u), {'upper': (5 * S(2 * T * u + .7) + 1, 0, 2 * S(T * u))})
        return eyes(p, 0, (7 * S(2 * T * u - .3), 0, 6 * S(T * u + .4)), (7 * S(2 * T * u - .9), 0, 6 * S(T * u - .1)), (5 * S(2 * T * u - 1.2), 0, 0), (5 * S(2 * T * u - 1.8), 0, 0))
    g = gait(R, LEGS, CY, 4.0, .62, 44, body); R.sampled('walk', g, CY, 4); print('walk reach', round(g.reach, 3))

    # attack, the fists: he shuts and crouches over one shoulder; the right fist goes up, the left after it, the shell gaping askew; both come down one behind the other, the shell claps and the rump
    # is thrown up; he drags them home one by one. 72 cycles, blow at 37 (the wave starts there)
    def attack(t):
        k = lambda *q: key(t, (0, 0.), *q, (72, 0.)); st = idle(0)
        p = more(st, {'hip.move': (k((10, -20), (22, 18), (33, 8), (37, -6), (47, 14), (57, -10)), k((10, -58), (22, -8), (33, 26), (37, -30), (40, -18), (47, -62), (57, -22)), k((10, 22), (22, 36), (33, 50), (37, -58), (47, -40), (58, -6))),
             'hip': (k((10, -5), (22, 12), (33, 21), (37, -18), (40, -20), (47, 6), (58, -2)), k((10, 8), (22, -9), (33, -13), (37, 7), (47, -9), (58, 6)), k((10, 5), (22, 8), (33, -7), (37, 4), (47, -7), (58, 4))),
             'chest': (k((10, -8), (22, 9), (33, 20), (37, -14), (42, -8), (48, 7), (60, -3)), k((10, 11), (22, -19), (33, 13), (37, -6), (48, 13), (60, -6)), k((10, -8), (22, -18), (33, 11), (37, 5), (48, -10), (59, 5))),
             'upper': (k((9, SHUT + 5), (14, SHUT + 5), (23, 6), (33, 29), (37, SHUT + 2), (41, SHUT + 8), (47, 17), (55, -13), (63, 5)), 0, k((9, 5), (22, -9), (33, 8), (41, -5), (48, 8), (57, -5)))})
        w = k((8, .85), (14, .8), (21, 0), (35, 0), (38, .9), (43, .85), (48, 0)); e = k((23, 14), (33, 26), (47, -24), (56, 14)); eyes(p, w, (e, 0, -.4 * e), (e + 12 * damp(t, 45, 13, 12), 0, .5 * e), (-.5 * e, k((24, -22), (33, 0), (50, 20)), 0), (-.5 * e, k((24, -22), (33, 0), (52, 26)), 0))
        up = lambda a, b, c, d: bump(t, a, b, c, d); fr, fl = up(11, 23, 33, 37), up(18, 32, 34, 39)
        o = {'FR0': (-26 * fr + 40 * k((34, 0), (37, 1), (56, 1), (62, 0)), 300 * fr + 40 * up(55, 58, 59, 62), -70 * fr - 88 * k((23, 0), (37, 1), (55, 1), (62, 0)), 40 * fr), 'FL0': (30 * fl - 30 * k((34, 0), (39, 1), (47, 1), (54, 0)), 350 * fl + 44 * up(46, 50, 51, 54), -60 * fl - 120 * k((32, 0), (39, 1), (46, 1), (54, 0)), 46 * fl),
             'HR0': (-14 * k((14, 1), (34, 1), (40, 0)), 34 * up(8, 11, 11, 14) + 40 * up(34, 37, 37, 41), 52 * k((8, 0), (14, 1), (34, 1), (41, -.5), (60, -.5), (68, 0)), 0), 'HL0': (0, 52 * up(35, 39, 40, 45), -34 * k((35, 0), (45, 1), (62, 1), (69, 0)), 0)}
        return stand(p, o)
    action('attack', attack, [4, 3, 3, 3, 3, 3, 3, 4, 4, 3, 2, 2, 3, 3, 3, 3, 3, 3, 4, 3, 3, 3, 4], priority=6)

    # attack2, the bite: he coils back over one hip with the shell a hand open and one eye forward, gapes askew, throws himself out over his fists, first the right, then the left, and shuts; worries
    # what he has got to one side and the other, lets go with a jerk and hauls himself home. 74 cycles, blow at 33
    def bite(t):
        k = lambda *q: key(t, (0, 0.), *q, (74, 0.)); st = idle(0)
        p = more(st, {'hip.move': (k((10, 16), (20, 26), (28, 14), (33, -10), (42, 10), (50, -14), (60, 6)), k((10, -30), (20, -62), (28, -40), (33, -22), (42, -46), (50, -26), (60, -24)), k((10, 24), (20, 42), (28, 34), (33, -74), (42, -68), (50, -46), (60, 6))),
             'hip': (k((10, 4), (20, 11), (28, 8), (33, -12), (42, -5), (50, -9), (60, 5)), k((10, -7), (20, -13), (28, -4), (33, 8), (42, -8), (50, 9), (60, -4)), k((10, -4), (20, -8), (33, 5), (42, -6), (50, 6))),
             'chest': (k((10, -6), (20, 9), (28, 15), (33, -9), (42, -14), (50, -2), (60, 6)), k((10, -10), (20, -18), (28, -8), (33, 10), (38, 17), (45, -18), (52, 12), (62, -4)), k((10, 7), (20, -9), (28, 5), (33, 4), (38, -10), (45, 11), (52, -7), (62, 3))),
             'upper': (k((10, -14), (20, 12), (29, 32), (33, SHUT), (36, SHUT + 6), (39, SHUT), (47, SHUT + 2), (52, 16), (58, -8), (66, 4)), 0, k((10, 5), (20, 10), (28, -6), (33, 2), (38, -5), (45, 5), (53, -7), (62, 3)))})
        w = k((29, 0), (33, .9), (47, .85), (52, 0)); e = k((10, 12), (22, -16), (30, -22), (52, 24), (62, -8)); eyes(p, w, (e, 0, -.4 * e), (.6 * e + 10 * damp(t, 52, 12, 10), 0, .5 * e), (-.5 * e, k((12, 18), (24, 0), (56, -20)), 0), (-.6 * e, k((12, -14), (24, 0), (58, 24)), 0))
        ar, al = bump(t, 25, 29, 29, 33), bump(t, 28, 32, 32, 36); fr, fl = k((25, 0), (33, 1), (54, 1), (62, 0)), k((28, 0), (36, 1), (60, 1), (68, 0))
        return stand(p, {'FR0': (14 * fr, 64 * ar + 34 * bump(t, 54, 58, 58, 62), -104 * fr, 22 * ar), 'FL0': (-10 * fl, 56 * al + 34 * bump(t, 60, 64, 64, 68), -74 * fl, 22 * al), 'HL0': (6 * k((8, 0), (15, 1), (32, 1), (38, 0)), 30 * bump(t, 8, 11, 12, 15) + 34 * bump(t, 32, 35, 35, 38), 44 * k((8, 0), (15, 1), (32, 1), (38, 0)))})
    action('attack2', bite, [4, 3, 3, 3, 3, 4, 4, 3, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4, 5], priority=6)

    # the call of the lamps, four ticks: he settles, the shell opens as far as it goes and stands there trembling, the two eyes rise and go round one another. The jaws in the floor follow it
    def call(t):
        e = key(t, (0, 0.), (26, 1.), (94, 1.), (120, 0.)); sh = S(T * t / 6) * key(t, (0, 0.), (34, 0.), (44, 1.), (88, 1.), (96, 0.)); a = T * max(0, min(1, (t - 26) / 66)) * 2; w = bump(t, 24, 34, 84, 96)
        p = {'hip.move': (0, -34 * e, 16 * e), 'hip': (5 * e, 0, 0), 'chest': (6 * e, 0, 1.2 * sh), 'upper': (30 * e + 1.6 * sh, 0, 0)}
        for n, ph in (('L', 0), ('R', PI)):
            p['stalk'+n] = (-8 * e + 17 * C(a + ph) * w, 0, 20 * S(a + ph) * w); p['stalk'+n+'.scale'] = (1, 1 + .45 * e, 1); p['stalk'+n+'.move'] = (0, 26 * e, 0); p['lamp'+n] = (8 * e - 14 * C(a + ph) * w, 0, -16 * S(a + ph) * w); p['lamp'+n+'.scale'] = (1, 1 / (1 + .45 * e), 1)
        return stand(p, {'FL0': (18 * e, 0, 0), 'FR0': (-18 * e, 0, 0)})
    action('call', call, [4] * 30, priority=6)

    # being hit: shut, eyes in, before the blow has done; one eye looks out again. 52 cycles
    def defend(t):
        k = lambda v, w=None: key(t, (0, 0.), (5, v), (13, v * .85 if w is None else w), (52, 0.)); w = key(t, (0, 0.), (4, 1.), (24, 1.), (34, .5), (52, 0.)); j = damp(t, 4, 9, 9)
        p = {'hip.move': (0, k(-52), k(26)), 'hip': (k(4), 0, 0), 'chest': (k(-3), 0, 4 * j), 'upper': (key(t, (0, 0.), (4, SHUT), (22, SHUT), (30, SHUT + 11), (36, SHUT + 11), (52, 0.)) + 2 * abs(j), 0, 0)}
        return stand(eyes(p, w, (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 30 * bump(t, 26, 30, 36, 44), 0)))
    action('defend', defend, [2, 2, 3, 3, 3] + [3] * 8 + [3, 3, 3, 3, 3], priority=5)

    # death: he shuts himself for the last time. The legs slide out from under the shell, it drops, rocks and lies; nothing for a while; then it comes open by itself, wide, and the eyes fall out over the lip
    H = [2, 2, 3, 3, 4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 5, 8, 8] + [4] * 14 + [6, 6, 8, 10] + [4] * 8 + [6]; END = sum(H)
    def death(t):
        up = key(t, (0, 0.), (7, 1.), (22, .5), (34, 0.)); dn = key(t, (0, 0.), (18, .06), (34, .32), (46, 1.), (END, 1.), f=lambda z: z ** 1.7); reb = S(PI * max(0, min(1, (t - 46) / 9))); rock = damp(t, 48, 19, 13); op = key(t, (0, 0.), (86, 0.), (126, 1.), (END, 1.)); set_ = damp(t, 126, 12, 9)
        shut = key(t, (0, 0.), (4, 1.), (END, 1.)); w = shut * (1 - key(t, (0, 0.), (92, 0.), (112, 1.)))
        p = {'hip.move': (0, 26 * up - 176 * dn + 14 * reb, 10 * up + 6 * dn), 'hip': (7 * up - 3 * dn, 0, 5 * rock + 3 * dn), 'chest': (3 * up + 5 * dn, 0, 2 * rock), 'upper': (SHUT * shut + (abs(SHUT) + 24) * op + 5 * reb + 2.5 * set_, 0, 0)}
        drp = key(t, (0, 0.), (104, 0.), (132, 1.), f=lambda z: z * z) + .12 * damp(t, 132, 14, 9)
        p = eyes(p, w, (-52 * drp, 0, 40 * drp), (-34 * drp, 0, -52 * drp), (-34 * drp, 0, 26 * drp), (-20 * drp, 0, -34 * drp))
        o = {'FL0': (150 * dn, 0, -46 * dn), 'FR0': (-164 * dn, 0, 4 * dn), 'HL0': (120 * dn, 0, 62 * dn), 'HR0': (-108 * dn, 0, 84 * dn)}
        for _ in range(60):                             # the shell comes down onto the floor and no further
            lo = R.low(p, s, ['chest']); 
            if lo >= 1: break
            x = p['hip.move']; p['hip.move'] = (x[0], x[1] - lo + 1.5, x[2])
        for n in ('FL0', 'FR0', 'HL0', 'HR0'):          # the legs lie out to the sides, from the hip, on the floor
            l, f, b = FEET[n]; q = 1 if 'L' in n else -1; M = V(*f) + V(*o[n]); at = M + V(0, 46, 0) + (V(0, 0, 16) if n[0] == 'F' else V(0, 8, 34)); R.reach(p, l, tuple(at), (q * .5, 1. - .75 * dn, .6 if n[0] == 'F' else -.7)); R.put(p, l[2], tuple(at), (0, (18 if n[0] == 'F' else -28) * q * dn, 0)); p[l[2] + '.move'] = (0, 0, 0)
        p['body.fade'] = key(t, (0, 0.), (END - 38, 0.), (END - 7, 1.)); return p
    action('death', death, H, priority=10, loop_frames=1); print('death', END)
