"""The leaded windows. Traced on the sculpt's wing (x out, y up), then bent: the root goes back, the outer edge comes round to the front."""
import numpy as np, math
import frame as X
from osrskit.colour import hsl as h
ROOT=(22,445,34); W=(176,672); A0,A1=math.radians(66),math.radians(-14)            # heading at the root and at the outer edge
S_=np.linspace(0,380,200); PH=A0+(A1-A0)*(S_/360)**.85; XX=np.r_[0,np.cumsum(np.cos(PH[1:])*np.diff(S_))]; ZZ=np.r_[0,np.cumsum(np.sin(PH[1:])*np.diff(S_))]; WS=1.1
def at(x,y,off=0):
    s=max(0,x-ROOT[0]); ph=np.interp(s,S_,PH); X_=np.interp(s,S_,XX); Z=np.interp(s,S_,ZZ)+min(0,x-ROOT[0])*0
    Z-=max(0,(560-y)/500)**2*62*(s/330); return np.array([ROOT[0]+(X_+off*math.sin(ph))*WS, ROOT[1]+(y-ROOT[1])*WS, ROOT[2]+(Z-off*math.cos(ph))*WS])
F1=[W,(240,634),(306,566),(360,440),(362,300),(336,172),(286,58)]; F2=[W,(214,548),(262,440),(268,345),(238,214)]; F3=[W,(190,560),(193,470),(196,395),(164,288)]
ARM=[(22,445),(70,450),(116,490),(138,560),W]; HORN=[W,(190,706),(170,734),(126,748)]; SPUR=[(116,490),(130,450),(124,405),(92,338)]
IR,IR2,IR3=h(39,1,11),h(39,1,18),h(38,1,27)
P=[(h(34,2,72),[(W,'w1'),(F1[1],'f1'),(F1[2],'f1'),((345,478),'f1'),(F2[1],'f2')]),
   (h(35,3,54),[(F2[1],'f2'),((345,478),'f1'),(F1[3],'g1'),((362,370),'g1'),(F2[2],'g2')]),
   (h(35,3,40),[(F2[2],'g2'),((362,370),'g1'),(F1[4],'g1'),((352,248),'g1'),((268,362),'g2')]),
   (h(34,2,60),[((268,362),'g2'),((352,248),'g1'),(F1[5],'g1'),((312,104),'g1'),((308,196),'g1'),((284,178),'g1'),((284,272),'g2'),((262,282),'g2')]),
   (h(35,3,48),[(W,'w1'),(F2[1],'f2'),(F2[2],'g2'),((192,520),'f3')]),
   (h(34,2,66),[((192,520),'f3'),(F2[2],'g2'),(F2[3],'g2'),((194,430),'f3')]),
   (h(35,3,44),[((194,430),'f3'),(F2[3],'g2'),((254,276),'g2'),((234,238),'g2'),((226,318),'f3'),((206,282),'f3'),((197,370),'f3')]),
   (h(35,3,36),[(W,'w1'),((192,520),'f3'),((194,430),'f3'),(ARM[2],'w1'),(ARM[3],'w1')]),
   (h(34,3,56),[(ARM[2],'w1'),((194,430),'f3'),((196,380),'f3'),((176,322),'f3'),((162,392),'w1'),((140,346),'w1'),((126,428),'w1')])]
LEAD=[((214,548),(345,478),'f1','f2'),((262,440),(362,370),'g1','g2'),((268,362),(352,248),'g1','g2'),((192,520),(262,440),'f2','f3'),((194,430),(268,345),'g2','f3'),((116,490),(194,430),'f3','w1')]
def ears(p):
    """triangles of a flat polygon given in order"""
    i=list(range(len(p))); out=[]; cr=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); s=np.sign(sum(p[k-1][0]*p[k][1]-p[k][0]*p[k-1][1] for k in i))
    while len(i)>3:
        best=None
        for k in range(len(i)):
            a,b,c=p[i[k-1]],p[i[k]],p[i[(k+1)%len(i)]]
            if cr(a,b,c)*s<=0: continue
            if any(cr(a,b,p[z])*s>=0 and cr(b,c,p[z])*s>=0 and cr(c,a,p[z])*s>=0 for z in i if z not in (i[k-1],i[k],i[(k+1)%len(i)])): continue
            d=np.hypot(a[0]-c[0],a[1]-c[1]); best=min(best,(d,k)) if best else (d,k)
        k=best[1]; out.append((i[k-1],i[k],i[(k+1)%len(i)])); i.pop(k)
    return out+[tuple(i)]
