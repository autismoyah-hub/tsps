"""The Cowherd's body: the second maker's giant and cow (b/giant.bin, b/cow.bin, drawn round these joints), blown by the wind, he bent into his stance by his own skeleton and that
stance made the resting shape; then the rope as one skin over twelve joints, and the shadows."""
from view import *; from view import _geom; from mk import *; from osrskit.rig import Rig, rot, more, key; from osrskit.codec.weighted import weights; from osrskit.model import Model
ROPE=hsl(5,6,38); paint=lambda k: ROPE if k=='rope' else int(k)
def load(n,J):
    m=Model.load(f'b/{n}.bin'); return np.asarray(m.V,float)*[1,-1,1],np.asarray(m.F)[:,[0,2,1]],[int(c) for c in m.C],[J[l-1] for l in m.L]
def moved(V,to,near=11,ok=lambda i: True):
    """single points of a body set to new places: {(where it is): (where it goes)}; the like on the other side with it"""
    for q,t in to.items():
        for sd in ((1,-1) if q[0] else (1,)):
            d=np.linalg.norm(V-np.array(q,float)*(sd,1,1),axis=1); d[[i for i in range(len(V)) if not ok(i)]]=1e9; i=int(d.argmin()); assert d[i]<near,(q,sd,d[i],V[i]); jit=V[i]-np.array(q,float)*(sd,1,1); V[np.linalg.norm(V-V[i],axis=1)<.01]=np.array(t,float)*(sd,1,1)+jit*.7
import math
C0=np.array([0,400.,-275.]); FR_=np.array([0,202.,-64.]); D=(C0-FR_)/np.linalg.norm(C0-FR_); GAP=40; FL_=FR_-GAP*D; NN=np.array([0,-D[2],D[1]])   # his right fist before, his left behind; D along the rope, NN up from it
def skeleton():
    R=Rig('cowherd'); J=R.joint
    J('pelvis',None,(0,134,16)); J('waist','pelvis',(0,164,14)); J('chest','waist',(0,190,14)); J('neck','chest',(0,252,20)); J('head','neck',(0,270,20)); J('jaw','head',(0,270,2)); J('beard','jaw',(0,258,-20)); J('beard2','beard',(0,258,-60)); J('beard3','beard2',(0,260,-104)); J('hair','head',(0,284,22)); J('skirt','pelvis',(0,146,-24)); J('skirtL','pelvis',(40,148,4)); J('skirtR','pelvis',(-40,148,4))
    for q,s in ((1,'L'),(-1,'R')):
        J('thigh'+s,'pelvis',(q*36,122,20)); J('shin'+s,'thigh'+s,(q*46,72,16)); J('foot'+s,'shin'+s,(q*50,27,40))
        J('arm'+s,'chest',(q*62,220,20)); J('fore'+s,'arm'+s,tuple((np.array((62,220,20))+(np.array((100,154,22))-(62,220,20))*LONG)*(q,1,1))); J('hand'+s,'fore'+s,tuple((np.array((62,220,20))+(np.array((151,164,6))-(62,220,20))*LONG)*(q,1,1)))
    return R
