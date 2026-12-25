import numpy as np,sys
from osrskit import gear as G
from osrskit.export import showing
from osrskit.model import Model
S=(813,1205,1210,711,1979)
for sx in 'mf':
  for n,m in [(i,G.worn(i,sx)) for i in (428,4093,26245,6924,21024,4714,24294,20137,27432)]+[('vigil',Model.load(f'E:/unified-scratch/night/fresh6/outfit/legs-{sx}.bin'))]:
    r=showing([(7,m)],S); q=G.wearing(*G.figure({0:26241,4:6916,7:(m,[])},sx),S); print(sx,n,len(m.F),'showing',r[0] if not isinstance(r[0],dict) else r[0], 'stretch',q['stretch'].get('legs'),'own cut',q['pierce'].get(('legs','legs')),'body/legs',q['pierce'].get(('body','legs')))
