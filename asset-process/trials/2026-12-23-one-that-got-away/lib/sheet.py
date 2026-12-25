"""sheet.py OUT id,id,.. [cols] : people as they stand, front34 and rear34, with id and name"""
import sys,json; from osrskit import stage; from osrskit.asset import game; from osrskit.overlay import Overlay; from PIL import Image, ImageDraw
g=game(); out=sys.argv[1]; ids=json.load(open(sys.argv[2])) if sys.argv[2].endswith('.json') else [int(x) for x in sys.argv[2].split(',')]; a,b=(int(x) for x in (sys.argv[3] if len(sys.argv)>3 else '0:999').split(':')); ids=ids[a:b]; cols=int(sys.argv[4]) if len(sys.argv)>4 else 10
s=stage.Scene(); s.shoot('b','front34',[0],1,3,only=[],near=4); 
for i in ids:
    n=s.npc(i,g.npc(i)['size'],g.npc(i)['animations'][0]); s.shoot((i,0),'front34',[2],1,3,only=[n],near=4); s.shoot((i,1),'rear34',[2],1,3,only=[n],near=4)
s.shoot('r','rear34',[0],1,3,only=[],near=4); p=s.run(); C=[]
for i in ids:
    x=[]
    for k,bl in ((0,p['b'][0]),(1,p['r'][0])):
        im=p[(i,k)][2]; bx=stage.subject_box(im,bl) or (0,0,60,120); x.append(im.crop(tuple(bx)))
    h=150; x=[q.resize((max(1,round(q.width*h/max(q.height,1)*min(1,q.height/150))),round(h*min(1,q.height/150)))) for q in x]; c=Image.new('RGB',(190,172),(120,104,72)); xx=2
    for q in x: q=q if q.width<94 else q.resize((93,round(q.height*93/q.width))); c.paste(q,(xx,158-q.height if q.height<=156 else 2)); xx+=95
    ImageDraw.Draw(c).text((2,160),f'{i} {g.npc(i)["name"]}'[:32],fill='white'); C.append(c)
R=(len(C)+cols-1)//cols; o=Image.new('RGB',(cols*192,R*174),(20,20,24))
for k,c in enumerate(C): o.paste(c,(k%cols*192,k//cols*174))
o.save(out); print(o.size)
