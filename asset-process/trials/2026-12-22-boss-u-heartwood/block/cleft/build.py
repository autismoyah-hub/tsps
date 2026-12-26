import sys, math, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from common import *
s = Skin()
# each half: (up, gap, half width, depth front, depth back, lean x)
ROWS = [(165,2,95,85,80,0),(235,22,100,92,82,0),(325,50,108,100,88,0),(410,20,135,108,100,8),(490,26,120,92,92,18),(560,42,82,62,66,30)]
for q in (1,-1):
    s.part('half','half%d'%q)
    loops = []
    for up,g,w,f,b,l in ROWS:
        P = [(g,up,-f*.82),(g+w*.55,up,-f),(g+w,up-6,-f*.35),(g+w*.96,up-8,b*.45),(g+w*.55,up,b),(g,up,b*.75),(g-2,up,0)]
        loops.append([s.v(q*(x+l),u,z) for x,u,z in P])
    for i,(A,B) in enumerate(zip(loops,loops[1:])):
        loopstrip(s,A,B,lambda k: [BARK,BARK,BARK2,BARK,BARK2,RUST,OCH][k])
    s.fan(loops[0], (q*55,140,0), BARK2)
    s.fan(loops[-1], (q*105,620,10), [OCH,RUST,CREAM,RUST,OCH,PLUM,PLUM])
    # splinters on the crown
    for x,u,z,tx,tu,tz in [(90,540,-30,105,660,-45),(120,540,30,150,625,55),(60,545,30,62,612,50)]:
        r = s.ring((q*x,u,z),20,20,4); s.fan(r,(q*tx,tu,tz),[BARK3,BARK2,BARK,BARK2])
    # leg and root toes
    s.part('leg','leg%d'%q)
    s.limb([((q*70,190,0),55,55),((q*125,120,-25),48,48),((q*120,55,5),30,30),((q*132,14,-10),38,40)], BARK2, sides=6)
    for tx,tz in [(150,-105),(205,-10),(150,70)]:
        s.bar([(q*128,30,-10),(q*(132+(tx-132)*.6),24,tz*.6),(q*tx,2,tz)],20,BARK,n=4,w2=5)
    # arm: a broken bough
    s.part('arm','arm%d'%q)
    s.limb([((q*150,450,0),50,50),((q*255,385,25),34,34),((q*285,270,-25),40,40),((q*270,160,-70),46,46)], BARK, sides=6)
    for tx,tu,tz in [(300,70,-130),(255,62,-100),(330,110,-60)]:
        s.bar([(q*272,165,-70),(q*tx,tu,tz)],18,CREAM,n=4,w2=3)
    s.bar([(q*255,385,30),(q*300,470,60),(q*292,540,70)],18,BARK3,n=4,w2=4)
    # eye and teeth
    s.part('eye','half%d'%q)
    e = s.pts([(q*40,470,-108),(q*86,494,-112),(q*72,462,-115)]); s.tri(*e,AMB2)
    s.part('teeth','half%d'%q)
    for i,(u,g,f) in enumerate([(230,22,88),(280,38,94),(370,36,100),(420,22,104),(510,32,86)]):
        base = [(q*(g+2),u+18,-f*.82),(q*(g+2),u-18,-f*.82),(q*(g+22),u,-f*.93)]
        a = s.pts(base); tip = s.v(q*(g-30 if g>28 else 0),u-(8 if q>0 else -16),-f*.86)
        for k in range(3): s.tri(a[k],a[(k+1)%3],tip,CREAM)
# the heart
s.part('heart','heart')
r = [s.ring((0,u,-10),rx,rx,6) for u,rx in [(285,30),(320,48),(362,30)]]
s.tube(r,[AMB,AMB2],close=None); s.fan(r[0],(0,262,-10),RUST); s.fan(r[-1],(0,392,-10),AMB)
from osrskit.rig import Rig
D=os.path.dirname(os.path.abspath(__file__))
R=Rig('blk'); R.joint('root',None,(0,0,0),own=['half1','half-1','leg1','leg-1','arm1','arm-1','heart','eye','teeth'])
R.pins(s); m=s.finish(R.numbers()); m.save(os.path.join(D,'model.bin'))
R.clip('idle',60,{0:{},30:{}}); R.write(os.path.join(D,'clips'))
