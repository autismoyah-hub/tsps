"""Headless capability audit of this machine's Blender 5.2 for OSRS geometry authoring.
BL capability_audit.py      -> data/capabilities.json + printed table. Each probe runs on a fresh scene and is
judged OK only if it produced a mesh with the expected property (not merely 'no exception')."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, time, json, math, pathlib, traceback
import bpy, bmesh
from mathutils import Vector
HERE = pathlib.Path(_AP.fix(r'<ROOT>/studies/research-r1-authoring-paradigm'))
R = []


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ev(ob):
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); me = e.to_mesh()
    n, v = len(me.polygons), [ob.matrix_world @ x.co for x in me.vertices]
    e.to_mesh_clear(); return n, v


def probe(name):
    def deco(fn):
        fresh(); t = time.time()
        try:
            ok, note = fn()
        except Exception as e:
            ok, note = False, f'{type(e).__name__}: {e}'.splitlines()[0][:160]
        R.append(dict(probe=name, ok=bool(ok), note=note, sec=round(time.time() - t, 2)))
        return fn
    return deco


def cube(size=2.0, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=size, location=loc); return bpy.context.object


@probe('bmesh ops (create, bisect, extrude, bevel, triangulate, remove_doubles)')
def _():
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0), dist=1e-4)
    bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    r = bmesh.ops.extrude_face_region(bm, geom=[bm.faces[0]])
    bmesh.ops.bevel(bm, geom=bm.edges[:4], offset=0.1, segments=1, affect='EDGES', profile=0.5)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    n = len(bm.faces); bm.free(); return n >= 12, f'{n} tris'


for kind, kw, test in [
    ('SUBSURF', dict(levels=2), lambda n0, n: n > n0 * 10),
    ('BEVEL', dict(width=0.05, segments=1, limit_method='ANGLE', angle_limit=0.2), lambda n0, n: n > n0),
    ('SOLIDIFY', dict(thickness=0.1), lambda n0, n: n == 2 * n0 or n > n0),
    ('REMESH', dict(mode='VOXEL', voxel_size=0.2), lambda n0, n: n > n0),
    ('DECIMATE', dict(decimate_type='COLLAPSE', ratio=0.2), lambda n0, n: n < n0),
    ('WELD', dict(merge_threshold=0.01), lambda n0, n: n <= n0),
    ('TRIANGULATE', dict(), lambda n0, n: n >= n0),
    ('SMOOTH', dict(factor=0.5, iterations=3), lambda n0, n: n == n0),
    ('CAST', dict(factor=0.8), lambda n0, n: n == n0),
]:
    @probe(f'modifier {kind}')
    def _(kind=kind, kw=kw, test=test):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8); ob = bpy.context.object
        n0 = len(ob.data.polygons); m = ob.modifiers.new('m', kind)
        for k, v in kw.items(): setattr(m, k, v)
        n, _ = ev(ob); return test(n0, n), f'{n0} -> {n} faces'


@probe('modifier BEVEL with CUSTOM profile curve')
def _():
    ob = cube(); m = ob.modifiers.new('b', 'BEVEL'); m.width = 0.2; m.segments = 3; m.profile_type = 'CUSTOM'
    m.custom_profile.preset = 'CORNICE'; n, _ = ev(ob); return n > 6, f'{n} faces (preset CORNICE)'


@probe('modifier DISPLACE with procedural texture')
def _():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=20, y_subdivisions=20); ob = bpy.context.object
    tex = bpy.data.textures.new('t', 'CLOUDS'); m = ob.modifiers.new('d', 'DISPLACE'); m.texture = tex; m.strength = 0.3
    n, v = ev(ob); zs = [p.z for p in v]; return max(zs) - min(zs) > 0.05, f'z range {max(zs)-min(zs):.3f}'


@probe('modifier SHRINKWRAP onto a target')
def _():
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1); tgt = bpy.context.object
    ob = cube(size=3); ob.modifiers.new('s', 'SUBSURF').levels = 2
    m = ob.modifiers.new('w', 'SHRINKWRAP'); m.target = tgt; m.wrap_method = 'NEAREST_SURFACEPOINT'
    n, v = ev(ob); r = max(p.length for p in v); return abs(r - 1) < 0.05, f'max radius {r:.3f}'


@probe('modifier LATTICE')
def _():
    ob = cube(); lat = bpy.data.lattices.new('l'); lo = bpy.data.objects.new('l', lat); bpy.context.scene.collection.objects.link(lo)
    lo.scale = (2.2, 2.2, 2.2); lat.points[0].co_deform = (-1.5, -1.5, -1.5)
    ob.modifiers.new('l', 'LATTICE').object = lo; n, v = ev(ob); m = min(p.x for p in v); return m < -1.05, f'min x {m:.2f}'


@probe('modifier SIMPLE_DEFORM bend / taper / twist')
def _():
    ob = cube(); ob.scale = (4, 0.5, 0.5); bpy.ops.object.transform_apply(scale=True)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for k in range(1, 8): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(-4 + k, 0, 0), plane_no=(1, 0, 0), dist=1e-4)
    bm.to_mesh(ob.data); bm.free()
    for meth in ('BEND', 'TAPER', 'TWIST'):
        m = ob.modifiers.new(meth, 'SIMPLE_DEFORM'); m.deform_method = meth; m.deform_axis = 'Z'; m.angle = 1.0; m.factor = 0.3
    n, v = ev(ob); ys = [p.y for p in v]; return max(ys) - min(ys) > 1.2, f'y spread after bend {max(ys)-min(ys):.2f}'


@probe('modifier CURVE (deform a bar along a poly path)')
def _():
    ob = cube(); ob.scale = (4, .3, .3); bpy.ops.object.transform_apply(scale=True)
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(2)
    for p, c in zip(sp.points, [(0, 0, 0, 1), (2, 0, 1, 1), (3, 0, 3, 1)]): p.co = c
    co = bpy.data.objects.new('c', cu); bpy.context.scene.collection.objects.link(co)
    m = ob.modifiers.new('c', 'CURVE'); m.object = co; n, v = ev(ob); z = max(p.z for p in v); return z > 0.5, f'max z {z:.2f}'


@probe('modifier MIRROR with mirror_object on a ROTATED object (symmetric about world x=0?)')
def _():
    e = bpy.data.objects.new('o', None); bpy.context.scene.collection.objects.link(e)
    ob = cube(size=1, loc=(3, 0, 0)); ob.rotation_euler = (0.3, 0.2, 0.5)
    m = ob.modifiers.new('m', 'MIRROR'); m.use_axis = (True, False, False); m.mirror_object = e
    n, v = ev(ob); xs = [p.x for p in v]; return abs(max(xs) + min(xs)) < 0.01, f'x range {min(xs):.2f}..{max(xs):.2f} (symmetric if equal and opposite)'


for solver in ('EXACT', 'MANIFOLD', 'FLOAT'):
    @probe(f'BOOLEAN union of 3 overlapping solids via collection, solver {solver}')
    def _(solver=solver):
        a = cube(2); bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8, location=(1, 0, 0)); b = bpy.context.object
        bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=4, location=(0, 0, 1)); c = bpy.context.object
        col = bpy.data.collections.new('ops'); bpy.context.scene.collection.children.link(col)
        for o in (b, c):
            bpy.context.scene.collection.objects.unlink(o); col.objects.link(o)
        m = a.modifiers.new('u', 'BOOLEAN'); m.operation = 'UNION'; m.operand_type = 'COLLECTION'; m.collection = col; m.solver = solver
        n, v = ev(a); xs = [p.x for p in v]; zs = [p.z for p in v]
        return max(xs) > 1.7 and max(zs) > 2.9, f'{n} faces, max x {max(xs):.2f} (sphere reaches 1.8), max z {max(zs):.2f} (rod 3.0)'


@probe('Geometry Nodes group built from Python (mesh line -> instance cones -> realize)')
def _():
    ob = cube(); ng = bpy.data.node_groups.new('gn', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; L = ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    line = N.new('GeometryNodeMeshLine'); line.inputs['Count'].default_value = 7
    cone = N.new('GeometryNodeMeshCone'); cone.inputs['Vertices'].default_value = 4
    inst = N.new('GeometryNodeInstanceOnPoints'); real = N.new('GeometryNodeRealizeInstances')
    join = N.new('GeometryNodeJoinGeometry')
    L.new(line.outputs['Mesh'], inst.inputs['Points']); L.new(cone.outputs['Mesh'], inst.inputs['Instance'])
    L.new(inst.outputs['Instances'], real.inputs['Geometry']); L.new(real.outputs['Geometry'], join.inputs['Geometry'])
    L.new(gi.outputs['Geometry'], join.inputs['Geometry']); L.new(join.outputs['Geometry'], go.inputs['Geometry'])
    m = ob.modifiers.new('gn', 'NODES'); m.node_group = ng
    n, v = ev(ob); return n > 6 + 7 * 4, f'{n} faces (cube 6 + 7 cones)'


@probe('bpy.ops.object.quadriflow_remesh (headless)')
def _():
    bpy.ops.mesh.primitive_uv_sphere_add(); ob = bpy.context.object
    bpy.ops.object.quadriflow_remesh(target_faces=200); n = len(ob.data.polygons); return 100 < n < 400, f'{n} faces'


@probe('bpy.ops.object.voxel_remesh (headless)')
def _():
    bpy.ops.mesh.primitive_uv_sphere_add(); ob = bpy.context.object; ob.data.remesh_voxel_size = 0.1
    bpy.ops.object.voxel_remesh(); n = len(ob.data.polygons); return n > 500, f'{n} faces'


@probe('sculpt-mode brush stroke via bpy.ops.sculpt.brush_stroke (headless)')
def _():
    bpy.ops.mesh.primitive_uv_sphere_add(); ob = bpy.context.object
    bpy.ops.object.mode_set(mode='SCULPT')
    v0 = [v.co.copy() for v in ob.data.vertices]
    stroke = [dict(name='', location=(0, 0, 1), mouse=(0, 0), mouse_event=(0, 0), pen_flip=False, is_start=True, pressure=1.0,
                   size=50, time=0.0, x_tilt=0, y_tilt=0)]
    bpy.ops.sculpt.brush_stroke(stroke=stroke)
    bpy.ops.object.mode_set(mode='OBJECT')
    moved = sum((a - b.co).length > 1e-5 for a, b in zip(v0, ob.data.vertices)); return moved > 0, f'{moved} vertices moved'


@probe('edit-mode operators (bpy.ops.mesh.* with a selection) headless')
def _():
    ob = cube(); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.subdivide(number_cuts=1); bpy.ops.mesh.dissolve_limited(angle_limit=0.05)
    bpy.ops.object.mode_set(mode='OBJECT'); n = len(ob.data.polygons); return n >= 6, f'{n} faces after subdivide + limited dissolve'


@probe('Workbench render (matcap) headless')
def _():
    cube(); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.scene.collection.objects.link(cam)
    cam.location = (0, -6, 0); cam.rotation_euler = (1.5708, 0, 0); sc = bpy.context.scene; sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'MATCAP'; sc.render.resolution_x = sc.render.resolution_y = 64
    sc.render.filepath = str(HERE / 'work/cap-wb.png'); bpy.ops.render.render(write_still=True)
    return (HERE / 'work/cap-wb.png').exists(), 'written'


@probe('EEVEE render headless')
def _():
    cube(); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.scene.collection.objects.link(cam)
    cam.location = (0, -6, 0); cam.rotation_euler = (1.5708, 0, 0); sc = bpy.context.scene; sc.camera = cam
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in sc.render.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = sc.render.resolution_y = 64; sc.render.filepath = str(HERE / 'work/cap-ev.png')
    bpy.ops.render.render(write_still=True); return (HERE / 'work/cap-ev.png').exists(), sc.render.engine


@probe('Freestyle line render (Workbench + freestyle) headless')
def _():
    cube(); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.scene.collection.objects.link(cam)
    cam.location = (0, -6, 0); cam.rotation_euler = (1.5708, 0, 0); sc = bpy.context.scene; sc.camera = cam
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.render.use_freestyle = True
    sc.render.resolution_x = sc.render.resolution_y = 64; sc.render.filepath = str(HERE / 'work/cap-fs.png')
    bpy.ops.render.render(write_still=True); return (HERE / 'work/cap-fs.png').exists(), 'Cycles 1 sample + Freestyle'


@probe('python libs inside Blender: numpy / scipy / PIL')
def _():
    out = []
    for lib in ('numpy', 'scipy', 'PIL'):
        try:
            __import__(lib); out.append(lib + ' yes')
        except ImportError:
            out.append(lib + ' NO')
    return 'numpy yes' in out, ', '.join(out)


@probe('mathutils BVHTree ray cast + KDTree')
def _():
    from mathutils.bvhtree import BVHTree; from mathutils.kdtree import KDTree
    b = BVHTree.FromPolygons([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)]); h = b.ray_cast(Vector((0.2, 0.2, 1)), Vector((0, 0, -1)))
    k = KDTree(1); k.insert((0, 0, 0), 0); k.balance(); return h[2] == 0 and k.find((1, 0, 0))[1] == 0, 'hit + nearest ok'


(HERE / 'data/capabilities.json').write_text(json.dumps(R, indent=1))
for r in R:
    print('CAP', 'OK  ' if r['ok'] else 'FAIL', f"{r['sec']:6.2f}s", r['probe'], '|', r['note'])
print('CAP', f"{bpy.app.version_string}")
