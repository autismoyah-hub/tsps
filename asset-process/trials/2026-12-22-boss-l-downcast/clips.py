"""How he moves. Run inside build.py (s, R, X, Q, np are there). Knuckles and soles are placed in the world; the trunk moves between them."""
import math
from osrskit.rig import key, rot, ease, gait, euler
from scipy.spatial.transform import Rotation as Turn
V = lambda *a: np.array(a, float)
sn, cs, PI, TAU = math.sin, math.cos, math.pi, math.tau
K = Q.K
HAND = {n: V(*R.J['hand'+n]['pivot']) for n in 'LR'}                 # wrists, standing
FOOT = {n: V(*Q.FOOT[n]) for n in 'LR'}
SIDE = {'L': 1, 'R': -1}
CH = ['chain1', 'chain2', 'chain3']
END = V(*R.J['chain3']['pivot'])
WH = V(*X.WHEEL)*K
REACH = {}


def hand(p, n, at, tip=0., pole=None, turn=None):
    """wrist of hand n at world point `at`, the hand itself level (tip: knuckles up)"""
    r = R.reach(p, Q.ARM[n], tuple(at), pole)
    R.put(p, 'hand'+n, tuple(at), turn if turn is not None else (tip, 0, 0)); p['hand'+n+'.move'] = (0, 0, 0)
    REACH['hand'] = max(REACH.get('hand', 0), r)


def foot(p, n, at=None, tip=0., bend=-1):
    r = R.plant(p, Q.LEG[n], tuple(FOOT[n]), tuple(FOOT[n] if at is None else at), bend, tip=tip)
    REACH['foot'] = max(REACH.get('foot', 0), r)


def stand(p, hands={}, feet={}):
    for n in 'LR':
        foot(p, n, *feet.get(n, (None, 0.)))
        hand(p, n, *hands.get(n, (HAND[n],)))
    return p


def trail(p, drag=(0, 0, 0)):
    R.hang(p, CH, tuple(END + V(*drag)), start='yoke')
    return p


def hung(p, rise, spin=0.):
    """rope stands straight up from the wheel wherever the cage is"""
    top = R.world(p, 'cage', tuple(V(*R.J['rope']['pivot'])))
    R.put(p, 'rope', tuple(top), (0, spin, 0)); return p


def swing(t, per, lag=0.): return sn(TAU*t/per - lag)


def clav(p):
    """the ring round each shoulder takes half the arm's turn, so the seam is stretched over two bands and not torn across one"""
    for n in 'LR':
        v = Turn.from_matrix(rot(*p.get('sh'+n, (0, 0, 0)))).as_rotvec()
        p['clav'+n] = euler(Turn.from_rotvec(v*.5).as_matrix())
    return p


# ------------------------------------------------------------- idle: heavy breathing, a look round, the knuckles shift, the wheel creaks
def idle(t):
    b = swing(t, 60); b2 = swing(t, 60, .9); slow = swing(t, 120)
    chew = max(0, sn(TAU*t/15))**2 if 66 <= t < 96 else 0
    p = {'pelvis.move': (6*slow, 6*b, 0), 'pelvis': (0, 0, -1.2*slow), 'chest': (1.8*b, 0, 0), 'neck': (-2.5*b2, 5*swing(t, 120, .5), 0),
         'head': (-1.5*b2, 9*swing(t, 120, 1.0), 4*swing(t, 120, 1.6)), 'jaw': (-3 - 3*max(0, -b) - 9*chew, 0, 0),
         'beard': (4*swing(t, 60, 1.8), 0, 4*swing(t, 120, 2.0)), 'beard2': (6*swing(t, 60, 2.6), 0, 6*swing(t, 120, 2.8)),
         'cage': (-.8*b2, 0, 1.6*swing(t, 120, .9)), 'wheel': (0, 0, key(t, (0, 0), (24, 0), (34, 30), (40, 26), (84, 26), (96, -4), (102, 0), (120, 0))),
         'lamp': (3*swing(t, 60, 1.4), 0, 7*swing(t, 40, 0))}
    p['bell'] = (7*swing(t, 60, 2.2), 0, 9*swing(t, 60, .4))
    lift = sn(PI*(t-28)/30) if 28 < t < 58 else 0                       # he lifts one fist off the floor and sets it down again
    stand(p, {'R': (HAND['R'] + V(-10*lift, 44*lift, -6*lift), -22*lift)})
    return trail(p, (5*swing(t, 120, 2.2), 0, 0))


