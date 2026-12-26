"""Idle, walk, attack, defend and death of the woodlouse. A chain of plates: what one does the next does a little later."""
import math, sys
sys.path.insert(0, '.')
from osrskit.rig import more, key
import rig as RIG
from build import s
R = RIG.rig(); S, T = math.sin, math.tau
FRONT, HIND = ['s2','s1','head'], ['s4','s5','t1','t2']; ROOT = 's3'
def bend(p, front=0, hind=0, twist=0, side=0, late=()):
    """front +: the fore plates rise; hind +: the hind plates rise; shares grow toward the ends"""
    for j, w in zip(FRONT, (.3,.36,.34)): p[j] = (front*w, twist*w, side*w)
    for j, w in zip(HIND, (.28,.3,.24,.18)): p[j] = (-hind*w, -twist*w, -side*w*.5)
    return p
def legs(p, f):
    for i, n in enumerate(RIG.SEG):
        for N, q in (('L',1),('R',-1)): yaw, lift = f(i, q); p[f'l{i}{N}'] = (0, yaw*q, -lift*q)          # yaw +: the foot goes forward; lift +: up
    return p
def feelers(p, t, w, k=1.):
    for N, q in (('L',1),('R',-1)): e = S(T*t/w + (0 if q > 0 else 2.1)); p['an'+N] = (7*k*e, 9*k*S(T*t/w*2 + q), 0); p['am'+N] = (-10*k*S(T*t/w + q - .8), 8*k*e*q, 0)
    return p
def idle(t):
    b = S(T*t/90); p = bend({}, 1.6*b, 1.2*S(T*t/90 - .7), 1.2*S(T*t/180*2)); p[ROOT + '.move'] = (0, .9*b, 0); legs(p, lambda i, q: (0, 0)); p['l1L'] = (0, 9*max(0, S(T*(t-20)/40)) if 20 < t < 40 else 0, -9*max(0, S(T*(t-20)/40)) if 20 < t < 40 else 0); return feelers(p, t, 90, 1.2)
CYC = 18
def walk(t):
    u = t/CYC; p = bend({}, 1.5*S(T*u), 1.5*S(T*u-1.2), 3.*S(T*u)); p[ROOT + '.move'] = (0, .8*S(2*T*u), 0); p[ROOT] = (0, 0, 1.6*S(T*u))
    def f(i, q):
        v = (u + i*.21 + (0 if q > 0 else .5)) % 1; d = .58                 # down: from the front to the back, evenly; then up and forward
        return ((24 - 48*v/d), 0) if v < d else (-24 + 48*(v-d)/(1-d), 26*S(math.pi*(v-d)/(1-d)))
    legs(p, f); return feelers(p, t, CYC*1.0, .8)
def grounded(p, deep=-4.):
    """23 December: nothing of him goes under the floor (there the client does not draw it): the whole of him is lifted by what is missing"""
    y = R.low(p, s)
    if y < deep: x, u, b = p.get(ROOT + '.move', (0, 0, 0)); p[ROOT + '.move'] = (x, u + deep - y, b)
    return p
def attack(t):
    # sinks and draws back, the fore plates curl up one after the other, a lurch forward and down on you, a rebound, back
    g, top, hit, n = 9, 21, 26, 54
    fr = key(t, (0,0),(g,-34),(top-4,60),(top,74),(hit,-34),(hit+4,-12),(hit+10,-30),(hit+18,-6),(n,0)); hi = key(t, (0,0),(g,-30),(top,-18),(hit,34),(hit+6,20),(hit+12,30),(hit+20,4),(n,0)); tw = key(t, (0,0),(g,18),(top-3,-26),(top,-30),(hit,16),(hit+10,9),(n,0))
    p = bend({}, 1.45*fr, 1.5*hi, 1.3*tw, 1.5*key(t, (0,0),(g,-14),(top,20),(hit,-12),(hit+10,-6),(n,0)))
    p[ROOT] = (key(t, (0,0),(g,-5),(top,20),(hit,-7),(hit+6,2),(n,0)), key(t, (0,0),(g,-5),(top,7),(hit,-3),(n,0)), key(t, (0,0),(top,-6),(hit,4),(n,0)))
    p[ROOT + '.move'] = (0, key(t, (0,0),(g,8),(top,17),(hit,2),(hit+5,8),(hit+11,3),(hit+18,6),(n,0)), key(t, (0,0),(g,28),(top,8),(hit,-50),(hit+11,-44),(n-8,-8),(n,0)))
    fwd = p[ROOT + '.move'][2]
    def f(i, q):
        w = max(0, 1 - i/2.2)                                                # the foremost feet paw the air, the others brace and step
        air = key(t, (0,0),(g,0),(top-6,1),(top+2,1),(hit,0),(n,0))*w; st = max(-32, min(32, -fwd*-1.0))*(1-air)
        step = key(t, (0,0),(hit+9+i*2,0),(hit+13+i*2,1),(hit+18+i*2,0),(n,0)) if t > hit else 0
        return (key(t,(0,0),(g,0),(hit,-26),(hit+10+i*2,-24),(hit+18+i*2,0),(n,0)) if i > 1 else key(t,(0,0),(top,24+10*S(t*1.1+q)),(hit,16),(n,0))), 40*air + 22*step + 14*air*S(t*1.3 + q*1.2) - (0,30,22,8,0)[i]*key(t,(0,0),(g,.2),(top-5,.8),(top,1),(hit,0),(n,0))          # what still can reach the ground reaches for it
    legs(p, f); p = feelers(p, t, 24, .7); e = key(t, (0,0),(g,20),(top,-16),(hit,30),(n,0))
    for N in 'LR': p['an'+N] = tuple(a+b for a, b in zip(p['an'+N], (e,0,0)))
    return grounded(p)
