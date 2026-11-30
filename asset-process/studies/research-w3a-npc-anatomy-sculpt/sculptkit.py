"""sculptkit.py (import inside Blender 5.2.2) - the P4 paradigm as a small reusable kit.   STATUS: UNTESTED.
P4 = one quad control cage (rings bridged along a spine, limbs / horns / jaw EXTRUDED from the cage so it stays one
welded skin) -> Catmull-Clark level 1 with edge creases -> armour as welded extruded face regions with an inset trim
ridge -> triangulate once.  Same functions as paradigms.py (Sub-Study 2), factored out for the pilot.
Coordinates: Blender X = game x, Blender Y = game z (front = -Y), Blender Z = height; 1 Blender unit = 1 game unit."""
import math
import numpy as np
import bpy, bmesh
from mathutils import Vector

TAGS = ['skin', 'horn', 'plate', 'rim', 'membrane', 'claw', 'mouth', 'eye', 'tooth', 'throat', 'belly']


def G(x, h, z): return Vector((x, z, h))


def tag_layer(bm):
    return bm.faces.layers.int.get('tag') or bm.faces.layers.int.new('tag')


def ring_pts(c, w, h, sq, n, frame, phase=0.0):
    u, v = frame; pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + phase
        ca, sa = math.cos(a), math.sin(a)
        e = 2.0 / (1.0 + 2.5 * sq)
        x = math.copysign(abs(ca) ** e, ca) * w; y = math.copysign(abs(sa) ** e, sa) * h
        pts.append(c + u * x + v * y)
    return pts


def frames_along(centres):
    """parallel-transport frames: u starts at +X, v = t x u; transported so the ring never twists."""
    C = [Vector(c) for c in centres]
    T = []
    for i in range(len(C)):
        t = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized(); T.append(t)
    u = Vector((1, 0, 0)) - T[0] * T[0].x; u.normalize()
    out = []
    for i, t in enumerate(T):
        if i:
            q = T[i - 1].rotation_difference(t); u = (q @ u); u = (u - t * u.dot(t)).normalized()
        out.append((u, t.cross(u).normalized()))
    return out


def loft(bm, rings, tag='skin', cap0=False, cap1=False):
    tl = tag_layer(bm)
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            f = bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])); f[tl] = TAGS.index(tag)
    if cap0: f = bm.faces.new(vs[0][::-1]); f[tl] = TAGS.index(tag)
    if cap1: f = bm.faces.new(vs[-1]); f[tl] = TAGS.index(tag)
    return vs


def face_between(vs, a, i):
    n = len(vs[a])
    return next(f for f in set(vs[a][i].link_faces) & set(vs[a][(i + 1) % n].link_faces) & set(vs[a + 1][i].link_faces))


def place_face(f, tgt, sc, roll=None):
    c = f.calc_center_median(); n = f.normal.copy()
    d = (tgt - c); d = d.normalized() if d.length > 1e-6 else n
    q = n.rotation_difference(d)
    for v in f.verts: v.co = tgt + q @ ((v.co - c) * sc)


def extrude_path(bm, f, path, scales, tag=None):
    """extrude a cage face along a path of targets (one step per target), oriented along the travel."""
    tl = tag_layer(bm)
    for p, sc in zip(path, scales):
        res = bmesh.ops.extrude_discrete_faces(bm, faces=[f]); f = res['faces'][0]
        place_face(f, Vector(p), sc)
        if tag:
            f[tl] = TAGS.index(tag)
            for e in f.edges:
                for lf in e.link_faces: lf[tl] = TAGS.index(tag)
    return f


def new_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def apply_all(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); old = ob.data; ob.data = me; bpy.data.meshes.remove(old)


def subdivide(ob, crease_deg=40, crease=0.7, levels=1, where=None):
    """Catmull-Clark; edges folding more than crease_deg get `crease` (only where where(edge_midpoint) is True, if
    given: e.g. crisp head, round limbs)."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    cr = bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(crease_deg):
            m = (e.verts[0].co + e.verts[1].co) / 2
            if where is None or where(m): e[cr] = crease
    bm.to_mesh(ob.data); bm.free()
    m = ob.modifiers.new('sub', 'SUBSURF'); m.levels = levels; m.render_levels = levels; m.quality = 3
    apply_all(ob)


def plate(bm, faces, depth, inset, tag_plate='plate', tag_rim='rim', lift=1.5):
    """welded armour plate: extrude a face region outward (step wall welded to the base), inset a trim band, raise the
    plate centre by `lift` so the rim reads as a ridge."""
    tl = tag_layer(bm)
    faces = [f for f in faces if f.is_valid]
    if not faces: return []
    r = bmesh.ops.extrude_face_region(bm, geom=faces)
    nf = [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]
    nv = list({v for f in nf for v in f.verts})
    nrm = {v: v.normal.copy() for v in nv}
    for v in nv: v.co += nrm[v] * depth
    for f in nf: f[tl] = TAGS.index(tag_plate)
    for e in {e for f in nf for e in f.edges}:
        for lf in e.link_faces:
            if lf not in nf: lf[tl] = TAGS.index(tag_plate)
    bm.normal_update()
    ins = bmesh.ops.inset_region(bm, faces=nf, thickness=inset, depth=0.0)
    for f in ins['faces']: f[tl] = TAGS.index(tag_rim)
    bm.normal_update()
    moved = set()
    for f in nf:
        for v in f.verts:
            if v not in moved: v.co += v.normal * lift; moved.add(v)
    return nf


def export_json(ob, path, extra=None):
    import json
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=0.3)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.normal_update()
    tl = tag_layer(bm)
    for i, v in enumerate(bm.verts): v.index = i
    V = [(v.co.x, v.co.z, v.co.y) for v in bm.verts]
    F, N, T = [], [], []
    for f in bm.faces:
        if f.calc_area() < 1e-3: continue
        F.append([v.index for v in f.verts]); N.append((f.normal.x, f.normal.z, f.normal.y)); T.append(TAGS[f[tl]])
    bm.to_mesh(ob.data); bm.free()
    # canonical order (Blender's internal hash-set order can vary between runs): vertices by rounded position, faces by
    # their sorted new indices rotated to start at the smallest (winding kept) -> byte-identical JSON on a re-run
    Vr = [tuple(round(c, 4) for c in v) for v in V]
    order = sorted(range(len(V)), key=lambda i: Vr[i]); new = {o: k for k, o in enumerate(order)}
    V = [Vr[o] for o in order]
    G2 = []
    for f, nrm, t in zip(F, N, T):
        g = [new[i] for i in f]; k = g.index(min(g)); g = g[k:] + g[:k]
        G2.append((g, tuple(round(c, 5) for c in nrm), t))
    G2.sort(key=lambda x: x[0])
    F, N, T = [g for g, _, _ in G2], [n for _, n, _ in G2], [t for _, _, t in G2]
    d = dict(V=V, F=F, N=N, tag=T, blender=bpy.app.version_string); d.update(extra or {})
    open(path, 'w').write(json.dumps(d))
    return len(F)