R.sampled('idle', lambda t: clav(idle(t)), 120, 5)

# ------------------------------------------------------------- walk: on his knuckles, foot then fist on each side, the cage lurching after him
CYCLE = 80


def walkbody(u):
    a = sn(TAU*u); a2 = sn(TAU*u - .8); b = sn(2*TAU*u)
    return {'pelvis.move': (24*a, -25 + 14*sn(2*TAU*u - .5), 0), 'pelvis': (2.5*b, 7*sn(TAU*u + 1.2), -7*a), 'chest': (-1.5 + 3.5*sn(2*TAU*u - 1.4), -11*sn(TAU*u + 1.2), 6*a),
            'neck': (-2*sn(2*TAU*u - 2), 4*a2, 0), 'head': (3*sn(2*TAU*u - 2.6), 3*sn(TAU*u - 1.4), -2*a2), 'jaw': (-5 - 4*sn(2*TAU*u - 3), 0, 0),
            'beard': (9*sn(2*TAU*u - 3.4), 0, 8*sn(TAU*u - 2)), 'beard2': (13*sn(2*TAU*u - 4.2), 0, 12*sn(TAU*u - 2.7)),
            'cage': (3.5*sn(2*TAU*u - 2.4), 0, 9*sn(TAU*u - 1.1)), 'wheel': (0, 0, 16*sn(TAU*u - 1.6)),
            'lamp': (16*sn(2*TAU*u - 3), 0, 22*sn(TAU*u - 2.2))}


legs = [(Q.LEG[n], tuple(FOOT[n]), ph, -1) for n, ph in (('L', .0), ('R', .5))]
arms = [(Q.ARM[n], tuple(HAND[n]), ph, (SIDE[n]*.75, .15, .65)) for n, ph in (('L', .25), ('R', .75))]
g = gait(R, legs + arms, CYCLE, 4.0, .63, 66, walkbody, tip=32)


def walk(t):
    p = g(t)
    p['bell'] = (14*swing(t, CYCLE/2, 2.6), 0, 24*swing(t, CYCLE, 2.4))
    return trail(p, (10*swing(t, CYCLE, 2.0), 0, 10*swing(t, CYCLE/2, 1.0)))


R.sampled('walk', lambda t: clav(walk(t)), CYCLE, 3)
print('walk reach', round(g.reach, 3), 'half stance', round(g.half, 1))


def clear(p, joints, turn, sign, limit):
    """turn joint `turn` until what `joints` carry is out of the floor"""
    n = 0
    while R.low(p, BODY, joints) < -6 and n < limit:
        x = p.get(turn, (0, 0, 0)); p[turn] = (x[0] + 3*sign, x[1], x[2]); n += 3


from types import SimpleNamespace
BODY = SimpleNamespace(P=s.P, L=s.L)


def clipf(name, f, holds, **seq):
    times = [sum(holds[:i]) for i in range(len(holds))]
    R.clip(name, sum(holds), {t: clav(f(t)) for t in times}, hold=list(holds), ease='hold', **seq)


K3 = lambda t, *pts: np.array(key(t, *pts), float)

