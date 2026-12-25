import numpy as np, os
from osrskit.model import Model
from osrskit.colour import split
os.chdir('../vigil')
for n in ('body-m.bin', 'body-i.bin'):
    m = Model.load(n); C = m.C if hasattr(m, 'C') else m.colours
    wax = np.array([split(int(c))[0] == 8 for c in C])
    print(n, len(C), 'wax', wax.sum(), m.V.min(0), m.V.max(0), [a for a in vars(m)])
