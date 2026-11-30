"""Blender: the research-rig3 30-bone weighted humanoid TEMPLATE (run unmodified from research-rig3/template/) with a
BOLD test HALBERD on the `weapon` bone and a big BUCKLER on the `shield` bone in place of its spear and small shield,
so weapon arcs and walk lag read at the played 1x camera. A test object, not an asset.

    blender -b --python-exit-code 1 -P make_template.py -- OUT.blend

Halberd (game units, bind pose, along the weapon bone = forward -y from the right hand): shaft 300 long from 86 behind
the hand to 214 in front, a crescent AXE BLADE on the bone's +z side ("edge" side: rig_motion aims it), a back spike
on -z, a spear point, gold bands, a red grip. Buckler: a 40-radius disc facing out (-x) with a gold rim and a boss.
Every new vertex is in its bone's vertex group only (one bone a vertex), as rig_weights3 --method groups expects.
"""
import sys, math, pathlib, runpy
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
RIG3 = HERE.parent / 'research-rig3'
sys.path.insert(0, str(RIG3))
import bpy, bmesh
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = pathlib.Path(argv[0]).resolve()
# 1. the template exactly as research-rig3 builds it (its own script, its own argv)
saved = sys.argv
sys.argv = ['blender', '--', str(OUT)]
runpy.run_path(str(RIG3 / 'template' / 'humanoid_weighted_template.py'), run_name='__main__')
sys.argv = saved
import rig_blender as RB
U = 128.0
def hsl(h, s, l): return (h << 10) | (s << 7) | l
STEEL, STEEL_L, STEEL_D = hsl(36, 1, 66), hsl(36, 1, 96), hsl(36, 1, 40)
GOLD, GOLD_L, WOOD, RED, RED_D, CLOTH = hsl(8, 5, 56), hsl(9, 4, 78), hsl(7, 4, 26), hsl(0, 7, 40), hsl(0, 6, 26), hsl(42, 5, 40)

ob = bpy.data.objects['boss']; me = ob.data
# 2. remove the template's spear and shield (every vertex whose only group is weapon / shield)
gi = {g.name: g.index for g in ob.vertex_groups}
bm = bmesh.new(); bm.from_mesh(me); dl = bm.verts.layers.deform.verify()
kill = [v for v in bm.verts if set(v[dl].keys()) & {gi['weapon'], gi['shield']}]
n_killed = len(kill)
bmesh.ops.delete(bm, geom=kill, context='VERTS')
slots = {m.name: i for i, m in enumerate(me.materials)}
def mat(c):
    m = RB.material(int(c))
    if m.name not in slots: slots[m.name] = len(me.materials); me.materials.append(m)
    return slots[m.name]
added = [0, 0]
def solid(rings, group, colours, cap=True):
    """rings: list of (n, 3) arrays of the same length n (a closed loop each); faces between consecutive rings with
    colours[i]; both ends capped by a fan. Vertices in game units."""
    g = gi[group]; vs = []
    for r in rings:
        row = []
        for p in r:
            v = bm.verts.new((np.asarray(p, float) / U).tolist()); v[dl][g] = 1.0; row.append(v); added[0] += 1
        vs.append(row)
    n = len(rings[0])
    def face(a, col):
        try: f = bm.faces.new(a); f.material_index = mat(col); added[1] += 1
        except ValueError: pass
    for i in range(len(vs) - 1):
        for j in range(n):
            face((vs[i][j], vs[i][(j + 1) % n], vs[i + 1][(j + 1) % n], vs[i + 1][j]), colours[min(i, len(colours) - 1)])
    if cap:
        for row, rev, col in ((vs[0], True, colours[0]), (vs[-1], False, colours[-1])):
            c = bm.verts.new((np.mean([np.array(v.co) for v in row], 0)).tolist()); c[dl][g] = 1.0; added[0] += 1
            for j in range(n):
                a = (row[j], row[(j + 1) % n], c) if not rev else (row[(j + 1) % n], row[j], c)
                face(a, col)
def ring(centre, axis, u, rx, ry, n):
    axis = np.asarray(axis, float); axis /= np.linalg.norm(axis); u = np.asarray(u, float); u -= axis * (u @ axis); u /= np.linalg.norm(u); w = np.cross(axis, u)
    return [np.asarray(centre, float) + rx * math.cos(2 * math.pi * k / n) * u + ry * math.sin(2 * math.pi * k / n) * w for k in range(n)]
def slab(poly2d, x0, thick, group, col, col_edge=None):
    """a flat plate in the plane x = x0 (thickness along x), outline poly2d = [(y, z above the shaft axis)]"""
    a = [np.array([x0 - thick / 2, y, Z0 + z]) for y, z in poly2d]; b = [np.array([x0 + thick / 2, y, Z0 + z]) for y, z in poly2d]
    solid([a, b], group, [col_edge or col, col])

# 3. HALBERD on the weapon bone. Bone head (hand) at (76, -4, 137), axis -y.
X0, Z0 = 76.0, 137.0; AX = (0, -1, 0)
st = [(86, 4.0, GOLD), (70, 4.2, WOOD), (20, 4.6, RED), (-14, 4.6, RED), (-30, 3.8, WOOD), (-118, 3.6, WOOD), (-122, 5.4, GOLD), (-132, 5.4, GOLD), (-136, 3.6, WOOD), (-146, 4.0, GOLD)]
solid([ring((X0, y, Z0), AX, (1, 0, 0), r, r, 6) for y, r, c in st], 'weapon', [c for y, r, c in st])
# axe blade: crescent on +z, from y -150 to -200, 52 high; bright edge
blade = [(-148, 4), (-150, 20), (-142, 40), (-146, 56), (-162, 60), (-180, 58), (-198, 50), (-206, 34), (-200, 16), (-196, 4)]
slab(blade, X0, 4.0, 'weapon', STEEL_L, STEEL)
# back spike on -z
slab([(-152, -4), (-160, -30), (-168, -44), (-172, -30), (-180, -4)], X0, 4.0, 'weapon', STEEL_D, STEEL)
# langets / socket and the spear point (diamond section) to y -248
solid([ring((X0, y, Z0), AX, (1, 0, 1), r, r * 0.55, 4) for y, r in ((-146, 5.5), (-200, 5.5), (-206, 9), (-248, 0.6))], 'weapon', [STEEL, STEEL, STEEL_L])

# 4. BUCKLER on the shield bone: a disc facing -x at the left forearm. Bone head (-74, 0, 150), axis -x.
C = np.array([-84.0, 0, 150]); A = (-1, 0, 0)
solid([ring(C + np.array([dx, 0, 0]), A, (0, 0, 1), r, r, 16) for dx, r in ((6, 36), (2, 42), (-3, 42), (-6, 37), (-8, 14), (-14, 8), (-16, 1))],
      'shield', [GOLD, GOLD_L, CLOTH, CLOTH, GOLD, GOLD_L])
bm.to_mesh(me); bm.free(); me.update()
V = np.array([v.co for v in me.vertices]) * U
print(f'make_template: removed {n_killed} spear/shield vertices; added {added[0]} vertices, {added[1]} faces (halberd + buckler); '
      f'mesh {len(me.vertices)} vertices, {len(me.polygons)} faces, {len(me.materials)} colours; height {V[:, 2].max():.0f}')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
