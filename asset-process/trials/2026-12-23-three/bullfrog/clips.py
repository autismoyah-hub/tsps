"""Sits like a bull: breath in the throat, a fore foot scrapes; walks heavy; drops its horns and jumps at you with them; thrown up when hit; goes over onto its back, legs up."""
import sys, math, os; sys.path.insert(0, '.')
from osrskit.rig import gait, carriage, strike, fall, more, key
import rig as RIG
from build import s
R = RIG.rig(); LEGS = RIG.LEGS; B = RIG.BACK; S, T = math.sin, math.tau; I = 200; BET = ['loin']
def puff(k): return {'sac.scale': (1 + .55*k, 1 + .75*k, 1 + .7*k), 'sac.move': (0, 3*k, -5*k)}
def idle(t):
    b = S(T*t/100); f = key(t,(0,0),(20,0),(50,1),(60,.92),(70,1),(84,0),(I,0)); sc = key(t,(0,0),(104,0),(112,1),(176,1),(190,0),(I,0)); w = sc*(.5-.5*math.cos(T*(t-112)/32)) if 112 <= t <= 176 else 0
    p = {'pelvis.move': (-4*sc, -1.5 + .8*b, 0), 'chest': (1.2*b + 3*f, 0, 3*sc), 'neck': (2*f - 7*sc, 0, -2*sc), 'head': (3*f - 8*sc, 5*sc, 0), 'jaw': (0, 0, 0), **puff(f*.9 + .06*b)}
    p['ring'] = (6*S(T*t/50), 0, 0)
    for (leg, at, _, bend) in LEGS:
        to = at
        if leg[0] == 'FL0' and sc > 0: to = (at[0], at[1] + 12*sc*max(0, math.cos(T*(t-112)/32 + math.pi)), at[2] - 16*sc + 30*w)
        R.plant(p, leg, at, to, bend)
    return p
c0 = carriage(LEGS, B, 'heavy', between=BET, neck=['neck'], head='head', low=.04)
def base(u): w = S(T*2*(u-.2)); v = S(T*(u-.1)); return more(c0(u), neck=(4*w, 3*v, 0), head=(5*S(T*2*(u-.3)), 4*v, 3*v), ring=(16*S(T*2*(u-.4)),0,0))
W = 40; g = gait(R, LEGS, W, 4.2, .62, 15, base, tip=16)
a = strike(R, LEGS, B, os.environ.get('KIND', 'hop'), k=float(os.environ.get('KK', 1)), flex=float(os.environ.get('FLEX', 1.8)), length=int(os.environ.get('LEN', 60)), turn=float(os.environ.get('TURN', .4)), between=BET, stand=idle(0), neck=['neck'], head='head')
def attack(t):          # the toad's own leap, but horns first: the head goes down before he is off the ground and stays down till they are in you; then he tosses it
    d = key(t,(0,0),(a.gather,-6),(a.top-4,-26),(a.hit-2,-34),(a.hit+3,-4),(a.hit+9,14),(a.hit+16,2),(a.length,0)); c = key(t,(0,0),(a.top-4,-8),(a.hit,-20),(a.hit+8,0),(a.length,0))
    return more(a(t), head=(d,0,0), neck=(d*.5,0,0), chest=(c,0,0), ring=(key(t,(0,0),(a.top,-40),(a.hit+3,50),(a.length,0)),0,0), **{k: v for k, v in puff(key(t,(0,0),(a.gather,.7),(a.top-3,.8),(a.top+3,.1),(a.length,0))).items()})
print('attack', a.gather, a.top, a.hit, a.length, 'reach', a.reach, 'slid', a.slid); M = 40
def defend(t):
    k = lambda *q: key(t,(0,0),*q,(M,0)); p = {'pelvis.move': (k((6,5),(18,2)), k((6,-10),(16,-4)), k((6,16),(18,9))), 'pelvis': (k((6,5)),k((6,6)),k((6,-3))), 'loin': (k((6,6),(16,-3)),k((6,-6)),0), 'chest': (k((5,10),(15,-5)),k((6,-8)),k((6,4))), 'neck': (k((5,14),(15,-8)),k((6,8)),k((6,6))), 'head': (k((5,14),(12,-10),(22,4)),k((7,12)),k((7,8))), 'jaw': (k((5,-16),(18,0)),0,0), 'ring': (k((5,50),(14,-30),(24,14)),0,0), **puff(k((6,.5),(16,.1)))}
    for leg, at, _, bend in LEGS: R.plant(p, leg, at, at, bend)
    return p
D = fall(R, s, LEGS, [], B, 'back', side=1, length=140, stand=idle(0), between=BET, neck=['neck'], head='head')
def floor(p):                                               # shins and feet stay on the ground, not in it
    for a in ('HL','HR','FL','FR'):
        M, at = R.frame(p, a+'2')[0], R.world(p, a+'2'); lo = R.low(p, s, [a+'1'])
        if lo < -2: w = R.world(p, a+'1'); R.put(p, a+'1', (w[0], w[1]-lo, w[2]), R.frame(p, a+'1')[0])
        R.put(p, a+'2', at, M); lo = R.low(p, s, [a+'2'])
        if lo < -2: R.put(p, a+'2', (at[0], at[1]-lo, at[2]), M)
    return p
R.sampled('idle', idle, I, 5); R.sampled('walk', lambda t: floor(g(t)), W, 2); R.clip('attack', a.length, {t: floor(attack(t)) for t in a.times}, hold=a.hold, ease='hold', priority=6); R.clip('defend', M, {t: defend(t) for t in range(0,M+1,2)}, hold=[2]*20, ease='hold', priority=5)
R.clip('death', D.length, {t: more(D(t), {'body.fade': key(t,(D.rest+12,0),(D.length-4,1))}) for t in D.times}, hold=D.hold, ease='hold', priority=10, loop_frames=1); R.write('clips')
