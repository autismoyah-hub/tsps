"""Part A fix candidates: roll a COPY of Caldera (render/weapon-caldera-bow-final/male-worn.bin, read-only) about its
own long axis through the grip so the bow plane matches the Jagex bow plane. Writes only into research-r5-weapons-deep.
UNTESTED (owner has not judged)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys,json,os,subprocess,tempfile
from pathlib import Path
import numpy as np
R5=Path(__file__).resolve().parent
sys.path[:0]=[str(R5),str(R5.parent/'research-items'),str(R5.parent/'hd-original-astrolabe-pack'),_AP.fix(r'<ROOT>\tools'),str(R5.parent/'research-weapons-craft')]
import itemlib as L
import wlib as W
from posedump import dump
from fit import cross_edges
from autopsy import analyse, CAL
OUT=R5/'models'; OUT.mkdir(exist_ok=True)
GRIP=np.array([-31.0,96.5])          # world (x, y_up) of the Caldera grip line (z axis)

def tip_roll():
    V=W.arrays(W.from_bin(CAL))['V']; z=V[:,2]
    tips=V[(z<z.min()+12)|(z>z.max()-12)].mean(0)
    d=tips[:2]-GRIP
    return float(np.degrees(np.arctan2(d[0],d[1])))   # angle that brings tips onto x = grip x, above the grip

def rolled(deg,path):
    m=L.load_bin(CAL)
    V=m['V'].astype(float)*[1,-1,1]                   # world
    a=np.radians(deg); c,s=np.cos(a),np.sin(a)
    x,y=V[:,0]-GRIP[0],V[:,1]-GRIP[1]
    V[:,0]=GRIP[0]+c*x-s*y; V[:,1]=GRIP[1]+s*x+c*y
    Vc=np.rint(V*[1,-1,1]).astype(int)
    L.save_bin(path,m,V=Vc)
    return path

def crossings(path,seqs=((808,12),(819,8),(824,8),(426,10))):
    m=W.from_bin(path); nf=len(m['faces'])
    out={}
    for seq,n in seqs:
        d=dump([f'model:{path}@weapon'],seq,list(range(n)))
        per=[]
        for f in range(n):
            V,F=d[0][f]; mesh=V[F]; a,b=mesh[:nf],mesh[nf:]
            i,j=np.where(((a.max(1)[:,None]>=b.min(1))&(a.min(1)[:,None]<=b.max(1))).all(2))
            h=cross_edges(a[i],b[j])|cross_edges(b[j],a[i])
            per.append(int(len(np.unique(i[h]))))
        out[seq]=per
    return out

if __name__=='__main__':
    full=tip_roll(); print('full alignment roll',round(full,1))
    cands={'Caldera before':CAL}
    for deg in [round(full/2),round(full),round(full*1.2)]:
        cands[f'Caldera roll{deg:d}']=rolled(deg,OUT/f'caldera-roll{abs(deg)}{"n" if deg<0 else "p"}-male-worn.bin')
    rep={}
    models=[(k,W.from_bin(p)) for k,p in cands.items()]
    res=analyse([f'model:{p}@weapon' for p in cands.values()],models)
    for k,p in cands.items():
        rows=res[k]
        cr=crossings(p)
        rep[k]=dict(path=str(p),cos_bulge_away=[r['cos_bulge_archer'] for r in rows],
                    cos_string_toward=[r['cos_string_archer'] for r in rows],crossing_faces=cr)
        print(k,'bulge',rep[k]['cos_bulge_away'],'\n   string',rep[k]['cos_string_toward'],'\n   crossings',cr)
    (R5/'data/fix-candidates.json').write_text(json.dumps(dict(full_roll=full,cands=rep),indent=1))

def string_shift(src,dx_world,path,dy_world=0):
    """Move only the string prism's 8 end-ring vertices (string tag = hue 7 sat 6, verts not shared with the nock
    sockets' tip rings) by dx in world x. Sockets stretch to meet them."""
    m=L.load_bin(src); A=W.arrays(W.from_bin(src))
    sf=A['F'][(A['h']==7)&(A['s']==6)]
    vi=np.unique(sf)
    other=np.unique(A['F'][~((A['h']==7)&(A['s']==6))])
    ring=np.setdiff1d(vi,other)
    V=m['V'].copy(); V[ring,0]+=int(dx_world); V[ring,1]-=int(dy_world)
    L.save_bin(path,m,V=V)
    return path,ring
