E_=lambda t,*k: key(t,*k)
N=200
CY,DU=54,.56
def step(u):
    """one foot through a stride: (how far back, how high, tip); down it goes back at the travel's speed"""
    half=4*CY*DU/2; u%=1
    if u<DU: return -half+2*half*u/DU,0,(9*(1-u/.08) if u<.08 else 0)                          # he brakes: the heel comes first
    s=(u-DU)/(1-DU); e=s*s*(3-2*s); return half-2*half*e,15*math.sin(math.pi*s)**.8,(-15*math.sin(math.pi*min(1,s*1.7)) if s<.59 else 9*math.sin(math.pi/2*(s-.59)/.41))
LEGS3=[(('thighL','shinL','footL'),(44,0,0),None,-1),(('thighR','shinR','footR'),(-42,0,0),None,-1)]
CARR=carriage(LEGS3,215,'biped',between=['waist'],neck=['neck'],head='head',duty=DU,low=0,bob=.03,side=.035,hips=9,shoulders=9,roll=4,nod=4)
def wlk(t,base=None):
    u=(t/CY)%1; p=dict(CARR(u)) if base is None else base; bz=-4
    if base is None: p['skirt']=(3,4*math.cos(math.tau*u),0)
    if base is None: flutter(p,t,CY,1.1); 
    a,b=step(u),step(u+.5); c2=math.cos(math.tau*2*(u-.08)); mv=p.get('pelvis.move',(0,0,0))
    tuck(p,t,CY,1.,16); p['cjaw']=chew(t,24); p['chead']=(3*S_(t,CY/2),7*S_(t,CY,.6),0); p['cneck']=(0,4*S_(t,CY,.6),0); p['jaw']=(-2,0,0); p['beard']=(p['beard'][0]+3,*p['beard'][1:])
    kw=dict(H=(mv[0]*.6,mv[1]*.5-3,3*c2-14),el=-3+2.2*math.cos(math.tau*2*(u-.2)),yaw=2.5*S_(t,CY,.4),L=1,sag=5,wave=1.6,t=t/CY,ft=dict(L=(-6,a[1],a[0]+bz-14),R_=(6,b[1],b[0]+bz+48),tipL=a[2],tipR=b[2]),cow=(1+2*S_(t,CY/2)+.4*beat(t,CY,.3),3*S_(t,CY,.2),3.5*S_(t,CY,1.)+.8*beat(t,CY,1.1,10)))
    return stance(p,**({**dict(lean=-5,sink=4,back=-17),**kw} if base is None else kw))
LAND=np.array((0,65.,-192.)); LJ=[n+k for n,_ in CLEGS for k in ('','1','2')]
def legs_of(w,on,dz=0):
    """from drawn up to standing; on: the hooves are on the floor and stay there"""
    def f(p):
        if on: stand(p,dz=dz); return
        if w<=0: return
        q=dict(p); q['cow']=(0,0,0); q['cneck']=(0,0,0); q['cow.move']=(0,0,0); q['cow.move']=tuple(LAND-R.world(q,'cneck',C0)); stand(q); r=between({j:p.get(j,(0,0,0)) for j in LJ},{j:q[j] for j in LJ},w); p.update(r)
    return f
