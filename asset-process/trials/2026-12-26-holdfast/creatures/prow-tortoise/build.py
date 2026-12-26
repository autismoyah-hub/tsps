"""The body drawn by hand (body_build.py) gets its skeleton, a walk and an idle."""
import sys; import os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','scripts')); from facet import *; import math
import body_build as bb
from osrskit.rig import Rig, gait, carriage, more, key
from osrskit.onto import strut
m0=bb.m; of={v:k for k,v in bb.s.numbers.items()}; lab=[of[int(x)] for x in m0.L]; print(sorted(set(lab)),{q:np.round(np.mean([v for v,l in zip(np.asarray(m0.V,float)*[1,-1,1],lab) if l==q],0)).tolist() for q in sorted(set(lab))}); v0=np.asarray(m0.V,float)*[1,-1,1]; dz=(v0[:,2].max()+v0[:,2].min())/2; dx=(v0[:,0].max()+v0[:,0].min())/2
B=Body.start('model.bin',float(np.ptp(v0[:,1]))); print('shift',dx,dz)
B._labv=v0-[dx,v0[:,1].min(),dz]; B._lab=np.array([{'loin':'pelvis'}.get(q,q) for q in lab])
def lived(v,lab):
    """a shell that has grown and not been drawn with a ruler: long soft waves, not the same on both sides"""
    v=v.copy(); k=np.array([l=='pelvis' for l in lab])&(v[:,1]>50); x,u,z=v[k].T; q=np.minimum(1,(u-50)/30)
    v[k]=np.c_[x+q*(2.6*np.sin(z/41+.8)+1.2*np.sin(z/17+x/30)),u+q*(1.9*np.sin(x/19+z/33)+1.*np.sin(z/14-x/23)),z+q*(2.4*np.sin(x/24+1.)-1.6*np.sin(u/21))]; return v
b0=B.v.copy(); j=cKDTree(B._labv).query(b0)[1]; B.v=lived(b0,B._lab[j]); B._labv=lived(B._labv,B._lab)
R=Rig('tortoise'); J=lambda n,p,at: R.joint(n,p,(at[0],at[1],at[2]-dz)); legs=[]
J('pelvis',None,(0,60,56)); J('chest','pelvis',(0,50,-50)); J('neck','chest',(0,30,-74)); J('neck2','neck',(0,30,-94)); J('head','neck2',(0,29,-104)); J('jaw','head',(0,22,-106))
for q,s in ((1,'L'),(-1,'R')):
    for n,up,pts,bend in ((f'F{s}','chest',((40,62,-58),(60,34,-38),(58,12,-70)),1),(f'H{s}','pelvis',((42,76,66),(61,42,48),(55,13,76)),-1)):
        js=[n+str(i) for i in range(3)]
        for i,(j,(x,y,z)) in enumerate(zip(js,pts)): J(j,js[i-1] if i else up,(q*x,y,z))
        x,y,z=pts[2]; legs.append((js,(q*x,0,z-dz),None,bend))
