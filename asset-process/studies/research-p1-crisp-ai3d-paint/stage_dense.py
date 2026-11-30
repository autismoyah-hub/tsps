"""stage: raw .glb -> exterior-only dense skin per part (no voxels except mode 'voxel', see below)."""
import os,sys,importlib,numpy as np
from ai3d_crisp_osrs import *
K=importlib.import_module(os.environ.get('P1_CONFIG','valkyrion_config'));W=Path(os.environ.get('P1_WORK',HERE/'work'));W.mkdir(exist_ok=True)
# closed: repair -> hemisphere escape (consistent winding) -> strip inner wall -> cap
# voxel: (hollow masters with big rims, e.g. the buckler) raw -> two-sided escape -> strip (open exterior = colour truth)
#        -> voxel close/fill for TOPOLOGY only -> Blender collapse -> colours from the nearest true exterior face
for name,P in K.PARTS.items():
    if len(sys.argv)>1 and name not in sys.argv[1:]:continue
    mode=P['mode'];glb=B/K.RAW.format(part=name)
    V,F,C,M,rl=load_dense(glb,shells_min_faces=P.get('min_shell',300),do_repair=(mode=='closed'))
    e=bake('esc' if mode=='closed' else 'esc2',V,F,W/f'{name}-esc.npz',maxd=1e-5 if mode=='closed' else 0.0022,nray=96)['ESC']
    Vs,Fs,(Cs,Ms),sl,cap=strip_inner_walls(V,F,[C,M],e,min_esc=1,cap=(mode=='closed'))
    log(name,mode,'stripped',sl,lib.topo(Vs,Fs))
    if mode=='voxel':
        np.savez(W/f'{name}-dense-open.npz',V=Vs,F=Fs,C=Cs,M=Ms)
        v,f=voxel_closed_shell(V,F,pitch=P.get('pitch',0.004),dil=2.1)
        v,f=blender_decimate(v,f,P.get('dense_target',60000),W)
        v,f,_,r2=N5repair.repair(v,f,min_faces=50);f,_=orient_outward(v,f)
        proj=SurfaceProjector(Vs,Fs);p,_=proj(v,return_face=True)
        log(name,'voxel skin offset from true exterior (native units) median/p95',np.percentile(np.linalg.norm(p-v,axis=1),[50,95]))
        _,fi=proj(v[f].mean(1),return_face=True)
        Vs,Fs,Cs,Ms,cap=v,f,Cs[fi],Ms[fi],np.zeros(len(f),bool)
        log(name,'closed voxel skin',lib.topo(Vs,Fs))
    np.savez(W/f'{name}-dense.npz',V=Vs,F=Fs,C=Cs,M=Ms,CAP=cap)
