"""The one minute without wind: `lull` (down), `calm` (loop), `lift` (up again). Same skeleton, same model as build.py; idle, walk and attack are not touched.
A key is a STATE: angles of what turns freely, and places for what is held: feet, fists, hooves, rope. `state_of` reads one out of a clip's pose, `pose_of` solves it back, so that a clip
begun on idle's first key begins exactly there."""
_src=open('build.py').read().split("if __name__=='__main__':")[0].replace("m.save('model.bin'); ",""); exec(compile(_src,'build.py','exec'))
_c=open('clips.py').read(); exec(compile(_c[:_c.index("R.sampled('idle'")].replace("if R.write","if 0 and R.write"),'clips.py','exec'))
from osrskit.rig import euler
HIM=['pelvis','waist','chest','neck','head','jaw','beard','beard2','beard3','hair','skirt','skirtL','skirtR']; HER=['cneck','chead','cjaw','ctail','ctail2','ctail3','cearL','cearR']; LG=[n+k for n,_ in CLEGS for k in ('','1','2')]
Zero=(0.,0.,0.); A3=lambda v: np.array(v,float)
def state_of(p):
    s={j:A3(p.get(j,Zero)) for j in HIM+HER+LG+['cow']}; s['pm']=A3(p['pelvis.move']); a,b=A3(R.world(p,'handR',FR_)),A3(R.world(p,'handL',FL_)); s['H']=a; s['d']=(a-b)/np.linalg.norm(a-b)
    for e in 'LR': s['foot'+e]=A3(R.world(p,'foot'+e)); s['tip'+e]=A3(euler(R.frame(p,'foot'+e)[0]))
    s['at']=A3(R.world(p,'cow')); s['P']=np.array([R.world(p,n) for n in LINKS]); return s
WT=m.d['bone_weights']; BN=list(R.J); VR=np.asarray(m.V,float)*[1,-1,1]; LAB=np.asarray(m.L); NUM=R.numbers()
def mesh(p):
    F=[R.frame(p,j) for j in BN]+[(np.eye(3),np.zeros(3))]; V=np.zeros_like(VR); I_=[[] for _ in F]; X=[[] for _ in F]
    for i,w in enumerate(WT):
        for b,x in w: I_[b].append(i); X[b].append(x/255)
    for (M_,t_),i,x in zip(F,I_,X):
        if i: V[i]+=(VR[i]@M_.T+t_)*np.array(x)[:,None]
    return V
FP={e:np.array([M.P[i] for i,l in enumerate(M.L) if l=='foot'+e])-J0['foot'+e] for e in 'LR'}; HP={n:np.array([M.P[i] for i,l in enumerate(M.L) if l==n+'2'])-J0[n+'2'] for n,_ in CLEGS}
def ankle(e,x,z,tip,up=0.):
    """where the ankle is when the foot, tipped by `tip`, touches the floor (or hangs `up` over it)"""
    return np.array((x,up+.6-(FP[e]@rot(*tip).T)[:,1].min(),z))
def hoof(p,n,at,tip=0.):
    """a hoof's middle on `at` (x, up, back), its sole flat; at[1]: how high it is lifted; tip: toe down"""
    h,ax=HF[n]; T=rot(tip,0,0)@turn(ax,(0,-1,0)); k=np.array((at[0],0,at[2]))+T@(J0[n+'2']-h); k[1]=at[1]+1-(HP[n]@T.T)[:,1].min(); r=R.reach(p,(n,n+'1',n+'2'),k,(0,0,-1.)); R.put(p,n+'2',R.world(p,n+'2'),T); p[n+'2.move']=(0,0,0); return r
