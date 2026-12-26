import sys
import numpy as np
from osrskit.asset import game
g=game()
for i in map(int,sys.argv[1:]):
    m=g.model(i);V=np.array(m.V)*[1,-1,1]
    print(i,'v',len(V),'f',len(m.F),'box',V.min(0),V.max(0),'cols',dict(zip(*map(list,np.unique(m.C,return_counts=True)))))
    for l in sorted(set(m.L.tolist())):
        q=V[m.L==l];print('   lab',l,len(q),q.min(0),q.max(0))
