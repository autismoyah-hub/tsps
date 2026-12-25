"""How he moves. Heavy and upright like a statue that has learned to walk; the windows always arrive late. Run inside build.py (R, s, PV are there)."""
import math
from types import SimpleNamespace
from osrskit.rig import gait, key, rot, euler, blow, fall, more
sn,cs,TAU=math.sin,math.cos,math.tau; V=lambda *a:np.array(a,float)
BODY=SimpleNamespace(P=s.P,L=s.L); LEG={n:(['leg'+n,'shin'+n,'foot'+n],(PV['foot'+n][0],0.,PV['foot'+n][2]-18)) for n in 'LR'}
sym=lambda p,j,a,y,r:p.update({j+'L':(a,y,r),j+'R':(a,-y,-r)})
def reach(p,n,hand,pole,wrist=(0,0,0)):
    """Arm by its hand: the wrist goes to `hand` (world), the elbow toward `pole` (a direction)."""
    A0,B0,C0=(V(*PV[k+n]) for k in ('arm','fore','hand')); S=R.world(p,'arm'+n); T_=V(*hand); la,lb=np.linalg.norm(B0-A0),np.linalg.norm(C0-B0); d=T_-S; L=np.linalg.norm(d); l=min(max(L,abs(la-lb)+4),(la+lb)*.985); d/=L
    q=V(*pole); q-=d*(q@d); q/=np.linalg.norm(q); c=(la*la+l*l-lb*lb)/(2*la*l); E=S+d*la*c+q*la*math.sqrt(max(0,1-c*c)); H=S+d*l
    def fr(u,v): u=u/np.linalg.norm(u); w=np.cross(u,v); w/=np.linalg.norm(w); return np.stack((u,np.cross(w,u),w),1)
    n0=B0-A0,C0-B0; q0=(B0-A0)-(C0-A0)*((B0-A0)@(C0-A0))/((C0-A0)@(C0-A0)); M1=fr(E-S,q)@fr(n0[0],q0).T; M2=fr(H-E,q)@fr(n0[1],q0).T
    R.put(p,'arm'+n,S,M1); p['arm'+n+'.move']=(0,0,0); R.put(p,'fore'+n,E,M2); p['fore'+n+'.move']=(0,0,0); p['hand'+n]=wrist; return L/(la+lb)
def feet(p,L=(0,0,0),Rr=(0,0,0)):
    for n,o in (('L',L),('R',Rr)):
        l,f=LEG[n]; R.plant(p,l,f,(f[0]+o[0],f[1]+o[1],f[2]+o[2]),-1,tip=o[3] if len(o)>3 else 0); a=p['foot'+n]; p['foot'+n]=(a[0],-R_yaw(p),a[2])
    return p
def R_yaw(p): return p.get('pelvis',(0,0,0))[1]
def damp(t,t0,amp,per,life): return 0 if t<t0 else amp*math.exp(-(t-t0)/life)*sn(TAU*(t-t0)/per)
def wing_w(p,a,y,r):
    """Both wings stood in the world, whatever the back does under them."""
    for q,n in ((1,'L'),(-1,'R')): R.put(p,'w1'+n,R.world(p,'w1'+n),(a,q*y,q*r)); p['w1'+n+'.move']=(0,0,0)
SL,SR=(0,0,-52),(0,0,50)                                       # he stands with the left foot ahead
HL,HR=V(196,352,-108),V(-206,322,-48); PL,PR=V(1,-.1,.7),V(-1,-.1,.7)
def idle(t,k=1.):
    u=t/100; b=sn(TAU*u)*k; w=sn(TAU*u-.9)*k; z=sn(TAU*u-1.7)*k
    p={'pelvis.move':(2*b,-15-2.2*w,0),'pelvis':(-3,8,0),'spine':(-6+1.2*b,-4,0),'chest':(-7+2.2*b,-7,0),'neck':(-3-1.2*w,2,0),'head':(7-1.6*z,6+3*sn(TAU*u+.6)*k,2*w),'jaw':(-3-3*z,0,0),'tab':(8+3*w,-4,0),'tabB':(-3-2*w,0,0)}
    sym(p,'sh',0,0,-3*b); sym(p,'w1',-2+1.5*b,2-4*w,-2-2.4*w); sym(p,'f1',0,0,-4-3*z); sym(p,'g1',0,-3*z,-3*z); sym(p,'f2',0,0,-2-2*z); sym(p,'g2',0,-3*z,0); sym(p,'f3',0,0,-1.5*z); sym(p,'claw',7*z,0,0)
    reach(p,'L',HL+V(0,5*w,3*b),PL,(6*z,0,0)); reach(p,'R',HR+V(0,5*z,3*b),PR,(6*w,0,0)); return feet(p,SL,SR)