def defend(t):
    n = 44; c = key(t, (0,0),(7,1),(17,.86),(n,0)); sh = 3*S(t*1.7)*key(t,(0,0),(8,1),(20,0),(n,0))
    p = bend({}, -34*c, -30*c, sh, 5*sh); p[ROOT] = (4*c, 0, 7*c); p[ROOT + '.move'] = (0, -6*c + 4*key(t,(0,0),(4,1),(9,0),(n,0)), 12*c)
    legs(p, lambda i, q: (-14*c*(i-2)/2, 0)); p = feelers(p, t, 22, .5)
    for N in 'LR': p['an'+N] = tuple(a+b for a, b in zip(p['an'+N], (38*c,0,0)))
    return grounded(p)
def death(t):
    # rears, goes over sideways onto its back, rocks on it, the legs close one pair after another, half curled
    n = 130; r = key(t, (0,0),(9,-12),(20,24),(33,150),(39,186),(47,170),(56,183),(66,177),(n,178)); p = bend({}, key(t,(0,0),(9,-10),(20,44),(36,-12),(48,-20),(100,-34),(n,-34)), key(t,(0,0),(20,12),(36,-10),(100,-30),(n,-30)), key(t,(0,0),(20,14),(38,-6),(60,0),(n,0)))
    p[ROOT] = (key(t,(0,0),(20,14),(38,-6),(56,0),(n,0)), key(t,(0,0),(38,14),(n,16)), r); p[ROOT + '.move'] = (key(t,(0,0),(20,4),(38,30),(n,30)), 0, 0)
    def f(i, q):
        c = key(t, (0,0),(44+i*7,0),(66+i*7,1),(n,1)); k = key(t,(0,0),(14,1),(50+i*5,1),(80+i*5,0),(n,0)); return 16*k*S(t*.9 + i*1.3 + q) + 10*c*(1 if i < 2 else -1), 24*k*S(t*.8 + i*2 + q*1.5)*.6 - 46*c
    legs(p, f); p = feelers(p, t, 34, key(t,(0,1),(70,1),(100,0),(n,0)))
    for N in 'LR': p['an'+N] = tuple(a+b for a, b in zip(p['an'+N], (key(t,(0,0),(60,0),(100,40),(n,40)),0,0)))
    y = R.low(p, s); x, u, b = p[ROOT + '.move']; p[ROOT + '.move'] = (x, u - y + 3*key(t,(0,0),(20,0),(27,1),(34,0),(n,0)), b); p['body.fade'] = key(t,(0,0),(n-24,0),(n-4,1)); return p
R.sampled('idle', idle, 180, 5); R.sampled('walk', walk, CYC, 2)
R.clip('attack', 54, {t: attack(t) for t in range(0, 55)}, hold=[3]*18, ease='hold', priority=6)
R.clip('defend', 44, {t: defend(t) for t in range(0, 45)}, hold=[3,4,4,4,5,6,6,6,6], ease='hold', priority=5)
H = [5,4,4,4,3,4,3,3,3,3,3,4,4,5,5,6,7,8,9,9,10,8,6,6,4]; print(sum(H)); R.clip('death', sum(H), {t: death(t) for t in range(0, 131)}, hold=H, ease='hold', priority=10, loop_frames=1)
R.write('clips')
