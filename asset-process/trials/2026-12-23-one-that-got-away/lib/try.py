"""try.py OUT FILE : FILE is python: a list of (name, models, recolor) or npc ids; drawn as sheet.py does, larger"""
import sys; from osrskit import stage; from osrskit.asset import game; from osrskit.overlay import Overlay; from PIL import Image, ImageDraw
g=game(); C=eval(open(sys.argv[2]).read()); Z=float(sys.argv[3]) if len(sys.argv)>3 else 4; H=int(sys.argv[4]) if len(sys.argv)>4 else 260; o=Overlay(); base=g.npc(14912); W=[]
for c in C:
    if isinstance(c,int): W.append((f"{c} {g.npc(c)['name']}",c,g.npc(c)['animations'][0]))
    else: n,m,r,*q=c; W.append((n,o.npc(dict(base,name=n,models=m,recolor=[list(x) for x in r])),q[0] if q else 808))
s=stage.Scene(o.build()); V=('front34','side','rear34'); [s.shoot(('b',v),v,[0],1,Z,only=[],near=4) for v in V]
for k,(n,i,q) in enumerate(W): a=s.npc(i,1,q); [s.shoot((k,v),v,[2],1,Z,only=[a],near=4) for v in V]
p=s.run(); L=[]
for k,(n,i,q) in enumerate(W):
    X=[]
    for v in V: im=p[(k,v)][2]; bx=stage.subject_box(im,p[('b',v)][0]) or (0,0,60,120); X.append(im.crop(tuple(bx)))
    z=min(1.2,H/max(x.height for x in X)); X=[x.resize((round(x.width*z),round(x.height*z))) for x in X]; c=Image.new('RGB',(sum(x.width for x in X)+16,H+18),(120,104,72)); xx=2
    for x in X: c.paste(x,(xx,H-x.height)); xx+=x.width+4
    ImageDraw.Draw(c).text((3,H+3),n[:40],fill='white'); L.append(c)
R=[[]]; w=0
for c in L:
    if w+c.width>1900: R.append([]); w=0
    R[-1].append(c); w+=c.width+4
o2=Image.new('RGB',(1900,len(R)*(H+22)),(20,20,24))
for r,row in enumerate(R):
    x=0
    for c in row: o2.paste(c,(x,r*(H+22))); x+=c.width+4
o2.save(sys.argv[1]); print(o2.size)
