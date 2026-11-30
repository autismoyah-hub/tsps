import sys,numpy as np
from PIL import Image
from ai3d_crisp_osrs import *
W=HERE/'work';tiles=[]
for name in ['apose-body','glaive','buckler']:
    d=np.load(W/f'{name}-dense.npz');V,F,C=d['V'],d['F'],d['C'].copy();C[d['CAP']]=[1,0,1]
    for yaw in ([-35,145,90] if name=='apose-body' else [-35,145]):
        tiles.append(lib.raster(V,F,C,yaw=yaw,pitch=12,size=520,bg=(200,200,200)))
out=Image.new('RGB',(520*4,520*2),'white')
for i,t in enumerate(tiles):out.paste(t,((i%4)*520,(i//4)*520))
out.save(W/'dense-check.png')
