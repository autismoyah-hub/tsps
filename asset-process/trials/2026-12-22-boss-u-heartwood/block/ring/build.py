import sys, math, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from common import *
s = Skin()
s.part('disc','disc')
def circ(r,u,z,n=12,tilt=.25,jag=None):
    return [s.v(r*math.cos(math.tau*k/n)*(jag[k%len(jag)] if jag else 1), u+r*math.sin(math.tau*k/n)*(jag[k%len(jag)] if jag else 1), z+tilt*r*math.sin(math.tau*k/n)) for k in range(n)]
j=[1,1.08,.97,1.05,.93,1.1]
B0=circ(190,330,-40,jag=j); F0=circ(196,330,-95,jag=j)
loopstrip(s,B0,F0,lambda k:BARK2 if k%2 else BARK)
rings=[F0]
for r,z,c in [(165,-102,OCH),(130,-105,CREAM),(95,-108,RUST),(62,-112,PLUM),(36,-100,OCH)]:
    n=circ(r,330,z); loopstrip(s,rings[-1],n,c); rings.append(n)
s.fan(rings[-1],(0,330,-135),AMB)
s.fan(B0,(0,310,110),BARK)
for q in (1,-1):
    s.part('leg','leg%d'%q)
    for i,(hu,hz,kx,kz,fx,fz) in enumerate([(230,-40,270,-120,290,-170),(230,20,300,30,300,40),(250,60,240,130,250,190)]):
        s.limb([((q*90,hu,hz),40,40),((q*(kx-40),hu+60,(hz+kz)/2),30,30),((q*kx,150,kz),30,30),((q*fx,8,fz),16,16)],BARK,sides=5)
    s.part('claw','claw%d'%q)
    s.limb([((q*150,230,-70),40,40),((q*250,300,-150),45,45),((q*200,230,-250),55,55),((q*120,200,-290),10,10)],BARK3,sides=6)
s.part('log','log')
R=[s.ring((0,u,z),r,r,8,axis='back') for u,z,r in [(300,-40,120),(280,80,100),(260,190,80)]]
for A,B in zip(R,R[1:]): loopstrip(s,A,B,BARK2)
s.fan(R[-1],(0,260,210),OCH)
for x,u,z in [(60,370,40),(-70,350,90),(20,340,150)]:
    s.bar([(x*.6,u-50,z),(x,u+70,z+40),(x*1.6,u+150,z+30)],22,BARK,n=4,w2=4)
s.finish({}).save(os.path.join(os.path.dirname(os.path.abspath(__file__)),'model.bin'))
