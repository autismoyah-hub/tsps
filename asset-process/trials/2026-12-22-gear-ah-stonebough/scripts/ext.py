import sys, numpy as np
from osrskit.model import Model
from osrskit.gear import item
for n in ('body-i', 'legs-i', 'head-i', 'body-m'):
    V = np.array(Model.load(f'{sys.argv[1]}/{n}.bin').V); print(n, V.min(0), V.max(0))
for i in (27229, 27232):
    d = item(i); print(i, {k: v for k, v in d.items() if 'resize' in k or k in ('xan2d','yan2d','zan2d','zoom2d','rotation','model')})
