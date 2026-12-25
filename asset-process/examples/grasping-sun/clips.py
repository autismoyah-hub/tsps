"""How the sun moves. Run inside build.py (s, R, A, X are there). Hands are always placed in the world; the wheel moves between them."""
import math
from types import SimpleNamespace
from osrskit.rig import key, rot, euler, ease
V=lambda *a:np.array(a,float); sn,cs,TAU=math.sin,math.cos,math.tau; HC=X.HC
BODY=SimpleNamespace(P=s.P,L=s.L); SL=[tuple(np.array(v,float) if i<4 else v for i,v in enumerate(z)) for z in X.SLOT]
W0=[z[0]+V(0,HC,0) for z in SL]                               # the wrists of the stance, in the world
mix=lambda a,b,w:a*(1-w)+b*w
def damp(t,t0,amp,per,life): return 0 if t<t0 else amp*math.exp(-(t-t0)/life)*sn(TAU*(t-t0)/per)
def body(p,at=(0,HC,0),turn=(0,0,0),roll=0.,hub=(0,0,0),hubm=(0,0,0),jaw=0.,tongue=0.):
    """The wheel's middle in the world, its turn (angles or matrix), the ring's roll against it, the face's own turn."""
    R.put(p,'body',at,turn); p['ring']=(0,0,roll); p['hub']=hub; p['hub.move']=hubm; p['shade.move']=(at[0]*.8,0,at[2]*.8); p['jaw']=(-jaw,0,0); p['tongue']=(tongue,0,0); return p
def roots(p,sw=0.,lag=0.,up=0.,keep=1.):
    """The three roots hold to the floor behind: the far halves stay level whatever the wheel does (keep), and are drawn by sw."""
    for n,q in(('rA',1.),('rB',.7),('rC',1.3)): p[n+'0']=(up,sw*q,0); p[n+'1']=(0,lag*q,0)
    return p
TIP={'rA':V(158,HC-256,330),'rB':V(-48,HC-254,270),'rC':V(28,HC-256,196)}
def blend(a,b,w): U_,_,Vt=np.linalg.svd(a*(1-w)+b*w); return U_@Vt
def shortest(u,v):
    u,v=X.unit(u),X.unit(v); w=np.cross(u,v); S_=np.array([[0,-w[2],w[1]],[w[2],0,-w[0]],[-w[1],w[0],0]]); return np.eye(3)+S_+S_@S_/max(1e-3,1+u@v)
def lay_roots(p,w):
    """Each root pulled out from under the wheel along the floor, away from its middle."""
    m=R.world(p,'body')
    for n in TIP:
        a=n+'0'; pv=V(*R.J[a]['pivot']); at=R.world(p,a); ch=TIP[n]-pv; L=np.linalg.norm(ch); o=V(at[0]-m[0],0,at[2]-m[2]); o=X.unit(o) if np.linalg.norm(o)>15 else V(0,0,1); dn=max(-.95,min(.3,-(at[1]-14)/L)); d=o*math.sqrt(1-dn*dn)+V(0,dn,0)
        T=blend(R.frame(p,a)[0],shortest(ch,d),w); q=dict(p); best=None
        for dg in range(-60,61,6):                            # and turned about its own length until it lies lowest
            R.put(q,a,at,X.turnabout(d,dg)@T); q[n+'1']=(0,0,0); lo=R.low(q,BODY,[a,n+'1']); v=abs(lo-1)+abs(dg)*.05
            if best is None or v<best[0]: best=(v,dg)
        R.put(p,a,at,X.turnabout(d,best[1]*w)@T); p[a+'.move']=(0,0,0); p[n+'1']=(0,0,0); lo=R.low(p,BODY,[a,n+'1'])
        if lo<-2: R.put(p,a,at,X.turnabout(np.cross(d,V(0,1,0)),math.degrees(math.asin(min(.5,-lo/L*1.15))))@R.frame(p,a)[0]); p[a+'.move']=(0,0,0)
    return p
