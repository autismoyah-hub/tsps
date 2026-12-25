import sys; sys.path.insert(0,'ask'); from reals import R; from osrskit import kinds; from PIL import Image, ImageDraw
from pathlib import Path
P=Path('ask/pic'); P.mkdir(exist_ok=True)
for n in (sys.argv[1:] or R):
    if (P/f'{n}.png').exists(): continue
    try: a=kinds.fight(list(R[n]))
    except BaseException as e: print(n,'FAILED',str(e)[:120]); continue
    w,h=a[0].size; c=Image.new('RGB',(w,2*h+4)); c.paste(a[0],(0,0)); c.paste(a[1],(0,h+4)); c.save(P/f'{n}.png'); print(n,c.size,flush=True)
L=[p for p in sorted(P.glob('*.png'))]; W=8; t=[Image.open(p).resize((230,300)) for p in L]; s=Image.new('RGB',(W*232,((len(L)+W-1)//W)*318)); d=ImageDraw.Draw(s)
for i,(p,q) in enumerate(zip(L,t)): x,y=i%W*232,i//W*318; s.paste(q,(x,y+16)); d.text((x+3,y+2),p.stem,fill=(255,255,255))
s.save('look/contact.png')
