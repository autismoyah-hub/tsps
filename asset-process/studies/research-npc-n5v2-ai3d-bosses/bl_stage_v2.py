"""N5-v2 Blender stage (UNTESTED).  blender -b --factory-startup -P bl_stage_v2.py -- BOSS GLB HEIGHT YAW_DEG
Imports an N7 TRELLIS.2 master, welds its UV-seam splits (1e-5), rotates it about z by YAW_DEG so the head faces -Y
(Blender front = model -z), scales it to the pure-Blender build's height in game units, grounds it at z = 0, centres
the bounding box in x/y, saves the base-colour and ORM textures and writes work/<boss>/high.npz (V, F, UV per corner).
No M1 / voxel / QuadriFlow inputs: N5 settled those (N5-R1, N5-R3)."""
import bpy, bmesh, sys, json, math
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
B = Path(__file__).resolve().parent
a = sys.argv[sys.argv.index('--') + 1:]
boss, glb, H, yaw = a[0], a[1], float(a[2]), float(a[3])
W = B / 'work' / boss; W.mkdir(parents=True, exist_ok=True)
log = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = ob.data
log['raw'] = dict(verts=len(me.vertices), tris=len(me.polygons))
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.to_mesh(me); bm.free()
R = Matrix.Rotation(math.radians(yaw), 3, 'Z')
for v in me.vertices:
    v.co = R @ v.co
co = np.array([v.co for v in me.vertices]); lo, hi = co.min(0), co.max(0)
s = H / (hi[2] - lo[2]); c = (lo + hi) / 2
for v in me.vertices:
    v.co = (v.co - Vector((c[0], c[1], lo[2]))) * s
me.update()
log.update(scale=s, yaw=yaw, welded=dict(verts=len(me.vertices), tris=len(me.polygons)))
for img in bpy.data.images:
    if img.size[0]:
        img.filepath_raw = str(W / f'{img.name}.png'); img.file_format = 'PNG'; img.save()
log['images'] = [i.name for i in bpy.data.images]
V = np.array([v.co[:] for v in me.vertices]); F = np.array([p.vertices[:] for p in me.polygons])
U = np.zeros(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', U)
np.savez(W / 'high.npz', V=V, F=F, UV=U.reshape(-1, 3, 2))
log['extent'] = (V.max(0) - V.min(0)).tolist()
(W / 'stage.json').write_text(json.dumps(log, indent=1, default=float))
print('STAGE', json.dumps(log, default=float))
