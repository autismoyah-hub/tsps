"""python ask/deal.py KIND SEED OURS:N_OPUS:N_FABLE ..   a sheet: one of ours, four real ones of no known kind, one real one of a kind, never two in one place"""
import sys,json,random,os; from pathlib import Path; from PIL import Image,ImageDraw,ImageFont
SP=Path(os.environ['SP'])/'v'; K=Path('ask/keys.json'); key=json.loads(K.read_text()) if K.exists() else {}; f=ImageFont.truetype('arialbd.ttf',26)
P={'k-confusion':'smoke','k-reaper':'smoke','thermy':'smoke','k-everlasting':'yard','k-headless':'yard','bouncer':'yard','k-inadequacy':'nest','penance':'nest','k-slagilith':'cave','k-tolna':'cave','chronozon':'cave','k-untouchable':'plants','deranged':'plants','k-shaikahan':'beach','chaosele':'waste','agrith':'spikes'}
NK=['thermy','penance','chaosele','chronozon','agrith','deranged','bouncer'] if sys.argv[1]!='ladder' and sys.argv[1]!='ladder2' else [n for n in P if n.startswith('k-')]+['thermy','penance','chaosele']; KN=['vardorvis','muspah','baba','kephri','yama']; P.update({n:n for n in KN}); r=random.Random(int(sys.argv[2])); use=None
use={n:0 for n in P}
def pick(pool,taken):
    c=[n for n in pool if P[n] not in taken]; m=min(use[n] for n in c); n=r.choice([n for n in c if use[n]==m]); use[n]+=1; taken.add(P[n]); return n
for a in sys.argv[3:]:
    o,no,nf=a.split(':')
    for m in ['opus']*int(no)+['fable']*int(nf):
        T=set(); kn=pick(KN,T); L=[o,kn]+[pick(NK,T) for _ in range(4)]; r.shuffle(L); w,h=540,708; im=Image.new('RGB',(3*w+12,2*(h+36)),(24,25,29)); d=ImageDraw.Draw(im)
        for k,n in enumerate(L): x,y=k%3*(w+6),k//3*(h+36); im.paste(Image.open(f'ask/pic/{n}.png').resize((w,h),Image.LANCZOS),(x,y+34)); d.text((x+w/2,y+3),str(k+1),font=f,fill=(255,255,255))
        while (c:=''.join(r.choice('bcdfghjklmnpqrstvwxyz') for _ in range(5))) in key: pass
        im.save(SP/f'{c}.png'); key[c]=dict(kind=sys.argv[1],model=m,places=L); print(c,m,o)
K.write_text(json.dumps(key,indent=0)); print(use)