def rest_roots(p,sag=14):
    """Each root lies on the floor: turned up while it is under it, let down (by at most `sag` degrees) while it hangs."""
    for n in('rA','rB','rC'):
        for a,lim in((n+'0',75),(n+'1',75)):
            z=p[a]; q=0; j=[a]
            while R.low(p,BODY,j)<-3 and q<lim: q+=1.5; p[a]=(z[0]-q,z[1],0)
            while q==0 and a[-1]=='1' and R.low(p,BODY,j)>4 and z[0]-p[a][0]>-sag: p[a]=(p[a][0]+1.5,z[1],0)
    return p
def slot(p,k,j,d=(0,0,0),shut=0.,tilt=0.,wr=None,pole=None,f=None,n=None):
    """Hand k as in place j, moved by d."""
    w,e,f0,n0,c=SL[j%8]; A.hand(p,k,(W0[j%8] if wr is None else V(*wr))+V(*d),e if pole is None else pole,f0 if f is None else f,n0 if n is None else n,c+shut)
# ---------------------------------------------------------------- idle: he breathes, the rays stir like flame, one after another
def idle(t):
    u=t/100; b=sn(TAU*u); p={}
    body(p,(3*sn(TAU*u+1),HC+3+4*b,0),(-1.5*b,1.6*sn(TAU*u+.8),0),4.5*sn(TAU*u-.5),(1.6*sn(TAU*u-1),2*sn(TAU*u+.4),-3*sn(TAU*u-.5)),(0,0,-2*b),6+5*sn(TAU*u-.7),4*sn(TAU*u-1.6))
    roots(p,3*sn(TAU*u-1),4*sn(TAU*u-2))
    for k in range(8):
        w=sn(TAU*u-k*TAU/8); g=max(0,sn(TAU*u-k*TAU/8+2.2))**2      # each open hand closes on nothing in its turn, round the wheel
        if k in(2,3,4,5): slot(p,k,k)
        else: slot(p,k,k,((15 if k in(0,7) else 6)*w*(1 if k<4 else -1)-(1 if k<4 else -1)*8*g,(8 if k in(0,7) else 20)*sn(TAU*u-k*TAU/8+.9),-12*w-14*g),6*w+36*g)
    return p
R.sampled('idle',lambda t:rest_roots(idle(t)),100,5)
# ---------------------------------------------------------------- walk: the wheel turns one place a step, hand after hand
P_=44; Z=4.                                                   # one step in cycles; units a cycle the client carries him
AIR={3:(.06,.36),5:(.30,.62),4:(.42,.68),1:(.34,.74),2:(.72,.97)}   # when each arm (by the place it leaves) is off the floor
def turn_(u): return 45*key(u,(0,0),(.08,.02),(.42,.52),(.72,1.05),(.82,.985),(.9,1.0),(1,1))
def walk(t):
    u=t/P_; p={}; ro=turn_(u); c=TAU*u; bob=-4+7*cs(2*c-2.2)-5*max(0,sn(c*1-3.6))
    body(p,(9*sn(c+.2),HC+bob,6*sn(c)),(-3+2*sn(2*c),5*sn(c+.1),0),ro,(1.5*sn(2*c-1),0,-7*sn(c-.4)),(0,0,0),5+6*max(0,sn(c-1)),8*sn(c-1.5))
    roots(p,6*sn(c-.6),8*sn(c-1.6))
    for k in range(8):
        j=k; a,b=W0[j],W0[(j+1)%8]; za,zb=Z*t,-Z*(P_-t)       # where the floor has carried the old mark, and where the next one will come from
        S0,S1=SL[j],SL[(j+1)%8]; w=ro/45
        if j in(2,3,4):
            lo,hi=AIR[j]; e=ease((u-lo)/(hi-lo)); at0=a+V(0,0,Z*min(t,lo*P_)); at1=b+V(0,0,-Z*(P_-max(t,hi*P_))); at=mix(at0,at1,e); up=(52 if j!=3 else 50)*sn(math.pi*e)
            q=mix(S0[1]/np.linalg.norm(S0[1]),S1[1]/np.linalg.norm(S1[1]),e)+(V(0,.8,-.5)*sn(math.pi*e) if j==3 else 0); f=mix(S0[2],S1[2],e)+(V(0,-.22,0)*sn(math.pi*e)); n=mix(S0[3],S1[3],e)
            A.hand(p,k,at+V(0,up,0),q,f,n,mix(S0[4],S1[4],e)+26*sn(math.pi*e))
        elif j==5:
            lo,hi=AIR[j]; e=ease((u-lo)/(hi-lo)); at=mix(a+V(0,0,Z*min(t,lo*P_)),b,e)+V(-34,0,0)*sn(math.pi*e); q=mix(S0[1]/np.linalg.norm(S0[1]),S1[1]/np.linalg.norm(S1[1]),e); f=mix(S0[2],S1[2],e)+V(-.5,-.4,0)*sn(math.pi*e)
            A.hand(p,k,at,q,f,mix(S0[3],S1[3],e),mix(S0[4],S1[4],e)+18*sn(math.pi*e))
        elif j==1:
            lo,hi=AIR[j]; e=ease((u-lo)/(hi-lo)); at=mix(a,b+V(0,0,-Z*(P_-max(t,hi*P_))),e)+V(40,16,0)*sn(math.pi*e); q=mix(S0[1]/np.linalg.norm(S0[1]),S1[1]/np.linalg.norm(S1[1]),e)+V(0,.3,.5)*sn(math.pi*e); f=mix(S0[2],S1[2],e)+V(.4,0,-.3)*sn(math.pi*e)
            A.hand(p,k,at,q,f,mix(S0[3],S1[3],e)+V(0,.5,0)*sn(math.pi*e),mix(S0[4],S1[4],e)-10*sn(math.pi*e))
        else:
            l=w; q=mix(S0[1],S1[1],l); x0,x1=a-V(0,HC,0),b-V(0,HC,0); r0,r1=math.hypot(*x0[:2]),math.hypot(*x1[:2]); a0,a1=math.atan2(x0[0],x0[1]),math.atan2(x1[0],x1[1]); aa=a0+((a1-a0+math.pi)%TAU-math.pi)*l; rr=r0+(r1-r0)*l+10*sn(math.pi*l)
            A.hand(p,k,(rr*sn(aa),HC+bob*.6+rr*cs(aa),mix(x0[2],x1[2],l)),q,mix(S0[2],S1[2],l),mix(S0[3],S1[3],l),mix(S0[4],S1[4],l)+10*sn(math.pi*l))
    return p
