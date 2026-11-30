"""Part A: Caldera rear-fire autopsy numbers. Posed by the client (pose-lens PACK_FIT_DIR). UNTESTED."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys,json
from pathlib import Path
import numpy as np
R5=Path(__file__).resolve().parent
sys.path[:0]=[str(R5),_AP.fix(r'<ROOT>\tools'),_AP.fix(r'<ROOT>\studies\research-weapons-craft')]
from posedump import dump,locate
import wlib as W
CAL=Path(_AP.fix(r'<ROOT>\render\weapon-caldera-bow-final\male-worn.bin'))

def bind_marks(V,string_idx=None):
    """bind (client coords y down) -> grip (mid of z), tips mean, string mid (if any). V client coords."""
    z=V[:,2]
    tips=V[(z<z.min()+12)|(z>z.max()-12)].mean(0)
    grip=V[np.abs(z-np.median(z))<8].mean(0)
    out=dict(grip=grip,tips=tips)
    if string_idx is not None: out['string']=V[string_idx].mean(0)
    return out

def analyse(entries,models,seq=426,frames=range(10),extra=None):
    frames=list(frames)
    d=dump(entries,seq,frames)
    res={}
    for k,(name,m) in enumerate(models):
        Vb=np.array(m['vertices'],float); Fb=np.array(m['faces'])
        nf=len(Fb)
        A=W.arrays(m)
        sidx=None
        if name.startswith('Caldera'):
            sidx=np.unique(Fb[(A['h']==7)&(A['s']==6)])
        marks=bind_marks(Vb,sidx)
        rows=[]
        for f in frames:
            Vp,Fp=d[k][f]
            s,r=locate(Vp,Fp,m); assert s==0 and r<2,(name,f,s,r)
            wtri=Vp[Fp[:nf]]; btri=Vp[Fp[nf:]]
            bind=Vb[Fb]
            T=np.linalg.lstsq(np.c_[bind.reshape(-1,3),np.ones(nf*3)],wtri.reshape(-1,3),rcond=None)[0]
            P=lambda p:np.r_[p,1]@T
            body=btri.reshape(-1,3)
            torso=body.mean(0)
            g=P(marks['grip']); t=P(marks['tips'])
            # long axis posed
            ends=[P(Vb[np.argmin(Vb[:,2])]),P(Vb[np.argmax(Vb[:,2])])]
            ax=(ends[1]-ends[0]); ax/=np.linalg.norm(ax)
            bulge=g-t; bulge-=ax*(bulge@ax)
            toA=torso-g; toA-=ax*(toA@ax)
            # client coords: y down. Convert to world (y up) for reporting
            fl=np.array([1,-1,1])
            row=dict(frame=f,grip=(g*fl).round(1).tolist(),tips=(t*fl).round(1).tolist(),
                     axis=(ax*fl).round(3).tolist(),
                     bulge_dir=((bulge/np.linalg.norm(bulge))*fl).round(3).tolist(),
                     archer_dir=((toA/np.linalg.norm(toA))*fl).round(3).tolist(),
                     cos_bulge_archer=float(round(-(bulge@toA)/np.linalg.norm(bulge)/np.linalg.norm(toA),3)))
            if 'string' in marks:
                sp=P(marks['string']); sv=sp-g; sv-=ax*(sv@ax)
                row['string_off']=float(round(np.linalg.norm(sv),1))
                row['cos_string_archer']=float(round((sv@toA)/np.linalg.norm(sv)/np.linalg.norm(toA),3))
            # shooting plane: bow plane normal vs facing (-z world). plane = span(ax, bulge)
            n=np.cross(ax,bulge); n/=np.linalg.norm(n)
            row['plane_normal']=(n*fl).round(3).tolist()
            rows.append(row)
        res[name]=rows
    return res

if __name__=='__main__':
    models=[('Caldera',W.from_bin(CAL)),('Twisted bow 20997',W.worn(20997)),('Bowfa 25865',W.worn(25865)),('Venator 27610',W.worn(27610))]
    entries=[f'model:{CAL}@weapon','item:20997','item:25865','item:27610']
    res=analyse(entries,models)
    (R5/'data').mkdir(exist_ok=True)
    (R5/'data/autopsy-before.json').write_text(json.dumps(res,indent=1))
    for name,rows in res.items():
        print(name)
        for r in rows:
            print('  f%d grip %s axis %s bulge %s archer %s cos(bulge away from archer) %+.2f plane-n %s %s'%(r['frame'],r['grip'],r['axis'],r['bulge_dir'],r['archer_dir'],r['cos_bulge_archer'],r['plane_normal'],
                  ('string cos %+.2f off %.0f'%(r['cos_string_archer'],r['string_off'])) if 'string_off' in r else ''))
