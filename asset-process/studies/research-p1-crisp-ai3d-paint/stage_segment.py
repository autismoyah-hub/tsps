import sys,numpy as np
from PIL import Image
from ai3d_crisp_osrs import *
import os,importlib
K=importlib.import_module(os.environ.get('P1_CONFIG','valkyrion_config'))
W=Path(os.environ.get('P1_WORK',HERE/'work'))
VIS=np.array([[.30,.32,.35],[.85,.65,.25],[.75,.75,.80],[1,.6,.1],[.55,.05,.07],[0,0,0],[.35,.15,.10],[.15,.15,.18],[.5,.4,.6]])
tiles=[]
for name in K.PARTS:
    if len(sys.argv)>1 and name not in sys.argv[1:]:continue
    d=np.load(W/f'{name}-dense.npz');V,F,C=d['V'],d['F'],d['C'];ft=np.load(W/f'{name}-feat.npz')
    c,n,a=face_geom(V,F);ao=ft['AO'][F].mean(1);k1=ft['K1'][F].mean(1);k2=ft['K2'][F].mean(1)
    U=K.unary(name,c,n,srgb_lab(C),ao,k1,k2);mats=K.PARTS[name]['materials']
    lab=mrf_segment(V,F,U,lam=1.4,crease_deg=30,crease_w=0.3,iters=25)
    ma=a.sum()/len(F)
    lab=island_cleanup(V,F,lab,len(mats),min_area=ma*40,keep_small=(mats.index('glow'),) if 'glow' in mats else ())
    if hasattr(K,'post'):
        lab=K.post(name,V,F,c,n,lab,ao,lambda seeds,allowed=None,maxd=np.inf:face_distance(V,F,seeds,allowed,maxd))
        rule=lab.copy()
        # second MRF pass: rule output as a soft prior, hard spatial exclusions kept -> smooth rule-made boundaries
        U2=np.where(U>=49,50.0,0.0)+1.6*(1-np.eye(len(mats))[lab]);U2[np.arange(len(F)),lab]=np.minimum(U2[np.arange(len(F)),lab],0)
        lab=mrf_segment(V,F,U2,lam=1.4,crease_deg=30,crease_w=0.3,iters=20,init=lab)
        lab=island_cleanup(V,F,lab,len(mats),min_area=ma*40,keep_small=tuple(mats.index(m) for m in ('glow','visor') if m in mats))
        if 'visor' in mats:lab[rule==mats.index('visor')]=mats.index('visor')   # thin slit walls are kept as the rule drew them
    g=np.array([K.MAT[m] for m in mats])[lab]
    np.savez(W/f'{name}-seg.npz',LAB=lab,MAT=g)
    log(name,{m:round(float(a[lab==i].sum()/a.sum()),3) for i,m in enumerate(mats)},seam_metrics(V,F,lab,462))
    for yaw in ([-35,145,90] if name=='apose-body' else [-35,145]):
        tiles.append(lib.raster(V,F,VIS[g],yaw=yaw,pitch=12,size=520,bg=(200,200,200)))
    if name=='apose-body':
        sel=c[:,2]>0.2;FF=F[sel];tiles.append(lib.raster(V,FF,VIS[g[sel]],yaw=-25,pitch=8,size=520,bg=(200,200,200)))
out=Image.new('RGB',(520*4,520*2),'white')
for i,t in enumerate(tiles):out.paste(t,((i%4)*520,(i//4)*520))
out.save(W/'seg-check.png')