JG=['pelvis','waist','chest','neck','head','jaw','beard','beard2','skirt']+[j+e for e in 'LR' for j in ('thigh','shin','foot','arm','fore','hand','fingers','thumb')]
LONG=1.15                                                                                   # his arms a little longer: he holds two big fists before a belly that leans away
def C0_(p): c=np.array((68,224,14.)); q=np.array((abs(p[0]),p[1],p[2]))-c; n=np.array((.92,-.38,0))/np.linalg.norm((.92,-.38)); return abs(q@n)<4 and np.linalg.norm(q)>19
def giant():
    V,F,C,L=load('giant',JG); sk=lambda i: L[i]=='skirt'
    moved(V,{(16,77,-93):(16,99,-134),(48,88,-86):(50,99,-121),(84,93,-55):(82,89,-88),(91,97,-10):(91,78,-32),(80,94,34):(70,72,46),(37,89,65):(26,74,66),
        (30,107,-56):(30,117,-65),(53,112,-38):(58,115,-47),(68,114,-10):(75,108,-9),(68,113,18):(75,106,24),(55,109,48):(56,104,58),(0,109,-58):(0,119,-67),(0,105,66):(0,105,74)},near=13,ok=sk)      # the skirt streams ahead, behind it lies close
    he=lambda i: L[i]=='head'
    moved(V,{(36,258,30):(39,267,-19),(27,256,44):(38,264,8),(9,255,57):(23,262,37)},ok=he)                                                                  # the hair blown past the ears
    for i,l in enumerate(L):
        if l=='beard2' and V[i][2]<-72: V[i][2]=-62+(V[i][2]+62)*1.62
        if l=='beard2' and V[i][2]<-108: L[i]='beard3'
        if l=='head' and V[i][2]<-60: V[i][2]-=14                                            # the moustache's ends
        if l=='head' and V[i][1]<269 and abs(V[i][0])>36: L[i]='hair'
        if l=='chest' and abs(V[i][0])>58 and C0_(V[i]): L[i]='arm'+('L' if V[i][0]>0 else 'R')         # the shoulder's cap goes with the arm
        if l=='skirt' and abs(V[i][0])<=38 and V[i][2]>20: L[i]='pelvis'                          # the back hem goes with his hips, or it dips when the front is lifted
        elif l=='skirt' and abs(V[i][0])>38: L[i]='skirt'+('L' if V[i][0]>0 else 'R')
        for q,e in ((1,'L'),(-1,'R')):
            S,E,H=(np.array(x,float)*(q,1,1) for x in ((62,220,20),(100,154,22),(151,164,6))); k=LONG-1; w=lambda a,b: min(1,max(0,(V[i]-a)@(b-a)/((b-a)@(b-a))))
            if l=='arm'+e: V[i]=V[i]+(E-S)*k*w(S,E)
            elif l=='fore'+e: V[i]=V[i]+(E-S)*k+(H-E)*k*w(E,H)
            elif l in ('hand'+e,'fingers'+e,'thumb'+e): V[i]=V[i]+(E-S)*k+(H-E)*k
    f=[t for t in F if any(L[i]=='hair' for i in t)]; C=C+[C[[tuple(x) for x in F.tolist()].index(tuple(t.tolist()))] for t in f]; F=np.vstack((F,[[a,c,b] for a,b,c in f]))          # blown locks are seen from both sides
    return V,F,C,L
def grip(q):
    """his fist as it is drawn: the way of the hand, of the thumb, of the palm, and the hollow the rope runs through"""
    u=lambda v: v/np.linalg.norm(v); h=u(np.array((.72,.56,-.40))); p=np.array((-.40,-.05,-.92)); p=u(p-h*(p@h)); t=np.cross(p,h); t=t if t[1]>0 else -t; S,E,H=(np.array(x,float) for x in ((62,220,20),(100,154,22),(151,164,6)))
    g=np.array((149,164,5.))+h*24+p*15+((E-S)+(H-E))*(LONG-1); m=np.array((q,1,1)); return np.stack((h*m,t*m,p*m),1),g*m
def skinned(R,V,W,pose):
    N=list(R.J); F=[R.frame(pose,j) for j in N]; out=np.zeros_like(V)
    for i,w in enumerate(W):
        for b,x in w: out[i]+=(F[b][0]@V[i]+F[b][1])*x/255
    return out
