"""The beard breathes, shuffles, slaps with one of its ends; and once in a while it winds itself up round him and flies out as a wheel."""
import sys, math, os; sys.path.insert(0, '.')
import numpy as np
from osrskit.rig import euler, gait, carriage, blow, fall, more, key
import rig as RIG
from build import s
R = RIG.rig(); LEGS, ARMS, B = RIG.LEGS, RIG.ARMS, RIG.BACK; S, C, T = math.sin, math.cos, math.tau; BET = ['waist']
def feet(p, l=(0,0,0,0), r=(0,0,0,0)):
    for (leg, at, _, bend), (x, u, z, tip), q in zip(LEGS, (l, r), (1, -1)): R.plant(p, leg, at, (at[0]+q*x, at[1]+u, at[2]+z), bend, tip=tip)
    return p
def girth(p, **k):                                          # each level of the beard fuller or thinner
    for n, f in k.items(): p[n+'.scale'] = (f, 1 + (1-f)*.15, f)
    return p
def ends(p, l=0., r=0., out=0.):                            # the two moustache ends: 0 hang, 1 straight out to the sides
    for N, q, v in (('L',1,l),('R',-1,r)): p['arm'+N] = (0, 0, -q*36*v); p['fore'+N] = (0, 0, -q*44*v); p['hand'+N] = (0, 0, -q*10*v); p['fore'+N+'.move'] = (q*out*.45, 0, 0); p['hand'+N+'.move'] = (0, -out*.55, 0)
    return p
I = 200
def idle(t):
    b = S(T*t/100); x = S(T*t/I); p = {'pelvis.move': (3*x, -2+.8*b, 0), 'waist': (.8*b, 1.5*x, -1*x), 'chest': (1.4*b, 1.5*x, -1.2*x), 'head': (-1.6*S(T*t/100-.7), key(t,(0,0),(20,0),(32,13),(70,11),(84,0),(I,0)), 0)}
    girth(p, b1=1+.012*b, b2=1+.03*b, b3=1+.035*S(T*t/100-.4), b4=1+.025*S(T*t/100-.8)); p['b5'] = (0, 0, 1.6*S(T*t/I-.6)); ends(p, .05*b, .05*b); more(p, armL=(2*S(T*t/100-.6),0,0), armR=(2*S(T*t/100-1),0,0), handL=(3*S(T*t/100-1.2),0,0), handR=(3*S(T*t/100-1.6),0,0))
    k = key(t,(0,0),(98,0),(116,1),(166,1),(186,0),(I,0))   # one end comes up and rubs the nose
    if k > 0:
        d = S(T*(t-116)/17) if 116 <= t <= 167 else 0; q = dict(p); a = R.world(p, 'handR'); to = (-80+7*d, 156+5*d, -156); R.reach(p, ARMS[1], tuple(m+(n-m)*k for m, n in zip(a, to)), pole=(-1,-.2,-.5)); R.aim(p, 'handR', (0,-1,-.1), (.72*k, -1+1.62*k, -.1+.5*k-.35*S(math.pi*k)))
        more(p, nose=(0, 7*d*k, 5*d*k), head=(4*k, -7*k, 0), browL=(0,0,-9*k), browR=(0,0,-5*k-4*d*k)); 
    more(p, browL=(0,0,-6*key(t,(0,0),(26,0),(34,1),(60,1),(70,0),(I,0))), browR=(0,0,6*key(t,(0,0),(26,0),(34,1),(60,1),(70,0),(I,0)))); return feet(p)
W = 40; c0 = carriage(LEGS, B, 'biped', between=BET, neck=[], head='head', low=.05)
def base(u):
    p = c0(u); w = S(T*(u-.05)); more(p, {'pelvis.move': (0,0,-6)}, waist=(-3,0,0), chest=(-3,0,0), b5=(4*S(2*T*(u-.35)),-5*S(T*(u-.2)),4*S(T*(u-.25))), b4=(0,-3*S(T*(u-.15)),2*S(T*(u-.2)))); more(p, armL=(13*S(T*(u-.3)),0,4*S(2*T*u)), armR=(-13*S(T*(u-.3)),0,-4*S(2*T*u)), foreL=(8*S(T*(u-.4)),0,0), foreR=(-8*S(T*(u-.4)),0,0), handL=(12*S(T*(u-.5)),0,0), handR=(-12*S(T*(u-.5)),0,0), nose=(0,0,3*S(T*(u-.3)))); return girth(p, b3=1+.03*S(2*T*u), b4=1+.04*S(2*T*(u-.15)))