SEG=None
def hang(a,c,side=16.,seg=None):
    """a rope of ten points between fist and collar that keeps its length: a true hanging curve, and what is too much lies on the floor"""
    l=(seg or SEG)/9; n=10; q=np.linspace(0,1,n); D_=np.linalg.norm(c-a); X=a+(c-a)*q[:,None]; free=max(0,9*l-D_)
    if free<=0: return X
    X[:,1]-=np.sin(np.pi*q)*free*.45; X[:,0]+=np.sin(2*np.pi*q)*side*min(1,free/90); X[:,1]=np.maximum(X[:,1],FLO); od=np.arange(0,n-1,2); ev=np.arange(1,n-1,2)
    for it in range(900):
        g=1.2 if it<500 else 1.2*(1-(it-500)/400)**2+.004; X[1:-1,1]-=g
        for _ in range(4):
            for i in (od,ev):
                v=X[i+1]-X[i]; L_=np.linalg.norm(v,axis=1)+1e-9; w0=(i>0)*1.; w1=(i+1<n-1)*1.; k=((L_-l)/L_/(w0+w1))[:,None]*v; X[i]+=k*w0[:,None]; X[i+1]-=k*w1[:,None]
            X[1:-1,1]=np.maximum(X[1:-1,1],FLO)
    return X
FLO=5.
def lay_rope(p,P):
    Q=[J0[n] for n in LINKS]; tan=lambda X,i: X[min(i+1,NR-1)]-X[max(i-1,0)]
    for i,n in enumerate(LINKS): p[n]=(0,0,0); R.put(p,n,P[i],turn(tan(Q,i),tan(P,i)))
REACH={}
def slerp(A,B,w):
    M_=A.T@B; c=max(-1,min(1,(np.trace(M_)-1)/2)); a=math.acos(c)
    if a<1e-6: return A
    v=np.array((M_[2,1]-M_[1,2],M_[0,2]-M_[2,0],M_[1,0]-M_[0,1]))/(2*math.sin(a)); K=np.array(((0,-v[2],v[1]),(v[2],0,-v[0]),(-v[1],v[0],0))); a*=w; return A@(np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K)
def swing(A,B,w):
    """a leg bone folded back comes down past the vertical, never over the top"""
    f=lambda M_: math.degrees(math.atan2(M_[2,1]-M_[1,2],M_[1,1]+M_[2,2])); a,b=f(A),f(B); d=(b-a+180)%360-180; d=d-360 if d>90 else d; return rot(a+d*w,0,0)@slerp(rot(a,0,0).T@A,rot(b,0,0).T@B,w)
def legmix(n,p,q,w):
    """between two ways her leg is held, each bone turned the short way as seen from her trunk, not from the bone above"""
    A=B=C=np.eye(3); o={}
    for j in (n,n+'1',n+'2'): A=A@rot(*p[j]); B=B@rot(*q[j]); N_=swing(A,B,w); o[j]=euler(C.T@N_); C=N_
    return o
def pose_of(s,tag=None):
    """s['sit'] 0 to 1: the knees point ahead, or up; s['on'] {leg: place}: hooves that are held to a place; s['rope']: how much of the idle's own rope (s['P'], from its fist and collar) is left in the hanging one"""
    p={j:tuple(s[j]) for j in HIM+HER+LG+['cow']}; p['pelvis.move']=tuple(s['pm']); si=s.get('sit',0.)
    for e in 'LR':
        q=1 if e=='L' else -1; r=R.reach(p,('thigh'+e,'shin'+e,'foot'+e),s['foot'+e],(q*(.12+.2*si),.15+1.1*si,-1+.75*si)); R.put(p,'foot'+e,s['foot'+e],tuple(s['tip'+e])); p['foot'+e+'.move']=(0,0,0); REACH['foot'+e,tag]=r
    a,b=hands(p,s['H'],s['d']); REACH['armR',tag]=np.linalg.norm(a-s['H']); p['cow.move']=(0,0,0); p['cow.move']=tuple(s['at']-R.world(p,'cow'))
    for n,at in s.get('on',{}).items():
        w=s.get('onw',{}).get(n,1.); q=dict(p); REACH[n,tag]=hoof(q,n,at)
        if w<1: q=legmix(n,p,q,w)
        p.update({j:q[j] for j in (n,n+'1',n+'2')})
    a,b,c=A3(R.world(p,'handR',FR_)),A3(R.world(p,'handL',FL_)),A3(R.world(p,'cneck',C0)); w=s.get('rope',1.); d=(a-b)/np.linalg.norm(a-b); P=s['P'].copy(); q_=np.linspace(0,1,10)[:,None]; P[2:]=P[2:]+(a-P[2])*(1-q_)+(c-P[-1])*q_; P[1]=b; P[0]=tail_of(b,d)
    if w<1: X=hang(a,c); P[2:]=P[2:]*w+X*(1-w); P[0]=P[0]*w+(b-d*12+A3((5,-26,2)))*(1-w); X=P[2:]
    P[:,1]=np.maximum(P[:,1],FLO); lay_rope(p,P); hg=min(1,max(0,(c[1]-72)/328)); shade(p,s['size'] if s.get('size') else .72+.28*hg,.92*(1-hg)**2 if hg<.9 else 0.); return p
