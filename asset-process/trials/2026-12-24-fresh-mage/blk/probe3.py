import numpy as np
from osrskit.gear import Donor
from osrskit.colour import split
d = Donor(6916, 'm'); c = d.cen; lab = d.L[d.F[:,0]]
for col in sorted(set(d.C.tolist())):
    m = d.C == col
    h,s,l = split(col)
    print((h,s,l), m.sum(), 'up', int(c[m,1].min()), int(c[m,1].max()), '|x|', int(np.abs(c[m,0]).min()), int(np.abs(c[m,0]).max()), sorted(set(lab[m].tolist())))
