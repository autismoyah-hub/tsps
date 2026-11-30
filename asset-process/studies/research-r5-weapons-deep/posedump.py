"""Dump client-posed meshes (pose-lens.exe PACK_FIT_DIR hook, read-only use) for weapons in a sequence. UNTESTED tooling."""
import sys,os,json,subprocess,tempfile
from pathlib import Path
import numpy as np
R5=Path(__file__).resolve().parent
B=R5.parent
sys.path[:0]=[str(B/'hd-original-astrolabe-pack'),str(B.parent/'tools')]
from review import CACHE,EX
import osrscache as oc

def dump(entries,seq,frames,tmpdir=None):
    """entries: list of pose specs. returns {k:{frame:(V,F)}}; frames may be ['bind']."""
    with tempfile.TemporaryDirectory(dir=R5/'work') as tmp:
        root=Path(tmp)
        action=['frames=bind'] if frames==['bind'] else [f'seq={seq}','frames='+','.join(map(str,frames))]
        p=subprocess.run([EX,CACHE,root/'p.bmp',*action,'cell=16x16','zoom=984',*entries],capture_output=True,text=True,
                         env={**os.environ,'PACK_FOCAL':'256','PACK_FIT_DIR':tmp})
        assert p.returncode==0,p.stderr
        assert 'NOT APPLIED' not in p.stdout and 'WARNING' not in p.stdout,p.stdout
        out={}
        for k in range(len(entries)):
            out[k]={}
            for i,f in enumerate(frames):
                fi=0 if f=='bind' else i
                v,fc=json.loads((root/f'{k}-{fi}.json').read_text())
                out[k][f]=(np.array(v,float),np.array(fc,int))
        return out

def locate(Vp,Fp,model):
    """Find the weapon's faces inside the posed merged mesh by edge-length fingerprint. returns slice start."""
    bind=np.array(model['vertices'],float)[np.array(model['faces'])]
    nf=len(bind)
    L=np.linalg.norm(bind[:,1]-bind[:,0],axis=1)
    mesh=Vp[Fp]
    best=None
    for s in range(0,len(mesh)-nf+1):
        a=mesh[s:s+nf]
        r=np.median(np.abs(np.linalg.norm(a[:,1]-a[:,0],axis=1)-L))
        if best is None or r<best[1]: best=(s,r)
        if r<1.5: break
    return best
