import numpy as np
from PIL import Image
from ai3d_crisp_osrs import *
import valkyrion_config as K
W=HERE/'work'
VIS=np.array([[.30,.32,.35],[.85,.65,.25],[.75,.75,.80],[1,.6,.1],[.55,.05,.07],[0,0,0],[.35,.15,.10],[.15,.15,.18],[.5,.4,.6]])
tiles=[]
for name in K.PARTS:
    d=np.load(W/f'{name}-dense.npz');V,F=d['V'],d['F'];t=np.load(W/f'{name}-tone.npz');lab=t['L']//8;tone=t['TONE']
    g=np.array([K.MAT[m] for m in K.PARTS[name]['materials']])[lab];col=VIS[g]*(1.45-0.4*tone)[:,None]
    for yaw in ([-35,145] if name=='apose-body' else [-35]):tiles.append(lib.raster(V,F,np.clip(col,0,1),yaw=yaw,pitch=12,size=600,bg=(200,200,200),shade=False))
out=Image.new('RGB',(600*len(tiles),600));[out.paste(t,(i*600,0)) for i,t in enumerate(tiles)];out.save(W/'tone-check.png')
