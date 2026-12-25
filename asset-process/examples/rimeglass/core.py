"""Step 1a: the ice body alone (torso, arms, thighs) out of the sculpt: armour, wings, head, hands lifted off, ribs calmed, posed, reduced, made symmetric."""
import pickle,numpy as np,sys
from osrskit.sculptmesh import Sculpt,_geom,lab,_pairs
from scipy.sparse import coo_matrix
import frame as X
from pose import K,T
from view import one,sheet
S=Sculpt.__new__(Sculpt); S.V,S.F,S.rgb=[a.copy() for a in pickle.load(open('scratch/raw.pkl','rb'))]; S.log={}
c,N,a=_geom(S.V,S.F); L=lab(S.rgb)[:,0]; ax=abs(c[:,0])
wing=(c[:,2]>40)&((c[:,1]>300)|(ax>125)); iron=(L<27)
off=wing|(c[:,1]>519)|((c[:,1]>463)&(ax>78))|(ax>172)|(c[:,1]<196)|(iron&(c[:,1]<385))|(iron&(ax>60))|((ax>78)&(c[:,2]>24)&(c[:,1]>400))
S.drop(off,1)
# calm the ribs and the small facets: big planes for the reducer to find
A=np.unique(np.sort(np.vstack((S.F[:,[0,1]],S.F[:,[1,2]],S.F[:,[2,0]])),1),axis=0); n=len(S.V); W=coo_matrix((np.ones(2*len(A)),(np.r_[A[:,0],A[:,1]],np.r_[A[:,1],A[:,0]])),shape=(n,n)).tocsr(); d=np.maximum(1,np.asarray(W.sum(1)).ravel())
for k in range(int(sys.argv[1]) if len(sys.argv)>1 else 14):
    f=.55*np.where((S.V[:,1]>370)&(abs(S.V[:,0])<85),1,.45)[:,None]
    S.V+=f*((W@S.V)/d[:,None]-S.V); S.V-=-.52*f*0
nm,w=X.weights(S.V); S.V=X.warp(S.V,T,nm,w)*K
S.materials({'ice':dict(seed=[(60,110,125)],ramp=[1,2,3])})
S.reduce(int(sys.argv[2]) if len(sys.argv)>2 else 900,weight=lambda c:np.ones(len(c)))
# symmetric: keep the +x half, cut on the middle plane, mirror
v,f=S.v.astype(float),S.f; P=[];I={}
def vid(p):
    k=tuple(np.round(p).astype(int)); 
    if k not in I: I[k]=len(P);P.append(k)
    return I[k]
out=[]
for t in f:
    poly=[v[i] for i in t]; q=[]
    for i in range(3):
        p,r=poly[i],poly[(i+1)%3]
        if p[0]>=0:q.append(p)
        if (p[0]>=0)!=(r[0]>=0): z=p+(r-p)*(p[0]/(p[0]-r[0])); z[0]=0; q.append(z)
    for i in range(1,len(q)-1): out.append([vid(q[0]),vid(q[i]),vid(q[i+1])])
# pull points that nearly touch the middle onto it, collapse slivers there
P=np.array(P,float); near=(P[:,0]<7); P[near,0]=0
u,inv=np.unique(P,axis=0,return_inverse=True); F=inv.reshape(-1)[np.array(out)]
# weld middle points closer than 9 units
mid=np.flatnonzero(u[:,0]==0); order=mid[np.argsort(u[mid,1])]; m=np.arange(len(u))
for i in order:
    for j_ in order:
        if m[i]==i and m[j_]==j_ and i<j_ and np.linalg.norm(u[i]-u[j_])<12: m[j_]=i
F=m[F]; ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]); F=F[ok]; ok=~((u[F][:,:,0]==0).all(1)); F=F[ok]
M=u*[-1,1,1]; n=len(u); G=np.vstack((F,F[:,[0,2,1]]+n)); V=np.vstack((u,M)); mm=np.arange(2*n); z=np.flatnonzero(u[:,0]==0); mm[z+n]=z; G=mm[G]
us=np.unique(G); r=np.full(2*n,-1); r[us]=np.arange(len(us)); V,G=V[us],r[G]
pickle.dump((V,G),open('core.pkl','wb')); print('core',len(G),'faces',len(V),'verts',V.min(0),V.max(0))
rgb=np.full((len(G),3),110.); sheet([one(V,G,rgb,y,620) for y in (0,35,90,180)],'study/core.png')
