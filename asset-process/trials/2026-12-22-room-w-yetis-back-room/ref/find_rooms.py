# houses with fire/bed/table in mountain villages: Burthorpe, Rellekka, Weiss, Keldagrim
from collections import defaultdict
from osrskit.scenery import locations
from osrskit.scenery import game
g=game(); c=g.c; D=g.objs()
def nm(i): return str(D.get(i,{}).get('name','?')).lower()
AREAS={'burthorpe':(2870,3520,2950,3600),'rellekka':(2630,3640,2720,3720),'weiss':(2840,3920,2900,3970),'trollheim':(2800,3540,2870,3600)}
for an,(x0,y0,x1,y1) in AREAS.items():
    H=[]
    for rx in range(x0>>6,(x1>>6)+1):
        for ry in range(y0>>6,(y1>>6)+1):
            try: b=c.files(5,rx<<8|ry)[1]
            except KeyError: continue
            H+=[h for h in locations(rx,ry,b) if x0<=h[1]<=x1 and y0<=h[2]<=y1 and h[3]==0]
    K=('fireplace','bed','table','stove','range','chair','stool','shelves','bunk bed','drawers','chest','barrel','crate','hide')
    cells=defaultdict(list)
    for h in H:
        n=nm(h[0])
        if any(k==n or n.endswith(k) for k in K): cells[h[1]//6,h[2]//6].append(h)
    out=[]
    for k,v in cells.items():
        kinds={nm(h[0]) for h in v}
        if len(kinds)>=3: out.append((len(v),k,sorted(kinds),v[0][1],v[0][2]))
    print('==',an)
    for o in sorted(out,reverse=True)[:8]: print(o[0],o[3],o[4],o[2][:8])