Z0=state_of(idle(0)); SEG=float(np.linalg.norm(np.diff(Z0['P'][2:],axis=0),axis=1).sum()); Z0['size']=1.
_e=pose_of(Z0); _i=idle(0); START_ERR=np.abs(mesh(_e)-mesh(_i)).max(); print('MEAS idle read and solved back, furthest point off',round(float(START_ERR),3),'rope',round(SEG,1))
# --- clips
K3=lambda t,*k: A3(key(t,*k)); mix=lambda a,b,w: A3(a)*(1-w)+A3(b)*w; bump=lambda t,a,b: math.sin(math.pi*min(1,max(0,(t-a)/(b-a))))
unit3=lambda v: A3(v)/np.linalg.norm(v)
damp=lambda t,t0,per,dec: math.exp(-(t-t0)/dec)*math.sin(math.tau*(t-t0)/per) if t>t0 else 0.
GY=106.; AT=A3((0,GY,-274.))
HOME={n:A3((J0[n][0]+np.sign(J0[n][0])*4,0,J0[n][2]-J0['cow'][2]+AT[2]+(9 if n[1]=='F' else -10))) for n,_ in CLEGS}
SIT=dict(pelvis=(-35,0,0),waist=(6,0,0),chest=(-9,0,0),neck=(8,0,0),head=(9,0,0),jaw=(-2,0,0),beard=(-29,0,0),beard2=(-11,0,0),beard3=(-6,0,0),hair=(-22,0,0),skirt=(32,0,0),skirtL=(4,-9,-46),skirtR=(2,0,34),pm=(0,-67,42),H=(0,71,-46),d=(0,-.45,-.89),tipL=(72,0,0),tipR=(66,0,0),sit=1.)
COWG=dict(cow=(0,0,0),cneck=(4,0,0),chead=(4,0,0),cjaw=(0,0,0),ctail=(-50,0,0),ctail2=(-10,0,0),ctail3=(14,0,0),cearL=(16,0,0),cearR=(16,0,0),at=AT)
def base():
    s=dict(Z0); s.update({k:A3(v) if k!='sit' else v for k,v in {**SIT,**COWG}.items()}); s['d']=unit3(s['d']); s['footL']=ankle('L',56,-31,s['tipL']); s['footR']=ankle('R',-53,-27,s['tipR']); s['rope']=0.; s['size']=None; s['on']={n:v.copy() for n,v in HOME.items()}; s['onw']={}; return s
