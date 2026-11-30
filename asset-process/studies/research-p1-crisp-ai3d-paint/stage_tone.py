import sys,numpy as np
from ai3d_crisp_osrs import *
import os,importlib
K=importlib.import_module(os.environ.get('P1_CONFIG','valkyrion_config'))
W=Path(os.environ.get('P1_WORK',HERE/'work'))
for name in K.PARTS:
    if len(sys.argv)>1 and name not in sys.argv[1:]:continue
    d=np.load(W/f'{name}-dense.npz');V,F=d['V'],d['F'];ft=np.load(W/f'{name}-feat.npz');lab=np.load(W/f'{name}-seg.npz')['LAB']
    c,n,a=face_geom(V,F);ao=ft['AO'][F].mean(1);k1=ft['K1'][F].mean(1);k2=ft['K2'][F].mean(1)
    mats=K.PARTS[name]['materials'];tone=np.zeros(len(F),int);ma=a.sum()/len(F)
    fa,fb,_,_=face_adjacency(F)
    for i,m in enumerate(mats):
        sel=np.flatnonzero(lab==i);r=K.tone_field(name,m,c[sel],n[sel],ao[sel],k1[sel],k2[sel])
        if r is None or len(sel)<50:continue
        T,s=r
        # diffuse the field inside the material (area-weighted face-graph smoothing) so steps form broad clean regions
        full=np.zeros(len(F));full[sel]=s;inm=lab==i
        ok=inm[fa]&inm[fb];A=coo_matrix((np.ones(ok.sum()*2),(np.r_[fa[ok],fb[ok]],np.r_[fb[ok],fa[ok]])),shape=(len(F),len(F))).tocsr()
        deg=np.asarray(A.sum(1)).ravel()
        for _ in range(12):full=np.where(inm,(full+A@full)/(1+deg),0)
        s=full[sel];cuts=np.quantile(s,K.tone_splits(name,m));cen=np.r_[s.min(),cuts,s.max()];mid=(cen[:-1]+cen[1:])/2
        spread=np.diff(cen).mean()+1e-9
        U=np.abs(s[:,None]-mid[None,:])/spread*2.0
        Fs=F[sel];used=np.unique(Fs);Vs=V[used];Fs=np.searchsorted(used,Fs)
        t=mrf_segment(Vs,Fs,U,lam=1.8,crease_deg=30,crease_w=0.4,iters=25)
        t=island_cleanup(Vs,Fs,t,T,min_area=ma*60)
        tone[sel]=t
        log(name,m,'tone areas',np.bincount(t,minlength=T)/len(t))
    L=lab*8+tone
    np.savez(W/f'{name}-tone.npz',TONE=tone,L=L)
    log(name,'labels',len(np.unique(L)),sawtooth(V,F,L))
