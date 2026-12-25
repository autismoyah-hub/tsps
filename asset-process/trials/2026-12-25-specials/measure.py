import numpy as np, sys
from osrskit import player as PL, moments as M, gear as G
from osrskit.asset import read_clip
R=PL._man()
def q(seq):
    c=PL._clip(seq if isinstance(seq,int) else str(seq)); K=R.keys(seq); T=sum(c['lengths']); H=np.array(c['lengths']); P=[p for *_,p in K]
    fr=np.array([R.fist(p,'R') for p in P]); fl=np.array([R.fist(p,'L') for p in P]); W=np.array([R.frame(p,'heldR')[0]@R.shaft for p in P]); tip=fr+60*W
    J=['root','torso','head','shoulderR','elbowR','shoulderL','elbowL','hipR','hipL','kneeR','kneeL']; X=np.array([[R.world(p,j) for j in ('torso','head','elbowR','handR','elbowL','handL','kneeR','ankleR','kneeL','ankleL')] for p in P]).reshape(len(P),-1,3)
    step=np.linalg.norm(np.diff(X,axis=0),axis=2).mean(1)      # change from key to key
    ang=np.degrees(np.arccos(np.clip((W[1:]*W[:-1]).sum(1),-1,1)))
    big=step>.25*step.max(); hold=0; run=H[0]; best=0
    still=[]; cur=H[0]
    for s,h in zip(step,H[1:]):
        if s<2: cur+=h
        else: still.append(cur); cur=h
    still.append(cur); inner=still[1:-1] or [0]
    cyc=np.repeat(np.arange(len(P)),H); mom=[cyc[t] for t in M.moments(T)]; D=[np.linalg.norm(X[a]-X[b],axis=1).mean() for a,b in zip(mom,mom[1:])]
    far=np.linalg.norm(X-X[0],axis=2).mean(1)
    return dict(T=T,keys=len(P),still=max(inner),share=round(max(inner)/T,2),turn=round(ang.sum()),low=round(tip[:,1].min()),tipback=round(tip[:,2].max()),fistL=round(np.linalg.norm(fl-fl[0],axis=1).max()),fistR=round(np.linalg.norm(fr-fr[0],axis=1).max()),jump=round(step.max(),1),mjump=round(np.median(step),1),peak=round(step.max()/max(np.median(step),.1),1),home=round(H[len(H)-1-np.argmax(far[::-1]>.35*far.max()):].sum()/T,2),alike=int(sum(d<4 for d in D)),yaw=PL.facts(seq,R)['yaw'],hips=PL.facts(seq,R)['hips'],foot=PL.facts(seq,R)['foot'])
out={}
def show(n,seq):
    r=q(seq); out[n]=r; print(n[:22].ljust(22),' '.join(f'{k} {v}' for k,v in r.items()))
for k,d in M.PLAYER.items():
    print('==',k)
    for i,s in d.items(): show(G.item(i)['name'],s)
print('== ours'); T='../../'
for n,p in (('Haul (his)','../2026-12-25-msi-corner/special/clips/special'),('key',T+'examples/weapon-gaolkey/clips/special'),('sting',T+'trials/2026-12-22-weapon-af-queens-sting/clips/special')): show(n,p)
real=[v for n,v in out.items() if n not in ('Haul (his)','key','sting')]
print('REAL quarter/middle/three quarters'); 
for k in ('T','keys','still','share','turn','low','tipback','fistL','fistR','jump','mjump','peak','home','alike','yaw','foot'): print(k,np.percentile([r[k] for r in real],(25,50,75)).round(2).tolist(),'ours',[out[n][k] for n in ('Haul (his)','key','sting')])
