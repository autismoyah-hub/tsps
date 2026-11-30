import numpy as np,trimesh
from ai3d_crisp_osrs import *
for name in ['apose-body','glaive','buckler']:
    d=np.load(HERE/'work'/f'{name}-dense.npz');V,F=d['V'],d['F']
    m=trimesh.Trimesh(V,F,process=False)
    print(name,'winding consistent',m.is_winding_consistent,'watertight',m.is_watertight,'volume',m.volume)
    # per shell volume sign
    lab=N5repair._shell_labels(F,len(V))
    for s in np.unique(lab):
        sub=trimesh.Trimesh(V,F[lab==s],process=False);print('  shell',s,(lab==s).sum(),round(sub.volume,6),sub.is_winding_consistent)
