"""ask/sheets.py old A,B .. | six N_OPUS N_FABLE SEED OURS,.. REAL,.. [k ours a sheet]: draws sheets into the neutral room and notes the key"""
import sys,json,random,os; from pathlib import Path; from PIL import Image,ImageDraw,ImageFont
SP=Path(os.environ['SP'])/'u'; K=Path('ask/keys.json'); key=json.loads(K.read_text()) if K.exists() else {}; f=ImageFont.truetype('arialbd.ttf',26); pic=lambda n: Image.open(f'ask/pic/{n}.png')
def code(r):
    while True:
        c=''.join(r.choice('bcdfghjklmnpqrstvwxyz') for _ in range(5))
        if c not in key: return c
def save(im,kind,model,places,r): c=code(r); im.save(SP/f'{c}.png'); key[c]=dict(kind=kind,model=model,places=places); print(c,model,kind,places)
r=random.Random(int(sys.argv[4]) if sys.argv[1]=='six' else 77)
if sys.argv[1]=='old':
    for i,p in enumerate(sys.argv[2:]):
        a=p.split(',');  a=a[::-1] if i%2 else a; q=[pic(n) for n in a]; w,h=q[0].size; im=Image.new('RGB',(2*w+6,h+40),(24,25,29)); d=ImageDraw.Draw(im)
        for k,x in enumerate(q): im.paste(x,(k*(w+6),40)); d.text((k*(w+6)+w/2,6),'AB'[k],font=f,fill=(255,255,255))
        save(im,'old',('opus','fable')[i//2%2],a,r)
elif sys.argv[1]=='pools':          # pools N_OPUS N_FABLE SEED KIND A,B,..:n C,D,..:n
    no,nf,r=int(sys.argv[2]),int(sys.argv[3]),random.Random(int(sys.argv[4])); kind=sys.argv[5]; P=[(q.rsplit(':',1)[0].split(','),int(q.rsplit(':',1)[1])) for q in sys.argv[6:]]; bag=[[] for _ in P]
    for i in range(no+nf):
        L=[]
        for (names,n),b in zip(P,bag):
            for _ in range(n):
                if not any(x not in L for x in b): b+=r.sample(names,len(names))
                x=next(x for x in b if x not in L); b.remove(x); L.append(x)
        r.shuffle(L); w,h=540,708; im=Image.new('RGB',(3*w+12,2*(h+36)),(24,25,29)); d=ImageDraw.Draw(im)
        for k,n in enumerate(L): x,y=k%3*(w+6),k//3*(h+36); im.paste(pic(n).resize((w,h),Image.LANCZOS),(x,y+34)); d.text((x+w/2,y+3),str(k+1),font=f,fill=(255,255,255))
        save(im,kind,'opus' if i<no else 'fable',L,r)
else:
    no,nf,_,O,R_=int(sys.argv[2]),int(sys.argv[3]),0,sys.argv[5].split(','),sys.argv[6].split(','); ko=int(sys.argv[7]) if len(sys.argv)>7 else 3; po,pr=[],[]
    def draw(pool,L,n,have):
        out=[]
        while len(out)<n:
            if not pool: pool+=r.sample(L,len(L))
            x=next((y for y in pool if y not in out),None)
            if x is None: pool+=r.sample(L,len(L)); continue
            pool.remove(x); out.append(x)
        return out
    for i in range(no+nf):
        L=draw(po,O,ko,0)+draw(pr,R_,6-ko,0); r.shuffle(L); w,h=540,708; im=Image.new('RGB',(3*w+12,2*(h+36)),(24,25,29)); d=ImageDraw.Draw(im)
        for k,n in enumerate(L): x,y=k%3*(w+6),k//3*(h+36); im.paste(pic(n).resize((w,h),Image.LANCZOS),(x,y+34)); d.text((x+w/2,y+3),str(k+1),font=f,fill=(255,255,255))
        save(im,'six','opus' if i<no else 'fable',L,r)
K.write_text(json.dumps(key,indent=0))
