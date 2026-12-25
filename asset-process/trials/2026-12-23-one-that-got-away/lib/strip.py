"""strip.py FOLDER CLIP OUT c,c,c [views] [zoom]"""
import sys; from osrskit import stage; from osrskit.asset import Asset; from osrskit.overlay import Overlay; from PIL import Image, ImageDraw
f,cl,out,cs=sys.argv[1:5]; V=(sys.argv[5] if len(sys.argv)>5 else 'front34,side').split(','); Z=float(sys.argv[6]) if len(sys.argv)>6 else 3; cs=[int(x) for x in cs.split(',')]
o=Overlay(); i,c=Asset(f).place(o); s=stage.Scene(o.build()); a=s.npc(i,1,c[cl]); [s.shoot(v,v,cs,1,Z,only=[a],near=5) for v in V]; [s.shoot('b'+v,v,[0],1,Z,only=[],near=5) for v in V]; r=s.run(); R=[]
for v in V:
    b=stage.union([stage.subject_box(r[v][t],r['b'+v][0]) for t in cs],6,r[v][cs[0]].size); R.append([r[v][t].crop(tuple(b)) for t in cs])
w=max(sum(x.width+3 for x in q) for q in R); im=Image.new('RGB',(w,sum(q[0].height+16 for q in R)),(20,20,24)); y=0; d=ImageDraw.Draw(im)
for q in R:
    x=0
    for t,p in zip(cs,q): im.paste(p,(x,y+14)); d.text((x+3,y+1),str(t),fill='yellow'); x+=p.width+3
    y+=q[0].height+16
if im.width>1900: im=im.resize((1900,round(im.height*1900/im.width)))
im.save(out); print(im.size)
