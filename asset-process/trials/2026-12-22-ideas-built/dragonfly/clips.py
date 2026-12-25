"""Flight: the fore and hind wings beat against each other, four keys a beat; the body hangs and darts, the long tail follows late."""
import math, sys
sys.path.insert(0, '.')
from osrskit.rig import more, key
import rig as RIG
from build import s
R = RIG.rig(); S, T = math.sin, math.tau; B = 8
def wings(p, t, k=1., up=6, sweep=0, B=B):
    a, b = S(T*t/B), S(T*t/B + 2.2)
    for q, N in ((1,'L'),(-1,'R')): p['wf'+N] = (9*k*math.cos(T*t/B), -sweep*q, -q*(up + 27*k*a)); p['wh'+N] = (9*k*math.cos(T*t/B+2.2), -sweep*q*.7, -q*(up + 25*k*b))
    return p
def tail(p, bend, side=0):
    for i, j in enumerate(('ab1','ab2','ab3','ab4')): p[j] = (bend*(.2+.1*i), side*(.2+.1*i), 0)
    return p
def legs(p, k):          # k: 0 drawn up, 1 thrown forward
    for i in range(3):
        for q, N in ((1,'L'),(-1,'R')): p[f'l{i}{N}'] = (k*(46 - 10*i), 0, -q*8*k)
    return p
D = 144
def place(t):            # hangs, darts to one side, hangs, back
    x = key(t, (0,0),(38,1),(44,15),(52,13),(92,14),(98,-9),(106,-7),(136,-1),(D,0)); u = 3*S(T*t/72) + key(t,(0,0),(40,0),(46,5),(70,0),(D,0)); b = key(t,(0,0),(40,0),(46,-8),(60,-5),(94,-3),(100,7),(120,3),(D,0)); return x, u, b
def idle(t):
    p = {'body.move': place(t)}; v = place(min(D,t+3))[0] - place(max(0,t-3))[0]; w = place(max(0,t-6))[0] - place(max(0,t-12))[0]
    p['body'] = (2*S(T*t/72+1), v*.5, v*1.3); tail(p, 6 + 4*S(T*t/72-.8), w*1.4); p['head'] = (0, key(t,(0,0),(20,0),(26,22),(36,20),(42,0),(74,0),(80,-24),(90,-20),(96,0),(D,0)), 0); return legs(wings(p, t), .06*S(T*t/36))
W = 48
def walk(t):
    u = T*t/W; p = {'body.move': (2*S(u), 5*S(2*u), 0), 'body': (-11 + 2*S(2*u+.6), 0, 3*S(u))}; tail(p, 9 + 5*S(2*u-1), 5*S(u-1)); p['head'] = (7, 0, 0); return legs(wings(p, t, 1.12, 8, 6), -.12)
N = 56
def attack(t):
    g, top, hit = 11, 21, 27            # sinks back and up, tail curling under; one dart; hangs on you biting; let go in a turn
    p = {'body.move': (key(t,(0,0),(g,8),(top,12),(hit,-4),(hit+8,-7),(44,6),(N,0)), key(t,(0,0),(g,10),(top,27),(hit,-20),(hit+5,-13),(hit+10,-17),(46,9),(N,0)), key(t,(0,0),(g,24),(top,34),(hit,-86),(hit+4,-80),(hit+10,-84),(46,-20),(N,0)))}
    p['body'] = (key(t,(0,0),(g,13),(top,27),(hit-2,-22),(hit,-10),(hit+6,24),(hit+11,18),(47,-6),(N,0)), key(t,(0,0),(g,-7),(top,-10),(hit,6),(38,9),(N,0)), key(t,(0,0),(g,9),(top,14),(hit,-9),(38,-12),(46,6),(N,0)))
    tail(p, key(t,(0,6),(g,24),(top+2,44),(hit+2,-26),(hit+7,60),(hit+12,46),(48,0),(N,6)), key(t,(0,0),(g,10),(top,18),(hit+3,-22),(42,14),(N,0)))
    b = key(t,(0,0),(hit,0),(hit+2,1),(hit+5,-.6),(hit+8,1),(hit+11,-.4),(hit+14,0),(N,0)); p['head'] = (key(t,(0,0),(top,-14),(hit,16),(38,6),(N,0)) + 12*b, 5*b, 0)
    return legs(wings(p, t, key(t,(0,1),(g,1.3),(top,.9),(hit-2,1.5),(hit+6,.8),(44,1.35),(N,1)), key(t,(0,6),(top,20),(hit,-2),(38,14),(N,6)), key(t,(0,0),(top,-10),(hit-1,22),(38,-4),(N,0)), N/5), key(t,(0,0),(g,-.2),(top,.2),(hit,1),(hit+10,.9),(46,.1),(N,0)))