B.joint=B._lab.tolist(); fl=np.asarray(m0.flat()).astype(int) if callable(m0.flat) else np.asarray(m0.flat).astype(int); print('flat faces',fl.sum(),len(fl),len(B.f))
m=B.finish(R,flat=fl.tolist()) if fl.any() and len(fl)==len(B.f) else B.model(R); B.look('bind.png',joints=True)
R.soften(m,2,rigid=['pelvis']); m.save('model.bin'); print(m.facts())
T,DUTY=32,.75; PH={'HL':0,'FL':.25,'HR':.5,'FR':.75}; walkers=[(l[0],l[1],PH[l[0][0][:2]],l[3]) for l in legs]
base=carriage(walkers,110,'heavy',neck=['neck','neck2'],head='head',duty=DUTY,low=.03,hips=5,shoulders=8,roll=3.5,nod=2.5,bob=.03,side=.06)
def trunk(u): c=math.cos(2*math.tau*(u+.1)); return more(base(u),{'neck':(2*c,0,0),'head':(-1.5*c,0,0)})
g=gait(R,walkers,T,4.0,DUTY,13,trunk,lead={'FL0':12,'FR0':12,'HL0':-6,'HR0':-6}); R.sampled('walk',g,T,2); print('reach',g.reach)
strut(R,B.skin(),'walk','bear',110,neck=['neck','neck2'],head='head',limbs=[l[0] for l in legs],k=.3)
def idle(t):
    gust=key(t,(0,0),(30,0),(46,1),(72,.92),(100,0),(110,0)); late=key(t,(0,0),(33,0),(50,1),(76,1),(106,0),(110,0)); w=math.sin(math.tau*t/110*2); shake=gust*math.sin(math.tau*t/11)
    p={'pelvis':(-3.2*gust+.25*shake,0,.5*shake),'pelvis.move':(.8*shake,-2.5*gust-.9+.9*w,-3*gust),'neck.move':(0,0,8*late),'neck2.move':(0,0,5*late),'neck':(1.2*w*(1-late),2.5*math.sin(math.tau*t/110)*(1-late),0),'head':(-4*late,0,0)}
    p['pelvis']=(p['pelvis'][0],p['pelvis'][1]+2,p['pelvis'][2]+1.2); p['neck']=(p['neck'][0],p['neck'][1]-9,p['neck'][2]); p['head']=(p['head'][0],-7,2)      # feet not level, the head a little aside
    OFF={'FL':(3,0,-13),'FR':(-1,0,7),'HL':(1,0,8),'HR':(-3,0,-10)}
    for l in legs: R.plant(p,l[0],l[1],tuple(np.add(l[1],OFF[l[0][0][:2]])),l[3])
    return p
R.sampled('idle',idle,110,5)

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
REST={'FL':(3,0,-13),'FR':(-1,0,7),'HL':(1,0,8),'HR':(-3,0,-10)}
def lull(t):
    p=idle(0); f=key(t,(0,0),(10,0),(16,-.06),(27,1),(31,.86),(35,1),(56,.97),(92,-.05),(104,0),(200,0)); on(p,'pelvis',-13.5*f,0,2.5*f); on(p,'pelvis.move',0,-7*max(f,0),-10*f); on(p,'neck.move',0,0,10*max(f,0)); on(p,'neck2.move',0,0,6*max(f,0)); on(p,'head',6*f,0,0)
    out=key(t,(0,0),(98,0),(120,1),(176,1),(198,0)); look=key(t,(0,0),(120,0),(130,1),(146,1),(158,-1),(172,-1),(182,0),(200,0)); on(p,'neck.move',0,2*out,-9*out); on(p,'neck2.move',0,2*out,-5*out); on(p,'neck',3*out,12*look,0); on(p,'neck2',4*out,8*look,0); on(p,'head',2*out,6*look,9*look)
    on(p,'neck.move',0,15*max(f,0),16*max(f,0)); on(p,'neck2.move',0,6*max(f,0),6*max(f,0)); lift(p,'pelvis',0,[(0,47,-125-dz)],'pelvis',.5,14)
    sp=key(t,(0,0),(18,0),(26,1),(84,1),(98,0),(200,0)); h=lambda a,b: 8*math.sin(math.pi*min(1,max(0,(t-a)/(b-a))))
    return settle(p,lambda n: tuple(np.add(REST[n],((13 if n=='FL' else -13)*sp,h(18,26)+h(84,98),-9*sp) if n[0]=='F' else Z)))
def still(t,n=300):
    p=idle(0); a=2*math.pi*t/n; out=key(t,(0,0),(40,1),(262,1),(300,0)); look=key(t,(0,0),(56,0),(78,1),(126,1),(150,0),(170,0),(192,-1),(236,-1),(256,0),(300,0)); on(p,'pelvis.move',0,.9*math.sin(3*a),0); on(p,'neck.move',0,2*out,-9*out); on(p,'neck2.move',0,2*out,-5*out); on(p,'neck',3*out,12*look,0); on(p,'neck2',4*out,8*look,0); on(p,'head',2*out,6*look,9*look)
    feet(p,REST.get); return p
R.sampled('lull',lull,200,2); R.sampled('still',still,300,6)
# ---- a walk at half speed (2 units a cycle: the client's crawl, a tile in two ticks): somebody can keep in the lee of it
S=64; g2=gait(R,walkers,S,2.0,.8,11,trunk,lead={'FL0':12,'FR0':12,'HL0':-6,'HR0':-6}); R.sampled('crawl',g2,S,4); print('crawl reach',g2.reach)
R.write('clips',weighted=True)
