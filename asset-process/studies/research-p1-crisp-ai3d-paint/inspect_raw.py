import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys,numpy as np,trimesh,json
from pathlib import Path
sys.path.insert(0,_AP.fix(r'<ROOT>/studies/research-npc-n5-ai3d-to-osrs'))
import repair,n5lib as lib
R=Path(_AP.fix(r'<ROOT>/studies/research-ai3d-hybrid-ab/raw-n7'))
for name in ['apose-body','glaive','buckler']:
    sc=trimesh.load(R/f'valkyrion-{name}-trellis2.glb',process=False)
    print(name,type(sc).__name__, [ (k,type(g).__name__,len(g.faces)) for k,g in getattr(sc,'geometry',{}).items()])
    m=trimesh.load(R/f'valkyrion-{name}-trellis2.glb',force='mesh',process=False)
    mat=m.visual.material
    print(' mat',type(mat).__name__,{k:(getattr(mat,k).size if hasattr(getattr(mat,k),'size') else getattr(mat,k)) for k in ['baseColorTexture','metallicRoughnessTexture','normalTexture','emissiveTexture','baseColorFactor','metallicFactor','roughnessFactor'] if hasattr(mat,k)})
    v=m.vertices;f=m.faces
    print(' V',len(v),'F',len(f),'bbox',v.min(0).round(3),v.max(0).round(3))
    vu,ids=np.unique(v.round(5),axis=0,return_inverse=True);fu=ids.reshape(-1)[f] if ids.ndim>1 else ids[f]
    lab=repair._shell_labels(fu,len(vu));bc=np.bincount(lab);print(' welded V',len(vu),'shells',len(bc),'largest',sorted(bc)[-6:])
    print(' topo',lib.topo(vu,fu))
