import sys; sys.path.insert(0, '..')
from h import *
s = new(); D, D2, D3 = h(11,3,24), h(10,3,32), h(12,3,17); B, B2 = h(7,2,60), h(7,3,48); PK, K, Y = h(0,5,34), h(0,5,10), h(9,7,60); SK = h(14,2,26)
def dome(pts,cols,flip=1):
    R=[s.ring(c,rx,ry,12,axis='up') for c,rx,ry in pts]
    for i,(a,b) in enumerate(zip(R,R[1:])): s.between(a,b,cols[i],both=False)
    s.cap(R[0],cols[0]); s.cap(R[-1],cols[-1])
# lower shell, upper shell tilted open
dome([((0,120,10),130,150),((0,170,-10),220,240),((0,230,-20),240,270)],[B2,B])
s.part('mouth'); dome([((0,226,-20),215,245),((0,236,-20),215,245)],[PK])
s.part('up')
def up(y,z): a=math.radians(26); z0,y0=250,240; return (0,y0+(y-y0)*math.cos(a)-(z-z0)*math.sin(a),z0+(z-z0)*math.cos(a)+(y-y0)*math.sin(a))
R=[s.ring(up(y,z),rx,ry,12,axis=(0,math.cos(.45),math.sin(.45)),across=(1,0,0)) for y,z,rx,ry in ((236,-20,215,245),(240,-20,250,280),(300,0,230,250),(370,20,150,170),(410,30,60,70))]
for a,b,c in zip(R,R[1:],(B2,D,D2,D3)): s.between(a,b,c,both=False)
s.cap(R[0],K); s.cap(R[-1],D3)
for k in range(9):
    t=math.pi*(k+.5)/9; x,z=205*math.cos(t),-20-250*math.sin(t); s.fan(s.ring((x,232,z),16,16,4),(x,280,z),B)
for q in (1,-1):
    s.limb([((q*150,180,-110),50,54),((q*240,130,-150),42,46),((q*250,30,-190),36,40),((q*256,6,-210),52,56)],[SK],sides=6)
    s.limb([((q*150,170,150),50,54),((q*220,120,190),40,46),((q*230,30,200),32,36),((q*236,6,190),46,50)],[SK],sides=6)
s.limb([((0,236,40),40,30),((0,280,-120),34,26),((0,330,-260),40,36),((0,320,-300),20,20)],[PK],sides=6)
s.decal([(-16,340,-306),(16,340,-306),(0,312,-316)],Y,(0,0,-1),lift=14)
s.limb([((0,150,240),30,30),((0,60,340),16,16),((0,20,420),3,3)],[SK],sides=5)
done(s,'E backbiter')