CN=384; LOOK='cFR'; SD=np.sign(J0[LOOK][0]); DX=22.*SD
STEPS=[('cFR',198,208,1),('cHR',209,219,1),('cFL',220,229,1),('cHL',230,239,1),('cFL',251,260,0),('cHL',261,270,0),('cFR',271,281,0),('cHR',282,292,0)]
def calm_s(t):
    """one thing at a time: she looks at a hoof; left and right; four hooves to the side and back; chews at him; he tilts his head and tugs once"""
    s=base(); br=S_(t,96); add=lambda j,*v: s.__setitem__(j,s[j]+A3(v))
    add('chest',.9*br,0,0); add('neck',-.4*br,0,0); add('head',-.4*br,0,0); add('H',0,.8*br,.3*br); add('beard',-.5*br,0,0); add('at',0,.5*S_(t,128,1.)-.5*S_(0,128,1.),0)
    w=E_(t,(0,0),(36,0),(50,1),(88,1),(102,0),(CN,0)); add('cneck',26*w,-16*SD*w,0); add('chead',22*w,-15*SD*w,-6*SD*w)                    # the hoof
    l=E_(t,(0,0),(54,0),(62,1),(70,.75),(78,1),(84,1),(94,0),(CN,0)); s['on'][LOOK]=s['on'][LOOK]+A3((0,13*l,7*l)); add('at',-1.5*SD*l,0,-2*l)
    y=E_(t,(0,0),(114,0),(126,1),(144,1),(160,-1),(178,-1),(190,0),(CN,0)); add('cneck',-2*abs(y),20*y,0); add('chead',0,20*y,3*y)          # left, right
    c={n:0. for n,_ in CLEGS}
    for n,a,b,on in STEPS:
        u=ease((t-a)/(b-a)); 
        if t>=a: c[n]=DX*(u if on else 1-u)
        if a<t<b: s['on'][n]=s['on'][n]+A3((0,9*bump(t,a,b),0))
    for n in c: s['on'][n]=s['on'][n]+A3((c[n],0,0))
    xs=lambda q: np.mean([DX*(ease((q-a)/(b-a)) if on else 0)-(DX*ease((q-a)/(b-a)) if not on else 0) for _,a,b,on in STEPS])*4 /2
    x=np.mean([xs(t+o) for o in (-2,2,6)]); sw=sum((-1 if (J0[n][0]>0) else 1)*1.8*bump(t,a,b) for n,a,b,_ in STEPS); add('at',x+sw,-4*E_(t,(0,0),(188,0),(200,1),(284,1),(296,0),(CN,0)),0); wy=E_(t,(0,0),(190,0),(200,1),(240,.7),(250,.7),(284,1),(296,0),(CN,0))
    add('cneck',13*wy,-6*SD*wy*(1 if t<246 else -1)*1.,0) if 0 else add('cneck',13*wy,0,0); add('chead',10*wy,-9*SD*E_(t,(0,0),(190,0),(200,1),(238,1),(254,-1),(284,-1),(296,0),(CN,0)),0); add('neck',0,.10*x,0); add('head',0,.12*x,0)
    ch=E_(t,(0,0),(298,0),(303,1),(326,1),(331,0),(CN,0)); s['cjaw']=A3((max(0,S_(t-300,10))*9*ch,3*ch*S_(t-300,10,1.2),0)); lk=E_(t,(0,0),(294,0),(302,1),(364,1),(376,0),(CN,0)); add('cneck',-5*lk,0,0); add('chead',-3*lk,0,0)
    ti=E_(t,(0,0),(332,0),(341,1),(362,1),(374,0),(CN,0)); add('head',3*ti,6*ti,23*ti); add('neck',0,0,8*ti); add('beard',0,0,-9*ti)
    tg=E_(t,(0,0),(345,0),(350,1),(354,.9),(362,0),(CN,0)); add('H',0,27*tg,17*tg); add('chest',5*tg,0,0); s['d']=unit3(s['d']+A3((0,.42*tg,0)))
    st=E_(t,(0,0),(349,0),(353,1),(362,.6),(374,0),(CN,0)); add('cneck',-7*st,0,0); add('at',0,0,2.5*st); add('cearL',16*st,0,0); add('cearR',16*st,0,0); add('chead',2*st,0,0)
    tl=E_(t,(0,0),(134,0),(142,1),(150,-1),(158,.4),(166,0),(CN,0)) if 0 else 0.; return s
