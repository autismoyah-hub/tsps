import sys
import numpy as np
from osrskit.asset import game
g=game()
for i in map(int,sys.argv[1:]):
    m=g.model(i);V=np.array(m.V)*[1,-1,1]
    print('##',i,'keys',{k:(len(v) if hasattr(v,'__len__') else v) for k,v in m.d.items()})
    print(' '.join(f"{n}:{int(v[0])},{int(v[1])},{int(v[2])}/{m.L[n]}" for n,v in enumerate(V)))
    print(' '.join(f"{'-'.join(map(str,f))}={c}" for f,c in zip(np.array(m.F).tolist(),m.C.tolist())))
