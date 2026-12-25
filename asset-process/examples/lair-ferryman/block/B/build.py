import sys; sys.path.insert(0,'..')
from world_blockout import *
import land
L=Lair(27,land.ground,light=(20,40)); R=random.Random(3); ST=[h(38,1,34),h(38,1,32),h(37,1,30),h(37,1,27)]
sq=lambda r,u:[(-r*T,u,r*T),(r*T,u,r*T),(r*T,u,-r*T),(-r*T,u,-r*T)]
p=L.piece()
for x in range(-5,5):
    for y in range(-5,5): p.plate([((x)*1.95*T,120,(y+1)*1.95*T),((x+1)*1.95*T,120,(y+1)*1.95*T),((x+1)*1.95*T,120,y*1.95*T),(x*1.95*T,120,y*1.95*T)],10,ST[min(3,int(max(abs(x+.5),abs(y+.5))/1.4))],joint=1)
p.band(sq(9.8,130),sq(9.9,-10),h(38,1,16))
for k in range(10): p.pane([(-220,130,(-9.7-k)*T),(220,130,(-9.7-k)*T),(220,130,(-10.7-k)*T),(-220,130,(-10.7-k)*T)],ST[2+k%2])
L.scatter(p,'floor','floor',cell=4,ambient=26,contrast=70)
p=L.piece()
for a,b,c in ((9.9,10.2,h(7,6,58)),(10.2,10.7,h(6,6,40)),(10.7,11.4,h(5,5,22)),(11.4,12.4,h(4,3,10)),(12.4,18,h(36,1,4))): p.band(sq(a,2),sq(b,2),c)
L.put(p,'water','water',box=(13,13,1,1),ambient=60,contrast=0)
for i,(x,y,f) in enumerate(((0,13.6,180),(13.6,0,270),(-13.6,0,90))):
    p=L.piece(); hood(p,x,y,f,980,330,R,[h(38,1,30),h(38,1,23),h(38,0,3)],n=14); s,c=math.sin(math.radians(f)),math.cos(math.radians(f))
    for q in (1,-1): p.stone((x*T+q*c*300+s*120,520,y*T-q*s*300+c*120),(x*T+q*c*120+s*420,190,y*T-q*s*120+c*420),150,130,110,100,cols=[h(38,1,33),h(38,1,28),h(38,1,20)])
    p.part('lamp'); p.solid([[(x*T+s*430+r*math.sin(k*1.047),u,y*T+c*430+r*math.cos(k*1.047)) for k in range(6)] for u,r in ((150,40),(180,62),(250,62),(290,20))],[h(38,1,14),h(8,7,64),h(38,1,14)])
    L.put(p,f'man{i}','man',most=4)
p=L.piece(); r=17.5
for A,B in (((-r,r),(r,r)),((r,r),(r,-r)),((-r,-r),(-r,r)),((r,-r),(2.4,-r)),((-2.4,-r),(-r,-r))):
    n=max(3,int(math.dist(A,B)/2)); Pq=[(A[0]+(B[0]-A[0])*i/n,A[1]+(B[1]-A[1])*i/n) for i in range(n+1)]
    for a,b in zip(Pq,Pq[1:]): p.pane([(a[0]*T,-10,a[1]*T),(b[0]*T,-10,b[1]*T),(b[0]*T,700,b[1]*T),(a[0]*T,700,a[1]*T)],h(38,1,R.choice((9,11,13))),look=(-(a[0]+b[0]),0,-(a[1]+b[1])))
L.scatter(p,'wall','wall',cell=6)
L.save('B the quay of the three',floor_tiles=9.5,look_at=[13.5,13.5],actors=[{'use':'../../ferryman','at':[11,11],'angle':0}],players=[{'at':[13,8],'angle':1024}])
