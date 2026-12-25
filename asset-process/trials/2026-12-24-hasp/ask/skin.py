"""the brown one and the grey one, by their sheets -> skin.png"""
import csv,json,os,re; from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
F=lambda s,b=True: ImageFont.truetype('arialbd.ttf' if b else 'arial.ttf',s); SP=Path(os.environ['SP'])
def cut(room,code):
    i=next(k for k,p in enumerate(json.load(open(SP/f'{room}-key/believed.json'))[code]['places']) if p.startswith('ours')); s=Image.open(SP/room/f'{code}.png'); w=(s.width-12)//3; h=(s.height)//2-36; x,y=i%3*(w+6),i//3*(h+36)+34; return s.crop((x,y,x+w,y+h))
old=Image.open('ask/pic/h5.png').resize((540,708),Image.LANCZOS)
C=[('BROWN','his feet on one leaf; 24 viewers',old,('believed, head larger','believed, final body')),('GREY 1 and 2','before the crack, a foot on each leaf; 12',cut('v9','skrgw'),('believed, grey 1: a foot on each leaf','believed, grey 2: pale feet')),('GREY 3, AS HE NOW IS','aslant, lit as he lies; 4',cut('v12','vfyln'),('believed, grey 3: aslant, lit as he lies',))]
W,CW=2010,640; im=Image.new('RGB',(W,1290),(24,25,29)); d=ImageDraw.Draw(im); ink,dim,A,B=(238,238,232),(165,166,160),(240,160,60),(95,170,235); rows=list(csv.DictReader(open('judges.csv',encoding='utf8')))
d.text((30,18),'The same boss in another skin',font=F(38),fill=ink)
for k,(t,u_,q,Q) in enumerate(C):
    L=[]
    for r in rows:
        if r['question'] in Q: n=r['who_stood_where'].split(' | ').index('Hasp')+1; m=re.search(rf'(?<!\d){n}:\s*(.*?)\s*\|\s*(\d+)\s*\|',r['answer']); L.append((int(m[2]),'' if m[1].lower()=='no' else m[1],'opus' in r['model']))
    x=30+k*(CW+15); u=[s for s,n,_ in L if not n]; nm=[(s,n) for s,n,_ in L if n]; q=q.resize((540,708))
    d.text((x,76),t,font=F(28),fill=ink); d.text((x,110),u_,font=F(21,False),fill=dim); im.paste(q.crop((130,80,440,280)).resize((CW,413),Image.LANCZOS),(x,144)); im.paste(q.crop((130,415,440,615)).resize((CW,413),Image.LANCZOS),(x,563)); y=990
    d.text((x,y),f'{sum(u)/len(u):.0f}',font=F(64),fill=ink); d.text((x+90,y+8),'sure he is real, where nobody names him',font=F(21,False),fill=ink); d.text((x+90,y+36),f'taken for somebody else by {len(nm)} of {len(L)}'+(f' ({nm[0][1]})' if nm else ''),font=F(21),fill=ink)
    X=lambda s: x+14+s/100*(CW-28); y=1206; ref=41 if k==0 else 43; d.line((X(0),y,X(100),y),fill=(90,92,96),width=2); d.line((X(ref),y-120,X(ref),y+8),fill=(150,150,145),width=2); d.text((X(ref)-6,y-122),f'real ones, {ref}',font=F(17,False),fill=dim,anchor='ra')
    for v in (0,50,100): d.text((X(v),y+10),str(v),font=F(17,False),fill=dim,anchor='ma')
    seen={}
    for s,n,o in sorted(L): c=A if o else B; b=round(s/4); j=seen.get(b,0); seen[b]=j+1; cx,cy=X(b*4),y-13-j*21; d.ellipse((cx-9,cy-9,cx+9,cy+9),outline=c,fill=None if n else c,width=3)
d.text((30,1250),'Orange Opus, blue Fable, a ring: gave him somebody else\'s name. "Real ones": real old bosses nobody named; all evening for the brown one, on the same sheets for the grey. Agents\' answers, not the owner\'s.',font=F(18,False),fill=dim)
im.save('skin.png')
