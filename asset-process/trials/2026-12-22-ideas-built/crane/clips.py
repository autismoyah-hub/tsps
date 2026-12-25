"""Stands, looks with a jerk, lifts one foot; walks with the head held still over each step; coils its neck and stabs with the whole body; death: the legs give and it folds down over them."""
import sys, math; sys.path.insert(0, '.')
from osrskit.rig import more, key
import rig as RIG
from build import s
R = RIG.rig(); LEGS = RIG.LEGS; S, T = math.sin, math.tau; I = 200
def feet(p, L=(0,0,0), Rr=(0,0,0)):
    """each foot (out, up, back) from where it rests"""
    for (leg, at, _, b), q, d in zip(LEGS, (1,-1), (L, Rr)): R.plant(p, leg, at, (at[0]+q*d[0], at[1]+d[1], at[2]+d[2]), b)
    return p
def neck(p, a, b, c, h, yaw=0): p['n1'] = (a, yaw*.3, 0); p['n2'] = (b, yaw*.2, 0); p['n3'] = (c, yaw*.2, 0); p['head'] = (h, yaw*.6, 0); return p
def wings(p, k, lift=0):
    for q, N in ((1,'L'),(-1,'R')): p['w'+N] = (-6*k, -q*30*k, -q*(12*k + .55*lift)); p['t'+N] = (0, -q*20*k, -q*8*k)
    return p
def idle(t):
    y = key(t,(0,0),(44,0),(48,34),(82,34),(86,-22),(118,-22),(122,0),(I,0)); up = key(t,(0,0),(96,0),(108,1),(150,1),(162,0),(I,0)); b = S(T*t/100)
    p = {'body.move': (3.5*up, -3 + .6*b, 0), 'body': (1*b, 0, -2.5*up)}; neck(p, 2*b, -2*b, 0, 0, y); p['tail'] = (3*S(T*t/100-1), 0, 0); return feet(wings(p, .02*b), Rr=(-2*up, 20*up, 5*up))
W = 44; A = 4*W*.6/2
def walk(t):
    u = (t/W) % 1; f = {}
    for n, o in (('L',0),('R',.5)):
        v = (u+o) % 1
        if v < .6: f[n] = (-2, 0, -A + 2*A*v/.6)
        else: w = (v-.6)/.4; e = w*w*(3-2*w); f[n] = (-2, 26*S(math.pi*w), A - 2*A*e)
    p = {'body.move': (-3*S(T*(u-.05)), -6 + 2.2*math.cos(2*T*(u-.3)), 0), 'body': (-3 + 1.5*S(2*T*u), 4*math.cos(T*u), 2.5*S(T*(u-.05)))}
    n = ((2*u) % 1); th = key(n,(0,1),(.3,-1),(1,1)); neck(p, -9*th, 12*th, -5*th, 3*th - 1); p['tail'] = (3*S(2*T*u), 0, 0); return feet(wings(p, 0), f['L'], f['R'])
N = 48
def attack(t):
    g, top, hit = 9, 19, 24; k = lambda *q: key(t,(0,0),*q,(N,0))
    p = {'body.move': (k((g,-3),(top,-5),(hit,2),(38,0)), -3 + k((g,-9),(top,4),(hit,-17),(hit+5,-13),(hit+9,-17),(39,-3)) + 3*(t in (0,N)), k((g,11),(top,15),(hit,-24),(hit+9,-20),(39,3))), 'body': (k((g,10),(top,20),(hit,-34),(hit+4,-25),(hit+9,-33),(39,6)), k((g,9),(top,13),(hit,-8),(38,0)), k((g,-4),(top,-6),(hit,5)))}
    neck(p, k((g,24),(top,50),(hit,-52),(hit+4,-36),(hit+9,-50),(39,10)), k((g,-34),(top,-78),(hit,20),(hit+4,2),(hit+9,18),(40,-8)), k((g,10),(top,32),(hit,18),(hit+9,14),(40,0)), k((g,-2),(top,-10),(hit,26),(hit+4,10),(hit+9,26),(40,-4)), k((g,-8),(top,-12),(hit,4)))
    wings(p, k((g,.3),(top,1.5),(hit,2.1),(hit+6,1.2),(40,.3)), k((top,16),(hit,34),(hit+6,10),(40,0))); p['tail'] = (k((g,-10),(top,-16),(hit,22),(hit+8,8)), 0, 0)
    st = k((g,0),(top-3,1),(top+2,1),(hit,0)); fw = k((g,0),(hit,-26),(34,-26),(42,0)); bk = k((34,0),(38,1),(42,0)); return feet(p, (0, 18*st + 14*bk, fw), (0, 0, 0))