AL=60; HIT=30
def attack(t):
    """held, wound up, and down: she hangs back while he hauls, falls most of the way in the last six cycles, her legs give way, one short rebound, and the wind has her again"""
    p={}; tuck(p,t,AL,1.,14)
    if t<=16: c=(0,E_(t,(0,400),(9,414),(16,396)),E_(t,(0,-275),(9,-284),(16,-279)))
    elif t<=HIT: x=(t-16)/(HIT-16); c=(0,396-331*x**3.4,-279+87*x**1.7)
    else: c=(0,E_(t,(HIT,65),(32,48),(36,56.5),(38,70),(40,106),(48,318),(54,395),(AL,400)),E_(t,(HIT,-192),(36,-193),(40,-208),(48,-264),(54,-279),(AL,-275)))
    on=HIT<=t<=36; w=E_(t,(0,0),(19,0),(28,1),(39,1),(49,0),(AL,0)); squash(p,E_(t,(0,1),(HIT-1,1),(32,.85),(33,.85),(36,1.02),(40,1),(AL,1)))
    fold=E_(t,(0,0),(9,-22),(12,-17),(20,14),(HIT,-60),(34,-88),(37,-66),(43,-8),(48,9),(54,4),(AL,0)); sk=E_(t,(0,0),(9,-9),(20,11),(HIT,36),(34,47),(38,22),(44,-9),(50,3),(AL,0)); bk=E_(t,(0,0),(9,-23),(20,12),(HIT,14),(34,14),(44,-30),(51,3),(AL,0))
    H=E_(t,(0,(0,0,0)),(9,(0,20,-36)),(13,(0,18,-24)),(20,(0,-20,16)),(HIT,(0,-108,-16)),(34,(0,-126,-26)),(37,(0,-96,-36)),(43,(0,10,-42)),(50,(0,8,-8)),(AL,(0,0,0)))
    st=E_(t,(0,0),(8,0),(17,1),(43,1),(54,0),(AL,0)); up=lambda a,b: max(0,math.sin(math.pi*min(1,max(0,(t-a)/(b-a)))))
    tw=E_(t,(0,0),(9,9),(20,-10),(HIT,6),(45,-7),(AL,0)); p['chest']=(0,tw,0); p['pelvis']=(0,-tw*.5,0); p['skirt']=(E_(t,(0,0),(9,-4),(20,12),(HIT,26),(34,37),(44,2),(50,9),(AL,0)),0,0); p['head']=(E_(t,(0,0),(9,8),(20,-2),(HIT,12),(34,20),(44,2),(50,7),(AL,0)),-tw*.4,0)
    p['chead']=(E_(t,(0,0),(16,-8),(HIT,-12),(33,18),(38,-6),(50,0),(AL,0)),E_(t,(0,0),(HIT,0),(37,10),(46,0),(AL,0)),0); p['cneck']=(E_(t,(0,0),(24,-8),(HIT,-6),(33,20),(38,-2),(44,0),(AL,0)),0,0)
    v=C0-J0['cneck']; c=np.array(c,float)+rot(*p['cneck'])@v-v                              # her neck nods, her trunk stays where it is
    hgt=min(1,max(0,(c[1]-65)/335)); pit=E_(t,(0,0),(9,-5),(16,2),(24,18),(HIT-1,0),(37,0),(45,17),(53,6),(AL,0))
    flutter(p,t,AL,1.2); whip=lambda *k: E_(t,(0,0),*k,(50,0),(AL,0)); ears=whip((24,8),(HIT,14),(33,32),(37,-5),(42,5))
    p['cearL']=(ears,0,0); p['cearR']=(ears,0,0)
    p=more(p,ctail2=(whip((24,5),(HIT,10),(33,24),(38,-10),(43,4)),0,0),ctail3=(whip((24,5),(HIT,8),(34,26),(39,-14),(44,5)),0,0))
    return stance(p,lean=fold,sink=sk,back=bk,H=H,collar=c,sag=E_(t,(0,16),(9,8),(14,0),(27,0),(33,22),(37,22),(42,2),(52,2),(AL,16)),wave=E_(t,(0,2.5),(10,0),(HIT,0),(33,5),(38,3),(43,0),(AL,2.5)),t=t/AL,
        ft=dict(L=(5*st,14*up(8,17)+10*up(43,54),28*st),R_=(0,7*up(40,48),-9*E_(t,(0,0),(40,0),(48,1),(AL-3,0),(AL,0))),tipL=-6*up(8,17)-6*up(43,54)),cow=(pit,0,E_(t,(0,0),(9,7),(20,-4),(HIT-1,0),(37,0),(46,-7),(54,4),(AL,0))),size=.72+.28*hgt,dark=.92*(1-hgt)**2 if hgt<.9 else 0,legs=legs_of(w,on))
