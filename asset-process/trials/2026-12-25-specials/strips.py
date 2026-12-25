import sys
from osrskit import moments as M, gear as G, player as PL
from PIL import Image, ImageDraw
wear={9:7462,10:11836}
for k,d in M.PLAYER.items():
    r=M._people(list(d),wear,'special','arena'); H=154; o=Image.new('RGB',(M.CW*8+150,H*len(d)),(20,20,24)); D=ImageDraw.Draw(o)
    for n,(i,(a,p,f)) in enumerate(r.items()): o.paste(a,(150,n*H)); D.text((4,n*H+60),f"{G.item(i)['name']}\n{d[i]}  {f['T']} cyc",fill=(255,255,255))
    o.save(f't/all-{k}.png'); print(k,o.size)