g = gait(R, LEGS, W, 4.0, .62, 24, base, tip=24)
a = blow(R, s, LEGS, ARMS, B, os.environ.get('KIND','swing'), side=-1, length=int(os.environ.get('LEN',64)), between=BET, head='head', stand=idle(0), k=float(os.environ.get('KK',.55)), step=float(os.environ.get('ST',.6)), flex=float(os.environ.get('FLEX',1.5)))
def hem(p, k=1.):                                           # the hem hangs from the world, not from the hips: when he leans it stays level over the floor
    for n, w in (('b4',.55*k),('b5',.92*k)):
        M, at = R.frame(p, n)[0], R.world(p, n); pi, ya, ro = euler(M); lo = {'b4': 66, 'b5': 33}[n]; keep = {q: p.get(n+q) for q in ('.scale',)}; R.put(p, n, (at[0], at[1]+(max(at[1], lo)-at[1])*w, at[2]), (pi*(1-w), ya, ro*(1-w)))
    return p
def floor(p, body=False):                                   # nothing of him goes into the ground: long boots tip their toes in, brushes and hem hang on it
    if body: lo = min(0, R.low(p, s, ['b1','b2','b3','b4','b5','chest','head'])+3); m = p.get('pelvis.move', (0,0,0)); p['pelvis.move'] = (m[0], m[1]-lo, m[2])
    for j in ('footL','footR','handL','handR','b5'):
        lo = R.low(p, s, [j])
        if lo < -2: at = R.world(p, j); R.put(p, j, (at[0], at[1]-lo, at[2]), R.frame(p, j)[0])
    return p
def fling(p, N, E, P, way):                                 # an end of the beard as a thing thrown: middle at E, clasp at P, the brush flies `way`; it is hair, it may be longer than it hangs
    J = R.J; S_ = R.world(p, 'arm'+N); piv = lambda j: np.array(J[j+N]['pivot'], float); E, P = np.array(E, float), np.array(P, float)
    for _ in (0,):
        d0, d1 = np.linalg.norm(piv('fore')-piv('arm')), np.linalg.norm(piv('hand')-piv('fore')); full = (d0+d1)*1.2; v = P-S_; l = np.linalg.norm(v); P = S_ + v*min(1, full/max(l,1e-6)); w = E-S_; l = np.linalg.norm(w); E = S_ + w*min(1, d0*1.35/max(l,1e-6)); w = P-E; l = np.linalg.norm(w); P = E + w*min(1, d1*1.15/max(l,1e-6))
    R.aim(p, 'arm'+N, piv('fore')-piv('arm'), E-S_); R.put(p, 'fore'+N, E); R.aim(p, 'fore'+N, piv('hand')-piv('fore'), P-E); R.put(p, 'hand'+N, P); R.aim(p, 'hand'+N, (0,-1,-.1), way); return p
FL = [(0,(-55,169,-97),(-73,63,-100),(0,-1,-.1)),(10,(-84,192,-60),(-142,142,-12),(-.6,-.6,.6)),(21,(-104,212,-26),(-182,216,22),(-.9,.2,.3)),(29,(-104,224,-34),(-186,252,-6),(-.7,.7,.2)),(33,(-92,190,-138),(-150,158,-206),(-.85,.1,.3)),(36,(-46,164,-168),(-34,116,-262),(-.6,-.05,-.8)),(39,(12,146,-164),(84,96,-222),(.3,0,-1)),(44,(26,146,-144),(110,84,-172),(.9,-.15,-.3)),(54,(-44,158,-128),(-40,74,-134),(.25,-.95,-.2)),(64,(-55,169,-97),(-73,63,-100),(0,-1,-.1))]          # hardly longer than it hangs: at twice the length it was seen
def attack(t):
    p = a(t); w = key(t,(0,0),(a.gather,.5),(a.top,1),(a.hit,1),(a.hit+8,.6),(a.length,0)); q = key(t,(0,0),(a.top,0),(a.hit,1),(a.hit+7,.8),(a.length-8,0),(a.length,0)); lag = key(t,(0,0),(a.top,-14),(a.hit,18),(a.hit+8,-9),(a.hit+18,3),(a.length,0))
    girth(p, b2=1-.06*w, b3=1-.05*w+.1*q, b4=1+.1*q); more(p, b5=(0,-lag,0), b4=(0,-lag*.5,0), nose=(0,lag*.4,0), browL=(0,0,12*q), browR=(0,0,-12*q)); return fling(hem(p), 'R', *(key(t, *[(k[0], k[n]) for k in FL]) for n in (1,2,3)))
