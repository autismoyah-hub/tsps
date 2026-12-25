from osrskit.asset import game
g=game(); seen=set()
for i,d in g.npcs().items():
    if d['size']<3 or not d['models'] or max(d['models'])<47000 or d['animations'][0]==-1: continue
    k=(tuple(d['models']))
    if k in seen or d['name'] in seen: continue
    seen|={k,d['name']}
    print(i,d['size'],d['scale'],max(d['models']),'walk' if d['animations'][3]!=-1 else '-',d['name'])
