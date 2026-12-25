"""one body, three stances -> stance.png"""
import csv,json,os,re; from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
F=lambda s,b=True: ImageFont.truetype('arialbd.ttf' if b else 'arial.ttf',s); SP=Path(os.environ['SP'])
key=json.load(open('ask/keys.json')); i=key['kjypt']['places'].index('low1'); sh=Image.open(SP/'v/kjypt.png'); up=sh.crop((i%3*546,i//3*744+34,i%3*546+540,i//3*744+34+708))
J={}
for r in csv.DictReader(open('judges.csv',encoding='utf8')):
    q={'believed, head larger':0,'believed, final body':0,'believed, second form upright':1,'believed, second form spread over the doors':2}.get(r['question'])
    if q is None: continue
    n=next(k for k,p in enumerate(r['who_stood_where'].split(' | ')) if p.startswith('Hasp'))+1; m=re.search(rf'(?<!\d){n}:\s*(.*?)\s*\|\s*(\d+)\s*\|',r['answer']); J.setdefault(q,[]).append((int(m[2]),'' if m[1].lower()=='no' else m[1],'opus' in r['model']))
W,CW=2010,640; im=Image.new('RGB',(W,1500),(24,25,29)); d=ImageDraw.Draw(im); ink,dim,A,B=(238,238,232),(165,166,160),(240,160,60),(95,170,235)
d.text((30,18),'What keeps him his own: not the body, the stance',font=F(38),fill=ink); d.text((30,68),'One body, one skin, one face, one pair of doors, the same two cameras.',font=F(22,False),fill=dim)
T=[('HIS FEET HOLD THEM','the first form: one hand on the floor, one to spare'),('HE STANDS BEFORE THEM','the second form as it was at first'),('HIS WHOLE LENGTH HOLDS THEM','the second form as it is now')]; P=[Image.open('ask/pic/h5.png').resize((540,708),Image.LANCZOS),up,Image.open('ask/pic/low2.png').resize((540,708),Image.LANCZOS)]
for k in range(3):
    x=30+k*(CW+15); q=P[k]; L=J[k]; u=[s for s,n,_ in L if not n]; nm=[(s,n) for s,n,_ in L if n]
    d.text((x,112),T[k][0],font=F(28),fill=ink); d.text((x,146),T[k][1],font=F(21,False),fill=dim)
    im.paste(q.crop((105,49,485,295)).resize((CW,415),Image.LANCZOS),(x,180)); im.paste(q.crop((91,415,471,661)).resize((CW,415),Image.LANCZOS),(x,601)); y=1036
    d.text((x,y),f'{sum(u)/len(u):.0f}',font=F(64),fill=ink); d.text((x+90,y+8),'sure he is real, where nobody names him',font=F(21,False),fill=ink); d.text((x+90,y+36),f'taken for somebody else by {len(nm)} of {len(L)}',font=F(21),fill=ink)
    X=lambda s: x+14+s/100*(CW-28); y=1262; d.line((X(0),y,X(100),y),fill=(90,92,96),width=2); d.line((X(41),y-136,X(41),y+10),fill=(150,150,145),width=2); d.text((X(41)-6,y-138),'real ones, 41',font=F(17,False),fill=dim,anchor='ra')
    for t in (0,50,100): d.text((X(t),y+12),str(t),font=F(17,False),fill=dim,anchor='ma')
    seen={}
    for s,n,o in sorted(L): c=A if o else B; b=round(s/4); j=seen.get(b,0); seen[b]=j+1; cx,cy=X(b*4),y-13-j*21; d.ellipse((cx-9,cy-9,cx+9,cy+9),outline=c,fill=None if n else c,width=3)
    for i_,(s,n) in enumerate(sorted(nm)): d.text((x,1304+i_*24),f'taken for {n}, {s}',font=F(18,False),fill=dim)
y=1400; d.ellipse((30,y,48,y+18),fill=A); d.text((56,y-1),'Opus',font=F(18,False),fill=ink); d.ellipse((120,y,138,y+18),fill=B); d.text((146,y-1),'Fable',font=F(18,False),fill=ink); d.ellipse((215,y,233,y+18),outline=ink,width=3); d.text((241,y-1),"gave him somebody else's name.    Dots are gathered in steps of four.",font=F(18,False),fill=ink)
d.text((30,1436),'First form: 16 viewers before the last change of his legs and eyes, 8 after it. "Real ones, 41": real old bosses on the evening\'s sheets, where nobody named them. Agents\' answers, not the owner\'s.',font=F(18,False),fill=dim)
im.save('stance.png'); print({k:(len(v),[q[1] for q in v if q[1]]) for k,v in J.items()})
