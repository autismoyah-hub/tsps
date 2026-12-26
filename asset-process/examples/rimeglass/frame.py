"""Re-pose and re-proportion the sculpt BEFORE it becomes a game model. All parts are drawn in the sculpt's own space (x, up, back), then carried by these joints."""
import numpy as np, math
from osrskit.rig import rot
J={}                                   # name: (parent, pivot)
def j(n,p,*o): J[n]=(p,np.array(o,float))
j('pelvis',None,0,335,-15); j('spine','pelvis',0,372,-10); j('chest','spine',0,425,-5); j('neck','chest',0,512,-2); j('head','neck',0,535,-8); j('jaw','head',0,543,-14); j('tab','pelvis',0,345,-58); j('tabB','pelvis',0,345,38)
for q,n in ((1,'L'),(-1,'R')):
    j('sh'+n,'chest',q*84,482,2); j('arm'+n,'sh'+n,q*90,470,0); j('fore'+n,'arm'+n,q*133,405,0); j('hand'+n,'fore'+n,q*180,362,-8)
    j('leg'+n,'pelvis',q*40,318,-12); j('shin'+n,'leg'+n,q*60,205,-12); j('foot'+n,'shin'+n,q*70,45,25)
    j('claw'+n,'hand'+n,q*203,326,-14)
    for a,b in (('w1','chest'),('f1','w1'),('g1','f1'),('f2','w1'),('g2','f2'),('f3','w1')): j(a+n,b+(n if b!='chest' else ''),q*22,445,30)      # placed by wing.py
LIMB={'pelvis':[((0,340,-12),(0,320,-12),55)],'spine':[((0,385,-10),(0,372,-10),55)],'chest':[((-40,455,-12),(40,455,-12),58),((0,420,-12),(0,490,-10),58)],'neck':[((0,515,-2),(0,505,-2),26)],'head':[((0,545,-15),(0,610,-15),36)]}
for q,n in ((1,'L'),(-1,'R')):
    LIMB['sh'+n]=[((q*84,500,2),(q*120,500,2),30)]; LIMB['arm'+n]=[((q*96,460,0),(q*133,408,0),27)]; LIMB['fore'+n]=[((q*138,400,0),(q*172,368,-6),26)]; LIMB['hand'+n]=[((q*188,352,-10),(q*215,290,-20),24)]
    LIMB['leg'+n]=[((q*42,300,-14),(q*58,215,-14),36)]; LIMB['shin'+n]=[((q*60,195,-5),(q*70,60,28),32)]; LIMB['foot'+n]=[((q*70,25,40),(q*78,12,-55),28)]
def solve(pose):
    """pose: {joint: (pitch,yaw,roll)}, joint.move, joint.scale -> {joint: (R*S, origin, target)}"""
    T={}
    for n,(p,o) in J.items():
        Rp=T[p][3] if p else np.eye(3); at=apply(T[p],o[None])[0] if p else o.copy(); R=rot(*pose[n+'.world']) if n+'.world' in pose else Rp@rot(*pose.get(n,(0,0,0)))
        s=np.array(pose.get(n+'.scale',(1,1,1)),float); T[n]=(R*s[None,:],o,at+np.array(pose.get(n+'.move',(0,0,0)),float),R)
    return T
def apply(t,P): return (P-t[1])@t[0].T+t[2]
def weights(P,names=None,sharp=3.2,wings=True):
    names=names or list(LIMB); D=np.zeros((len(P),len(names)))
    for k,n in enumerate(names):
        d=np.full(len(P),1e9)
        for a,b,r in LIMB[n]:
            a,b=np.array(a,float),np.array(b,float); t=np.clip((P-a)@(b-a)/((b-a)@(b-a)),0,1); d=np.minimum(d,np.linalg.norm(P-a-t[:,None]*(b-a),axis=1)/r)
        D[:,k]=d
    W=np.exp(-sharp*(D-D.min(1,keepdims=True))*2); W[W<.02]=0; return names,W/W.sum(1,keepdims=True)
def warp(P,T,names,W):
    out=np.zeros_like(P,float)
    for k,n in enumerate(names):
        i=W[:,k]>0; out[i]+=W[i,k][:,None]*apply(T[n],P[i])
    return out
