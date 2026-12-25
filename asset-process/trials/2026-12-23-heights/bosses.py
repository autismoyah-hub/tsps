"""How tall real bosses stand (osrs.py run bosses.py). Every one of kind boss in trials/2026-12-22-ideas/survey.csv, in the first key of its idle, times its scale; the ground is 0. bosses.csv is what it gave on 23 December; "low": more than 1.15 times as long as high."""
import csv, numpy as np, json
from pathlib import Path
from osrskit import lineup as L
from osrskit.asset import game
g=game(); N=g.npcs(); S={int(r['key']):r for r in csv.DictReader(open(Path(__file__).resolve().parents[1]/'2026-12-22-ideas/survey.csv',encoding='utf8')) if r['kind']=='boss' and r['key'].isdigit()}
rows=[]
def measure(i):
    d=N[i]; m=g.body(i); V=L.standing(m,d['animations'][0],d['scale'])
    P=V[np.unique(m.F[m.solid()])]; up=-P[:,1]; return dict(id=i,name=d['name'],size=d['size'],level=d.get('level',0),model=max(d['models']),above=float(up.max()),low=float(up.min()),tall=float(np.ptp(up)),wide=float(np.ptp(P[:,0])),long=float(np.ptp(P[:,2])),scale=d['scale'],m_h=float(S[i]['m_h']) if i in S and S[i]['m_h'] else None,tris=int(m.solid().sum()),idle=d['animations'][0],feet=L.feet(P,d['size']))
for i in S:
    if i in N and N[i]['models']:
        try: rows.append(measure(i))
        except Exception as e: print(i,N[i]['name'],e)
json.dump(rows,open('bosses.json','w'))
for r in sorted(rows,key=lambda r:(r['size'],r['above'])): print(r['size'],r['id'],r['name'][:26],'lv',r['level'],'above',round(r['above']),'low',round(r['low']),'w',round(r['wide']),'l',round(r['long']),'csv',r['m_h'],'feet',r['feet'],'model',r['model'])
