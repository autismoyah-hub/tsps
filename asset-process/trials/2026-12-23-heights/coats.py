"""What the coats of sixteen real beasts are made of (osrs.py run coats.py): tones of the main hide and their share, whether light goes with height, how much of the edge length is a border between tones, the step across it, the fold."""
import numpy as np, math
from osrskit.asset import game
from osrskit.colour import split
from collections import Counter, defaultdict
g=game()
for i in (2788,1265,2693,1262,5816,12986,115,4145,2207,14859,14860,12464,11778,6503,2847,6604):
    m=g.body(i); s=m.solid(); F=m.F[s]; C=np.array(m.C)[s]; V=m.V*[1,-1,1]; T=V[F].astype(float); n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); A=np.linalg.norm(n,axis=1)/2; n=n/np.maximum(1e-9,np.linalg.norm(n,axis=1))[:,None]
    H,S,L=split(C); w=Counter()
    for c,a in zip(C,A): w[c]+=a
    # biggest family by hue/sat
    best=max(w,key=lambda c: sum(a for d,a in w.items() if abs(int(split(d)[0])-int(split(c)[0]))<=2 and abs(int(split(d)[1])-int(split(c)[1]))<=1)); h0,s0,_=split(best)
    fam=(abs(H.astype(int)-int(h0))<=2)&(abs(S.astype(int)-int(s0))<=1); fam&=~((L<8)|(A==0)); mid=T.mean(1); a=A[fam]; y=mid[fam,1]; l=L[fam].astype(float); r=np.corrcoef(y,l)[0,1] if len(set(l))>1 else 0
    tones={int(t):a[l==t].sum()/a.sum() for t in set(l)}; tones={k:round(v,2) for k,v in sorted(tones.items(),key=lambda t:-t[1]) if v>.03}
    E=defaultdict(list); 
    for k,f in enumerate(F):
        for p,q in ((0,1),(1,2),(2,0)): E[tuple(sorted((int(f[p]),int(f[q]))))].append(k)
    steep=[];step=[];tot=0;brd=0; fold=[]
    for (p,q),ks in E.items():
        if len(ks)!=2 or not(fam[ks[0]] and fam[ks[1]]): continue
        d=V[q]-V[p]; ln=np.linalg.norm(d); tot+=ln; fold.append((math.degrees(math.acos(max(-1,min(1,n[ks[0]]@n[ks[1]])))),ln))
        if C[ks[0]]!=C[ks[1]]: brd+=ln; step.append((abs(int(L[ks[0]])-int(L[ks[1]])),ln)); steep.append((abs(d[1])/max(1e-9,ln),ln))
    wm=lambda x: (lambda x,w: float(x[np.searchsorted(np.cumsum(w),w.sum()/2)]))(*[np.array(z) for z in zip(*sorted(x))]) if x else 0
    size=np.ptp(V[np.unique(F)],0); face=np.sqrt(2*np.median(a))
    print(i,g.npc(i)['name'][:18].ljust(18),'faces',int(fam.sum()),'share %.0f%%'%(100*A[fam].sum()/A.sum()),'tones',tones,'up-light r %.2f'%r,'borders %.0f%% of edges'%(100*brd/max(1,tot)),'step',wm(step),'steep %.2f'%wm(steep),'fold',round(wm(fold)),'face/height %.3f'%(face/size[1]))
