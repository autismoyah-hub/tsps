"""Hasp's clips. In the first form he holds the doors with his feet, stretched out from them, his left hand on the floor; what beats on them runs through him from the feet: hips, back, head, and last the free arm. In the second his whole length is against them, from the heels to the shoulders, with both arms spread over them.
Pitch below nought leans forward. Cycles, 30 a tick. OFF: he stands half a tile east of his middle and a step back, square before the doors."""
import math
import numpy as np
from osrskit.rig import key, ease, between, more as more_
S, C, TAU = math.sin, math.cos, math.tau
Q = {'L': 1, 'R': -1}; ARM = {n: ('arm' + n, 'fore' + n, 'hand' + n) for n in 'LR'}; LEG = {n: ('thigh' + n, 'shin' + n, 'foot' + n) for n in 'LR'}
LEVEL = ('gap_warn', 'gap'); OFF = np.array((64., 0., 62.)); DOOR = 178.          # how far behind his middle the leaves stand, less the thickness of a hand
more = lambda p, e=None, **k: more_(dict(p), e, **k)


def make(R, s, only=None):
    HAND = {n: np.array(R.J['hand' + n]['pivot'], float) - (0, 74, 0) for n in 'LR'}; FOOT = {n: np.array(R.J['foot' + n]['pivot'], float) for n in 'LR'}; far = {}; R.fade('stone', [s.glows['stone']])
    def add(v, **k):
        v = dict(v)
        for f, d in k.items(): v[f] = tuple(np.array(v[f], float) + np.array(d, float)) if isinstance(v[f], (tuple, list)) else v[f] + d
        return v

    B = dict(move=(0., 0., 0.), hips=(0., 0., 0.), belly=(0., 0., 0.), chest=(0., 0., 0.), head=(0., 0., 0.), hL=(0., 0., 0.), hR=(0., 0., 0.), eL=(.9, .1, .4), eR=(-.9, .1, .4), wL=(0., 0., 0.), wR=(0., 0., 0.), fL=(0., 0., 0.), fR=(0., 0., 0.), tL=0., tR=0., door=0.)
    YAW = -46.; HOLD = np.array((150., 104., -134.))          # where the left hand stands on the floor
    ONE = dict(hips=(-54., YAW, 0.), belly=(-4., YAW * .2, 0.), chest=(4., -YAW * .2, 0.), head=(64., -YAW * .8, 0.), door=1., fL=(66., 60., 129.), fR=(120., 116., 129.), tL=-90., tR=-90., hR=(22., 44., -168.), move=(4., -74., -14.), eL=(1., .3, .5), eR=(-1., .3, .5))          # the planks lie 224 behind his middle: the soles flat on them, both on one leaf and he aslant, so that his legs are seen: straight before the crack he was taken for one who breaks through it
    ONE = {**B, **ONE}; U = lambda **k: add(ONE, **k)
    BACK = dict(hips=(40., 0., 0.), belly=(3., 0., 0.), chest=(-10., 0., 0.), head=(-26., 0., 0.), fL=(22., 6., -186.), fR=(-22., 6., -168.), tL=34., tR=30., move=(0., -95., -45.), hL=(62., 122., 160.), hR=(-62., 116., 160.), eL=(.4, -.8, .2), eR=(-.4, -.8, .2))          # his whole length against the doors, from the heels to the shoulders, and both arms spread over them

    def pose(v, name, t):
        p = {k: tuple(v[k]) for k in ('hips', 'belly', 'chest', 'head')}; mv = np.array(v['move'], float); p['hips.move'] = tuple(mv + OFF)
        for n in 'LR':
            to = HAND[n] + np.array(v['h' + n]) + mv + OFF; w = v['door'] if n == 'L' else 0.
            if w: to = to * (1 - w) + (HOLD + np.array(v['hL'])) * w
            r = R.reach(p, ARM[n], tuple(to), v['e' + n]); far[name, 'arm' + n] = max(far.get((name, 'arm' + n), 0), r)
            if n == 'L' and w > .5 or name in LEVEL and n == 'R': R.put(p, 'hand' + n, R.world(p, 'hand' + n), (0, 0, 0))          # the hand that stands on the floor stands upright, whatever the arm does
            p['hand' + n] = tuple(np.array(p.get('hand' + n, (0, 0, 0)), float) + np.array(v['w' + n]))
            if v['t' + n] < -60:          # a sole against the doors: the leg goes there whichever way his hips are turned
                R.reach(p, LEG[n], tuple(FOOT[n] + np.array(v['f' + n]) + OFF), (.1, -1., -.2)); R.put(p, 'foot' + n, R.world(p, 'foot' + n), (v['t' + n], 0, 0)); continue
            p.pop('foot' + n + '.move', 0); p['foot' + n] = (0, 0, 0); r = R.plant(p, LEG[n], tuple(FOOT[n]), tuple(FOOT[n] + np.array(v['f' + n]) + OFF), bend=-1, tip=v['t' + n]); R.put(p, 'foot' + n, R.world(p, 'foot' + n), (v['t' + n], 0, 0)); far[name, 'leg' + n] = max(far.get((name, 'leg' + n), 0), r)
        held = name in ('scoop_warn', 'fling_warn') and t >= 45 or name in ('scoop', 'fling') and t < 9; p['stone.scale'] = (1,) * 3 if held else (.02,) * 3; p['stone.fade'] = -1 if held else 0; return p

    def mix(keys, t):
        ks = [(c, dict(B, **d)) for c, d in keys]
        return {f: key(t, *[(c, k[f]) for c, k in ks]) if len(ks) > 1 else ks[0][1][f] for f in B}

    def clip(name, L, keys, hold=3, extra=None, **kw):
        if only and name not in only: return
        out = {}
        for t in range(0, L, hold): v = mix(keys, t); v = extra(t, v) or v if extra else v; out[t] = pose(v, name, t)
        R.clip(name, L, out, hold=hold, ease='hold', **kw)

    def knock(v, t, t0, k=1.):
        """one blow on the doors from the other side: hand, arm, shoulder, back and at last the free arm; he gives and pushes back"""
        g = lambda late: k * math.exp(-max(0, t - t0 - late) / 9.) * S(min(1., max(0, t - t0 - late) / 4.) * math.pi / 2) * C(max(0, t - t0 - late) * .22) if t > t0 + late else 0.
        return add(v, move=(0, 5 * g(0), -20 * g(0)), hips=(-4 * g(1), 0, 0), belly=(-5 * g(3), 0, 0), chest=(-8 * g(4), 0, 3 * g(5)), head=(-14 * g(7), 0, 6 * g(8)), hR=(-8 * g(9), 14 * g(9), -26 * g(9)))

    def one(t, T=150):
        a = TAU * t / T; v = add(dict(B, **ONE), belly=(1.8 * S(a), 0, 0), chest=(2.6 * S(a - .5), 0, 0), head=(3 * S(a - 1.2), 7 * S(a - .4), 0), hR=(-3 * S(a - .8), 4 * S(a - .8), 7 * S(a - 1)), move=(0, 2 * S(a), 0)); return knock(v, t, 96, .5)
    I = one(0)
    clip('idle', 150, [(0, {})], extra=lambda t, v: one(t))
    clip('walk', 150, [(0, {})], extra=lambda t, v: one(t))          # he never walks: the server wants one

    def two(t, T=120):
        a = TAU * t / T; v = add(dict(B, **BACK), belly=(1.6 * S(a), 0, 0), chest=(2.6 * S(a - .5), 0, 0), head=(3 * S(a - 1.2), 5 * S(a - .4), 0), hR=(0, -2 * S(a), 0), hL=(0, -2 * S(a), 0), move=(0, 2 * S(a), 0))
        g = k = math.exp(-((t - 80) % T) / 9.) * S(min(1, ((t - 80) % T) / 4.) * math.pi / 2); return add(v, move=(0, 0, -13 * g), chest=(-8 * g, 0, 0), head=(-9 * g, 0, 0))
    W = two(0)
    clip('idle_low', 120, [(0, {})], extra=lambda t, v: two(t))

    # BACKHAND (Protect from Melee): the free arm goes across under him and far back over the other shoulder, and comes round flat
    coil = U(hips=(4, 8, 0), belly=(2, 10, -4), chest=(6, 22, -14), head=(-4, -30, 0), hR=(176, 116, 30), wR=(0, 0, 40), move=(4, 2, 8)); coil['eR'] = (-.2, .8, -.5); wound = add(coil, chest=(3, 8, -3), hR=(16, 26, 12))
    sweep = U(hips=(-3, -4, 0), belly=(-4, -8, 3), chest=(-8, -18, 8), head=(-2, 14, 4), hR=(-66, 26, -66), wR=(-20, 0, -30), move=(-4, -8, -10)); sweep['eR'] = (-.9, .5, .1); past = add(sweep, chest=(0, -10, 2), hR=(-60, 10, 70)); mid_ = add(sweep, hR=(110, 60, -20), chest=(6, 22, -6))
    clip('swat_warn', 120, [(0, I), (18, U(chest=(-6, 0, 4), hR=(0, -8, 20), move=(0, -8, 0))), (60, coil), (120, wound)], priority=6)
    clip('swat', 60, [(0, wound), (4, mid_), (9, sweep), (18, past), (40, U(hR=(-34, 40, 20), chest=(0, -6, 3))), (60, I)], priority=6)
    clip('attack', 84, [(0, I), (12, U(chest=(-6, 0, 4), hR=(0, -8, 20), move=(0, -8, 0))), (30, coil), (36, wound), (40, mid_), (45, sweep), (54, past), (70, U(hR=(-34, 40, 20), chest=(0, -6, 3))), (84, I)], priority=6)
    # SCOOP (Protect from Missiles): a handful of the floor, back beside the hip, and up out of the shoulder
    down = U(hips=(-4, 0, 0), chest=(-10, -4, 10), head=(-8, -6, 0), hR=(-14, 8, -20), wR=(-30, 0, 0), move=(-2, -14, -4)); aft = U(hips=(4, -6, 0), belly=(4, -6, 3), chest=(10, -18, 10), head=(-2, 20, 0), hR=(-44, 74, 176), wR=(40, 0, 0), move=(-2, 4, 6)); aft['eR'] = (-.9, .4, -.2); aft2 = add(aft, chest=(2, -5, 1), hR=(-4, 14, 14))
    out = U(belly=(-2, 6, 0), chest=(4, 16, -8), head=(-2, -16, 0), hR=(46, 172, -60), wR=(-60, 0, 0), move=(2, 4, -10)); out['eR'] = (-.9, -.2, .2)
    clip('scoop_warn', 120, [(0, I), (33, down), (48, add(down, hR=(-10, -2, 30))), (84, aft), (120, aft2)], priority=6)
    clip('scoop', 60, [(0, aft2), (4, U(hR=(0, 10, 50), chest=(0, 0, 2))), (9, out), (24, add(out, hR=(6, 14, 30))), (60, I)], priority=6)
    # BEAT (off your tile): three blows on the doors, each harder; at the last the roof lets go
    clip('beat_warn', 180, [(0, I)], extra=lambda t, v: knock(knock(knock(one(0), t, 12, .8), t, 72, 1.3), t, 132, 1.8), priority=6)
    clip('beat', 60, [(0, I)], extra=lambda t, v: knock(one(0), t, 0, 2.3), priority=6)
    # GAP (out of the line): the doors are pressed open a hand's breadth and push his feet before them; both hands go down, he gathers himself and kicks them shut
    slip = U(hips=(10, 0, 0), belly=(-8, 0, 0), chest=(-14, 0, 0), head=(-6, 0, 0), hR=(6, -22, 26), move=(0, 10, -34), fL=(0, 0, -52), fR=(0, 0, -56), tL=10, tR=14); shut = U(hips=(-14, 0, 0), belly=(2, 0, 0), chest=(6, 0, 0), head=(12, 0, 0), hR=(0, -20, 10), move=(0, -10, 14), tL=-8, tR=-8)
    trem = lambda k: lambda t, v: add(v, chest=(1.4 * k(t) * S(t * 1.3), 0, 0), move=(0, 0, 2 * k(t) * S(t * 1.5)), head=(0, 0, 2 * k(t) * S(t * 1.1)))
    clip('gap_warn', 180, [(0, I), (30, U(chest=(-5, 0, 0), hR=(6, -20, 0), move=(0, -2, -6))), (180, slip)], extra=trem(lambda t: t / 180), priority=6)
    clip('gap', 120, [(0, slip), (60, add(slip, move=(0, 4, -6), fL=(0, 0, -6), fR=(0, 0, -6))), (76, add(slip, hips=(8, 0, 0), chest=(-8, 0, 0), move=(0, 8, -12), fL=(0, 26, -40), fR=(0, 0, -6), tL=30)), (86, shut), (100, add(shut, move=(0, 4, -4))), (120, I)], extra=trem(lambda t: 1.4 if t < 76 else 0), priority=6)

    # THEY ARE TOO MUCH FOR ONE HAND: he is thrown forward, goes back into them with his shoulder, turns, and sets his back to them
    flung = dict(B, hips=(-58, 0, 0), belly=(-12, 0, 0), chest=(-10, 0, 0), head=(20, 0, 0), hL=(40, 74, -170), hR=(-40, 74, -170), move=(0, -78, -40), fL=(8, 0, 40), fR=(-10, 0, 20), tL=-20, tR=-10); up_ = dict(B, hips=(-10, 40, 0), belly=(-8, 20, 0), chest=(-8, 24, 0), head=(4, -50, 0), hL=(10, 60, 10), hR=(20, 60, -60), move=(0, -34, 0), fL=(0, 0, 0), fR=(0, 0, -30)); E0 = dict(eL=(.9, .1, .4), eR=(-.9, .1, .4)); turn_ = dict(BACK, **E0, hips=(6, 20, 0), chest=(4, 14, 0), head=(0, -20, 0), hL=(40, 70, 10), hR=(-30, 80, 0), move=(0, -26, 0), fL=(10, 10, -40), fR=(-14, 0, -76), tL=0., tR=0.)
    clip('give', 180, [(0, I), (12, U(move=(0, 6, -40), fL=(0, 0, -40), fR=(0, 0, -44), chest=(-10, 0, 0), head=(-10, 0, 0))), (24, flung), (45, dict(flung, chest=(-14, 0, 0), move=(0, -84, -42))), (72, up_), (90, turn_), (112, dict(BACK, hips=(18, 0, 0), chest=(4, 0, 0), head=(-8, 0, 0), hL=(76, 110, 60), hR=(-76, 110, 60), move=(0, -36, -8), fL=(16, 16, -110), fR=(-18, 6, -130), tL=10., tR=20.)), (138, dict(BACK, chest=(-16, 0, 0), head=(-42, 0, 0), move=(0, -101, -42), hL=(62, 128, 157), hR=(-62, 122, 157))), (180, W)], priority=8)
    # his back to them. BOTH FISTS (get away from him)
    high = dict(BACK, hips=(12, 0, 0), belly=(5, 0, 0), chest=(4, 0, 0), head=(-6, 0, 0), hL=(-52, 330, 60), hR=(52, 330, 60), eL=(.9, .1, .1), eR=(-.9, .1, .1), wL=(-20, 0, 0), wR=(-20, 0, 0), move=(0, -38, -82)); low = dict(BACK, **E0, hips=(-4, 0, 0), belly=(-24, 0, 0), chest=(-32, 0, 0), head=(0, 0, 0), hL=(-52, 72, -130), hR=(52, 72, -130), move=(0, -84, -78))
    clip('pound_warn', 210, [(0, W), (30, dict(BACK, **E0, chest=(-18, 0, 0), hL=(40, 90, 60), hR=(-40, 90, 60), move=(0, -100, -46))), (90, high), (210, dict(high, chest=(6, 0, 0), hL=(-52, 340, 84), hR=(52, 340, 84)))], extra=lambda t, v: add(v, hL=(3 * S(t * 1.2), 0, 0), hR=(-3 * S(t * 1.2), 0, 0)) if t > 100 else v, priority=6)
    clip('pound', 90, [(0, dict(high, chest=(6, 0, 0), hL=(-52, 340, 84), hR=(52, 340, 84))), (9, low), (15, dict(low, hL=(-52, 80, -130), hR=(52, 80, -130), move=(0, -78, -78))), (21, low), (45, low), (90, W)], priority=6)
    # FLING (Protect from Missiles): the right hand leaves the doors for a handful of the floor; the left stays on them
    RE = dict(eR=(-.9, .1, .4)); dig = dict(BACK, **RE, hips=(10, 0, 0), belly=(-20, 0, 0), chest=(-26, 0, 8), head=(-4, 0, 0), hR=(-34, 60, -60), wR=(-30, 0, 0)); up = dict(BACK, hips=(30, -6, 0), belly=(4, -8, 0), chest=(0, -20, 4), head=(-22, 20, 0), hR=(-24, 252, 60), hL=(62, 107, 148), wR=(-20, 0, 0), eR=(-.9, .1, -.1), move=(0, -80, -33)); cast = dict(BACK, hips=(20, 14, 0), belly=(-10, 12, 0), chest=(-18, 22, 0), head=(-10, -20, 0), hR=(40, 124, -130), wR=(-50, 0, 0), eR=(-.9, .2, .2), move=(0, -92, -42))
    clip('fling_warn', 120, [(0, W), (33, dig), (48, dict(dig, hR=(-40, 58, -32))), (87, up), (120, dict(up, chest=(2, -26, 5), hR=(-26, 262, 66)))], priority=6)
    clip('fling', 60, [(0, dict(up, chest=(2, -26, 5), hR=(-26, 262, 66))), (8, cast), (22, dict(cast, hR=(60, 90, -100))), (60, W)], priority=6)
    clip('drum_warn', 180, [(0, W)], extra=lambda t, v: jolt(jolt(jolt(two(0), t, 12, .8), t, 72, 1.3), t, 132, 1.8), priority=6)
    clip('drum', 60, [(0, W)], extra=lambda t, v: jolt(two(0), t, 0, 2.2), priority=6)
    # he is called to it: whoever takes up the bar has his whole attention
    clip('rise', 150, [(0, I), (24, U(head=(6, -26, 6), chest=(2, 6, 0))), (48, U(head=(6, 28, -6), chest=(0, -4, 0))), (72, U(chest=(-8, 0, 4), hR=(0, -6, 10), move=(0, -8, 0))), (90, U(chest=(12, -8, 8), head=(4, 4, 0), hR=(-20, 190, 70), move=(0, 6, 4))), (108, U(chest=(-4, 0, 4), hR=(0, 60, -40), move=(0, -4, -8))), (120, U(chest=(0, 0, 4), hR=(0, 90, -20), move=(0, 0, -6))), (150, I)], priority=10)
    clip('block', 36, [(0, I), (9, add(I, chest=(7, -8, 0), head=(8, 0, -8), hR=(0, 20, 20))), (36, I)], priority=5)
    clip('block_low', 36, [(0, W), (9, add(W, chest=(5, -8, 0), head=(8, 0, -8), hR=(20, 20, -30))), (36, W)], priority=5)
    # THE END: he has no more in him; his feet go out before him, his back slides down the doors, and there he sits, and they stay shut
    sit = dict(BACK, **E0, hips=(24, 0, 0), belly=(2, 0, 0), chest=(-16, 0, 0), head=(-30, 0, 6), hL=(22, 118, 0), hR=(-22, 118, 6), move=(0, -120, -14), fL=(24, 0, -200), fR=(-24, 0, -182), tL=36, tR=32); reel = dict(BACK, hips=(34, 0, 4), belly=(-4, 0, 6), chest=(-14, 8, 8), head=(-26, 12, 10), hL=(64, 60, 110), hR=(-60, 20, 70), move=(6, -100, -38))
    def rest(t, v): return add(v, belly=(1.4 * S((t - 180) * TAU / 120), 0, 0), chest=(2 * S((t - 180) * TAU / 120 - .5), 0, 0), head=(2.4 * S((t - 180) * TAU / 120 - 1), 0, 0)) if t > 180 else v
    clip('death', 300, [(0, W), (15, dict(BACK, chest=(0, -6, -4), head=(-14, 0, -6), hL=(70, 150, 120), hR=(-70, 146, 120))), (45, reel), (75, dict(reel, belly=(-4, 0, -4), chest=(-12, -8, -6), head=(-26, -10, -8))), (117, dict(sit, move=(0, -108, -18))), (126, sit), (134, dict(sit, move=(0, -115, -15), head=(-24, 0, 4))), (144, sit), (300, sit)], extra=rest, priority=10, loop_frames=40)
    if only and 'pet_walk' in only:          # the small one has no doors to hold: he walks, one hand up behind him all the same
        def step(t, T=48):
            a = TAU * t / T; st = 44; fo = lambda ph: (lambda u: (0, 0, -st + 2 * st * u / .6) if u < .6 else (0, 24 * S(math.pi * (u - .6) / .4), st - 2 * st * ease((u - .6) / .4)))((t / T + ph) % 1)
            return dict(B, fL=fo(0), fR=fo(.5), move=(12 * S(a - .5), -9 + 5 * C(2 * a), 0), hips=(-2, 8 * C(a), 5 * S(a - .6)), belly=(-2, 0, -7 * S(a - .8)), chest=(-4, -9 * C(a - .3), -6 * S(a - 1.1)), head=(3 * S(2 * a - 1), 0, 4 * S(a - 1.4)), hL=(10, 60, 90), eL=(.9, .3, .3), hR=(-6, 8, -36 * C(a - .4)))
        clip('pet_walk', 48, [(0, {})], extra=lambda t, v: step(t)); clip('pet_idle', 120, [(0, {})], extra=lambda t, v: add(dict(B, hL=(10, 60, 90), eL=(.9, .3, .3), hR=(-4, 4, -14), move=(0, -5, 0)), chest=(2.4 * S(TAU * t / 120 - .5), 0, 0), head=(2.5 * S(TAU * t / 120 - 1.2), 5 * S(TAU * t / 120), 0), move=(0, 1.8 * S(TAU * t / 120), 0)))
    R.write('clips'); print('reach over 1.05:', {k: round(float(v), 2) for k, v in far.items() if v > 1.05})


def jolt(v, t, t0, k=1.):
    """the same blow, taken with the back"""
    g = lambda late: k * math.exp(-max(0, t - t0 - late) / 9.) * S(min(1., max(0, t - t0 - late) / 4.) * math.pi / 2) if t > t0 + late else 0.; v = dict(v)
    for f, d in dict(move=(0, -4 * g(0), -20 * g(0)), hips=(-5 * g(0), 0, 0), belly=(-6 * g(1), 0, 0), chest=(-9 * g(3), 0, 0), head=(-12 * g(6), 0, 4 * g(7)), hL=(8 * g(8), 12 * g(8), -16 * g(8)), hR=(-8 * g(8), 12 * g(8), -16 * g(8))).items(): v[f] = tuple(np.array(v[f], float) + np.array(d, float))
    return v
