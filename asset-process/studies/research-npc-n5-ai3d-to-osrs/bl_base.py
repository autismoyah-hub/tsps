"""blender -b -P bl_base.py -- BOSS TRIS : Blender DECIMATE COLLAPSE of the watertight voxel base (vox_clean.npz) to
TRIS triangles (default 60,000; ~15x the final density, so it only removes voxel over-sampling) -> base.npz.  UNTESTED."""
import bpy,sys,numpy as np
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];W=Path(__file__).resolve().parent/'work'/a[0];T=int(a[1]) if len(a)>1 else 60000
d=np.load(W/'vox_clean.npz')
m=bpy.data.meshes.new('b');m.from_pydata(d['V'].tolist(),[],d['F'].tolist());o=bpy.data.objects.new('b',m)
bpy.context.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
md=o.modifiers.new('d','DECIMATE');md.ratio=T/len(d['F']);md.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier='d')
md=o.modifiers.new('t','TRIANGULATE');bpy.ops.object.modifier_apply(modifier='t')
np.savez(W/'base.npz',V=np.array([v.co[:] for v in m.vertices]),F=np.array([p.vertices[:] for p in m.polygons]))