M = 42
def defend(t):
    p = {'body.move': (key(t,(0,0),(6,-15),(12,-20),(26,-6),(M,0)), key(t,(0,0),(6,-10),(12,-16),(26,5),(M,0)), key(t,(0,0),(6,26),(12,36),(28,10),(M,0)))}; p['body'] = (key(t,(0,0),(6,22),(12,16),(26,-6),(M,0)), key(t,(0,0),(8,15),(26,-4),(M,0)), key(t,(0,0),(5,-30),(12,-24),(24,9),(M,0)))
    tail(p, key(t,(0,6),(8,-24),(16,30),(28,0),(M,6)), key(t,(0,0),(8,24),(18,-16),(M,0))); p['head'] = (key(t,(0,0),(5,20),(16,-6),(M,0)),0,0); return legs(wings(p, t, key(t,(0,1),(5,.35),(12,1.3),(M,1)), key(t,(0,6),(7,26),(18,4),(M,6))), key(t,(0,0),(6,.5),(20,0),(M,0)))
L = 112
def death(t):
    # thrown up, one wing stops, spins down, hits on its side, slides, wings twitch
    beat = key(t,(0,1),(12,1.2),(26,.5),(34,.1),(46,.35),(58,.05),(72,.2),(84,0),(L,0)); p = {}
    p['body'] = (key(t,(0,0),(9,34),(18,14),(33,-34),(37,-4),(43,3),(50,0),(L,0)), key(t,(0,0),(12,14),(34,118),(42,132),(L,134)), key(t,(0,0),(9,12),(20,-44),(33,-74),(37,-46),(44,-34),(52,-38),(L,-38)))
    tail(p, key(t,(0,6),(10,-20),(22,34),(35,-14),(41,14),(52,2),(L,0)), key(t,(0,0),(20,-22),(36,20),(52,12),(L,12))); wings(p, t, beat, 0)
    for q, NN in ((1,'L'),(-1,'R')):
        w = key(t,(0,0),(30,.3),(40,1),(L,1)); lean = p['body'][2]
        for j in ('wf','wh'): x = p[j+NN]; p[j+NN] = (x[0]*(1-w*.7), x[1], x[2]*(1 if t < 36 else .8) + w*(26 if q > 0 else 30)*(1 if q > 0 else 1))
    legs(p, 0)
    for i in range(3):
        for q, NN in ((1,'L'),(-1,'R')): c = key(t,(0,0),(10,1),(24,.4),(50,.8),(80,-.5),(L,-.5)); p[f'l{i}{NN}'] = (24*c + 10*beat*S(t*.9+i), 0, -q*26*c)
    p['head'] = (key(t,(0,0),(9,16),(33,-10),(46,12),(L,12)),0,key(t,(0,0),(40,0),(56,14),(L,14)))
    y = key(t,(0,0),(9,26),(16,16),(26,-40),(33,-300),(L,-300)); lo = R.low(p, s); hop = 9*key(t,(0,0),(33,0),(37,1),(42,0),(L,0)); p['body.move'] = (key(t,(0,0),(34,-26),(46,-34),(L,-34)), max(y, -lo + 1 + hop), key(t,(0,0),(12,18),(34,26),(44,34),(L,35))); p['body.fade'] = key(t,(0,0),(L-22,0),(L-4,1)); return p
R.sampled('idle', idle, D, 2); R.sampled('walk', walk, W, 2)
R.clip('attack', N, {t: attack(t) for t in range(N+1)}, hold=[2]*28, ease='hold', priority=6); R.clip('defend', M, {t: defend(t) for t in range(M+1)}, hold=[2]*21, ease='hold', priority=5); R.clip('death', L, {t: death(t) for t in range(L+1)}, hold=[3]*36+[4], ease='hold', priority=10, loop_frames=1)
R.write('clips')
