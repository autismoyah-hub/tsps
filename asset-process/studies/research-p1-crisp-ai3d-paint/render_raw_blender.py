import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
# Bonus diagnostic: raw TRELLIS.2 textured GLB in Blender Workbench (reference only, never for acceptance).
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
R=Path(_AP.fix(r'<ROOT>/studies/research-ai3d-hybrid-ab/raw-n7'))
OUT=Path(_AP.fix(r'<ROOT>/render/research-p1-crisp-ai3d-paint/raw-trellis'))
OUT.mkdir(parents=True,exist_ok=True)
for name in ['apose-body','glaive','buckler']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(R/f'valkyrion-{name}-trellis2.glb'))
    sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH'
    sh=sc.display.shading;sh.light='STUDIO';sh.color_type='TEXTURE';sh.show_cavity=False
    sc.render.resolution_x=900;sc.render.resolution_y=900;sc.render.film_transparent=False
    sc.world=bpy.data.worlds.new('w');sh.background_type='VIEWPORT' if hasattr(sh,'background_type') else None
    cam=bpy.data.cameras.new('c');cam.type='ORTHO';co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co
    views=[('front34',-35,10,1.08,(0,0,0)),('rear34',150,10,1.08,(0,0,0)),('profile',90,5,1.08,(0,0,0))]
    if name=='apose-body':views.append(('helm',-25,8,.36,(0,0,.33)))
    for tag,yaw,pitch,scale,tgt in views:
        y,p=math.radians(yaw),math.radians(pitch);d=Vector((math.sin(y)*math.cos(p),-math.cos(y)*math.cos(p),math.sin(p)))
        t=Vector(tgt);co.location=t+d*5;co.rotation_euler=(t-co.location).to_track_quat('-Z','Y').to_euler();cam.ortho_scale=scale
        sc.render.filepath=str(OUT/f'{name}-{tag}.png');bpy.ops.render.render(write_still=True)
