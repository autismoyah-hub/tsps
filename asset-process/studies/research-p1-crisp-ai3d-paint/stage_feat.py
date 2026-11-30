import sys,numpy as np
from ai3d_crisp_osrs import *
import os,importlib
K=importlib.import_module(os.environ.get('P1_CONFIG','valkyrion_config'))
W=Path(os.environ.get('P1_WORK',HERE/'work'))
for name,P in K.PARTS.items():
    aod=P['ao']
    if len(sys.argv)>1 and name not in sys.argv[1:]:continue
    d=np.load(W/f'{name}-dense.npz');V,F=d['V'],d['F']
    ao=bake('ao',V,F,W/f'{name}-ao.npz',maxd=aod,nray=48)['AO']
    s=P['conv']
    k1=convexity(V,F,s);k2=convexity(V,F,s*2.5)
    np.savez(W/f'{name}-feat.npz',AO=ao,K1=k1,K2=k2)
    log(name,'AO',np.percentile(ao,[5,50,95]).round(2),'K1',np.percentile(k1,[5,50,95]).round(3))
