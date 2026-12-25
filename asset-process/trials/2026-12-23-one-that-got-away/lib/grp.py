"""grp.py OUT X,Y,Z : the five round a player on real ground beside real ones, each where I put it (as osrs.py group, with places of my own)"""
import sys, math; sys.path.insert(0,'E:/unified-scratch/night/whole7/U/kit')
from osrskit.look import *; from osrskit import stage; from osrskit.asset import Asset, game; from osrskit.overlay import Overlay
from PIL import Image
P='E:/unified-scratch/night/whole7/pieces/'
W=[('trunkless',(-7,3),'idle',0),('stranger',(-1,3),'idle',47),(11322,(-2,1),'idle',0),('donkey',(3,1),'idle',10),(2837,(6,3),'idle',0),('woodlouse',(-1,-1),'walk',6),('woodlouse',(3,-2),'idle',40),(14126,(1,-3),'idle',0),('dragonfly',(-4,-2),'idle',30),(15757,(6,-3),'idle',10)]
if len(sys.argv)>3: W=eval(open(sys.argv[3]).read())
o=Overlay(); g=game(); C={}; S={}
for f,*_ in W:
    if f in C: continue
    if isinstance(f,int): d=g.npc(f); C[f]=f,dict(idle=d['animations'][0],walk=d['animations'][3]); S[f]=d['size']
    else: a=Asset(P+f); C[f]=a.place(o); S[f]=a.d.get('size',1)
at=stage.SPOTS.get(sys.argv[2]) or tuple(int(x) for x in sys.argv[2].split(',')); s=stage.Scene(o.build(),at); pl=(1,0); tick=24
turn=lambda a,b:int(round(math.atan2(a[0]-b[0],a[1]-b[1])/math.tau*2048))%2048
for f,off,c,st in W: i,cl=C[f]; q=cl.get(c,cl['idle']); s.npc(i,S[f],[(q,st)] if q not in(None,-1) else None,off=off,angle=turn(off,pl))
s.player(off=pl,angle=turn(pl,(-1,2))); [s.shoot(z,'play',[tick],5,z,up=40) for z in(3,1)]; r=s.run(); a,b=r[3][tick],r[1][tick]
im=Image.new('RGB',(a.width+8+b.width,a.height),(24,25,29)); im.paste(a,(0,0)); im.paste(b,(a.width+8,0)); im.save(sys.argv[1]); print(im.size)
