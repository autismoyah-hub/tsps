"""Calibration: colour count, face count, lightness/saturation distribution and colour-seam sawtooth of real Jagex
bosses (local rev-239 cache, read-only, not committed) vs the N7 baseline."""
import sys,json,numpy as np
from pathlib import Path
from ai3d_crisp_osrs import *
sys.path[:0]=[str(B/x) for x in ('research-jagex-craft','research-boss-motion-v2','research-animation','research-clean')]
import inscene_boss as I
sys.path.insert(0,str(B.parent/'tools'));import osrscache as OC
def stats(V,F,col,name):
    V=np.asarray(V,float);F=np.asarray(F);col=np.asarray(col)
    h,s,l=(col>>10)&63,(col>>7)&7,col&127
    c,n,a=face_geom(V,F);w=a/a.sum()
    _,lab=np.unique(col,return_inverse=True)
    st=sawtooth(V,F,lab)
    return dict(name=name,tris=int(len(F)),colours=int(len(np.unique(col))),L_p10_50_90=np.percentile(l,[10,50,90]).tolist(),
                L_le12_area=float(w[l<=12].sum()),sat_mean=float((w*s).sum()),**st)
out=[]
for npc in [12821,14176,7541,12223,8615]:
    try:
        d=I.Q.L.npc_def(npc);ms=[OC.model(m) for m in d['models']]
    except Exception as e:
        print(npc,'skip',e);continue
    V=[];F=[];C=[]
    for m in ms:
        F+=[[a+len(V) for a in f] for f in m['faces']];C+=list(m['colors']);V+=list(m['vertices'])
    # recolours of the npc def
    C=np.array(C)
    for a,b in zip(d.get('recol_s',d.get('recolor_src',[])) or [],d.get('recol_d',d.get('recolor_dst',[])) or []):C[C==a]=b
    out.append(stats(V,F,C,f"{d['name']} ({npc})"))
B2=B/'w3-boss-valkyrion-ai-n7';sys.path.insert(0,str(B/'research-bosses'));import bonecodec as BC
for tag,p in [('N7 baseline',B2/'valkyrion.bin'),('N9',B/'w3-boss-valkyrion-n9-hybrid'/'valkyrion.bin')]:
    m=BC.decode_model(p.read_bytes());out.append(stats(m['vertices'],m['faces'],m['colors'],tag))
for o in out:print(json.dumps(o))
(HERE/'calib-real.json').write_text(json.dumps(out,indent=1))