A.used=0; R.sampled('walk',lambda t:rest_roots(walk(t)),P_,2); print('walk reach',round(A.used,3))

def action(name,f,holds,**k):
    K_,t={},0; A.used=0; A.far={}
    for x in holds: K_[t]=f(t) if name=='death' and t>26 else rest_roots(f(t)); t+=x
    R.clip(name,t,K_,False,holds,'hold',**k); print(name,'reach by arm',{a:round(b,2) for a,b in sorted(A.far.items())})
# ---------------------------------------------------------------- basic attack: the wheel is wound back, then snaps round and its two top arms come down over the face, one behind the other. Hit at 30; 84 long
def strike(t):
    g=key(t,(0,0),(9,.55),(22,1),(27,1.06),(30,0)); h_=key(t,(0,0),(27,0),(29,.6),(31,1),(44,.97),(80,0)); sh=damp(t,31,1,12,8); p={}
    ro=-24*g+36*h_+3*sh; pit=14*g-27*h_+3*sh; at=(-10*g+10*h_,HC+3+12*g-52*h_-4*sh,34*g-92*h_)
    body(p,at,(pit,-9*g+10*h_,0),ro,(4*g-6*h_,4*g-6*h_,10*g-12*h_),(0,0,0),6+8*g+22*h_,-10*g+26*h_-12*sh)
    roots(p,-8*g+12*h_,-8*g+16*h_)
    # planted ones follow the wheel only at the shoulder
    for k in(2,3,4,5): slot(p,k,k)
    C0=V(*at); q=lambda *v:V(*v)
    a0=key(t,(0,tuple(W0[0])),(10,(90,600,60)),(22,(-20,640,150)),(27,(-24,648,160)),(29,(150,330,-240)),(31,(120,46,-262)),(46,(122,44,-260)),(60,(190,330,-190)),(79,tuple(W0[0])))
    a7=key(t,(0,tuple(W0[7])),(10,(-220,560,40)),(22,(-290,470,150)),(27,(-294,472,160)),(30,(-90,440,-190)),(34,(-14,48,-292)),(46,(-14,44,-290)),(64,(-180,380,-170)),(81,tuple(W0[7])))
    w0=key(t,(0,0),(22,-.4),(27,-.5),(31,1),(46,1),(70,0)); w7=key(t,(0,0),(22,-.4),(27,-.5),(34,1),(48,1),(74,0))
    for k,a,w in((0,a0,w0),(7,a7,w7)):
        S_=SL[k]; m=max(w,0); b=max(-w,0); sg=1 if k==0 else -1
        A.hand(p,k,a,mix(V(*S_[1]),V(sg*.9,.9,.3),m)+V(sg*.3,0,-.3)*b,mix(V(*S_[2]),V(sg*.12,-.25,-1),m)+V(0,-.1,.9)*b,mix(V(*S_[3]),V(0,1,-.2),m)+V(0,.6,-.2)*b,S_[4]-22*b*2-10*m)
    for k,sg in((1,1),(6,-1)):                                # the side rays are thrown back as the others come over
        slot(p,k,k,(sg*(18*g-10*h_),30*g-20*h_+(sg*22*h_),30*g+90*h_),-16*g+10*h_)
    return p