def wing(s,q,n,alpha=60):
    m=lambda p,off=0:(lambda z:(q*z[0],z[1],z[2]))(at(*p,off))
    def bone(path,w,cols,labels,sides=4,turn=45,end=True):
        R=[]
        for i,p in enumerate(path):
            a,b=m(path[max(0,i-1)]),m(path[min(len(path)-1,i+1)]); s._label=labels[i]+n
            R.append(s.ring(m(p),w[i],w[i],sides,axis=tuple(b[k]-a[k] for k in range(3)),turn=turn) if w[i] else None)
        s.tube([r for r in R if r],cols,close=None)
        if not w[-1]: s._label=labels[-1]+n; s.fan(R[-2],m(path[-1]),cols[-1])
        return R
    s.part('wingbone',None); 
    bone(ARM,[13,14,15,13,15],[IR,IR2,IR,IR2],['w1']*5,5); bone(HORN,[15,12,7,0],[IR2,IR3,h(38,1,40)],['w1']*4,5)
    bone(F1,[11,11,11,12,9,6,0],[IR2,IR,IR2,IR,IR2,IR3],['w1','f1','f1','g1','g1','g1','g1']); bone(F2,[9,9,10,7,0],[IR,IR2,IR,IR3],['w1','f2','g2','g2','g2']); bone(F3,[9,8,8,6,0],[IR2,IR,IR2,IR3],['w1','f3','f3','f3','f3']); bone(SPUR,[9,8,6,0],[IR,IR2,IR3],['w1']*4)
    for a,b,lb,la in LEAD:
        mid=((a[0]+b[0])/2,(a[1]+b[1])/2+6); s._label=la+n; r0=s.ring(m(a),5,5,3,axis=tuple(np.subtract(m(b),m(a))),turn=30); s._label=lb+n; r1=s.ring(m(b),5,5,3,axis=tuple(np.subtract(m(b),m(a))),turn=30); s.tube([r0,r1],IR2,close=None)
    s.part('pane',None,flat=True)
    from osrskit.colour import lighter
    for col,poly,al,lift in [(c,p,alpha,1.6) for c,p in P]+[(h(33,3,min(112,(c&127)+42)),p,250,3.4) for c,p in P]:
        T=ears([p for p,_ in poly]); s.part('pane' if al==alpha else 'light',None,flat=True)
        for side in (1,-1):
            ids=[]
            for p,l in poly: s._label=l+n; ids.append(s.v(*m(p,lift*side),new=True))
            for k,(a,b,c) in enumerate(T):
                i=len(s.F); s.tri(ids[a],ids[b],ids[c],lighter(col,(0,7,-5,4)[k%4]),al)
                A,B,C=(np.array(s.P[z]) for z in s.F[i]); o=np.array(m(poly[a][0],20*side))-np.array(m(poly[a][0]))
                if np.cross(B-A,C-A)@o<0: s.F[i]=(s.F[i][0],s.F[i][2],s.F[i][1])
                s._up.add(i)
def place():
    """pivots of the wing's joints on the bent wing"""
    for q,n in ((1,'L'),(-1,'R')):
        for nm,p in (('w1',(30,446)),('f1',W),('g1',F1[3]),('f2',W),('g2',F2[2]),('f3',W)): z=at(*p); X.J[nm+n]=(X.J[nm+n][0],np.array([q*z[0],z[1],z[2]]))
