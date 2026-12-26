import json
from pathlib import Path
from osrskit.gear import Gear
from osrskit import stage
from osrskit.overlay import Overlay
from osrskit.gear import *
H=Path('D:/work/_area/holdfast/things/light'); o=Overlay(); rows=[]; ids=[]
for n in ('up','xp','xm','yp','ym'):
    q=H/('try-'+n); q.mkdir(exist_ok=True); (q/'asset.json').write_text(json.dumps(dict(name='Small light',kind='gear',slot='weapon',donor=4704,male=f'../{n}.bin',female=f'../{n}.bin',inventory=f'../{n}.bin',anims=dict(stand=2040,walk=2041),peers={})))
    ids.append(Gear(q).place(o))
print(ids); s=stage.Scene(o.build(),'arena'); W=[]
for i,k in enumerate(ids): it=list(k.values())[0] if isinstance(k,dict) else k; W.append(s.player(str(it if not isinstance(it,(list,tuple)) else it[0]),off=(2*len(W)-4,0),angle=0,stand=2040,walk=2041))
for i,w in enumerate(W):
    for v in ('front','front34','side','play'): s.shoot((i,v),v,[0],1,5,near=4,up=110,only=[w],dist=420,at=((2*i-4)*128,110,0))
r=s.run(); G=[]
for i in range(5): G.append([r[(i,v)][0].crop((800,300,1760,1400)).resize((330,378)) for v in ('front','front34','side','play')])
stage.grid(G,H/'show.png',['up','xp','xm','yp','ym'],['front','front34','side','play'])
