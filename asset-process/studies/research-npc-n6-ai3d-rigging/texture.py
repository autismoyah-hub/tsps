from pathlib import Path
import bpy,numpy as np
D=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(D.parent/'research-ai3d-hybrid-ab/raw/valkyrion-trellis2.glb'))
o=next(o for o in bpy.context.scene.objects if o.type=='MESH');m=o.data
tex=m.materials[0].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].links[0].from_node.image
pix=np.empty(len(tex.pixels),np.float32);tex.pixels.foreach_get(pix)
pix=pix.reshape(tex.size[1],tex.size[0],4)
uv=np.array([list(q.uv) for q in m.uv_layers.active.data]);loops=np.array([list(p.loop_indices) for p in m.polygons]);v=np.array([list(p.co) for p in m.vertices]);f=np.array([list(p.vertices) for p in m.polygons])
uv=uv[loops].mean(1)%1;rgb=pix[(uv[:,1]*tex.size[1]).astype(int),(uv[:,0]*tex.size[0]).astype(int),:3]
rgb=np.where(rgb<=.0031308,12.92*rgb,1.055*np.maximum(0,rgb)**(1/2.4)-.055)
np.savez_compressed(D/'texture.npz',p=v[f].mean(1),rgb=rgb)

