import sys,numpy as np
from osrskit import gear as G
from collections import Counter,defaultdict
R=[4093,24294,20520,6924,26245,21024,20137,10340,27432,26854,27477,4714,428]
def nr(P,F): n=np.cross(P[F[:,2]]-P[F[:,0]],P[F[:,1]]-P[F[:,0]]); a=np.linalg.norm(n,axis=1); return n/np.maximum(a,1e-9)[:,None],a/2
for i in R:
  for sx in 'm':
    m=G.worn(i,sx); P=G.up(m.V); F=m.F; n,a=nr(P,F); c=P[F].mean(1); pr=np.array(m.d['priorities'] or [m.d['priority']]*len(F))
    axis=c*[1,0,1]-[0,0,0]; inward=(n*axis).sum(1)<0; key=[frozenset(map(tuple,P[f].tolist())) for f in F]; k=Counter(key); tw=np.array([k[q]>1 for q in key])
    hem=P[:,1].min(); print(f"\n{i} {G.item(i)['name']}: {len(F)} faces, hem {hem:.0f}, two-sided {tw.sum()}, inward {inward.sum()} (pri {dict(Counter(pr[inward]))}), median edge {np.median(np.linalg.norm(P[F[:,0]]-P[F[:,1]],axis=1)):.0f}, longest {max(np.linalg.norm(P[F[:,x]]-P[F[:,y]],axis=1).max() for x,y in((0,1),(1,2),(2,0))):.0f}")
    for p in sorted(set(pr)): q=pr==p; print(f"   pri {p}: {q.sum()} faces up {P[F[q]][:,:,1].min():.0f}..{P[F[q]][:,:,1].max():.0f} inward {inward[q].sum()} facing down {(n[q][:,1]<-.7).sum()} up {(n[q][:,1]>.7).sum()} z {c[q][:,2].min():.0f}..{c[q][:,2].max():.0f}")
    print('   labels (count, up range, |x| range):',' '.join(f"{l}:{(m.L==l).sum()}[{P[m.L==l][:,1].min():.0f}..{P[m.L==l][:,1].max():.0f}]" for l in sorted(set(m.L.tolist()))))