# ------------------------------------------------------------- attack: the right fist goes up past the wheel and comes down like a dropped load
def attack(t):
    k = lambda *pts: key(t, *pts)
    rise = k((0, 0), (6, .15), (22, 1), (30, 1.08), (33, .35), (35, -0.0), (90, 0))
    hit = k((0, 0), (31, 0), (35, 1), (50, 1), (66, .45), (90, 0))
    p = {'pelvis.move': (k((0, 0), (22, 26), (32, 28), (36, -20), (52, -14), (90, 0)), 16*rise - 34*hit, 30*rise - 52*hit),
         'pelvis': (8*rise - 2*hit, 8*rise - 5*hit, 4*rise - 2*hit), 'chest': (13*rise - 10*hit, 20*rise - 18*hit, 9*rise - 6*hit),
         'neck': (k((0, 0), (10, 4), (24, 10), (31, 12), (35, -6), (50, -4), (90, 0)), k((0, 0), (22, -16), (35, 8), (90, 0)), 0),
         'head': (k((0, 0), (24, 8), (31, 12), (35, -9), (41, -3), (54, -6), (90, 0)), k((0, 0), (22, -14), (35, 4), (90, 0)), k((0, 0), (22, -8), (35, 6), (90, 0))),
         'jaw': (k((0, -3), (8, -8), (20, -30), (30, -34), (36, -4), (44, -14), (60, -8), (90, -3)), 0, 0),
         'beard': (k((0, 0), (24, -16), (31, -20), (36, 24), (42, -12), (50, 8), (62, -3), (90, 0)), 0, 0),
         'beard2': (k((0, 0), (27, -22), (33, -26), (39, 32), (46, -18), (55, 10), (68, -3), (90, 0)), 0, 0),
         'cage': (k((0, 0), (24, 4), (35, -2), (39, -9), (44, 5), (50, -2), (58, 0), (90, 0)), 0, k((0, 0), (24, 6), (36, -3), (40, 6), (45, -3), (52, 0), (90, 0))),
         'wheel': (0, 0, k((0, 0), (10, 0), (30, -150), (36, -160), (60, -60), (90, 0))),
         'lamp': (k((0, 0), (24, -22), (35, -20), (40, 46), (48, -28), (58, 16), (70, -7), (90, 0)), 0, k((0, 0), (20, -18), (38, 20), (54, -10), (72, 0), (90, 0)))}
    p['bell'] = (k((0, 0), (24, 20), (35, 20), (40, -38), (48, 26), (58, -14), (70, 6), (90, 0)), 0, k((0, 0), (20, 14), (38, -20), (50, 12), (66, -4), (90, 0)))
    for n in 'LR': foot(p, n)
    rest = HAND['R']; sh = R.world(p, 'shR')
    up = sh + V(-250, 285, 20); down = V(-150, 68, -345)
    at = K3(t, (0, tuple(rest)), (6, tuple(rest + V(-70, 60, -20))), (13, tuple(sh + V(-300, 40, -60))), (22, tuple(up)), (30, tuple(up + V(-10, 18, 40))),
            (33, (-300, 330, -310)), (35, tuple(down)), (52, tuple(down)), (68, (-270, 190, -270)), (84, tuple(rest)), (90, tuple(rest)))
    tip = k((0, 0), (8, 10), (22, 150), (30, 165), (35, -5), (52, -5), (68, 25), (84, 0), (90, 0))
    pole = K3(t, (0, (-.75, .15, .65)), (20, (-.35, -.2, 1)), (35, (-1, .4, .3)), (68, (-.9, .3, .5)), (90, (-.75, .15, .65)))
    hand(p, 'R', at, tip, tuple(pole))
    lean = k((0, 0), (22, 1), (32, 1), (36, 0), (90, 0))
    hand(p, 'L', HAND['L'] + V(20, 0, -26)*lean, 0.)
    return trail(p, (k((0, 0), (36, 0), (42, 26), (52, -10), (64, 0), (90, 0)), 0, 0))


clipf('attack', attack, [4, 4, 4, 4, 3, 3, 3, 3, 3, 2, 2, 3, 3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 2], priority=6)

