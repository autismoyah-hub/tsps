"""all his forms on one sheet -> SP/v10/CODE.png, six codes"""
import os,random,json; from pathlib import Path; from PIL import Image,ImageDraw,ImageFont
SP=Path(os.environ['SP'])/'v10'; f=ImageFont.truetype('arialbd.ttf',26); W,H=640,412; c=Image.new('RGB',(3*W+12,2*(H+36)),(24,25,29)); d=ImageDraw.Draw(c); a=Image.open('ask/pic/g4.png'); b=Image.open('ask/pic/low3.png'); s=Image.open('scratch/st.png').convert('RGB'); p=Image.open('pet/pet.png').convert('RGB')
fit=lambda q: q.resize((W,H),Image.LANCZOS)
end=s.crop((s.width-768 if s.width>1500 else 0,0,s.width,s.height)) if s.width>=1536 else s
pt=Image.new('RGB',(W,H),(150,128,86)); [pt.paste(p.crop((38+x,16,38+x+252,224)).resize((213,176),Image.LANCZOS),(i*213,118)) for i,x in enumerate((0,256,514))]
P=[a.crop((230,130,560,342)),a.crop((230,600,560,812)),b.crop((230,100,560,312)),b.crop((280,600,610,812)),end.crop((190,60,520,272)) if end.width>520 else end,pt]
for i,q in enumerate(P): x,y=i%3*(W+6),i//3*(H+36); c.paste(fit(q),(x,y+34)); d.text((x+W/2,y+3),str(i+1),font=f,fill=(255,255,255))
c.save('look/mock2.png'); r=random.Random(8); K=[]
for m in ('opus','opus','opus','opus','fable','fable'): k=''.join(r.choice('bcdfghjklmnpqrstvwxyz') for _ in range(5)); c.save(SP/f'{k}.png'); K.append((k,m)); print(k,m)
json.dump(K,open('ask/mock2.json','w'))
