"""solve the flat pose alone: python osrs.py run diag.py"""
import io, contextlib, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, '.')
src = open('build.py').read().split("m = s.finish(R.numbers())")[0]
ns = {}; exec(compile(src, 'build.py', 'exec'), ns); R, s, K = ns['R'], ns['s'], ns['K']
import clips

import numpy as np

rng=np.random.default_rng(1)
own={j:np.array([p for p,l in zip(s.P,s.L) if l in set(R.J[j]['own'])],float) for j in R.J}
A=('armL','foreL','handL')
def pose(X):
    h,l,c,d,up,bk,hx,hz,wp,wy,wr,ep,ey,er=X
    p={'hips.move':(0,up,bk),'hips':(h,0,0),'loin':(l,0,0),'chest':(c,0,0),'hood':(d,0,0),'jaw.move':(0,-12,0),'hemL':(ep,ey,er)}
    r=R.reach(p,A,(hx,16,hz),(.1,.3,-.95)); R.put(p,'handL',None,(0,-35,0)); p['handL.move']=(0,0,0); R.share(p,'armL','webL',.8); w=p['webL']; p['webL']=(w[0]+wp,w[1]+wy,w[2]+wr); return p,r
lab=list(s.L); PP=np.array(s.P,float); jo={l:j for j in R.J for l in R.J[j]['own']}
ED={tuple(sorted(e)) for f_,pt in zip(s.F,s.part_of) if pt=='body' for e in ((f_[0],f_[1]),(f_[1],f_[2]),(f_[2],f_[0]))}
ED=np.array([e for e in ED if lab[e[0]]!=lab[e[1]] and all(lab[i] in jo and not lab[i].endswith('R') and PP[i][0]>=0 for i in e)]); L0=np.linalg.norm(PP[ED[:,0]]-PP[ED[:,1]],axis=1)
def stretch(p):
    F={}; Q=np.zeros((len(ED),2,3))
    for a in (0,1):
        for k,i in enumerate(ED[:,a]):
            j=jo[lab[i]]
            if j not in F: F[j]=R.frame(p,j)
            Q[k,a]=F[j][0]@PP[i]+F[j][1]
    return float((abs(np.linalg.norm(Q[:,0]-Q[:,1],axis=1)-L0)).mean())
def f(X):
    p,r=pose(X); lo=0; H=[]
    for j in ('hips','loin','chest','hood','jaw','webL','hemL','armL','foreL','handL'):
        if len(own[j])==0: continue
        M,t=R.frame(p,j); y=(own[j]@M.T+t)[:,1]; H.append(y); lo+=np.clip(-4-y,0,None).sum()/6
    y=np.concatenate(H); w=R.world(p,'webL',(R.J['webL']['pivot'])); 
    # the hem point of the web joint stays near the arm: hem edge near half way hand-hip
    q=np.array(X); tear=np.linalg.norm(R.world(p,'hemL',(292*.7,112*.7,-84*.7))-R.world(p,'foreL',(366*.7,92*.7,-196*.7)))
    return 1.6*y.mean()+.5*y.max()+lo+max(0,r-1)*300+.03*np.abs(q[8:]).sum()+4*stretch(p)
X=np.array([-30,-12,-30,0,0,-60,380,-200,0,0,0,0,0,0],float); B=np.array([15,12,15,12,25,20,40,80,40,40,30,30,30,20],float); X0=X; best=f(X)
for k in range(5000):
    w=1 if k<1800 else .3 if k<3500 else .08; Y=np.clip(X+rng.normal(size=14)*B*w*(rng.random(14)<.5),X0-B*2,X0+B*2); Y[6]=min(max(Y[6],368),400); Y[7]=min(max(Y[7],-250),-140); v=f(Y)
    if v<best: best,X=v,Y
p,r=pose(X); print('stretch',stretch(p),best,'reach',r,[round(float(x),1) for x in X]); print({j:(round(R.low(p,s,[j])), round(float(max((own[j]@R.frame(p,j)[0].T+R.frame(p,j)[1])[:,1])))) for j in own if len(own[j]) and j[-1]!='R' and 'tail' not in j})
import json; X=list(X); X[8:11]=p['webL']; json.dump([float(x) for x in X], open('flat.json','w'))
