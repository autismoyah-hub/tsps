"""Report local paths on welded edges, independent of projection overlap."""
from sections import *
import json
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import dijkstra
A=json.loads((D/'audit.json').read_text());probes={}
def probe(tag,lo,hi,p,q):
    mask=((v>=lo)&(v<=hi)).all(1);idx=np.where(mask)[0];inv=np.full(len(v),-1);inv[idx]=np.arange(len(idx))
    e=edges[mask[edges].all(1)];ab=inv[e];dist=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)
    graph=coo_matrix((dist,ab.T),shape=(len(idx),len(idx))).tocsr()
    tree=cKDTree(v[idx]);ds,seed=tree.query([p,q]);a,b=seed
    # Nearby overlapping layers can put one sample on the wrong shell. Search
    # endpoints in a small ball; record the actual endpoints of the shortest path.
    sets=[tree.query_ball_point(k,max(.012,h+.003)) for k,h in zip([p,q],ds)]
    paths,prev=dijkstra(graph,directed=False,indices=sets[0],return_predecessors=True)
    si,ti=np.unravel_index(np.argmin(paths[:,sets[1]]),(len(sets[0]),len(sets[1])))
    j=sets[1][ti];length=paths[si,j];line=[]
    if np.isfinite(length):
        while j>=0:line.append(v[idx[j]].round(5).tolist());j=prev[si,j]
    return dict(box=[lo,hi],targets=[p,q],endpoint_error=ds.tolist(),connected=bool(line),path_length=float(length) if line else None,path=line)
for name in A:
    m=np.load(D/(name+'.npz'));v,f=m['v'],m['f'];c=v[f].mean(1);t=m['thickness'];edges=np.unique(np.sort(f[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
    regions={};tests={}
    if name=='valkyrion':
        regions['lower cape']=(c[:,1]>.15)&(c[:,2]<.08)&(c[:,2]>-.27)&(abs(c[:,0]-.07)<.15)
        tests['glaive to grip']=([-.27,-.10,-.01],[-.10,.10,.065],[-.213,-.044,.06],[-.167,.045,.035])
        tests['glaive to left shin']=([-.18,-.04,-.42],[.01,.14,-.25],[-.125,.027,-.33],[-.042,.095,-.34])
        tests['glaive to left thigh']=([-.22,-.09,-.25],[.045,.13,-.105],[-.18,-.014,-.20],[-.036,.08,-.20])
        tests['lower blade to cape']=([-.2,-.10,-.41],[.04,.22,-.10],[-.126,.034,-.33],[-.11,.177,-.29])
        tests['buckler to forearm']=([.19,-.10,-.03],[.39,.20,.12],[.332,-.035,.022],[.262,.083,.061])
        tests['cape to back']=([-.06,.06,.114],[.19,.22,.235],[.065,.185,.13],[.064,.133,.192])
        tests['cape to chest through shoulder mount']=([-.135,-.035,.145],[.18,.215,.255],[.07,.187,.16],[.06,-.008,.197])
        tests['left boot to right boot']=([-.15,-.06,-.51],[.27,.17,-.285],[-.063,.08,-.42],[.194,.09,-.42])
        tests['cape to left leg below pelvis']=([-.20,-.04,-.39],[.10,.22,-.13],[.03,.19,-.26],[-.034,.093,-.25])
        tests['cape to either leg below pelvis']=([-.19,-.04,-.39],[.29,.22,-.13],[.072,.195,-.26],[.159,.095,-.251])
    if name=='ignithrax':
        regions['upper wing membranes']=(abs(c[:,0])>.165)&(c[:,2]>.10)&(c[:,1]>-.18)&(c[:,1]<.06)
        tests['mandible to upper muzzle at snout']=([-.09,-.51,-.14],[.09,-.405,.013],[0,-.462,-.102],[0,-.47,-.048])
        tests['right wing to back']=([-.01,-.235,-.12],[.22,.01,.10],[.099,-.12,.061],[.029,-.121,-.084])
        tests['right sail to haunch behind shoulder']=([-.01,-.045,-.23],[.27,.13,.15],[.12,.014,.09],[.068,.018,-.158])
        tests['left wing to back']=([-.22,-.235,-.12],[.01,.01,.10],[-.099,-.12,.061],[-.029,-.121,-.084])
        tests['left sail to haunch behind shoulder']=([-.27,-.045,-.23],[.01,.13,.15],[-.12,.014,.09],[-.068,.018,-.158])
    if name=='charybdon':
        tests['left talon to ribs']=([-.285,-.20,-.20],[-.045,.11,.10],[-.185,-.02,-.14],[-.113,-.09,.0])
        tests['left talon to siege forearm below shoulder']=([-.5,-.21,-.27],[-.125,.13,-.055],[-.185,-.02,-.14],[-.354,-.019,-.13])
        tests['right talon to ribs']=([.045,-.20,-.20],[.285,.11,.10],[.185,-.02,-.14],[.113,-.09,.0])
        tests['right talon to siege forearm below shoulder']=([.125,-.21,-.27],[.5,.13,-.055],[.185,-.02,-.14],[.354,-.019,-.13])
        tests['jaw to central ribs']=([-.14,-.33,-.05],[.14,.03,.19],[0,-.253,.093],[0,-.103,.035])
    out={tag:probe(tag,*args) for tag,args in tests.items()}
    A[name]['contact_probes']=out
    for key,mask in regions.items():
        t0=t[mask];bd=m['boundary'];e=v[bd].mean(1) if len(bd) else np.empty((0,3))
        A[name]['thickness']={key:dict(samples=int(mask.sum()),hits=int(np.isfinite(t0).sum()),p10_p50_p90=np.nanpercentile(t0,[10,50,90]).tolist(),boundary_edges=int(((abs(e[:,0])>.165)&(e[:,2]>.10)&(e[:,1]>-.18)&(e[:,1]<.06)).sum()) if name=='ignithrax' else int(((e[:,1]>.15)&(e[:,2]<.08)&(e[:,2]>-.27)&(abs(e[:,0]-.07)<.15)).sum()))}
    if name!='valkyrion':
        ysplit=-.17 if name=='ignithrax' else .07
        A[name]['four_foot_lowest_z']=[float(v[(v[:,0]*s>0)&((v[:,1]-ysplit)*t>0)&(abs(v[:,0])>(.032 if name=='ignithrax' else .10)),2].min()) for s in [-1,1] for t in [-1,1]]
(D/'contacts.json').write_text(json.dumps(A,indent=1))
for n,a in A.items():
    print(n,[(k,q['connected'],[round(d,3) for d in q['endpoint_error']]) for k,q in a['contact_probes'].items()],a.get('thickness'),a.get('four_foot_lowest_z'))