M = 40
def defend(t):
    k = lambda *q: key(t,(0,0),*q,(M,0)); p = {'body.move': (k((5,4)), -3 + k((6,-12),(14,3)), k((6,13),(16,8))), 'body': (k((5,18),(14,-6)), k((6,-10)), k((6,6)))}; neck(p, k((5,22),(13,-14)), k((5,-34),(14,10)), k((6,16)), k((6,14),(14,-8)), k((6,18))); wings(p, k((5,1.9),(12,.9),(20,1.5)), k((5,40),(12,2),(19,24))); up = k((8,0),(12,1),(17,0)); return feet(p, (0,0,0), (0, 16*up, k((8,0),(17,13),(26,13))))
D = 126
def death(t):
    k = lambda *q: key(t,(0,0),*q); f = k((6,-6),(12,4),(20,-8),(32,-58),(37,-80),(41,-76),(46,-80),(D,-80)); r = k((8,4),(20,-6),(37,-24),(46,-19),(D,-19))
    p = {'body.move': (k((37,10),(D,10)), f, k((10,7),(24,2),(38,-6),(D,-6))), 'body': (k((7,16),(18,-8),(30,8),(38,-5),(46,-2),(D,-2)), k((20,8),(D,12)), r)}
    neck(p, k((7,22),(18,-12),(34,28),(44,-52),(49,-44),(54,-52),(D,-52)), k((7,-22),(20,12),(36,-20),(46,-26),(52,-20),(56,-26),(D,-26)), k((8,14),(36,24),(48,12),(D,12)), k((8,10),(30,-10),(48,16),(54,8),(D,14)), k((20,14),(48,30),(D,30)))
    wings(p, k((7,1.6),(16,.8),(30,2.2),(38,2.6),(48,1.3),(D,1.2)), k((7,30),(16,0),(30,42),(38,44),(47,4),(D,4)))
    for (leg, at, _, b), q in zip(LEGS, (1,-1)):
        c = k((18,0),(37,1),(D,1)); R.plant(p, leg, at, (at[0]+q*4*c, 0, at[2] - 16*c*(q > 0) + 2), b)
    lo = R.low(p, s, ['body','wL','wR','tL','tR','tail','n1','n2','n3','head','bill']); m = p['body.move']; p['body.move'] = (m[0], m[1] - min(0, lo) + 0, m[2])
    for (leg, at, _, b), q in zip(LEGS, (1,-1)): c = k((18,0),(37,1),(D,1)); R.plant(p, leg, at, (at[0]+q*4*c, 0, at[2] - 16*c*(q > 0) + 2), b)
    p['body.fade'] = key(t,(0,0),(D-22,0),(D-4,1)); return p
R.sampled('idle', idle, I, 4); R.sampled('walk', walk, W, 2)
R.clip('attack', N, {t: attack(t) for t in range(0,N+1)}, hold=[3,3,3,3,3,2,2,2,3,2,2,3,3,3,3,4,4], ease='hold', priority=6); R.clip('defend', M, {t: defend(t) for t in range(0,M+1,2)}, hold=[2]*20, ease='hold', priority=5)
H = [3]*20+[4]*9+[5]*6; assert sum(H) == D, sum(H); R.clip('death', D, {t: death(t) for t in range(D+1)}, hold=H, ease='hold', priority=10, loop_frames=1); R.write('clips')
