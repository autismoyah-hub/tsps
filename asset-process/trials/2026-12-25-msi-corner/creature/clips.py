"""The otter's movements: idle (it lifts its head and looks about), walk (a low bounding trot), attack (a pounce and bite),
block (it flinches), death (over on its side)."""
import math
from osrskit.rig import key, more, gait, carriage, strike, fall
S, TAU = math.sin, math.tau
from build import LEGS as L4

PHASE = dict(thighFL=0.0, thighFR=0.12, thighBL=0.5, thighBR=0.62)          # a bound: the fore paws, then the hind
LEGS = [(list(n), f, PHASE[n[0]], -1 if n[0].startswith('thighB') else 1) for n, f in L4]
BACK = 46 * .72
BEND = dict(pelvis='hips', between=['loin'], neck=['neck'], head='head', tail=['tail1', 'tail2', 'tail3'])


def make(R, s):
    def stand(p):
        for n, foot, _, bend in LEGS: R.plant(p, n, foot, foot, bend=bend)
        return p

    def idle(t, T=150):
        a = TAU * t / T
        up = key(t, (0, 0.), (40, 0.), (58, 1.), (104, 1.), (122, 0.), (150, 0.))           # lifts its head high and looks left and right
        look = key(t, (0, 0.), (62, 0.), (74, 30.), (88, -28.), (104, 0.), (150, 0.))
        p = {'chest': (1.6 * S(a * 2) + 9 * up, 0, 0), 'loin': (1.0 * S(a * 2 - .6), 0, 0), 'neck': (20 * up + 1.5 * S(a * 2 - 1), look * .4, 0), 'head': (-18 * up + 2 * S(a * 2 - 1.4), look, look * .2),
             'tail1': (0, 6 * S(a), 0), 'tail2': (0, 10 * S(a - .9), 0), 'tail3': (0, 14 * S(a - 1.8), 0), 'jaw': (0, 0, 0)}
        return stand(p)
    R.clip('idle', 150, {t: idle(t) for t in range(0, 150, 5)}, hold=5, ease='hold')

    base = carriage(LEGS, BACK, 'light', pelvis='hips', between=['loin'], neck=['neck'], head='head', tail=['tail1', 'tail2', 'tail3'], k=1.5)
    g = gait(R, LEGS, 20, 4.0, .34, 12, lambda u: more(base(u), loin=(6 * S(TAU * u), 0, 0), tail1=(5 * S(TAU * u - .6), 7 * S(TAU * u), 0), tail2=(9 * S(TAU * u - 1.5), 13 * S(TAU * u - .9), 0), tail3=(12 * S(TAU * u - 2.4), 18 * S(TAU * u - 1.8), 0)))
    R.sampled('walk', g, 20, 2); print('walk reach', round(g.reach, 2))

    # the bite, keyed by hand (the game's pounce rears on the hind legs, which these short legs cannot follow): it coils back with its head low and
    # its tail up, springs the whole of its length forward and off its fore paws, snaps, and worries what it has caught from side to side
    I = idle(0)
    def bite(t):
        fwd = key(t, (0, 0.), (14, 13.), (18, -6.), (22, -21.), (36, -18.), (48, 0.)); low = key(t, (0, 0.), (14, -9.), (18, 1.), (22, -3.), (30, -5.), (48, 0.))
        rear = key(t, (0, 0.), (14, -9.), (18, 17.), (22, 2.), (30, -5.), (48, 0.))
        shake = key(t, (0, 0.), (24, 0.), (27, 30.), (31, -30.), (35, 20.), (39, -10.), (44, 0.), (48, 0.)); jaw = key(t, (0, 0.), (14, -16.), (20, -48.), (24, -2.), (48, 0.))
        p = dict(I); p = more(p, {'hips.move': (0, low, fwd), 'chest': (rear, shake * .2, 0), 'loin': (rear * .5, -shake * .2, 0), 'neck': (key(t, (0, 0.), (14, -6.), (18, 16.), (22, -16.), (48, 0.)), shake * .6, 0),
                                  'head': (key(t, (0, 0.), (14, 8.), (18, -6.), (22, 6.), (32, -4.), (48, 0.)), shake, shake * .8),
                                  'jaw': (jaw, 0, 0), 'tail1': (key(t, (0, 0.), (14, 24.), (20, -8.), (30, 6.), (48, 0.)), -shake * .5, 0), 'tail2': (key(t, (0, 0.), (14, 14.), (22, -6.), (48, 0.)), -shake * .8, 0), 'tail3': (0, -shake, 0)})
        for n, foot, _, bend in LEGS:
            front = n[0].startswith('thighF')
            step = key(t, (0, 0.), (14, 0.), (21, 1.), (36, 1.), (48, 0.))
            hop = key(t, (0, 0.), (14, 0.), (18, 1.), (22, 0.), (36, 0.), (42, .5), (48, 0.)) if front else 0.
            R.plant(p, n, foot, (foot[0], foot[1] + hop * 15, foot[2] - step * (21 if front else 19)), bend=bend)
        return p
    R.clip('attack', 48, {t: bite(t) for t in range(0, 48, 2)}, hold=2, ease='hold', priority=6)

    hurt = more(dict(I), {'chest': (-6, 8, 6), 'neck': (14, 14, 8), 'head': (10, 10, 10), 'jaw': (-20, 0, 0), 'tail1': (0, -14, 0), 'hips.move': (0, -3, 6)})
    R.clip('block', 36, {0: I, 8: stand(hurt), 36: I}, priority=5)

    d = fall(R, s, LEGS, [], BACK, 'side', stand=idle(0), **BEND, pace=1.0, also=['jaw'])
    R.clip('death', d.length, {t: more(d(t), jaw=(key(t, (0, 0), (d.up, -26), (d.length - 20, -10)), 0, 0)) for t in d.times}, hold=d.hold, ease='hold', priority=10, loop_frames=1)
    R.write(str(__import__('pathlib').Path(__file__).parent / 'clips'))
