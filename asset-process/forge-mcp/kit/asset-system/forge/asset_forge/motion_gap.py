"""Propose a reversible bridge for a lost marker in an original capture."""
import json
from pathlib import Path
import numpy as np


def _fit(x,j,lo,hi,count):
    n=len(x)
    valid=np.r_[0:lo,hi:n]
    d=np.linalg.norm(x[valid]-x[valid,j,None],axis=2)
    scale=max(1,float(np.linalg.norm(np.ptp(x[0],axis=0))))
    cost=np.std(d,axis=0)+.006*d.mean(axis=0)
    cost[j]=np.inf
    peers=np.argsort(cost)[:min(count,len(cost)-1)]
    reference=x[valid][:,peers]
    centre=reference.mean(axis=1)
    source=reference-centre[:,None]
    target=x[lo:hi,peers]
    avg=target.mean(axis=1)
    target=target-avg[:,None]
    disp=x[valid,j]-centre
    # Use a small set of independent reference poses and both neighbours.
    slots=np.unique(np.r_[np.linspace(0,len(valid)-1,min(10,len(valid)),dtype=int),lo-1,lo])
    a=source[slots]
    u,s,v=np.linalg.svd(np.einsum('mki,nkj->mnij',a,target))
    flip=np.linalg.det(u@v)<0
    u[:,:,:,-1]*=np.where(flip,-1,1)[:,:,None]
    rotation=u@v
    predictions=np.einsum('mi,mnij->mnj',disp[slots],rotation)+avg[None]
    residual=np.linalg.norm(np.einsum('mki,mnij->mnkj',a,rotation)-target[None],axis=3)
    consensus=np.median(predictions,axis=0)
    scatter=np.linalg.norm(predictions-consensus,axis=2)
    bad=np.median(residual,axis=(0,2))+np.median(scatter,axis=0)
    return consensus,dict(neighbours=list(map(int,peers)),residual=float(bad.max()),scale=scale,
                          spatial_rank=float(np.median(s[:,:,1]/np.maximum(1.e-8,s[:,:,0]))))


def restore(track,marker,window):
    if not isinstance(track,list) or not 7<=len(track)<=400 or any(
            not isinstance(f,list) or not 4<=len(f)<=128 or len(f)!=len(track[0]) for f in track):
        raise ValueError("Supply 7 to 400 frames with the same 4 to 128 markers")
    lo,hi=window
    if type(lo)is not int or type(hi)is not int or not 3<=lo<hi<=len(track)-3:
        raise ValueError("Give a half-open gap and three or more observations per side")
    if type(marker)is not int or not 0<=marker<len(track[0]):
        raise ValueError("Select a marker index")
    points=np.array([[([np.nan]*3 if v is None else v)for v in frame]for frame in track],float)
    if (points.ndim!=3 or points.shape[-1]!=3 or not 4<=points.shape[1]<=128 or len(points)>400 or
        any(frame[marker] is not None for frame in track[lo:hi])):
        raise ValueError("Supply complete XYZ observations with one null marker in the selected interval")
    points[lo:hi,marker]=0
    if not np.isfinite(points).all() or np.abs(points).max()>1.e6:raise ValueError("Invalid observation")
    length=min(hi-lo,lo-2,len(track)-hi-2)
    def bridge(a,b,k):
        if k==0:
            return np.linspace(points[a-1,marker],points[b,marker],b-a+2)[1:-1],{}
        return _fit(points,marker,a,b,k)
    checks={}
    for k in (0,5,10,20):
        errs=[]
        for a,b in ((lo-length-1,lo-1),(hi+1,hi+length+1)):
            # Cross-validate on the intact samples only.
            data=points[:lo] if b<lo else points[hi:]
            if a>=hi:a,b=a-hi,b-hi
            inferred=(_fit(data,marker,a,b,k)[0]if k else np.linspace(data[a-1,marker],data[b,marker],length+2)[1:-1])
            errs.extend(np.linalg.norm(inferred-data[a:b,marker],axis=1))
        checks[k]=float(np.mean(errs))
    k=min(checks,key=checks.get)
    prediction,report=bridge(lo,hi,k)
    linear,_=bridge(lo,hi,0)
    rejected=False
    if k and max(report['residual'],checks[k])>.02*report['scale']:
        prediction,_=bridge(lo,hi,0)
        rejected=True
        k=0
    points[lo:hi,marker]=prediction
    return dict(track=points.tolist(),choice=k,backtest=checks,rejected_fit=rejected,
                linear_alternative=linear.tolist(),window=[lo,hi],marker=marker,**report)


def recover_marker(input_file,out_file):
    info=json.loads(Path(input_file).read_bytes())
    result=restore(**info)
    out=Path(out_file)
    out.parent.mkdir(exist_ok=True,parents=True)
    with out.open('x',encoding='utf8') as f:
        json.dump(result,f,allow_nan=False)
    return dict(ok=True,report=str(out_file),choice=result['choice'],rejected_fit=result['rejected_fit'],
                scope="Provisional bridge in original XYZ observations. Zero neighbours means linear. Check motion and independent controls before keying.")
