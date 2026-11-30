"""bl_bevel.py (Blender, headless): narrow bevel strips along sharp edges of one model.

blender -b --factory-startup -P bl_bevel.py -- in.json out.json ANGLE_DEG OFFSET_UNITS
in.json: V (cache coords, units), F, face channels (color, prio), vertex channel skin.
out.json: V (float, rounded later), F (triangles), color, prio, skin, src (original face index or -1 for a new
bevel face), and for new faces the two original faces whose edge was bevelled (via adjacency, computed outside).
Coordinates are used as-is (y down); bevel is orientation-free.
"""
import bpy, bmesh, json, math, sys

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst, ang, off = argv[0], argv[1], float(argv[2]), float(argv[3])
d = json.loads(open(src).read())
bm = bmesh.new()
lay_c = bm.faces.layers.int.new('color')
lay_p = bm.faces.layers.int.new('prio')
lay_s = bm.faces.layers.int.new('src')
lay_k = bm.verts.layers.int.new('skin')
vs = []
for i, v in enumerate(d['V']):
    bv = bm.verts.new(v)
    bv[lay_k] = d['skin'][i]
    vs.append(bv)
bm.verts.ensure_lookup_table()
bad = 0
for i, f in enumerate(d['F']):
    try:
        bf = bm.faces.new([vs[j] for j in f])
    except ValueError:
        bad += 1
        continue
    bf[lay_c] = d['color'][i]; bf[lay_p] = d['prio'][i]; bf[lay_s] = i
bm.normal_update()
bm.verts.index_update()
if 'edges' in d:   # explicit selection (pairs of input vertex indices) chosen outside
    want = {tuple(sorted(e)) for e in d['edges']}
    edges = [e for e in bm.edges if e.is_manifold and tuple(sorted(v.index for v in e.verts)) in want]
else:
    edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) >= math.radians(ang)]
res = bmesh.ops.bevel(bm, geom=edges, offset=off, offset_type='OFFSET', segments=1, profile=0.5,
                      affect='EDGES', clamp_overlap=True, loop_slide=True, harden_normals=False)
new = set(res['faces'])
for f in new:
    f[lay_s] = -1
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
bm.verts.index_update()
out = dict(V=[list(v.co) for v in bm.verts], skin=[v[lay_k] for v in bm.verts], F=[], color=[], prio=[], src=[],
           bevelled_edges=len(edges), bad_input_faces=bad)
for f in bm.faces:
    out['F'].append([v.index for v in f.verts])
    out['color'].append(f[lay_c]); out['prio'].append(f[lay_p]); out['src'].append(f[lay_s])
open(dst, 'w').write(json.dumps(out))
print('BEVEL', len(edges), 'edges', len(out['F']), 'faces', 'bad', bad)
