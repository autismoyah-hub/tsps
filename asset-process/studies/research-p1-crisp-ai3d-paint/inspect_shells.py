import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys,numpy as np,trimesh
from pathlib import Path
sys.path.insert(0,_AP.fix(r'<ROOT>/studies/research-npc-n5-ai3d-to-osrs'))
import repair,n5lib as lib
R=Path(_AP.fix(r'<ROOT>/studies/research-ai3d-hybrid-ab/raw-n7'))
for name in ['apose-body','glaive','buckler']:
    m=trimesh.load(R/f'valkyrion-{name}-trellis2.glb',force='mesh',process=False)
    v=m.vertices[:,[0,2,1]]*[1,-1,1];f=m.faces
    vu,ids=np.unique(v.round(5),axis=0,return_inverse=True);ids=ids.reshape(-1);fu=ids[f]
    lab=repair._shell_labels(fu,len(vu));bc=np.bincount(lab)
    for s in np.argsort(-bc)[:8]:
        p=vu[np.unique(fu[lab==s])];print(name,s,bc[s],'min',p.min(0).round(3),'max',p.max(0).round(3))
    h=np.load(Path(_AP.fix(r'<ROOT>/builds/w3-boss-valkyrion-ai-n7'))/f'{name}-high.npz');print(' high',len(h['V']),len(h['F']),lib.topo(h['V'],h['F']))
