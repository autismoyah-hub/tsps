"""How the Unshorn moves. A real ram and a real bear where there is one; his own where only he does it: getting up hind end first with a field on his back, lying down on you, standing his wool on end.
Warnings are clips of their own, whole ticks long (30 cycles); the blow lands 8 cycles into the clip after it. The wool runs behind the body on springs (`trail`)."""
import math, os
import numpy as np
from osrskit.rig import key, strike, gait, carriage, more, fall, ease, rot
from rig_ram import LEGS, BACK
sin, cos, tau = math.sin, math.cos, math.tau
NAME = ['FL', 'FR', 'HL', 'HR']; LIE = -268          # how far down he lies


def animate(R, s):
    R.fade('body', [s.glows['body']]); R.fade('clod', [s.glows['clod']]); R.skin = s; J = R.J
    P0 = {n: np.array(l[1], float) for n, l in zip(NAME, LEGS)}; AN = {n: np.array(J[l[0][2]]['pivot'], float) - P0[n] for n, l in zip(NAME, LEGS)}; REST = {n: np.array(J[l[0][1]]['pivot'], float) for n, l in zip(NAME, LEGS)}
    LEN = {n: math.dist(J[l[0][0]]['pivot'], J[l[0][1]]['pivot']) + math.dist(J[l[0][1]]['pivot'], J[l[0][2]]['pivot']) for n, l in zip(NAME, LEGS)}
    pole = {'FL': (.1, .1, 1), 'FR': (-.1, .1, 1), 'HL': (.1, .1, 1), 'HR': (-.1, .1, 1)}; CL = np.array(J['clod']['pivot'], float)

    def limbs(p, at=None, tip=None, free=(), stiff=False):
        """feet to their places (x, up, back); the body gives way where a leg that stands is too short. free: legs that hang or fold, still brought to `at`, but nobody waits for them"""
        at = {**{n: tuple(P0[n]) for n in NAME}, **(at or {})}; tip = tip or {}; w = {n: np.array(at[n], float) + rot(tip.get(n, 0), 0, 0) @ AN[n] for n in NAME}
        for _ in range(24):
            worst = 0
            for n, l in zip(NAME, LEGS):
                if n in free: continue
                d = w[n] - R.world(p, l[0][0]); L = np.linalg.norm(d); over = L - .992 * LEN[n]
                if over > .5: v = d / L * over * .6; v[1] *= .3 if stiff else 1; p['pelvis.move'] = tuple(a + b for a, b in zip(p.get('pelvis.move', (0, 0, 0)), v)); worst = max(worst, over)
            if worst < .6: break
        for n, l in zip(NAME, LEGS): R.reach(p, l[0], tuple(w[n]), pole[n]); R.put(p, l[0][2], tuple(w[n]), (tip.get(n, 0), 0, 0)); p[l[0][2] + '.move'] = (0, 0, 0); R.share(p, l[0][0], n + 'x')
        return p

    def dress(p, clod=None, jaw=None, floor=True):
        if floor:
            for _ in range(14):
                if R.low(p, s, ['jaw', 'head']) > 4: break
                more(p, neck=(2.2, 0, 0), head=(3.0, 0, 0))
        for l, n in zip(LEGS, NAME): R.share(p, l[0][0], n + 'x')
        if clod is None: R.put(p, 'clod', R.world(p, 'chest', (0, 340, -120))); p['clod.scale'] = (.02, .02, .02)
        if jaw is not None: p = more(p, jaw=(jaw, 0, 0))
        return p

    def hoof(p, n, dy=0., dz=0., dx=0., tip=0.):
        """one foot off its place"""
        l = LEGS[NAME.index(n)]; w = np.array(R.world(p, l[0][2])) + (dx, dy, dz); R.reach(p, l[0], tuple(w), pole[n]); R.put(p, l[0][2], tuple(w), (tip, 0, 0)); p[l[0][2] + '.move'] = (0, 0, 0); return p

    def trail(K, per=24., damp=.34, k=1., loop=None):
        """The wool behind the body: each of its four pieces hangs on a spring from the joint it lies on. K: {cycle: pose}; loop: the length, when it goes round"""
        ts = sorted(K)
        for w, par in (('wC', 'chest'), ('wM', 'mid'), ('wL', 'loin'), ('wP', 'pelvis'), ('tail', 'pelvis')):
            X = np.array([R.world(K[t], w) for t in ts]); T = np.arange(0, ts[-1] + 1); Y = np.array([np.interp(T, ts, X[:, i]) for i in range(3)]).T
            if loop: Y = np.vstack([Y, Y, Y, Y])
            x, v = Y[0].copy(), np.zeros(3); om = tau / per; out = []
            for y in Y: v += om * om * (y - x) - 2 * damp * om * v; x += v; out.append(x - y)
            out = np.array(out)[-len(T):] if loop else np.array(out)
            for t in ts:
                d = 34 * np.tanh(out[int(t - ts[0])] * k / 34) * (.35 if w == 'tail' else 1) if t - ts[0] < len(out) else np.zeros(3); M = R.frame(K[t], J[w]['parent'])[0]; m = M.T @ d; o = K[t].get(w + '.move', (0, 0, 0)); K[t][w + '.move'] = tuple(float(a + b) for a, b in zip(o, m)); r = K[t].get(w, (0, 0, 0)); K[t][w] = (r[0] - .16 * d[1], r[1], r[2] + .20 * d[0])
        return K

    def steady(name, f, L, hold=3, **kw): R.clip(name, L, trail({t: f(t) for t in range(0, L, hold)}, loop=L), loop=True, hold=[hold] * (L // hold), ease='hold', **kw) if False else R.sampled(name, (lambda K: lambda t: K[int(t) % L])(trail({t: f(t) for t in range(0, L, hold)}, loop=L)), L, hold, **kw)
    def once(name, f, T, L, prio=7, **kw): K = trail({t: f(t) for t in T}); R.clip(name, L, K, hold=[b - a for a, b in zip(T, T[1:] + [L])], ease='hold', priority=prio, **kw)
    def split(f, warn, name, L, prio=7):
        """one movement f(t) cut into the warning and the blow: the springs run through"""
        A = list(range(0, warn, 3)); B = [*range(0, 18, 2), *range(18, L, 3)]; K = trail({**{t: f(t) for t in A}, **{warn + t: f(warn + t) for t in B}})
        R.clip(name + '_warn', warn, {t: K[t] for t in A}, hold=[3] * len(A), ease='hold', priority=prio); R.clip(name, L, {t: K[warn + t] for t in B}, hold=[b - a for a, b in zip(B, B[1:] + [L])], ease='hold', priority=prio)

    # ---------------------------------------------------------------- he stands and chews
    def idle(t):
        u = t / 150; b = sin(tau * u); c = sin(tau * u - .9); look = sin(tau * u - .5); ch = sin(tau * t / 25.) * (1 if t < 100 else .25)
        p = {'pelvis.move': (3 * c, -5 + 4 * b, 0), 'pelvis': (.5 * b, 0, .5 * c), 'mid': (.6 * b, .6 * look, 0), 'chest': (1.1 * c, 1.0 * look, -.5 * c), 'neck': (-1.4 * c, 4 * look, 0), 'head': (2 * sin(tau * u - 1.6), 6 * look, 1.4 * look), 'jaw': (-1.4 - 1.4 * ch, 0, 0)}; tw = max(0, 1 - abs(t - 116) / 8)
        p['earL'] = (0, 3 * c - 18 * tw, -8 * tw); p['earR'] = (0, -3 * c + 14 * max(0, 1 - abs(t - 40) / 8), 0); return dress(limbs(p))
    steady('idle', idle, 150, 5); I0 = idle(0)

    def weight(p, u):          # each fore foot takes him all at once: shoulders drop, the head goes on down and is caught; then he is lifted off it slowly
        a = lambda lag: max(0., 1 - ((2 * u - lag) % 1) / .55) ** 2 * min(1, ((2 * u - lag) % 1) / .10); m_ = p.get('pelvis.move', (0, 0, 0)); p['pelvis.move'] = (m_[0], m_[1] - 13 * a(PH), m_[2])
        for j, v in (('chest', (-3.5 * a(PH), 0, 0)), ('neck', (-6 * a(PH + .06), 0, 0)), ('head', (-9 * a(PH + .12), 0, 0)), ('pelvis', (-1.5 * a(PH), 0, 0))): p[j] = tuple(x + y for x, y in zip(p.get(j, (0, 0, 0)), v))
        return p
    PH = .0
    body = carriage(LEGS, BACK, 'heavy', between=['loin', 'mid'], neck=['neck'], head='head', low=.055, bob=.072, side=.085, roll=11, shoulders=15, hips=13, nod=17); fell = lambda u, lag: (lambda v: sin(tau * v + .55 * sin(tau * v)))(2 * u - lag); wv = lambda u, lag, a: a * sin(tau * (2 * u - lag))
    g = gait(R, LEGS, 84, 4 / .78125, .60, 74, lambda u: weight(more(body(u), loin=(wv(u, .1, 1.6), 0, 0), mid=(wv(u, .2, -2.2), 2.5 * sin(tau * (u - .1)), 0), chest=(wv(u, .34, 2.8), -3 * sin(tau * (u - .2)), 0), neck=(-6 * fell(u, .50), 5 * sin(tau * (u - .3)), 0), head=(8 * fell(u, .68), 5 * sin(tau * (u - .44)), 6 * sin(tau * (u - .36))), jaw=(-3 + 2 * sin(tau * (2 * u - .7)), 0, 0), earL=(0, 9 * sin(tau * (2 * u - .8)), 0), earR=(0, -9 * sin(tau * (2 * u - .85)), 0)), u))          # travel: he is drawn at 100 of 128
    def jog(p, t):          # the coat goes on after the body has stopped falling: it sits down on every step and swings from side to side
        for i, w in enumerate(('wC', 'wM', 'wL', 'wP')): q = sin(tau * (2 * t / 84 - .30 - .09 * i)); p[w + '.scale'] = (1 - .022 * q, 1 + .040 * q, 1 - .010 * q); a = p.get(w, (0, 0, 0)); p[w] = (a[0], a[1], a[2] + 3.4 * sin(tau * (t / 84 - .20 - .05 * i)))
        return p
    steady('walk', lambda t: jog(dress(g(t)), t), 84, 3); print('walk reach', round(g.reach, 2))
    kw = dict(between=['loin', 'mid'], stand=I0, neck=['neck'], head='head', skin=s)

    # ---------------------------------------------------------------- the plain blow: a toss of the horns
    a0 = strike(R, LEGS, BACK, 'toss', k=1.05, flex=1.75, step=1.2, **kw); K0 = trail({t: dress(more(a0(t), jaw=(key(t, (0, 0), (a0.top, -6), (a0.hit, -10), (a0.length, 0)), 0, 0))) for t in a0.times}); R.clip('attack', a0.length, K0, hold=a0.hold, ease='hold', priority=6)

    # ---------------------------------------------------------------- the butt: he goes back, the chin on the breast and the horns to you, holds, and comes (120 + 60, lands at 128)
    def butt(t):
        back = key(t, (0, 0), (14, .85), (30, 1.15), (52, .9), (66, .10), (78, .5), (94, .95), (110, .75), (118, .55), (123, -.4), (128, -2.1), (134, -2.4), (144, -2.0), (162, -1.0), (178, 0)); low = key(t, (0, 0), (13, .95), (22, 1.2), (34, .75), (44, .4), (54, .7), (66, -.15), (78, .7), (92, .5), (108, -.15), (118, -.25), (123, -.1), (128, -.1), (134, -.2), (142, .0), (152, .35), (164, .2), (178, 0)); tuck = key(t, (0, 0), (14, .25), (34, .9), (50, .75), (63, -.55), (72, -.35), (88, .7), (100, 1.1), (119, 1.2), (126, 1.05), (129, .5), (135, -1.15), (144, -.9), (160, .1), (178, 0))
        tilt = key(t, (0, 0), (34, 6), (52, 5), (66, -3), (80, 5), (94, 26), (108, 44), (118, 47), (123, 25), (128, -7), (133, -9), (141, -5), (150, 6), (158, 9), (168, -3), (178, 0)); aside = key(t, (0, 0), (12, -13), (26, -21), (40, -9), (52, 8), (66, 0)) if t < 66 else 0; home = key(t, (132, 0), (138, 1), (160, .8), (174, 0)) * sin((t - 132) * .34) if t > 132 else 0; wig = key(t, (30, 0), (38, 1), (52, .6), (60, 0), (100, 0), (108, 1), (117, .6), (121, 0)) if 30 < t < 121 else 0; b = lambda lag, a: a * wig * sin((t - lag) * .33)          # a ram stands up on his hind legs before he strikes
        q = {'pelvis.move': (b(0, 7), -8 - 60 * low, 104 * back), 'pelvis': (tilt - 5 * min(1, max(0, low)) * (t < 60), b(1, 3.4) - .45 * aside + 3 * home, b(2, 3) - .3 * aside), 'loin': ((.04 if tilt > 0 else .25) * tilt, 0, 0), 'mid': ((.02 if tilt > 0 else .35) * tilt - 7 * back * (t < 94), 0, 0), 'chest': ((.10 if tilt > 0 else -.9) * tilt - 9 * low, b(4, 3) + .8 * aside - 7 * home, b(5, -3) + .5 * aside - 5 * home), 'neck': (-16 * tuck, b(6, 4) + .7 * aside - 13 * home, 0), 'head': (-34 * tuck, b(8, 7) + .6 * aside - 18 * home, b(7, 8) - .5 * aside + 9 * home), 'jaw': (-.4 - 9 * max(0, -tuck), 0, 0), 'earL': (0, 16 * tuck, 0), 'earR': (0, -16 * tuck, 0)}
        st = lambda n, a, b, c, d, dz: tuple(P0[n] + (0, 46 * max(0, sin(math.pi * min(1, max(0, (t - a) / (b - a))))) + 40 * max(0, sin(math.pi * min(1, max(0, (t - c) / (d - c))))), dz * key(t, (a, 0), (b, 1), (c, 1), (d, 0))))
        at = {'HL': st('HL', 3, 14, 152, 166, 96), 'HR': st('HR', 11, 23, 162, 176, 80), 'FL': st('FL', 119, 128, 146, 160, -190), 'FR': st('FR', 116, 126, 156, 172, -140)}
        stamp_ = max(0, sin(math.pi * min(1, max(0, (t - 56) / 12)))); at['FR'] = tuple(np.array(at['FR']) + (0, 70 * stamp_, -40 * stamp_)); air = max(0, tilt - 7) if t < 128 else 0
        if air > .5:
            for m_, k_ in (('FL', 1.0), ('FR', .82)): at[m_] = tuple(P0[m_] + (0, 7.4 * air * k_ + 6 * sin(t * .5 + k_ * 9) * air / 26, 46 + 3.0 * air))          # the fore feet hang, folded, and paddle
        return dress(limbs(q, at=at, tip={'FL': -30 * min(1, air / 12), 'FR': -42 * min(1, air / 12)}, free=('FL', 'FR') if air > .5 else ()))          # the false start: one foot comes up and is put down hard
    split(butt, 120, 'butt', 60)

    # ---------------------------------------------------------------- the clod: he paws the field, twice, and the third time it comes at you (90 + 60, leaves the hoof at 97)
    def paw(t):
        lean = key(t, (0, 0), (12, 1), (88, 1), (100, .5), (118, .2), (138, 0)); H = [(0, (0, 0, 0)), (10, (0, 74, -30)), (18, (0, 40, -86)), (24, (0, 2, -70)), (34, (0, -4, 60)), (42, (0, 60, 40)), (50, (0, 66, -60)), (56, (0, 2, -80)), (66, (0, -6, 66)), (74, (0, 52, 74)), (86, (0, 30, 92)), (92, (0, -2, 60)), (97, (0, 60, -120)), (102, (0, 128, -160)), (112, (0, 80, -90)), (124, (0, 0, 0)), (150, (0, 0, 0))]
        h = tuple(key(t, *[(a, b[i]) for a, b in H]) for i in range(3)); dig = sin(math.pi * min(1, max(0, (t - 24) / 12))) + sin(math.pi * min(1, max(0, (t - 56) / 12))); thr = key(t, (86, 0), (97, 1), (106, .55), (116, -.35), (128, -.15), (140, 0)) if t > 86 else 0; home = key(t, (108, 0), (116, 1), (134, .7), (147, 0)) * sin((t - 108) * .30) if t > 108 else 0
        q = {'pelvis.move': (-30 * lean + 14 * dig, -8 - 24 * lean + 10 * dig - 14 * thr, 26 * lean + 30 * dig - 74 * thr), 'pelvis': (6 * lean - 7 * dig - 9 * thr, -9 * lean + 5 * dig + 8 * thr, -5 * lean + 3 * dig + 6 * thr), 'loin': (-3 * lean + 3 * dig + 6 * thr, 5 * lean, 0), 'mid': (-5 * lean + 5 * dig + 9 * thr, 9 * lean - 7 * dig - 9 * thr, 3 * lean), 'chest': (-9 * lean + 7 * dig + 14 * thr, 11 * lean - 9 * dig - 14 * thr + 7 * home, 7 * lean - 6 * dig - 8 * thr), 'neck': (-9 * lean - 6 * dig + 16 * thr, 9 * lean - 8 * dig + 11 * home, 0), 'head': (-14 * lean - 9 * dig + 30 * thr, 10 * lean - 12 * dig - 10 * thr + 17 * home, -8 * lean + 10 * dig - 10 * home), 'jaw': (-.4 - 9 * thr, 0, 0), 'earL': (0, 8 * lean, 0), 'earR': (0, -8 * lean, 0)}
        p = limbs(q, at={'FL': tuple(P0['FL'] + h)}, tip={'FL': key(t, (0, 0), (12, -34), (24, 0), (36, 26), (50, -30), (56, 0), (68, 26), (88, 34), (97, -30), (112, -20), (124, 0), (150, 0))}, free=('FL',)); up = 26 <= t < 98
        p = dress(p, clod=up or None)
        if up: g_ = key(t, (26, .05), (36, .8), (58, .9), (68, 1.6), (98, 1.7)); R.put(p, 'clod', tuple(np.array(R.world(p, 'FL2')) + (0, -34 if t < 88 else -10, -20 if t < 88 else -40))); p['clod.scale'] = (g_, g_, g_); p['clod.fade'] = -1
        return p
    split(paw, 90, 'clod', 60)

    # ---------------------------------------------------------------- he lies down again: hips back, up on all four, a little rear, and flat; the wool spreads and the ground takes it (210 + 102, lands at 218)
    ch = strike(R, LEGS, BACK, 'chop4', k=.40, nod=.5, length=107, flex=1.6, step=1.4, drive=.10, **kw)
    def lie(t):
        up = key(t, (0, 0), (15, -.55), (28, -.6), (50, 1), (128, 1.04), (142, .3), (156, -.95), (168, -.7), (196, -.78), (208, -.35), (212, -.6), (218, -4.0), (224, -4.25), (231, -3.7), (240, -4.0), (258, -4.0), (274, -1.1), (286, -.9), (298, .15), (312, 0)); rear = key(t, (0, 0), (15, -.4), (28, -.5), (50, 1), (126, 1.05), (142, .1), (150, 0), (312, 0)); w = key(t, (50, 0), (70, 1), (118, 1), (132, 0)) if 50 < t < 132 else 0; kn = key(t, (134, 0), (156, 1), (210, 1), (217, .2), (221, 0), (258, 0), (273, 1), (286, .9), (299, 0)) if 134 < t < 299 else 0; nose = key(t, (150, 0), (162, 1), (196, 1), (206, 0)) if 150 < t < 206 else 0; sit = key(t, (0, 0), (14, 1), (28, .9), (48, 0), (312, 0))
        q = {'pelvis.move': (7 * w * sin(t * .1), -6 + 66 * up, 74 * sit - 20 * rear), 'pelvis': (16 * rear - 5 * sit, 1.6 * w * sin(t * .1 + 1), 1.5 * w * sin(t * .13)), 'loin': (3 * rear, 0, 0), 'mid': (4 * rear, 0, 0), 'chest': (5 * rear - 4 * sit, 2 * w * sin(t * .1 - .4), 1.6 * w * sin(t * .13 - .5)), 'neck': (8 * rear + 5 * w * sin(t * .16 - 1), 7 * w * sin(t * .1 - .9), 0), 'head': (-10 * rear + 4 * sit + 8 * w * sin(t * .16 - 1.8), 11 * w * sin(t * .1 - 1.3), 7 * w * sin(t * .13 - 1)), 'jaw': (-.6 - 9 * max(0, rear), 0, 0)}
        # sheep kneel first: the fore legs go, the rump stands in the air while he looks where to lie, and then the rump comes down
        land_ = -33 * kn + (key(t, (208, 0), (212, -4), (218, 9), (224, -4), (231, 2), (238, 0)) if 208 < t < 238 else 0); grind = key(t, (224, 0), (232, 1), (258, .8), (268, 0)) if 224 < t < 268 else 0; gr = lambda lag, a: a * grind * sin((t - lag) * .29)
        q['pelvis'] = tuple(np.array(q['pelvis']) + (land_, gr(0, 3), gr(1, 8))); q['mid'] = tuple(np.array(q['mid']) + (.35 * land_ + 5 * (kn - .5) * (kn > 0) * 0, gr(4, -4) + 4 * nose * sin(t * .17), gr(4, 3))); q['chest'] = tuple(np.array(q['chest']) + (-.45 * land_, gr(7, 6) + 7 * nose * sin(t * .17 - .5), gr(6, 7) + 6 * nose * sin(t * .17 - .3))); q['neck'] = tuple(np.array(q['neck']) + (-.7 * land_ - 8 * nose, gr(10, 9) + 12 * nose * sin(t * .17 - .9), 0)); q['head'] = tuple(np.array(q['head']) + (-.6 * land_ - 10 * nose * (1 + .5 * sin(t * .34)) + (key(t, (198, 0), (210, 24), (216, 20), (224, -20), (231, 9), (240, 0)) if 198 < t < 240 else 0), gr(13, 14) + 16 * nose * sin(t * .17 - 1.3), gr(12, 10) + 9 * nose * sin(t * .17 - 1.1)))
        down = key(t, (212, 0), (219, 1), (270, 1), (292, 0)) if 212 < t < 292 else 0; q['neck'] = tuple(np.array(q['neck']) + (10 * down, 0, 0)); q['head'] = tuple(np.array(q['head']) + (12 * down, 0, 0))
        fr = max(0, rear) * 96; fold = kn * (1 - down) if down < 1 else 0; at = {n: tuple(P0[n] + np.array(((1 if n[1] == 'L' else -1) * 54 * down, 6 * down + (fr if n[0] == 'F' and t < 212 else 0), (-96 if n[0] == 'F' else 18) * down + (92 * fold if n[0] == 'F' else 0)))) for n in NAME}
        p = limbs(q, at=at, tip={n: 0 for n in NAME}, free=NAME if down > .02 else ('FL', 'FR') if fr > 2 or fold > .02 else ())
        sp = 1 + .13 * key(t, (214, 0), (221, 1), (230, .55), (244, .8), (268, .7), (292, 0)) if 214 < t < 292 else 1 - .03 * max(0, up) * (t < 212)
        for j in ('wC', 'wM', 'wL', 'wP'): p[j + '.scale'] = (sp, 1 - (sp - 1) * .8, 1 + (sp - 1) * .4)
        return dress(p)
    split(lie, 210, 'lie', 102)

    # ---------------------------------------------------------------- the wool stands on end: he shivers from the tail to the ears, faster, and it swells until he is half as big again; then it goes off, and hangs (150 + 60, goes off at 158)
    def bristle(t):
        g_ = key(t, (0, 0), (20, .12), (60, .45), (110, .85), (150, 1), (157, 1.06), (161, -.16), (170, .1), (184, -.04), (208, 0)); f = 1.0 + .5 * min(1, t / 130); sh = key(t, (0, 0), (12, .5), (70, .8), (150, 1.3), (157, 1.3), (162, 0)) if t < 162 else 0; hun = key(t, (0, 0), (26, 1), (150, 1.15), (158, 1.2), (164, -.5), (178, .1), (208, 0)); S_ = lambda lag, a: a * sh * sin((t - lag) * f)
        q = {'pelvis.move': (S_(0, 8), -8 - 40 * hun, 34 * hun), 'pelvis': (-8 * hun, S_(0, 4), S_(1, 6)), 'loin': (4 * hun, S_(1, 3), S_(2, 4)), 'mid': (6 * hun, S_(2, 4), S_(3, 4)), 'chest': (-9 * hun, S_(4, 6), S_(5, 7)), 'neck': (9 * hun, S_(6, 6), 0), 'head': (-24 * hun, S_(8, 9), S_(9, 11)), 'jaw': (-.4 - 8 * max(0, -hun), 0, 0), 'earL': (0, 10 * hun, -16 * hun), 'earR': (0, -10 * hun, 16 * hun)}
        p = limbs(q)
        for i, j in enumerate(('wP', 'wL', 'wM', 'wC')):          # it runs from the tail forward
            e = key(max(0, t - 9 * i), (0, 0), (20, .12), (60, .45), (110, .85), (150, 1), (157, 1.06), (161, -.16), (170, .1), (184, -.04), (208, 0)) if t < 158 else g_; p[j + '.scale'] = (1 + .20 * e, 1 + .15 * e, 1 + .13 * e); p[j] = (0, 0, S_(3 * i, 1.6)); z_ = 1 + .50 * max(-.1, e); p['s' + j[1] + '.scale'] = (z_, 1 + (z_ - 1) * .62, 1 + .1 * e)
        return dress(p)
    split(lambda t: bristle(t * 150 / 180 if t < 180 else t - 30), 180, 'bristle', 60)

    # ---------------------------------------------------------------- shorn, he has nothing to lie on you with: he backs, and runs (120 + 90, over the lane from 122 to 134)
    def rush(t):
        z = key(t, (0, 0), (16, 60), (40, 118), (112, 130), (120, 142), (134, -470), (142, -505), (158, -480), (174, -250), (180, -240), (197, -6), (210, 0), f=lambda a: a) if t >= 112 else key(t, (0, 0), (16, 60), (40, 118), (112, 130)); low = key(t, (0, 0), (30, 1), (114, 1.1), (124, .5), (134, .7), (142, -.3), (156, 0), (210, 0)); tuck = key(t, (0, 0), (34, 1), (132, 1.05), (140, -.5), (152, 0), (210, 0)); w = key(t, (40, 0), (54, 1), (106, 1), (116, 0)) if 40 < t < 116 else 0
        q = {'pelvis.move': (4 * w * sin(t * .3), -8 - 40 * low, z), 'pelvis': (-4 * low, 2 * w * sin(t * .3), 0), 'chest': (-6 * low, 2 * w * sin(t * .3 - .6), 0), 'neck': (-15 * tuck, 0, 0), 'head': (-30 * tuck, 4 * w * sin(t * .3 - 1), 0), 'jaw': (-.4 - 8 * max(0, -tuck), 0, 0), 'earL': (0, 14 * tuck, 0), 'earR': (0, -14 * tuck, 0)}
        gal = key(t, (112, 0), (120, 8), (125, -8), (130, 9), (135, -9), (142, 8), (152, -3), (162, 0)) if 112 < t < 162 else 0; hop = next((sin(math.pi * (t - a) / (b - a)) for a, b in ((159, 175), (181, 198)) if a < t < b), 0); sq = key(t, (150, 0), (158, 1), (162, 0), (175, 0), (178, 1), (182, 0), (197, 0), (201, 1), (210, 0)) if 150 < t < 210 else 0; hp = next((math.cos(math.pi * (t - a) / (b - a)) for a, b in ((159, 175), (181, 198)) if a < t < b), 0)
        q['pelvis'] = tuple(np.array(q['pelvis']) + (gal + 11 * hp, 0, 0)); q['pelvis.move'] = tuple(np.array(q['pelvis.move']) + (0, 14 * abs(gal) / 9 + 62 * hop - 46 * sq, 0)); q['loin'] = (-.9 * gal - 5 * hop + 5 * sq, 0, 0); q['mid'] = (-1.0 * gal - 6 * hop + 6 * sq, 0, 0); q['chest'] = tuple(np.array(q['chest']) + (.5 * gal - 5 * hp, 0, 0)); q['neck'] = tuple(np.array(q['neck']) + (-.8 * gal - 8 * hp - 6 * sq, 0, 0)); q['head'] = tuple(np.array(q['head']) + (-.7 * gal + 9 * hop - 12 * sq, 0, 0))
        def at(n):
            i = NAME.index(n); pz = P0[n].copy()
            if t < 42: k = min(1, max(0, (t - 4 - 8 * i) / 12)); return tuple(pz + (0, 40 * sin(math.pi * k), 118 * k))
            if t < 118: pawing = n == 'FR' and w > .3; c = (t % 26) / 26; return tuple(pz + (0, 34 * max(0, sin(tau * c)) * pawing, 118 + (34 * -cos(tau * c)) * pawing))
            if t < 142: ph = tau * ((t - 118) / 12. + (.0, .12, .5, .62)[i]); return tuple(pz + (0, 62 * max(0, sin(ph)), min(142, z) + 96 * cos(ph)))
            if t < 210: e_ = 26 * hp * (1 if n[0] == 'H' else -1); return tuple(pz + (0, max(0, 58 * hop + e_ * (hop > 0)), z + (34 if n[0] == 'F' else -34) * hop))          # fore and hind drawn together under him in the air
            return tuple(pz)
        return dress(limbs(q, at={n: at(n) for n in NAME}, free=NAME if 118 <= t < 142 or hop > .05 else ()))
    split(lambda t: rush(t * 112 / 142 if t < 142 else t - 30), 150, 'rush', 90)

    # ---------------------------------------------------------------- the fleece is off (120): he stands bent under what is no longer there, shakes himself from the ears to the tail, and is taller than he was
    def shear(t):
        low = key(t, (0, 1), (14, 1.1), (40, .3), (60, 0), (90, -.35), (120, 0)); w = key(t, (16, 0), (30, 1), (62, .9), (78, 0)) if 16 < t < 78 else 0; f = lambda lag, a: a * w * sin((t - lag) * .62); hi = key(t, (74, 0), (90, 1), (104, .9), (120, 0)) if t > 74 else 0
        q = {'pelvis.move': (f(6, 9), -6 - 84 * low, 14 * low), 'pelvis': (-3 * low, f(8, 4), f(9, 9)), 'loin': (-2 * low, f(6, 3), f(7, 5)), 'mid': (-2 * low, f(5, 4), f(5, 5)), 'chest': (-6 * low + 5 * hi, f(3, 6), f(4, 8)), 'neck': (-10 * low + 14 * hi, f(1, 7), 0), 'head': (-14 * low + 12 * hi, f(0, 14), f(0, 18)), 'jaw': (-.6 - 24 * hi - 6 * w, 0, 0), 'earL': (0, f(-2, 26), f(-2, 20)), 'earR': (0, f(-2, 26), f(-2, 20))}; return dress(limbs(q))
    once('shear', shear, list(range(0, 120, 3)), 120)

    def block(t):
        w = key(t, (0, 0), (6, 1), (12, .8), (22, .35), (34, -.1), (48, 0)); q = {'pelvis.move': (-14 * w, -6 - 20 * w, 40 * w), 'pelvis': (3 * w, 4 * w, -3 * w), 'mid': (2 * w, -3 * w, 0), 'chest': (4 * w, -6 * w, 4 * w), 'neck': (8 * w, -8 * w, 3 * w), 'head': (9 * w, -12 * w, 8 * w), 'jaw': (-.6 - 16 * w, 0, 0), 'earL': (0, -14 * w, 0), 'earR': (0, 14 * w, 0)}
        return dress(limbs(q, at={'FR': tuple(P0['FR'] + (0, 38 * max(0, sin(math.pi * min(1, t / 14))), 36 * key(t, (0, 0), (12, 1), (30, 1), (42, 0))))}))
    once('block', block, list(range(0, 48, 3)), 48, prio=5)

    d = fall(R, s, LEGS, [], BACK, 'side', stand=I0, neck=['neck'], head='head', between=['loin', 'mid'], tail=['tail'], also=['jaw'], pace=1.5)
    R.clip('death', d.length, {t: dress({**d(t), 'body.fade': key(t, (0, 0), (d.length - 36, 0), (d.length - 6, 1))}, floor=False) for t in d.times}, hold=d.hold, ease='hold', priority=10, loop_frames=1); print('death', d.length)

    # ---------------------------------------------------------------- asleep: a hill. The legs folded under it, the head out of sight under the front of the wool
    FOLD = {n: P0[n] + np.array(((26 if n[1] == 'L' else -26), LIE + 200, (120 if n[0] == 'F' else -90))) for n in NAME}
    def bed(k=1.): return {'pelvis.move': (0, LIE * k, 0), 'neck': (-52 * k, 0, 0), 'neck.move': (0, 40 * k, 150 * k), 'neck.scale': (1 - .55 * k,) * 3, 'head': (-58 * k, 0, 0), 'head.scale': (1 - .34 * k,) * 3, 'jaw': (0, 0, 0)}
    def asleep(t=0): return dress(limbs(bed(), at={n: tuple(v) for n, v in FOLD.items()}, free=NAME), floor=False)
    animate.asleep = asleep; R.sampled('asleep', lambda t: asleep(), 60, 30)
    # he gets up as sheep do, hind end first: the hill tips, stands on its nose, and comes level; then the head comes out from under it, and he shakes, and says so (270)
    def wake(t):
        tr = key(t, (0, .3), (30, 1), (50, .5), (90, .15), (150, 0)); j = lambda k, a=1.: a * tr * sin(t * 1.1 + k); rump = key(t, (24, 0), (74, 1), (96, 1), (134, 1), (270, 1)); fore = key(t, (92, 0), (138, 1), (150, 1.05), (164, 1), (270, 1)); hd_ = key(t, (112, 0), (156, .86), (170, 1), (270, 1)); w = key(t, (182, 0), (194, 1), (222, .9), (236, 0)) if 182 < t < 236 else 0; f = lambda lag, a: a * w * sin((t - lag) * .60); call = key(t, (230, 0), (241, 1.25), (258, 1.15), (270, 0)) if t > 230 else 0
        pit = -29 * (rump - fore); y = LIE * (1 - (rump * .5 + fore * .5)); q = {'pelvis.move': (j(0, 3) + f(6, 8), y + (rump - fore) * 78 - 5 * (rump * fore), -34 * (rump - fore)), 'pelvis': (pit + j(1), f(8, 3), j(2, 1.5) + f(9, 8)), 'loin': (0, f(6, 2), f(7, 4)), 'mid': (0, f(5, 3), f(5, 4)), 'chest': (4 * call, f(3, 5), f(4, 7)), 'neck.move': (0, 40 * (1 - hd_), 150 * (1 - hd_)), 'neck.scale': (1 - .55 * (1 - hd_),) * 3, 'head.scale': (1 - .34 * (1 - hd_),) * 3, 'neck': (-52 * (1 - hd_) + 10 * call - .5 * pit * hd_, f(1, 6), 0), 'head': (-58 * (1 - hd_) + 14 * call - .4 * pit * hd_, f(0, 12), f(0, 16)), 'jaw': (-.6 - 32 * call - 5 * w, 0, 0), 'earL': (0, f(-2, 26), f(-2, 18)), 'earR': (0, f(-2, 26), f(-2, 18))}
        def at(n, a, b): k = ease(min(1, max(0, (t - a) / (b - a)))); v = FOLD[n] + (P0[n] - FOLD[n]) * k; v[1] += 40 * sin(math.pi * k); return tuple(v)
        T_ = {'HL': (30, 58), 'HR': (40, 70), 'FL': (96, 122), 'FR': (108, 136)}; return dress(limbs(q, at={n: at(n, *T_[n]) for n in NAME}, free=[n for n in NAME if t < T_[n][1]]), floor=t > 160)
    once('wake', wake, list(range(0, 270, 3)), 270, prio=9)
    # ---------------------------------------------------------------- 23 December, evening: springs under the back, laid over all of it (R.follow): the hips lead, and what hangs on him comes behind
    TR = ['pelvis', 'loin', 'mid', 'chest', 'neck', 'head']; FEET = [l[0] for l in LEGS]; WOOL = {'wP': (26, .6, 11), 'wL': (28, .6, 11), 'wM': (30, .6, 11), 'wC': (30, .6, 11), 'sP': (22, .9, 17), 'sL': (22, .9, 17), 'sM': (22, .9, 17), 'sC': (22, .9, 17), 'tail': (18, 1.5, 40), 'earL': (13, 1.2, 30), 'earR': (14, 1.2, 30)}
    CALM = {k: (a, b, c * (.45 if k[0] in 'ws' else 1)) for k, (a, b, c) in WOOL.items()}          # where he wrings himself round already: with the full swing on top the shoulder's fleece was pulled into one smooth sheet (seen in the client, 23 December, late)
    def seams(p, t): [R.share(p, l[0][0], n + 'x') for l, n in zip(LEGS, NAME)]
    def sprung(clips, hit=None, bend=1.5, lag=(0, 1, 2, 3, 4, 6), over=.08, hang=WOOL, trunk=TR, **k): print(R.follow(clips, trunk, lag=lag, over=over, hit=hit, bend={'loin': bend, 'mid': bend, 'chest': bend}, feet=FEET, hang=hang, skin=s, after=seams, **k))
    if os.environ.get('SPRINGS', '1') == '1':
        sprung('walk', bend=1.7, lag=(0, 1, 1.5, 2, 2.5, 3)); sprung('idle', bend=1.6, lag=(0, 2, 4, 6, 9, 13), over=.02); sprung('attack', hit=a0.hit, bend=1.15)
        sprung(['butt_warn', 'butt'], hit=128, bend=1.2, hang=CALM); sprung(['clod_warn', 'clod'], hit=97, bend=1.2, hang=CALM); sprung(['lie_warn', 'lie'], hit=218); sprung(['bristle_warn', 'bristle'], hit=188, bend=1.4); sprung(['rush_warn', 'rush'], hit=164, bend=1.3); sprung('shear'); sprung('block'); sprung('death', hit=d.down, bend=1.4)
    R.longer('rush_warn', 180)          # six ticks for five: he first steps until they stand before him, and the lane is then two steps deep (live, 23 December)
    print('furthest reach', {k: round(float(v), 2) for k, v in R.far.items() if v > 1.02}); R.write('clips')


NAMES = ['idle', 'walk', 'attack', 'butt_warn', 'butt', 'clod_warn', 'clod', 'lie_warn', 'lie', 'bristle_warn', 'bristle', 'rush_warn', 'rush', 'shear', 'block', 'death', 'asleep', 'wake']