def idle(t):
    g=E_(t,(0,0),(104,0),(118,1),(130,.86),(142,1),(168,.0),(N,0)); after=E_(t,(0,0),(112,0),(126,1),(150,.9),(178,0),(N,0))
    look=E_(t,(0,0),(14,0),(26,27),(50,27),(64,-26),(88,-26),(102,0),(N,0)); quiet=1-g
    p={}; tuck(p,t,N,1+.8*g,14+12*g); flutter(p,t,N,1+.8*g)
    p['chead']=(2*S_(t,N/4)*(1-g)-1.5*g,look*.5,0); p['cneck']=(0,look*.7,0); p['cjaw']=chew(t,25,1.25*E_(t,(0,1),(100,1),(108,0),(150,0),(162,1),(N,1)))
    p['head']=(1.2*S_(t,N/2,1)+3*g,2*S_(t,N/2,1.),0); p['jaw']=(-1.5-1.5*S_(t,N/4),0,0); p['chest']=(1.2*S_(t,N/4),1.5*S_(t,N,.4),0)
    slide=E_(t,(0,0),(106,0),(118,1),(148,1),(162,0),(N,0)); up=max(0,math.sin(math.pi*min(1,max(0,(t-148)/14)))) if 148<t<162 else 0
    return stance(p,lean=.8+1.0*S_(t,N/2)+9*after-3*(g>0)*0,sink=1.5+1.5*S_(t,N/4)+6*after,back=2*S_(t,N/2,.3)-9*E_(t,(0,0),(106,0),(117,1.3),(132,.9),(150,.8),(168,0),(N,0))+5*after*(t>130)*0,side=2.5*S_(t,N,.5),
        H=(1.0*S_(t,N/2),2*S_(t,N/4,.5)+7*g,-2*S_(t,N/2)-5*g),el=1.1*S_(t,N/4,-.4)+(.22+.25*g)*beat(t,N,0,10)+9*g,yaw=2.2*S_(t,N/2,1.)*quiet,L=-1+4*g,sag=15.5*quiet+.5,wave=2.6*quiet+.9*g*S_(t,6.25) if 0 else 2.6*quiet+.8*g,t=t*4/N if g<.05 else t*4/N,
        ft=dict(R_=(0,9*up,-14*slide),tipR=-8*up+5*E_(t,(0,0),(106,0),(112,1),(120,0),(N,0))),cow=((1.8*S_(t,N/4,.6)-1)*(1-g)-4.5*g+.4*beat(t,N,.3),3*S_(t,N/2,.4),3.5*S_(t,N/4,.2)+(.7+.8*g)*beat(t,N,1.1,10)),size=1+.08*g+.02*S_(t,N/4))
def down(t):
    """the minute without wind: she stands on the grass before him, the rope hangs, his skirt and beard hang, and he stoops to her"""
    p={}; q=.12; p['chead']=(6*S_(t,N)+3*S_(t,N/3,1),14*S_(t,N,.8),0); p['cneck']=(5+4*S_(t,N,.3),5*S_(t,N,.8),0); p['cjaw']=chew(t,25,1.2); p['head']=(24+2*S_(t,N/2,1),3*S_(t,N/2),0); p['jaw']=(-2,0,0)
    flutter(p,t,N,q); p['beard']=(-78,0,0); p['beard2']=(-12,0,0); p['hair']=(-20,0,0); p['skirt']=(24,0,0); p=more(p,ctail=(-58,0,0),ctail2=(-16+5*S_(t,N/4),9*S_(t,N/2),0),ctail3=(-6+4*S_(t,N/4,1),12*S_(t,N/2,.6),0))
    return stance(p,lean=-24+1.2*S_(t,N/2),sink=2+S_(t,N/4),back=16,H=(0,-62+3*S_(t,N/2),18),collar=(0,65.,-196.),sag=24,wave=1.5,t=t/N,ft=dict(L=(5,0,14),R_=(0,0,-6)),cow=(0,0,0),size=1.,dark=.92,legs=legs_of(1,True))
R.sampled('down',down,N,5)
R.write('clips',weighted=True)
