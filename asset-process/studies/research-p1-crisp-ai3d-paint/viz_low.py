import sys,numpy as np
from PIL import Image
from ai3d_crisp_osrs import *
W=HERE/'work';name=sys.argv[1];tag=sys.argv[2] if len(sys.argv)>2 else 'testlow'
VIS=np.array([[.30,.32,.35],[.85,.65,.25],[.75,.75,.80],[1,.6,.1],[.55,.05,.07],[0,0,0],[.35,.15,.10],[.15,.15,.18],[.5,.4,.6]])
d=np.load(W/f'{name}-{tag}.npz');V,F,L=d['V'],d['F'],d['L'];import valkyrion_config as K
g=np.array([K.MAT[m] for m in K.PARTS[name]['materials']])[L//8]
tiles=[lib.raster(V,F,VIS[g],yaw=y,pitch=12,size=700,bg=(200,200,200),wire=w) for y in (-35,145) for w in (None,(0,0,0))]
if name=='apose-body':
    sel=V[F].mean(1)[:,2]>0.2;tiles+=[lib.raster(V,F[sel],VIS[g[sel]],yaw=-25,pitch=8,size=700,bg=(200,200,200),wire=w) for w in (None,(0,0,0))]
out=Image.new('RGB',(700*len(tiles)//2 if len(tiles)>4 else 1400,1400),'white')
for i,t in enumerate(tiles):out.paste(t,((i//2)*700,(i%2)*700))
out.save(W/f'{name}-{tag}.png')
