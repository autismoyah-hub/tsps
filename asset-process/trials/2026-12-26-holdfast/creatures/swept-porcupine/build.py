"""The body drawn by hand (body_build.py) gets its skeleton, a walk and an idle. K: the whole made smaller."""
import sys; import os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','scripts')); from facet import *; import math
import body_build as bb
from osrskit.rig import Rig, gait, carriage, more, key
from osrskit.onto import strut
K=.88
m0=bb.m; of={v:k for k,v in bb.s.numbers.items()}; lab=[of[int(x)] for x in m0.L]; v0=np.asarray(m0.V,float)*[1,-1,1]*K; dz=(v0[:,2].max()+v0[:,2].min())/2; dx=(v0[:,0].max()+v0[:,0].min())/2; print(sorted(set(lab)))
B=Body.start('model.bin',float(np.ptp(v0[:,1]))); print('shift',dx,dz)
B._labv=v0-[dx,v0[:,1].min(),dz]; B._lab=np.array(lab)
LONG={'quill':(1.12,1,0),'quillL1':(1.2,2,2),'quillL2':(.9,3,-2),'quillR1':(.84,-1,-1),'quillR2':(1.08,-3,1)}
def lived(v,lab):
    """no two quills alike: each its own length and set, the rows a little uneven"""
    v=v.copy(); z0=100*K-dz; roof=v[:,1]>44*K
    for q,(f,x,u) in LONG.items():
        k=np.array([l==q for l in lab]); t=np.clip((v[k,2]-z0)/60,0,1.6); v[k]=np.c_[v[k,0]+x*t,v[k,1]+u*t,z0+(v[k,2]-z0)*f]
    x,u,z=v[roof].T; q=np.clip((u-44*K)/14,0,1)*np.clip((z+dz+118*K)/30,0,1); v[roof]=np.c_[x+q*3.4*np.sin(z/27+x/13+.6),u+q*2.2*np.sin(z/21-x/9+1),z]; return v
b0=B.v.copy(); j=cKDTree(B._labv).query(b0)[1]; B.v=lived(b0,B._lab[j]); B._labv=lived(B._labv,B._lab)
R=Rig('porcupine'); J=lambda n,p,at: R.joint(n,p,(at[0]*K,at[1]*K,at[2]*K-dz)); legs=[]
J('pelvis',None,(0,54,58)); J('loin','pelvis',(0,56,14)); J('chest','loin',(0,52,-34)); J('neck','chest',(0,38,-88)); J('head','neck',(0,28,-106)); J('jaw','head',(0,14,-118))
J('earL','head',(17,26,-106)); J('earR','head',(-17,26,-106)); J('quill','pelvis',(0,80,98)); 
for s,q in (('L',1),('R',-1)): J('quill'+s+'1','pelvis',(q*24,72,98)); J('quill'+s+'2','pelvis',(q*40,62,100))
for q,s in ((1,'L'),(-1,'R')):
    for n,up,pts,to,bend in ((f'F{s}','chest',((32,58,-54),(35,25,-40),(34,10,-48)),(34,0,-50),1),(f'H{s}','pelvis',((32,60,44),(35,27,40),(34,13,62)),(34,0,54),-1)):
        js=[n+str(i) for i in range(3)]
        for i,(j,(x,y,z)) in enumerate(zip(js,pts)): J(j,js[i-1] if i else up,(q*x,y,z))
        legs.append((js,(q*to[0]*K,0,to[2]*K-dz),None,bend))
miss=[l for l in set(lab) if l not in R.J]; print('no joint for',miss)
B.joint=B._lab.tolist(); m=B.model(R); B.look('bind.png',joints=True)
R.soften(m,2,rigid=['quill','quillL1','quillL2','quillR1','quillR2']); m.save('model.bin'); print(m.facts())
Q=['quill','quillL1','quillL2','quillR1','quillR2']
def idle(t,n=100):
    a=2*math.pi*t/n; g=math.exp(-((t-56)/11)**2); r=g*math.sin(2*math.pi*(t-56)/10)
    p={'pelvis.move':(0,-1.3-1.8*g-.5*math.sin(a*2),-1.8*g),'pelvis':(.8*g,0,.5*math.sin(a)),'loin':(-.7*g,0,0),'chest':(-1.2*g+.4*math.sin(2*a),.8*math.sin(a),0),'neck':(-2*g,1.5*math.sin(a-.5),0),'head':(1.5*g+.8*math.sin(2*a-1),2*math.sin(a-.9),0)}
    for i,q in enumerate(Q): p[q]=(.8*math.sin(2*a+i)-1.2*g+1.6*g*math.sin(2*math.pi*(t-56)/9+i*1.7),.8*r*(-1)**i,0)
    p['neck']=(p['neck'][0],p['neck'][1]+7,p['neck'][2]); p['head']=(p['head'][0],p['head'][1]+8,2); p['chest']=(p['chest'][0],p['chest'][1]+2,p['chest'][2])
    OFF={'FL':(1,0,6),'FR':(-2,0,-9),'HL':(2,0,-7),'HR':(-1,0,6)}
    for l in legs: R.plant(p,l[0],l[1],tuple(np.add(l[1],OFF[l[0][0][:2]])),l[3])
    return p
