"""Render each raw TRELLIS.2 master from 6 directions (workbench, texture colour) to check orientation and quality."""
import bpy,sys,math,bmesh
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parent
RAW=B.parent/'research-ai3d-hybrid-ab/raw'
OUT=B/'work/preview';OUT.mkdir(parents=True,exist_ok=True)
for k in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(RAW/f'{k}-trellis2.glb'))
    ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
    sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH'
    sh=sc.display.shading;sh.light='STUDIO';sh.color_type='TEXTURE'
    sc.render.resolution_x=sc.render.resolution_y=640;sc.render.film_transparent=False
    sc.world=bpy.data.worlds.new('w');sc.world.color=(.35,.33,.3)
    cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(cam);sc.camera=cam
    cam.data.type='ORTHO';cam.data.ortho_scale=1.15
    for name,d in [('negY',(0,-1,0)),('posY',(0,1,0)),('negX',(-1,0,0)),('posX',(1,0,0)),('top',(0,0,1)),('q34',(-.6,-.8,.25))]:
        v=Vector(d).normalized();cam.location=v*3
        cam.rotation_euler=(-v).to_track_quat('-Z','Z' if name!='top' else 'Y').to_euler()
        sc.render.filepath=str(OUT/f'{k}-{name}.png');bpy.ops.render.render(write_still=True)
