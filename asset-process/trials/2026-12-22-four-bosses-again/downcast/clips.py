"""How the Downcast moves. He stands, walks and dies on his hands; his legs are what he hits with; and once a fight he comes down the right way up."""
import math
import numpy as np
from osrskit.rig import key, gait, more, between, rot
from osrskit.down import course
S, C, PI, T = math.sin, math.cos, math.pi, math.tau
V = lambda *a: np.array(a, float)
SIDE = {'L': 1, 'R': -1}
ARM = {n: ('arm'+n, 'fore'+n, 'hand'+n) for n in 'LR'}; LEG = {n: ('thigh'+n, 'shin'+n, 'foot'+n) for n in 'LR'}
POLE = {n: (SIDE[n]*.75, .1, .65) for n in 'LR'}
def bump(t, a, b, c, d): return 0. if t <= a or t >= d else key(t, (a, 0.), (b, 1.), (c, 1.), (d, 0.))
def damp(t, t0, per, life): return 0. if t < t0 else math.exp(-(t - t0) / life) * S(T * (t - t0) / per)
def animate(R, s):
    HAND = {n: V(*R.J['hand'+n]['pivot']) for n in 'LR'}; R.fade('body', [s.glows['body']]); LEGS = __import__('rigdef').ARMS
    def hands(p, off={}, pole={}, who='LR'):
        """hands stand on the floor where they rest, moved by off[n] = (x, up, back, tip, yaw)"""
        for n in who:
            o = tuple(off.get(n, ())) + (0,) * 5; at = HAND[n] + V(*o[:3]); R.reach(p, ARM[n], tuple(at), pole.get(n, POLE[n])); R.put(p, 'hand'+n, tuple(at), (o[3], o[4], 0)); p['hand'+n+'.move'] = (0, 0, 0)
        return seam(p)
    def floor(p, joints=None):
        lo = R.low(p, s, joints or BODYP)
        if lo < 0: x = p.get('chest.move', (0, 0, 0)); p['chest.move'] = (x[0], x[1] - lo, x[2])
        return p
    BODYP = [j for j in R.J if j != 'hair']
    def crown(p):
        """the head never goes into the floor: the neck bends (the face comes up), and what is left the shoulders give; the hair spreads where it is pressed"""
        for _ in range(30):
            if R.low(p, s, ['head', 'jaw']) >= 9: break
            a, b, c = p.get('neck', (0, 0, 0)); d = p.get('head', (0, 0, 0))
            if a > 44: m = p.get('neck.move', (0, 0, 0)); p['neck.move'] = (m[0], m[1] + 3, m[2])
            else: p['neck'] = (a + 2, b, c); p['head'] = (d[0] + 1, d[1], d[2])
        top = R.world(p, 'hair')[1]; lo = R.low(p, s, ['hair'])
        f = 1. if lo >= 2 else max(.05, (top - 2) / max(1., top - lo)); p['hair.scale'] = (1 + .35 * (1 - f), f, 1 + .35 * (1 - f)); return p
    def seam(p):
        w = .5 - .2 * min(1, max(0, abs(p.get('chest', (0, 0, 0))[2]) - 60) / 60); [R.share(p, 'arm'+n, 'sh'+n, w) for n in 'LR']; return crown(p) if abs(p.get('chest', (0, 0, 0))[2]) < 60 and abs(p.get('chest', (0, 0, 0))[0]) < 60 else p          # w: upright, the arms hang the other way about
    def action(name, f, holds, **k):
        L = [(round(R.low(f(sum(holds[:i])), s, BODYP)), sum(holds[:i])) for i in range(len(holds))]; print(name, 'lowest', min(L), 'under -6:', [b for a, b in L if a < -6]); R.clip(name, sum(holds), {sum(holds[:i]): f(sum(holds[:i])) for i in range(len(holds))}, hold=list(holds), ease='hold', **k)

    # ---- idle: he balances. The legs drift apart and together like a tightrope walker's pole, one knee bends, the toes stretch; the head looks round close to the floor
    def idle(t):
        u = t / 120; b = S(T * u * 2); b1 = S(T * u * 2 - 1.); a = S(T * u); a1 = S(T * u - .8); kn = bump(t, 40, 58, 74, 96)
        p = {'chest.move': (9 * a, -5 - 5 * b, 2 * b1), 'chest': (1.2 * b, 0, -2.2 * a), 'belly': (-2 * b1, 0, 1.8 * a1), 'hips': (2.5 * S(T * u * 2 - 1.8), 3 * a1, 3.2 * S(T * u - 1.5)),
             'thighL': (4 * S(T * u + .6) - 16 * kn, 0, 5 * a + 3 * kn), 'thighR': (-5 * S(T * u + .2), 0, 5 * a1), 'shinL': (6 + 5 * b1 + 40 * kn, 0, 0), 'shinR': (8 - 6 * b, 0, 0), 'footL': (4 * b - 10 * kn, 0, 0), 'footR': (8 * S(T * u * 2 + 1), 0, 4 * a),
             'neck': (2 * b1, 6 * S(T * u + 2.2), 0), 'head': (2 * b, 13 * S(T * u + 2.), 4 * a1), 'jaw': (3 + 3 * b1, 0, 0), 'hair': (5 * S(T * u + 1.2), 0, 7 * S(T * u + 1.))}
        return hands(p)
    R.sampled('idle', idle, 120, 5)

    # ---- walk: hand before hand, the body leans over the hand that stands, the legs swing the other way to hold him up, and pedal
    CY = 60
    def body(u):
        a = C(T * (u - .31)); a1 = C(T * (u - .43)); a2 = C(T * (u - .53)); b = C(2 * T * (u - .31))                  # a = 1 when he is over his +x hand
        return {'chest.move': (40 * a, -24 + 13 * b, 0), 'chest': (-4 + 3 * b, 17 * S(T * (u - .06)), 9 * a), 'belly': (-2 + 2 * C(2 * T * (u - .4)), -9 * S(T * (u - .1)), -8 * a1), 'hips': (4 * C(2 * T * (u - .45)), -15 * S(T * (u - .14)), -13 * a2),
                'thighL': (30 * S(T * (u - .1)) - 4, 0, -9 * a1 + 6), 'thighR': (-30 * S(T * (u - .1)) - 4, 0, -9 * a1 - 6), 'shinL': (34 + 32 * S(T * (u - .28)), 0, 0), 'shinR': (34 - 32 * S(T * (u - .28)), 0, 0), 'footL': (20 * S(T * (u - .4)), 0, 0), 'footR': (-20 * S(T * (u - .4)), 0, 0),
                'neck': (6 + 6 * b, -9 * S(T * (u - .1)), -7 * a1), 'head': (8 + 7 * C(2 * T * (u - .5)), -7 * S(T * (u - .2)), -6 * a2), 'jaw': (4 + 4 * b, 0, 0), 'hair': (14 * C(2 * T * (u - .6)), 0, 20 * C(T * (u - .6)))}
    g = gait(R, LEGS, CY, 4.0, .56, 78, body, tip=34)
    R.sampled('walk', lambda t: seam(g(t)), CY, 3); print('walk reach', round(g.reach, 3))

    # ---- attack, the heels: he drops on his elbows and winds his hips, rears with the legs scissored behind him, one hand set forward; the right heel comes over his head, the left behind it,
    # harder; the right swings home round the side, the left after it. 68 cycles, blows at 31 and 37
    def attack(t):
        k = lambda *q: key(t, (0, 0.), *q, (68, 0.)); j = damp(t, 37, 9, 9); st = idle(0)
        p = more(st, {'chest.move': (k((9, -26), (19, 22), (27, 14), (31, -6), (37, 8), (48, 34), (58, -14)), k((9, -66), (19, -6), (27, 14), (31, -34), (37, -78), (40, -60), (48, -50), (58, -14)), k((9, 16), (19, 6), (27, 20), (37, -26), (48, 4), (58, 12))),
             'chest': (k((9, 9), (19, 4), (27, 17), (31, -14), (37, -46), (41, -38), (49, -4), (58, 8)) + 2 * j, k((9, 12), (19, -10), (27, -20), (31, 12), (37, -4), (48, -14), (58, 6)), k((9, 9), (19, -9), (27, -5), (37, 5), (48, -15), (58, 7))),
             'belly': (k((9, -13), (19, 10), (27, 17), (31, -12), (37, -30), (48, -6), (58, 9)), k((9, 12), (19, -14), (27, -18), (31, 20), (37, -6), (48, -14), (58, 8)), k((9, -9), (19, 9), (48, -14), (58, 6))),
             'hips': (k((9, -18), (19, 14), (27, 20), (31, -12), (37, -26), (48, 2), (58, 10)), k((9, 20), (19, -20), (27, -24), (31, 28), (37, -10), (48, -20), (58, 12)), k((9, -10), (19, 10), (37, 0), (48, -16), (58, 7))),
             'thighR': (k((9, -34), (19, 34), (27, 44), (31, -52), (37, -46), (43, -26), (50, 16), (58, 24)), 0, k((9, 8), (19, -12), (31, 12), (37, 4), (44, -44), (50, -40), (60, -4))), 'shinR': (k((9, 86), (19, 66), (26, 70), (31, 2), (37, 20), (44, 30), (52, 62), (60, 26)), 0, 0),
             'thighL': (k((9, -22), (19, -14), (27, 30), (31, 26), (37, -44), (44, -40), (50, -18), (58, 26)), 0, k((9, -6), (19, 14), (37, -10), (50, 24), (58, 16))), 'shinL': (k((9, 70), (19, 26), (27, 60), (32, 58), (37, -4), (44, 10), (52, 50), (60, 44)), 0, 0),
             'footR': (k((19, -22), (31, 26), (44, 0), (56, -16)), 0, 0), 'footL': (k((27, -22), (37, 26), (46, 8), (58, -16)), 0, 0),
             'neck': (k((9, 8), (19, -8), (27, -18), (37, 14), (48, 4)), k((9, -12), (27, 14), (37, 0), (50, 14)), 0), 'head': (k((9, 8), (19, -8), (27, -16), (37, 18), (46, 4)) + 5 * j, k((9, -18), (27, 18), (37, 0), (50, 22), (60, -6)), k((9, -8), (27, 8), (50, 10))), 'jaw': (k((9, 6), (27, 24), (37, 28), (46, 8)), 0, 0), 'hair': (k((9, 16), (25, -30), (38, 36), (47, -16), (56, 8)), 0, k((9, -14), (27, 16), (48, 18)))})
        f = k((10, 0), (18, 1), (50, 1), (58, 0)); p = hands(p, {'L': (14 * f, 44 * (bump(t, 10, 14, 14, 18) + bump(t, 50, 54, 54, 58)), -56 * f), 'R': (-10 * k((40, 0), (47, 1), (60, 1), (66, 0)), 30 * (bump(t, 40, 43, 44, 47) + bump(t, 60, 63, 63, 66)), 40 * k((40, 0), (47, 1), (60, 1), (66, 0)))})
        for n in 'LR':                                    # the heels stop on the floor
            for _ in range(40):
                if R.low(p, s, ['foot'+n, 'shin'+n]) >= -2: break
                c = p['thigh'+n]; p['thigh'+n] = (c[0] + 2, c[1], c[2]); c = p['shin'+n]; p['shin'+n] = (c[0] + 1, c[1], c[2])
        return p
    action('attack', attack, [3, 3, 3, 3, 3, 4, 4, 4, 2, 2, 3, 3, 3, 3, 3, 3, 3, 4, 3, 3, 3, 3], priority=6)

    # ---- the whirl: he drops low, his legs open flat like a wheel, and he runs round himself on his hands once. 90 cycles; the feet pass every side between 24 and 62
    def whirl(t):
        END = 90; e = bump(t, 4, 24, 60, 80); w = lambda x: 360 * key(x, (16, 0.), (30, .16), (56, .86), (70, 1.), f=lambda z: z); yaw = w(t); off = {}
        p = {'chest.move': (0, -38 * e - 10 * bump(t, 2, 10, 14, 24), 0), 'chest': (0, yaw, 0), 'belly': (4 * e, 0, 5 * S(math.radians(yaw)) * e), 'hips': (0, 22 * e - 26 * bump(t, 2, 12, 16, 26), 0), 'neck': (10 * e, 0, 0), 'head': (8 * e, -20 * bump(t, 2, 12, 16, 26) + 14 * e, 0), 'jaw': (20 * e, 0, 0), 'hair': (0, 0, -34 * e)}
        for n in 'LR': q = SIDE[n]; p['thigh'+n] = (0, 0, q * (46 * e - 14 * bump(t, 2, 12, 14, 24))); p['shin'+n] = (12 * (1 - e), 0, q * 8 * e); p['foot'+n] = (0, 0, q * 10 * e)
        for n, starts in (('L', (18, 34, 50)), ('R', (26, 42, 58))):
            y = 0.; up = 0.
            for a in starts:
                y += 120 * key(t, (a, 0.), (a + 9, 1.)); up += S(PI * max(0, min(1, (t - a) / 9)))
            M = rot(0, y, 0); at = M @ (HAND[n] - V(0, 0, -20)) + V(0, 0, -20); d = at - HAND[n]; off[n] = (d[0], 34 * up, d[2], -14 * up, y)
        pole = {n: tuple(rot(0, yaw, 0) @ V(*POLE[n])) for n in 'LR'}
        return hands(p, off, pole)
    action('whirl', whirl, [4] * 4 + [3] * 18 + [4] * 5, priority=6)

    # ---- upright: root turned over by a roll of 180, feet on the floor. chest at (x, up, back); feet: {n: (x, up, back)} of the sole; hands: world points
    def upright(x, up, back, roll, lean, feet, arms, extra, bend=(0, 0, -1), swing=0., held=1.):
        p = {'chest.move': (x, up - 250, back + 20), 'chest': (lean, swing, roll)}; p.update(extra)
        for n in 'LR':
            f = feet.get(n)
            if f is not None: at = V(*f[:3]) + V(0, 68, 0); R.reach(p, LEG[n], tuple(at), (-SIDE[n] * .35, 0, -1)); R.put(p, 'foot'+n, tuple(at), (f[3] if len(f) > 3 else 0, 0, 180)); p['foot'+n+'.move'] = (0, 0, 0)
            a = arms.get(n)
            if a is not None: R.reach(p, ARM[n], tuple(a[:3]), tuple(a[3:6]) if len(a) > 3 else None); p['hand'+n] = tuple(a[6:9]) if len(a) > 6 else (0, 0, 0)
        return seam(p)

    # ---- the warning, five ticks: he sinks until his hair lies on the floor, knees drawn down to his chest, and is pressed deeper three times, trembling; then he throws himself
    # up off his hands, turns over in the air, and is falling feet first when the clip ends
    def warn(t):
        if t <= 116:
            k = lambda *q: key(t, (0, 0.), *q); sh = S(T * t / 5) * key(t, (0, 0.), (40, .2), (106, 1.)) * 2.4; pulse = sum(bump(t, a, a + 6, a + 10, a + 24) for a in (30, 58, 86)); go = key(t, (106, 0.), (116, 1.), f=lambda z: z * z)
            c = k((24, 1)) * (1 - go)
            p = {'chest.move': (sh, -46 * c - 17 * pulse * (1 - go) + 62 * go, 8 * c), 'chest': (-5 * c, 0, 0), 'belly': (-11 * c - 3 * pulse, 0, sh), 'hips': (-22 * c - 4 * pulse, 0, 0), 'neck': (16 * c, 0, 0), 'head': (18 * c + 5 * pulse, 2 * sh, 0), 'jaw': (10 * c + 10 * pulse, 0, 0), 'hair': (0, 0, 12 * c)}
            for n in 'LR': q = SIDE[n]; p['thigh'+n] = (-66 * c - 9 * pulse, 0, q * (6 * c)); p['shin'+n] = (96 * c + 6 * pulse * (1 - go) + 4 * go, 0, 0); p['foot'+n] = (-20 * c + 24 * go, 0, 0)
            return hands(p, {n: (0, 0, 0) for n in 'LR'})
        u = (t - 116) / 32; roll = 180 * key(u, (0, 0.), (.25, .16), (.7, .92), (1, 1.), f=lambda z: z); y = key(u, (0, 312.), (.45, 640.), (1, 470.), f=lambda z: z) + 150 * u * (1 - u); tuck = bump(u, .02, .3, .55, .85); r = math.radians(roll)
        p = {'chest.move': (0, y - 250, 0), 'chest': (-14 * tuck, 0, roll), 'belly': (-14 * tuck, 0, 0), 'hips': (-20 * tuck, 0, 0), 'neck': (12 * tuck, 0, 0), 'head': (10 * tuck, 0, 0), 'jaw': (26, 0, 0), 'hair': (0, 0, 50 * S(PI * u))}
        for n in 'LR':
            q = SIDE[n]; p['thigh'+n] = (-50 * tuck - 8 * u, 0, -q * 8 * u); p['shin'+n] = (80 * tuck + 14 * u, 0, 0); p['foot'+n] = (-10, 0, 0)
            M, tt = R.frame(p, 'chest'); w = min(1, u * 2.2); at = M @ (V(q * 260, 130, -60) * (1 - w) + V(q * 330, 300, -50) * w) + tt; R.reach(p, ARM[n], tuple(at), tuple(M @ V(q * .5, .2, .8))); p['hand'+n] = (0, 0, 0)
        return floor(seam(p))
    action('warn', warn, [4, 4, 4, 4, 4, 4, 3, 3] + [4] * 19 + [3, 3, 3, 3] + [3] * 8 + [2, 2, 2, 2], priority=7)

    # ---- the landing, from the damage tick. He stands. He looks at his hands, the right way up for once; it does not last: two steps aside, over he goes, and up onto his hands. 100 cycles
    def slam(t):
        k = lambda *q: key(t, *q); X = k((0, 0.), (30, 0.), (40, -70.), (50, -210.), (58, -196.))
        if t < 64:
            up = k((0, 500.), (3, 372.), (8, 392.), (13, 382.), (28, 530.), (42, 518.), (52, 500.), (58, 462.), (64, 372.)); x = X + k((0, 0.), (30, 0.), (36, 26.), (46, -34.), (54, 24.), (64, 118.)); roll = 180 + k((0, 0.), (30, 0.), (37, 7.), (46, -8.), (54, 12.), (64, 46.)); fold = k((0, 0.), (3, 1.), (13, .9), (30, .05), (64, .1)); sway = bump(t, 28, 38, 54, 64)
            fr = V(k((0, 0.), (30, 0.), (36, -60.), (40, -96.), (64, -96.)), 40 * S(PI * max(0, min(1, (t - 30) / 10))), 0); fl = V(k((0, 0.), (40, 0.), (50, -196.), (64, -196.)), 46 * S(PI * max(0, min(1, (t - 40) / 10))), 0)
            feet = {'L': (-104 + fl[0], fl[1] + 26 * k((56, 0.), (64, 1.)), -40), 'R': (104 + fr[0], fr[1] + 60 * k((55, 0.), (64, 1.)), -20, 0)}
            ex = {'belly': (24 * fold, 0, 6 * S(T * t / 20) * sway), 'hips': (26 * fold, 0, 0), 'neck': (-6 * fold - 4, 0, 0), 'head': (-10 * fold - 6 + k((0, 0.), (22, 0.), (28, 12.), (36, 0.)), k((0, 0.), (18, 0.), (24, 26.), (31, -26.), (38, 14.), (46, 0.)), 0), 'jaw': (k((0, 26.), (4, 4.), (30, 8.), (44, 28.), (64, 30.)), 0, 0), 'hair': (20 * damp(t, 0, 14, 12), 0, 12 * S(T * t / 22) * sway)}
            for n in 'LR': h_ = 35. * k((0, 0.), (3, 1.), (56, 1.), (64, 0.)); ex['arm'+n+'.move'] = (-SIDE[n] * h_, h_, 0.)          # he hangs from arms made to stand on: the shoulder drops and comes in, else a corner of it stands out over the back like a fin (seen in the client, 23 December, late)
            q = 1; sy = up; w = 60 * S(T * t / 14) * sway
            arms = {'L': (x - k((0, 300.), (3, 215.), (13, 220.), (30, 236.), (40, 280.), (64, 60.)), sy - k((0, -60.), (3, 200.), (13, 190.), (26, 60.), (32, 70.), (40, -10.), (64, 250.)) + w, -60 - k((0, 0.), (3, 60.), (26, 130.), (34, 60.), (64, 70.)), -.7, -.4, .5), 'R': (x + k((0, 300.), (3, 215.), (13, 220.), (30, 236.), (40, 280.), (64, 240.)), sy - k((0, -60.), (3, 200.), (13, 190.), (26, 60.), (32, 70.), (40, -10.), (64, 200.)) - w, -60 - k((0, 0.), (3, 60.), (26, 130.), (34, 60.), (64, 70.)), .7, -.4, .5)}
            arms = {n: tuple(float(z) for z in a) for n, a in arms.items()}
            return upright(x, up, -20 - 46 * fold, roll, -14 * fold, feet, arms, ex)
        u = (t - 64) / 36; roll = 226 + 134 * key(u, (0, 0.), (.12, .2), (.45, .93), (.6, 1.04), (.8, .985), (1, 1.), f=lambda z: z); x = key(u, (0, -78.), (.2, -10.), (.45, 12.), (.7, -5.), (1, 0.)); y = key(u, (0, 372.), (.12, 268.), (.25, 214.), (.5, 236.), (1, 245.)); e = 1 - key(u, (0, 0.), (.5, .8), (1, 1.)); r = roll - 360
        p = {'chest.move': (x, y - 250, 0), 'chest': (0, 0, r), 'belly': (0, 0, 8 * e), 'hips': (0, 0, 8 * e), 'neck': (0, 0, 0), 'head': (4, 0, 0), 'jaw': (30 * e, 0, 0), 'hair': (0, 0, 40 * damp(t, 70, 18, 14))}
        for n in 'LR': q = SIDE[n]; p['thigh'+n] = (-8 * e, 0, q * 10 * bump(u, .1, .3, .5, .9)); p['shin'+n] = (6 + (40 if q > 0 else 16) * e + 14 * bump(u, .4, .6, .7, 1), 0, 0); p['foot'+n] = (0, 0, 0)
        at = {}
        for n, a in (('R', .0), ('L', .16)): w = key(u, (a, 0.), (a + .13, 1.)); M, tt = R.frame(p, 'chest'); st = M @ V(SIDE[n] * 250, 90, -90) + tt; at[n] = w, st
        q_ = {}
        for n, (w, st) in at.items(): d = (st - HAND[n]) * (1 - w); d[1] = max(d[1], 0); q_[n] = tuple(float(z) for z in d)
        g_ = bump(u, -.02, .07, .2, .32); q_['L'] = tuple(V(*q_['L']) + V(70, 30, -190) * g_)          # the far hand comes round before his face, not through his skull
        p = hands(p, q_)
        if u < .3: p = between(slam(63.999), p, key(u, (0, .15), (.3, 1.)))
        for _ in range(26):
            if R.low(p, s, ['footL', 'footR', 'shinL', 'shinR', 'thighL', 'thighR']) >= 0: break
            a = p['hips']; p['hips'] = (a[0], a[1], a[2] + 3)
            for n in 'LR':
                if R.low(p, s, ['foot'+n]) < 0: c = p['shin'+n]; p['shin'+n] = (c[0] + 5, c[1], c[2])
        for n in 'LR':
            for _ in range(8):
                lo = R.low(p, s, ['hand'+n, 'fore'+n])
                if lo >= -1: break
                at = R.world(p, 'hand'+n) + V(0, 1 - lo, 0); R.reach(p, ARM[n], tuple(at), (SIDE[n] * .5, .8, .5)); M = R.frame(p, 'hand'+n)[0]; R.put(p, 'hand'+n, tuple(R.world(p, 'hand'+n)), (0, 0, 0)); p['hand'+n+'.move'] = (0, 0, 0)
        return seam(p)
    action('slam', slam, [2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3], priority=7)

    # ---- being hit: one elbow gives, the legs fly apart to catch him. 48 cycles
    def defend(t):
        k = lambda v, w=None: key(t, (0, 0.), (6, v), (14, v * .8 if w is None else w), (48, 0.)); j = damp(t, 6, 14, 12)
        p = {'chest.move': (k(-20), k(-36), k(16)), 'chest': (k(8), k(-7), k(-9)), 'belly': (k(8), 0, k(-7) + 3 * j), 'hips': (k(12), 6 * j, k(-10) + 6 * j), 'thighL': (k(22), 0, k(26)), 'thighR': (k(-16), 0, k(-22)), 'shinL': (6 + k(50), 0, 0), 'shinR': (8 + k(26), 0, 0), 'neck': (k(-8), k(10), 0), 'head': (k(-10), k(16), k(12)), 'jaw': (k(26), 0, 0), 'hair': (20 * j, 0, 26 * j)}
        return hands(p)
    action('defend', defend, [3, 3, 3, 4] + [4] * 5 + [5] * 3, priority=5)

    # ---- death: struck, the legs flung wide; one arm folds, he swings over it and hangs there; then both give, he drops on his shoulders and goes over backward. He lies on his back, the right way
    # round at last, and one leg comes down after the rest
    END = 205
    lie = {'chest.move': (0, -142, -170), 'chest': (88, 0, 4), 'belly': (2, 0, 0), 'hips': (2, 4, 0), 'thighL': (-6, 0, 12), 'thighR': (-16, 0, -10), 'shinL': (4, 0, 0), 'shinR': (30, 0, 0), 'footL': (10, 0, 20), 'footR': (0, 0, -16), 'neck': (-8, 10, 0), 'head': (-6, 24, 0), 'jaw': (16, 0, 0), 'hair': (0, 0, 0),
           'armL': (-30, 20, 40), 'armR': (-40, -30, -60), 'foreL': (0, 0, 10), 'foreR': (0, 0, -20)}
    R.lay(lie, s, {'chest': (6, 0, 8), 'belly': (12, 4, 6), 'hips': (12, 8, 6), 'thighL': (34, 16, 26), 'thighR': (40, 16, 26), 'shinL': (30, 6, 6), 'shinR': (40, 6, 6), 'footL': (30, 20, 30), 'footR': (30, 20, 30), 'neck': (20, 20, 14), 'head': (24, 24, 20), 'hair': (30, 10, 20), 'armL': (70, 60, 70), 'armR': (70, 60, 70), 'foreL': (50, 50, 50), 'foreR': (50, 50, 50), 'handL': (40, 40, 40), 'handR': (40, 40, 40)}, root='chest')
    seam(lie); print('lies', round(R.low(lie, s), 1), {k: tuple(round(x) for x in v) for k, v in lie.items()})
    def stand_(t):
        k = lambda *q: key(t, (0, 0.), *q); j = damp(t, 5, 16, 16); w = damp(t, 24, 22, 40)
        p = {'chest.move': (k((6, 10), (26, -44), (40, -50), (52, 26), (60, 20)), k((6, 6), (16, -20), (30, -62), (42, -54), (54, -80), (64, -138)), k((6, 14), (30, 4), (64, 20))), 'chest': (k((6, 9), (28, 0), (46, 6), (64, 26)), 0, k((6, -4), (28, -13), (42, -11), (54, 9), (64, 4))), 'belly': (k((6, 10), (28, -2), (64, 14)), 0, k((28, -12), (42, -6), (54, 10), (64, 2)) + 4 * w), 'hips': (k((6, 14), (28, -4), (64, 16)), 0, k((28, -16), (42, -6), (54, 14), (64, 2)) + 7 * w),
             'thighL': (k((6, 28), (28, -10), (46, 14), (64, 0)), 0, k((6, 30), (28, 20), (44, 34), (64, 14))), 'thighR': (k((6, 12), (28, 22), (46, -18), (64, 10)), 0, k((6, -30), (28, -40), (44, -14), (64, -14))), 'shinL': (6 + k((6, 40), (28, 24), (64, 40)), 0, 0), 'shinR': (8 + k((6, 20), (28, 54), (64, 30)), 0, 0), 'footL': (12 * j, 0, 0), 'footR': (-12 * j, 0, 0),
             'neck': (k((6, -14), (28, 14), (54, 26), (64, 58)), 0, 0), 'head': (k((6, -14), (28, 10), (54, 14), (64, 24)), k((28, 18), (44, -14), (64, 0)), 0), 'jaw': (k((6, 28), (30, 12), (44, 26), (64, 20)), 0, 0), 'hair': (14 * j, 0, 30 * j)}
        return hands(p, {'L': (k((48, 0), (64, 46)), 0, k((48, 0), (64, 20))), 'R': (k((26, 0), (32, -40), (64, -60)), 24 * bump(t, 24, 28, 28, 33), 0)})
    drop = stand_(64)
    over = between(drop, lie, .55); over['chest.move'] = (0, -98, -60); over['chest'] = (62, 0, 4); over['belly'] = (-10, 0, 2); over['hips'] = (-14, 0, 2); over['thighL'] = (-10, 0, 16); over['thighR'] = (-34, 0, -10); over['shinL'] = (14, 0, 0); over['shinR'] = (50, 0, 0); seam(over)
    late = dict(lie); late['thighR'] = (lie['thighR'][0] - 34, *lie['thighR'][1:]); late['shinR'] = (lie['shinR'][0] + 20, *lie['shinR'][1:]); late['chest.move'] = tuple(V(*lie['chest.move']) + V(0, 7, 0)); late['head'] = (lie['head'][0] - 14, *lie['head'][1:]); late['jaw'] = (30, 0, 0)
    knee = dict(lie); knee['thighR'] = (lie['thighR'][0] - 48, *lie['thighR'][1:]); knee['shinR'] = (lie['shinR'][0] + 62, *lie['shinR'][1:])
    def death(t):
        if t <= 64: p = stand_(t)
        elif t <= 76: p = between(drop, over, ((t - 64) / 12) ** 1.3)
        elif t <= 86: p = between(over, knee, ((t - 76) / 10) ** 1.4)
        elif t <= 91: p = between(knee, late, S(PI * .5 * (t - 86) / 5)); p['chest.move'] = tuple(V(*p['chest.move']) + V(0, 6 * S(PI * (t - 86) / 5), 0))
        elif t <= 118: p = between(late, knee, key(t, (91, 0.), (97, 1.), (106, 1.), (118, .6)))
        else: p = between(between(late, knee, .6), lie, key(t, (118, 0.), (130, 1.), f=lambda z: z * z))
        lo = R.low(p, s, BODYP)
        if t > 64 and lo < 0: p['chest.move'] = tuple(V(*p['chest.move']) + V(0, -lo, 0))
        p['body.fade'] = key(t, (0, 0.), (END - 40, 0.), (END - 8, 1.)); return p
    action('death', death, [3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4] + [3, 3, 3, 3, 2, 2, 2, 2, 2, 3] + [4] * 7 + [3, 3, 3, 3] + [6, 6, 8, 8, 8] + [4] * 8 + [8], priority=10, loop_frames=1)
