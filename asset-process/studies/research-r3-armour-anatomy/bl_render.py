"""bl_render.py: Blender 5.2 dissection renders of worn-space models (work/<key>.npz).  Private renders (work/).

usage: blender -b --factory-startup -P bl_render.py -- JOBS.json
JOBS.json: list of {key|npz, out, view, mode, scale, size, aim:[x,h,z], cut:{axis,value,keep}, explode, wire_on_shade}
  view  front | back | side (wearer's left side seen) | rside | q34 (front three-quarter) | r34 (rear three-quarter) | top
  mode  shade (flat faces, face colour, studio light) | wire (light-grey faces + dark wire) | shadewire | explode
  cut   bisect the model by a plane and keep one half (axis 'x'|'y'|'z' in GAME axes, value, keep '+'|'-')
Game (x, h, z) -> Blender (x, z, h): front (-z) faces Blender -Y.  The reflection flips winding: faces reversed.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
JOBS = json.load(open(argv[0]))
GAIN = 1.35
WORK = _AP.fix('<ROOT>/studies/research-r3-armour-anatomy/work')


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mats_for(cols, wire=False):
    out = {}
    for c in cols:
        key = tuple(round(float(v), 3) for v in c)
        if key not in out:
            m = bpy.data.materials.new(f'c{len(out)}')
            m.diffuse_color = (*[min(1.0, v * GAIN) ** 2.2 for v in key], 1)
            out[key] = m
    return out


def weld_components(V, F, tol=0.5):
    key = np.round(V / tol).astype(np.int64)
    _, vid = np.unique(key, axis=0, return_inverse=True)
    vid = vid.ravel()
    parent = list(range(vid.max() + 1))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b, c in F:
        ra = find(vid[a]); parent[find(vid[b])] = ra; parent[find(vid[c])] = ra
    lab = np.array([find(vid[f[0]]) for f in F])
    _, lab = np.unique(lab, return_inverse=True)
    return lab, vid


def plates(V, F, raw, vid, lim=28.0):
    """faces joined across welded edges folded < lim AND of the same colour family."""
    t = V[F]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    parent = list(range(len(F)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    ed = {}
    for fi, f in enumerate(F):
        for i in range(3):
            a, b = vid[f[i]], vid[f[(i + 1) % 3]]
            ed.setdefault((min(a, b), max(a, b)), []).append(fi)
    fam = (raw >> 7)          # hue+sat family (ignore lightness)
    for lst in ed.values():
        if len(lst) == 2:
            i, j = lst
            if n[i] @ n[j] > math.cos(math.radians(lim)) and fam[i] == fam[j]:
                parent[find(j)] = find(i)
    lab = np.array([find(i) for i in range(len(F))])
    _, lab = np.unique(lab, return_inverse=True)
    return lab


def build(name, V, F, cols, offsets=None):
    """V game (x,h,z); F outward in game frame; cols per-face rgb 0..1."""
    BV = np.c_[V[:, 0], V[:, 2], V[:, 1]]
    verts, faces = [], []
    if offsets is None:
        verts = [tuple(v) for v in BV]
        faces = [tuple(f[::-1]) for f in F]
    else:  # unshared vertices so each face can move with its group
        for fi, f in enumerate(F):
            o = offsets[fi]
            base = len(verts)
            for vi in f[::-1]:
                verts.append(tuple(BV[vi] + o))
            faces.append((base, base + 1, base + 2))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    mm = mats_for(cols)
    keys = list(mm)
    for m in mm.values():
        me.materials.append(m)
    lut = {k: i for i, k in enumerate(keys)}
    for p, c in zip(me.polygons, cols):
        p.material_index = lut[tuple(round(float(v), 3) for v in c)]
        p.use_smooth = False
    return ob


def bisect(ob, axis, value, keep):
    gi = {'x': 0, 'y': 2, 'z': 1}[axis]       # game axis -> blender axis
    no = [0, 0, 0]; no[gi] = 1
    co = [0, 0, 0]; co[gi] = value
    bm = bmesh.new(); bm.from_mesh(ob.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, clear_outer=(keep == '-'), clear_inner=(keep == '+'))
    bm.to_mesh(ob.data); bm.free()


def add_wire(ob, thick, rgb=(0.06, 0.06, 0.07)):
    w = ob.copy(); w.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(w)
    w.data.materials.clear()
    m = bpy.data.materials.new('wire'); m.diffuse_color = (*rgb, 1)
    w.data.materials.append(m)
    for p in w.data.polygons:
        p.material_index = 0
    mod = w.modifiers.new('wf', 'WIREFRAME')
    mod.thickness = thick
    mod.use_even_offset = False
    mod.use_relative_offset = False
    mod.use_replace = True
    return w


VIEWS = {  # yaw degrees around Blender Z of the camera position (0 = in front at -Y), elevation degrees
    'front': (0, 0), 'back': (180, 0), 'side': (90, 0), 'rside': (-90, 0), 'q34': (35, 12), 'r34': (145, 12),
    'top': (0, 89.9), 'q34l': (-35, 12), 'rq': (215, 12), 'low34': (35, -10),
}


def camera(aim, view, scale, size):
    yaw, el = VIEWS[view] if isinstance(view, str) else view
    yaw, el = math.radians(yaw), math.radians(el)
    tgt = Vector((aim[0], aim[2], aim[1]))
    d = Vector((math.sin(yaw) * math.cos(el), -math.cos(yaw) * math.cos(el), math.sin(el)))
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = scale
    cam.clip_start = 0.1; cam.clip_end = 2000
    co = bpy.data.objects.new('cam', cam)
    bpy.context.scene.collection.objects.link(co)
    co.location = tgt + d * 300
    co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc = bpy.context.scene
    sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.resolution_percentage = 100


def setup_render(bg=(0.012, 0.011, 0.010)):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'MATERIAL'
    sh.show_backface_culling = False
    sh.show_object_outline = False
    sh.show_cavity = False
    sh.show_specular_highlight = False
    try:
        sh.studio_light = 'basic.sl'
    except Exception:
        pass
    sc.display.render_aa = '8'
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w
    w.color = bg
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'


for job in JOBS:
    clear()
    setup_render()
    d = np.load(job.get('npz') or f"{WORK}/{job['key']}.npz")
    keep = d['keep'].astype(bool)
    V = d['V'].astype(float); F = d['F'][keep]; rgb = d['rgb'][keep]; raw = d['raw'][keep]; L = d['l'][keep]
    mode = job.get('mode', 'shade')
    cols = rgb.copy()
    if job.get('void_magenta'):
        cols[L <= 14] = (0.55, 0.12, 0.6)
    if mode == 'wire':
        cols = np.tile([0.72, 0.71, 0.68], (len(F), 1))
        cols[L <= 14] = (0.25, 0.22, 0.28)
    offsets = None
    if mode == 'explode':
        lab, vid = weld_components(V, F)
        if lab.max() + 1 < 4 or job.get('explode_by') == 'plates':
            lab = plates(V, F, raw, vid)
        c = V[F].mean(1)
        centre = np.array(job.get('centre', [0, 182, -2]), float)
        amt = job.get('explode', 5.0)
        offsets = np.zeros((len(F), 3))
        area = np.linalg.norm(np.cross(V[F][:, 1] - V[F][:, 0], V[F][:, 2] - V[F][:, 0]), axis=1)
        for g in range(lab.max() + 1):
            s = lab == g
            gc = (c[s] * area[s, None]).sum(0) / max(area[s].sum(), 1e-9)
            dvec = gc - centre
            n = np.linalg.norm(dvec)
            if n < 1e-6:
                continue
            o = dvec / n * amt
            offsets[s] = (o[0], o[2], o[1])
        rng = np.random.default_rng(3)
        pal = np.array([[0.85, 0.45, 0.3], [0.35, 0.65, 0.9], [0.9, 0.8, 0.35], [0.5, 0.85, 0.5], [0.8, 0.45, 0.8],
                        [0.4, 0.8, 0.8], [0.95, 0.6, 0.6], [0.6, 0.6, 0.95]])
        if job.get('explode_colour') == 'group':
            cols = pal[lab % len(pal)] * 0.9
    ob = build('m', V, F, cols, offsets)
    if 'cut' in job:
        c = job['cut']
        bisect(ob, c['axis'], c['value'], c.get('keep', '+'))
    if mode in ('wire', 'shadewire') or job.get('wire'):
        add_wire(ob, job.get('wire_thick', 0.18))
    if 'extra' in job:      # extra reference meshes, e.g. bare head kit, drawn ghost-grey
        for ex in job['extra']:
            e = np.load(ex['npz'])
            EV, EF = e['V'].astype(float), e['F']
            build('extra', EV, EF, np.tile(ex.get('rgb', [0.45, 0.33, 0.28]), (len(EF), 1)))
            if 'cut' in job:
                c = job['cut']
                bisect(bpy.data.objects['extra'], c['axis'], c['value'], c.get('keep', '+'))
    camera(job.get('aim', [0, 184, -2]), job.get('view', 'q34'), job.get('scale', 46), job.get('size', [300, 300]))
    bpy.context.scene.render.filepath = job['out']
    bpy.ops.render.render(write_still=True)
    print('wrote', job['out'])