LN=130
def lull_s(t):
    i=state_of(idle(t)); c=calm_s(0); s=dict(c); wi=E_(t,(0,1),(3,.95),(20,0),(LN,0))                                                                  # wi: what is left of the wind
    hold={j:mix(Z0[j],i[j],wi) for j in HIM+HER+LG+['cow','pm','H','d','at','footL','footR','tipL','tipR']}                                              # the idle, dying down into its first key
    k=lambda *q: E_(t,*q)
    # he: leans on nothing, waves once, sits down hard at 56
    for j,q in dict(pelvis=((0,0),(12,0),(30,7),(42,13),(56,-26),(60,-41),(66,-32),(74,-35),(LN,-35)),waist=((0,0),(12,0),(30,5),(42,7),(56,8),(60,-2),(67,8),(76,6),(LN,6)),chest=((0,0),(12,0),(28,5),(40,8),(50,4),(56,-4),(61,-17),(69,-7),(78,-9),(LN,-9)),
        neck=((0,0),(14,0),(30,-8),(42,-10),(54,2),(61,2),(70,9),(80,8),(LN,8)),head=((0,0),(14,0),(30,-10),(42,-12),(54,0),(61,-9),(71,13),(82,9),(LN,9))).items():
        f=E_(t,(0,0),(46,0),(60,1),(LN,1)); s[j]=mix(hold[j],0*hold[j],f)+A3((k(*q),0,0))
    s['chest']=s['chest']+A3((0,k((0,0),(18,0),(28,7),(38,-8),(50,0),(LN,0)),k((0,0),(20,0),(32,4),(42,-3),(52,0),(LN,0)))); s['head']=s['head']+A3((0,0,k((0,0),(22,0),(34,5),(48,-3),(60,0),(LN,0))))
    pq=K3(t,(0,(0,0,0)),(12,(0,0,0)),(30,(0,-5,13)),(42,(0,-14,30)),(56,(0,-59,44)),(58,(0,-67,44)),(63,(0,-61,43)),(69,(0,-66.3,42)),(74,(0,-67,42)),(LN,(0,-67,42)))
    if 42<t<56: x=(t-42)/14; pq=A3((0,-14-47*x**1.9,30+14*x**.8))
    s['pm']=hold['pm']*(1-E_(t,(0,0),(40,0),(56,1),(LN,1)))+pq
    up={'L':bump(t,42,63)*24+bump(t,63,70)*3,'R':bump(t,37,61)*27+bump(t,61,68)*4}; tp={'L':k((0,0),(40,0),(52,60),(58,84),(66,70),(72,72),(LN,72)),'R':k((0,0),(35,0),(48,56),(56,80),(64,64),(70,66),(LN,66))}
    for e,a,b in (('L',41,62),('R',36,60)):
        w=E_(t,(0,0),(a,0),(b,1),(LN,1)); tip=A3((tp[e],0,0)); g=ankle(e,0,0,tip)[1]; g0=ankle(e,0,0,(0,0,0))[1]; z=mix(hold['foot'+e],c['foot'+e],w); s['foot'+e]=A3((z[0],hold['foot'+e][1]+(g-g0)+up[e] if w<1 else c['foot'+e][1]+(g-ankle(e,0,0,c['tip'+e])[1])+up[e],z[2])); s['tip'+e]=hold['tip'+e]*(1-w)+tip
    s['sit']=E_(t,(0,0),(42,0),(56,1),(LN,1))
    s['H']=hold['H'] if t<=10 else K3(t,(10,hold['H']),(20,(0,210,-48)),(29,(-16,230,-20)),(37,(16,226,-6)),(46,(4,184,-20)),(56,(0,100,-48)),(60,(0,64,-48)),(66,(0,77,-46)),(74,(0,71,-46)),(LN,(0,71,-46)))
    s['d']=unit3(hold['d'] if t<=10 else K3(t,(10,hold['d']),(20,(0,.75,-.66)),(29,(-.38,.72,-.58)),(37,(.42,.72,-.55)),(46,(.1,.5,-.86)),(56,(0,-.1,-1)),(62,(0,-.5,-.87)),(70,c['d']),(LN,c['d'])))
    # what the wind held up sinks and swings out
    hw=lambda z: sum(z[j][0] for j in ('pelvis','waist','chest','neck','head')); lean=.55*(hw(s)-hw(c)); f=E_(t,(0,0),(5,0),(26,1),(LN,1))
    for j,a,b in (('beard',9,0),('beard2',12,3),('beard3',14,6)): s[j]=mix(hold[j],c[j]-(A3((lean,0,0)) if j=='beard' else 0),f)+A3((-a*damp(t,22+b,20,9)-a*.9*damp(t,57+b*.5,15,8),0,0))
    s['hair']=mix(hold['hair'],c['hair'],f)
    s['skirt']=mix(hold['skirt'],A3((-26,0,0)),E_(t,(0,0),(6,0),(28,1),(LN,1)))*(1-E_(t,(0,0),(42,0),(57,1),(LN,1)))+c['skirt']*E_(t,(0,0),(42,0),(57,1),(LN,1))+A3((9*damp(t,57,12,6),0,0))
    for e in 'LR': j='skirt'+e; s[j]=mix(hold[j],c[j],E_(t,(0,0),(38,0),(55,1),(LN,1)))
    # she: sinks like a leaf, stops a moment over the ground, drops
    sm=lambda x: x*x*(3-2*x); y0,LANDT=hold['at'][1],86
    if t<=78: x=min(1,max(0,(t-4)/70)); y=y0+(166-y0)*sm(x)
    elif t<=LANDT: y=166+(GY-166)*((t-78)/(LANDT-78))**2
    else: y=k((LANDT,GY),(90,GY-17),(98,GY+1.5),(105,GY),(LN,GY))
    w=E_(t,(0,0),(8,0),(74,1),(LN,1)); s['at']=A3((mix(hold['at'],AT,w)[0]+9*math.sin(math.tau*(t-6)/46)*bump(t,6,76),y,mix(hold['at'],AT,w)[2])); s['cow']=mix(hold['cow'],c['cow'],E_(t,(0,0),(6,0),(80,1),(LN,1)))+A3((k((0,0),(14,0),(34,5),(60,-3),(78,2),(LANDT,0),(LN,0)),0,-5*math.sin(math.tau*(t-10)/46)*bump(t,8,78)))
    f=E_(t,(0,0),(5,0),(26,1),(LN,1)); nod=k((0,0),(LANDT,0),(90,1),(97,-.25),(105,0),(LN,0)); down=k((0,0),(26,0),(44,1),(76,1),(LANDT,.1),(92,0),(LN,0))
    for j,g,a in (('cneck',15,16),('chead',12,14),('cjaw',0,4)): s[j]=mix(hold[j],c[j],E_(t,(0,0),(8,0),(40,1),(LN,1)))+A3((g*down+a*nod,0,0))
    for j,a,b in (('ctail',7,0),('ctail2',10,2),('ctail3',12,4)): s[j]=mix(hold[j],c[j]-(A3((10*(1-E_(t,(0,0),(70,0),(LANDT,1),(LN,1))),0,0)) if j=='ctail' else 0),f)+A3((-a*damp(t,20+b,24,10)+a*1.1*k((0,0),(80,0),(88+b/2,1),(94+b/2,-.12),(103,0),(LN,0)),0,0))
    for j in ('cearL','cearR'): s[j]=mix(hold[j],c[j],f)+A3((22*k((0,0),(80,0),(88,1),(95,-.2),(102,0),(LN,0)),0,0))
    for j in LG: s[j]=hold[j]
    s['on']={n:HOME[n]+(s['at']-AT if t<LANDT else 0)*A3((1,1,1)) for n in HOME}; s['onw']={n:E_(t,(0,0),(34+o,0),(76+o/2,1),(LN,1)) for (n,_),o in zip(CLEGS,(0,3,6,8))}
    s['P']=i['P']; s['rope']=E_(t,(0,1),(2,1),(18,0),(LN,0)); return s