action('attack',strike,[3,3,3,4,4,5,5,2,2,3,3,3,4,4,5,5,5,5,5,5,6],priority=6); print('attack reach',round(A.used,2))
# ---------------------------------------------------------------- the big one. Warning, four ticks: a light goes on round the ring every half tick; he rises on his hands, opens every ray, and leans back
LIT=[0,1,2,3,4,5,6,7]
def lights(p,t,every=14):
    for i,k in enumerate(LIT): p[f'sun{k}.fade']=-key(t,(0,0),(every*i+4,0),(every*i+8,1),(200,1),f=lambda e:e)
def warn(t):
    e=key(t,(0,0),(12,.45),(34,1),(120,1)); c=key(t,(0,0),(84,0),(108,1),(120,1)); tr=sn(TAU*t/8)*key(t,(0,0),(30,0),(60,.5),(106,1.6),(120,1.6)); tick=max(0,1-((t%14)-4)/6) if t%14>=4 and t<112 else 0; p={}
    body(p,(0,HC+3+26*e-20*c+2*tick,26*e+40*c),(5*e+13*c+.5*tr,0,.6*tr),2.5*tick*(1-c),(3*e+4*c,0,1.2*tr),(0,0,0),6+16*e+10*c+1.5*tr,-14*e-8*c)
    roots(p,0,4*tr); lights(p,t)
    for k in(2,3,4,5): slot(p,k,k)
    for k in(0,1,6,7):
        sg=1 if k<4 else -1; th=(24 if k in(0,7) else 66)-(4*c if k in(0,7) else 0); r=402*e+(1-e)*0; a_=math.radians(th); tgt=V(sg*398*sn(a_),HC+29+398*cs(a_),30+(30+80*c)*1.); S_=SL[k]
        w=mix(W0[k],tgt,e)+V(sg*2*tr,2.5*tr,0)
        A.hand(p,k,w,mix(V(*S_[1]),V(sg*.4,-.3,1.),e),mix(V(*S_[2]),V(sg*sn(a_),cs(a_),.25+.3*c),e),mix(V(*S_[3]),V(0,.0,1),e),S_[4]-(26+10*c)*e+4*tr)
    return p
