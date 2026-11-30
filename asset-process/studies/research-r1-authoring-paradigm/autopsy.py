"""R1 Part A: wireframe & sub-part autopsy, run in headless Blender 5.2.
BL autopsy.py -- [keys...]      (BL = blender -b --factory-startup --python-exit-code 1 --python)
Reads data/<key>.json (extract.py), writes data/metrics-<key>.json and work/autopsy/<key>-{wire,matcap,alloc}.png"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, pathlib
import bpy
HERE = pathlib.Path(_AP.fix(r'<ROOT>/studies/research-r1-authoring-paradigm'))
sys.path.insert(0, str(HERE))
import osrs_sculpt as S

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = HERE / 'work/autopsy'; OUT.mkdir(parents=True, exist_ok=True)
KEYS = argv or ['torva', 'oathplate', 'justiciar', 'warhelm', 'dizana', 'quiver4', 'tbow', 'caldera',
                'vorkath', 'sol', 'kragox', 'vaelgor', 'kaelith', 'pillar', 'obelisk']
VIEW = {'tbow': (60, 15), 'caldera': (60, 15), 'dizana': (150, 15), 'quiver4': (150, 15)}   # bows side-on, quivers from behind
# head close-ups (game x, y_up, z), half-size: found from the front-centre / top-centre vertices
HEAD = {'vorkath': ((0, 190, -500), 110), 'kragox': ((0, 170, -210), 120), 'vaelgor': ((0, 320, -440), 110),
        'sol': ((0, 282, -10), 62), 'kaelith': ((10, 318, 20), 72)}
for k in KEYS:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = json.loads((HERE / f'data/{k}.json').read_text())
    # skip fully transparent / hidden faces? keep all: construction is what is measured
    ob = S.game_mesh(k, d['V'], d['F'], d['flat'])
    m, pf = S.topology(d['V'], d['F'], d['flat'])
    m.update(key=k, label=d['label'], verdict=d['verdict'])
    az, el = VIEW.get(k, (35, 18))
    S.render_views(str(OUT / k), ob, pf, az, el, res=440, game_V=d['V'])
    if k in ('torva', 'oathplate', 'justiciar', 'warhelm'):
        S.render_views(str(OUT / (k + '-front')), ob, pf, 0, 5, res=440, game_V=d['V'])
    if k in HEAD:
        (x, y, z), h = HEAD[k]
        import numpy as np
        Vg = np.array(d['V'], float); Fg = np.array(d['F']); cen = Vg[Fg].mean(1)
        inb = (np.abs(cen - np.array([x, y, z])) <= h).all(1)
        cr = np.cross(Vg[Fg[:, 1]] - Vg[Fg[:, 0]], Vg[Fg[:, 2]] - Vg[Fg[:, 0]]); ar = np.linalg.norm(cr, axis=1) / 2
        m['head_tri_share'] = round(float(inb.mean()), 3); m['head_area_share'] = round(float(ar[inb].sum() / ar.sum()), 3)
        m['head_budget_ratio'] = round(m['head_tri_share'] / max(m['head_area_share'], 1e-9), 2)
        S.render_views(str(OUT / (k + '-head')), ob, pf, 35, 12, res=440, game_V=d['V'], focus=((x, z, y), h))
    (HERE / f'data/metrics-{k}.json').write_text(json.dumps(m, indent=1))
    print(k, json.dumps(m))