a.gather, a.top = a.gather or round(a.hit*.4), a.top or a.hit-8
print('attack', a.gather, a.top, a.hit, a.length, a.reach, a.slid); M = 40
def defend(t):
    k = lambda *q: key(t,(0,0),*q,(M,0)); p = {'pelvis.move': (k((6,6),(18,2)), -2+k((6,-12),(16,-5)), k((6,20),(18,12))), 'waist': (k((6,8),(16,-3)),k((6,-7)),0), 'chest': (k((5,12),(15,-6)),k((6,-10)),k((6,5))), 'head': (k((5,18),(13,-12),(23,4)),k((7,-10)),0)}
    girth(p, b2=1-.14*k((5,1),(14,-.6)), b3=1-.10*k((7,1),(16,-.8)), b4=1+.10*k((7,1),(17,-.3)), b5=1+.08*k((9,1),(19,-.4))); ends(p, k((7,.45),(18,-.05)), k((8,.4),(19,-.05))); return feet(more(hem(p), b5=(k((8,-10),(18,5)),0,0), nose=(k((6,14),(13,-10)),0,0), browL=(0,0,-k((5,16))), browR=(0,0,k((5,16)))), r=(6*k((5,0),(14,1),(26,1)), 0, 0, 0))
D = fall(R, s, LEGS, ARMS, B, os.environ.get('DK','back'), length=150, between=BET, head='head', stand=idle(0))
def death(t):
    e = key(t,(0,0),(D.knees if hasattr(D,'knees') else 20,0),(D.down,1),(D.length,1)); p = D(t); girth(p, b3=1+.06*e, b4=1+.1*e, b5=1+.14*e); return more(p, {'body.fade': key(t,(D.rest+12,0),(D.length-4,1))}, nose=(key(t,(0,0),(D.down,-16),(D.down+5,12),(D.down+10,0),(D.length,0)),0,0))
# ---- the idea's one move
WI, WH, SE = 150, 90, 60; TURN = -230.
def coil(p, base, tw, tight, flare):
    """base: how far the boots have turned; tw: how far the head is ahead of the hem; tight 0..1: wound; flare 0..1: flung out."""
    more(p, pelvis=(0,base,0), b5=(0,0,0), b4=(0,.16*tw,0), waist=(0,.42*tw,0), b3=(0,0,0), chest=(0,.34*tw,0), b2=(0,-.08*tw,0), b1=(0,.08*tw,0), head=(0,.24*tw,0))
    g = lambda a, b: 1 - a*tight + b*flare; girth(p, b1=g(.14,.02), b2=g(.36,.06), b3=g(.46,.16), b4=g(.44,.34), b5=g(.34,.5)); p['b5.move'] = (0, 16*flare, 0); p['b4.move'] = (0, 6*flare, 0); return p
def wrapped(p, k):                                          # the ends laid round him
    for N, q in (('L',1),('R',-1)): more(p, **{'arm'+N: (0, q*34*k*(1 if q > 0 else -.6), q*22*k), 'fore'+N: (10*k, q*20*k, q*14*k), 'hand'+N: (0,0,q*8*k)}); p['arm'+N+'.move'] = (-q*10*k, 0, 14*k)
    return p
