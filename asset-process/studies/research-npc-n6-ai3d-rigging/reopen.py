from pathlib import Path
import bpy,numpy as np,json
D=Path(__file__).parent.resolve();obj=bpy.data.objects['Valkyrion'];rig=obj.parent;frames=np.load(D/'posed.npz')
d=json.loads((D/'rig-data.json').read_text())
assert len(rig.data.bones)==25 and all(len(v.groups)==1 and v.groups[0].weight==1 for v in obj.data.vertices)
assert all(p.use_smooth for p in obj.data.polygons)
assert [x.value for x in obj.data.attributes['OSRS HSL'].data]==d['colors']
s=bpy.context.scene;res={}
for role in ('stand','cleave','death'):
    rig.animation_data.action=bpy.data.actions[role.title()]
    res[role]=[]
    for i,expected in enumerate(frames[role]):
        s.frame_set(i*6+1);mesh=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        p=np.array([list(v.co) for v in mesh.vertices])[:,[0,2,1]]*[1,-1,1]
        delta=np.linalg.norm(p-expected,axis=1)
        res[role].append(dict(max_native_units=float(delta.max()),rms_native_units=float(np.sqrt(np.mean(delta**2)))))
(D/'reopen.json').write_text(json.dumps(res,indent=1))

