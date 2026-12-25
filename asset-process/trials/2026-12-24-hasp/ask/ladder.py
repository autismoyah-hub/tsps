"""the ladder in one picture -> ladder.png"""
import csv,json,re
from PIL import Image,ImageDraw,ImageFont
F=lambda s,b=True: ImageFont.truetype('arialbd.ttf' if b else 'arial.ttf',s)
key=json.load(open('ask/keys.json')); J={}
for r in csv.DictReader(open('ask/six.csv',encoding='utf8')):
    pl=key[r['sheet']]['places']
    for n,name,s in re.findall(r'(\d):\s*(.*?)\s*\|\s*(\d+)\s*\|',r['answer']):
        p=pl[int(n)-1]
        if p in('d1','d2','d3','s1','s2','s3') and key[r['sheet']]['kind'].startswith('ladder'): J.setdefault(p,[]).append((int(s),'' if name.lower()=='no' else name,'opus' in r['model']))
W,CW=2010,640; im=Image.new('RGB',(W,1520),(24,25,29)); d=ImageDraw.Draw(im); ink,dim,A,B=(238,238,232),(165,166,160),(240,160,60),(95,170,235)
d.text((30,18),'How strange may he be?',font=F(38),fill=ink); d.text((30,68),'The same being, the same skin, the same doors. Eight fresh viewers a step, each asked how sure they are that he is really from the game.',font=F(22,False),fill=dim)
T=[('1  PLAIN','head on a neck, two legs'),('2  A LITTLE STRANGE','no head: a fold in the chest with two eyes'),('3  STRANGE','no face and no legs: a back on two hands')]
for k in range(3):
    x=30+k*(CW+15); q=Image.open(f'ask/pic/d{k+1}.png'); L=J[f'd{k+1}']; u=[s for s,n,_ in L if not n]; nm=[(s,n) for s,n,_ in L if n]
    d.text((x,112),T[k][0],font=F(28),fill=ink); d.text((x,146),T[k][1],font=F(21,False),fill=dim)
    im.paste(q.crop((150,70,690,420)).resize((CW,415),Image.LANCZOS),(x,180)); im.paste(q.crop((130,590,670,940)).resize((CW,415),Image.LANCZOS),(x,601))
    y=1036; d.text((x,y),f'{sum(u)/len(u):.0f}',font=F(64),fill=ink); d.text((x+90,y+8),'sure he is real, where nobody names him',font=F(21,False),fill=ink); d.text((x+90,y+36),f'taken for somebody else by {len(nm)} of {len(L)}',font=F(21),fill=ink)
    X=lambda s: x+14+s/100*(CW-28)
    y=1190; d.line((X(0),y,X(100),y),fill=(90,92,96),width=2); d.line((X(40),y-62,X(40),y+10),fill=(150,150,145),width=2); d.text((X(40)-6,y-84),'real ones, 40',font=F(17,False),fill=dim,anchor='ra')
    for t in (0,50,100): d.text((X(t),y+12),str(t),font=F(17,False),fill=dim,anchor='ma')
    seen={}
    for s,n,o in sorted(L):
        c=A if o else B; j=seen.get(s,0); seen[s]=j+1; cx,cy=X(s),y-14-j*24
        d.ellipse((cx-9,cy-9,cx+9,cy+9),outline=c,fill=None if n else c,width=3)
    for i,(s,n) in enumerate(sorted(nm)): d.text((x,1232+i*24),f'taken for {n}, {s}',font=F(18,False),fill=dim)
y=1318; ly=1190
d.ellipse((30,y,48,y+18),fill=A); d.text((56,y-1),'Opus',font=F(18,False),fill=ink); d.ellipse((120,y,138,y+18),fill=B); d.text((146,y-1),'Fable',font=F(18,False),fill=ink); d.ellipse((215,y,233,y+18),outline=ink,width=3); d.text((241,y-1),'gave him somebody else\'s name',font=F(18,False),fill=ink)
m=lambda p: sum(s for s,n,_ in J[p] if not n)/len([1 for s,n,_ in J[p] if not n])
d.text((30,1358),'No step falls below the real ones. The drop from 2 to 3 is Opus alone (three viewers). What goes first, at step 2, is his own name.',font=F(24),fill=ink)
d.text((30,1396),f'The same three as a burier in a real cemetery: {m("s1"):.0f}, {m("s2"):.0f}, {m("s3"):.0f} ({len(J["s1"])}, {len(J["s2"])}, {len(J["s3"])} viewers), none named. There the ground was blamed ("graves too evenly scattered"), Jagex\'s own.',font=F(21,False),fill=dim)
d.text((30,1428),'What was made of it: step 1\'s head, and the strangeness moved into what he does (feet on the doors, one hand free): 46, taken for somebody else by 1 of 24.',font=F(21,False),fill=dim)
d.text((30,1460),'"Real ones, 40": the real bosses of no known kind on the same sheets, where nobody named them. Agents\' answers, not the owner\'s.',font=F(18,False),fill=dim)
im.save('ladder.png'); print({k:(len(v),sum(1 for q in v if q[1])) for k,v in J.items()})
