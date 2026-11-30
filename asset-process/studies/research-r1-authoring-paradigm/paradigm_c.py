"""Paradigm C: layered architectural sub-plate kit + render-guided vertex refinement.   UNTESTED.
BL paradigm_c.py -- REV        (REV = c1, c2, ...; each revision's parameter changes are listed in REVS below and
                                 were decided by looking at the previous revision's overlay/clay/client renders)
Every part is its own low-poly closed (or deliberately open) shell, placed by explicit vertices in game units
(x right, y up, z back; the FRONT of the face is -z): skull (open bottom), stepped brow overhang, gold visor frame
plate with a real T opening over a recessed void, stepped cheek guards, 4-sided swept horns in bevelled collars,
flared neck lip, brow lozenge. Then faces no camera can see are cut (the Sol lesson, Part A)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, math, json, pathlib
import bpy
import numpy as np
HERE = pathlib.Path(_AP.fix(r'<ROOT>/studies/research-r1-authoring-paradigm'))
sys.path.insert(0, str(HERE))
import osrs_sculpt as S
import shootout_common as SC

REV = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'c1'

P = dict(
    # skull rings: (height, half-width, front z, back z)
    rings=[(164, 12.5, -15.0, 12.5), (171, 14.0, -18.5, 13.0), (181, 15.0, -19.5, 13.0), (191, 14.8, -19.5, 12.0),
           (198, 12.5, -16.5, 9.5), (203, 8.0, -11.0, 5.5)],
    apex=(0, 206, -2.5),
    plate_outer=[(-10.5, 193), (10.5, 193), (12, 186), (12, 177), (8, 168), (3.5, 163), (-3.5, 163), (-8, 168), (-12, 177), (-12, 186)],
    t_hole=[(-2.2, 184.5), (2.2, 184.5), (9.5, 187.5), (9.2, 184.0), (2.2, 181.0), (2.0, 168.5), (-2.0, 168.5), (-2.2, 181.0), (-9.2, 184.0), (-9.5, 187.5)],
    plate_z0=-22.5, plate_curve=0.035, plate_t=2.5, void_back=0.7,
    brow_y=189.0, brow_profile=[(-1, 0), (3.5, 0.5), (4.5, 2.0), (4.0, 3.5), (2.5, 4.5), (-1, 4.5)],
    brow_ellipse=(15.0, 17.5, -3.0), brow_theta=(-75, -50, -25, 0, 25, 50, 75),
    diamond=dict(c=(0, 195.5), hw=3.0, hh=4.5, zb=-20.5, proud=4.8),
    cheek=[[(12.8, 188, -17.5), (16.2, 188, -8), (16.5, 188, 1)],
           [(12.8, 177, -18.5), (16.8, 177, -9), (16.5, 180, 0)],
           [(8.5, 166, -18.5), (13.5, 167, -11), (15.8, 172, -2)]], cheek_t=2.5,
    horn=[(13, 194, -4), (18, 196.5, -3), (23, 201, -1), (26, 208, 1.5), (27, 216, 4), (25.5, 224, 6)],
    horn_r=[4.2, 3.6, 2.8, 2.0, 1.1], horn_sides=4, horn_roll=45.0,
    collar=dict(at=1, r=5.4, length=3.0, sides=6, chamfer=0.8),
    neck=dict(y=163.5, ellipse=(13.6, 15.0, -0.5), theta=(70, 110, 150, 180, 210, 250, 290),
              profile=[(-1, 0), (2.5, 0), (2.5, 2.5), (1, 4), (-1, 4)]),
)
# Render-guided revisions: each entry is what was changed after LOOKING at the previous revision (see PARADIGM-STUDY.md)
REVS = {'c1': {}}
# c1 LOOK: 56 x 61 u (Torva 30 x 41): a bucket. Brow band wraps into a hoop; face plate is a flat slab that reads as a
# box from the side; horns long and thin-tipped; 445 tris after the hidden cut (budget 320-400).
REVS['c2'] = dict(
    rings=[(164, 11.0, -14.5, 11.0), (171, 12.3, -18.0, 11.5), (181, 13.0, -19.0, 11.5), (191, 12.8, -18.5, 10.5),
           (198, 10.8, -15.0, 8.0), (203, 6.5, -9.5, 4.5)],
    apex=(0, 205.5, -2.5),
    plate_outer=[(-9.0, 191), (9.0, 191), (10.5, 185), (10.3, 177), (7.0, 168.5), (3.0, 163.5), (-3.0, 163.5), (-7.0, 168.5), (-10.3, 177), (-10.5, 185)],
    t_hole=[(-1.9, 183.8), (1.9, 183.8), (8.2, 186.4), (7.9, 183.3), (1.9, 180.6), (1.7, 169.0), (-1.7, 169.0), (-1.9, 180.6), (-7.9, 183.3), (-8.2, 186.4)],
    plate_z0=-21.0, plate_curve=0.07, plate_t=2.0, void_back=0.6,
    brow_y=188.0, brow_profile=[(-1, 0), (2.6, 0.5), (3.2, 1.8), (2.6, 3.0), (-1, 3.6)],
    brow_ellipse=(13.0, 17.0, -2.5), brow_theta=(-55, -28, 0, 28, 55),
    diamond=dict(c=(0, 194.0), hw=2.4, hh=4.0, zb=-19.0, proud=4.0),
    cheek=[[(10.8, 187, -16.0), (13.8, 187, -7.5), (14.0, 187, 0.5)],
           [(10.6, 177, -17.0), (14.3, 177, -8.5), (14.0, 180, 0.0)],
           [(7.0, 166, -17.0), (11.8, 167, -10.0), (13.6, 172, -2.0)]], cheek_t=2.0,
    horn=[(11.0, 194, -4), (15.0, 197, -3), (18.5, 201.5, -1.5), (20.5, 207, 0.5), (20.5, 213, 2), (19.0, 219, 3.5)],
    horn_r=[3.8, 3.3, 2.6, 1.8, 1.0],
    collar=dict(at=1, r=4.3, length=2.6, sides=6, chamfer=0.7),
    neck=dict(y=163.5, ellipse=(11.8, 13.0, -1.5), theta=(75, 125, 180, 235, 285),
              profile=[(-1, 0), (2.0, 0), (2.0, 2.2), (0.8, 3.4), (-1, 3.4)]),
)
# c2 LOOK: right size (44 x 55 incl. horns; skull 26 wide). But in the client the gold face is gone: with curve
# 0.07 the skull front (z -19 at |x| 5.5) is AHEAD of the plate beyond |x| ~5.4, so the plate was buried and the
# hidden cut removed it (frame faces 30 -> 17). Reads as a horned Viking pot helm with a dark face.
REVS['c3'] = dict(
    rings=[(164, 11.0, -14.5, 11.0), (171, 12.3, -17.5, 11.5), (181, 13.0, -18.0, 11.5), (191, 12.8, -17.5, 10.5),
           (198, 10.8, -14.5, 8.0), (203, 6.5, -9.5, 4.5)],
    plate_z0=-22.5, plate_curve=0.045,
)
for r in sorted(REVS):
    if r <= REV: P.update(REVS[r])


def skull_ring(y, w, zf, zb):
    D = zb - zf
    pts = [(-0.42 * w, zf), (0.42 * w, zf), (0.9 * w, zf + .18 * D), (w, zf + .45 * D), (0.85 * w, zf + .75 * D), (0.4 * w, zb),
           (-0.4 * w, zb), (-0.85 * w, zf + .75 * D), (-w, zf + .45 * D), (-0.9 * w, zf + .18 * D)]
    return [(x, y, z) for x, z in pts]


def ellipse_stations(y, a, b, z0, thetas):
    st = []
    for t in np.radians(thetas):
        p = (a * math.sin(t), y, z0 - b * math.cos(t))
        n = (math.sin(t) / a, 0.0, -math.cos(t) / b)
        st.append((p, n))
    return st


def build(P):
    K = S.Kit()
    # 1 skull: open-bottom ring loft, few big planes
    V, F = S.ring_loft([skull_ring(*r) for r in P['rings']], apex=P['apex'])
    K.add(V, F, 'shell')
    # 2 gold frame plate with the T opening, stepping proud of the skull face
    zf = lambda x, y: P['plate_z0'] + P['plate_curve'] * x * x
    V, F, T = S.plate_with_holes(P['plate_outer'], [P['t_hole']], zf, P['plate_t'], tags=('frame', 'rim', 'frame', 'frame'))
    K.add(V, F, T)
    # 3 recessed void behind the opening, and the two eye glints in front of it
    from mathutils.geometry import tessellate_polygon
    from mathutils import Vector
    hole = np.array(P['t_hole']); c = hole.mean(0); big = c + (hole - c) * 1.18
    vz = lambda x, y: zf(x, y) + P['plate_t'] + P['void_back']
    Vv = np.array([(x, y, vz(x, y)) for x, y in big])
    tris = tessellate_polygon([[Vector((x, y, 0)) for x, y in big]])
    Fv = [tuple(t) if np.cross(Vv[t[1]] - Vv[t[0]], Vv[t[2]] - Vv[t[0]])[2] < 0 else (t[0], t[2], t[1]) for t in tris]
    K.add(Vv, Fv, 'void')
    for sx in (-1, 1):
        e = [(sx * 8.6, 186.6), (sx * 5.6, 185.4), (sx * 7.9, 184.5)]
        Ve = np.array([(x, y, vz(x, y) - 0.5) for x, y in e]); f = (0, 1, 2)
        if np.cross(Ve[1] - Ve[0], Ve[2] - Ve[0])[2] > 0: f = (0, 2, 1)
        K.add(Ve, [f], 'eye')
    # 4 brow overhang: stepped band with chamfered top
    a, b, z0 = P['brow_ellipse']
    V, F = S.band(ellipse_stations(P['brow_y'], a, b, z0, P['brow_theta']), P['brow_profile'])
    K.add(V, F, 'brow')
    # 5 brow lozenge
    d = P['diamond']; cx, cy = d['c']
    Vd = np.array([(cx, cy + d['hh'], d['zb']), (cx + d['hw'], cy, d['zb']), (cx, cy - d['hh'], d['zb']), (cx - d['hw'], cy, d['zb']),
                   (cx, cy, d['zb'] - d['proud']), (cx, cy, d['zb'] + 2)])
    Fd = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
    K.add(Vd, S.orient_out(Vd, Fd, (cx, cy, d['zb'] - 0.5)), 'diamond')
    # 6 cheek guards: a 3x3 patch solidified into a plate, mirrored
    rows = [np.array(r, float) for r in P['cheek']]
    Vc = np.concatenate(rows); Fc = []
    for r in range(2):
        for i in range(2):
            Fc.append((r * 3 + i, r * 3 + i + 1, (r + 1) * 3 + i + 1, (r + 1) * 3 + i))
    Fc = S.orient_out(Vc, Fc, (0, 180, -3))
    Vs, Fs = S.solidify(Vc, Fc, P['cheek_t'])
    K.add(Vs, Fs, 'cheek', mirror=True)
    # 7 horns in bevelled collars, mirrored
    Vh, Fh = S.horn(P['horn'], P['horn_r'], sides=P['horn_sides'], roll_deg=P['horn_roll'])
    K.add(Vh, Fh, 'horn', mirror=True)
    hp = np.array(P['horn'], float); k = P['collar']['at']; ax = hp[k + 1] - hp[k - 1]
    Vk, Fk = S.collar(hp[k], ax, P['collar']['r'], P['collar']['length'], P['collar']['sides'], P['collar']['chamfer'])
    K.add(Vk, Fk, 'collar', mirror=True)
    # 8 flared neck lip round the back
    n = P['neck']; a, b, z0 = n['ellipse']
    V, F = S.band(ellipse_stations(n['y'], a, b, z0, n['theta']), n['profile'])
    K.add(V, F, 'neck')
    return K


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    SC.KEY['collar'] = 'steel'
    K = build(P)
    ob = S.kit_object(K, 'paradigm_' + REV, material_for=SC.tag_material)
    n0 = len(ob.data.polygons)
    S_tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    SC.triangulate(ob)
    t0 = len(ob.data.polygons)
    cut = S.cut_hidden(ob, keep_tags=('void', 'eye', 'rim'))
    t1 = len(ob.data.polygons)
    out = HERE / 'work' / REV
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / f'{REV}-grey.blend'))
    lab = SC.finish(ob, REV, out)
    info = dict(rev=REV, shells=len(K.shells), tris_built=t0, tris_cut_hidden=cut, tris_final=t1, labelled=str(lab))
    (out / f'{REV}-build.json').write_text(json.dumps(info, indent=1))
    print('BUILD', json.dumps(info))
