import sys,time,numpy as np
from ai3d_crisp_osrs import *
import crispqem
W=HERE/'work';name=sys.argv[1];target=int(sys.argv[2]);share=float(sys.argv[3]) if len(sys.argv)>3 else .45
d=np.load(W/f'{name}-dense.npz');V,F=d['V'],d['F'];lab=np.load(W/f'{name}-seg.npz')['LAB']
log('dense',sawtooth(V,F,lab))
Vf,info=fair_boundaries(V,F,lab,iters=10,step=0.5);log('faired',sawtooth(Vf,F,lab))
t=time.time();Vo,Fo,Lo,qi=crispqem.decimate(Vf,F,lab,target,seam_share=share);fm=qi.pop('fixed_mask');log('qem s',round(time.time()-t),qi,lib.topo(Vo,Fo))
log('low',sawtooth(Vo,Fo,Lo))
np.savez(W/f'{name}-testlow.npz',V=Vo,F=Fo,L=Lo)