R.sampled('idle',idle,100,5)
# ---- walk: a slow stamping stride; hips over the standing foot, chest against the hips, wings sag at each footfall
def body(u):
    c=cs(TAU*u); m=TAU*(u-.31); up=cs(2*m); lag=cs(2*m-1.3); late=cs(2*m-2.2)
    p={'pelvis.move':(11*cs(m),-24+8*up,0),'pelvis':(-4,-7*c,2.5*cs(m)),'spine':(-7,6*c,-2*cs(m)),'chest':(-8-2*lag,9*c,-2.5*cs(m)),'neck':(-2-2*lag,-3*c,0),'head':(7+3*late,-5*c,2*cs(m)),'jaw':(-3-3*late,0,0),'tab':(16+7*lag,0,0),'tabB':(-8-6*lag,0,0)}
    sym(p,'sh',0,0,3*lag); sym(p,'w1',-2-2.5*lag,1-3*late,-2-4*lag); sym(p,'f1',0,0,-4-4*late); sym(p,'g1',0,-4*late,-3*late); sym(p,'f2',0,0,-2-3*late); sym(p,'g2',0,-5*late,0); sym(p,'f3',0,0,-2*late); sym(p,'claw',6*late,0,0)
    reach(p,'L',(200,346+10*max(0,-c),-62+50*c),PL,(8*sn(TAU*u),0,0)); reach(p,'R',(-200,346+10*max(0,c),-62-50*c),PR,(-8*sn(TAU*u),0,0)); return p
legs=[(LEG['L'][0],LEG['L'][1],0.,-1),(LEG['R'][0],LEG['R'][1],.5,-1)]
g=gait(R,legs,72,4.0,.62,34,body,tip=20)
def walk(t): p=g(t); [p.__setitem__('foot'+n,(p['foot'+n][0],-R_yaw(p),p['foot'+n][2])) for n in 'LR']; return p
R.sampled('walk',walk,72,3)
def action(name,f,holds,**k):
    K_,t={},0
    for x in holds: K_[t]=f(t); t+=x
    R.clip(name,t,K_,False,holds,'hold',**k)
def mix(a,b,w): return tuple(x*(1-w)+y*w for x,y in zip(a,b))
# ---- attack: the left claw is drawn back and high, then one rake across the front. Hit at cycle 34; 88 long
BL=blow(R,BODY,[(LEG[n][0],LEG[n][1],None,-1) for n in 'LR'],[('arm'+n,'fore'+n,'hand'+n) for n in 'LR'],PV['armL'][1],'swing',side=1,length=76,hit=.46,k=.9,between=['spine'],neck=['neck'],head='head',stand=idle(0))
def rake(t):
    p=BL(t); g,h,T_=BL.top,BL.hit,BL.length; k=lambda *q:key(t,*q)
    more(p,jaw=(k((0,0),(g-4,-6),(g+3,-24),(h+16,-18),(T_,0)),0,0),tab=(k((0,0),(g,4),(h+2,24),(h+20,10),(T_,0)),0,0),tabB=(k((0,0),(g,-4),(h+3,-14),(T_,0)),0,0),shL=(0,0,k((0,0),(g,-14),(h,6),(h+20,4),(T_,0))),
        clawL=(k((0,0),(g-2,-26),(h-2,-14),(h+3,30),(h+18,26),(T_,0)),0,0),handL=(k((0,0),(g-2,-24),(h-2,10),(h+3,20),(T_,0)),0,0))
    o=k((0,0),(g-4,1),(g,1.1),(h+4,-.5),(h+16,-.35),(T_,0)); l=k((0,0),(g,1),(h,1.1),(h+8,-.7),(h+22,-.4),(T_,0))        # windows: open with the gather, fall shut 6 late; stood in the world so that the back does not swing them
    if 0<t<T_:
        yw=max(-6,euler(R.frame(p,'chest')[0])[1]+3)
    for n,q_ in (('L',1),('R',-1)): p['f1'+n]=(0,0,q_*(-4-18*l)); p['g1'+n]=(0,q_*8*l,q_*-8*l); p['f2'+n]=(0,0,q_*(-2-10*l)); p['g2'+n]=(0,q_*7*l,0); p['f3'+n]=(0,0,q_*-5*l)
    if 0<t<T_:                                                             # and their tips stay out of the floor: more spread until they do
        for q_,n in ((1,'L'),(-1,'R')):
            for x in range(0,40,3):
                R.put(p,'w1'+n,R.world(p,'w1'+n),(-17-7*o,q_*(2-14*o)+1.1*yw,q_*(-2-12*o-x))); p['w1'+n+'.move']=(0,0,0)
                if R.low(p,BODY,[j+n for j in ('w1','f1','g1','f2','g2','f3')])>-3: break
    return p
