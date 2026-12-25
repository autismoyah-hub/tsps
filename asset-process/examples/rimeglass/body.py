"""The king: one skin of ice through sections measured on the sculpt, his bones showing pale through it, black iron over it. Drawn in the sculpt's space."""
import numpy as np, math
from osrskit.colour import hsl as h, lighter
from parts import Drawn, both
ICE=[h(36,3,18),h(36,3,24),h(35,3,31),h(35,3,39)]; BONE,BONE2,BONE3=h(9,0,90),h(9,0,76),h(8,1,56); IR=[h(39,1,8),h(39,1,13),h(39,1,18),h(38,1,26)]; TRIM=h(38,1,46); GLOW,GLOW2=h(32,7,84),h(33,7,62); PIT=h(37,3,5); CR=[h(34,2,90),h(34,3,66),h(35,4,46),h(34,2,76)]
# y, then front mid .. side .. back mid as (x, back)
LV={300:((0,-50),(28,-60),(58,-48),(76,-14),(60,24),(30,42),(0,34)),
    345:((0,-58),(26,-60),(52,-47),(69,-12),(52,28),(24,40),(0,38)),
    378:((0,-53),(18,-54),(37,-43),(47,-11),(37,20),(17,31),(0,33)),
    406:((0,-55),(25,-60),(48,-47),(60,-9),(50,26),(22,39),(0,36)),
    440:((0,-62),(34,-69),(63,-52),(80,-6),(68,34),(30,47),(0,40)),
    472:((0,-58),(36,-66),(72,-42),(90,0),(70,38),(32,49),(0,42)),
    494:((0,-46),(32,-48),(66,-26),(82,3),(64,36),(28,46),(0,43)),
    514:((0,-36),(15,-35),(27,-16),(30,3),(24,22),(13,32),(0,33)),
    534:((0,-34),(12,-30),(18,-14),(20,0),(16,14),(9,22),(0,24))}
YS=sorted(LV)
def surf(y,u,off=0):
    """a point on the trunk: height y, u 0 (breastbone) to 6 (spine), standing off by `off`"""
    k=min(len(YS)-2,max(0,int(np.searchsorted(YS,y))-1)); a,b=LV[YS[k]],LV[YS[k+1]]; w=(y-YS[k])/(YS[k+1]-YS[k]); i=min(5,int(u)); g=u-i
    f=lambda L:np.array(L[i],float)*(1-g)+np.array(L[i+1],float)*g; p=f(a)*(1-w)+f(b)*w; d=np.array([p[0],p[1]+8]); d/=max(1e-6,np.linalg.norm(d)); p=p+d*off; return (p[0],y,p[1])
def trunk(s):
    lab={300:'pelvis',345:'pelvis',378:'spine',406:'spine',440:'chest',472:'chest',494:'chest',514:'chest',534:'neck'}; C={}
    s.part('ice','pelvis')
    for y in YS: C[y]=s.cut([(x,y+(6 if (y==472 and i==0) else 0),b) for i,(x,b) in enumerate(LV[y])],lab[y])
    I=ICE; s.between(C[300],C[345],[I[1],I[2],I[1],I[1],I[0],I[0]]); s.between(C[345],C[378],[I[2],I[2],I[1],I[0],I[0],I[0]]); s.between(C[378],C[406],[I[2],I[1],I[0],I[0],I[0],I[1]]); s.between(C[406],C[440],[I[1],I[1],I[0],I[0],I[0],I[1]])
    s.between(C[440],C[472],[I[2],I[2],I[1],I[1],I[1],I[1]],skip=(2,3)); s.between(C[472],C[494],[I[3],I[3],I[2],I[2],I[1],I[1]],skip=(2,3)); s.between(C[494],C[514],[I[2],I[3],I[2],I[2],I[1],I[1]]); s.between(C[514],C[534],[I[1],I[1],I[0],I[0],I[0],I[1]]); s.cap(C[534],I[0])
    def limb(q,n):
        d=(.72,-.69,.0) if q>0 else (-.72,-.69,.0); s._label='arm'+n; o=s.opening(q,[C[440],C[472],C[494]],2,2); R=lambda x,y,b,a,c,l,k=7:s.ring((q*x,y,b),a,c,k,axis=(q*.70,-.71,-.04),turn=15,label=l+n)
        r=[R(104,457,0,29,33,'arm',8),R(119,436,1,25,30,'arm'),R(130,417,1,20,23,'arm'),R(142,402,0,22,24,'fore'),R(156,387,-3,25,26,'fore'),R(178,364,-8,15,17,'fore')]
        s.part('ice','arm'+n); s.bridge(o,r[0],[I[1],I[2],I[2]]); s.tube(r,[I[2],I[1],I[2],I[2],I[1]],close='cap')
        # leg: half the hip ring and one point under the crotch
        half=[C[300][k if q>0 else (12-k)%12] for k in range(7)]; cr=s.v(0,276,-10,label='pelvis'); L=half+[cr]
        G=lambda x,y,b,a,c,l:s.ring((q*x,y,b),a,c,8,axis=(q*.14,-1,.02),turn=22,label=l+n)
        t=[G(45,280,-18,38,42,'leg'),G(52,252,-20,36,40,'leg'),G(57,226,-17,29,33,'leg'),G(60,206,-14,25,28,'leg'),G(62,186,-6,24,27,'shin')]
        s.part('ice','leg'+n); s.bridge(L,t[0],[I[1],I[2],I[2]]); s.tube(t,[I[3],I[2],I[2],I[1]],close='cap')
    both(limb)
