"""bl_r5.py: Blender 5.2 dissection renders of bind-pose weapons (data/<key>.npz from r5_measure.py). UNTESTED tooling.
usage: blender -b --factory-startup -P bl_r5.py -- JOBS.json
job: {npz, out, mode: shadewire|unlit|planes|regions|shells, view:[yaw_deg, elev_deg], aim:[x,y,z] (game), scale, size:[w,h],
      explode (u, shells only)}
Game (x, y_up, z) -> Blender (x, z, y): game front (-z) faces Blender -Y. Reflection: faces reversed.
yaw 90 = camera on game +x (shield face / weapon inboard flat), -90 = game -x (weapon outboard flat)."""
import sys, json, math
import numpy as np
import bpy
from mathutils import Vector

JOBS = json.load(open(sys.argv[sys.argv.index('--') + 1]))
PAL = np.array([[0.90, 0.45, 0.30], [0.35, 0.65, 0.95], [0.95, 0.82, 0.35], [0.50, 0.85, 0.50], [0.80, 0.45, 0.85],
                [0.40, 0.85, 0.85], [0.95, 0.60, 0.65], [0.62, 0.62, 0.98], [0.75, 0.75, 0.45], [0.45, 0.55, 0.40]])


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def build(V, F, cols, offsets=None, name='m'):
    BV = np.c_[V[:, 0], V[:, 2], V[:, 1]]
    verts, faces = [], []
    if offsets is None:
        verts = [tuple(v) for v in BV]; faces = [tuple(int(i) for i in f[::-1]) for f in F]
    else:
        for fi, f in enumerate(F):
            base = len(verts)
            for vi in f[::-1]: verts.append(tuple(BV[vi] + offsets[fi]))
            faces.append((base, base + 1, base + 2))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    lut = {}
    for c in cols:
        k = tuple(round(float(v), 3) for v in c)
        if k not in lut:
            m = bpy.data.materials.new(f'c{len(lut)}'); m.diffuse_color = (*[min(1.0, v) ** 2.2 for v in k], 1)
            lut[k] = len(lut); me.materials.append(m)
    for p, c in zip(me.polygons, cols):
        p.material_index = lut[tuple(round(float(v), 3) for v in c)]; p.use_smooth = False
    return ob


def wire(ob, thick, rgb=(0.05, 0.05, 0.06)):
    w = ob.copy(); w.data = ob.data.copy(); bpy.context.scene.collection.objects.link(w)
    w.data.materials.clear()
    m = bpy.data.materials.new('wire'); m.diffuse_color = (*rgb, 1); w.data.materials.append(m)
    for p in w.data.polygons: p.material_index = 0
    mod = w.modifiers.new('wf', 'WIREFRAME'); mod.thickness = thick; mod.use_even_offset = False
    mod.use_relative_offset = False; mod.use_replace = True


def setup(light):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = light; sh.color_type = 'MATERIAL'; sh.show_backface_culling = False
    sh.show_object_outline = False; sh.show_cavity = False; sh.show_specular_highlight = False
    if light == 'STUDIO':
        try: sh.studio_light = 'basic.sl'
        except Exception: pass
    sc.display.render_aa = '8'; sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0.016, 0.017, 0.019)
    sc.render.image_settings.file_format = 'PNG'


def camera(aim, view, scale, size):
    yaw, el = math.radians(view[0]), math.radians(view[1])
    tgt = Vector((aim[0], aim[2], aim[1]))
    d = Vector((math.sin(yaw) * math.cos(el), -math.cos(yaw) * math.cos(el), math.sin(el)))
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = scale; cam.clip_start = 0.1; cam.clip_end = 3000
    co = bpy.data.objects.new('cam', cam); bpy.context.scene.collection.objects.link(co)
    co.location = tgt + d * 600
    co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc = bpy.context.scene; sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.resolution_percentage = 100


for job in JOBS:
    clear()
    mode = job.get('mode', 'shadewire')
    setup('FLAT' if mode == 'unlit' else 'STUDIO')
    d = np.load(job['npz'])
    keep = d['keep'].astype(bool)
    V = d['V'].astype(float); F = d['F'][keep]
    cols = d['rgb'][keep].copy()
    if mode in ('planes', 'regions', 'shells'):
        lab = d[{'planes': 'plane', 'regions': 'region', 'shells': 'shell'}[mode]]
        cnt = np.bincount(lab)
        cols = PAL[lab % len(PAL)] * 0.92
        if mode == 'planes':
            cols[cnt[lab] < 2] = (0.30, 0.30, 0.32)      # lone triangles (not part of a flat panel)
    offsets = None
    if job.get('explode'):
        lab = d['shell']
        c = V[F].mean(1); cen = V[F].reshape(-1, 3).mean(0)
        offsets = np.zeros((len(F), 3))
        for g in range(lab.max() + 1):
            s = lab == g
            v = c[s].mean(0) - cen; n = np.linalg.norm(v)
            if n > 1e-6:
                o = v / n * job['explode']; offsets[s] = (o[0], o[2], o[1])
    ob = build(V, F, cols, offsets)
    if mode in ('shadewire', 'planes', 'regions', 'shells') and job.get('wire', True):
        wire(ob, job.get('wire_thick', 0.25))
    camera(job['aim'], job['view'], job['scale'], job['size'])
    bpy.context.scene.render.filepath = job['out']
    bpy.ops.render.render(write_still=True)
print('DONE', len(JOBS))