R.sampled('idle',idle,100,4)
CY=20; back=80; base=carriage(legs,back,'heavy',between=['loin'],neck=['neck'],head='head',tail=[],low=.09)
g=gait(R,legs,CY,4.,.52,8,base); R.sampled('walk',g,CY,2); print('reach',g.reach)
strut(R,B.skin(),'walk','bear',back,between=['loin'],neck=['neck'],head='head',limbs=[l[0] for l in legs],k=.6,flex=1.1,lift=1.2)
for t,p in R.clips['walk']['keys'].items():
    a=2*math.pi*t/CY
    for i,q in enumerate(Q): p[q]=(1.1*math.sin(2*a-.8-i*.5),.8*math.sin(a-.6-i*.4),0)

# ---- the minute without wind. lull: once, begins and ends at idle's first key. still: a loop for the rest of the minute, begins and ends there too
Z=(0,0,0)
def on(p,j,*d): q=p.get(j,Z); p[j]=tuple(np.add(q,d))
def feet(p,off):
    for l in legs: R.plant(p,l[0],l[1],tuple(np.add(l[1],off(l[0][0][:2]))),l[3])
BY={j:np.array([v for v,q in zip(B.v,B.joint) if q==j]) for j in set(B.joint) if j in R.J and j[:2] not in ('HL','HR','FL','FR')}
def settle(p,off,floor=.5):
    """nothing but the feet touches the floor deeper than the floor: the whole beast is raised by what is missing"""
    d=min(float((V@R.frame(p,j)[0].T+R.frame(p,j)[1])[:,1].min()) for j,V in BY.items())
    if d<floor: on(p,'pelvis.move',0,floor-d,0)
    feet(p,off); return p
def low(p,j,pts):
    """the lowest of these points of a joint (places as in the body's own numbers)"""
    M,t=R.frame(p,j); return min((M@np.array(q,float)+t)[1] for q in pts)
def lift(p,j,axis,pts,joint,step,most,floor=1.):
    """turn (or raise) `joint` until the points of j lie on the floor and not under it"""
    for _ in range(int(most/abs(step))):
        if low(p,j,pts)>=floor: break
        on(p,joint,*(step if k==axis else 0 for k in range(3)))
REST={'FL':(1,0,6),'FR':(-2,0,-9),'HL':(2,0,-7),'HR':(-1,0,6)}
def lull(t):
    p=idle(0); f=key(t,(0,0),(8,0),(13,-.08),(21,1),(25,.8),(29,1),(40,.95),(60,-.08),(70,0),(180,0)); on(p,'pelvis',-9*f,0,-2*f); on(p,'pelvis.move',0,-3*max(f,0),-7*f); on(p,'chest',-4*f,0,0); on(p,'neck',-3*f,0,0); on(p,'head',16*f,0,0)
    for i,q in enumerate(Q):
        d=(0,2,4,3,5)[i]; r=key(t,(0,0),(10+d,0),(17+d,.2),(26+d,1),(38+d,.75),(48+d,.9),(74+d,-.12),(84+d,.06),(94+d,0),(180,0)); on(p,q,-(24-3*i%7)*r,(0,-7,-9,7,9)[i]*r,0)
    lift(p,'head',0,[(0,7*K,-128*K-dz),(0,15*K,-137*K-dz)],'neck',1.,40)
    look=key(t,(0,0),(84,0),(96,1),(118,1),(132,-1),(154,-1),(168,0),(180,0)); on(p,'chest',0,5*look,0); on(p,'neck',2*abs(look),17*look,0); on(p,'head',3*abs(look),20*look,8*look)
    sp=key(t,(0,0),(14,0),(20,1),(52,1),(62,0),(180,0)); h=lambda a,b: 6*math.sin(math.pi*min(1,max(0,(t-a)/(b-a))))
    return settle(p,lambda n: tuple(np.add(REST[n],((7 if n=='FL' else -7)*sp,h(14,20)+h(52,62),-6*sp) if n[0]=='F' else Z)))
def still(t,n=240):
    p=idle(0); a=2*math.pi*t/n; look=key(t,(0,0),(30,0),(46,1),(88,1),(104,0),(124,0),(140,-1),(190,-1),(208,0),(240,0)); on(p,'pelvis.move',0,.6*math.sin(4*a),0); on(p,'chest',0,5*look,0); on(p,'neck',2*abs(look),17*look,0); on(p,'head',3*abs(look),20*look,8*look)
    for i,q in enumerate(Q): on(p,q,2.2*(1-math.cos(a))*math.sin(2*a+i*.8),0,0)
    feet(p,REST.get); return p
R.sampled('lull',lull,180,2); R.sampled('still',still,240,6)
R.write('clips',weighted=True)