# ------------------------------------------------------------- spit: braced wide, he swells, throws his head back with the jaw dropped, and heaves it out
def spit(t):
    k = lambda *pts: key(t, *pts)
    wind = k((0, 0), (6, .1), (30, 1), (40, 1.1), (44, -.3), (46, 0), (90, 0))
    heave = k((0, 0), (41, 0), (45, 1), (56, .9), (74, .2), (90, 0))
    shake = sn(TAU*t/6)*k((0, 0), (16, 0), (30, 1), (41, 1), (43, 0), (90, 0))
    p = {'pelvis.move': (3*shake, -8*wind - 26*heave, 34*wind - 44*heave), 'pelvis': (3*wind - 3*heave, 0, 0),
         'chest': (14*wind - 8*heave, 0, 1.5*shake), 'chest.move': (0, 16*wind, 0),
         'neck': (24*max(0, wind) - 10*heave, 0, 0), 'head': (30*max(0, wind) - 14*heave, 3*shake, 0),
         'jaw': (k((0, -3), (10, -6), (28, -34), (40, -48), (46, -52), (58, -40), (70, -6), (90, -3)), 0, 0),
         'beard': (k((0, 0), (30, -26), (41, -34), (47, 30), (55, -14), (66, 6), (90, 0)), 0, 0),
         'beard2': (k((0, 0), (34, -30), (43, -40), (50, 40), (59, -20), (72, 8), (90, 0)), 0, 3*shake),
         'cage': (-4*max(0, wind) + 4*heave, 0, 2*shake), 'wheel': (0, 0, k((0, 0), (30, 40), (44, 40), (52, -40), (90, 0))),
         'lamp': (k((0, 0), (30, -20), (45, 40), (54, -26), (66, 12), (90, 0)), 0, 8*shake)}
    p['bell'] = (k((0, 0), (30, 24), (45, -36), (54, 24), (66, -10), (90, 0)), 0, 7*shake)
    brace = ease(min(1, t/18))*ease(min(1, max(0, (84 - t)/22)))
    for n in 'LR':
        foot(p, n)
        hand(p, n, HAND[n] + V(SIDE[n]*52, 0, -12)*brace + V(0, 26*sn(PI*min(1, t/18)), 0))
    return trail(p, (0, 0, 0))


clipf('spit', spit, [4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 3, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 3, 4], priority=6)

# ------------------------------------------------------------- THE WINDING (warning, 5 ticks): lamp lights, the wheel runs, the rope drops taut, he is hauled
#   up off the floor kicking, hangs, and the rope lets go: the fall is the last 8 cycles, so that he lands on the damage tick
HIGH = 330


