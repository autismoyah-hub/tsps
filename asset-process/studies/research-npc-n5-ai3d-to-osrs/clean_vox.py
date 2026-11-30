"""Keep only the outer skins of the voxel remesh: drop cavity shells (negative signed volume) and crumbs."""
import numpy as np,sys,json
from pathlib import Path
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from meshstat import stats
def shells(F,n):
    E=np.concatenate([F[:,[0,1]],F[:,[1,2]]]);g=coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(n,n))
    return connected_components(g,directed=False)[1][F[:,0]]
def clean(V,F,min_share=0.002):
    lab=shells(F,len(V));keep=np.zeros(len(F),bool);info=[]
    a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]];vol6=np.einsum('ij,ij->i',a,np.cross(b,c))
    for s in np.unique(lab):
        m=lab==s;vol=vol6[m].sum()/6
        ok=vol>0 and m.sum()>=min_share*len(F)
        info.append((int(m.sum()),float(vol),bool(ok)));keep|=m&ok
    F=F[keep];used=np.unique(F);r=-np.ones(len(V),int);r[used]=np.arange(len(used))
    return V[used],r[F],sorted(info,reverse=True)
if __name__=='__main__':
    W=Path(__file__).resolve().parent/'work'/sys.argv[1]
    d=np.load(W/'vox.npz');V,F,info=clean(d['V'],d['F'])
    np.savez(W/'vox_clean.npz',V=V,F=F);st=stats(V,F)
    (W/'vox_clean.json').write_text(json.dumps(dict(stats=st,dropped=[i for i in info if not i[2]][:20],kept=[i for i in info if i[2]]),indent=1))
    print(sys.argv[1],st,'kept',[i[:2] for i in info if i[2]])

def winding(P, V, F):
    """generalised winding number of points P w.r.t. triangle soup (V, F) (van Oosterom & Strackee solid angle)."""
    out = np.zeros(len(P))
    for i, p in enumerate(P):
        a, b, c = V[F[:, 0]] - p, V[F[:, 1]] - p, V[F[:, 2]] - p
        la, lb, lc = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1), np.linalg.norm(c, axis=1)
        num = np.einsum('ij,ij->i', a, np.cross(b, c))
        den = la*lb*lc + np.einsum('ij,ij->i', a, b)*lc + np.einsum('ij,ij->i', b, c)*la + np.einsum('ij,ij->i', c, a)*lb
        out[i] = np.arctan2(num, den).sum() * 2 / (4 * np.pi)
    return out

def clean_enclosed(V, F, min_share=0.0005, samples=5):
    """clean() and then drop positive shells sealed inside another kept shell (winding number > 0.5 at most samples)."""
    V, F, info = clean(V, F, min_share)
    lab = shells(F, len(V)); ids = np.unique(lab)
    sizes = {s: int((lab == s).sum()) for s in ids}
    keep = np.ones(len(F), bool); dropped = []
    rng = np.random.default_rng(0)
    for s in sorted(ids, key=lambda s: sizes[s]):
        m = lab == s; others = keep & ~m
        if not others.any(): continue
        fi = rng.choice(np.nonzero(m)[0], min(samples, m.sum()), replace=False)
        P = V[F[fi]].mean(1)
        w = winding(P, V, F[others])
        if (w > 0.5).mean() > 0.6:
            keep &= ~m; dropped.append(sizes[s])
    F = F[keep]; used = np.unique(F); r = -np.ones(len(V), int); r[used] = np.arange(len(used))
    return V[used], r[F], dict(kept_shells=sorted([sizes[s] for s in ids if keep[lab == s].any()], reverse=True), enclosed_dropped=dropped)