TURN=-38; CLOSE=38                                                                            # how his fists are rolled round the rope, how far the fingers close on it
LEGS=[(('thighL','shinL','footL'),None),(('thighR','shinR','footR'),None)]
def rest_pose(R):
    p={'pelvis':(15,-6,0),'pelvis.move':(0,-22,6),'waist':(14,1,0),'chest':(14,9,0),'neck':(-15,0,0),'head':(-14,-3,0),'skirt':(4,0,0),'beard':(11,0,0)}
    p['thighL']=(0,-6,3); p['thighR']=(0,6,-3)
    for s,at in (('L',(44,0,14)),('R',(-42,0,-48))):
        q=1 if s=='L' else -1; R.plant(p,('thigh'+s,'shin'+s,'foot'+s),(q*50,0,40),at,-1)
    p['skirtL']=(.8*max(0,p['thighL'][0]),0,3); p['skirtR']=(.8*max(0,p['thighR'][0]),0,-3)
    th=math.radians(TURN)
    for s,c in (('L',FL_),('R',FR_)):
        q=1 if s=='L' else -1; h=np.array((-q*math.cos(th),0,0))+NN*math.sin(th); pa=-q*np.cross(h,D); G0,g=grip(q); T=np.stack((h,D,pa),1)@G0.T; J=np.array(R.J['hand'+s]['pivot'],float)
        w=c+T@(J-g); print('reach',s,round(R.reach(p,('arm'+s,'fore'+s,'hand'+s),w,(q*.62,-.85,.1)),2)); R.put(p,'hand'+s,R.world(p,'hand'+s),T); p['hand'+s+'.move']=(0,0,0)
        t=G0[:,1]; K=np.array(((0,-t[2],t[1]),(t[2],0,-t[0]),(-t[1],t[0],0))); f=math.radians(CLOSE)*(1 if (np.cross(t,G0[:,2])@G0[:,0])<0 else -1); from osrskit.rig import euler; p['fingers'+s]=euler(np.eye(3)+math.sin(f)*K+(1-math.cos(f))*K@K)
    return p
def around(M,c,ax,up,rx,ru,n,lab,turn=0,bump=None):
    """a ring round c, square to ax; up: where its first point looks; bump: {point: how much further out}"""
    ax=np.array(ax,float); ax/=np.linalg.norm(ax); up=np.array(up,float); up-=ax*(up@ax); up/=np.linalg.norm(up); sd=np.cross(ax,up); o=[]
    for i in range(n):
        t=math.tau*(i+turn)/n; k=1+(bump or {}).get(i,0); o.append(M.p(None,*(np.array(c)+up*math.cos(t)*ru*k+sd*math.sin(t)*rx*k),lab=lab))
    return o
def man():
    V,F,C,L=giant(); R=skeleton(); J=R.joint
    for q,s in ((1,'L'),(-1,'R')):
        G0,g=grip(q); J('fingers'+s,'hand'+s,tuple(g+G0@np.array((12,0,-6)))); J('thumb'+s,'hand'+s,tuple(g+G0@np.array((-6,16,-6))))
    N=list(R.J); W=weights(F,np.array([N.index(l) for l in L]),len(N),2,np.isin(np.array(L),['head','hair','handL','handR','fingersL','fingersR','thumbL','thumbR','footL','footR'])); p=rest_pose(R); P=skinned(R,V,W,p); R2=Rig('cowherd')
    def off(X,a,b): t=min(1,max(0,(X-a)@(b-a)/((b-a)@(b-a)))); m=a+(b-a)*t; return m,np.linalg.norm(X-m)
    for i,l in enumerate(L):                                             # what a bend took from the arms' girth is given back
        if l[:3]=='arm' or l[:4]=='fore':
            a,b=('arm','fore') if l[:3]=='arm' else ('fore','hand'); e=l[-1]; A,B_=(np.array(R.J[x+e]['pivot'],float) for x in (a,b)); _,r0=off(V[i],A,B_); c,r1=off(P[i],R.world(p,a+e),R.world(p,b+e)); P[i]=c+(P[i]-c)*min(1.6,max(1,r0/max(r1,1)))
    for j,d in R.J.items(): R2.joint(j,d['parent'],tuple(np.round(R.world(p,j),2).tolist()))
    M=Mk(); M.P=[tuple(v) for v in P]; M.L=L; M.F=[tuple(map(int,t)) for t in F]; M.K=C; return M,R2
from osrskit.sculpt import Skin
CJ={'cow':(None,(0,70,-45)),'cneck':('cow',(0,72,-98)),'chead':('cneck',(0,80,-131)),'cjaw':('chead',(0,58,-150)),'cearL':('chead',(19,96,-124)),'cearR':('chead',(-19,96,-124)),'ctail':('cow',(0,98,14)),'ctail2':('ctail',(0,98,54)),'ctail3':('ctail2',(0,98,96))}
FL=[(34,52,-80),(41,24,-61),(41,30,-32),(40,5,-2)]; HL=[(34,58,-10),(40,34,1),(40,50,18),(39,13,39)]; HAX={'F':(0,-.8,.6),'H':(0,-.9,.4)}      # hip, knee, second knee, the hoof's sole; the hoof's way
for s_,q_ in (('L',1),('R',-1)):
    for n_,W_ in (('F',FL),('H',HL)):
        a_=f'c{n_}{s_}'; CJ[a_]=('cow',(q_*W_[0][0],*W_[0][1:])); CJ[a_+'1']=(a_,(q_*W_[1][0],*W_[1][1:])); CJ[a_+'2']=(a_+'1',(q_*W_[2][0],*W_[2][1:]))
