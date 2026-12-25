import numpy as np, sys
from osrskit.sculptmesh import Sculpt, _geom, lab
S=Sculpt('raw.glb',720)
S.look('study/raw.png',px=700)
import pickle; pickle.dump((S.V,S.F,S.rgb),open('scratch/raw.pkl','wb'))
c,N,a=_geom(S.V,S.F)
print(S.V.min(0),S.V.max(0))
# width/depth profile of body slices
for y in range(0,730,30):
    i=(abs(c[:,1]-y)<8)&(abs(c[:,0])<150); 
    if i.any(): print(y,'x',c[i,0].min().round(),c[i,0].max().round(),'b',c[i,2].min().round(),c[i,2].max().round(),'L',lab(S.rgb[i]).mean(0).round())
