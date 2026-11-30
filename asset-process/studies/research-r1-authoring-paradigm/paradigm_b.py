"""b2 (after LOOKING at b1: mask floated ~5u in front of the skull, cheeks stood off like doors, mask did not
narrow to the chin): lattice front -0.56, mask 0.4u closer and bent -85 deg, taper reversed, cheeks in and turned.
Paradigm B: high-res modifier-stack sculpt + controlled reduction to an OSRS budget.   UNTESTED.
BL paradigm_b.py -- REV [target_tris]
The same design brief and the same proportions as Paradigm C c3 (skull envelope, T opening, brow, diamond, cheeks,
horn path, neck lip), but every part is made the way a Blender artist would: primitives shaped by MODIFIERS
(Lattice, Subdivision, SimpleDeform bend/taper, Curve, Mirror, Bevel), fused by exact BOOLEAN union and the T cut
by Boolean difference, then the dense result is brought down to the budget by osrs_sculpt.osrs_reduce (planar
dissolve, fold edges >= 28 deg protected as seams, collapse decimate) and weld_snap.
Blender coordinates throughout: X = game x, Y = game z (front of the face is -Y), Z = height. Game units."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, math, json, pathlib
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
HERE = pathlib.Path(_AP.fix(r'<ROOT>/studies/research-r1-authoring-paradigm'))
sys.path.insert(0, str(HERE))
import osrs_sculpt as S
import shootout_common as SC

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
REV = argv[0] if argv else 'b1'
TARGET = int(argv[1]) if len(argv) > 1 else 380
SC.KEY['collar'] = 'steel'
T_HOLE = [(-1.9, 183.8), (1.9, 183.8), (8.2, 186.4), (7.9, 183.3), (1.9, 180.6), (1.7, 169.0), (-1.7, 169.0), (-1.9, 180.6), (-7.9, 183.3), (-8.2, 186.4)]
HORN = [(11.0, 194, -4), (15.0, 197, -3), (18.5, 201.5, -1.5), (20.5, 207, 0.5), (20.5, 213, 2), (19.0, 219, 3.5)]
G = lambda x, y, z: Vector((x, z, y))          # game (x, height, z) -> Blender


def link(ob):
    bpy.context.scene.collection.objects.link(ob); return ob


def obj_from_bm(name, bm, tag):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(SC.tag_material(tag))
    return link(bpy.data.objects.new(name, me))


def box(name, size, loc, tag, xcuts=0, zcuts=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    for k in range(1, xcuts + 1):
        x = -size[0] / 2 + size[0] * k / (xcuts + 1)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0), dist=1e-4)
    for k in range(1, zcuts + 1):
        z = -size[2] / 2 + size[2] * k / (zcuts + 1)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-4)
    ob = obj_from_bm(name, bm, tag); ob.location = loc
    return ob


def mod(ob, kind, **kw):
    m = ob.modifiers.new(kind.lower(), kind)
    for k, v in kw.items(): setattr(m, k, v)
    return m


def build():
    global ORIGIN
    ORIGIN = link(bpy.data.objects.new('origin', None))      # mirror plane = the helm's centre plane x = 0
    # 1 skull: UV sphere -> Lattice (flat face, narrow chin, fuller back) -> Subdivision
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0)
    sk = bpy.context.object; sk.name = 'skull'
    sk.data.materials.append(SC.tag_material('shell'))
    sk.scale = (13.0, 14.6, 21.0); sk.location = G(0, 185.0, -3.2)
    lat = bpy.data.lattices.new('lat'); lo = link(bpy.data.objects.new('lat', lat))
    lat.points_u = lat.points_v = lat.points_w = 3
    lo.scale = (27.0, 30.0, 43.0); lo.location = G(0, 185.0, -3.2)
    for p in lat.points:
        x, y, z = p.co_deform
        if y < -0.25:                       # front layer: flatten, narrow toward the chin
            y = -0.5 if REV == 'b1' else -0.56
            if z < -0.25: x *= 0.62
        if y > 0.25 and z < -0.25: x *= 1.05; y = 0.55      # fuller nape
        if z > 0.25: x *= 0.92
        p.co_deform = (x, y, z)
    mod(sk, 'LATTICE', object=lo)
    mod(sk, 'SUBSURF', levels=1, render_levels=1)
    parts = []
    # 2 face mask: a thick plate bent round the face (SimpleDeform BEND about Z), tapered to the chin, bevelled rim
    ms = box('mask', (21.0, 2.4, 28.0), G(0, 177.0, -21.3 if REV == 'b1' else -20.9), 'frame', xcuts=6, zcuts=3)
    mod(ms, 'SIMPLE_DEFORM', deform_method='TAPER', deform_axis='Z', factor=0.35 if REV == 'b1' else -0.45)
    mod(ms, 'SIMPLE_DEFORM', deform_method='BEND', deform_axis='Z', angle=math.radians(-62 if REV == 'b1' else -85))
    mod(ms, 'BEVEL', width=0.7, segments=1, limit_method='ANGLE', angle_limit=math.radians(40))
    parts.append(ms)
    # 3 brow: a bevelled bar bent into an arc over the eyes
    br = box('brow', (25.0, 3.6, 3.4), G(0, 189.8, -21.2), 'brow', xcuts=8)
    mod(br, 'SIMPLE_DEFORM', deform_method='BEND', deform_axis='Z', angle=math.radians(-105))
    mod(br, 'BEVEL', width=0.9, segments=1, limit_method='ANGLE', angle_limit=math.radians(40))
    parts.append(br)
    # 4 lozenge: a 4-sided cone pointing forward, flattened sideways
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=4.2, radius2=0.0, depth=4.0)
    dm = bpy.context.object; dm.name = 'diamond'; dm.data.materials.append(SC.tag_material('diamond'))
    dm.rotation_euler = (math.radians(90), 0, 0); dm.scale = (0.62, 1.0, 1.0); dm.location = G(0, 194.0, -21.0)
    parts.append(dm)
    # 5 cheek guards: bevelled plates bent to the skull, mirrored in X
    ck = box('cheek', (2.2, 15.0, 21.0), G(12.6, 177.0, -9.5) if REV == 'b1' else G(11.9, 176.0, -10.5), 'cheek', zcuts=2)
    ck.rotation_euler = (math.radians(-14), 0, math.radians(-12 if REV == 'b1' else -22))
    mod(ck, 'SIMPLE_DEFORM', deform_method='BEND', deform_axis='Z', angle=math.radians(-35))
    mod(ck, 'BEVEL', width=0.6, segments=1, limit_method='ANGLE', angle_limit=math.radians(40))
    ck['mirror'] = True
    parts.append(ck)
    # 6 horns: a 6-sided cone laid along +X, deformed along a Bezier through the same horn path (CURVE modifier)
    cu = bpy.data.curves.new('hornpath', 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(HORN) - 1)
    for p, (x, y, z) in zip(sp.points, HORN): p.co = (*G(x, y, z), 1)
    hp = link(bpy.data.objects.new('hornpath', cu))
    L = sum((G(*HORN[i + 1]) - G(*HORN[i])).length for i in range(len(HORN) - 1))
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=3.9, radius2=0.25, depth=L)
    bmesh.ops.rotate(bm, verts=bm.verts[:], cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'))
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=(L / 2, 0, 0))
    for k in range(1, 7):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(L * k / 7, 0, 0), plane_no=(1, 0, 0), dist=1e-4)
    hn = obj_from_bm('horn', bm, 'horn')
    mod(hn, 'CURVE', object=hp, deform_axis='POS_X')
    hn['mirror'] = True
    parts.append(hn)
    # 7 horn collars: torus at the root, mirrored
    bpy.ops.mesh.primitive_torus_add(major_radius=3.6, minor_radius=1.1, major_segments=6, minor_segments=4)
    co = bpy.context.object; co.name = 'collar'; co.data.materials.append(SC.tag_material('collar'))
    a, b = G(*HORN[0]), G(*HORN[2]); ax = (b - a).normalized()
    co.rotation_euler = ax.to_track_quat('Z', 'Y').to_euler(); co.location = G(*HORN[1])
    co['mirror'] = True
    parts.append(co)
    # 8 neck lip: a flattened torus round the bottom
    bpy.ops.mesh.primitive_torus_add(major_radius=12.4, minor_radius=1.7, major_segments=12, minor_segments=4)
    nk = bpy.context.object; nk.name = 'neck'; nk.data.materials.append(SC.tag_material('neck'))
    nk.scale = (1.0, 1.1, 1.0); nk.location = G(0, 165.5, -1.5)
    parts.append(nk)
    baked = parts
    coll = bpy.data.collections.new('ops'); bpy.context.scene.collection.children.link(coll)
    for p in baked:
        b = S.modifier_bake(p, mirror_x=bool(p.get('mirror')))
        bb = np.array([b.matrix_world @ Vector(c) for c in b.bound_box])
        print('PART', p.name, 'x', bb[:, 0].min().round(1), bb[:, 0].max().round(1), 'gz', bb[:, 1].min().round(1), bb[:, 1].max().round(1),
              'h', bb[:, 2].min().round(1), bb[:, 2].max().round(1))
        for c in list(b.users_collection): c.objects.unlink(b)
        coll.objects.link(b); p.hide_render = True; p.hide_viewport = True
    coll.hide_render = True; coll.hide_viewport = True
    # 9 T cutter (difference): the T outline extruded through the mask into the skull = the recessed opening
    bm = bmesh.new()
    front = [bm.verts.new(G(x, y, -27.0)) for x, y in T_HOLE]; back = [bm.verts.new(G(x, y, -18.6)) for x, y in T_HOLE]
    bm.faces.new(front); bm.faces.new(list(reversed(back)))
    n = len(T_HOLE)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new([front[i], back[i], back[j], front[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    cut = obj_from_bm('tcut', bm, 'void'); cut.hide_render = True; cut.hide_viewport = True
    for c in list(cut.users_collection): c.objects.unlink(cut)
    bpy.context.scene.collection.objects.link(cut)
    # stack on the skull: union with every part, then the T difference, then a global chamfer bevel
    mod(sk, 'BOOLEAN', operation='UNION', operand_type='COLLECTION', collection=coll, solver='MANIFOLD', material_mode='TRANSFER')
    mod(sk, 'BOOLEAN', operation='DIFFERENCE', object=cut, solver='MANIFOLD', material_mode='TRANSFER')
    mod(sk, 'BEVEL', width=0.45, segments=1, limit_method='ANGLE', angle_limit=math.radians(45))
    return sk


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sk = build()
    hi = S.modifier_bake(sk)
    SC.triangulate(hi)
    dense = len(hi.data.polygons)
    out = HERE / 'work' / REV; out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / f'{REV}-dense.blend'))
    # open the bottom: drop the cap under the neck (faces facing down below the lip)
    me = hi.data; bm = bmesh.new(); bm.from_mesh(me)
    capf = [f for f in bm.faces if f.calc_center_median().z < 166.5 and f.normal.z < -0.6]
    bmesh.ops.delete(bm, geom=capf, context='FACES'); bm.to_mesh(me); bm.free()
    # reduce: the osrs_reduce delimiter keeps material (tag) borders
    t_red = S.osrs_reduce(hi, TARGET + 40)
    S.weld_snap(hi, dist=0.35)
    cutn = S.cut_hidden(hi, keep_tags=('void', 'eye', 'rim'))
    # parity with C: the opening's side walls are the rim lip, its floor is the void
    for p in hi.data.polygons:
        if hi.material_slots[p.material_index].material.name == 'tag_void' and abs(p.normal.y) < 0.6:
            names = [s.material.name for s in hi.material_slots]
            if 'tag_rim' not in names: hi.data.materials.append(SC.tag_material('rim'))
            p.material_index = [s.material.name for s in hi.material_slots].index('tag_rim')
    # eye glints on the void floor, as in C
    bm = bmesh.new(); bm.from_mesh(hi.data)
    eye_slot = len(hi.material_slots); hi.data.materials.append(SC.tag_material('eye'))
    for sx in (-1, 1):
        vs = [bm.verts.new(G(sx * x, y, -19.1)) for x, y in ((8.0, 185.9), (5.2, 184.7), (7.4, 184.0))]
        f = bm.faces.new(vs if sx < 0 else list(reversed(vs))); f.material_index = eye_slot
        if f.normal.y > 0: f.normal_flip()
    bm.to_mesh(hi.data); bm.free()
    final = len(hi.data.polygons)
    hi.name = 'paradigm_' + REV
    bpy.ops.wm.save_as_mainfile(filepath=str(out / f'{REV}-grey.blend'))
    lab = SC.finish(hi, REV, out)
    info = dict(rev=REV, dense_tris=dense, after_reduce=t_red, cut_hidden=cutn, tris_final=final, labelled=str(lab))
    (out / f'{REV}-build.json').write_text(json.dumps(info, indent=1))
    print('BUILD', json.dumps(info))
