"""dense (faired) -> hard seam-locked crisp QEM -> normal-coherence relaxation.  usage: stage_reduce.py PART BUDGET TAG"""
import sys,time,json,numpy as np
from ai3d_crisp_osrs import *
import crispqem,os
W=Path(os.environ.get('P1_WORK',HERE/'work'));name,target,tag=sys.argv[1],int(sys.argv[2]),sys.argv[3]
d=np.load(W/f'{name}-dense.npz');V,F=d['V'],d['F'];L=np.load(W/f'{name}-tone.npz')['L']
rep=dict(part=name,target=target,dense_faces=len(F),dense_sawtooth=sawtooth(V,F,L))
Vf,info=fair_boundaries(V,F,L,iters=10,step=0.5);rep['faired_sawtooth']=sawtooth(Vf,F,L)
t=time.time();Vo,Fo,Lo,qi=crispqem.decimate(Vf,F,L,target,seam_share=0.45);fm=qi.pop('fixed_mask');rep['qem']=qi;rep['qem_seconds']=round(time.time()-t)
rep['low_sawtooth_before_relax']=sawtooth(Vo,Fo,Lo)
Vr=relax_interior(Vo,Fo,Lo,V,F,iters=6,step=0.35)
rep['low_sawtooth']=sawtooth(Vr,Fo,Lo);rep['topo']=lib.topo(Vr*462,Fo)
np.savez(W/f'{name}-{tag}.npz',V=Vr,F=Fo,L=Lo,Vq=Vo)
(W/f'{name}-{tag}.json').write_text(json.dumps(rep,indent=1,default=float));log(json.dumps(rep,default=float))
