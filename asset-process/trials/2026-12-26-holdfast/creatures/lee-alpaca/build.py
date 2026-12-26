"""The body drawn by hand (body_build.py) gets its skeleton, a walk and an idle."""
import sys; import os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','scripts')); from facet import *; import math
import body_build as bb
from osrskit.rig import Rig, gait, carriage, more, key
from osrskit.onto import strut
s=bb.s; DZ=-42.
for i in range(len(s.P)): s.P[i]=(s.P[i][0],s.P[i][1],s.P[i][2]-DZ)
def lab(i):
    l=s.L[i]; x,u,z=s.P[i]; z=z+DZ; S='L' if x>0 else 'R'
    if l=='head' and z>-96 and abs(x)>=16 and u>162: return 'ear'+S
    if l=='head' and z<-112 and u>158: return 'fringe'
    if l in ('chest','neck') and z<-88 and u<112: return 'breast'
    if l=='chest' and abs(x)>=30 and u<120: return 'lock'+S
    return l
s.L=[lab(i) for i in range(len(s.P))]
R=Rig('alpaca'); J=lambda n,p,at: R.joint(n,p,(at[0],at[1],at[2]-DZ)); legs=[]
J('pelvis',None,(0,126,46)); J('loin','pelvis',(0,126,10)); J('chest','loin',(0,122,-24)); J('neck','chest',(0,134,-84)); J('neck2','neck',(0,144,-98)); J('head','neck2',(0,158,-108)); J('jaw','head',(0,143,-122)); J('fringe','head',(0,180,-116)); J('tail','pelvis',(0,134,68)); J('breast','chest',(0,120,-88))
for q,S_ in ((1,'L'),(-1,'R')): J('ear'+S_,'head',(q*18,172,-100)); J('lock'+S_,'chest',(q*24,126,-50))
for q,S_ in ((1,'L'),(-1,'R')):
    for n,up,pts,bend in (('H'+S_,'pelvis',((23,132,46),(24,57,60),(24,17,49)),1),('F'+S_,'chest',((21,150,-40),(23,45,-46),(23,16,-47)),-1)):
        js=[n+str(i) for i in range(3)]
        for i,(j,(x,y,z)) in enumerate(zip(js,pts)): J(j,js[i-1] if i else up,(q*x,y,z))
        legs.append((js,(q*pts[2][0],0,pts[2][2]-DZ),{'HL':0.,'HR':.5,'FL':.22,'FR':.72}[n],bend))
def together(m):
    """locks with corners of their own at one place are borne by the same bones: no slit opens between them"""
    at={}; [at.setdefault(tuple(v),[]).append(i) for i,v in enumerate(m.V.astype(int).tolist())]; W=m.d['bone_weights']
    for I in at.values():
        if len(I)>1:
            t={}
            for i in I:
                for b,w in W[i]: t[b]=t.get(b,0)+w
            t=sorted(t.items(),key=lambda q:-q[1])[:4]; n=sum(w for _,w in t); q=[[b,w*255//n] for b,w in t]; q[0][1]+=255-sum(w for _,w in q)
            for i in I: W[i]=[(b,w) for b,w in q if w>0]
R.pins(s); m=s.finish(R.numbers(),quiet=True); R.soften(m,2,rigid=['HL2','HR2','FL2','FR2']); together(m); m.save('model.bin'); print(m.facts())
B=Body.start('model.bin',185); B.v=np.asarray(m.V,float)*[1,-1,1]; B.f=np.asarray(m.F)[:,[0,2,1]]; num={v:k for k,v in R.numbers().items()}; B.joint=[num.get(int(x),'chest') for x in m.L]; B.look('bind.png',joints=True) if 'look' in sys.argv else None
back,CY=140,36; S=math.sin; T=2*math.pi
base=carriage(legs,back,'heavy',between=['loin'],neck=['neck','neck2'],head='head',tail=['tail'],low=.04)
def trunk(u): return more(base(u),fringe=(3.2*S(2*T*u-1.2),0,1.5*S(T*u-.6)),breast=(2.2*S(2*T*u-1.6),0,2*S(T*u-.9)),lockL=(2*S(2*T*u-1.4),0,0),lockR=(2*S(2*T*u-1.4),0,0),earL=(2*S(2*T*u-1.8),0,0),earR=(2*S(2*T*u-1.8),0,0))
g=gait(R,legs,CY,4.0,.55,13,trunk); R.sampled('walk',g,CY,2); print('reach',g.reach)
strut(R,B.skin(),'walk','bear',back,between=['loin'],neck=['neck','neck2'],head='head',limbs=[l[0] for l in legs],k=.35,flex=1.,lift=1.1)
N=120
def idle(t):
    a=T*t/N; gu=key(t,(0,0),(46,0),(58,1),(70,.55),(78,.8),(104,0),(120,0)); late=key(t,(0,0),(48,0),(62,1),(73,.5),(83,.9),(110,0),(120,0)); sh=late*S(T*t/12)
    ch=max(0,S(T*t/20)) if t<40 or t>=110 else 0                       # it chews, and stops while the gust is on it
    p={'pelvis.move':(0,-1.2+.5*S(a),1.5-8.5*gu),'pelvis':(-.2*gu,0,.5*S(a)),'loin':(.4*S(a)-.2*gu,0,0),'chest':(.7*S(a-.3)-.4*gu,.6*S(a),0),'neck':(.6*S(a-.6)-1.5*gu,.8*S(a-.4),0),'neck2':(.5*S(a-.7)-1*gu,.6*S(a-.5),0),'head':(-1.2*S(a-.9)-1.5*gu,1.8*S(a-.7),.8*sh),
       'fringe':(1.5*S(a-1)+11*late+2.5*sh,0,1.2*sh),'breast':(1.*S(a-1)+7*late+1.5*sh,0,1.*sh),'lockL':(1.*S(a-1.2)+8*late+2*sh,0,0),'lockR':(1.*S(a-1.5)+8*late-2*sh,0,0),
       'earL':(-1.*S(a)-5*late+2*sh,-4*late,0),'earR':(-1.*S(a)-5*late-2*sh,4*late,0),'jaw':(-4*ch,2*ch*(1 if t%40<20 else -1),0),'tail':(1.5*S(a)-5*late+2*sh,0,2*sh)}
    p['pelvis']=(p['pelvis'][0],p['pelvis'][1]-2.5,p['pelvis'][2]+1.5); p['neck']=(p['neck'][0],p['neck'][1]+7,p['neck'][2]); p['neck2']=(p['neck2'][0],p['neck2'][1]+6,0); p['head']=(p['head'][0],p['head'][1]+6,p['head'][2]+2)
    OFF={'FL':(2,0,-14),'FR':(-1,0,8),'HL':(1,0,13),'HR':(-3,0,-13)}
    [R.plant(p,l[0],l[1],tuple(np.add(l[1],OFF[l[0][0][:2]])),l[3]) for l in legs]; return p
R.sampled('idle',idle,N,4); R.write('clips',weighted=True)
