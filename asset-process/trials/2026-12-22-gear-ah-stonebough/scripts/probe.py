from osrskit.gear import Donor
import numpy as np
for i in (27229, 27232):
    for sx in 'm':
        d = Donor(i, sx); print(i, len(d.F)); d.families()
        print(' x of verts l21', d.P[d.verts(label=21)][:,0].mean() if len(d.verts(label=21)) else None, 'l25', d.P[d.verts(label=25)][:,0].mean() if len(d.verts(label=25)) else None)
        c = d.cen
        for lab in (8, 41, 29, 30):
            m = d.near(label=lab)
            if m.any(): print(' label', lab, m.sum(), 'up', c[m,1].min(), c[m,1].max(), 'x', c[m,0].min(), c[m,0].max(), 'back', c[m,2].min(), c[m,2].max())
