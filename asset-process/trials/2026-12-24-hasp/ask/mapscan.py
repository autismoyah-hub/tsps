import re,json,sys
from collections import defaultdict
from osrskit.asset import game
from osrskit.scenery import locations
from pathlib import Path
g=game(); D=g.objs(); nm=g.names('obj'); F=Path('look/map.json')
if not F.exists():
    by=defaultdict(list)
    for gid in g.c.reference(5)['groups']:
        try: b=g.c.files(5,gid)[1]
        except Exception: continue
        try:
            for l,x,y,z,s,r in locations(gid>>8,gid&255,b): by[l].append((x,y,z,s,r))
        except IndexError: pass
    json.dump({str(k):v for k,v in by.items()},open(F,'w'))
by={int(k):v for k,v in json.load(open(F)).items()}
W=re.compile(sys.argv[1],re.I); most=int(sys.argv[2]); big=int(sys.argv[3])
for l,P in sorted(by.items()):
    d=D.get(l) or g.obj(l); n=(d.get('name') or ''); i=nm.get(l) or ''; sz=d.get('size',[1,1]); ops=[o for o in (d.get('ops') or []) if o]
    if (W.search(n) or W.search(i)) and len(P)<=most and max(sz)>=big: print(l,n,'|',i,sz,ops,[tuple(p[:3]) for p in P[:2]])