def bones(s):
    """breastbone, four pairs of ribs all the way round, the spine: pale, with the dark ice between them"""
    def rib(path,w,col,lab):
        R=[]
        for i,(p,l) in enumerate(zip(path,lab)):
            a,b=np.array(path[max(0,i-1)]),np.array(path[min(len(path)-1,i+1)]); d=(b-a)/np.linalg.norm(b-a); o=np.array([p[0],0,p[2]+8]); o-=d*(o@d); o/=np.linalg.norm(o); u=np.cross(d,o); c=np.array(p); ww=w[i]
            R.append([s.v(*(c+u*ww-o*3),label=l),s.v(*(c+o*ww*.95+u*ww*.1),label=l),s.v(*(c-u*ww-o*3),label=l)])
        for a,b in zip(R,R[1:]): s.quad(a[0],a[1],b[1],b[0],col[0]); s.quad(a[1],a[2],b[2],b[1],col[1])
    s.part('rib','chest')
    def side(q,n):
        m=lambda p:(q*p[0],p[1],p[2])
        for y0,us,dy,w,lb in ((478,(.25,1.1,1.8),(0,-3,1),(5,7,4),'chest'),(456,(.25,1.1,2.0,2.7),(0,-5,-4,2),(5,7,7,4),'chest'),(435,(.3,1.1,2.1,3.1,4.2,5.4),(0,-8,-9,-3,5,13),(5,7,7,6,6,4),'chest'),(414,(.45,1.2,2.2,3.2,4.3,5.5),(0,-9,-11,-5,4,12),(5,7,7,6,6,4),'chest'),(396,(1.0,1.7,2.5,3.4,4.4,5.4),(-4,-9,-9,-3,5,12),(4,6,6,6,5,4),'spine')):
            rib([m(surf(y0+d,u,2)) for u,d in zip(us,dy)],w,(BONE,BONE2),[lb]*len(us))
    both(side)
    # breastbone: a long blade of bone
    r=lambda y,w,b,l='chest':[s.v(-w,y,b+3,label=l),s.v(0,y,b-4,label=l),s.v(w,y,b+3,label=l)]
    a=[r(488,7,-46),r(474,11,-60),r(446,8,-65),r(424,7,-60)]
    for x,y in zip(a,a[1:]): s.quad(x[0],x[1],y[1],y[0],BONE); s.quad(x[1],x[2],y[2],y[1],BONE)
    t=s.v(0,402,-59); s.tri(a[-1][0],a[-1][1],t,BONE2); s.tri(a[-1][1],a[-1][2],t,BONE2)
    s.part('spine','chest')
    for y,l,z in ((508,'chest',20),(488,'chest',26),(466,'chest',27),(444,'chest',24),(422,'chest',20),(402,'spine',17),(384,'spine',14)):
        s._label=l; b=surf(y,6)[2]; c=[s.v(-8,y+3,b-3),s.v(0,y+10,b-2),s.v(8,y+3,b-3),s.v(0,y-9,b-1)]; t=s.v(0,y-6,b+z*.75)
        for i in range(4): s.tri(c[i],c[(i+1)%4],t,(BONE2,BONE2,BONE3,BONE3)[i])
