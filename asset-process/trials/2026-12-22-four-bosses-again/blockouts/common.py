import math, json, os, sys
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
V3=lambda *a: np.array(a,float)
def loop(s,c,A,B,n=8,p=2.,turn=0.,label=None,f=None):
    """n points round c, half axes A and B (vectors); p over 2: squarer; f(k,t)->factor"""
    c,A,B=(np.array(x,float) for x in(c,A,B)); out=[]
    for k in range(n):
        t=math.tau*k/n+math.radians(turn); x,y=math.cos(t),math.sin(t); r=(abs(x)**p+abs(y)**p)**(-1/p); r*=f(k,t) if f else 1
        out.append(s.v(*(c+A*x*r+B*y*r),label=label))
    return out
def flat(s,u,b,rx,rz,n=10,p=2.,turn=0.,label=None,f=None,tilt=0.):
    """level ring at height u; tilt degrees: front lower"""
    t=math.radians(tilt); return loop(s,(0,u,b),(rx,0,0),(0,rz*math.sin(t),rz*math.cos(t)),n,p,turn,label,f)
def upr(s,b,u,rx,ru,n=10,p=2.,turn=0.,label=None,f=None,lean=0.):
    """standing ring at depth b (a trunk that runs back); lean: top goes back"""
    t=math.radians(lean); return loop(s,(0,u,b),(rx,0,0),(0,ru*math.cos(t),ru*math.sin(t)),n,p,turn,label,f)
def skin(s,R,cols,a=None,b=None):
    for i,(x,y) in enumerate(zip(R,R[1:])):
        c=cols[min(i,len(cols)-1)] if isinstance(cols,(list,tuple)) else cols
        (s.between(x,y,c,both=False) if len(x)==len(y) else s.bridge(x,y,c))
    c0=cols[0] if isinstance(cols,(list,tuple)) else cols; c1=cols[-1] if isinstance(cols,(list,tuple)) else cols
    if a is not None: s.fan(R[0],a,c0)
    if b is not None: s.fan(R[-1],b,c1)
def quill(s,P,W,T,face,cols,close=True):
    """a thick feather, finger, petal: points P, half widths W, half thickness T, face = the way its flat side looks (vector or f(p))"""
    P=[np.array(p,float) for p in P]; R=[]
    for i,p in enumerate(P[:-1]):
        d=P[min(i+1,len(P)-1)]-P[max(i-1,0)]; d/=np.linalg.norm(d); f=np.array(face(p) if callable(face) else face,float); f-=d*(f@d); f/=np.linalg.norm(f); q=np.cross(d,f); w,t=W[i],T[i] if isinstance(T,(list,tuple)) else T
        R.append([s.v(*(p+q*w)),s.v(*(p+f*t)),s.v(*(p-q*w)),s.v(*(p-f*t))])
    for i,(x,y) in enumerate(zip(R,R[1:])): s.between(x,y,cols[min(i,len(cols)-1)],both=False)
    s.fan(R[-1],tuple(P[-1]),cols[-1]); s.cap(R[0],cols[0]); return R
def eye(s,c,q,look,w,hh,slant,col,dark,sock=1.7):
    """a wedge on the skull: dark socket and a bright slanted triangle pair. c: place; look: outward direction"""
    c,n=np.array(c,float),np.array(look,float); n/=np.linalg.norm(n); a=np.cross((0,1.,0),n); a/=np.linalg.norm(a); b=np.cross(n,a); t=math.radians(slant)*(1 if a@np.array((q,0,-.2))<0 else -1); a,b=a*math.cos(t)+b*math.sin(t),b*math.cos(t)-a*math.sin(t)
    s.decal([tuple(c-a*w*sock),tuple(c+b*hh*sock),tuple(c+a*w*sock),tuple(c-b*hh*sock)],dark,tuple(n),lift=2)
    s.decal([tuple(c-a*w),tuple(c+b*hh*.55),tuple(c+a*w),tuple(c-b*hh)],col,tuple(n),lift=4)
def save(s,name,title,evenn=0,shadow=None,**kw):
    d=dict(name=title,kind='creature',size=5,scale=[128,128],ambient=25,contrast=25,build='build.py',models=['model.bin'],peers=[14860,10521,8612],clips={},lineup=[14860,10521,10520,8612,12585,3473,12465,13528]); d.update(kw)
    m=s.finish(quiet=True); [print(name,'FAULT',f[:150]) for f in s.faults()[:3]]
    if evenn: m.even(evenn)
    os.makedirs(name,exist_ok=True); m.save(f'{name}/model.bin'); json.dump(d,open(f'{name}/asset.json','w'))
    P=np.array([s.P[i] for f in s.F for i in f]); print(name,len(s.F),'faces; x',P[:,0].min(),P[:,0].max(),'up',P[:,1].min(),P[:,1].max(),'back',P[:,2].min(),P[:,2].max())
