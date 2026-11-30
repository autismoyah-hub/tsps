"""buckler: closed exterior skin = voxel close/fill (topology only) -> Blender collapse to ~60k -> every vertex projected
onto the stripped TRUE exterior (so the voxel dilation leaves no bloat) -> colours from the nearest exterior face."""
import numpy as np
from ai3d_crisp_osrs import *
W=HERE/'work';RAW=B/'research-ai3d-hybrid-ab'/'raw-n7'
ext=dict(np.load(W/'buckler-dense-open.npz'))  # stripped open exterior (truth surface + colours)
V,F,C,M,rl=load_dense(RAW/'valkyrion-buckler-trellis2.glb',shells_min_faces=800,do_repair=False)
v,f=voxel_closed_shell(V,F,pitch=0.004,dil=2.1);log('voxel shell',len(v),len(f))
v,f=blender_decimate(v,f,60000,W);log('decimated',len(v),len(f),lib.topo(v,f))
proj=SurfaceProjector(ext['V'],ext['F']);p,_=proj(v,return_face=True)
log('voxel skin offset from true exterior, game units after x0.263 mount: median/p95',np.percentile(np.linalg.norm(p-v,axis=1),[50,95])*462*.263)
# skin stays on the voxel surface (projection folded it); colours come from the nearest TRUE exterior face
v,f,_,rl2=N5repair.repair(v,f,min_faces=50);log('nm repair',rl2)
f2,fl=orient_outward(v,f);v2=v;_,fi=proj(v2[f2].mean(1),return_face=True)
log('closed buckler',lib.topo(v2,f2))
np.savez(W/'buckler-dense.npz',V=v2,F=f2,C=ext['C'][fi],M=ext['M'][fi],CAP=np.zeros(len(f2),bool))

