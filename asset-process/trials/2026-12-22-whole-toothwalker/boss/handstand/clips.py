"""The Toothwalker's clips. His two front legs are teeth: rigid, hung from the head, so nothing of the kit's gaits applies to them; `tooth` below points one at a place on the ground
(it slides in its gum by what the lengths miss) and everything else is trunk curves read the way a real attack runs: crouch, the rear leads, a long climb, a short fall, past the stand,
back, and never three moments alike."""
import json
import math
import numpy as np
from scipy.interpolate import PchipInterpolator
from osrskit.rig import gait, more, key, rot, between

S, C, T = math.sin, math.cos, math.tau
TIP = {'L': np.array((88., 0., -196.)), 'R': np.array((-93., 0., -188.))}
FOOT = {'L': (162., 0., 120.), 'R': (-162., 0., 120.)}
LEG = {n: [f'H{n}0', f'H{n}1', f'H{n}2'] for n in 'LR'}


def curve(*pts):
    """A smooth curve through (cycle, value): it does not stop at its keys."""
    x, y = zip(*pts)
    if len(x) == 1: return lambda t: y[0]
    f = PchipInterpolator(x, y)
    return lambda t: float(f(min(max(t, x[0]), x[-1])))


class Toothwalker:
    def __init__(s, R, skin):
        s.R, s.skin = R, skin
        s.pivot = {j: np.array(R.J[j]['pivot'], float) for j in R.J}
        s.worst = {}

    # ---- the teeth
    def dry(s, p, n):
        """A tooth that has gone into the ground slides up into its gum by as much (the root is inside the muzzle and does not show)."""
        R, j = s.R, 'tusk' + n; M, t = R.frame(p, j)
        q = 1 if n == 'L' else -1
        probes = [(q * 40, 316, -200), (q * 52, 296, -228), (q * 100, 4, -222), (q * 114, 36, -252), (q * 126, 88, -278), (q * 122, 170, -288), (q * 92, 250, -268), tuple(TIP[n])]
        low = min(float((M @ np.array(v, float) + t)[1]) - r for v, r in zip(probes, (0, 36, 8, 18, 22, 26, 30, 0)))
        if low >= -8: return p
        A = R.frame(p, 'head')[0]; lift = min(-8 - low, 64.)
        p[j + '.move'] = tuple(np.array(p.get(j + '.move', (0, 0, 0)), float) + A.T @ np.array((0., lift, 0.)))
        return p

    def point(s, p, n, at=None, w=1., swing=(0, 0, 0), slide=66.):
        """at: where this tooth's point shall stand (x, up, back); w: how much of that (0: it hangs from the head, turned by `swing`)."""
        R, j = s.R, 'tusk' + n
        free = dict(p); free[j] = swing; free[j + '.move'] = (0, 0, 0)
        if at is None or w <= 0: p[j] = swing; return p
        rest = TIP[n] - s.pivot[j]; q = dict(p); q.pop(j, None); q.pop(j + '.move', None)
        P = R.world(q, j); want = np.array(at, float) - P
        R.aim(q, j, tuple(rest), tuple(want))
        M, t = R.frame(q, j); miss = np.array(at, float) - (M @ TIP[n] + t); d = np.linalg.norm(miss)
        s.worst[j] = max(s.worst.get(j, 0), float(d))
        if d > slide: miss *= slide / d
        R.put(q, j, tuple(P + miss), M)
        if w >= 1: p[j], p[j + '.move'] = q[j], q[j + '.move']; return p
        m = between({j: free[j], j + '.move': (0, 0, 0)}, {j: q[j], j + '.move': q[j + '.move']}, w); p.update(m); return p

    def tooth(s, p, n, at=None, w=1., swing=(0, 0, 0), slide=66.):
        s.point(p, n, at, w, swing, slide); return s.dry(p, n)

    def settle(s, p, stands, limit=260, rounds=3):
        """The teeth that stand are front legs: the body goes where they let it. stands: [(n, point on the ground, weight)]. Moves the root."""
        base = np.array(p.get('pelvis.move', (0, 0, 0)), float); move = np.zeros(3)
        W = max([w_ for _, _, w_ in stands] + [0.])
        if W <= 0: return p
        for _ in range(rounds):
            p['pelvis.move'] = tuple(base + move); got = np.zeros(3); n_ = 0
            for n, at, w_ in stands:
                if w_ <= 0: continue
                P = s.R.world(p, 'tusk' + n); d = np.array(at, float) - P; L = np.linalg.norm(TIP[n] - s.pivot['tusk' + n]); l = np.linalg.norm(d)
                got += w_ * d / l * (l - L); n_ += w_
            move += got / n_
            if np.linalg.norm(move) > limit: move *= limit / np.linalg.norm(move)
            move[1] = max(move[1], -96.)                  # further down and the hind legs fold through themselves: let the tooth slide instead
        p['pelvis.move'] = tuple(base + move * min(1., W))
        return p

    def hind(s, p, n, off=(0, 0, 0), tip=0.):
        f = np.array(FOOT[n], float); s.R.plant(p, LEG[n], FOOT[n], tuple(f + np.array(off, float)), -1, tip=tip)
        return p

    def floor(s, p, joints=('head', 'jaw', 'neck', 'chest'), clear=2):
        """Nothing but the points of the teeth and the soles goes under the ground."""
        lo = s.R.low(p, s.skin, list(joints))
        if lo < clear:
            M = s.R.frame(p, 'pelvis')[0]  # the root: its move is in the world already
            x, y, z = p.get('pelvis.move', (0, 0, 0)); p['pelvis.move'] = (x, y + (clear - lo), z)
        return p

    def about(s, p, pitch, roll, yaw, at, move=(0, 0, 0)):
        """The whole beast turned about a point of the world (the points of his teeth, the edge of his feet)."""
        piv = s.pivot['pelvis']; at = np.array(at, float)
        M = rot(pitch, yaw, roll)
        p['pelvis'] = (pitch, yaw, roll); p['pelvis.move'] = tuple(M @ (piv - at) + at - piv + np.array(move, float))
        return p


