import sys; sys.path.insert(0,'..')
from world_blockout import *
import land
L = Lair(27, land.ground, light=(20, 40)); R = random.Random(3); O = outline(2)
STONE = [h(20,1,38), h(20,1,37), h(21,1,35), h(21,1,33), h(22,1,31), h(22,1,28)]; SPOT = h(12,1,50); SIDE = h(22,1,22)
p = L.piece(); p.part('back'); S = [0.02,.28,.5,.68,.83,.94,1.0]
for i,(a,b) in enumerate(zip(S,S[1:])): p.band(pts([(x*a,y*a) for x,y in O],UP+2), pts([(x*b,y*b) for x,y in O],UP+2), STONE[i])
Q=[(offset(O,0),UP+2),(offset(O,.22),UP-14),(offset(O,.42),UP-64),(offset(O,.4),-10)]
for (a,u),(b,v),c in zip(Q,Q[1:],(STONE[5],SIDE,h(22,1,14))): p.band(pts(a,u),pts(b,v),c,look=(0,1,0))
for sx in (1,-1):
    for x,y,r in ((3.4,3.4,.75),(6.6,3.6,.85),(9.3,1.8,.6),(1.7,.6,.6),(1.6,-2.6,.5),(1.4,-5.4,.4),(5.8,-1.6,.45)): p.pane([(sx*(x+r*math.sin(k*math.tau/9))*T,UP+5,(y+r*math.cos(k*math.tau/9))*T) for k in range(9)],SPOT)
for k in range(12):
    y0,y1=-9.6-k,-10.6-k; w=lambda y:2.2-(-9.8-y)*-.0-max(0,(-9.8-y))*.06; p.pane([(-w(y0)*T,UP+2,y0*T),(w(y0)*T,UP+2,y0*T),(w(y1)*T,UP+2,y1*T),(-w(y1)*T,UP+2,y1*T)],STONE[3+k%2])
L.scatter(p,'back','back',cell=4,ambient=26,contrast=70)
p=L.piece()
for sx in (1,-1):
    p.part('knob'); c=(sx*3.5*T,UP,7.7*T); p.solid([[(c[0]+r*math.sin(k*math.tau/12),UP+u,c[2]+r*math.cos(k*math.tau/12)-u*.15) for k in range(12)] for u,r in ((-20,270),(60,235),(150,205),(230,160),(290,80))],[STONE[5],STONE[4],STONE[3],STONE[2]],bottom=False)
    p.pane([(c[0]+150*math.sin(k*math.tau/12),UP+170+95*math.cos(k*math.tau/12),c[2]-190+70*math.cos(k*math.tau/12)) for k in range(12)],h(8,7,58),look=(0,.7,-1))
L.put(p,'eyes','eyes',most=4)
p=L.piece(); p.part('water'); G=[(0.38,.7,h(7,6,58)),(.7,1.0,h(6,6,44)),(1.0,1.4,h(6,6,31)),(1.4,1.9,h(5,5,21)),(1.9,2.5,h(4,4,12)),(2.5,3.4,h(30,1,6)),(3.4,8.2,h(30,1,4))]
for a,b,c in G: p.band(pts(offset(O,a),2),pts(offset(O,b),2),c)
L.put(p,'water','water',box=(13,13,1,1),ambient=60,contrast=0)
p=L.piece(); E=offset(O,4.3); n=len(E)
for k in range(0,n,2):
    x,y=E[k]
    if abs(x)<4.5 and y<-8: continue
    f=math.degrees(math.atan2(-x,-y)); hood(p,x+R.uniform(-.4,.4),y+R.uniform(-.4,.4),f,R.choice((330,390,450)) if y>-4 else 280,95,R,[h(22,1,26),h(22,1,20),h(22,0,3)])
L.scatter(p,'hood','hood',cell=5)
p=L.piece(); p.part('wall'); W=[]; m=64
for u,d in ((-10,0),(180,-60),(420,-20),(700,60)): W.append([((17+(.7 if k%2 else -.4))*T*math.sin(k*math.tau/m)+0,u,(17+(.7 if k%2 else -.4)+d/128)*T*math.cos(k*math.tau/m)) for k in range(m)])
for a,b,c in zip(W,W[1:],(h(22,1,13),h(22,1,10),h(22,1,7))):
    for k in range(m):
        t=360*k/m
        if abs(t-180)<14: continue
        j=(k+1)%m; p.pane([a[k],a[j],b[j],b[k]],c,look=(-a[k][0],0,-a[k][2]))
L.scatter(p,'wall','wall',cell=6)
L.save('A the greater ray',floor_tiles=9.5,look_at=[13.5,13.5],actors=[{'use':'../../ferryman','at':[11,11],'angle':0}],players=[{'at':[13,8],'angle':1024}])
