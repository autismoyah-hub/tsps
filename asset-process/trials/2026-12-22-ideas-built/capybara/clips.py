"""A heavy calm beast: breathes, looks, an ear goes; trots low; roots and tosses its head at you (the whole of a real attack carried over); throws its head up when hit; goes down on its flank."""
import sys, math, os; sys.path.insert(0, '.')
from osrskit.rig import gait, carriage, strike, fall, more, key
import rig as RIG
from build import s
R = RIG.rig(); LEGS = RIG.LEGS; B = RIG.BACK; S, T = math.sin, math.tau; I = 180
def idle(t):
    b = S(T*t/90); p = {'pelvis.move': (0, -2 + .8*b, 0), 'loin': (.6*b, 0, 0), 'chest': (.8*b, 0, 0)}; y = key(t,(0,0),(50,0),(58,16),(92,14),(102,0),(I,0)); d = key(t,(0,0),(112,0),(124,1),(158,1),(170,0),(I,0))
    p['neck'] = (2*S(T*t/90-.6) - 9*d, y*.5, 0); p['head'] = (1.5*S(T*t/90-1) - 8*d + 2*d*S(t*1.1), y*.6, 0)
    for q, N in ((1,'L'),(-1,'R')): p['ear'+N] = (0, 0, q*key((t+37*(q < 0)) % I,(0,0),(30,0),(33,-22),(37,6),(41,0),(I,0)))
    for leg, at, _, bend in LEGS: R.plant(p, leg, at, at, bend)
    return p
base = carriage(LEGS, B, 'heavy', between=['loin'], neck=['neck'], head='head', low=.06)
W = 34; g = gait(R, LEGS, W, 4.0, .6, 13, base, tip=16)
K = os.environ.get('KIND', 'gore'); a = strike(R, LEGS, B, K, k=float(os.environ.get('KK', .9)), flex=float(os.environ.get('FLEX', 2.3)), length=int(os.environ.get('LEN', 60)), between=['loin'], stand=idle(0), neck=['neck'], head='head')
def attack(t): e = key(t,(0,0),(a.gather,-30),(a.hit,24),(a.length,0)); return more(a(t), earL=(0,0,e), earR=(0,0,-e))
print('attack', K, a.gather, a.top, a.hit, a.length); M = 40
def defend(t):
    k = lambda *q: key(t,(0,0),*q,(M,0)); p = {'pelvis.move': (k((6,5),(18,2)), -2 + k((6,-8),(16,-4)), k((6,14),(18,9))), 'pelvis': (k((6,4)),k((6,6)),k((6,-3))), 'loin': (k((6,6),(16,-3)),k((6,-6)),0), 'chest': (k((5,12),(15,-5)),k((6,-8)),k((6,4))), 'neck': (k((5,24),(15,-8)),k((6,12)),k((6,8))), 'head': (k((5,16),(12,-10),(22,4)),k((7,14)),k((7,8)))}
    for leg, at, _, bend in LEGS: R.plant(p, leg, at, at, bend)
    return more(p, earL=(0,0,k((5,-34))), earR=(0,0,k((5,34))))
D = fall(R, s, LEGS, [], B, 'side', side=1, length=140, stand=idle(0), between=['loin'], neck=['neck'], head='head')
R.sampled('idle', idle, I, 5); R.sampled('walk', g, W, 2); R.clip('attack', a.length, {t: attack(t) for t in a.times}, hold=a.hold, ease='hold', priority=6); R.clip('defend', M, {t: defend(t) for t in range(0,M+1,2)}, hold=[2]*20, ease='hold', priority=5)
R.clip('death', D.length, {t: more(D(t), {'body.fade': key(t,(D.rest+12,0),(D.length-4,1))}) for t in D.times}, hold=D.hold, ease='hold', priority=10, loop_frames=1); R.write('clips')
