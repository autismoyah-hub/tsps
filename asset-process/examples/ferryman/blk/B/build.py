import sys; sys.path.insert(0, '..')
from h import *
s = new(); D, D2, D3 = h(10,3,22), h(10,3,28), h(8,3,40); PK, K, T, Y = h(1,5,42), h(0,5,12), h(8,2,84), h(9,7,60)
body(s,[((0,330,-120),50,40),((0,380,-80),120,80),((0,410,10),140,110),((0,350,130),110,100),((0,250,230),60,60),((0,170,330),30,44),((0,120,430),6,70)],10,[D,D,D2,D2,D3])
def neck(q,root,mid,low,foot,r):
    f=foot
    s.limb([(root,r*1.1,r*1.2),(mid,r*.8,r*.8),(low,r*.62,r*.62),((f[0],70,f[2]),r*.95,r*1.05),((f[0],26,f[2]-6),r*1.25,r*1.35)],[D2,D,D,D2],sides=8,stagger=False,end=None,crest=0,hollow=0)
    s.limb([((f[0],30,f[2]-6),r*1.3,r*1.4),((f[0],4,f[2]-6),r*1.4,r*1.5)],[PK],sides=8,stagger=False,crest=0,hollow=0)
    for k in range(9):
        t=math.tau*k/9; x,z=f[0]+r*1.35*math.cos(t),f[2]-6+r*1.45*math.sin(t); s.fan(s.ring((x,14,z),9,9,3),(x+8*math.cos(t),-2,z+8*math.sin(t)),T)
    s.decal([(f[0]+q*r*.95,86,f[2]-26),(f[0]+q*r*1.0,64,f[2]-40),(f[0]+q*r*1.1,66,f[2]-6)],Y,(q,.3,-.2),lift=8)
for q in (1,-1):
    neck(q,(q*90,380,-60),(q*190,330,-120),(q*210,180,-190),(q*190,0,-230),54)
    neck(q,(q*80,320,120),(q*150,260,170),(q*160,140,180),(q*150,0,160),36)
done(s,'B mouthwalker')
