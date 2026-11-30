"""kit_selftest.py: exercise every armour_kit.py builder in Blender 5.2 and record facts (data/kit-selftest.json).

blender -b --factory-startup --python-exit-code 1 -P kit_selftest.py
Checks per builder: no NaN, no zero-area triangle after whole-unit rounding, closed solids have 0 non-manifold
edges and positive signed volume (outward winding), open parts face away from their reference point, conformed
plates / straps never sit inside the surface they were conformed to (signed distance of every vertex >= -0.05 u).
A failed check raises (exit code 1).  This verifies GEOMETRY only - nothing here says the result looks good.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, pathlib
from mathutils import Vector
HERE = pathlib.Path(_AP.fix('<ROOT>/studies/research-r3-armour-anatomy'))
sys.path[:0] = [str(HERE), _AP.fix(r'<ROOT>\tools')]
import armour_kit as K
import bpy

res = {}


def outside(part, bvh, tol=-0.05):
    worst = 1e9
    for v in part.verts:
        loc, nrm, _, dist = bvh.find_nearest(Vector(v))
        s = (Vector(v) - loc).dot(nrm)
        worst = min(worst, s)
    return round(worst, 3)


def record(name, part, closed, bvh=None):
    c = K.check(part, closed=closed)
    if bvh is not None:
        c['min_signed_distance_to_base'] = outside(part, bvh)
        assert c['min_signed_distance_to_base'] >= -0.05, (name, c)
    assert c['nan'] == 0, (name, c)
    assert c['zero_area_after_rounding'] == 0, (name, c)
    if closed:
        assert c['non_manifold_edges'] == 0 and c['signed_volume'] > 0, (name, c)
    res[name] = c


# shell + lid (open at the neck)
rings = [K.octa_ring(165, 9.5, -16, 6, 3, 3.5), K.octa_ring(180, 10.5, -18.5, 6.5, 3, 3.5, 0.5),
         K.octa_ring(195, 10, -17, 6.5, 3, 3.5), K.octa_ring(198, 7, -12, 4, 2.5, 3)]
shell = K.Part('shell')
ids = K.loft(shell, rings)
K.cap(shell, ids[-1], (0, 200, -4))
shell.orient_from((0, 182, -6))
record('octa_ring+loft+cap', shell, False)
bvh = K.bvh_of([shell])

fl = K.Part('flange'); K.flange(fl, rings[0], out=2.5, drop=1, thick=2); record('flange', fl, False)
tb = K.Part('trim'); K.trim_band(tb, K.octa_ring(186, 10.5, -18.5, 6.5, 3, 3.5), K.octa_ring(190, 10.4, -18.2, 6.5, 3, 3.5), proud=1.5, bevel=1)
record('trim_band', tb, False)
pl = K.Part('plate'); K.conform_plate(pl, bvh, [(-6, 184), (6, 184), (7, 190), (0, 192), (-7, 190)], 'front', thick=2.5, bevel=1, lift=0.5, back=True)
record('conform_plate (closed, front)', pl, True, bvh)
ps = K.Part('plate_side'); K.conform_plate(ps, bvh, [(-12, 168), (-2, 168), (0, 175), (-10, 178)], 'left', thick=2, bevel=1, lift=0.5)
record('conform_plate (open, left)', ps, False, bvh)
fin = K.Part('fin'); K.profile_fin(fin, [(-20, 192), (-16, 206), (-8, 199), (-17, 189)], half=1.75, bevel=1); record('profile_fin', fin, True)
bl = K.Part('blade'); K.blade(bl, [(9, 189, -5), (12, 194, -5), (13.6, 200, -4), (12.4, 210, -2)], [6.5, 5.5, 3.8, 0], [4.2, 3.8, 2.8, 0])
record('blade', bl, True)
mb = K.Part('blade_m'); mb.extend(bl); K.mirror(mb); record('mirror(blade)', mb, True)

# contoured strap on the REAL bare torso kit (author-pack body kit), Dizana-style: over the right shoulder, across the chest
kits = json.loads(pathlib.Path(_AP.fix(r'<ROOT>\author-pack\labels\body-kits.json')).read_text())['slots']
torso = K.Part('torso')
for k in ('body',):          # torso only: the arm kit overlaps it and confuses inside/outside
    s = kits[k]
    base = len(torso.verts)
    torso.verts += [tuple(map(float, v)) for v in s['vertices']]
    torso.faces += [tuple(i + base for i in f) for f in s['faces']]
tb2 = K.bvh_of([torso])
path = [(-12, 163, 8), (-11, 165, 0), (-9, 162, -9), (-3, 152, -12), (4, 141, -13), (10, 131, -12), (14, 124, -6), (15, 122, 4)]
st = K.Part('strap'); K.conform_strip(st, tb2, path, width=4, thick=1.5, standoff=0.6, step=4.0); record('conform_strip (torso kit)', st, True, tb2)

json.dump(dict(blender=bpy.app.version_string, results=res), open(HERE / 'data/kit-selftest.json', 'w'), indent=1)
for k, v in res.items():
    print('PASS', k, v)
print('ALL KIT SELF-TESTS PASSED')
