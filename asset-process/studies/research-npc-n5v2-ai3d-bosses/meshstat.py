import numpy as np,sys
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def stats(V,F):
    E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1)
    u,cnt=np.unique(E,axis=0,return_counts=True)
    n=len(V);g=coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(n,n))
    nc,lab=connected_components(g,directed=False)
    used=np.unique(F);fl=lab[F[:,0]];sizes=np.bincount(fl)
    sizes=np.sort(sizes[sizes>0])[::-1]
    return dict(verts=len(used),tris=len(F),open_edges=int((cnt==1).sum()),nonmanifold_edges=int((cnt>2).sum()),shells=int(len(sizes)),biggest_shells=sizes[:6].tolist())
if __name__=='__main__':
    for p in sys.argv[1:]:
        d=np.load(p);print(p,stats(d['V'],d['F']))
def genus(V,F):
    E=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0)
    n=len(V);g=coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(n,n))
    nc,lab=connected_components(g,directed=False);used=np.unique(F)
    chi=len(used)-len(E)+len(F);shells=len(np.unique(lab[used]))
    return dict(chi=int(chi),shells=int(shells),genus_total=int((2*shells-chi)//2))
