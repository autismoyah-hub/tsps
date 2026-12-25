"""how high real bosses stand: every npc of three tiles or more with a level of 200 or more, first frame of its idle, definition scale applied; unseen faces left out; feet on the ground"""
import sys; sys.path.insert(0,'kit')
import numpy as np, collections
from osrskit.asset import game
from osrskit.lineup import standing, facts
G=game(); R={}; seen=set()
for i,d in G.npcs().items():
    if d.get('size',1)<3 or (d.get('level') or 0)<200 or not d['models'] : continue
    k=(tuple(d['models']),tuple(d['scale']),d['size'])
    if k in seen: continue
    seen.add(k)
    try: m=G.body(i); V=standing(m,d['animations'][0],d['scale']); f=facts(m,V,d['size'])
    except Exception as e: continue
    R.setdefault(d['size'],[]).append((f['size'][1],i,d['name'],f['size'][0],f['size'][2],f['feet'],d['level']))
for s in sorted(R):
    h=np.array([r[0] for r in R[s]]); print(s,'tiles: n',len(h),'height p10/50/90',[int(x) for x in np.percentile(h,(10,50,90))],'in players of 190',[round(float(x)/190,1) for x in np.percentile(h,(10,50,90))])
for s in (4,5,6):
    print(s,'; '.join(f'{r[2]} {r[1]} {r[0]:.0f}x{max(r[3],r[4]):.0f}' for r in sorted(R[s])))
