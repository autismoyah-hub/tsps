"""Reconstruct the outer silhouette slice by slice. Partition contact zones before simplification."""
from pathlib import Path
from itertools import product
import numpy as np,cv2,json
from scipy import ndimage as nd
D=Path(__file__).parent
m=np.load(D/'valkyrion.npz');V,F=m['v'],m['f'];T=V[F]
step=.0035
origin=V.min(0)-.02
shape=np.ceil((V.max(0)+.02-origin)/step).astype(int)
vol=np.zeros(shape,np.uint8)
# Horizontal occupancy using exterior contours. This intentionally removes internal nested skins.
for k in range(shape[2]):
    z=origin[2]+step*k
    tr=T[(T[:,:,2].min(1)<z)&(T[:,:,2].max(1)>=z)]
    if not len(tr):continue
    crosses=[[] for _ in tr]
    for a,b in [(0,1),(1,2),(2,0)]:
        hit=(tr[:,a,2]>z)!=(tr[:,b,2]>z);idx=np.flatnonzero(hit)
        A=tr[idx,a];B=tr[idx,b];p=A+(B-A)*((z-A[:,2])/(B[:,2]-A[:,2]))[:,None]
        for i,pt in zip(idx,np.rint((p[:,:2]-origin[:2])/step).astype(np.int32)):crosses[i].append(pt)
    slab=np.zeros(tuple(shape[1::-1]),np.uint8)
    cv2.polylines(slab,[np.array(s) for s in crosses if len(s)==2],False,1)
    slab=cv2.morphologyEx(slab,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    contours,_=cv2.findContours(slab,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:cv2.drawContours(slab,[c],0,1,cv2.FILLED)
    vol[:,:,k]=slab.T
# Physical masks in imported coordinates derived from the horizontal sections.
q=np.column_stack(np.nonzero(vol));x,y,z=(origin+step*q).T
part=np.full(len(x),1) # body
cape=(z<.23)&(y>.139+np.clip((z+.15)*.035,-.003,.014))&(x<.30)&(x>-.19)
shield=(x>.307-.23*z)&(z<.15)
glaive=(x<-.19-.31*z)&(y<.008-.35*z)&(z>-.405)
# blade flares toward torso on both halves of the double-ended pole
glaive|=(x<-.09-.28*(z+.35))&(y<.105-.37*(z+.35))&(z<-.09)&(z>-.408)
part[cape]=2;part[shield]=3;part[glaive]=4
left=(x<-.027)&(z>-.025)&(z<.24)&(part==1)
right=(x>.167)&(z>-.04)&(z<.245)&(part==1)
part[left]=5;part[right]=6
# Detach limbs along the existing skirt, allowing the hips to carry the upper armour.
part[(part==1)&(z<-.115)&(x<.068)]=7
part[(part==1)&(z<-.115)&(x>=.068)]=8
# Where an anatomical island is visibly separated in a horizontal slice,
# give the entire island to the prop instead of trimming it with the seed plane.
part[part>=5]=1
vol[tuple(q.T)]=part
for k in range(shape[2]):
    slab=vol[:,:,k].copy()
    z0=origin[2]+step*k
    labels,count=nd.label(slab>0)
    for idx in range(1,count+1):
        mask=labels==idx
        x0,y0=origin[:2]+step*np.column_stack(np.where(mask)).mean(0)
        z0=origin[2]+step*k
        votes=np.bincount(slab[mask],minlength=5)
        if z0>.047 and x0<-.19 and x0<-.15-.17*z0:slab[mask]=4
        elif z0<-.04 and x0<-.09 and y0<.09 and votes[4]>votes[1]:slab[mask]=4
        elif z0<.13 and y0>.146 and votes[2]>sum(votes)*.45:slab[mask]=2
        elif votes[1]>sum(votes)*.85:slab[mask]=1
        elif votes[3]>sum(votes)*.87:slab[mask]=3
        if -.397<z0<-.068 and x0<.0 and y0<.12:
            xx,yy=np.where(mask);px,py=origin[:2,None]+step*np.stack((xx,yy))
            axis_x=-.206-.32*z0;axis_y=-.027-.36*z0
            blade=(px+py<axis_x+axis_y+.024)&(px<axis_x+.061)
            slab[xx[blade],yy[blade]]=4
        if -.025<z0<.24:
            xx,yy=np.where(mask&(slab==1));px,py=origin[:2,None]+step*np.stack((xx,yy))
            if z0<.14 and x0<-.06:slab[xx,yy]=5
            elif z0<.14 and x0>.205:slab[xx,yy]=6
            else:
                slab[xx[px<-.038],yy[px<-.038]]=5
                slab[xx[px>.172],yy[px>.172]]=6
    if -.363<z0<.21:
        xx,yy=np.indices(slab.shape);sx=-.206-.32*z0;sy=-.027-.36*z0
        rod=(origin[0]+step*xx-sx)**2+(origin[1]+step*yy-sy)**2<.010**2
        slab[rod]=4
    vol[:,:,k]=slab
names=['','body','cape','buckler','glaive','leftarm','rightarm','leftleg','rightleg']
def surface(mask):
    # Surface nets: one shared vertex per sign-changing cell, one quad per sign-changing grid edge.
    field=nd.gaussian_filter(mask.astype('f'),.90)-.50
    base=np.array(field.shape)-1
    corners=np.array(list(product((0,1),repeat=3)))
    views=np.stack([field[tuple(slice(i,i+n) for i,n in zip(c,base))] for c in corners],axis=-1)
    cells=np.column_stack(np.where((views.min(-1)<0)&(views.max(-1)>=0)))
    values=views[tuple(cells.T)];p=np.zeros((len(cells),3));count=np.zeros(len(cells))
    for a in range(8):
        for b in range(a):
            if sum(abs(corners[a]-corners[b]))!=1:continue
            va,vb=values[:,a],values[:,b];hit=(va>=0)!=(vb>=0)
            p[hit]+=corners[a]+(corners[b]-corners[a])*(va[hit]/(va[hit]-vb[hit]))[:,None];count[hit]+=1
    verts=origin+(cells+p/count[:,None])*step
    ix=np.full(base,-1);ix[tuple(cells.T)]=np.arange(len(cells))
    faces=[]
    for axis in range(3):
        first=[slice(None)]*3;second=first.copy();first[axis]=slice(None,-1);second[axis]=slice(1,None)
        u=field[tuple(first)];v=field[tuple(second)];e=np.column_stack(np.where((u>=0)!=(v>=0)))
        b1=np.eye(3,dtype=int)[(axis+1)%3];b2=np.eye(3,dtype=int)[(axis+2)%3]
        quad=np.stack([ix[tuple((e-off).T)] for off in (0*b1,b1,b1+b2,b2)],axis=1)
        flip=u[tuple(e.T)]<0;quad[flip]=quad[flip,::-1];faces.extend(quad)
    return verts,np.asarray(faces)
for i,n in enumerate(names[1:7],1):
    mask=vol==i
    if i>1:
        others=(vol!=i)&(vol!=0)
        mask &= ~nd.binary_dilation(others,iterations=1)
    mask=nd.gaussian_filter(mask.astype('f'),1.25)>.43
    mask=nd.binary_fill_holes(mask)
    labels,k=nd.label(mask);counts=np.bincount(labels.ravel());counts[0]=0;mask=labels==counts.argmax()
    v,f=surface(mask);np.savez_compressed(D/('part-'+n+'.npz'),v=v,f=f)

