"""Sunset: the big attack of the Grasping Sun on the floor. A dark sun lies on your tile; its eight points light up on the same clock as the lights round
his ring; he falls on it; fire is pressed out between his hands; when he lifts himself his face is left in the floor, and cools. Times in client cycles."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin,cos,tau=math.sin,math.cos,math.tau
HOT,YEL,GOLD,AMB,EMB,SOOT=h(9,6,96),h(8,7,72),h(7,7,54),h(5,7,42),h(3,6,26),h(4,3,6)          # one family, from light to soot
STONE,STONE_D=h(9,1,40),h(9,1,24)
at=lambda r,d:(r*sin(math.radians(d)),r*cos(math.radians(d)))
def finish(f,g,name,pose,T,hold=2): g.sampled(name,pose,T,hold,loop=False); m=f.done(g); m.save(name+'.bin'); g.write('clips/'+name)
def ngon(r,n=16,o=0.): return [at(r,360*(k+o)/n) for k in range(n)]
def band(f,r0,r1,col,n=16,y=3): f.disc(r0,r1,col,n,y=y)
# ---------------------------------------------------------------- noon: the warning, four ticks
f,g=Fx(),Rig('noon'); g.joint('floor',None,(0,0,0)); g.joint('close','floor',(0,0,0)); g.joint('dark','floor',(0,0,0))
f.part('dark','dark').glow('dark',250); f.disc(0,60,SOOT,8,y=1); f.disc(60,120,SOOT,16,y=1); f.disc(120,178,SOOT,16,y=1)
f.part('rim','floor').glow('rim',0); band(f,178,192,GOLD,16,y=3); band(f,192,199,EMB,16,y=3)
for k in range(8):
    t=45*k; g.joint(f'p{k}','floor',(*[at(204,t)[0]],0,at(204,t)[1])); f.part('point',f'p{k}').glow('dim',0); f.mark([at(202,t-12),at(300,t),at(202,t+12)],EMB,y=2); f.glow(f'lit{k}',250); f.mark([at(207,t-9.5),at(290,t),at(207,t+9.5)],YEL,y=4); f.mark([at(210,t-3),at(255,t),at(210,t+3)],h(8,6,84),y=5)
f.part('face','floor').glow('face',250)
for q in(1,-1): f.mark([(q*14,8),(q*30,34),(q*104,66),(q*112,30),(q*84,0),(q*48,-6)],AMB,y=14)
f.mark([(-92,-74),(-50,-48),(50,-48),(92,-74),(72,-116),(0,-128),(-72,-116)],AMB,y=14)
f.part('close','close').glow('ring',0); band(f,186,196,YEL,16,y=6)
T=120
def pose(t):
    s=curve((0,1.95),(120,.96),ease='linear')(t); p={'close.scale':(s,1,s),'ring.fade':curve((0,.9),(10,.1),(112,0),(120,.8))(t),'dark.fade':-curve((0,.1),(16,.42),(90,.55),(120,.8))(t),'rim.fade':curve((0,1),(8,0),(116,0),(120,.4))(t),'dim.fade':curve((0,1),(8,0),(116,0),(120,.6))(t),'face.fade':-curve((60,0),(110,.95))(t)}
    d=curve((0,.7),(14,1))(t); p['dark.scale']=(d,1,d)
    for k in range(8): on=14*k+4; p[f'lit{k}.fade']=-curve((on,0),(on+4,1))(t); z=1+.16*math.exp(-max(0,t-on)/5)*(t>=on); p[f'p{k}.scale']=(z,1,z)
    return p
finish(f,g,'noon',pose,T,3)
# ---------------------------------------------------------------- sunset: the hit. Fire pressed out between his hands, slabs thrown up
f,g=Fx(),Rig('sunset'); g.joint('floor',None,(0,0,0)); g.joint('wall','floor',(0,0,0))
n=16; rag=[1+.10*sin(k*2.3)+.07*sin(k*4.1+1) for k in range(n)]; ring=lambda r,y,w=0:[(r*sin(tau*k/n),y*(rag[k] if w else 1),r*cos(tau*k/n)) for k in range(n)]
f.part('wall','wall').glow('wall',0); f.solid([ring(166,0),ring(182,30,1),ring(206,46,1),ring(196,12),ring(176,0)],lambda b,k:[YEL,HOT if k%2 else YEL,AMB,EMB][b],bottom=False,top=False)
for k in range(8):                                            # eight great tongues, one between each two hands, and two small beside each
    t=45*k
    for i,(dt,r0,r1,hh,w) in enumerate(((0,150,330,58,30),(-13,160,268,34,17),(14,160,252,30,15))):
        j=f't{k}{i}'; a=at(r0,t+dt); b=at(r1,t+dt*1.5); g.joint(j,'floor',(a[0],0,a[1])); f.part('tongue',j).glow('fire' if i==0 else 'small',0); f.tongue((a[0],8,a[1]),(b[0],hh,b[1]),w,[HOT,YEL,AMB] if i==0 else [YEL,GOLD,EMB],n=4,bend=(0,16,0),belly=.3)
for k in range(12):
    t=30*k+11; a=at(196,t); g.joint(f'd{k}','floor',(a[0],8,a[1])); f.part('slab',f'd{k}').glow('slab',0); w=17 if k%3 else 26; c=f.solid([[(a[0]+w*sx,8,a[1]+w*.7*sz) for sx,sz in((-1,-1),(1,-1),(.8,1),(-1,.8))],[(a[0]+w*.8*sx,18,a[1]+w*.6*sz) for sx,sz in((-1,-1),(1,-1),(.8,1),(-1,.8))]],lambda b,k:STONE_D)
T=48
def pose(t):
    s=curve((0,.86),(8,1.32),(20,1.62),(48,1.75),ease='out')(t); y=curve((0,.75),(3,1.5),(9,1.2),(24,.35),(40,.05))(t); p={'wall.scale':(s,y,s),'wall.fade':curve((14,0),(28,1))(t),'fire.fade':curve((26,0),(42,1))(t),'small.fade':curve((18,0),(32,1))(t),'slab.fade':curve((34,0),(46,1))(t)}
    for k in range(8):
        for i in range(3):
            q=curve((0,.62),(4+i,1.12),(10+i,1.),(24,.9),(44,.5))(t) if i==0 else curve((0,.4),(5,1.15),(12,1),(30,.4))(t); up=curve((0,.7),(5,1.9+.5*(k%2)),(14,1.4),(40,.15))(t); p[f't{k}{i}.scale']=(q,up,q)
            r=curve((0,0),(8,34),(44,70),ease='out')(t); a=at(1,45*k); p[f't{k}{i}.move']=(a[0]*r,0,a[1]*r)
    for k in range(12):
        a=at(1,30*k+11); v=3.2+k*5%3*.9; d=(2.4+k%4*.8)*t; yy=v*t-.17*t*t; p[f'd{k}.move']=(a[0]*d,max(-4,yy),a[1]*d); fl=min(t,v/.17); p[f'd{k}']=(fl*(9+k%3*5),k*20,0) if yy>-4 else (0,k*20,0)
    return p
finish(f,g,'sunset',pose,T)
# ---------------------------------------------------------------- print: his face in the floor. Lies under him from the hit, seen when he lifts; cools from the rim
f,g=Fx(),Rig('print'); g.joint('floor',None,(0,0,0)); wob=lambda k:1+.05*sin(k*2.4)+.04*sin(k*4.3)
f.part('burn','floor').glow('burn',0); f.disc(0,176,SOOT,16,y=2,wobble=wob); f.disc(176,196,EMB,16,y=2,wobble=wob)
for k in range(8): f.mark([at(186,45*k-9),at(262+16*(k%2),45*k+2),at(186,45*k+9)],SOOT,y=2)
def sheet(name,c1,c2,c3,y):
    f.part('face','floor').glow(name,0)
    for q in(1,-1): f.mark([(q*14,8),(q*30,34),(q*104,66),(q*112,30),(q*84,0),(q*48,-6)],c1,y)
    f.mark([(-15,2),(0,34),(15,2),(26,-32),(-26,-32)],c3,y)
    f.mark([(-92,-74),(-50,-48),(50,-48),(92,-74),(72,-116),(0,-128),(-72,-116)],c2,y)
    f.mark([(-104,88),(0,74),(104,88),(84,116),(0,104),(-84,116)],c3,y)
    for k in range(8): a0,a1=45*k+10,45*k+35; f.mark([at(146,a0),at(146,a1),at(164,a1),at(164,a0)],c3,y)
sheet('red',AMB,AMB,EMB,3); sheet('mid',GOLD,GOLD,AMB,4); sheet('hot',YEL,YEL,GOLD,5)
f.part('teeth','floor').glow('burn',0); [f.mark([(x-12,-49-abs(x)*.3),(x+12,-49-abs(x)*.3),(x+9,-74-abs(x)*.3),(x-9,-74-abs(x)*.3)],SOOT,y=6) for x in(-46,-15,15,46)]
for k in range(6): a=at(40+k*37%90,k*67); g.joint(f'e{k}','floor',(a[0],4,a[1])); f.part('ember',f'e{k}').glow('ember',0); f.blob((a[0],4,a[1]),6 if k%2 else 9,[AMB,YEL,HOT],n=4)
T=208
def pose(t):
    p={'burn.fade':curve((0,0),(184,0),(207,1))(t),'hot.fade':curve((0,0),(84,0),(130,1))(t),'mid.fade':curve((0,0),(116,0),(170,1))(t),'red.fade':curve((0,0),(166,.0),(206,1))(t),'ember.fade':curve((0,0),(150,0),(176,1))(t)}
    for k in range(6): u=((t+k*17)%60)/60; s=(1-u)*.95+.05; p[f'e{k}.move']=(6*sin(u*7+k),150*u,5*cos(u*6+k)); p[f'e{k}.scale']=(s,s,s)
    return p
finish(f,g,'print',pose,T,4)