def wind(t):
    up = key(t,(0,0),(20,1),(34,1),(64,0),(WI,0)); w = key(t,(0,0),(24,.05),(74,.86),(100,.96),(WI,1)); sh = (S(t*1.05)*.5+S(t*.63)*.5)*key(t,(0,0),(80,0),(110,.6),(WI,1)); p = {'pelvis.move': (0, -2+key(t,(0,0),(20,5),(74,-10),(WI,-16)), 0), 'chest': (key(t,(0,0),(20,5),(74,-4),(WI,-6)),0,0), 'head': (key(t,(0,0),(20,8),(74,-4),(WI,-8)),0,0)}
    ends(p, up*.95+.05*0, up*.95); coil(p, 0, TURN*w + 26*key(t,(0,0),(18,1),(34,0),(WI,0)) + 5*sh, w, 0); wrapped(p, w*(1-up)); return feet(more(p, waist=(0,0,1.6*sh), nose=(0,6*sh,0), browL=(0,0,14*w), browR=(0,0,-14*w)))
def whirl(t):
    x = min(1, t/78); spin = 1080*(1-(1-x)**1.7); tw = key(t,(0,TURN),(9,60),(24,34),(60,14),(78,-22),(WH,0)); o = key(t,(0,0),(7,1),(50,.95),(76,.25),(WH,0)); w = key(t,(0,1),(6,0),(WH,0)); y = 3*S(T*t/22)
    p = {'pelvis.move': (10*o*S(T*t/26), -2+key(t,(0,-14),(6,14),(50,10),(76,-4),(WH,0)), 10*o*C(T*t/26)-10*o*0), 'waist': (3*o*S(T*t/26),0,3*o*C(T*t/26))}; ends(p, 1.02*o+.03*S(t*.5)*o, .98*o-.03*S(t*.5)*o, out=104*o); coil(p, spin, tw, w, o); wrapped(p, w); p['b5'] = (0, -.22*tw*(1-w), 0)
    for N, q in (('L',1),('R',-1)): more(p, **{'arm'+N: (0,-10*o,0), 'fore'+N: (0,-9*o,0), 'hand'+N: (0,-12*o,0)}); p[f'hip{N}'] = (0,0,-q*9*o); p[f'knee{N}'] = (0,0,-q*7*o)
    return p
def settle(t):                                              # the head still goes round
    d = 1-t/SE; e = key(t,(0,0),(6,1),(34,.6),(SE,0)); p = {'pelvis.move': (15*e*S(T*t/26), -2, 0), 'waist': (4*e*C(T*t/26),0,-6*e*S(T*t/26)), 'chest': (0,0,-5*e*S(T*t/26-.6)), 'head': (6*e*C(T*t/26-1),10*e*S(T*t/26-1),-6*e*S(T*t/26-1.2))}
    ends(p, .06*e*S(T*t/26), .06*e*S(T*t/26)); girth(p, b4=1-.05*e*C(T*t/20), b5=1-.05*e*C(T*t/20-.5)); return feet(more(p, armL=(10*e*S(T*t/26-1),0,0), armR=(-10*e*S(T*t/26-1),0,0), nose=(0,0,9*e*S(T*t/26-1.4))))
R.sampled('idle', lambda t: floor(idle(t)), I, 5); R.sampled('walk', lambda t: floor(g(t)), W, 2); R.clip('attack', a.length, {t: floor(attack(t)) for t in a.times}, hold=a.hold, ease='hold', priority=6); R.clip('defend', M, {t: floor(defend(t)) for t in range(0,M+1,2)}, hold=[2]*20, ease='hold', priority=5)
R.clip('death', D.length, {t: floor(death(t), True) for t in D.times}, hold=D.hold, ease='hold', priority=10, loop_frames=1)
def clip(n, f, L, hold, **k): t = [0]; [t.append(t[-1]+x) for x in hold]; assert t[-1] == L, (n, t[-1]); R.clip(n, L, {x: floor(f(x)) for x in t}, hold=hold, ease='hold', **k)
clip('wind', wind, WI, [4]*20+[3]*20+[5,5], priority=8); clip('whirl', whirl, WH, [2]*39+[3]*4, priority=8); clip('settle', settle, SE, [3]*20, priority=7); R.write('clips')
