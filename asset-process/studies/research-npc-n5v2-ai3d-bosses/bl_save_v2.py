"""N5-v2 copy of N5 bl_save.py (+ n5v2_region face attribute: 1 = HEAD_REGION).  blender -b -P bl_save_v2.py -- BOSS METHOD : the converted mesh (work/BOSS/res-METHOD.npz) as a Blender scene with one
material per packed HSL colour (custom property packed_hsl), every face smooth -> out/BOSS-METHOD.blend (Stage 4 input)."""
import bpy,sys,colorsys,numpy as np
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];H=Path(__file__).resolve().parent;d=np.load(H/'work'/a[0]/f'res-{a[1]}.npz')
bpy.ops.wm.read_factory_settings(use_empty=True)
m=bpy.data.meshes.new(f'{a[0]}-{a[1]}');m.from_pydata(d['V'].tolist(),[],d['F'].tolist());o=bpy.data.objects.new(f'{a[0].title()}-AI-v2',m)
bpy.context.collection.objects.link(o);slots={}
for p,c in zip(m.polygons,d['col'].tolist()):
    if c not in slots:
        mat=bpy.data.materials.new(f'H{c>>10} S{(c>>7)&7} L{c&127}');mat['packed_hsl']=c
        rgb=colorsys.hls_to_rgb(((c>>10)+.5)/64,(c&127)/127,((c>>7)&7)/7);mat.diffuse_color=(*[t**2.2 for t in rgb],1)
        slots[c]=len(m.materials);m.materials.append(mat)
    p.material_index=slots[c];p.use_smooth=True
roles=m.attributes.new('n5v2_role','INT','FACE');roles.data.foreach_set('value',d['L'].astype(int).tolist())
reg=m.attributes.new('n5v2_region','INT','FACE');reg.data.foreach_set('value',d['R'].astype(int).tolist())
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(H/'out'/f'{a[0]}-{a[1]}.blend'))
