"""Blender stage of the N5 pipeline (UNTESTED).  blender -b -P bl_stage.py -- BOSS HEIGHT [quadriflow_faces]
Imports the TRELLIS.2 master, welds its UV-seam splits, scales it to the pure-Blender boss height (game units, z up,
grounded at z=0, centred on the bounding box in x/y, front stays -Y = model -z), saves the base-colour and ORM textures,
and writes three meshes to work/<boss>/:
  high.npz   welded master (V, F, UV per corner)
  m1.npz     Blender DECIMATE COLLAPSE to ~3,800 tris (naive, UVs carried by Blender)
  qf.npz     QuadriFlow (on a voxel-remeshed copy) -> shrinkwrap onto the master -> triangulate"""
import bpy,bmesh,sys,json,time
import numpy as np
from pathlib import Path
B=Path(__file__).resolve().parent
RAW=B.parent/'research-ai3d-hybrid-ab/raw'
a=sys.argv[sys.argv.index('--')+1:]
if a[0]=='qf':
    a=a[1:];QF=True
else:QF=False
boss,H=a[0],float(a[1]);qfaces=int(a[2]) if len(a)>2 else 1900
W=B/'work'/boss;W.mkdir(parents=True,exist_ok=True)
log={}
if QF:
    def fresh(name,V,F):
        m=bpy.data.meshes.new(name);m.from_pydata(V.tolist(),[],F.tolist());o=bpy.data.objects.new(name,m)
        bpy.context.collection.objects.link(o)
        for x in bpy.context.selected_objects:x.select_set(False)
        bpy.context.view_layer.objects.active=o;o.select_set(True);return o
    def tri(o):
        md=o.modifiers.new('t','TRIANGULATE');md.quad_method='BEAUTY';bpy.ops.object.modifier_apply(modifier='t')
    def dump(o,path):
        m=o.data;np.savez(path,V=np.array([v.co[:] for v in m.vertices]),F=np.array([p.vertices[:] for p in m.polygons]))
    hd=np.load(W/'high.npz');ob=fresh('high',hd['V'],hd['F'])
    vd=np.load(W/'vox_clean.npz');t=time.time();qf=fresh('qf',vd['V'],vd['F'])
    if len(vd['F'])>120000:
        md=qf.modifiers.new('d','DECIMATE');md.ratio=100000/len(vd['F']);bpy.ops.object.modifier_apply(modifier='d');log['qf_predecimate']=len(qf.data.polygons)
    r=bpy.ops.object.quadriflow_remesh(target_faces=qfaces,use_mesh_symmetry=False,use_preserve_sharp=True,use_preserve_boundary=True,smooth_normals=False,mode='FACES',seed=0)
    log['qf_result']=list(r);log['qf_quads']=len(qf.data.polygons)
    sw=qf.modifiers.new('s','SHRINKWRAP');sw.target=ob;sw.wrap_method='NEAREST_SURFACEPOINT';bpy.ops.object.modifier_apply(modifier='s')
    tri(qf);dump(qf,W/'qf.npz');log['qf_tris']=len(qf.data.polygons);log['seconds']=time.time()-t
    (W/'qf.json').write_text(json.dumps(log,default=float));print('QF',log);raise SystemExit
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(RAW/f'{boss}-trellis2.glb'))
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
bpy.context.view_layer.objects.active=ob;ob.select_set(True)
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
me=ob.data
log['raw']=dict(verts=len(me.vertices),tris=len(me.polygons))
bm=bmesh.new();bm.from_mesh(me)
bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
bm.to_mesh(me);bm.free()
co=np.array([v.co for v in me.vertices]);lo,hi=co.min(0),co.max(0)
s=H/(hi[2]-lo[2]);c=(lo+hi)/2
for v in me.vertices:
    p=(v.co-__import__('mathutils').Vector((c[0],c[1],lo[2])))*s;v.co=p
me.update()
log['scale']=s;log['welded']=dict(verts=len(me.vertices),tris=len(me.polygons))
for img in bpy.data.images:
    if img.size[0]:
        img.filepath_raw=str(W/f'{img.name}.png');img.file_format='PNG';img.save()
def dump(o,path,uv=True):
    m=o.data
    V=np.array([v.co[:] for v in m.vertices]);F=np.array([p.vertices[:] for p in m.polygons])
    d=dict(V=V,F=F)
    if uv and m.uv_layers:
        U=np.zeros(len(m.loops)*2);m.uv_layers.active.data.foreach_get('uv',U);U=U.reshape(-1,3,2)
        d['UV']=U
    np.savez(path,**d)
def tri(o):
    bpy.context.view_layer.objects.active=o
    md=o.modifiers.new('t','TRIANGULATE');md.quad_method='BEAUTY';bpy.ops.object.modifier_apply(modifier='t')
dump(ob,W/'high.npz')
# M1: naive collapse
t=time.time()
m1=ob.copy();m1.data=ob.data.copy();bpy.context.collection.objects.link(m1)
md=m1.modifiers.new('d','DECIMATE');md.decimate_type='COLLAPSE';md.ratio=3800/len(me.polygons);md.use_collapse_triangulate=True
bpy.context.view_layer.objects.active=m1;bpy.ops.object.modifier_apply(modifier='d');tri(m1)
dump(m1,W/'m1.npz');log['m1']=dict(tris=len(m1.data.polygons),seconds=time.time()-t)
# watertight base for M2/M3b/M4 and M3a: voxel remesh of the welded master (fresh mesh, no UV/material baggage)
def fresh(name,V,F):
    m=bpy.data.meshes.new(name);m.from_pydata(V.tolist(),[],F.tolist());o=bpy.data.objects.new(name,m)
    bpy.context.collection.objects.link(o)
    for x in bpy.context.selected_objects:x.select_set(False)
    bpy.context.view_layer.objects.active=o;o.select_set(True);return o
hd=np.load(W/'high.npz')
vox=float(a[3]) if len(a)>3 else H/220
t=time.time()
vo=fresh('vox',hd['V'],hd['F'])
md=vo.modifiers.new('v','REMESH');md.mode='VOXEL';md.voxel_size=vox;bpy.ops.object.modifier_apply(modifier='v')
tri(vo);dump(vo,W/'vox.npz',uv=False);log['vox']=dict(size=vox,tris=len(vo.data.polygons),seconds=time.time()-t)
(W/'stage.json').write_text(json.dumps(log,indent=1,default=float))
print("STAGE",json.dumps(log,default=float))