def winding(t):
    k = lambda *pts: key(t, *pts)
    y = k((0, 0), (22, -26), (30, -30), (36, 70), (44, 60), (70, 190), (78, 180), (104, HIGH), (141, HIGH + 18), (143, HIGH + 6), (146, 200), (148, 80), (150, 0))
    air = k((0, 0), (30, 0), (44, 1), (141, 1), (147, .6), (150, 0))
    sway = sn(TAU*(t-44)/58)*k((0, 0), (44, 0), (60, 1), (128, 1), (142, 0), (150, 0))
    kick = 1.5*sn(TAU*(t - 40)/22)*air*k((0, 0), (40, 1), (118, 1), (138, .2), (150, 0))
    look = k((0, 0), (8, 0), (18, 1), (30, 1), (42, 0), (150, 0))
    p = {'pelvis.move': (44*sway, y, 0), 'pelvis': (20*air - 26*k((0, 0), (141, 0), (148, 1), (150, 0)), 18*sway, 13*sway + 4*kick),
         'chest': (-4*air + 6*kick, -6*kick, -3*sway), 'neck': (14*look - 8*air, 0, 0), 'head': (24*look - 10*air + 5*kick, 16*sway*air, -6*sway),
         'jaw': (k((0, -3), (16, -12), (32, -28), (44, -46), (60, -18), (90, -34), (120, -20), (143, -50), (150, -54)), 0, 0),
         'beard': (-24*look + 10*kick - 8*air, 0, 14*sway), 'beard2': (-16*look + 16*kick - 10*air, 0, 22*sway),
         'cage': (3*k((0, 0), (30, 0), (36, 1), (42, -.6), (48, 0), (150, 0)), 0, 3*sway),
         'wheel': (0, 0, -(t*t*.09 if t < 40 else 144 + (t-40)*9.5) if t < 143 else 0),
         'lamp': (20*sway + 30*k((0, 0), (30, 0), (38, 1), (46, -.6), (56, 0), (150, 0)), 0, 30*sway),
         'flame.fade': -1 if t >= 6 and not 12 <= t < 18 and not 24 <= t < 27 else 0,
         'rope.fade': -1 if t >= 18 else 0}
    p['bell'] = (16*sway + 10*sn(TAU*t/20)*air, 0, sn(TAU*t/24)*k((0, 0), (6, 0), (18, 34), (40, 48), (141, 40), (150, 10)))     # it rings all the way up
    w = ease(air)
    for n in 'LR':
        q = SIDE[n]
        # on the floor the feet and fists hold; in the air they hang and thrash
        b = dict(p)
        if w <= 0:
            foot(b, n)
            hand(b, n, HAND[n] + V(q*26, 0, -8)*min(1, t/20), 0.)
        dang_h = R.world(p, 'sh'+n) + V(q*(172 + 40*kick*q), -232 + 56*max(0, q*kick), -80 + 70*q*kick)
        dang_f = R.world(p, 'th'+n, tuple(FOOT[n])) + V(q*8, 30 + 24*max(0, -q*kick), 6 - 62*q*kick)
        if w > 0:
            hand(b, n, (HAND[n] + V(q*30, 0, -8))*(1-w) + dang_h*w, -40*w, (q, .1, .5))
            r = R.plant(b, Q.LEG[n], tuple(FOOT[n]), tuple(FOOT[n]*(1-w) + dang_f*w), -1, tip=-28*w)
        if t >= 149:
            hand(b, n, HAND[n] + V(q*60, 0, -30), 0.); foot(b, n, FOOT[n] + V(q*24, 0, 0))
        for key_ in [j for j in b if j.startswith(('hand', 'fore', 'sh', 'th', 'shin', 'foot'))]: p[key_] = b[key_]
    p['shadow.scale'] = (k((0, 1), (30, 1), (100, 1.2), (141, 1.25), (150, 1.1)), 1, k((0, 1), (30, 1), (100, 1.2), (141, 1.25), (150, 1.1)))
    trail(p, (16*sway, 0, 0))
    if t >= 36: R.hang(p, CH, tuple(R.world(p, 'cage', tuple(END)) + V(0, -40, 0)) if y > 70 else tuple(END), start='yoke')
    return hung(p, y)


HW = [3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 3, 3, 3] + [3]*7 + [3]*6 + [4]*6 + [4]*6 + [3, 3, 2, 3, 2, 2, 2, 2]
HW = list(HW)
while sum(HW) > 150: HW[HW.index(4)] = 3
while sum(HW) < 150: HW[HW.index(3)] = 4
clipf('warn', winding, HW, priority=7)

