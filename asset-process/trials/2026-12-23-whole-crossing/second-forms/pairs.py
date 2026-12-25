"""every name that several creatures of three tiles and more share, whose models are not the same: what share of the drawn surface is the same shape, and of that the same paint"""
import numpy as np, sys, json
from collections import defaultdict
from osrskit.asset import game
g=game(); N=defaultdict(list)
for i,d in (g.npcs().items() if hasattr(g.npcs(),'items') else enumerate(g.npcs())):
    if not d or (d.get('size') or 1)<3 or not d.get('models') or d['name'] in (None,'null',''): continue
    N[d['name'].split(' (')[0]].append((i,d))
def faces(i):
    m=g.body(i); F=m.F[m.drawn()]; V=m.V; C=m.C[m.drawn()]; a=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)
    return {tuple(sorted(tuple(int(x) for x in V[k]) for k in f)):(int(c),float(x)) for f,c,x in zip(F,C,a)}
for n,L in sorted(N.items()):
    seen={}
    for i,d in L:
        k=(tuple(d['models']),tuple(map(tuple,d.get('recolour') or d.get('colours') or [])) if isinstance((d.get('recolour') or d.get('colours') or [None])[0],(list,tuple)) else str(d.get('recolour') or d.get('colours')),d['ambient'],d['contrast']); seen.setdefault(k,i)
    I=list(seen.values())
    if len(I)<2: continue
    try:
        A=faces(I[0]); t=sum(x for _,x in A.values()); out=[]
        for j in I[1:6]:
            B=faces(j); u=sum(x for _,x in B.values()); s=[k for k in B if k in A]; w=sum(B[k][1] for k in s); p=sum(B[k][1] for k in s if B[k][0]==A[k][0]); out.append(f"{j}: shape {w/max(u,1):.0%} paint {p/max(u,1):.0%}")
        print(n,I[0],len(A),'|','; '.join(out),flush=True)
    except Exception as e: print(n,'?',e)