def clips(R, skin):
    w = Toothwalker(R, skin)
    tip = lambda n, x=0., up=0., back=0.: tuple(TIP[n] + np.array((x, up, back), float))

    def trunk(P=0., chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), jaw=0., move=(0, 0, 0), loin=None, pyaw=0., proll=0., tail=(0, 0, 0), sac=(0, 0, 0)):
        c = np.array(chest, float); l = c * .55 if loin is None else np.array(loin, float)
        return {'pelvis': (P, pyaw, proll), 'pelvis.move': tuple(move), 'loin': tuple(l), 'chest': tuple(c), 'neck': tuple(neck), 'head': tuple(head), 'jaw': (jaw, 0, 0), 'tail': tuple(tail), 'sac': tuple(sac)}

    def feet(p, L=(0, 0, 0), Rr=(0, 0, 0)):
        w.hind(p, 'L', L); w.hind(p, 'R', Rr); return p

    def halve(p):
        """The ring where the skull joins the neck, and where each thigh leaves the trunk, take half the turn: without it the seams opened to three times their width."""
        R.share(p, 'head', 'nape'); R.share(p, 'chest', 'mid'); R.share(p, 'neck', 'wither'); R.share(p, 'HL0', 'HLx'); R.share(p, 'HR0', 'HRx'); return p

    # ================================================================ idle: he rests his weight on one tooth, then the other, and taps
    def idle(t):
        u = t / 160; br = S(T * u * 2)
        lean = curve((0, 0), (30, 1), (64, 1), (90, -.7), (130, -.5), (160, 0))(t)
        tap = 0.
        look = curve((0, 0), (80, 0), (100, 1), (128, 1), (150, 0), (160, 0))(t)
        p = trunk(P=.8 * br, chest=(1.2 * br, 0, -2.4 * lean), neck=(-1.6 * br, 7 * look, 0), head=(1.5 * S(T * u * 2 + .8) + 4 * tap, 9 * look, -4 * lean - 4 * tap - 3 * look),
                  jaw=-5 * max(0, S(T * u * 6)) * (64 < t < 130) - 2 - 2 * br, move=(-8 * lean, -5 - 4 * br, 0), tail=(4 * S(T * u * 3), 12 * S(T * u * 2), 0), sac=(3 * br, 0, 4 * S(T * u * 3)))
        feet(p)
        w.tooth(p, 'L', tip('L', 6 * tap, 58 * tap, -26 * tap)); w.tooth(p, 'R', tip('R'))
        return p

    R.sampled('idle', lambda t: halve(idle(t)), 160, 4)

    # ================================================================ walk: left hind, left tooth, right hind, right tooth
    CYCLE, DUTY = 68, .66
    half = 4.0 * CYCLE * DUTY / 2

    def swing_of(u, ph):
        """(share of the swing 0..1 or None, back offset, height)"""
        v = (u + ph) % 1
        if v < DUTY: return None, -half + 2 * half * v / DUTY, 0.
        e = (v - DUTY) / (1 - DUTY)
        return e, half - 2 * half * (e * e * (3 - 2 * e)), 1.

    def walkbody(u):
        a = T * u
        # the tooth in the air at +x: u near .25+..; the head rolls away from it and lifts it clear
        eL = swing_of(u, .75)[0]; eR = swing_of(u, .25)[0]
        lL = S(math.pi * eL) if eL is not None else 0.; lR = S(math.pi * eR) if eR is not None else 0.
        sway = lL - lR
        return trunk(P=2.2 * S(2 * a + 1.0), chest=(2.5 * S(2 * a - .4), 4.5 * S(a + .3), -4.5 * sway), loin=(0, -3 * S(a + .3), -2 * sway), neck=(3 * S(2 * a - 1.0) + 2 * (lL + lR), -3 * S(a + .3), -1.5 * sway),
                     head=(8 * (lL + lR) - 4, -5 * sway, -12 * sway), jaw=-3 - 2 * S(2 * a), move=(-24 * sway, -12 - 12 * C(2 * a + .4), 0), proll=2.5 * S(a + 1.4), pyaw=-3 * S(a), tail=(7 * S(2 * a - 2), 14 * S(a - 1), 0),
                     sac=(9 * S(2 * a - 1.6), 0, 8 * S(a - 1.2)))

    hinds = [(LEG['L'], FOOT['L'], 0.0, -1), (LEG['R'], FOOT['R'], .5, -1)]
    g = gait(R, hinds, CYCLE, 4.0, DUTY, 46, walkbody, tip=22, lead=4)

    def walk(t):
        u = (t / CYCLE) % 1; p = g(t)
        for n, ph in (('L', .75), ('R', .25)):
            e, b, up = swing_of(u, ph)
            h = 128 * S(math.pi * e) ** .8 if e is not None else 0.
            out = 34 * S(math.pi * e) * (1 if n == 'L' else -1) if e is not None else 0.
            w.tooth(p, n, tip(n, out, h, b - 6))
        return p

    R.sampled('walk', lambda t: halve(walk(t)), CYCLE, 4)
    print('walk: hind reach', round(g.reach, 3), 'tooth slide', {k: round(v) for k, v in w.worst.items()})
    w.worst = {}

    base = idle(0)

    def action(name, length, f, hold=3, priority=6, **seq):
        w.worst = {}
        f0 = f; f = lambda t: halve(f0(t))
        ts = list(range(0, length, hold))
        holds = [hold] * len(ts); holds[-1] = length - ts[-1]
        R.clip(name, length, {t: f(t) for t in ts}, hold=holds, ease='hold', priority=priority, **seq)
        print(f'  {name}: tooth miss', {k: round(v) for k, v in w.worst.items()}, end='')

    # ================================================================ his blows, 22 December evening: a real one's hips, back and head, each blow another animal's (osrskit strike), his two teeth as forelegs that
    # cannot bend (osrskit.pegs). The warning and the blow are one movement: up at the real pace, to and fro while the server waits, the blow on the cycle it always had, and back.
    from osrskit.pegs import Pegs; from osrskit.onto import when; from osrskit.rig import strike
    teeth = Pegs(R, skin, {'tusk' + n: tuple(TIP[n]) for n in 'LR'}, root='pelvis', slide=74); HIND = [(LEG[n], FOOT[n], None, -1) for n in 'LR']; ALL = {}; HIND_ = [LEG[n] for n in 'LR']
    def way(kind, hit, end, top=None, extra=None, **how):
        a = strike(R, HIND, 330, kind, pelvis='pelvis', between=['loin'], neck=['neck'], head='head', tail=['tail'], stand=base, names=['HL', 'HR'], pegs=(teeth, {'FL': 'tuskL', 'FR': 'tuskR'}), **how); top_ = a.top if top is None else top
        def f(c):
            u = when(c, top_, a.hit, a.length, hit, end, rock=15., period=44., wait=min(48., hit - 14.)); p = a(u); w = min(1., c / 20, max(0., (hit - c) / 8)); p = more(p, head=(2.4 * w * S(c / 7.1), 3 * w * S(c / 11.3 + 1), 2 * w * S(c / 9.2)), sac=a.drag(u, 'head', period=18))
            if extra: extra(p, c)
            return w_floor(p)
        ALL[kind] = (a, teeth); return f
    from osrskit.onto import dry; joints_ = [j for j in R.J if j.split('.')[0] in ('pelvis', 'loin', 'chest', 'neck', 'head')]
    def w_floor(p):
        dry(R, skin, p, base, joints_, HIND_, deep=26); [teeth.dry(p, 'tusk' + n, 26 - 360 * (p.get('chest.scale', (1.,))[0] - 1)) for n in 'LR']; return p          # what hangs or bends into the ground is laid on it; 26: as deep as his feet always stood; the swollen chest pushes the teeth lower than R.low knows
    KIND = json.loads(open('kinds.json').read())                                      # which animal each blow is taken from, and how much of it
    TK = lambda c, *q: curve(*q)(c)

    # ================================================================ 1. BRINE: he drinks the air, rears off his teeth, and whips it at you
    def spit_pose(c):
        """One table for both clips: cycle 0..90 the warning, 90..150 the throw. A beast spitting: it rocks back on its teeth with the throat full, and whips its head out."""
        P = curve((0, .8), (9, -8), (24, -2), (42, 7), (60, 10), (76, 6), (90, 13), (93, 5), (98, -11), (104, 6), (116, -5), (130, 2), (149, .8))(c)
        ch = curve((0, 0), (9, -12), (24, 4), (40, 15), (58, 11), (74, 18), (90, 22), (93, 0), (98, -17), (106, 7), (116, -9), (128, 3), (149, 0))(c)
        yaw = curve((0, 0), (12, -4), (30, 16), (48, 6), (64, -13), (78, 4), (90, 22), (94, -6), (100, -10), (108, 12), (116, -12), (124, 9), (132, -5), (149, 0))(c)
        nk = curve((0, -1), (9, -10), (28, 3), (46, 12), (66, 9), (80, 15), (90, 18), (93, 0), (97, -10), (103, 2), (114, -5), (130, 1), (149, -1))(c)
        hd = curve((0, 0), (9, -9), (30, 8), (50, 21), (68, 16), (84, 26), (90, 29), (93, 5), (97, -4), (102, 12), (112, -3), (130, 4), (149, 0))(c)
        roll = curve((0, 0), (20, -8), (40, -2), (60, 7), (78, -9), (90, -5), (96, 4), (104, -11), (112, 11), (120, -9), (128, 7), (138, -3), (149, 0))(c)
        jaw = curve((0, -2), (10, 0), (30, -16), (60, -28), (86, -36), (92, -58), (108, -50), (118, -34), (132, -12), (149, -2))(c)
        y = curve((0, -5), (9, -30), (24, -16), (40, -12), (56, -20), (74, -10), (90, -8), (95, -22), (100, -36), (108, -4), (118, -18), (132, -4), (149, -5))(c)
        fwd = curve((0, 0), (9, 18), (34, -56), (56, -46), (74, -66), (90, -82), (97, 58), (102, 86), (114, 44), (132, 14), (149, 0))(c)
        tr = curve((0, 0), (44, 0), (60, 1), (90, 2.6), (94, 0), (149, 0))(c) * S(c * 2.4)
        sway = curve((0, 0), (30, -18), (52, 8), (72, -20), (90, 4), (100, 0), (149, 0))(c)
        p = trunk(P=P, chest=(ch + tr * .6, yaw, roll * .5), neck=(nk, -yaw * .2, 0), head=(hd + tr, yaw * .7, roll), jaw=jaw + tr * 2, move=(sway, y, -fwd), tail=(-ch * 1.2 + 6 * S(c / 9), 14 * S(c / 13), 0),
                  sac=(curve((0, 0), (40, -16), (90, -24), (98, 26), (110, -12), (149, 0))(c), 0, 6 * S(c / 11) - roll))
        sw = curve((0, 1), (24, 1.0), (50, 1.06), (90, 1.11), (97, .98), (120, 1.0), (149, 1))(c)
        p['chest.scale'] = (sw, sw, sw)
        stL = curve((0, 1), (18, 1), (36, 0), (91, 0), (97, 1), (149, 1))(c)
        land = curve((0, 0), (90, -74), (124, -74), (136, -40), (149, 0))(c)
        landR = curve((0, 0), (86, 0), (97, -40), (130, -40), (140, -20), (149, 0))(c)
        w.settle(p, [('L', tip('L', 0, 0, land), stL), ('R', tip('R', 0, 0, landR), 1.)])
        bk = curve((0, 0), (20, 0), (32, 28), (90, 30), (104, 6), (130, -8), (149, 0))(c)
        lift = curve((0, 0), (26, 0), (32, 1), (38, 0), (96, 0), (102, .8), (108, 0), (149, 0))(c)
        w.hind(p, 'L', (0, 0, -curve((0, 0), (64, 0), (72, 18), (90, 18), (149, 0))(c))); w.hind(p, 'R', (-bk * .2, 24 * lift, bk))
        swl = curve((0, 0), (22, 8), (42, 26), (62, 16), (80, 30), (90, 34), (97, 0), (149, 0))(c)
        up_ = curve((0, 0), (128, 0), (133, 34), (138, 0), (149, 0))(c)
        w.tooth(p, 'L', tip('L', 0, up_, land), stL, swing=(swl + tr * 2, 0, 10 * (1 - stL)), slide=74)
        w.tooth(p, 'R', tip('R', 0, 0, landR), 1., slide=74)
        return w.floor(p)

    def x(p, c):                                                                     # the throat fills, the mouth opens on the throw
        more(p, jaw=(TK(c, (0, 0), (30, -14), (60, -26), (86, -34), (92, -56), (108, -48), (118, -32), (132, -10), (149, 0)), 0, 0), sac=(TK(c, (0, 0), (40, -16), (90, -24), (98, 26), (110, -12), (149, 0)), 0, 0)); sw = TK(c, (0, 1), (24, 1.0), (50, 1.06), (90, 1.11), (97, .98), (120, 1.0), (149, 1)); p['chest.scale'] = (sw, sw, sw)
    spit_ = way(hit=95, end=150, extra=x, **KIND['spit'])
    action('spit_warn', 90, lambda t: spit_(t))
    action('spit', 60, lambda t: spit_(90 + t))

    # ================================================================ 2. STAKE: all his weight on one tooth, the other hauled up and back, and driven into the ground
    def stake_pose(c):
        """0..150 warning, 150..210 the stroke."""
        P = curve((0, .8), (10, -6), (26, 8), (46, 13), (90, 14), (150, 18), (154, 4), (157, -8), (164, -3), (174, -5), (192, 0), (209, .8))(c)
        ch = curve((0, 0), (10, -8), (30, 4), (50, 11), (100, 13), (150, 17), (154, -2), (157, -15), (164, -7), (174, -10), (192, -2), (209, 0))(c)
        yaw = curve((0, 0), (12, -5), (34, 16), (56, 21), (110, 18), (150, 25), (154, 0), (158, -16), (168, -11), (186, -3), (198, 2), (209, 0))(c)
        rl = curve((0, 0), (12, 4), (32, -13), (56, -16), (100, -14), (150, -19), (155, -2), (159, 9), (170, 4), (190, -2), (209, 0))(c)
        nk = curve((0, -1), (10, -9), (32, 4), (52, 12), (100, 10), (150, 15), (154, -4), (158, -17), (166, -8), (178, -12), (194, -2), (209, -1))(c)
        hd = curve((0, 0), (10, -6), (34, 9), (56, 17), (104, 15), (150, 21), (153, 2), (157, -16), (165, -6), (176, -10), (196, 2), (209, 0))(c)
        hr = curve((0, 0), (14, 6), (36, -19), (60, -28), (80, -12), (104, -26), (128, -14), (150, -30), (154, -10), (159, 12), (170, 6), (190, -3), (209, 0))(c)
        y = curve((0, -5), (10, -46), (28, -20), (50, -8), (100, -16), (150, -4), (155, -40), (158, -56), (166, -28), (176, -38), (194, -10), (209, -5))(c)
        fwd = curve((0, 0), (10, 10), (34, -34), (60, -42), (150, -58), (156, 54), (159, 66), (170, 48), (190, 16), (209, 0))(c)
        tr = curve((0, 0), (60, 0), (100, .8), (150, 2.2), (153, 0), (209, 0))(c) * S(c * 2.2)
        sway = curve((0, 0), (16, 6), (38, -26), (66, -40), (96, -18), (124, -42), (150, -26), (160, 8), (180, 2), (209, 0))(c)
        p = trunk(P=P, chest=(ch, yaw, rl * .6 + tr * .6), neck=(nk, yaw * .2, rl * .3), head=(hd + tr, -yaw * .5, hr), jaw=curve((0, -2), (40, -12), (150, -26), (156, -40), (170, -10), (209, -2))(c),
                  move=(sway, y, -fwd), tail=(curve((0, 0), (20, -14), (60, 18), (150, 26), (160, -20), (172, 10), (209, 0))(c), yaw * -.8 + 8 * S(c / 12), 0), sac=(-ch, 0, rl * -.8))
        stL = curve((0, 1), (12, 1), (28, 0), (151, 0), (157, 1), (178, 1), (188, 0), (198, 1), (209, 1))(c)
        strike_at = tip('L', 14, 0, -96 * curve((0, 0), (150, 0), (154, 1), (186, 1), (206, 0), (209, 0))(c))
        stand_R = tip('R', 0, 0, curve((0, 0), (20, 8), (150, -10), (170, -30), (190, -16), (209, 0))(c))
        w.settle(p, [('R', stand_R, 1.), ('L', strike_at, stL)])
        bk = curve((0, 0), (20, 0), (30, 44), (42, 70), (156, 74), (168, 6), (182, -14), (200, 0), (209, 0))(c)
        lf = curve((0, 0), (22, 0), (32, 1), (42, 0), (158, 0), (164, .8), (172, 0), (209, 0))(c)
        w.hind(p, 'L', (curve((0, 0), (44, 0), (56, 16), (168, 16), (209, 0))(c), 0, -18 * S(math.pi * min(1, c / 200)))); w.hind(p, 'R', (-bk * .25, 30 * lf, bk))
        # the right tooth bears him, the left goes up beside his shoulder and comes down like a pick
        lift_ = curve((0, 0), (14, 0), (30, 40), (52, 70), (72, 56), (94, 78), (112, 66), (132, 86), (150, 98), (153, 62), (157, 0), (182, 0), (190, 26), (200, 8), (209, 0))(c)
        out_ = curve((0, 0), (30, 8), (60, 20), (150, 26), (156, 0), (209, 0))(c)
        w.tooth(p, 'L', strike_at, stL, swing=(lift_ + 2 * tr, 0, out_), slide=74)
        w.tooth(p, 'R', stand_R, slide=74)
        return w.floor(p)

    stake_ = way(hit=157, end=210, extra=lambda p, c: more(p, jaw=(TK(c, (0, 0), (40, -10), (150, -24), (156, -38), (170, -8), (209, 0)), 0, 0)), **KIND['stake'])
    action('stake_warn', 150, lambda t: stake_(t))
    action('stake', 60, lambda t: stake_(150 + t))

    # one plain blow in a single piece, idle to idle, for anything that asks for `attack`: the stake, quick
    quick = curve((0, 0), (10, 14), (22, 56), (30, 150), (36, 158), (50, 186), (64, 209))
    plain = way(hit=34, end=66, **KIND['attack'])
    action('attack', 66, lambda t: plain(t), 3, priority=6)

    # ================================================================ 3. GORE: head swung right round to one side, and the two teeth scythe the ground ahead of him
    def arc(a, r, n, up=0.):
        """The point of a tooth on a circle before him; a: degrees, 0 straight ahead, + toward +x."""
        c0 = np.array((0., 0., -40.)); a = math.radians(a)
        return tuple(c0 + np.array((r * S(a), up, -r * C(a))) + np.array(((30 if n == 'L' else -30) * C(a), 0, (30 if n == 'L' else -30) * S(a))))

    def gore_pose(c):
        """0..180 warning, 180..240 the sweep."""
        sw = curve((0, 0), (12, -12), (32, 50), (52, 74), (100, 66), (150, 76), (180, 90), (184, 40), (187, -20), (191, -70), (195, -92), (202, -76), (212, -82), (224, -38), (233, -10), (239, 0))(c)
        P = curve((0, .8), (10, -5), (30, 6), (60, 3), (120, 8), (180, 10), (188, -6), (196, -2), (210, -4), (226, 1), (239, .8))(c)
        ch = curve((0, 0), (10, -9), (30, -2), (80, -6), (140, 0), (180, -4), (186, 6), (192, 10), (200, 0), (212, 4), (239, 0))(c)
        y = curve((0, -5), (10, -42), (36, -24), (100, -32), (180, -44), (187, -20), (193, 6), (200, -26), (214, -6), (239, -5))(c)
        fwd = curve((0, 0), (14, 6), (40, -48), (120, -56), (180, -66), (188, 24), (194, 30), (204, 40), (220, 16), (239, 0))(c)
        nk = curve((0, -1), (10, -10), (36, -4), (180, -2), (188, 4), (194, 14), (206, 0), (239, -1))(c)
        hd = curve((0, 0), (10, -8), (36, 8), (100, 2), (180, 12), (188, 10), (193, 16), (202, -6), (214, 6), (239, 0))(c)
        tr = curve((0, 0), (60, 0), (120, .7), (180, 2.0), (183, 0), (239, 0))(c) * S(c * 2.0)
        br = S(c / 14)
        rl = curve((0, 0), (30, 12), (180, 16), (188, -4), (195, -18), (206, -9), (222, -3), (239, 0))(c)
        p = trunk(P=P, chest=(ch + br, sw * .30, rl * .35), loin=(ch * .4, sw * .14, rl * .2), neck=(nk, sw * .34 + tr, rl * .3), head=(hd + br, sw * .42 + tr * 2, rl), pyaw=-sw * .20,
                  jaw=curve((0, -2), (50, -10), (180, -20), (190, -44), (204, -30), (222, -10), (239, -2))(c), move=(curve((0, 0), (30, -18), (180, -26), (192, 30), (206, 14), (239, 0))(c), y, -fwd),
                  tail=(6 + 8 * br, -sw * .7 + 10 * S(c / 10), 0), sac=(-nk, 0, -sw * .5))
        bk = curve((0, 0), (20, 0), (34, 56), (184, 62), (196, -10), (218, 0), (239, 0))(c)
        lf = curve((0, 0), (22, 0), (30, 1), (40, 0), (186, 0), (193, .9), (200, 0), (239, 0))(c)
        # where the two points are: at rest, then out to one side and dragging, then the whole arc across the front
        a = curve((0, 0), (12, -8), (34, 66), (60, 98), (120, 88), (180, 112), (183, 70), (186, 6), (189, -55), (193, -104), (197, -112), (205, -68), (214, -90), (228, -36), (239, 0))(c)
        r = curve((0, 200), (30, 235), (180, 225), (186, 270), (193, 225), (210, 215), (239, 200))(c)
        upL = curve((0, 0), (14, 0), (26, 100), (44, 30), (80, 16), (120, 40), (150, 16), (180, 46), (185, 110), (192, 90), (199, 130), (206, 60), (214, 0), (239, 0))(c)
        upR = curve((0, 0), (22, 0), (36, 70), (52, 0), (180, 0), (186, 80), (194, 110), (200, 150), (210, 44), (220, 0), (239, 0))(c)
        m = curve((0, 0), (8, 0), (34, 1), (210, 1), (239, 0))(c)
        goals = {}
        for n, up in (('L', upL), ('R', upR)):
            goal = np.array(arc(a, r, n, up + (4 * tr if n == 'L' else 0))); rest = np.array(tip(n, 0, up, 0))
            goals[n] = tuple(rest * (1 - m) + goal * m)
        sst = curve((0, 1), (180, 1), (184, .3), (200, .3), (212, 1), (239, 1))(c)
        w.settle(p, [(n, goals[n], sst) for n in 'LR'], 240)
        w.hind(p, 'L', (-sw * .25, 0, 0)); w.hind(p, 'R', (-bk * .3, 34 * lf, bk))
        for n in 'LR': w.tooth(p, n, goals[n], slide=80)
        return w.floor(p)

    gore_ = way(hit=190, end=240, extra=lambda p, c: more(p, jaw=(TK(c, (0, 0), (40, -8), (180, -20), (188, -30), (206, -6), (239, 0)), 0, 0)), **KIND['gore'])
    action('gore_warn', 180, lambda t: gore_(t))
    action('gore', 60, lambda t: gore_(180 + t))

    # ================================================================ 4. THE VAULT: up on his hind feet, both teeth into the ground ahead, and the rest of him goes over them
    PLANT = {n: tip(n, 40 if n == 'L' else -40, 0, -96) for n in 'LR'}
    AXIS = (0, 0, (PLANT['L'][2] + PLANT['R'][2]) / 2)

    def vault_pose(c):
        """0..240 warning, 240..300 the fall."""
        # phase one: crouch and climb (the rear leads)
        rear = curve((0, 0), (10, -10), (18, -6), (28, 22), (38, 30), (46, 32), (52, 24), (60, 0), (300, 0))(c)
        ch = curve((0, 0), (10, -14), (20, -18), (32, 6), (42, 22), (48, 24), (56, 4), (64, -20), (74, -8), (84, 14), (96, 8), (150, 3), (200, 9), (240, 6), (246, 14), (250, -12), (256, -23), (264, -9), (274, 15), (284, -7), (299, 0))(c)
        # phase two: over the teeth. th < 0: the rear goes up
        th = curve((0, 0), (56, 0), (62, 6), (70, -20), (82, -74), (94, -108), (102, -96), (116, -105), (140, -92), (166, -110), (192, -94), (218, -106), (240, -100), (244, -118), (247, -74), (250, 3), (253, 7), (260, -4), (270, 3), (284, -1), (299, 0))(c)
        y = curve((0, -5), (8, -40), (16, -62), (28, -28), (44, 6), (56, -30), (64, -66), (76, -24), (96, 0), (240, 0), (250, -52), (256, -84), (264, -72), (274, -16), (284, -46), (292, -14), (299, -5))(c)
        fwd = curve((0, 0), (12, 14), (40, -36), (58, 50), (66, 66), (94, 30), (240, 30), (252, -10), (262, 34), (276, -18), (288, 10), (299, 0))(c)
        yw = curve((0, 0), (20, 6), (40, -8), (60, 3), (100, 7), (130, -6), (160, 7), (190, -7), (218, 5), (240, 0), (250, -8), (258, -18), (268, 16), (280, -11), (292, 4), (299, 0))(c)
        rl = curve((0, 0), (24, -9), (46, 6), (60, 0), (96, -5), (122, 6), (150, -6), (180, 5), (208, -5), (232, 4), (246, 0), (256, -14), (266, 11), (278, -9), (290, 4), (299, 0))(c)
        nk = curve((0, -1), (10, -16), (20, -18), (34, 8), (48, 14), (60, -6), (96, 24), (240, 26), (250, -14), (256, 2), (268, -6), (299, -1))(c)
        hd = curve((0, 0), (12, -10), (34, 12), (48, 18), (62, -6), (96, 26), (130, 20), (170, 30), (208, 20), (240, 32), (249, -10), (256, 18), (266, -14), (278, 12), (290, -4), (299, 0))(c)
        jaw = curve((0, -2), (30, -20), (62, -8), (96, -34), (240, -40), (250, -52), (264, -20), (299, -2))(c)
        p = trunk(P=rear, chest=(ch, yw, rl * .5), loin=(ch * .55 + curve((0, 0), (60, 0), (96, 14), (240, 14), (250, 0), (299, 0))(c), yw * .5, rl * .3), neck=(nk, -yw * .5, 0), head=(hd, -yw * .5, rl * .6), jaw=jaw, tail=(curve((0, 0), (40, -10), (94, 30), (240, 26), (250, -30), (262, 14), (299, 0))(c) + 7 * S(c / 7), 14 * S(c / 11), 0),
                  sac=(curve((0, 0), (60, 0), (94, 55), (240, 55), (252, -20), (268, 10), (299, 0))(c), 0, 10 * S(c / 9)))
        if th:
            piv = w.pivot['pelvis']; M = rot(th, yw * .6, rl * .7); at = np.array(AXIS, float)
            p['pelvis'] = (th + rear, yw * .6, rl * .7); p['pelvis.move'] = tuple(M @ (piv - at) + at - piv + np.array((0, y, -fwd), float))
        else:
            p['pelvis'] = (rear, yw * .6, rl * .7); p['pelvis.move'] = (0, y, -fwd)
        up = curve((0, 0), (16, 0), (30, 90), (44, 190), (50, 176), (58, 0), (262, 0), (299, 0))(c)
        upR = curve((0, 0), (20, 0), (36, 70), (48, 146), (54, 120), (61, 0), (299, 0))(c)
        st = curve((0, 1), (20, 1), (30, 0), (50, 0), (58, 1), (299, 1))(c)
        m = curve((0, 0), (20, 0), (56, 1), (262, 1), (299, 0))(c)
        goals = {n: tuple(np.array(tip(n), float) * (1 - m) + np.array(PLANT[n], float) * m) for n in 'LR'}
        w.settle(p, [(n, goals[n], st) for n in 'LR'], 300)
        for n, side in (('L', 1), ('R', -1)):
            late = 0 if n == 'L' else 9
            air = curve((0, 0), (62 + late, 0), (76 + late, 1), (244, 1), (250 + late * .4, 0), (299, 0))(c)
            # planted, or kicking in the air one after the other
            q = dict(p); w.hind(q, n, (side * curve((0, 0), (46, 14), (60, 0), (248, 0), (252, 34), (270, 30), (299, 0))(c), 0, 0))
            kick = S(c / 8.5 + (0 if n == 'L' else 2.4))
            free = {LEG[n][0]: (-64 + 30 * kick, -side * 30, side * (44 + 8 * kick)), LEG[n][1]: (-6 - 28 * S(c / 8.5 + 1 + (0 if n == 'L' else 2.4)), 0, 0), LEG[n][2]: (-20 + 18 * kick, 0, 0)}
            keys = [LEG[n][0], LEG[n][1], LEG[n][2]]
            m = between({k: q[k] for k in keys}, free, air); p.update(m)
        # the teeth: flung up as he rears, then planted and never moving until he is down
        for n, u_ in (('L', up), ('R', upR)):
            w.tooth(p, n, goals[n], st, swing=(u_ * .12, 0, (1 if n == 'L' else -1) * u_ * .05), slide=90)
        return w.floor(p, ('head', 'jaw', 'neck', 'chest', 'loin', 'pelvis'))

    action('vault_warn', 240, lambda t: vault_pose(t), 3)
    action('vault', 60, lambda t: vault_pose(240 + t), 3)

    # ================================================================ struck: the head jerks up and back off a tooth
    def block(t):
        p = idle(0)
        a = curve((0, 0), (5, 1), (10, .86), (20, .3), (30, -.12), (40, .06), (55, 0))(t)
        b = curve((0, 0), (8, 1), (16, .5), (28, -.1), (42, .03), (55, 0))(t)
        q = trunk(P=4 * a, chest=(9 * b, 7 * a, -6 * a), neck=(10 * a, 4 * a, 0), head=(14 * a, 11 * a, -9 * b), jaw=-2 - 26 * a, move=(-14 * b, -5 - 8 * a, 40 * b), tail=(-16 * a, 18 * b, 0), sac=(-20 * b, 0, 10 * a))
        sL = curve((0, 1), (4, 0), (16, 0), (30, 1), (55, 1))(t)
        w.settle(q, [('R', tip('R'), 1.), ('L', tip('L'), sL)], 90)
        w.hind(q, 'L'); w.hind(q, 'R', (-6 * b, 30 * max(0, S(math.pi * min(1, t / 18))), 52 * curve((0, 0), (12, 1), (30, 1), (48, 0), (55, 0))(t)))
        w.tooth(q, 'L', tip('L'), sL, swing=(36 * a, 0, 8 * a)); w.tooth(q, 'R', tip('R'))
        return q

    action('block', 56, block, 4, priority=5)

    # ================================================================ death: up once more, a tooth gives way, over on his side
    def death(t):
        rise = curve((0, 0), (8, -.2), (24, 1), (36, .86), (48, 0), (200, 0))(t)
        roll = curve((0, 0), (20, 3), (38, -7), (52, 0), (66, -30), (78, -84), (84, -72), (92, -80), (104, -78), (199, -78))(t)
        flop = curve((0, 0), (70, 0), (84, 1), (90, .86), (100, 1), (199, 1))(t)
        jaw = curve((0, -2), (20, -44), (40, -30), (80, -46), (120, -26), (199, -22))(t)
        p = trunk(P=14 * rise, chest=(16 * rise - 6 * flop, -6 * flop, -5 * flop), neck=(16 * rise - 8 * flop, -10 * flop, 8 * flop), head=(20 * rise - 6 * flop, -14 * flop, 12 * flop + 7 * curve((0, 0), (30, 0), (44, -1), (58, 0), (199, 0))(t)),
                  jaw=jaw, tail=(-20 * flop + 10 * rise, 14 * S(t / 9) * (t < 90), 0), sac=(10 * rise, 0, 46 * flop))
        piv = w.pivot['pelvis']; at = np.array((-175., 0., 0.)); M = rot(14 * rise, 0, roll)
        p['pelvis'] = (14 * rise, 0, roll); p['pelvis.move'] = tuple(M @ (piv - at) + at - piv + np.array((-30 * flop, -48 * curve((0, 0), (8, 1), (20, 0), (199, 0))(t), -30 * rise), float))
        limp = curve((0, 0), (56, 0), (76, 1), (199, 1))(t)
        for n, side in (('L', 1), ('R', -1)):
            q = dict(p); w.hind(q, n, (0, 0, 40 * rise if n == 'R' else 0))
            free = {LEG[n][0]: (-18 if n == 'L' else 16, 0, (16 if n == 'L' else -4) * 1.), LEG[n][1]: (-14, 0, 0), LEG[n][2]: (20, 0, 0)}
            p.update(between({k: q[k] for k in LEG[n]}, free, limp))
        for n in 'LR':
            give = curve((0, 0), (44, 0), (60, 1), (199, 1))(t) if n == 'R' else 0.
            st = curve((0, 1), (8, 1), (20, 0), (199, 0))(t) if n == 'L' else curve((0, 1), (40, 1), (56, 0), (199, 0))(t)
            w.tooth(p, n, tip(n), st, swing=(24 * rise - 10 * give, 0, (-8 if n == 'L' else 16) * flop))
        # the body lies on the ground (his teeth are not asked: they are laid after)
        BODY = ['pelvis', 'loin', 'chest', 'neck', 'head', 'H0'.replace('H0', 'HL0'), 'HL1', 'HL2', 'HR0', 'HR1', 'HR2']
        lo = R.low(p, skin, BODY)
        down = curve((0, 0), (64, 0), (82, 1), (199, 1))(t)
        x, y, z = p['pelvis.move']
        if lo < 0: p['pelvis.move'] = (x, y - lo + 1, z)
        elif down: p['pelvis.move'] = (x, y - (lo - 1) * down, z)
        lay = curve((0, 0), (58, 0), (80, 1), (86, .93), (94, 1), (199, 1))(t)
        if lay:
            for n, side in (('L', 1), ('R', -1)):
                P = R.world(p, 'tusk' + n); L_ = np.linalg.norm(TIP[n] - w.pivot['tusk' + n])
                d = np.array((60. + 20 * side, 12 - P[1], -200. + 60 * side), float); h_ = math.hypot(d[0], d[2]); dy = max(-L_ * .98, min(L_ * .98, d[1])); flat = math.sqrt(L_ * L_ - dy * dy)
                goal = P + np.array((d[0] / h_ * flat, dy, d[2] / h_ * flat))
                q = dict(p); w.tooth(q, n, tuple(goal), 1., slide=30)
                k_ = ['tusk' + n, 'tusk' + n + '.move']; p.update(between({k: p.get(k, (0, 0, 0)) for k in k_}, {k: q[k] for k in k_}, lay))
        p['body.fade'] = curve((0, 0), (146, 0), (192, 1), (199, 1))(t)
        return p

    R.fade('body', [skin.glows['body']])
    action('death', 200, death, 4, priority=10, loop_frames=1)
    print()
    print('legs asked past their length:', {j: round(float(v), 2) for j, v in R.far.items() if v > 1.0})
    R.write('clips')
