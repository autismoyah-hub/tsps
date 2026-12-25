import numpy as np
from osrskit.gear import Donor
for s in 'mf':
    d = Donor(6924, s); P = d.P
    for lo,hi in ((-10,3),(3,10),(10,16),(16,22),(40,65),(80,100),(100,116)):
        g = P[(P[:,1]>=lo)&(P[:,1]<hi)]
        if len(g): print(s,(lo,hi),len(g),'x',g[:,0].min(),g[:,0].max(),'back',g[:,2].min(),g[:,2].max(),'up',sorted(set(g[:,1].astype(int))))