TN=124; TAUT=76
def lift_s(t):
    c=calm_s(0); i=state_of(idle((t-TN)%N)) if t<TN else dict(Z0); s=dict(c); k=lambda *q: E_(t,*q)
    puff=k((0,0),(8,0),(18,.34),(26,.12),(34,.5),(40,.38),(54,1),(TN,1)); g=lambda j,w: mix(c[j],i[j],w)
    for j in ('beard','beard2','beard3','hair'): s[j]=g(j,puff)
    pt=k((0,0),(4,0),(14,.36),(23,.14),(31,.55),(37,.42),(50,1),(TN,1))
    for j in ('ctail','ctail2','ctail3','cearL','cearR'): s[j]=g(j,pt)
    # she: fore hooves, hind hooves, and up
    F,HD=44,55; y=k((0,GY),(34,GY),(40,GY-6),(47,GY+2),(HD,GY+7)) if t<=HD else None
    if y is None: x=min(1,(t-HD)/(TAUT-HD)); y=GY+7+(383-GY-7)*(x**1.35)
    s['at']=A3((g('at',k((0,0),(HD,0),(104,1),(TN,1)))[0],float(y),g('at',k((0,0),(40,0),(HD,.05),(TAUT,.66),(TN,1)))[2])); w=k((0,0),(60,0),(98,1),(TN,1)); s['cow']=mix(c['cow'],i['cow'],w)+A3((k((0,0),(36,0),(41,3),(50,-11),(HD+2,-13),(72,3),(86,-3),(TN,0)),0,k((0,0),(52,0),(64,6),(78,-5),(92,2),(TN,0))))
    for j,a in (('cneck',1.),('chead',.8)): s[j]=g(j,k((0,0),(58,0),(100,1),(TN,1)))+A3((a*k((0,0),(12,0),(20,-9),(34,-9),(41,8),(50,-8),(64,9),(84,0),(TN,0)),0,0))
    s['cjaw']=g('cjaw',k((0,0),(80,0),(TN,1)))
    for j in LG: s[j]=i[j]
    ref=lambda q: lift_at(q); s['on'],s['onw']={},{}
    for n,_ in CLEGS:
        q=F if n[1]=='F' else HD; s['on'][n]=HOME[n]+(leg_shift(n,s,t,q) if t>q else 0); s['onw'][n]=1-E_(t,(0,0),(q+1,0),(q+26,1),(max(TN,q+27),1))
    # he: the rope draws straight and pulls him up
    for j,q in dict(pelvis=((0,0),(TAUT,0),(86,-10),(96,3),(108,0),(TN,0)),waist=((0,0),(TAUT,0),(87,-9),(99,4),(110,0),(TN,0)),chest=((0,0),(TAUT,0),(88,-8),(101,6),(112,0),(TN,0)),neck=((0,0),(30,0),(44,4),(74,9),(92,4),(108,0),(TN,0)),head=((0,0),(30,0),(44,6),(74,13),(92,6),(108,0),(TN,0))).items(): s[j]=g(j,k((0,0),(80,0),(108,1),(TN,1)))+A3((k(*q),0,0))
    s['jaw']=g('jaw',k((0,0),(60,0),(TN,1)))
    fw=lambda a,b: E_(t,(0,0),(a,0),(b,1),(TN,1))
    for e,a,b,h in (('L',74,86,9),('R',83,94,8)):
        w=fw(a,b); tip=mix(c['tip'+e],i['tip'+e],fw(a-3,b)); gd=ankle(e,0,0,tip)[1]; z=mix(c['foot'+e],i['foot'+e],w); s['tip'+e]=tip; s['foot'+e]=A3((z[0],gd+h*bump(t,a,b)+(i['foot'+e][1]-ankle(e,0,0,i['tip'+e])[1])*w,z[2])) if t<TN else i['foot'+e]
    pm=[(0,c['pm']),(TAUT,c['pm']),(83,c['pm']+A3((0,4,-9))),(93,(0,-36,-10)),(103,(0,-8,-14)),(114,i['pm']+A3((0,0,3))),(TN,i['pm'])]; s['pm']=K3(t,*pm); s['sit']=1-fw(84,106)
    s['H']=K3(t,(0,c['H']),(60,c['H']),(TAUT,(0,116,-58)),(81,(0,142,-74)),(92,(0,176,-84)),(103,i['H']+A3((0,2,-14))),(114,i['H']),(TN,i['H'])); s['d']=unit3(K3(t,(0,c['d']),(50,c['d']),(TAUT-2,(0,.62,-.78)),(84,(0,.76,-.65)),(103,i['d']),(TN,i['d'])))
    if t>TAUT:                                                                # the rope is out: she is on the end of it, and he hangs on the other
        col=lambda z,h: (A3(z['at'])+rot(*z['cow'])@(J0['cneck']-J0['cow'])+rot(*z['cow'])@rot(*z['cneck'])@(C0-J0['cneck']))-h; v0=_taut(); v1=col(i,i['H']); w=ease((t-TAUT)/(TN-14-TAUT)); v=unit3(mix(unit3(v0),unit3(v1),w))*(np.linalg.norm(v0)*(1-w)+np.linalg.norm(v1)*w+3.*bump(t,TAUT,TN-14)**.5); s['at']=s['at']+(s['H']+v-(col(s,s['H'])+s['H']))
    for j,a,b in (('skirt',84,106),('skirtL',78,98),('skirtR',82,102)): s[j]=g(j,fw(a,b))
    s['skirt']=s['skirt']+A3((5*puff*beat(t,TN,.4)*(1-fw(88,106)),0,0)); s['P']=i['P']; s['rope']=fw(100,118); return s
