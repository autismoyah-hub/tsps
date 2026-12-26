"""The body drawn by hand (body_build.py -> body.bin) gets its skeleton, a walk and an idle."""
import sys; import os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','scripts')); from facet import *; import math
from osrskit.model import Model
from osrskit.rig import Rig, gait, carriage, more, key
from osrskit.onto import strut
JOINTS=['pelvis','chest','neck','neck2','head','jaw','tail','wingL','wingR','HL0','HL1','HL2','toesL','HR0','HR1','HR2','toesR']
m0=Model.load('body.bin'); lab=[JOINTS[int(x)-1] for x in m0.L]; v0=np.asarray(m0.V,float)*[1,-1,1]; dx,dz=(v0[:,0].max()+v0[:,0].min())/2,(v0[:,2].max()+v0[:,2].min())/2
B=Body.start('body.bin',float(np.ptp(v0[:,1]))); print('shift',dx,dz)
B._labv=v0-[dx,0,dz]; B._lab=np.array([{'toesL':'HL2','toesR':'HR2'}.get(q,q) for q in lab])
R=Rig('goose'); J=lambda n,p,at: R.joint(n,p,(at[0],at[1],at[2]-dz))
J('pelvis',None,(0,66,16)); J('chest','pelvis',(0,64,-10)); J('neck','chest',(0,66,-52)); J('neck2','neck',(0,69,-74)); J('head','neck2',(0,69,-94)); J('jaw','head',(0,64,-108)); J('tail','pelvis',(0,94,40)); legs=[]
for q,s in ((1,'L'),(-1,'R')):
    J('wing'+s,'chest',(q*34,74,-38)); a,b,c=[f'H{s}{i}' for i in range(3)]; J(a,'pelvis',(q*34,62,8)); J(b,a,(q*48,33,19)); J(c,b,(q*51,15,6)); legs.append(([a,b,c],(q*52,0,-dz),None,1))
B.joint=B._lab.tolist(); m=B.model(R); B.look('bind.png',joints=True)
R.soften(m,2,rigid=['HL2','HR2','wingL','wingR'])
m.save('model.bin'); print(m.facts())
back,CY=100,24
base=carriage(legs,back,'biped',neck=['neck','neck2'],head='head',tail=['tail'],low=.03)
g=gait(R,legs,CY,4.0,.56,11,lambda u: base(u)); R.sampled('walk',g,CY,2); print('reach',g.reach)
strut(R,B.skin(),'walk','giant',back,neck=['neck','neck2'],head='head',limbs=[l[0] for l in legs],k=.22,flex=1.,lift=1.1)
def idle(t):
    a=2*math.pi*t/100; g=math.exp(-((t-58)/11)**2); r=g*math.sin(2*math.pi*(t-58)/14)   # g: the gust, r: its shiver
    p={'pelvis.move':(0,-1.3+1.0*math.cos(a)-2.4*g,-1.5*g),'pelvis':(-1.0*g,0,.8*math.sin(a)),'chest':(1.0*math.sin(a-.3)-1.2*g,.8*math.sin(a),0),
       'neck':(1.5*math.sin(a-.6)-3*g,2.5*math.sin(a-.4),0),'neck2':(1.0*math.sin(a-.9)-1*g,2.5*math.sin(a-.7),0),'head':(-2*math.sin(a-.9)+4*g,3*math.sin(a-1),1.2*r),'tail':(2*math.sin(2*a)-4*g+2.5*r,2*math.sin(a)+2*r,0),
       'wingL':(0,-3*g+1.5*r,0),'wingR':(0,3*g-1.5*r,0)}
    p['pelvis']=(p['pelvis'][0],p['pelvis'][1]-4,p['pelvis'][2]+1.5); p['neck']=(p['neck'][0],p['neck'][1]+7,p['neck'][2]); p['head']=(p['head'][0],p['head'][1]+6,p['head'][2]+2)      # he stands with one foot ahead and looks a little aside
    [R.plant(p,l[0],l[1],tuple(np.add(l[1],d)),l[3]) for l,d in zip(legs,((2,0,-11),(-1,0,8)))]; return p
R.sampled('idle',idle,100,5)
R.write('clips',weighted=True)
