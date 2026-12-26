"""Where he weeps, salt stands up. seep: 150 cycles = 5 ticks, the floor sweats brine along the line his tears will take, cell by cell from his right to his left, and each cell gets a
white salt edge as the time runs out. crust: the flood goes over the line in the same order and leaves salt standing on it."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin,cos,tau=math.sin,math.cos,math.tau
WET,WET2,BR,BR2,EDGE,EDGE2=h(35,3,11),h(35,3,16),h(35,3,30),h(34,3,52),h(2,1,80),h(2,2,66)
SA,SB,SC=h(3,2,84),h(2,2,66),h(1,3,50); W1,W2=h(33,3,104),h(34,4,80)
N=7; SG=1                                                  # SG: the side the caster stands on (+back)
def arc(a,r): return (r*sin(a), SG*(410-r*cos(a)))            # an arc about his head, 410 before it; a>0 = his left
A=lambda k: math.radians(-46+92*k/N)
rnd=random.Random(5); EDG=[[1+rnd.uniform(-.045,.045) for _ in range(N*2+1)] for _ in range(4)]
def cell(k,r0,r1,j0,j1,pad=0.):
    a,b=A(k)+pad,A(k+1)-pad; m=(a+b)/2; e=lambda j,i:EDG[j][2*k+i]
    return [arc(a,r0*e(j0,0)),arc(m,r0*e(j0,1)),arc(b,r0*e(j0,2)),arc(b,r1*e(j1,2)),arc(m,r1*e(j1,1)),arc(a,r1*e(j1,0))]
def finish(f,g,name,pose,T,hold=2,**q): g.sampled(name,pose,T,hold,loop=False,**q); m=f.done(g); m.save(name+'.bin'); g.write('clips/'+name)

f,g=Fx(),Rig('seep'); g.joint('floor',None,(0,0,0)); T=150
def strip(f,k,r0,r1,j0,j1,col,y,pad=0.):
    p=cell(k,r0,r1,j0,j1,pad); f.mark([p[0],p[1],p[4],p[5]],col,y); f.mark([p[1],p[2],p[3],p[4]],col,y)
for k in range(N):
    f.part('wet','floor'); f.glow(f'wet{k}',250); strip(f,k,322,408,0,1,WET,3); strip(f,k,408,500,1,2,WET2,3)
    f.glow(f'fill{k}',250); strip(f,k,352,410,1,1,BR,7,.008); strip(f,k,410,470,1,2,BR,7,.008)
    f.glow(f'edge{k}',250); strip(f,k,319,331,0,0,EDGE,11); strip(f,k,490,502,2,2,EDGE,11)
    a=(A(k)+A(k+1))/2; x,z=arc(a,410); g.joint(f'ar{k}','floor',(x,0,z)); f.part('dart',f'ar{k}'); f.glow(f'edge{k}',250)   # a drop shape in each cell: falls due when it is full
    ux=(sin(a),-SG*cos(a)); px=(cos(a),SG*sin(a)); f.mark([(x+ux[0]*d+px[0]*w,z+ux[1]*d+px[1]*w) for d,w in ((-26,0),(6,-13),(18,0),(6,13))],BR2,14)
def pose(t):
    p={}
    for k in range(N):
        t0=6+k*13; p[f'wet{k}.fade']=-curve((t0,0),(t0+16,1),(146,1),(150,.4))(t); p[f'fill{k}.fade']=-curve((t0+14,0),(t0+44,.5),(118,.5),(134,.85),(150,.85))(t); p[f'edge{k}.fade']=-curve((t0+26,0),(t0+38,1),(147,1),(150,.5))(t)
        q=curve((t0+26,.1),(t0+40,1.1),(t0+48,1))(t); p[f'ar{k}.scale']=(q,1,q)
    return p
finish(f,g,'seep',pose,T,3)

f,g=Fx(),Rig('crust'); g.joint('floor',None,(0,0,0)); T=168; C=[]
f.part('pool','floor'); f.glow('pool',90)
for k in range(N): f.glow(f'pool{k}',250); strip(f,k,330,410,0,1,W2,4); strip(f,k,410,490,1,2,BR2,4)
for k in range(N):
    for i,(da,r,s_,hh) in enumerate(((.0,400,25,62),(.075,452,17,36),(-.07,358,15,28))):
        a=(A(k)+A(k+1))/2+da+rnd.uniform(-.02,.02); s_*=rnd.uniform(.85,1.2); hh*=rnd.uniform(.8,1.3); x,z=arc(a,r); j=f'c{k}{i}'; g.joint(j,'floor',(x,0,z)); f.part('salt',j); f.glow('salt',0); f.apart=True; f.cube((x,hh-6,z),(s_,hh,s_*rnd.uniform(.8,1.2)),(SA,SB if i else (SB if k%2 else SC),SC),yaw=rnd.uniform(0,90),lean=rnd.uniform(-16,16)); f.apart=False; C.append((j,k,i))
    a=(A(k)+A(k+1))/2; x,z=arc(a,405); j=f'w{k}'; g.joint(j,'floor',(x,0,z)); f.part('water',j); f.glow(f'wave{k}',60)
    for q in range(4): b=tau*q/4+k; f.tongue((x+22*sin(b),0,z+22*cos(b)),(x+74*sin(b),88+26*(q%2),z+74*cos(b)),24,[W2,W1,W1],n=3)
# the fists: a ring of salt dust and chips where each one lands, 210 behind the line
for s_ in (1,-1):
    x0,z0=204*s_,SG*236; g.joint(f'dust{s_}','floor',(x0,0,z0)); f.part('dust',f'dust{s_}'); f.glow('dust',50); f.disc(52,84,SB,14,y=6,at=(x0,z0),wobble=lambda k:1+.13*sin(k*2.3)+.08*sin(k*1.1)); f.glow('dust',120); f.disc(84,112,SC,14,y=6,at=(x0,z0),wobble=lambda k:1+.15*sin(k*2.9+1))
    for q in range(7):
        a=tau*(q+.4)/7; j=f'chip{s_}{q}'; g.joint(j,'floor',(x0+54*sin(a),0,z0+54*cos(a))); f.part('dust',j); f.glow('chip',0); f.tongue((x0+50*sin(a),0,z0+50*cos(a)),(x0+96*sin(a),58+16*(q%3),z0+96*cos(a)),13,[SC,SB,SA],n=3)
def pose(t):
    p={'dust.fade':curve((6,0),(24,.99))(t),'chip.fade':curve((14,0),(24,.99))(t)}
    for s_ in (1,-1):
        q=curve((0,.45),(5,1),(24,1.5),ease='out')(t); p[f'dust{s_}.scale']=(q,1,q)
        for c in range(7): a=tau*(c+.4)/7; u=curve((0,.5),(4,1.15),(10,1),(24,.05))(t); p[f'chip{s_}{c}.scale']=(1,u,1); p[f'chip{s_}{c}.move']=(1.6*min(t,24)*sin(a),0,1.6*min(t,24)*cos(a))
    for k in range(N):
        t0=8+k*6; p[f'pool{k}.fade']=-curve((t0,0),(t0+5,.65),(90,.5),(140,0))(t); q=curve((t0-1,.02),(t0+5,1.1),(t0+12,1.),(t0+20,.05))(t); p[f'w{k}.scale']=(.4+.7*q,max(.02,q),.4+.7*q) if t0-2<t<t0+20 else (.02,)*3; p[f'wave{k}.fade']=curve((t0+10,0),(t0+20,.99))(t)
    for j,k,i in C:
        t0=14+k*6+i*3; q=curve((t0,.02),(t0+7,1.12),(t0+12,1),(128+k*3,1),(150+k*2,.02))(t); p[f'{j}.scale']=(min(1,.5+q*.5) if q>.03 else .02,max(.02,q),min(1,.5+q*.5) if q>.03 else .02)
    return p
finish(f,g,'crust',pose,T,3)
