"""Where everything stands at rest, and the tools that pose the arms. The rest shape IS the idle: the client bakes its light into it."""
import math
import numpy as np
from osrskit.rig import Rig, rot, euler, key, ease
import shape as Q
V=lambda *a:np.array(a,float); S,C,TAU=math.sin,math.cos,math.tau
HC=262                                                        # height of the middle of the wheel
unit=lambda v:np.array(v,float)/np.linalg.norm(v)
def frame3(f,n): f=unit(f); n=np.array(n,float); n=n-f*(n@f); n=unit(n); return np.stack((f,n,np.cross(f,n)),1)     # fingers, back of the hand, side
def turnabout(ax,deg):
    ax=unit(ax); t=math.radians(deg); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+S(t)*K+(1-C(t))*K@K
# the eight places round the wheel, clockwise seen in +x from the top: wrist, where the elbow points, fingers, back of the hand, how far the fingers are shut
def M(p): w,e,f,n,c=p; m=lambda v:(-v[0],*v[1:]); return m(w),m(e),m(f),m(n),c
U1=((160,342,-34),(.8,-.2,.75),(.28,.93,-.22),(-.1,.2,1),16)
U2=((302,152,-100),(.35,-.8,.6),(.86,.46,-.3),(-.1,.45,.85),20)
D1=((262,-HC+29,-96),(.8,.75,.35),(.42,-.1,-1),(.1,1,-.05),4)
D2=((138,-HC+29,96),(.55,.5,.8),(.75,-.1,.45),(.05,1,.1),4)
SLOT=[U1,U2,D1,D2,M(D2),M(D1),M(U2),M(U1)]                    # wrist heights are counted from the middle of the wheel
def rig(pv):
    R=Rig('graspingsun'); R.joint('body',None,pv['body'])
    for j,p in (('hub','body'),('jaw','hub'),('tongue','jaw'),('rA0','hub'),('rA1','rA0'),('rB0','hub'),('rB1','rB0'),('rC0','hub'),('rC1','rC0'),('ring','body')): R.joint(j,p,pv[j])
    R.joint('shade',None,(0,2,20))
    for k in range(8):
        for j,p in (('arm','ring'),('fore','arm'),('hand','fore'),('claw','hand')): R.joint(f'{j}{k}',p if p=='ring' else f'{p}{k}',pv[f'{j}{k}'])
    return R
def flat_pivots():
    pv=dict(body=(0,0,0),hub=(0,0,0),ring=(0,0,0),jaw=(0,-40,-60),tongue=(0,-72,-100),**Q.PIV_ROOT)
    for k,t in enumerate(Q.TH):
        for j,r,z in (('arm',Q.RS,0),('fore',Q.RE,11),('hand',Q.RW,0),('claw',Q.RK,0)): pv[f'{j}{k}']=Q.polar(r,t,z)
    return pv
class Poser:
    """Arms by hand place. rest[k]: the hand's frame in the skin as it is built."""
    def __init__(self,R,rest): self.R,self.rest,self.used,self.far=R,rest,0,{}
    def hand(self,p,k,wrist,pole,f,n,c):
        """Hand k to world point `wrist`, elbow toward `pole`, fingers along f, back of the hand to n, fingers shut by c degrees."""
        R=self.R; a=(f'arm{k}',f'fore{k}',f'hand{k}'); r=R.reach(p,a,wrist,pole); self.used=max(self.used,r); self.far[k]=max(self.far.get(k,0),r)
        F=frame3(f,n); W=R.world(p,a[2]); T=F@self.rest[k][0].T; R.put(p,a[2],W,T); p[a[2]+'.move']=(0,0,0)
        A=turnabout(F[:,2],-(c-self.rest[k][1])); p[f'claw{k}']=euler(T.T@A@T); return r
def build():
    """-> (skin in its stance, rig, poser). Poses the straight figure once with a throw-away rig and bakes that into the points."""
    s=Q.everything(); pv=flat_pivots(); R0=rig(pv); rest0=[(frame3(Q.polar(1,t,0),(0,0,1)),0) for t in Q.TH]; P0=Poser(R0,rest0); p={'body.move':(0,HC,0)}
    for k,(w,e,f,n,c) in enumerate(SLOT): P0.hand(p,k,(w[0],w[1]+HC,w[2]),e,f,n,c)
    fr={j:R0.frame(p,j) for j in R0.J}
    for i,(pt,l) in enumerate(zip(s.P,s.L)): A,t=fr[l]; s.P[i]=tuple(float(x) for x in np.round(A@np.array(pt)+t))
    s._at={}; pv2={j:tuple(np.round(A@np.array(R0.J[j]['pivot'],float)+t,2)) for j,(A,t) in fr.items()}
    R=rig(pv2); print('stance: most used arm',round(P0.used,3)); return s,R,Poser(R,[(frame3(sl[2],sl[3]),sl[4]) for sl in SLOT])
