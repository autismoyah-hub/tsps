import sys, math, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from common import *
s = Skin()
def ringsx(rows, col):
    R=[s.ring((0,u,z),rx,ry,8,axis=ax) for u,z,rx,ry,ax in rows]
    for A,B in zip(R,R[1:]): loopstrip(s,A,B,col)
    return R
s.part('trunk','trunk')
R=ringsx([(190,130,70,70,(0,.3,-1)),(230,70,110,100,(0,.6,-1)),(320,0,125,110,(0,1,-.7)),(410,-60,100,95,(0,.8,-1)),(440,-120,80,80,(0,.2,-1))],lambda k:[BARK,BARK2,BARK,BARK,BARK2,BARK,BARK,BARK2][k])
s.fan(R[0],(0,170,165),BARK2)
# root wad: a face with roots round it
s.part('face','head')
F=[s.ring((0,u,z),rx,ry,8,axis='back') for u,z,rx,ry in [(440,-125,85,85),(430,-165,95,95),(425,-185,60,66)]]
loopstrip(s,R[-1],F[0],BARK); loopstrip(s,F[0],F[1],OCH); loopstrip(s,F[1],F[2],RUST); s.fan(F[2],(0,420,-192),CREAM)
s.fan(F[0],(0,440,-100),BARK2)
for q in (1,-1):
    a=s.pts([(q*18,450,-196),(q*52,475,-192),(q*46,440,-194)]); s.tri(*a,AMB2)
for k in range(9):
    t=math.radians(-60+k*37.5); c,sn=math.cos(t),math.sin(t)
    p0=(85*c,440+85*sn,-135); p1=(160*c,440+150*sn,-145+ (40 if k%2 else -10)); p2=(215*c+ (20 if k%2 else -15),440+205*sn - 40,-110+(50 if k%3 else 0))
    s.bar([p0,p1,p2],24,BARK3 if k%3 else CREAM,n=4,w2=4)
# legs: branches
for q in (1,-1):
    s.part('arm','arm%d'%q)
    s.limb([((q*110,350,-50),55,55),((q*235,270,-60),38,38),((q*210,140,-120),42,42),((q*230,20,-150),48,48)],BARK,sides=6)
    for tx,tz in [(280,-220),(190,-240),(290,-100)]:
        s.bar([(q*232,40,-150),(q*tx,2,tz)],18,CREAM,n=4,w2=3)
    s.part('leg','leg%d'%q)
    s.limb([((q*75,230,70),50,50),((q*170,150,40),36,36),((q*140,70,160),28,28),((q*165,12,140),36,36)],BARK2,sides=6)
    for tx,tz in [(215,80),(170,60),(220,190)]:
        s.bar([(q*165,25,140),(q*tx,2,tz)],16,BARK3,n=4,w2=3)
# broken boughs on the back
s.part('boughs','trunk')
for p,m,t in [((40,390,20),(90,520,80),(70,600,70)),((-30,370,50),(-120,470,130),(-180,480,190)),((10,300,90),(30,370,200),(60,450,230))]:
    s.bar([p,m,t],30,BARK3,n=5,w2=8)
    s.cube(t,(14,14,14),(OCH,RUST,BARK))
s.finish({}).save(os.path.join(os.path.dirname(os.path.abspath(__file__)),'model.bin'))
