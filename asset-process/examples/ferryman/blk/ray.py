from h import *
import numpy as np
D, D2, D3 = h(6,3,15), h(6,3,20), h(5,3,11); P, P2 = h(6,2,70), h(5,2,58); K = h(0,4,7); Y = h(9,7,60); PK = h(1,4,44)
T = (.3,.62,.88)
def ray(rows, tail, name, legs=None, face=None, paint=None):
    s = new(); s.part('body'); R=[]
    for S,V,E,bk,fr in rows:
        S,V,E=(np.array(v,float) for v in (S,V,E))
        b=[S*(1-t)+E*t+np.array((0,.35*k,k)) for t,k in zip(T,bk)]; f=[V*(1-t)+E*t+np.array((0,-.1*k,-k)) for t,k in zip(T,fr)]
        R.append(s.cut([tuple(S),*map(tuple,b),tuple(E),*map(tuple,f[::-1]),tuple(V)]))
    for i,(a,b) in enumerate(zip(R,R[1:])): s.between(a,b,[D2,D,D,D3,P2,P2,P,P] if i else [D2,D,D,D3,D3,P2,P,P])
    s.cap(R[0],D); s.cap(R[-1],D)
    for q in (1,-1):
        if legs: s.limb([((q*x,u,b),w,d) for x,u,b,w,d in legs],[D2,D,D3],sides=6)
    s.limb(tail,[D,D,D3,D3,P2],sides=5)
    if face: face(s)
    fin(s,name); return s

from osrskit.rig import Rig
K_=.7
def fin(s,name):
    s.P=[tuple(int(round(c*K_)) for c in p) for p in s.P]
    s.L=['all']*len(s.L); r=Rig('blk'); r.joint('all',None,(0,0,0)); r.pins(s); m=s.finish(r.numbers()); m.save('model.bin')
    r.clip('idle',60,{0:{}},loop=True,hold=20); r.clip('walk',60,{0:{}},loop=True,hold=20); r.write('clips')
    json.dump({"name": name, "kind": "creature", "size": 5, "ambient": 25, "contrast": 25, "build": "build.py", "models": ["model.bin"], "peers": [12077, 14707, 12591], "spot": "arena", "clips": {"idle":"clips/idle","walk":"clips/walk"},
      "lineup":[14860,12465,15502,15504,12591,13668,13599,14031,12817,14709]}, open('asset.json', 'w'))
def onto(s, x, u, front=True):
    best=None
    for f,p in zip(s.F,s.part_of):
        if p!='body': continue
        A=np.array([s.P[i] for i in f],float); M=np.array([[*(A[1]-A[0])[:2]],[*(A[2]-A[0])[:2]]]).T
        if abs(np.linalg.det(M))<1e-6: continue
        a,b=np.linalg.solve(M,np.array((x,u))-A[0][:2])
        if a<-1e-3 or b<-1e-3 or a+b>1.001: continue
        z=A[0][2]+a*(A[1]-A[0])[2]+b*(A[2]-A[0])[2]
        if best is None or (z<best if front else z>best): best=z
    return best
def lay(s, pts, col, front=True, lift=5):
    P=[]
    for x,u in pts:
        z=onto(s,x,u,front)
        if z is None: return
        P.append((x,u,z+(-lift if front else lift)))
    s.decal(P,col,(0,0,-1 if front else 1),lift=1)
