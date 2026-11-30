from pathlib import Path
import bpy,math,json,numpy as np
from collections import Counter
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
D=Path(__file__).parent.resolve();R=D.parents[1]/'render'/D.name
read=lambda name:json.loads((D/name).read_text())
d=read('rig-data.json');joints=read('skeleton.json')['joints'];F=d['faces'];face_sets=list(map(set,F));parts=d['parts']
bpy.ops.wm.read_factory_settings(use_empty=True)
mesh=bpy.data.meshes.new('Valkyrion welded');mesh.from_pydata(d['v'],[],F);mesh.update();obj=bpy.data.objects.new('Valkyrion',mesh);bpy.context.collection.objects.link(obj)
attr=mesh.attributes.new('OSRS HSL','INT','FACE');attr.data.foreach_set('value',d['colors'])
import colorsys
for c in sorted(set(d['colors'])):
    mat=bpy.data.materials.new(str(c));h,s,l=c>>10,(c>>7)&7,c&127
    rgb=colorsys.hls_to_rgb((h+.5)/64,l/127,(s+.5)/8)
    mat.diffuse_color=(*[q**2.2 for q in rgb],1);mesh.materials.append(mat)
indices={int(m.name):i for i,m in enumerate(mesh.materials)}
for p,c in zip(mesh.polygons,d['colors']):p.use_smooth=True;p.material_index=indices[c]
rig=bpy.data.objects.new('Valkyrion armature',bpy.data.armatures.new('25 joints'));bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
C=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)));stations={n:Vector(v) for n,v in d['stations'].items()}
for j in joints:
    n=j['name'];b=rig.data.edit_bones.new(n);b.head=C@stations[n];children=[x['name'] for x in joints if x['parent']==n];b.tail=C@stations[children[0]] if children else b.head+Vector((0,0,11))
    if j['parent']:b.parent=rig.data.edit_bones[j['parent']]
bpy.ops.object.mode_set(mode='OBJECT')
for n in set(d['labels']):obj.vertex_groups.new(name=n).add([i for i,l in enumerate(d['labels']) if l==n],1,'REPLACE')
mod=obj.modifiers.new('Native rigid labels','ARMATURE');mod.object=rig;obj.parent=rig;rig.data.display_type='STICK';rig.show_in_front=True
rig.animation_data_create();bpy.context.preferences.edit.keyframe_new_interpolation_type='CONSTANT'
for role in ['stand','cleave','death']:
    action=bpy.data.actions.new(role.title());action.use_fake_user=True;rig.animation_data.action=action
    for key in read(role+'.anim.json')['keys']:
        pose=key['pose']
        for n,p in stations.items():
            pb=rig.pose.bones[n];x,y,z=[v*math.tau/256 for v in pose.get(n+'.turn',[0]*3)]
            rot=Matrix.Rotation(y,4,'Y')@Matrix.Rotation(x,4,'X')@Matrix.Rotation(-z,4,'Z')
            mat=Matrix.Translation(p+Vector(pose.get(n+'.move',[0]*3)))@rot@Matrix.Translation(-p)
            rest=pb.bone.matrix_local;pb.matrix_basis=rest.inverted()@C@mat@C.inverted()@rest
            for ch in ('location','rotation_quaternion','scale'):pb.keyframe_insert(data_path=ch,frame=key['t']+1,group=n)
s=bpy.context.scene;s.render.fps=50;rig.animation_data.action=bpy.data.actions['Stand'];s.frame_start=1;s.frame_end=24;s.frame_set(1)
cam=bpy.data.cameras.new('Orthographic');ob=bpy.data.objects.new('Comparison camera',cam);s.collection.objects.link(ob);s.camera=ob;cam.type='ORTHO';cam.clip_end=3000
s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=600;s.render.resolution_y=600;s.render.resolution_percentage=100
s.display.shading.color_type='MATERIAL';s.display.shading.light='STUDIO';s.display.shading.show_cavity=True;s.display.shading.cavity_type='WORLD';s.display.shading.background_type='WORLD';s.world=bpy.data.worlds.new('Slate');s.world.color=(.045,.055,.065)
def camera(v):
    lo=v.min(0);hi=v.max(0);center=Vector((hi+lo)/2);direction=Vector((.46,-1,.29)).normalized();ob.location=center+direction*690;ob.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    a=np.array([ob.rotation_euler.to_matrix().inverted()@Vector(p-center) for p in v]);cam.ortho_scale=np.ptp(a[:,:2],axis=0).max()*1.13
camera(np.array(d['v']));bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'valkyrion-ai3d-rigged.blend'))
# Geometric wire overlay, visible in headless Workbench.
wire=obj.copy();wire.data=obj.data.copy();s.collection.objects.link(wire);wire.data.materials.clear();ink=bpy.data.materials.new('Graphite');ink.diffuse_color=(.012,.015,.021,1);wire.data.materials.append(ink)
wm=wire.modifiers.new('Wire overlay','WIREFRAME');wm.thickness=.38;wm.offset=0;wm.use_even_offset=False
for label,role,frame in [('stand','Stand',1),('windup','Cleave',13),('impact','Cleave',25),('death','Death',25)]:
    rig.animation_data.action=bpy.data.actions[role];s.frame_set(frame);ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());v=np.array([list(a.co) for a in ev.data.vertices]);camera(v)
    s.render.filepath=str(R/('blender-'+label+'.png'));bpy.ops.render.render(write_still=True)
data=np.load(D/'posed.npz');res={};arr=np.array(F);edges=np.unique(np.sort(arr[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0);rest=data['rest'][0];length=lambda v:np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1);baseline=length(rest)
for k in data.files:
    res[k]=[]
    for v in data[k]:
        tree=BVHTree.FromPolygons(v.tolist(),F,all_triangles=True);pairs=[(a,b) for a,b in tree.overlap(tree) if a<b and face_sets[a].isdisjoint(face_sets[b])]
        tri=v[arr];ratio=length(v)/baseline
        res[k].append(dict(pairs=len(pairs),by_part=dict(Counter('/'.join(sorted([parts[a],parts[b]])) for a,b in pairs)),max_edge_ratio=float(ratio.max()),over_150pct=int((ratio>1.5).sum()),floor_y=int(v[:,1].max()),zero_area=int((np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)==0).sum())))
(D/'crossings.json').write_text(json.dumps(res,indent=2))