JC=['cow','chead','cjaw','ctail','ctail2']+['c'+q+e for q in ('FL','FR','HL','HR') for e in ('','1')]
def cow():
    V,F,C,L=load('cow',JC)
    moved(V,{(24,107,-113):(22,105,-108),(34,100,-118):(30,97,-113),(35,94,-110):(31,91,-104),(26,98,-106):(25,98,-99),(42,107,-86):(33,101,-68)},near=14,ok=lambda i: L[i]=='chead')     # the ears lie back
    for i,l in enumerate(L):
        x,u,z=V[i]
        if l in ('ctail','ctail2'):                                                         # the tail straight out behind her, level and longer
            u+=98-np.interp(z,[22,50,60,88,135],[98,89.5,88,86,83]); z=z if z<40 else 40+(z-40)*1.42; V[i]=(x,u,z); L[i]='ctail' if z<70 else 'ctail2' if z<80 else 'ctail3'
        elif l=='cow' and z<-100: L[i]='cneck'
        elif l=='chead' and z>-118: L[i]='cear'+('L' if x>0 else 'R')
        elif l[-1]=='1':
            if z>{'cFL1':-32.5,'cFR1':-38,'cHL1':18,'cHR1':20.5}[l]: L[i]=l[:-1]+'2'
    K=Mk(); K.P=[tuple(v) for v in V]; K.L=L; K.F=[tuple(map(int,t)) for t in F]; K.K=C; return K
KN=np.array([0,33.,-126.]); C0=np.array([0,400.,-275.])
cw=lambda p: np.array((-p[0],p[1]-KN[1]+C0[1],-(p[2]-KN[2])+C0[2]))                          # she is turned about and hung at the rope's end
NR=12; LINKS=[f'rope{i}' for i in range(NR)]; SH=[a+b for a in ('soft','dark') for b in 'LRFB']; SHC=np.array([0,0,-395.]); SHR=(46,92)
def line(a,b,sag=0,wave=0,t=0,n=NR-2):
    """the rope's points from his fore fist a to her collar b: hanging through by sag, a small wave running along it"""
    q=np.linspace(0,1,n)[:,None]; P=a+(b-a)*q; e=4*q*(1-q); P=P-np.array((0,1,0))*e*sag; ph=math.tau*(1.5*q-t); return P+np.sin(np.pi*q)*(np.sin(ph)*np.array((.6,1,0))*wave)
def tail_of(b,d): return b-d*31+np.array((1.5,-13,-4))                                      # the short end behind the hind fist
def body():
    M,R=man(); J=R.joint
    for n,(p,at) in CJ.items(): J(n,p,tuple(cw(at)))
    for n in SQ: J(n,'cow',tuple(cw((0,70,-45))))
    K=cow(); n0=len(M.P); M.P+=[tuple(cw(p)) for p in K.P]; M.L+=K.L; M.F+=[tuple(i+n0 for i in f) for f in K.F]; M.K+=K.K
    P=np.vstack((tail_of(FL_,D),FL_,line(FR_,C0,11))); rr=[]
    for i,(n,p) in enumerate(zip(LINKS,P)):
        J(n,None,tuple(p)); t=P[min(i+1,NR-1)]-P[max(i-1,0)]; rr.append(around(M,p,t,(0,1,0) if i else (1,0,0),4.6,4.6,4,n,.5))
    for a,b in zip(rr,rr[1:]): M.strip(a,b,'rope',(np.mean([M.P[i] for i in a],0)+np.mean([M.P[i] for i in b],0))/2)
    M.f(rr[0],'rope',P[1])
    for n in SH: J(n,None,tuple(SHC+(0,2,0)))
    s=Skin(); s.shadow(78,84,-14); s.shadow(*SHR,SHC[2],up=2,label='softL')
    s.part('dark','darkL'); ring=[s.v(SHR[0]*.8*math.sin(math.tau*k/8),3,SHC[2]+SHR[1]*.8*math.cos(math.tau*k/8),new=True) for k in range(8)]; k0=len(s.F); s.cap(ring,898)
    for i in range(k0,len(s.F)):
        s.alpha[i]=130; p,q,r=(s.P[j] for j in s.F[i])
        if (q[2]-p[2])*(r[0]-p[0])-(q[0]-p[0])*(r[2]-p[2])<0: s.F[i]=(s.F[i][0],s.F[i][2],s.F[i][1])
    s._up=getattr(s,'_up',set())|set(range(k0,len(s.F)))
    R.pins(s); num=R.numbers(); E=s.finish(num,quiet=True); V=np.round(np.array(M.P)); ok=[i for i,f in enumerate(M.F) if len({tuple(V[j]) for j in f})==3]
    m=Model.new([(x,-u,z) for x,u,z in V],[(M.F[i][0],M.F[i][2],M.F[i][1]) for i in ok],[paint(M.K[i]) for i in ok],[num[l] for l in M.L]); return Model.combine([m,E]),R,M