action('attack',rake,BL.hold); print('blow',BL.top,BL.hit,BL.reach,BL.worst)
# ---- the big one. Warning: four game ticks; he rears and the windows open to their full height, trembling
def warn(t):
    e=key(t,(0,0),(10,.22),(34,1),(120,1)); l=key(t,(0,0),(8,0),(42,1),(120,1)); c=key(t,(0,0),(92,0),(114,1),(120,1)); tr=sn(TAU*t/8)*key(t,(0,0),(40,0),(56,.6),(108,1.3),(120,1.3))
    p={'pelvis.move':(0,-15+13*e-20*c,10*e+16*c),'pelvis':(-3+4*e+3*c,8*(1-e),0),'spine':(-6+11*e+6*c,-4*(1-e),0),'chest':(-7+17*e+9*c,-7*(1-e)+.6*tr,0),'neck':(-3+6*e-10*c,2*(1-e),0),'head':(7+9*e-14*c,6*(1-e)+1.2*tr,0),'jaw':(-3-25*l-6*c+1.5*tr,0,0),'tab':(8-6*e,0,0),'tabB':(-3-10*e,0,0)}
    sym(p,'sh',0,0,-12*e-8*c); wing_w(p,-14*(1-l)+4*l+12*c+.7*tr,2-24*l+20*c,-2-17*l-9*c); p['light.fade']=-key(t,(0,0),(22,0),(60,.5),(112,.86),(120,.86)); sym(p,'f1',0,0,-4-32*l-6*c+1.5*tr); sym(p,'g1',0,-4*l,-12*l+2*tr); sym(p,'f2',0,0,-2-18*l-4*c+tr); sym(p,'g2',0,-3*l,-6*l+1.5*tr); sym(p,'f3',0,0,-6*l+tr); sym(p,'claw',-28*l+3*tr,0,0)
    a=V(*mix(HL,(286,470,-60),e))+V(-20,110,60)*c; b=V(*mix(HR,(-286,470,-60),e))+V(20,110,60)*c; reach(p,'L',a+V(0,2*tr,0),V(.6,-.8,.6),(-18*e,0,0)); reach(p,'R',b+V(0,-2*tr,0),V(-.6,-.8,.6),(-18*e,0,0)); return feet(p,SL,SR)
action('warn',warn,[5]*4+[4]*25)
# impact: the two windows slam shut round whoever stands before him and both fists meet the floor, at cycle 5; 84 long
def hit(t):
    a=key(t,(0,0),(2,.42),(5,1),(24,.98),(84,0)); wa=key(t,(0,0),(2,.45),(5,1),(28,.98),(84,0)); d=damp(t,5,1,14,9); zero=(0,0,0)
    W0,I=warn(120),idle(0); H={'pelvis.move':(0,-62,-26),'pelvis':(-12,0,0),'spine':(-18,0,0),'chest':(-20,0,0),'neck':(8,0,0),'head':(20,0,0),'jaw':(-34,0,0),'tab':(40,0,0),'tabB':(-24,0,0)}
    sym(H,'sh',0,0,4); sym(H,'f1',0,-46,-15); sym(H,'g1',6,-42,-16); sym(H,'f2',0,-30,-6); sym(H,'g2',0,-22,0); sym(H,'f3',0,-16,0); sym(H,'claw',10,0,0)
    F=W0 if t<5 else I; w=lambda j_:j_.startswith(('arm','fore','hand','leg','shin','foot','w1','light')); p={j_:mix(F.get(j_,zero),H.get(j_,zero),wa if j_[0] in 'fg' else a) for j_ in set(F)|set(H) if not w(j_)}
    p['chest']=(p['chest'][0]+3*d,*p['chest'][1:]); f0=(16,-2,-28) if t<5 else (-14,2,-2); wing_w(p,*mix(f0,(-10,-52,4),wa)); [p.__setitem__('w1'+n,(p['w1'+n][0]+4*d,p['w1'+n][1],p['w1'+n][2]+(3*d if n=='L' else -3*d))) for n in 'LR']
    p['light.fade']=-key(t,(0,.86),(8,.9),(34,0),(84,0))
    f=(266,580,0) if t<5 else tuple(HL); g_=(-f[0],f[1],f[2]) if t<5 else tuple(HR)
    reach(p,'L',mix(f,(112,60,-215),a),V(1,.3,.3) if a>.3 else PL,(-20*a,0,0)); reach(p,'R',mix(g_,(-112,60,-215),a),V(-1,.3,.3) if a>.3 else PR,(-20*a,0,0)); return feet(p,SL,SR)
