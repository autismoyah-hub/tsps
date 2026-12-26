"""near looks with a depth buffer and point numbers; bright: paints lifted so dark planes can be read"""
import sys; import os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','scripts')); from facet import *; from osrskit.sculptmesh import _parts,_geom,_pairs
from PIL import ImageFont
def view(V,F,col,out,box=None,turns=((0,8),(90,8)),px=900,num=False,edges=True,lift=1.,only=None,sg=None):
    V=np.asarray(V,float); F=np.asarray(F); col=np.asarray(col,float); 
    if sg is None:
        c,N,a=_geom(V,F); sg=1. if ((c*N).sum(1)*a).sum()>0 else -1.
    mid=(V.max(0)+V.min(0))/2; r=np.ptp(V,0).max()*.55
    if box is not None: mid=np.array(box[:3],float); r=box[3]
    k=px/2/r; W=Image.new('RGB',(len(turns)*px,px)); L=np.array([-.4,.75,-.55])/1.013
    G=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])*sg; G/=np.linalg.norm(G,axis=1,keepdims=True)+1e-9
    for n,(a,b) in enumerate(turns):
        P=sheet.turned(V-mid,a,b); X=(P[:,0]+r)*k; Y=(r-P[:,1])*k; Z=P[:,2]; im=np.full((px,px,3),(92,96,104),np.uint8); zb=np.full((px,px),1e9)
        for i,f in enumerate(F):
            x,y,z=X[f],Y[f],Z[f]; d=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]); N=np.cross(P[f[1]]-P[f[0]],P[f[2]]-P[f[0]])[2]*sg
            if N>=-1e-6 or abs(d)<1e-6: continue
            x0,x1,y0,y1=max(0,int(x.min())),min(px-1,int(x.max())+1),max(0,int(y.min())),min(px-1,int(y.max())+1)
            if x1<x0 or y1<y0: continue
            gx,gy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); u=((gx-x[0])*(y[2]-y[0])-(x[2]-x[0])*(gy-y[0]))/d; v=((x[1]-x[0])*(gy-y[0])-(gx-x[0])*(y[1]-y[0]))/d; w=1-u-v; e=np.minimum(np.minimum(u,v),w); ok=e>=-.001; zz=w*z[0]+u*z[1]+v*z[2]; S=np.s_[y0:y1+1,x0:x1+1]; ok&=zz<zb[S]
            q=np.clip(255*(col[i]/255)**(.8/lift)*(.55+.5*max(0,G[i]@L)),0,255); zb[S][ok]=zz[ok]; im[S][ok]=q
            if edges:
                h=np.sqrt(abs(d)); lo=max(np.hypot(x[1]-x[0],y[1]-y[0]),np.hypot(x[2]-x[0],y[2]-y[0]),np.hypot(x[2]-x[1],y[2]-y[1])); ed=ok&(e<.8*lo/abs(d)); im[S][ed]=(q*.45).astype(np.uint8)
        I=Image.fromarray(im); D=ImageDraw.Draw(I)
        if num:
            for i in (np.unique(F) if only is None else only):
                x,y=int(X[i]),int(Y[i])
                if 2<=x<px-2 and 2<=y<px-2 and Z[i]<zb[y-1:y+2,x-1:x+2].max()+1.5*r/100: D.text((x-6,y-5),str(i),fill=(255,255,0),stroke_width=1,stroke_fill=(0,0,0))
        W.paste(I,(n*px,0))
    W.save(out)
def bv(B,out,**k): view(B.v,B.f,np.array([colour.rgb(int(c)) for c in B.colours()]),out,sg=B.sign(),**k)
