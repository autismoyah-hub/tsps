"""The fish's own rig: a chain of nine joints from the root of the tail fin to the head, and one way to pose it: where each piece of the back points. Lengths never change."""
import math, numpy as np
from osrskit.rig import Rig, key, more
N = ['t4','t3','t2','t1','root','c1','c2','neck','head']                                  # from the tail to the head
P0 = np.array([(112,46,226),(148,52,184),(146,62,126),(104,78,70),(46,90,18),(8,112,-40),(-8,156,-90),(-8,212,-128),(0,262,-166)], float)          # where they lie at rest
SN = np.array((0,258,-340.))                                                              # the tip of the snout
def frame(d, up=(0,1,0), roll=0.):
    """columns: side, up, back (against the way it points)"""
    d = np.asarray(d, float)/np.linalg.norm(d); b = -d; u = np.asarray(up, float); s = np.cross(u, b); n = np.linalg.norm(s); s = s/n if n > 1e-3 else np.array((1.,0,0)); u = np.cross(b, s)
    if roll: a = math.radians(roll); s, u = s*math.cos(a)+u*math.sin(a), u*math.cos(a)-s*math.sin(a)
    return np.stack((s,u,b),1)
Q0 = np.vstack((P0, SN)); SEG = np.diff(Q0, axis=0); LEN = np.linalg.norm(SEG, axis=1)
def angles(D): return np.array([(math.degrees(math.atan2(-d[0], -d[2])), math.degrees(math.asin(d[1]/np.linalg.norm(d)))) for d in D])          # yaw: + to its right side (x-), pitch: + up
A0 = angles(SEG)
def way(yaw, pitch): y, p = math.radians(yaw), math.radians(pitch); return np.array((-math.sin(y)*math.cos(p), math.sin(p), -math.cos(y)*math.cos(p)))
def tang(D): T = [D[0]] + [D[i-1]/np.linalg.norm(D[i-1]) + D[i]/np.linalg.norm(D[i]) for i in range(1, len(D))]; return [t/np.linalg.norm(t) for t in T]
def ups(D, flip=None):
    """the up of each joint, carried along the back without a twist, from the tail; upright pieces of the back keep the fish's own up"""
    out = []; u = np.array((0,1.,0))
    for t in D: v = u - t*(u@t); n = np.linalg.norm(v); u = v/n if n > .05 else u; g = np.array((0,1.,0)) - t*t[1]; k = np.linalg.norm(g); u = u + g*k*.9; u /= np.linalg.norm(u); out.append(u)
    return out
F0 = [frame(t, (0,1,0)) for t in tang(SEG)]
def rig(name='pike'):
    R = Rig(name); J = R.joint; J('base', None, (0,0,0)); J('root','base',P0[4])
    for a, b in (('t1','root'),('t2','t1'),('t3','t2'),('t4','t3'),('c1','root'),('c2','c1'),('neck','c2'),('head','neck')): J(a, b, P0[N.index(a)])
    J('jaw','head',(0,238,-176)); J('tail2','t4',P0[0]+(-30,2,22))
    for q, S in ((1,'L'),(-1,'R')): J('gill'+S,'neck',(q*44-6,222,-148)); J('pec'+S,'c2',(q*46-6,128,-84)); J('pecb'+S,'pec'+S,(q*92-4,52,-104)); J('pel'+S,'root',(q*44+44,46,22))
    J('dorsal','t2',(140,112,118)); J('anal','t2',(150,22,126)); J('line','jaw',(26,236,-318)); J('cargo','head',(0,240,-250))
    R.fade('body',[1]); return R
def pose(D, at=4, P=None, up=None, roll=None, scale=1.):
    """D: nine (yaw, pitch), from the tail to the snout. at: which joint stands where P says (default: where it lies at rest)."""
    V = [way(*a) for a in D]; X = [np.zeros(3)]
    for v, l in zip(V, LEN): X.append(X[-1] + v*l)
    X = np.array(X); X += (P0[at] if P is None else np.asarray(P, float)) - X[at]; T = tang(V); U = up or ups(T); p = {}; return X, [frame(t, u, 0 if roll is None else roll[i]) for i, (t, u) in enumerate(zip(T, U))]
def lay(R, D, at=4, P=None, roll=None, up=None, floor=None, skin=None):
    X, F = pose(D, at, P, up, roll); p = {}
    def put(dy):
        for i in (4,3,2,1,0,5,6,7,8): R.put(p, N[i], X[i] + (0,dy,0), F[i] @ F0[i].T)
    put(0)
    if skin is not None:
        lo = R.low(p, skin, N); dy = (0 if floor is None else floor) - lo
        if dy > 0 or floor is not None: put(dy)
    return p
