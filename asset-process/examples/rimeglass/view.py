"""Solid quick look at a dense sculpt (Sculpt.look splats single dots). view(V,F,rgb,out,yaws,box=(x0,x1,y0,y1 in rotated space),px)"""
import numpy as np, math
from PIL import Image
def one(V,F,rgb,yaw,px=700,pitch=10,box=None,shade=True):
    a=math.radians(yaw);p=math.radians(pitch)
    R=np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]]);Q=np.array([[1,0,0],[0,math.cos(p),math.sin(p)],[0,-math.sin(p),math.cos(p)]])
    T=V@R.T@Q.T; A,B,C=T[F[:,0]],T[F[:,1]],T[F[:,2]]; n=np.cross(B-A,C-A);n/=np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None]
    x0,x1,y0,y1=box or (T[:,0].min()-5,T[:,0].max()+5,T[:,1].min()-5,T[:,1].max()+5); s=px/max(x1-x0,y1-y0); w,h=int((x1-x0)*s)+1,int((y1-y0)*s)+1
    L=np.clip(.45+.6*(n@np.array([-.4,.65,-.65])),.18,1.1); col=(np.clip(rgb*1.6,0,255) if shade!='clay' else np.full_like(rgb,190,dtype=float))*L[:,None]
    im=np.full((h,w,3),40.);zb=np.full((h,w),1e9)
    size=np.sqrt(np.linalg.norm(np.cross(B-A,C-A),axis=1))*s; g=np.array([-1,0,0])
    for lo,hi,k in ((0,2,2),(2,5,5),(5,12,11),(12,30,26),(30,80,70),(80,1e9,220)):
        i=np.flatnonzero((size>=lo)&(size<hi))
        if not len(i): continue
        u=[(a/k,b/k,1-(a+b)/k) for a in range(k+1) for b in range(k+1-a)]
        for q in range(0,len(i),4000):
            j=i[q:q+4000]
            for a_,b_,c_ in (u if len(u)<400 else u):
                P=A[j]*a_+B[j]*b_+C[j]*c_; X=((P[:,0]-x0)*s).astype(int);Y=((y1-P[:,1])*s).astype(int);ok=(X>=0)&(X<w)&(Y>=0)&(Y<h)
                X,Y,z,cc=X[ok],Y[ok],P[ok,2],col[j[ok]]
                o=np.argsort(-z);X,Y,z,cc=X[o],Y[o],z[o],cc[o]; m=z<zb[Y,X]-1e-6; X,Y,z,cc=X[m],Y[m],z[m],cc[m]; zb[Y,X]=z; im[Y,X]=cc
    return Image.fromarray(np.clip(im,0,255).astype(np.uint8))
def sheet(ims,out):
    W=sum(i.width for i in ims)+6*len(ims);H=max(i.height for i in ims);o=Image.new('RGB',(W,H))
    x=0
    for i in ims:o.paste(i,(x,0));x+=i.width+6
    o.save(out)
if __name__=='__main__':
    import pickle
    V,F,rgb=pickle.load(open('scratch/raw.pkl','rb'))
    sheet([one(V,F,rgb,y,760) for y in (0,90,180)],'study/raw.png')
    b=(-165,165,230,680); sheet([one(V,F,rgb,0,900,box=b),one(V,F,rgb,0,900,box=b,shade='clay'),one(V,F,rgb,180,900,box=b)],'study/raw-torso.png')
    b=(-60,60,560,680); sheet([one(V,F,rgb,y,600,box=b) for y in (0,40,90)],'study/raw-head.png')
