"""blender -b -P bl_close.py -- BOSS VOXEL R [OUT]: morphological closing of the watertight voxel base with OpenVDB
(geometry nodes: Mesh to SDF Grid -> SDF Grid Offset +R -> SDF Grid Offset -R -> Grid to Mesh).  Fills tunnels and gaps
narrower than ~2R (the handles a voxel remesh of overlapping TRELLIS plates creates) without thickening parts.
Writes work/BOSS/OUT.npz (default closed.npz), triangulated.  UNTESTED."""
import bpy,sys,numpy as np
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];W=Path(__file__).resolve().parent/'work'/a[0]
vox,R=float(a[1]),float(a[2]);out=a[3] if len(a)>3 else 'closed'
d=np.load(W/'vox_clean.npz')
m=bpy.data.meshes.new('b');m.from_pydata(d['V'].tolist(),[],d['F'].tolist());o=bpy.data.objects.new('b',m)
bpy.context.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
ng=bpy.data.node_groups.new('close','GeometryNodeTree')
ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
gi=ng.nodes.new('NodeGroupInput');go=ng.nodes.new('NodeGroupOutput')
sdf=ng.nodes.new('GeometryNodeMeshToSDFGrid');sdf.inputs['Voxel Size'].default_value=vox;sdf.inputs['Band Width'].default_value=int(R/vox)+4
o1=ng.nodes.new('GeometryNodeSDFGridOffset');o1.inputs['Distance'].default_value=R
o2=ng.nodes.new('GeometryNodeSDFGridOffset');o2.inputs['Distance'].default_value=-R
gm=ng.nodes.new('GeometryNodeGridToMesh');gm.inputs['Threshold'].default_value=0.0;gm.inputs['Adaptivity'].default_value=0.0
L=ng.links.new
L(gi.outputs[0],sdf.inputs['Mesh']);L(sdf.outputs[0],o1.inputs['Grid']);L(o1.outputs[0],o2.inputs['Grid']);L(o2.outputs[0],gm.inputs['Grid']);L(gm.outputs[0],go.inputs[0])
md=o.modifiers.new('c','NODES');md.node_group=ng;bpy.ops.object.modifier_apply(modifier='c')
md=o.modifiers.new('t','TRIANGULATE');bpy.ops.object.modifier_apply(modifier='t')
np.savez(W/f'{out}.npz',V=np.array([v.co[:] for v in m.vertices]),F=np.array([p.vertices[:] for p in m.polygons]))
print('CLOSE',len(m.polygons))
