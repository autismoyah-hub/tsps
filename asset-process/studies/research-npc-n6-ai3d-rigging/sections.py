from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).parent;R=D.parents[1]/'render'/D.name
def section(v,f,z):
    tri=v[f]; edge=[]
    for a,b in [(0,1),(1,2),(2,0)]:
        A=tri[:,a];B=tri[:,b];hit=(A[:,2]>z)!=(B[:,2]>z)
        ids=np.where(hit)[0];p=A[hit]+((z-A[hit,2])/(B[hit,2]-A[hit,2]))[:,None]*(B[hit]-A[hit])
        edge.extend(zip(ids,np.round(p[:,:2],6)))
    edge.sort(key=lambda q:q[0])
    if not edge:return []
    pts,rev=np.unique([p for _,p in edge],axis=0,return_inverse=True)
    ab=rev.reshape(-1,2);g=coo_matrix((np.ones(len(ab)),ab.T),shape=(len(pts),len(pts)))
    _,labels=connected_components(g,directed=False)
    return [pts[ab[labels[ab[:,0]]==i]] for i in np.unique(labels)]
if __name__=='__main__':
    for name in ['valkyrion','ignithrax','charybdon']:
        m=np.load(D/(name+'.npz')); v,f=m['v'],m['f']; levels=np.linspace(v[:,2].min(),v[:,2].max(),18)[1:-1]
        img=Image.new('RGB',(1200,1200),'#182332');draw=ImageDraw.Draw(img)
        for i,z in enumerate(levels):
            x=(i%4)*300+150;y=(i//4)*300+145
            draw.text((x-140,y-137),f'z {z:+.3f}',fill='white')
            for s in section(v,f,z):
                for a,b in s:draw.line([tuple(a*260+[x,y]),tuple(b*260+[x,y])], fill='#e9c98c',width=2)
            for t in [-.4,-.2,0,.2,.4]:
                draw.text((x+t*260-7,y+125),str(t),fill='gray');draw.text((x-145,y+t*260),str(t),fill='gray')
        img.save(D/(name+'-sections.png'))

