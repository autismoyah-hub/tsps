import numpy as np
from PIL import Image,ImageDraw
from ai3d_crisp_osrs import *
d=np.load(HERE/'work/apose-body-dense.npz');V,F=d['V'],d['F'];vis=np.load(HERE/'work/apose-body-bake.npz')['VIS']
ims=[]
for z0 in [0.33,0.15,-0.05,-0.3]:
    im=Image.new('RGB',(700,400),'white');dr=ImageDraw.Draw(im)
    P=V[F];z=P[...,2]
    sel=np.flatnonzero((z.min(1)<z0)&(z.max(1)>z0))
    for i in sel:
        p=P[i];pts=[]
        for a,b in [(0,1),(1,2),(2,0)]:
            if (p[a,2]-z0)*(p[b,2]-z0)<0:
                t=(z0-p[a,2])/(p[b,2]-p[a,2]);q=p[a]+t*(p[b]-p[a]);pts.append((350+q[0]*900,200+q[1]*900))
        if len(pts)==2:dr.line(pts,fill=(0,0,0) if vis[i]>0 else (230,0,0),width=2)
    dr.text((5,5),f'z={z0}',fill='black');ims.append(im)
out=Image.new('RGB',(1400,800));[out.paste(im,((i%2)*700,(i//2)*400)) for i,im in enumerate(ims)];out.save(HERE/'work/section.png')