# the fall: face down on the tile before him (three tiles ahead of his middle) like a door. Hit at cycle 6. Then the moon looks at the sky until he has hauled himself up
FALL=(0,152,-372)
def fall(t):
    a=key(t,(0,0),(2,.22),(4,.62),(6,1),(34,1),(88,0)); up=key(t,(0,0),(36,0),(60,.55),(96,1)); sh=damp(t,6,1,11,9); p={}
    if t<6: at=key(t,(0,(0,HC+30,40)),(2,(0,HC+50,-50)),(4,(0,HC+10,-220)),(6,FALL),f=lambda e:e); pit=key(t,(0,18),(2,-14),(4,-52),(6,-90),f=lambda e:e)
    else: at=key(t,(6,FALL),(34,(0,150,-372)),(52,(0,205,-300)),(72,(0,246,-90)),(96,(0,HC+3,0))); pit=key(t,(6,-90),(34,-90),(44,-80),(58,-48),(76,-12),(84,2),(96,0))+2*sh
    down=1. if 6<=t<=34 else 0.; body(p,(at[0],at[1]+5*sh,at[2]),(pit,0,0),0,(0,0,0),(0,0,key(t,(0,0),(4,0),(6,18),(34,18),(50,0))),key(t,(0,32),(6,10),(34,12),(60,24),(96,6)),key(t,(0,-22),(6,60),(34,60),(60,0),(96,0)))
    roots(p,0,10*sh); [p.__setitem__(n+'0',(key(t,(0,0),(6,34),(34,34),(70,0)),0,0)) for n in('rA','rB','rC')]
    for k in range(8): p[f'sun{k}.fade']=-key(t,(0,1),(20,1),(44,0),f=lambda e:e)
    for k in range(8):
        S_=SL[k]; sg=1 if k<4 else -1; th=math.radians(X.Q.TH[k]); rad=V(sn(th),0,-cs(th)); hit=V(FALL[0],31,FALL[2])+rad*(330 if k in(0,7,1,6) else 300)+V(0,3*max(0,sh),0); fl=(rad*1.,V(0,1,0),V(rad[0],1.2,rad[2]))
        if k in(2,5): slot(p,k,k,(0,0,0)); continue             # these two never leave the floor: he falls over them and pulls himself back on them
        if k in(3,4):
            hit=V(sg*150,30,-150); w=key(t,(0,0),(2,0),(6,1),(40,1),(66,0)); lift=60*sn(math.pi*key(t,(0,0),(2,0),(6,1),f=lambda e:e))+46*sn(math.pi*key(t,(0,0),(42,0),(66,1),f=lambda e:e))
            A.hand(p,k,mix(W0[k],hit,w)+V(0,lift,0),mix(V(*S_[1]),V(sg*.8,1,.2),w),mix(V(*S_[2]),V(sg*.9,-.1,.35),w),mix(V(*S_[3]),V(0,1,0),w),S_[4]); continue
        w0=R.world(warn_pose,f'hand{k}')
        if t<6: w=key(t,(0,0),(2,.12),(4,.5),(6,1),f=lambda e:e); at_=mix(w0,hit,w)+V(0,150*sn(math.pi*w),0)
        else: w=1-key(t,(6,0),(38+3*(k in(0,7)),0),(84,1)); at_=mix(W0[k],hit,w)+V(sg*50,70,0)*sn(math.pi*w)
        A.hand(p,k,at_,mix(V(*S_[1]),V(rad[0]*.5,1.,rad[2]*.5+.3),w),mix(V(*S_[2]),rad+V(0,-.1,0),w),mix(V(*S_[3]),V(0,1,0),w),S_[4]-14*w)
    return p
# the last eight cycles of the warning ARE the fall, so that he lands on the tick: the hit is cycle 0 of 'slam'
warn_pose=warn(112); action('warn',lambda t:warn(t) if t<113 else fall((t-114)*1.+0.),[4]*28+[2,2,2,2],priority=7); print('warn reach',round(A.used,2))
action('slam',lambda t:fall(t+6),[3,3,4,5,6,7,4,4,4,4,4,4,4,4,4,4,4,4,4,5,4],priority=7); print('slam reach',round(A.used,2))
# ---------------------------------------------------------------- death: a blow; the hands let go; he drops on his rim, runs round like a coin that is falling over, faster and lower, and lies face up: a carved floor again
def tipped(al,ph):
    """Turn that leans the face's direction to `al` degrees from straight up, toward azimuth ph (0: forward)."""
    ax=X.unit((cs(math.radians(ph)),0,sn(math.radians(ph)))); T=X.turnabout(ax,-al) ; return T@rot(90,0,0)