_tt={}
def _taut():
    if 0 not in _tt: z=lift_s(TAUT); _tt[0]=A3(z['at'])+rot(*z['cow'])@(J0['cneck']-J0['cow'])+rot(*z['cow'])@rot(*z['cneck'])@(C0-J0['cneck'])-z['H']; print('MEAS rope at the pull',round(float(np.linalg.norm(_tt[0])),1),'of',round(SEG,1))
    return _tt[0]
def leg_shift(n,s,t,q):
    """how far the place where this leg grows has gone since its hoof left the floor: the hoof goes with it"""
    if (n,q) not in _sh: _sh[n,q]=root(n,lift_s(q))
    return root(n,s)-_sh[n,q]
_sh={}; root=lambda n,s: A3(s['at'])+rot(*s['cow'])@(J0[n]-J0['cow'])
CLIPS={'lull':(lull_s,LN,[2]*51+[4]*7,False),'calm':(calm_s,CN,[4]*96,True),'lift':(lift_s,TN,[4]*4+[2]*54,False)}
CLR={}
for j,(ax,st) in {'skirt':(0,3.),'skirtL':(2,-4.),'skirtR':(2,4.),'ctail3':(0,3.)}.items(): CLR[j]=(np.where(LAB==NUM[j])[0],ax,st)
def clear(s,p):
    """cloth and tail give way to the floor: turned out, or up, until nothing of them is under it"""
    ch=False
    for j,(I_,ax,st) in CLR.items():
        lo=lambda: min(float(sum((R.frame(p,BN[b])[0]@VR[i]+R.frame(p,BN[b])[1])*(w/255) for b,w in WT[i])[1]) for i in I_)
        for _ in range(22):
            v=lo()
            if v>-.6: break
            best=None; a0=p[j]; z_=min(4,max(.8,-v*.5))
            for d in ((z_,0,0),(-z_,0,0),(0,0,z_),(0,0,-z_)):
                p[j]=tuple(x+y for x,y in zip(a0,d)); u=lo(); best=(u,p[j]) if best is None or u>best[0] else best
            p[j]=best[1]
    return p
def keys_of(n):
    f,T,H_,loop=CLIPS[n]; assert sum(H_)==T,(n,sum(H_),T); at=[sum(H_[:i]) for i in range(len(H_))]; K={}
    for i,t in enumerate(at): last=i==len(at)-1 and not loop; K[t]=pose_of(f(T if last else t),(n,t)); clear(None,K[t])
    if n=='lull': K[at[0]]=idle(0); K[at[-1]]=clear(None,pose_of(calm_s(0),(n,T)))
    if n=='lift': K[at[0]]=clear(None,pose_of(calm_s(0),(n,0))); K[at[-1]]=idle(0)
    return K
if __name__=='__main__':
    R.clips.clear(); LOWS={}
    for n in CLIPS: K=keys_of(n); R.clip(n,CLIPS[n][1],K,loop=CLIPS[n][3],hold=CLIPS[n][2],ease='hold')
    R.write('clips',weighted=True)
