"""The stance everything is drawn into, and the size. One place."""
import frame as X
K=1.09
def two(d):
    o={}
    for k,v in d.items():
        if k[0]=='*':
            n,dot,m=k[1:].partition('.'); o[n+'L'+dot+m]=v; o[n+'R'+dot+m]=v if m=='scale' else (-v[0],v[1],v[2]) if m=='move' else (v[0],-v[1],-v[2])
        else: o[k]=v
    return o
STANCE=two({'pelvis':(8,0,0),'pelvis.move':(0,-22,26),'spine':(-17,0,0),'chest':(-17,0,0),'neck':(-14,0,0),'head':(32,0,0),'head.scale':(1.5,1.48,1.5),'neck.scale':(1.5,1,1.5),
 'chest.scale':(1.08,1,1.1),'*arm':(14,0,3),'*arm.scale':(1.2,1.12,1.16),'*fore':(46,-18,14),'*fore.scale':(1.28,1.24,1.28),'*hand':(10,0,0),'*hand.scale':(1.45,1.45,1.45),'*leg':(26,12,-15),'*leg.scale':(1.1,1,1.1),'*shin':(-42,0,2),'*shin.scale':(1.12,1.05,1.12),'*foot':(9,0,13),'*foot.scale':(1.15,1.1,1.15),'*sh.scale':(1.08,1.02,1.1),'*sh':(0,0,9),'jaw':(-22,0,0),'*foot.world':(0,13,0),'*w1.world':(4,0,0),'tab.world':(4,0,0),'tabB.world':(-6,0,0)})
