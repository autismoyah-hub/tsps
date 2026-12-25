"""He flings the tears off his face. clot: a lump of brine with salt already growing in it, a loop of 24. burst: it breaks on the player, the water falls, three salt cubes stand a moment and crumble (54)."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin,cos,tau=math.sin,math.cos,math.tau
W0,W1,W2,W3,W4=h(33,2,108),h(33,3,92),h(34,4,74),h(35,4,52),h(35,4,34); SA,SB,SC=h(3,2,84),h(2,2,66),h(1,3,50)
def finish(f,g,name,pose,T,hold=2,loop=False): g.sampled(name,pose,T,hold,loop=loop); m=f.done(g); m.save(name+'.bin'); g.write('clips/'+name)
f,g=Fx(),Rig('clot'); g.joint('drop',None,(0,0,0)); g.joint('head','drop',(0,0,0)); f.part('head','head')
f.turned((0,0,0),[(-40,10),(-28,26),(-6,33),(16,25),(34,12)],[W1,W0,W1,W2],n=8,axis='back',close=(W0,True))
for x,y,z,r,c in ((20,16,-4,12,20),(-22,8,-10,11,60),(4,-24,-8,10,35),(-4,28,-14,9,5)): f.apart=True; f.cube((x,y,z),(r,r,r),(SA,SB,SC),yaw=c,lean=c/2); f.apart=False
for i,(x,y,l,r) in enumerate(((0,22,104,17),(19,-10,82,13),(-19,-8,92,14))): g.joint(f't{i}','drop',(x*.6,y*.6,10)); f.part('tails',f't{i}'); f.tongue((x*.7,y*.7,6),(x*1.2,y*1.2,12+l),r,[W2,W3,W4],n=4,bend=(x*.6,y*.6,0))
for i,(x,y,z,r) in enumerate(((12,8,92,9),(-14,-6,118,8),(3,-16,138,6))): g.joint(f'd{i}','drop',(x,y,z)); f.part('drops',f'd{i}'); f.blob((x,y,z),r,[W3,W2,W1],n=4)
def pose(t):
    u=t/24; p={'drop':(0,0,10*sin(tau*u)),'head.scale':(1+.08*sin(tau*u*2),1-.08*sin(tau*u*2),1+.05*cos(tau*u*2))}
    for i in range(3): p[f't{i}.scale']=(1,1,1+.3*sin(tau*(u*2+i/3))); w=(u*2+i/3)%1; p[f'd{i}.move']=(0,-8*w,-30+58*w); s=1.25-.9*w; p[f'd{i}.scale']=(s,s,s)
    return p
finish(f,g,'clot',pose,24,2,True)

f,g=Fx(),Rig('burst'); g.joint('floor',None,(0,0,0)); rnd=random.Random(3); T=54
f.part('puddle','floor'); g.joint('pud','floor',(0,0,0)); f.part('puddle','pud'); f.glow('pud',70); wob=lambda k:1+.12*sin(k*2.6)+.08*sin(k*1.1+2); f.disc(0,44,W3,14,y=3,wobble=wob); f.disc(44,70,W4,14,y=3,wobble=wob)
N=9
for k in range(N):
    a=tau*k/N+rnd.uniform(-.15,.15); L=(96,64,82)[k%3]; j=f'j{k}'; g.joint(j,'floor',(22*sin(a),0,22*cos(a))); f.part('jets',j); f.glow('jets',0 if k%3 else 40); f.tongue((20*sin(a),0,20*cos(a)),((58+L*.35)*sin(a),L*1.25,(58+L*.35)*cos(a)),17,[W3,W2,W1 if k%2 else W0],n=4,bend=(10*sin(a),14,10*cos(a)))
    if k%2==0: d=f'd{k}'; g.joint(d,'floor',(40*sin(a),80,40*cos(a))); f.part('drops',d); f.glow('jets',0); f.blob((40*sin(a),80,40*cos(a)),9,[W3,W2,W1],n=4)
CU=[]
for k,(a,r,s_,hh) in enumerate(((.5,46,17,34),(2.5,50,20,46),(4.6,44,15,28),(3.5,66,11,18),(5.6,64,10,16))):
    x,z=r*sin(a),r*cos(a); j=f'c{k}'; g.joint(j,'floor',(x,0,z)); f.part('salt',j); f.glow('salt',0); f.apart=True; f.cube((x,hh-4,z),(s_,hh,s_),(SA,SB,SC),yaw=k*31,lean=(-12,9,14,-9,10)[k]); f.apart=False; CU.append(j)
def pose(t):
    q=curve((0,.5),(6,1.1),(12,1),(26,.1))(t); wd=curve((0,.6),(8,1),(26,1.5))(t); p={'pud.scale':(curve((0,.4),(10,1),(54,1.15))(t),1,curve((0,.4),(10,1),(54,1.15))(t)),'pud.fade':curve((36,0),(52,1))(t),'jets.fade':curve((20,0),(28,1))(t),'salt.fade':curve((42,0),(52,1))(t)}
    for k in range(N):
        p[f'j{k}.scale']=(wd,max(.02,q),wd)
        if k%2==0: a=tau*k/N; v=4.2+k*.2; y=v*t-.24*t*t; y=max(-76,y); p[f'd{k}.move']=(2.4*t*sin(a),y,2.4*t*cos(a)); s=1 if y>-76 else .02; p[f'd{k}.scale']=(s,s,s)
    for k,j in enumerate(CU): s=curve((4+k*2,.02),(11+k*2,1.12),(15+k*2,1),(40,1),(52,.3))(t); p[j+'.scale']=(max(.02,min(1,s)),s,max(.02,min(1,s)))
    return p
finish(f,g,'burst',pose,T)