action('slam',hit,[2,3,3,3,4,5,6,6,6,6,6,7,7,7,7,6])
# ---- death: a blow, the right knee gives, he catches himself on his hands, the windows go out of true and he lies under them
FL=fall(R,BODY,[(LEG[n][0],LEG[n][1],None,-1) for n in 'LR'],[('arm'+n,'fore'+n,'hand'+n) for n in 'LR'],PV['armL'][1],'flat',side=1,length=170,pace=1.5,between=['spine'],neck=['neck'],head='head',stand=idle(0),also=['jaw','shL','shR'])
def death(t):
    p=FL(t); k=lambda *q:key(t,*q); a_,k_,s_,d_,r_=FL.arch,FL.knees,FL.sway,FL.down,FL.rest; j_=k((0,0),(a_*.4,1),(FL.reel,.7),(k_,0)); kn=k((0,0),(FL.reel,0),(k_,1)); f_=k((0,0),(s_,0),(d_+3,1)); tw=sn(TAU*t/11)*k((0,0),(k_,0),(k_+4,1),(s_,1),(d_,0))
    more(p,jaw=(-26*j_-8*kn-8*f_,0,0),clawL=(-20*j_+14*kn,0,0),clawR=(-20*j_+14*kn,0,0),tab=(30*kn-50*f_,0,0),tabB=(-20*kn+14*f_,0,0),shL=(0,0,-8*j_),shR=(0,0,8*j_))
    sym(p,'f1',0,2*f_,-4-22*j_+14*kn*(1-f_)+12*f_); sym(p,'g1',0,0,14*kn*(1-f_)-10*f_); sym(p,'f2',0,0,-2-10*j_+8*kn*(1-f_)-6*f_); sym(p,'g2',0,0,8*kn*(1-f_)); sym(p,'f3',0,0,4*kn)
    if t>0:                                                                # the windows: flung open, out of true, then flat over him (angles found by lay.py)
        o=(-18-8*j_-10*kn+tw,-6+9*j_+6*kn,-2-20*j_+14*kn); z=(-149,62,-80)
        for q_,n in ((1,'L'),(-1,'R')): v=mix(o,z,f_); R.put(p,'w1'+n,R.world(p,'w1'+n),(v[0],q_*v[1],q_*v[2])); p['w1'+n+'.move']=(0,0,0)
        while R.low(p,BODY,['tab'])<-2 and p['tab'][0]>-80: p['tab']=(p['tab'][0]-4,0,0)
    return p
action('death',death,FL.hold,loop_frames=1); print('fall',FL.arch,FL.knees,FL.down,FL.rest,FL.lowest)
# 22 December, evening: a real one's hips, chest and head laid under the big moves (osrskit.onto); names, lengths and hits as they were
from osrskit.onto import onto
print(onto(R,BODY,['warn','slam'],'smash',125,PV['armL'][1],between=['spine'],neck=['neck'],head='head',limbs=[LEG[n][0] for n in 'LR']+[['arm'+n,'fore'+n,'hand'+n] for n in 'LR'],k=.42,late=2,clear=[a+n for a in ('f1','f2','f3','g1','g2') for n in 'LR'],keep=['w1L','w1R'],hang=dict(tab=20,tabB=22)))
from osrskit.onto import strut
print(strut(R,BODY,'walk','minotaur',PV['armL'][1],between=['spine'],neck=['neck'],head='head',limbs=[LEG[n][0] for n in 'LR'],k=1.2,flex=1.3,lift=1.6,hang=dict(tab=20,tabB=22)))
print('walk reach',round(g.reach,3)); R.write('clips')
if __name__!='x': print('PV',{k:tuple(round(float(x)) for x in PV[k]) for k in ('pelvis','chest','armL','foreL','handL','legL','shinL','footL','w1L','f1L')})
