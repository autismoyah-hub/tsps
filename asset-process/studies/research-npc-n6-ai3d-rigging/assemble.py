from sections import *
from pathlib import Path
import json,hashlib,sys,scipy,cv2,PIL,trimesh
def j(n):return json.loads((D/n).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=j('rig-data.json');f=np.array(s['faces']);p=np.array(s['v']);by={}
for name in sorted(set(s['parts'])):
    a=f[np.array(s['parts'])==name];e,num=np.unique(np.sort(a[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0,return_counts=True)
    by[name]=dict(faces=len(a),boundary_edges=int((num==1).sum()),nonmanifold_edges=int((num!=2).sum()))
src=D.parent/'research-ai3d-hybrid-ab/raw';cam=j('camera.json')
assert set(cam)=={n+'-'+r for n in ['stand','windup','impact','death','pure','sol','rear'] for r in ['550','1x']}
assert all(abs(cam[n]['span']-550)<=2 for n in cam if n.endswith('550'))
result=dict(source_hashes={a.name:sha(a) for a in src.glob('*.glb')},libraries=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,Pillow=PIL.__version__,opencv=cv2.__version__,Blender=j('audit.json')['valkyrion']['blender']),source_meshes=j('contacts.json'),valkyrion=dict(triangles=len(f),vertices=len(p),native_height=int(np.ptp(p[:,2])),bones=len(s['stations']),by_part=by,sha256=sha(D/'valkyrion.bin'),sha256_blend=sha(D/'valkyrion-ai3d-rigged.blend'),technique='Slice exterior reconstruction, anatomical masks and capped voxel remesh, reconstructed shaft core, decimation, integer snapping, source texture classification and cape repaint. Classic single-label groups.',cleancheck=j('clean.json'),surface=j('n4.json'),decoded_poses=j('crossings.json'),float_blender_vs_integer_cache=j('reopen.json')),cameras=cam,render_hashes={p.name:sha(p) for p in R.glob('*.png')},methods=dict(coordinates='Blender Z-up GLB import space. Thickness values are GLB units. The output client model has Y down.',contacts='Within the listed bounding box, shortest path on welded mesh edges between vertices near the two listed landmarks. Absence is local to each tested box.',thickness='Per-face inward unit-normal ray to first opposing surface. Nested skins can shorten the distance. P10, P50, P90 are face-weighted.',crossings='Blender BVH overlap on decoded native integer vertices. Unique face pairs with disjoint vertex indices. Includes intentional prop and armour contact. Coplanar or incident overlap can be missed.',ground='Raw: per-foot minima including toes, compared with lowest point. Native: decoded frame maximum Y equals 0.'))
(D/'metrics.json').write_text(json.dumps(result,indent=1))
print(by)

