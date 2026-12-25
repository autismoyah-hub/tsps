import numpy as np
exec(open('measure.py').read().split('out={}')[0])
def lead(seq):
    c=PL._clip(seq if isinstance(seq,int) else str(seq)); K=R.keys(seq); H=np.array(c['lengths']); T=H.sum(); st=np.cumsum([0,*H[:-1]]); P=[p for *_,p in K]
    J={'hips':('root',(0,110,0)),'chest':('torso',(0,145,0)),'head':('head',(0,190,-8)),'fist':('handR',None)}
    X={k:np.array([R.world(p,j) if o is None else R.world(p,j,o) for p in P]) for k,(j,o) in J.items()}; W=np.array([R.frame(p,'heldR')[0]@R.shaft for p in P]); X['tip']=np.array([R.fist(p,'R') for p in P])+60*W
    s=np.linalg.norm(np.diff(X['tip'],axis=0),axis=1); k=int(s.argmax()); hit=k+1
    # when each part makes its own largest step
    big={n:st[1+int(np.linalg.norm(np.diff(x,axis=0),axis=1).argmax())] for n,x in X.items()}
    mv={n:float(np.linalg.norm(np.diff(x,axis=0),axis=1).max()) for n,x in X.items()}
    # share of the time in which a part is on the move (steps over 1.5)
    on=lambda x: sum(h for h,d in zip(H[1:],np.linalg.norm(np.diff(x,axis=0),axis=1)) if d>1.5)/T
    tq=np.array([PL.euler(R.frame(p,'torso')[0])[1] for p in P]); rq=np.array([PL.euler(R.frame(p,'root')[0])[1] for p in P]); tw=np.degrees(np.unwrap(np.radians(tq-rq))); 
    fl=np.array([R.fist(p,'L') for p in P]); off=np.array([R.off_shaft(p)[0] for p in P]); 
    air=(st[hit])/T
    dirs=[]; d=np.diff(X['tip'],axis=0); L=np.linalg.norm(d,axis=1); 
    rev=sum(1 for a,b in zip(range(len(d)-1),range(1,len(d))) if L[a]>8 and L[b]>8 and d[a]@d[b]<0)
    return dict(hit=round(float(air),2),hips=int(big['hips']-st[hit]),chest=int(big['chest']-st[hit]),head=int(big['head']-st[hit]),fist=int(big['fist']-st[hit]),hipstep=round(mv['hips']),chestmoves=round(float(on(X['chest'])),2),hipmoves=round(float(on(X['hips'])),2),twist=round(float(np.ptp(tw))),left_on=round(float(H[off<16].sum()/T),2),turnsback=rev,tipmax=round(float(s.max())),second=round(float(np.sort(s)[-2]/s.max()),2))
out={}
for k,d in M.PLAYER.items():
    for i,s_ in d.items(): out[G.item(i)['name']]=lead(s_)
T_='../../'
O={'Haul':'../2026-12-25-msi-corner/special/clips/special','key':T_+'examples/weapon-gaolkey/clips/special','sting':T_+'trials/2026-12-22-weapon-af-queens-sting/clips/special'}
for n,r in out.items(): print(n[:20].ljust(20),r)
for n,p in O.items(): print(n.ljust(20),lead(p))
for k in next(iter(out.values())): print(k,np.percentile([r[k] for r in out.values()],(10,25,50,75,90)).round(2).tolist())
