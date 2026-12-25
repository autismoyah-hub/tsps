import numpy as np
from osrskit.gear import Donor
d = Donor(26243, 'm'); print([a for a in vars(d)])
for a,v in vars(d).items():
    if hasattr(v,'shape'): print(a, v.shape, v[:3].tolist())
P = np.array([v for v in d.V]) if hasattr(d,'V') else None
for item, sex in ((26243,'m'),(26243,'f')):
    d = Donor(item, sex)
    g = d.verts(label=(21,25,59,60,8), where=lambda P:(P[:,1]>140))
    for i in g:
        x,u,b = d.P[i]
        if x>=0: print(sex, int(x),int(u),int(b), int(d.L[i]), end='; ')
    print()
for item in (6924, 6916):
    d = Donor(item,'m'); 
    ups = sorted(set(int(u) for u in d.P[:,1])); print(item, ups)
