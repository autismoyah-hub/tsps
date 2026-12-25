import sys; sys.path.insert(0,'..')
from world_blockout import *
import land
from land import hull
L=Lair(27,land.ground,light=(20,40)); R=random.Random(3); W=[h(6,2,33),h(6,2,30),h(5,2,28),h(6,2,25)]
p=L.piece()
for i in range(-15,16):
    x0,x1=i*.5-.23,i*.5+.23; y=-12.
    while y<11.6:
        y1=y+R.uniform(2.2,4.2); m=(y+min(y1,11.6))/2
        if max(abs(x0),abs(x1))<hull(m)-.05: p.plate([(x0*T,122,min(y1,11.6)*T),(x1*T,122,min(y1,11.6)*T),(x1*T,122,y*T),(x0*T,122,y*T)],8,W[min(3,int(abs(i)/4))+0] if R.random()<.7 else W[R.randrange(4)],joint=1,edge=2)
        y=y1
for k in range(8): p.pane([(-220,128,(-10-1.2*k)*T),(220,128,(-10-1.2*k)*T),(220,128,(-11-1.2*k)*T),(-220,128,(-11-1.2*k)*T)],W[k%4])
L.scatter(p,'deck','deck',cell=4,ambient=26,contrast=70)
O=[(hull(y),y) for y in np.linspace(12.4,-14.3,22)]; O=O+[(-x,y) for x,y in O[::-1]]
p=L.piece(); p.band(pts(O,132),pts(offset(O,.3),-10),h(5,2,14))
for a,b,c in ((.2,.5,h(29,5,44)),(.5,1.,h(30,5,30)),(1.,1.7,h(30,4,19)),(1.7,2.6,h(31,3,10)),(2.6,7,h(31,2,5))): p.band(pts(offset(O,a),2),pts(offset(O,b),2),c)
L.put(p,'water','water',box=(13,13,1,1),ambient=60,contrast=0)
p=L.piece()
for y in np.arange(-9.5,10.5,2.1):
    for s in (1,-1):
        w=hull(y)+.15; g=.62 if y<-3 else 1; Pq=[(s*w*T,60,y*T),(s*(w+1.0)*T,300*g,y*T),(s*(w+1.1)*T,560*g,y*T),(s*(w+.3)*T,760*g,y*T)]
        if s>0 and abs(y-3.1)<1: Pq=Pq[:2]
        for a,b,q in zip(Pq,Pq[1:],(74,62,48)): p.stone(a,b,q,q,q*.8,q*.8,up=(s,0,.01),cols=[h(6,2,34),h(6,2,26),h(6,2,17)])
p.stone((0,60,12.2*T),(0,500,13.2*T),90,90,70,70,cols=[W[0],W[2],W[3]],up=(0,0,-1)); p.stone((0,480,13.2*T),(0,820,11.9*T),70,70,40,40,cols=[W[0],W[2],W[3]],up=(0,0,-1))
p.solid([[(r*math.sin(k*1.047),u,11.6*T+r*math.cos(k*1.047)) for k in range(6)] for u,r in ((560,30),(590,60),(680,60),(720,14))],[h(6,1,12),h(8,7,62),h(6,1,12)])
L.scatter(p,'rib','rib',cell=3)
p=L.piece(); m=60
for k in range(m):
    t=360*k/m
    if abs(t+3-180)<14: continue
    q=lambda i,u,d=0:((17+d+(.6 if i%2 else -.4))*T*math.sin(i*math.tau/m),u,(17+d+(.6 if i%2 else -.4))*T*math.cos(i*math.tau/m)); p.pane([q(k,-10),q(k+1,-10),q(k+1,700,.4),q(k,700,.4)],h(30,1,R.choice((8,10,12))),look=(-math.sin(math.radians(t)),0,-math.cos(math.radians(t))))
L.scatter(p,'wall','wall',cell=6)
L.save('C the sunken ferry',floor_tiles=9.5,look_at=[13.5,13.5],actors=[{'use':'../../ferryman','at':[11,11],'angle':0}],players=[{'at':[13,8],'angle':1024}])