def head(s):
    """A skull with a decided brow, big dark sockets, sunken cheeks and long teeth, under a crown of black iron. Everything about the middle plane."""
    s.part('skull','head'); V=lambda x,y,b,l=None:s.v(x,y,b,label=l)
    def half(q):
        P=lambda x,y,b,l='head':s.v(q*x,y,b,label=l); T=lambda a,b,c,k:s.tri(a,b,c,k); Q=lambda a,b,c,d,k,t=0:s.quad(a,b,c,d,k,t)
        # cranium
        top=P(0,609,-12); f0,f1,f2,f3=P(0,600,-40),P(12,599,-36),P(19,596,-14),P(12,596,12); b0=P(0,597,18)
        for a,b,k in ((f0,f1,BONE),(f1,f2,BONE),(f2,f3,BONE2),(f3,b0,BONE2)): T(top,a,b,k)
        r0,r1,r2,r3,r4,r5=P(0,577,-52),P(10,580,-53),P(20,578,-44),P(25,576,-22),P(22,574,4),P(0,574,24); r45=P(13,574,20)
        Q(f0,f1,r1,r0,BONE); Q(f1,f2,r2,r1,BONE); T(f2,r3,r2,BONE); Q(f2,f3,r4,r3,BONE2); Q(f3,b0,r5,r45,BONE3); T(f3,r45,r4,BONE3)
        # socket: brow overhangs, a pit, a glowing wedge in it
        n0,n1=P(0,566,-50),P(4,565,-49); e_i,e_t,e_o,e_b=P(4.5,566,-48),P(13,574,-47),P(23,568,-34),P(13,551,-43); pit=P(13,563,-31)
        Q(r0,r1,n1,n0,BONE); T(r1,e_i,n1,BONE); Q(r1,r2,e_t,e_i,BONE); T(r2,e_o,e_t,BONE2); T(r2,r3,e_o,BONE2)
        for a,b in ((e_i,e_t),(e_t,e_o),(e_o,e_b),(e_b,e_i)): T(a,b,pit,PIT)
        # cheekbone, nose, sunken cheek
        c0,c1,c2,c3=P(0,552,-55),P(5,547,-52),P(22,557,-38),P(24,560,-18); T(n0,n1,c0,BONE); T(n1,e_i,e_b,BONE); 
        hole=P(0,545,-47); T(n1,e_b,c1,BONE); T(n1,c1,c0,PIT); T(c0,c1,hole,PIT)
        T(e_o,c2,e_b,BONE); T(e_o,r3,c2,BONE2); T(r3,c3,c2,BONE2); Q(r3,r4,P(20,556,2),c3,BONE3)
        g=P(16,543,-34); m0,m1,m2=P(0,540,-53),P(8,539,-51),P(14,540,-40); T(e_b,c2,g,BONE2); T(e_b,g,m2,BONE2); Q(c1,e_b,m2,m1,BONE,1); T(hole,c1,m1,BONE); T(hole,m1,m0,BONE); T(c2,c3,g,BONE3); 
        j=P(17,541,-10); Q(c3,P(20,556,2),j,g,BONE3); Q(P(20,556,2),r4,r45,P(12,552,16),BONE3); T(P(20,556,2),P(12,552,16),j,BONE3); Q(r45,r5,P(0,552,18),P(12,552,16),BONE3)
        # roof of the mouth, dark
        T(m0,m1,P(0,541,-20),PIT); T(m1,m2,P(0,541,-20),PIT); T(m2,g,P(0,541,-20),PIT); T(g,j,P(0,541,-20),PIT)
        # jaw, its own joint
        J=lambda x,y,b:P(x,y,b,'jaw'); a0,a1,a2,a3=J(0,531,-52),J(9,531,-49),J(15,533,-36),J(19,545,-9); d0,d1,d2,d3=J(0,516,-53),J(8,517,-51),J(14,523,-34),J(17,534,-8)
        Q(a0,a1,d1,d0,BONE); Q(a1,a2,d2,d1,BONE); Q(a2,a3,d3,d2,BONE2); u=J(0,526,-18); T(d0,d1,u,BONE3); T(d1,d2,u,BONE3); T(d2,d3,u,BONE3); w=J(0,532,-20); T(a0,a1,w,PIT); T(a1,a2,w,PIT); T(a2,a3,w,PIT)
    half(1); half(-1)
    s.part('teeth','head'); s.teeth([(-13,542,-41),(-8,541,-50),(0,542,-52),(8,541,-50),(13,542,-41)],(0,-1,0),[8,7,6,6,7,8],BONE,.36,BONE2,sink=2)
    s.part('teeth','jaw'); s.teeth([(-13,532,-38),(-8,531,-47),(0,531,-50),(8,531,-47),(13,532,-38)],(0,1,0),[7,6,5,6,7],BONE,.36,BONE2,sink=2)
    def eye(q,n):
        s.part('eye','head'); P=lambda x,y,b:s.v(q*x,y,b); i,t,o,b=P(7,563,-44.5),P(12,567.5,-43.5),P(18.5,567,-37.5),P(12.5,558.5,-41.5); s.tri(i,t,b,GLOW); s.tri(t,o,b,GLOW2)
    both(eye)
    # crown: a band that dips to the brow, seven points
    s.part('crown','head'); ang=[0,28,62,100,140,180]; pt=lambda a,r,y,dy=0:(r*math.sin(math.radians(a)),y+dy,-15-r*1.42*math.cos(math.radians(a)))
    full=[0,28,62,100,140,180,220,260,298,332]; lo=[s.v(*pt(a,28.5,574,-3 if a==0 else 5 if a in (28,332) else 1)) for a in full]; hi=[s.v(*pt(a,30,590,5 if a==0 else 0)) for a in full]; inn=[s.v(*pt(a,24,591)) for a in full]
    s.between(lo,hi,lambda k:(TRIM if k in (0,9) else IR[3] if k in (1,8) else IR[2]),both=False); s.between(hi,inn,IR[1],both=False)
    for a,l,w,out in ((0,58,9,2),(35,40,6,4),(325,40,6,4),(72,66,8,12),(288,66,8,12),(118,44,7,12),(242,44,7,12),(180,52,8,14)):
        x,y,b=pt(a,28,584); tx,ty,tb=pt(a,28+out,584+l); mx,my,mb=pt(a,28+out*1.25,584+l*.45); s.bar([(x,y,b),(mx,my,mb)],w*.8,[IR[2]],4,w*.75,ends=False); r=s.ring((mx,my,mb),w*.75,w*.75,4,axis=(mx-x,my-y,mb-b),turn=45); s.fan(r,(tx,ty,tb),[IR[3],TRIM,IR[2],IR[3]])
