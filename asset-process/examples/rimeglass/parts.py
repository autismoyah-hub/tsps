"""Helpers: a Skin drawn in the sculpt's space and carried into the stance afterwards; plates, crystals, bands."""
import numpy as np, math
from osrskit.sculpt import Skin
import frame as X
class Drawn(Skin):
    def v(self,x,up,back,label=None,new=False):
        p=(round(float(x)*8)/8,round(float(up)*8)/8,round(float(back)*8)/8); k=(p,label if label is not None else self._label)
        if k in self._at and not new: return self._at[k]
        self.P.append(p); self.L.append(k[1]); self._at.setdefault(k,len(self.P)-1); return len(self.P)-1
    def shared(self,x,up,back,label): return self.v(x,up,back,label)
    def carry(self,T,K,free=()):
        """every vertex by its own joint into the stance, whole units"""
        lo=1e9
        for i,(p,l) in enumerate(zip(self.P,self.L)):
            if l in T: self.P[i]=tuple(X.apply(T[l],np.array(p,float)[None])[0]*K)
        self.P=[np.array(p,float) for p in self.P]
        lo=min(p[1] for p,l in zip(self.P,self.L) if l in ('footL','footR')); self.P=[(round(p[0]),round(p[1]-lo),round(p[2])) for p in self.P]; self._at={}; return lo
    def plate(self,rim,face,thick,inset,col,trim,ridge=0,back=None,side=None):
        """A cast plate: rim = outline points in order, face = the way it looks. A trim band of even width follows the edge; the field inside rises to `ridge` along its middle."""
        R=np.array(rim,float); f=np.array(face,float); f/=np.linalg.norm(f); c=R.mean(0); n=len(R); q=[]
        for i in range(n):
            a,b,d=R[i-1],R[i],R[(i+1)%n]; e1=(b-a)/np.linalg.norm(b-a); e2=(d-b)/np.linalg.norm(d-b); m=np.cross(f,e1); k=np.cross(f,e2); m/=np.linalg.norm(m);k/=np.linalg.norm(k); w=m+k; w/=max(.35,(w@w)/2)**1; 
            if w@(c-b)<0 and (m@(c-(a+b)/2)<0): w=-w
            q.append(b+w*inset)
        o=[self.v(*p) for p in R]; t=[self.v(*(p+f*thick)) for p in R]; i_=[self.v(*(p+f*thick)) for p in q]
        for i in range(n):
            k=(i+1)%n; self.quad(o[i],o[k],t[k],t[i],side or trim); self.quad(t[i],t[k],i_[k],i_[i],trim)
        self.fan(i_,tuple(np.mean(q,0)+f*(thick+ridge)),col); self.cap(o,back or col)
    def crystal(self,base,tip,w,cols,n=4,at=.62,turn=20,sink=4):
        """An ice crystal: a prism with a point, one side pale."""
        a,b=np.array(base,float),np.array(tip,float); d=b-a; u=d/np.linalg.norm(d)
        r0=self.ring(tuple(a-u*sink),w*.8,w*.8,n,axis=tuple(d),turn=turn); r1=self.ring(tuple(a+d*at),w,w,n,axis=tuple(d),turn=turn)
        self.between(r0,r1,lambda k:cols[k%len(cols)],both=False); self.fan(r1,tuple(b),[cols[(k+1)%len(cols)] for k in range(n)])
    def spike(self,base,tip,w,cols,n=4,turn=45):
        a,b=np.array(base,float),np.array(tip,float); r=self.ring(tuple(a),w,w,n,axis=tuple(b-a),turn=turn); self.fan(r,tuple(b),list(cols))
def both(f):
    for q,n in ((1,'L'),(-1,'R')): f(q,n)