# ------------------------------------------------------------- the landing (starts on the damage tick): flattened, then up with a shake
def slam(t):
    k = lambda *pts: key(t, *pts)
    sq = k((0, .75), (3, 1), (8, .8), (20, .9), (36, .55), (60, 0))
    bounce = k((0, 0), (3, 0), (8, 1), (13, 0), (17, .3), (21, 0), (60, 0))
    shake = sn(TAU*t/8)*k((0, 0), (32, 0), (36, 1), (48, .6), (54, 0), (60, 0))
    jolt = k((0, 0), (3, 0), (6, 46), (10, 0), (13, 16), (17, 0), (60, 0))
    p = {'pelvis.move': (0, -132*sq + 52*bounce, 0), 'pelvis': (-5*sq, 0, 0), 'chest': (-9*sq + 7*bounce, 0, 0), 'cage.move': (0, jolt, 0),
         'neck': (-6*sq + 8*bounce, 8*shake, 0), 'head': (-8*sq + 12*bounce, 18*shake, 9*shake),
         'jaw': (k((0, -44), (4, -8), (10, -30), (20, -6), (36, -16), (60, -3)), 0, 0),

         'beard2': (k((0, -50), (6, 40), (12, -26), (19, 16), (30, -4), (60, 0)), 0, 20*shake),
         'cage': (k((0, 2), (3, -11), (8, 6), (13, -4), (18, 2), (24, 0), (60, 0)), 0, k((0, 0), (4, 5), (9, -4), (14, 2), (20, 0), (60, 0)) + 2*shake),
         'wheel': (0, 0, k((0, 0), (6, 70), (14, -30), (22, 16), (30, 0), (60, 0))),
         'lamp': (k((0, -30), (4, 56), (10, -36), (17, 24), (26, -12), (36, 5), (60, 0)), 0, 20*shake),
         'flame.fade': -1 if t < 9 else 0, 'rope.fade': -1 if t < 6 else 0}
    p['bell'] = (k((0, -30), (4, 62), (10, -46), (17, 34), (26, -22), (36, 12), (48, -5), (60, 0)), 0, 14*shake)
    spread = k((0, 1), (24, 1), (48, 0), (60, 0))
    for n in 'LR':
        foot(p, n, FOOT[n] + V(SIDE[n]*24, 0, 0)*spread)
        hand(p, n, HAND[n] + V(SIDE[n]*100, 0, -34)*spread + V(0, 36*(sn(PI*(t-26)/22) if 26 < t < 48 else 0), 0), 0., (SIDE[n]*(.75 + .25*spread), .15 + .6*spread, .65 - .4*spread))
    clear(p, ['beard'], 'beard', 1, 130); clear(p, ['beard2'], 'beard2', 1, 130)
    w = 1 + .1*spread
    p['shadow.scale'] = (w, 1, w)
    trail(p, (0, 0, k((0, 40), (4, -16), (10, 8), (18, 0), (60, 0))))
    return hung(p, 0)


clipf('slam', slam, [3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4], priority=7)

# ------------------------------------------------------------- death: a last roar, the arms give, the cage drives him into the floor, the wheel runs off and
#   falls flat, the eyes go out, and the salt closes over him
WJ = V(*R.J['wheel']['pivot'])
LOW = BODY


