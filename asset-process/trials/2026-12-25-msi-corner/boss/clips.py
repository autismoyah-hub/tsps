"""Snig's clips. Times in client cycles, 30 a tick. Pitch below nought leans him forward. Every clip is keys of a few numbers
(a lean, where each fist goes, where the pole points); the arms and legs are solved to them."""
import math, pathlib
import numpy as np
from osrskit.rig import key, ease, between
S, C, TAU = math.sin, math.cos, math.tau
HERE = pathlib.Path(__file__).parent
ARM = {n: ('arm' + n, 'fore' + n, 'hand' + n) for n in 'LR'}; LEG = {n: ('thigh' + n, 'shin' + n, 'foot' + n) for n in 'LR'}
REST_P, REST_T = (14., 452., 20.), (20., -112., -138.)          # the pole from its butt to its head, the trap from its top to its mouth, in the still model


def make(R, s, only=None):
    HAND = {n: np.array(R.J['hand' + n]['pivot'], float) for n in 'LR'}; FOOT = {n: np.array(R.J['foot' + n]['pivot'], float) for n in 'LR'}; far = {}
    R.fade('lead', [s.glows['lead']]); R.fade('net', [s.glows['net']])
    B = dict(move=(0., 0., 0.), hips=(0., 0., 0.), belly=(0., 0., 0.), chest=(0., 0., 0.), neck=(0., 0., 0.), head=(0., 0., 0.), jaw=0.,
             hL=(0., 0., 0.), hR=(0., 0., 0.), eL=(.9, .1, .6), eR=(-.9, .1, .6), fL=(0., 0., 0.), fR=(0., 0., 0.), tL=0., tR=0.,
             pd=REST_P, td=REST_T, two=0., lead=0., net=0., netd=(0., -1., 0.), netk=1., trap=1.)
    V = lambda v: np.array(v, float)

    def pose(v, name='idle'):
        p = {k: tuple(v[k]) for k in ('hips', 'belly', 'chest', 'neck', 'head')}; p['hips.move'] = tuple(v['move']); p['jaw'] = (v['jaw'], 0, 0); mv = V(v['move'])
        for n in 'LR':
            p['foot' + n] = (0, 0, 0); r = R.plant(p, LEG[n], tuple(FOOT[n]), tuple(FOOT[n] + V(v['f' + n])), bend=-1, tip=v['t' + n]); far[name, 'leg' + n] = max(far.get((name, 'leg' + n), 0), r)
        r = R.reach(p, ARM['R'], tuple(HAND['R'] + V(v['hR']) + mv), tuple(v['eR'])); far[name, 'armR'] = max(far.get((name, 'armR'), 0), r)
        R.aim(p, 'pole', REST_P, tuple(v['pd']))
        target = HAND['L'] + V(v['hL']) + mv
        if v['two'] > 0:          # the left fist up the shaft above the right one
            d = V(v['pd']); d /= np.linalg.norm(d); shaft = V(R.world(p, 'handR')) + d * 80
            target = target * (1 - v['two']) + shaft * v['two']
        r = R.reach(p, ARM['L'], tuple(target), tuple(v['eL'])); far[name, 'armL'] = max(far.get((name, 'armL'), 0), r)
        R.aim(p, 'trap', REST_T, tuple(v['td'])); p['trap.scale'] = (1, 1, 1) if v['trap'] > .5 else (.02,) * 3
        R.aim(p, 'net', (0, -1, 0), tuple(v['netd']))
        p['net.scale'] = (v['netk'],) * 3 if v['net'] > .5 else (.02,) * 3; p['net.fade'] = -1 if v['net'] > .5 else 0
        p['lead.scale'] = (1,) * 3 if v['lead'] > .5 else (.02,) * 3; p['lead.fade'] = -1 if v['lead'] > .5 else 0
        return p

    def mix(keys, t):
        ks = [(c, dict(B, **d)) for c, d in keys]
        out = {}
        for f in B:
            out[f] = key(t, *[(c, k[f]) for c, k in ks]) if len(ks) > 1 else ks[0][1][f]
        return out

    def add(v, **k):
        v = dict(v)
        for f, d in k.items(): v[f] = tuple(V(v[f]) + V(d)) if isinstance(v[f], (tuple, list)) else v[f] + d
        return v

    def clip(name, L, keys, hold=3, extra=None, **kw):
        if only and name not in only: return
        out = {}
        for t in range(0, L, hold):
            v = mix(keys, t); v = extra(t, v) if extra else v; out[t] = pose(v, name)
        R.clip(name, L, out, hold=hold, ease='hold', **kw)

    def breathe(base, T):
        def f(t, v):
            a = TAU * t / T; b = S(a); v = dict(B, **base)
            return add(v, belly=(1.6 * b, 0, 0), chest=(2.4 * S(a - .5), 0, 1.0 * S(a - .9)), neck=(1.5 * S(a - 1), 0, 0),
                       head=(2.5 * S(a - 1.4), 14 * S(a) * max(0, S(a)) - 9 * max(0, -S(a)), 0), jaw=-4 * max(0, S(a - .8)),
                       move=(3 * S(a - .3), 2.6 * b, 0), hL=(1.5 * S(a - .7), 4 * S(a - .6), 2 * S(a - 1)), hR=(0, 2.4 * S(a - .7), 0))
        return f
    ONE = {}                                                     # form one: trap at his side, pole planted
    TWO = dict(two=1., hR=(72., 6., -36.), pd=(330., 210., -30.), eL=(.9, -.5, .2), eR=(-.9, -.4, .5), trap=0., chest=(-4., 0., 0.), head=(4., 0., 0.), move=(0., -6., 0.))
    clip('idle', 150, [(0, {})], hold=5, extra=breathe(ONE, 150))
    clip('idle2', 120, [(0, {})], hold=4, extra=breathe(TWO, 120))
    I = breathe(ONE, 150)(0, None); W = breathe(TWO, 120)(0, None)

    def walking(base, T):
        def f(t, v):
            a = TAU * t / T; st = 64; up = 34
            def foot(ph):
                u = (t / T + ph) % 1
                return (0, 0, -st + 2 * st * (u / .6)) if u < .6 else (0, up * S(math.pi * (u - .6) / .4), st - 2 * st * ease((u - .6) / .4))
            v = dict(B, **base)
            return add(v, fL=foot(0), fR=foot(.5), move=(12 * S(a - .4), -10 + 8 * C(2 * a + .5), 0), hips=(-2, 9 * C(a), 5 * S(a - .6)), belly=(-2, 0, -4 * S(a - .8)),
                       chest=(-4 + 2 * S(2 * a), -11 * C(a - .3), -4 * S(a - 1.1)), neck=(0, 6 * C(a - .6), 0), head=(4 * S(2 * a - 1.4), 4 * C(a - 1), 0), jaw=-3 * S(2 * a - 1),
                       hL=(0, 9 * S(2 * a - .5), 30 * C(a - .2)), hR=(0, 16 * max(0, S(a)), -30 * C(a - .2)), pd=(0, 0, -30 * C(a - .2)))
        return f
    clip('walk', 54, [(0, {})], extra=walking(ONE, 54))
    clip('walk2', 48, [(0, {})], extra=walking(TWO, 48))

    # THE HOOK (Protect from Melee): the pole goes back over his shoulder, hangs, comes over and is dragged home
    wind = dict(chest=(10, -34, -6), belly=(6, -16, 0), neck=(0, 18, 0), head=(2, 26, 0), hips=(2, -14, 0), jaw=-18, hR=(-6, 130, 108), eR=(-1, -.2, .2), pd=(-30, 130, 420), hL=(-20, 44, -56), fR=(-8, 0, 48), move=(-8, 8, 30))
    high = dict(wind, chest=(18, -42, -8), hR=(-2, 146, 122), pd=(-40, 70, 440), jaw=-24, fL=(10, 46, -12), tL=14., move=(-12, 14, 34), hL=(-28, 66, -66))
    down = dict(chest=(-22, 26, 8), belly=(-12, 12, 0), neck=(6, -10, 0), head=(10, -18, 0), hips=(-6, 10, 0), jaw=-30, hR=(70, -30, -120), eR=(-1, .2, .3), pd=(60, 60, -430), hL=(44, 30, 74), fL=(14, 0, -84), fR=(-8, 0, 40), tR=22., move=(10, -44, -62))
    drag = dict(down, chest=(-8, 6, 4), hR=(40, -20, -30), pd=(40, 90, -420), move=(4, -34, -22), jaw=-16, hL=(20, 20, 30))
    mid = dict(down, chest=(2, -4, 0), hR=(30, 110, -40), pd=(20, 440, -120), move=(2, 2, -24), fL=(10, 56, -60), hL=(10, 60, 0), tR=10.)
    clip('attack', 84, [(0, I), (14, dict(chest=(-6, 6, 0), move=(2, -10, 0))), (36, wind), (42, high), (46, mid), (50, down), (62, drag), (84, I)], hold=2, priority=6)
    clip('hook_warn', 120, [(0, I), (20, dict(chest=(-8, 8, 0), head=(-6, 0, 0), move=(3, -12, 0))), (60, wind), (120, high)], extra=lambda t, v: add(v, pd=(10 * S(t * .5), 14 * S(t * .35), 0), jaw=3 * S(t * .7)) if t > 62 else v, priority=6, sound=[(30, 2502, 10, 4)])
    clip('hook', 72, [(0, high), (5, mid), (10, down), (20, down), (34, drag), (72, I)], hold=2, priority=6, sound=[(8, 2498, 14, 6)])
    wind2 = dict(TWO, **{k: wind[k] for k in ('chest', 'belly', 'neck', 'head', 'hips', 'jaw', 'fR', 'move')}, hR=(104, 112, 24), pd=(-10, 220, 420), eR=(-1, -.2, .2))
    high2 = dict(wind2, chest=(14, -34, -8), hR=(110, 130, 30), pd=(-30, 170, 440))
    down2 = dict(TWO, **{k: down[k] for k in ('chest', 'belly', 'neck', 'head', 'hips', 'jaw', 'fL', 'move')}, hR=(90, -30, -60), pd=(70, 30, -430), two=0., hL=(30, 60, 60))
    clip('hook2_warn', 120, [(0, W), (18, dict(TWO, chest=(-10, 8, 0), move=(3, -16, 0))), (56, wind2), (120, high2)], extra=lambda t, v: add(v, pd=(12 * S(t * .6), 16 * S(t * .4), 0)) if t > 58 else v, priority=6, sound=[(28, 2502, 10, 4)])
    clip('hook2', 72, [(0, high2), (6, dict(down2, chest=(0, -4, 0), pd=(20, 440, -120), hR=(100, 90, -40), two=.6)), (11, down2), (22, down2), (36, dict(down2, hR=(70, -20, -20), pd=(50, 80, -420), move=(4, -22, -6))), (72, W)], hold=2, priority=6, sound=[(9, 2498, 14, 6)])

    # THE SINKER (Protect from Missiles): a lead weight on the hook; he swings it round behind him and slings it off the end of the pole
    back = dict(chest=(8, -30, 0), belly=(4, -12, 0), head=(4, 24, 0), neck=(0, 14, 0), hR=(-10, 90, 80), eR=(-1, -.3, .2), pd=(-60, 250, 340), lead=1., fR=(-4, 0, 22), move=(-4, -4, 10), jaw=-10)
    fore = dict(back, chest=(-4, -10, 0), hR=(4, 110, -20), pd=(-10, 420, -140), move=(0, -8, -6))
    flung = dict(chest=(-20, 22, 0), belly=(-10, 10, 0), head=(12, -16, 0), hR=(60, 20, -136), eR=(-1, .2, .3), pd=(30, 120, -440), lead=0., fL=(6, 0, -40), move=(6, -20, -30), jaw=-32)
    def sl(t, v):          # round and round above him while he takes aim
        return add(v, pd=(150 * S(t * TAU / 30), 0, 130 * C(t * TAU / 30)), chest=(0, 5 * S(t * TAU / 30), 0)) if 50 < t < 138 else v
    over = dict(chest=(6, -12, 0), head=(8, 8, 0), neck=(2, 4, 0), hR=(14, 170, 20), eR=(-1, 0, .4), pd=(0, 420, 0), lead=1., jaw=-14, move=(0, 2, 4))
    clip('sling_warn', 150, [(0, I), (22, back), (50, over), (138, over), (150, back)], extra=sl, priority=6, sound=[(52, 2727, 10, 4), (100, 2727, 10, 4)])
    clip('sling', 60, [(0, back), (5, fore), (9, dict(flung, lead=1.)), (12, flung), (28, dict(flung, pd=(30, 40, -450), jaw=-10)), (60, I)], hold=3, priority=6, sound=[(8, 2706, 12, 6)])
    clip('sling2', 60, [(0, dict(back, trap=0.)), (5, dict(fore, trap=0.)), (9, dict(flung, lead=1., trap=0.)), (12, dict(flung, trap=0.)), (28, dict(flung, pd=(30, 40, -450), jaw=-10, trap=0.)), (60, W)], hold=3, priority=6, sound=[(8, 2706, 12, 6)])
    clip('sling2_warn', 150, [(0, W), (22, dict(back, trap=0.)), (50, dict(over, trap=0.)), (138, dict(over, trap=0.)), (150, dict(back, trap=0.))], extra=sl, priority=6, sound=[(52, 2727, 10, 4), (100, 2727, 10, 4)])

    # THE TRAP (step out from under it): up over his head, mouth down, and down on whoever stands there
    lift = dict(chest=(18, 26, -6), belly=(12, 6, 0), neck=(4, -8, 0), head=(20, -12, 0), jaw=-26, hL=(-56, 330, -10), eL=(1, -.5, .4), td=(-6, -180, -36), hR=(-10, -6, 20), tL=12, tR=12, move=(0, 12, 14))
    cock = dict(lift, chest=(26, 32, -8), hL=(-64, 344, 34), td=(-10, -170, -70), move=(0, 14, 22))
    clap = dict(chest=(-30, -8, 0), belly=(-20, 0, 0), hips=(-12, 0, 0), neck=(20, 0, 0), head=(24, 0, 0), jaw=-34, hL=(-58, 58, -132), eL=(1, .4, .1), td=(-6, -176, -36), hR=(-20, 20, 10), fL=(10, 0, -60), move=(0, -44, -40))
    clip('trap_warn', 180, [(0, I), (30, dict(chest=(-10, -10, 0), move=(-3, -16, 0), hL=(10, -20, 10), head=(8, 0, 0))), (96, lift), (180, cock)],
         extra=lambda t, v: add(v, td=(14 * S(t * .5), 0, 14 * C(t * .5)), jaw=3 * S(t * .8)) if t > 100 else v, priority=6, sound=[(40, 2502, 10, 4), (100, 1997, 10, 4)])
    clip('trap', 84, [(0, cock), (4, dict(lift, chest=(4, 0, 0), fL=(10, 30, -30), hL=(-60, 180, -100))), (8, clap), (14, dict(clap, hL=(-58, 68, -132), move=(0, -36, -40))), (20, clap), (52, clap), (84, I)], hold=2, priority=6, sound=[(7, 511, 15, 7)])

    # HALF HEALTH: he looks at the trap, finds it split, flings it away behind him and takes the pole in both hands
    look = dict(hL=(-30, 70, -40), td=(-60, -100, -60), head=(-16, -30, 0), neck=(-6, -14, 0), chest=(-4, 12, 0), jaw=-6)
    fling = dict(chest=(10, 36, 0), belly=(6, 16, 0), head=(6, -30, 0), hL=(46, 170, 120), eL=(1, -.2, -.2), td=(40, 40, 170), jaw=-36, move=(8, 2, 10))
    roar = dict(TWO, chest=(16, 0, 0), belly=(8, 0, 0), neck=(8, 0, 0), head=(22, 0, 0), jaw=-44, hR=(10, 90, -30), pd=(160, 330, -80), move=(0, 8, 6), tL=8, tR=8)
    clip('change', 180, [(0, I), (24, look), (56, look), (80, fling), (88, dict(fling, trap=0.)), (110, dict(W, chest=(-14, 0, 0), move=(0, -18, 0))), (138, roar), (162, roar), (180, W)],
         extra=lambda t, v: add(v, head=(0, 7 * S(t * .5), 0)) if 30 < t < 56 else add(v, jaw=6 * S(t * 1.6), chest=(2 * S(t * 1.3), 0, 0)) if 136 < t < 164 else v, priority=8, sound=[(86, 511, 14, 6), (136, 512, 14, 6)])

    # THE CAST NET (get in close to him): he takes the net from his belt, swings it wide over his head and lets it fly flat
    nup = dict(TWO, two=0., net=1., netk=.7, hL=(-40, 230, -30), eL=(1, 0, .2), netd=(0, -1, 0), chest=(12, 6, 0), head=(16, 0, 0), jaw=-20, hR=(-20, 0, 0), pd=(-20, 440, 20), move=(0, 6, 8))
    def whirl(t, v):
        if not 45 < t < 225: return v
        a = TAU * (t - 45) / 45; g = min(1, (t - 45) / 120)
        return add(dict(v, netk=.7 + .75 * g, netd=(C(a) * .9, -.35 + .55 * g, S(a) * .9)), hL=(26 * C(a), 0, 26 * S(a)), chest=(0, 8 * S(a), 5 * C(a)))
    throw = dict(TWO, two=0., net=1., netk=1.7, netd=(0., .25, -1.), hL=(-60, 80, -150), eL=(1, .2, .1), chest=(-24, -20, 0), belly=(-12, 0, 0), head=(20, 8, 0), jaw=-36, fL=(8, 0, -50), move=(0, -24, -30), hR=(-30, 20, 30), pd=(-60, 300, 180))
    clip('net_warn', 240, [(0, W), (24, dict(TWO, chest=(-10, -8, 0), move=(0, -18, 0), hL=(0, -30, 10))), (45, nup), (225, nup), (240, dict(nup, chest=(18, 30, 0), netk=1.45, netd=(.4, .2, .9), hL=(20, 200, 60)))], extra=whirl, priority=6, sound=[(48, 2727, 12, 5), (93, 2727, 12, 5), (138, 2727, 12, 5), (183, 2727, 12, 5)])
    clip('net', 90, [(0, dict(nup, chest=(18, 30, 0), netk=1.45, netd=(.4, .2, .9), hL=(20, 200, 60))), (6, throw), (9, dict(throw, netk=2.3)), (12, dict(throw, net=0.)), (40, dict(throw, net=0.)), (90, W)], hold=3, priority=6, sound=[(6, 2706, 14, 6), (14, 511, 15, 7)])

    clip('block', 36, [(0, I), (9, add(I, chest=(10, 8, 0), head=(10, 0, -8), hL=(16, 18, 10), hR=(-10, 8, 14), move=(0, -2, 8))), (36, I)], priority=5)
    clip('block2', 36, [(0, W), (9, add(W, chest=(10, 8, 0), head=(10, 0, -8), hR=(-10, 8, 14), move=(0, -2, 8))), (36, W)], priority=5)

    # BEFORE: on his heels at the water, weaving at the trap, his head down
    TEND = dict(move=(0., -52., 14.), chest=(-18., 8., 0.), belly=(-10., 0., 0.), neck=(-4., 0., 0.), head=(-18., 6., 0.), hL=(-24., -4., -66.), td=(-176., -12., -50.), hR=(52., -46., -60.), pd=(120., 90., -380.), eR=(-1., .2, .4))
    clip('tend', 120, [(0, {})], hold=4, extra=lambda t, v: add(dict(B, **TEND), hR=(14 * S(TAU * t / 40), 8 * C(TAU * t / 40), 0), head=(3 * S(TAU * t / 120), 6 * S(TAU * t / 120), 0), chest=(1.6 * S(TAU * t / 60), 0, 0), jaw=-5 * max(0, S(TAU * t / 60))))
    T0 = dict(B, **TEND)
    clip('rise', 150, [(0, T0), (18, dict(TEND, head=(14, 36, 0), neck=(6, 16, 0), jaw=-10)), (48, dict(TEND, head=(14, 36, 0), neck=(6, 16, 0), jaw=-14)), (84, dict(chest=(14, 0, 0), head=(20, 0, 0), jaw=-42, hL=(20, 60, -10), hR=(-20, 70, 0), pd=(-60, 440, -20), move=(0, 8, 4), td=(40, -100, -100))),
                        (120, dict(chest=(12, 0, 0), head=(18, 0, 0), jaw=-40, hL=(22, 62, -12), hR=(-22, 72, 0), pd=(-66, 440, -20), move=(0, 8, 4), td=(46, -100, -100))), (150, I)],
         extra=lambda t, v: add(v, jaw=6 * S(t * 1.7), head=(0, 4 * S(t * 1.4), 0)) if 84 < t < 120 else v, priority=8, sound=[(82, 512, 14, 6)])

    # THE END: beaten, he sits down hard in the wet, lays the pole by and sulks over what is left of his withies
    SIT = dict(TWO, two=0., move=(0., -92., 34.), hips=(14., 0., 0.), belly=(-8., 0., 0.), chest=(-14., 0., 0.), neck=(-6., 0., 0.), head=(-20., 0., 6.), jaw=-4., fL=(26., 0., -84.), fR=(-26., 0., -84.), tL=30., tR=30.,
               hR=(-6., -94., -30.), eR=(-1., .5, .4), pd=(60., 16., -440.), hL=(-70., -74., -84.), eL=(1., .2, .2))
    reel = dict(TWO, two=0., chest=(16, 14, 8), head=(20, 20, 10), jaw=-30, hL=(30, 110, 30), hR=(-30, 60, 20), pd=(-120, 420, 60), move=(10, 0, 30), fR=(-10, 0, 40))
    def sit(t, v):
        if t < 120: return v
        a = TAU * (t - 120) / 100
        return add(v, chest=(1.8 * S(a), 0, 0), head=(2 * S(a - .6), 9 * S(a * .5), 0), hL=(5 * S(a * 2), 3 * C(a * 2), 0))
    clip('death', 340, [(0, W), (24, reel), (52, dict(reel, head=(-10, -16, -6), chest=(-6, -8, -4), move=(-6, -20, 20))), (84, dict(SIT, chest=(10, 0, 0), head=(14, 0, 0), jaw=-30, hL=(-10, 30, -40), hR=(-20, -90, -20))),
                        (102, dict(SIT, move=(0, -84, 34), chest=(-4, 0, 0))), (130, SIT), (339, SIT)], extra=sit, priority=10, loop_frames=1, sound=[(80, 511, 14, 6), (150, 2502, 8, 3)])
    R.write(str(HERE / 'clips'))
    print('reach over 1:', {f'{k[0]} {k[1]}': round(float(v), 2) for k, v in far.items() if v > 1.01})