def iron(s):
    def side(q,n):
        m=lambda x,y,b:(q*x,y,b)
        # pauldron: a high collar flange, a broad cap, a second plate below it; pale rim
        s.part('pauldron','sh'+n); arch=lambda x,rows:[s.v(q*(x+e),y,b) for b,y,e in rows]
        A=[arch(62,((-44,482,2),(-36,528,0),(0,556,-2),(38,532,0),(46,486,2))),arch(68,((-50,476,2),(-40,518,0),(0,543,0),(42,522,0),(52,480,2))),arch(100,((-54,462,0),(-44,508,0),(0,529,0),(44,510,0),(54,466,0))),arch(130,((-48,450,-2),(-38,482,0),(0,497,2),(38,484,0),(48,452,-2)))]
        def lay(a,b,c): 
            for k in range(4): s.quad(a[k],a[k+1],b[k+1],b[k],c[k] if isinstance(c,(list,tuple)) else c,k%2)
        lay(A[0],A[1],TRIM); lay(A[1],A[2],[IR[2],IR[3],IR[2],IR[1]]); lay(A[2],A[3],[IR[1],IR[2],IR[2],IR[1]])
        E=arch(134,((-52,444,-2),(-41,477,0),(0,493,2),(41,479,0),(52,446,-2))); lay(A[3],E,TRIM); I_=arch(120,((-46,446,0),(-34,474,0),(0,486,0),(34,476,0),(46,448,0))); lay(E,I_,IR[0]); Z=arch(66,((-38,484,0),(-30,520,0),(0,542,0),(32,524,0),(40,488,0))); lay(Z,A[0],IR[0]); s.cap(Z,IR[0]); s.cap(I_,IR[0])
        L=[arch(112,((-45,448,2),(-36,480,0),(0,494,0),(36,482,0),(45,450,2))),arch(141,((-44,425,-2),(-34,452,0),(0,466,4),(34,454,0),(44,427,-2))),arch(145,((-46,418,-3),(-36,446,0),(0,461,4),(36,448,0),(46,420,-3)))]; s._label='arm'+n; L=[[s.v(*s.P[i]) for i in r] for r in L]; lay(L[0],L[1],[IR[0],IR[1],IR[1],IR[0]]); lay(L[1],L[2],TRIM); Y=[s.v(q*130,s.P[i][1]+4,s.P[i][2]*.85) for i in L[2]]; lay(L[2],Y,IR[0])
        # ice that has grown through it
        s.part('crystal','sh'+n)
        for b,t,w in ((((98,520,2),(134,622,10),13),((112,508,-20),(156,566,-40),10),((88,530,-14),(100,584,-34),8),((112,508,26),(150,560,50),9)) if q>0 else (((104,518,2),(142,576,6),9),((114,506,22),(148,540,42),8))): s.crystal(m(*b),m(*t),w,CR)
        # bracer: flares at the elbow, pale rims, three blades of ice behind it
        s.part('bracer','fore'+n); R=lambda x,y,b,a,c:s.ring(m(x,y,b),a,c,7,axis=(q*.70,-.71,-.12),turn=15)
        r=[R(134,410,0,25,26),R(133,411,0,33,34),R(138,406,0,33,34),R(170,373,-6,23,25),R(175,368,-7,25,27),R(175,368,-7,16,17)]; s.tube(r,[IR[0],TRIM,IR[2],TRIM,IR[1]],close=None)
        s.part('crystal','fore'+n)
        for b,t,w in (((160,402,10),(182,436,34),7),((172,388,10),(204,410,34),6),((146,412,12),(158,452,32),6)): s.crystal(m(*b),m(*t),w,CR,at=.4)
        # hand: a palm and long hooked claws
        s.part('hand','hand'+n); w0=s.ring(m(179,363,-8),14,15,6,axis=(q*.6,-.8,-.1),turn=0); w1=s.ring(m(190,346,-12),13,21,6,axis=(q*.5,-.86,-.1),turn=0); w2=s.ring(m(198,328,-14),10,24,6,axis=(q*.45,-.9,-.05),turn=0); s.tube([w0,w1,w2],[ICE[1],ICE[2]])
        for b,l,o in ((-33,.92,-7),(-20,1.05,-3),(-6,1.05,1),(8,.9,5)):
            s.part('claw','claw'+n); a,c,e=(199,331,b),(212,331-24*l,b+o),(205,331-56*l,b+o*1.6-4); r=[s.ring(m(*a),6.5,6.5,4,axis=(q*.3,-1,0),turn=45),s.ring(m(*c),6,6,4,axis=(0,-1,0),turn=45)]; s.tube(r,[ICE[3]],close=None); s.fan(r[1],m(*e),[CR[0],CR[1],CR[0],CR[3]])
        s.part('hand','hand'+n); r=[s.ring(m(188,350,-26),7,7,4,axis=(-q*.2,-.8,-.6),turn=45),s.ring(m(186,334,-44),6,6,4,axis=(-q*.2,-1,-.4),turn=45)]; s.tube(r,[ICE[3]],close=None); s.fan(r[1],m(180,308,-50),[CR[0],CR[1],CR[0],CR[3]])
        # greave
        s.part('greave','shin'+n); G=lambda x,y,b,a,c:s.ring(m(x,y,b),a,c,8,axis=(q*.05,-1,.18),turn=22)
        g=[G(61,206,-8,24,26),G(61,208,-9,31,34),G(62,201,-8,31,34),G(65,150,8,28,32),G(68,92,22,21,24),G(70,62,27,22,25),G(70,54,28,26,30),G(70,48,28,20,22)]; 
        P_=lambda c,l,k:[c if i==5 else l if i in (4,6) else k for i in range(8)]                     # the shin's front plane is the light one
        for a_,b_,c_ in zip(g,g[1:],(IR[0],TRIM,P_(IR[2],IR[2],IR[1]),P_(IR[2],IR[2],IR[1]),P_(IR[3],IR[2],IR[1]),TRIM,IR[0])): s.between(a_,b_,c_,both=False)
        s.plate([m(66,166,-38),m(84,146,-22),m(82,104,-6),m(69,72,-4),m(54,104,-9),m(48,146,-27)],(q*.05,.32,-1),5,5,IR[3],TRIM,ridge=5)
        s.part('knee','shin'+n); s.plate([m(61,242,-50),m(85,226,-39),m(88,194,-29),m(65,166,-37),m(38,194,-34),m(35,226,-43)],(q*.05,.05,-1),6,6,IR[3],TRIM,ridge=9)
        s.part('spike','shin'+n)
        for b,t in (((92,176,2),(122,184,8)),((92,142,12),(118,148,20)),((87,108,22),(108,112,30))): s.spike(m(*b),m(*t),8,[TRIM,IR[3]])
        # boot
        s.part('boot','foot'+n); B=lambda b,w,lo,hi,x=71,c=.62:[s.v(*m(x-w,lo,b)),s.v(*m(x-w,lo+(hi-lo)*.55,b)),s.v(*m(x-w*c,hi,b)),s.v(*m(x+w*c,hi,b)),s.v(*m(x+w,lo+(hi-lo)*.55,b)),s.v(*m(x+w,lo,b))]
        f=[B(58,17,0,40),B(42,23,0,58),B(8,24,0,56),B(-18,25,0,38,73),B(-48,24,0,26,75)]; s.cap(f[0],IR[1])
        for a,b,c in zip(f,f[1:],([IR[1]]*6,[IR[1]]*6,[IR[1],IR[2],IR[3],IR[2],IR[1],IR[0]],[IR[1],IR[2],TRIM,IR[2],IR[1],IR[0]])): s.between(a,b,c,both=False)
        s.fan(f[-1],m(77,10,-84),[IR[0],IR[1],IR[2],IR[3],IR[2],IR[1]])
        # side tassets hang from the hips
        s.part('tasset','leg'+n); s.plate([m(50,338,-56),m(76,338,-34),m(94,272,-40),m(72,244,-62),m(48,276,-68)],(q*.62,.15,-.75),5,5,IR[2],TRIM,ridge=5); s.plate([m(80,338,-28),m(80,338,18),m(100,270,22),m(104,248,-8),m(100,272,-34)],(q*1,.2,0),5,5,IR[1],TRIM,ridge=5); s.plate([m(76,336,22),m(48,336,42),m(46,268,50),m(70,246,46),m(92,268,28)],(q*.6,.15,.8),5,5,IR[1],TRIM,ridge=5)
    both(side)
    # belt, the front plate and the back plate
    s.part('belt','pelvis'); off=lambda y,o:s.cut([(p[0],y,p[2]) for p in (surf(y,u,o) for u in range(7))]); a=[off(332,4),off(334,10),off(356,9),off(358,3)]; s.between(a[0],a[1],IR[0]); s.between(a[1],a[2],[IR[2],IR[3],IR[2],IR[1],IR[1],IR[1]]); s.between(a[2],a[3],TRIM)
    s.plate([(-17,356,-68),(17,356,-68),(24,340,-68),(0,316,-70),(-24,340,-68)],(0,0,-1),6,5,IR[3],TRIM,ridge=5); s.part('gem','pelvis'); c=[s.v(-6,341,-80),s.v(0,350,-80),s.v(6,341,-80),s.v(0,330,-80)]; t=s.v(0,341,-86); [s.tri(c[i],c[(i+1)%4],t,(GLOW,GLOW2)[i%2]) for i in range(4)]
    s.part('tab','tab'); s.plate([(-24,334,-64),(24,334,-64),(30,262,-72),(0,206,-76),(-30,262,-72)],(0,.05,-1),5,6,IR[1],TRIM,ridge=6)
    s.part('tab','tabB'); s.plate([(26,334,44),(-26,334,44),(-32,262,52),(0,212,56),(32,262,52)],(0,.05,1),5,6,IR[1],TRIM,ridge=6)
