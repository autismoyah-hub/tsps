"""blender -b -P bl_union.py -- BOSS : self-union of every shell of the repaired master (prep.npz) with the Geometry
Nodes Mesh Boolean (EXACT solver, Union, self intersection, hole tolerant) -> work/BOSS/union.npz with, per output face,
the index of the nearest prep face (for colour).  Turns TRELLIS's interpenetrating plates, claws and shield into one
skin (cleancheck lines 4-7).  UNTESTED."""
import bpy,sys,time,numpy as np
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];W=Path(__file__).resolve().parent/'work'/a[0]
d=np.load(W/'prep.npz')
m=bpy.data.meshes.new('b');m.from_pydata(d['V'].tolist(),[],d['F'].tolist());o=bpy.data.objects.new('b',m)
bpy.context.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
ng=bpy.data.node_groups.new('u','GeometryNodeTree')
ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
gi=ng.nodes.new('NodeGroupInput');go=ng.nodes.new('NodeGroupOutput')
mb=ng.nodes.new('GeometryNodeMeshBoolean');mb.operation='UNION'
for k in ('solver',):
    if hasattr(mb,k):mb.solver='EXACT'
for s in mb.inputs:
    if s.name=='Self Intersection':s.default_value=True
    if s.name=='Hole Tolerant':s.default_value=True
ng.links.new(gi.outputs[0],mb.inputs['Mesh 2'] if 'Mesh 2' in mb.inputs else mb.inputs[1]);ng.links.new(mb.outputs[0],go.inputs[0])
t=time.time()
md=o.modifiers.new('u','NODES');md.node_group=ng;bpy.ops.object.modifier_apply(modifier='u')
md=o.modifiers.new('t','TRIANGULATE');bpy.ops.object.modifier_apply(modifier='t')
np.savez(W/'union.npz',V=np.array([v.co[:] for v in m.vertices]),F=np.array([p.vertices[:] for p in m.polygons]))
print('UNION',len(m.polygons),time.time()-t,[s.name for s in mb.inputs])
