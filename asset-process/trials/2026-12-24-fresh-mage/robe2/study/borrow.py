import sys,numpy as np
from osrskit import gear as G
from osrskit.asset import read_clip
R=[4093,24294,20520,6924,26245,21024,20137,10340,27432,26854,27477,4714,428]; Q=[813,819,1205,824,1210,711,1979,1167]
def fig(i,L=None,sx='m'):
    m=G.worn(i,sx); 
    if L is not None: m.d['vertex_skins']=[int(x) for x in L]
    return G.figure({7:(m,[])},sx)
def poses(M,own):
    v=np.unique(M.F[own=='legs']); out=[]
    for q in Q:
        c=read_clip(q); n=len(c['frames'])
        for k in sorted({round(x*(n-1)/5) for x in range(6)}): out.append(G.up(M.posed(*c['frames'][k]))[v])
    return np.array(out),v
def near(P,B,LB,w=(1,1.3,1),side=True):
    D=(((P[:,None]-B[None])*w)**2).sum(2)
    if side: D=D+1e6*((P[:,None,0]*B[None,:,0])<0)
    return LB[D.argmin(1)]
real={i:(G.up(G.worn(i).V),G.worn(i).L) for i in R}
base={}
for i in R: base[i]=poses(*fig(i))
gaps={}
print('mean / 95% / worst distance in units between a robe moved by its own labels and by those borrowed (rows: robe; columns: lender)'); print('       ',' '.join(f'{j:>12}' for j in (428,4093,26245,6924,24294,20137)))
for i in R:
    s=f'{i:6d} '
    for j in (428,4093,26245,6924,24294,20137):
        L=near(real[i][0],*real[j]); p,v=poses(*fig(i,L)); 
        if p.shape!=base[i][0].shape: s+=' shape'; continue
        d=np.linalg.norm(p-base[i][0],axis=2); s+=f' {d.mean():4.1f}/{np.percentile(d,95):3.0f}/{d.max():3.0f}'
    print(s, G.item(i)['name'])
