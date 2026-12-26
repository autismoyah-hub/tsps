"""Search how the fallen wing lies flattest on the floor: world angles of its root and the turn of its outer half."""
import itertools
src=open('build.py').read(); exec(src)
W=['w1L','f1L','g1L','f2L','g2L','f3L']; Q={j:np.array([q for q,b in zip(s.P,s.L) if b==j],float) for j in W}
def ext(p): 
    lo,hi=1e9,-1e9
    for j in W: M,t=R.frame(p,j); y=(Q[j]@M.T+t)[:,1]; lo=min(lo,y.min()); hi=max(hi,y.max())
    return lo,hi
p=death(166); rng=np.random.default_rng(3); B=np.array([40,45,18,28,18,22,28,22,12,20,12.]) 
def f(x):
    q=dict(p); sym(q,'f1',*x[2:5]); sym(q,'g1',*x[5:8]); sym(q,'f2',*x[8:11]); sym(q,'g2',x[5]*.5,x[6]*.5,0); sym(q,'f3',x[8]*.5,0,0); wing_w(q,x[0],-20,x[1]); lo,hi=ext(q); return max(0,-lo-4)*3+hi+.25*abs(x[2:]).sum(),lo,hi
C=np.array([-100,-30,0,0,0,0,0,0,0,0,0.]); best=(f(C),C)
for k in range(3500):
    sc=1. if k<900 else .3 if k<2300 else .1; b=C if k<900 else best[1]; x=np.clip(b+rng.normal(size=11)*B*sc*.6,C-B*1.5,C+B*1.5); v=f(x)
    if v[0]<best[0][0]: best=(v,x)
print(best[0],best[1].round().tolist())