SQ={'sq0':(0,120),'sq1':(130,-60),'sq2':(-130,-60)}                                        # her trunk is squashed and widened by three joints that stand round it (weighted clips know no scale)
def soft(m,R):
    from osrskit.codec.weighted import bones
    R.soften(m,2,rigid=['head','hair','handL','handR','fingersL','fingersR','thumbL','thumbR','footL','footR','chead','cneck','cearL','cearR']+LINKS+SH); N=bones(R); num=R.numbers(); W=m.d['bone_weights']
    ic=N.index('cow'); mid=cw((0,70,0)); A3=np.array([[*SQ[n],1.] for n in SQ]).T; Ai=np.linalg.inv(A3)
    for i,w in enumerate(W):
        w=dict(w); own=w.pop(ic,0)
        if not own: continue
        if len(w)>1: b=max(w,key=w.get); w={b:sum(w.values())}
        q=Ai@np.array((m.V[i][0]-mid[0],-m.V[i][1]-mid[1],1.)); q=np.clip(q,0,1); q/=q.sum(); q=[int(round(own*x)) for x in q]; q[int(np.argmax(q))]+=own-sum(q); W[i]=[(b,x) for b,x in list(w.items())+[(N.index(n),x) for n,x in zip(SQ,q)] if x>0]
    for i,l in enumerate(np.asarray(m.L).tolist()):                      # a shadow grows and shrinks between four points that stand round it
        for d in ('soft','dark'):
            if l==num[d+'L']:
                x,_,z=np.array(m.V[i],float); a=(x-SHC[0])/SHR[0]; b=(z-SHC[2])/SHR[1]; w=[(1+a)/4,(1-a)/4,(1-b)/4,(1+b)/4]; q=[int(round(255*x_)) for x_ in w]; q[int(np.argmax(q))]+=255-sum(q); W[i]=[(N.index(d+c),x_) for c,x_ in zip('LRFB',q) if x_>0]
    return m
if __name__=='__main__':
    m,R,M=body(); soft(m,R); print(m.facts()); m.save('model.bin'); Q=np.array(M.P); man_=[i for i,l in enumerate(M.L) if l=='head']; top=Q[max(man_,key=lambda i:Q[i][1])]; heel=(14+24-48+24)/2; print('crown',top.round(),'heels to crown leans',round(math.degrees(math.atan2(top[2]-heel,top[1])),1)); print({j:np.round(d['pivot']).tolist() for j,d in R.J.items() if j[:1] in 'pwstfan'})
    c=np.array([colour.rgb(paint(k)) for k in M.K]); A=dict(px=1000,sg=1.,lift=1.2)
    view(M.P,M.F,c,'w1.png',turns=((90,5),(40,20)),**A); view(M.P,M.F,c,'w3.png',box=(0,200,-30,75),turns=((90,10),(35,15)),**A); view(M.P,M.F,c,'w4.png',box=(0,200,-30,75),turns=((-60,10),(20,60)),**A)