RIM=[j for j in('ring','hub')]
def death(t):
    j_=key(t,(0,0),(3,1),(16,.25),(30,0)); drop=key(t,(0,0),(14,0),(30,.7),(38,1),f=lambda e:e*e); p={}
    al=90+16*j_ if t<30 else key(t,(30,90),(44,58),(56,66),(70,40),(84,46),(97,24),(108,28),(118,12),(127,14),(134,5),(140,6),(146,0),(300,0))
    ph=0 if t<30 else 450*key(t,(30,0),(146,1),f=lambda e:.35*e+.65*e**2.2); 
    ph=min(ph,450) if t<146 else 450
    if t<30: M_=rot(16*j_-8*drop,6*j_,-4*j_); 
    else:
        M_=tipped(al,ph); q=key(t,(30,1),(42,0)); 
        if q>0: E=rot(-8,0,0); M_=X.turnabout((1,0,0),0)@M_ if q==0 else (lambda a,b,w:np.linalg.svd(a*(1-w)+b*w)[0]@np.linalg.svd(a*(1-w)+b*w)[2])(M_,E,q)
    x=(0,HC+3+12*j_-70*drop,24*j_); lim=key(t,(0,0),(8,.1),(34,1)); fade=key(t,(0,0),(60,0),(63,.5),(68,.1),(96,.15),(100,.7),(104,.35),(128,1),(300,1),f=lambda e:e)
    ho=key(t,(0,0),(110,0),(146,1)); body(p,x,M_,key(t,(0,0),(30,0),(146,0)),(0,0,0),(0,0,-46*ho),6+26*j_+8*lim-10*ho,-20*j_+14*lim); p['eye.fade']=fade
    r_=6*j_; roots(p,r_,r_)
    if t>=24:                                                 # the rim always just touches the floor
        for _ in range(3): lo=R.low(p,BODY,RIM); b=p['body.move']; p['body.move']=(b[0],b[1]-lo*1.+(0 if t>38 else max(0,(38-t))*2.),b[2])
    C_=R.world(p,'body'); Mw=R.frame(p,'ring')[0]
    for k in range(8):
        S_=SL[k]; sg=1 if k<4 else -1; sh_=R.world(p,f'arm{k}'); o=sh_-C_; o=V(o[0],0,o[2]); th=math.radians(X.Q.TH[k]); lie=V(sn(th),0,cs(th)); on=np.linalg.norm(o); o=o/on if on>30 else lie; o=X.unit(o*min(1,on/120)+lie*.6)
        far=min(235,math.sqrt(max(900,235**2-max(0,sh_[1]-22)**2)))*(.93+.05*sn(k*2.1)); far=mix(far,246*(.985-.07*((k*5)%4)/3),ho); fl=V(sh_[0],mix(22,13,ho),sh_[2])+o*far
        if t>30: fl=fl+V(0,max(0,sn(TAU*(t-30)/26+k*1.7))*18*key(t,(30,0),(44,1),(110,.7),(140,0)),0)
        start=W0[k]+V(0,0,0)
        if k in(0,1,6,7): start=start+V(sg*30,40,60)*j_
        w=lim if k in(0,1,6,7) else key(t,(0,0),(16,0),(36,1)); at_=mix(start,fl,w)
        for _ in range(5):                                    # no part of an arm in the floor
            A.hand(p,k,at_,mix(V(*S_[1]),mix(V(o[0]*.3,1,o[2]*.3)+V(0,0,.2),V(-o[2],.12,o[0])*(1 if k%2 else -1),ho*.93),w),mix(V(*S_[2]),o+V(0,-.12,0),w),mix(V(*S_[3]),V(0,.2,0)+V(0,-1.2,0)*(1 if k in(0,1,6,7) else 0)+V(0,1,0)*(0 if k in(0,1,6,7) else 1),w),mix(S_[4],22+8*sn(k*1.3),w)+(-20*j_ if k in(0,1,6,7) else 0))
            lo=R.low(p,BODY,[f'fore{k}',f'hand{k}',f'claw{k}'])
            if lo>=-3 or t<20: break
            at_=at_+V(0,-lo*.8,0)
    return lay_roots(p,key(t,(26,0),(48,1))) if t>26 else p
action('death',death,[3,3,3,3,4,4,4,4,4]+[4]*14+[3]*20+[60],loop_frames=1,priority=10); print('death reach',round(A.used,2),'lowest',round(R.low(death(146),BODY),1))
# 22 December, evening: a real one's hips and shoulders laid under the fall (osrskit.onto); names, lengths and the hit as they were
from osrskit.onto import onto
print(onto(R,BODY,['warn','slam'],'chop',120,2*HC*.62,pelvis='body',chest=None,limbs=[(f'arm{k}',f'fore{k}',f'hand{k}') for k in range(8)],k=.65,turn=1.,rock=14,wait=50,stand=36,clear=[f'arm{k}' for k in range(8)]))
if __name__=='__main__': R.write('clips')