def death(t):
    k = lambda *pts: key(t, *pts)
    roar = k((0, 0), (8, .5), (22, 1), (34, .9), (46, 0), (200, 0))
    knees = k((0, 0), (34, 0), (58, 1), (200, 1))
    flat = k((0, 0), (52, 0), (66, .42), (80, .38), (92, 1.0), (98, .93), (104, 1), (200, 1))
    give = k((0, 0), (44, 0), (60, 1), (200, 1))
    stag = sn(TAU*t/18)*k((0, 0), (6, 1), (30, .5), (40, 0), (200, 0))
    p = {'pelvis.move': (14*stag, -42*knees - 108*flat, 24*roar - 10*flat), 'pelvis': (4*roar + 8*knees - 10*flat, 0, 3*stag + 4*flat),
         'chest': (14*roar - 13*flat, 5*stag, -8*flat), 'chest.move': (0, -48*flat, 0),
         'neck': (22*roar - 10*flat, 10*stag, 0), 'head': (26*roar - 7*flat, 16*stag + 8*flat, k((0, 0), (90, 0), (104, 15), (200, 15))),
         'jaw': (k((0, -3), (10, -30), (24, -52), (40, -34), (52, -10), (92, -34), (100, -8), (112, -18), (130, -13), (200, -13)), 0, 0),
         'beard': (k((0, 0), (22, -30), (44, 6), (92, -18), (100, 22), (110, 4), (124, 12), (200, 12)), 0, 8*stag),
         'beard2': (k((0, 0), (24, -34), (48, 8), (94, -24), (104, 30), (116, 8), (130, 22), (200, 22)), 0, 12*stag),
 
         'lamp': (k((0, 0), (22, -24), (66, 34), (84, -26), (96, 60), (110, -20), (126, 20), (144, -8), (160, 0), (200, 0)), 0, k((0, 0), (92, 0), (104, 40), (120, -24), (136, 12), (152, 0), (200, 0))),
         'eye.fade': 0 if t < 112 else (0 if 118 <= t < 124 else (.5 if t < 140 else 1)),
         'take0.fade': -1 if t >= 128 else 0, 'take1.fade': -1 if t >= 144 else 0, 'take2.fade': -1 if t >= 160 else 0}
    p['bell'] = (k((0, 0), (22, -20), (60, 14), (92, -16), (98, 66), (106, 40), (116, 74), (130, 66), (200, 66)), 0, k((0, 0), (20, 16), (44, -18), (70, 10), (100, -8), (130, 0), (200, 0)))
    for n in 'LR':
        q = SIDE[n]
        foot(p, n, FOOT[n] + V(q*70, 0, 228)*flat, 0., 1 if flat > .6 else -1)
        h0 = HAND[n]; up = R.world(p, 'sh'+n) + V(q*150, -90, -60)
        slide = V(q*352, 110, -235)
        r = max(0, roar - .1) if n == 'R' else max(0, roar - .35)
        at = h0 + (up - h0)*r
        at = at + (slide - at)*k((0, 0), (50 if n == 'L' else 60, 0), (90, 1), (200, 1))
        hand(p, n, at, 40*r, (q*(.75 + .25*flat), .15 + .7*flat, .65 - .5*flat))
    # the wheel: off its yoke as he hits, up, down beside him, a short roll, and flat
    if t >= 92:
        u = (t - 92)
        start = V(*R.world(dict(p), 'cage', tuple(WJ)))
        path = K3(t, (92, tuple(start)), (100, tuple(start + V(130, 40, 0))), (116, (330, 112, 20)), (124, (388, 112, -10)), (132, (424, 112, -40)), (146, (426, 30, -40)), (200, (426, 30, -40)))
        roll = k((92, 0), (100, 30), (116, 140), (132, 300), (146, 310))
        tilt = k((92, 0), (110, 8), (126, -6), (132, 10), (136, 34), (142, 90), (146, 80), (150, 90), (200, 90))
        yaw = k((92, 0), (116, 40), (146, 62), (200, 62))
        M = rot(0, yaw, 0) @ rot(tilt, 0, 0) @ rot(0, 0, -roll)
        R.put(p, 'wheel', tuple(path), M)
        lo = R.low(p, LOW, ['wheel'])
        if lo < -4: R.put(p, 'wheel', tuple(path + V(0, -lo - 4, 0)), M)
    else:
        p['wheel'] = (0, 0, k((0, 0), (20, 60), (40, -40), (60, 80), (90, 20)))
    w = 1 + .12*flat
    p['shadow.scale'] = (w, 1, w)
    for lab, joints, joint, sign, lim in (('beard', ['beard'], 'beard', 1, 90), ('beard2', ['beard2'], 'beard2', 1, 90), ('head', ['head', 'jaw', 'beard', 'beard2'], 'neck', 1, 60)):
        n = 0
        while R.low(p, LOW, joints) < -6 and n < lim:
            p[joint] = (p[joint][0] + 3*sign, p[joint][1], p[joint][2]); n += 3
    R.hang(p, CH, tuple(END + V(30, 14, 10)*flat), start='yoke')
    return hung(p, 0)



HD = [4]*6 + [3]*4 + [3]*4 + [3]*4 + [3]*6 + [3]*6 + [4]*6 + [4]*6
while sum(HD) > 180: HD[HD.index(4)] = 3
while sum(HD) < 180: HD.append(min(4, 180 - sum(HD)))
times = [sum(HD[:i]) for i in range(len(HD))]
R.clip('death', sum(HD), {t: clav(death(t)) for t in times}, hold=HD, ease='hold', loop_frames=1)
print('reach', {k: round(float(v), 2) for k, v in REACH.items()})
for c in R.clips.values():                      # the cable is not a ghost over his head while it is not wanted: a point inside the hub of the wheel (three of three judges on sand named a speck there)
    for q in c['keys'].values():
        if q.get('rope.fade', 0) > -.5: hub = R.world(q, 'cage', tuple(R.J['rope']['pivot'][k] - (96*K if k == 1 else 0) for k in range(3))); R.put(q, 'rope', tuple(hub), (0, 0, 0)); q['rope.scale'] = (.02, .02, .02)
        else: q['rope.scale'] = (1, 1, 1)
R.write('clips')
