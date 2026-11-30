import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys
sys.path[:0]=[_AP.fix(r'<ROOT>/tools')]
import osrscache as OC, numpy as np
for p in [r'../w3-boss-ignithrax-stage3-v3/v3N.bin',r'../w3-boss-valkyrion-stage3/G.bin',r'../w3-boss-charybdon-stage3-v2/v2.bin']:
    m=OC.decode_model(open(p,'rb').read())
    v=np.array(m['vertices']);print(p,len(v),len(m['faces']),v.min(0),v.max(0),[k for k in m if m[k] is not None][:30])
    f=np.array(m['faces']);c=v[f].mean(1)
    print(' render_types',None if m['render_types'] is None else set(m['render_types']),'prio',m.get('priority'),None if m['priorities'] is None else set(m['priorities']))
