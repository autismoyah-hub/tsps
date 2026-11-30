"""bl_autopsy.py (Blender 5.2.2, headless): for each work/posed/<key>.npz render
  work/bl/<key>-matcap.png   clay matcap (form only)
  work/bl/<key>-wire.png     wireframe over clay; faces tinted by skin (largest skin grey-blue, every other skin its own
                             hue), faces hovering in an air slit over another skin RED, head faces YELLOW outline-free
usage: blender -b --factory-startup --python-exit-code 1 --python bl_autopsy.py -- AZ EL RES key [key...]
Uses research-r1-authoring-paradigm/osrs_sculpt.py read only (game_mesh, wire_copy, render)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, colorsys
import numpy as np
import bpy
sys.path.insert(0, _AP.fix(r'<ROOT>/studies/research-r1-authoring-paradigm'))
import osrs_sculpt as S
from pathlib import Path
HERE = Path(_AP.fix(r'<ROOT>/studies/research-w3a-npc-anatomy-sculpt'))
argv = sys.argv[sys.argv.index('--') + 1:]
az, el, res = float(argv[0]), float(argv[1]), int(argv[2]); keys = argv[3:]
out = HERE / 'work/bl'; out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
for k in keys:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    d = np.load(HERE / f'work/posed/{k}.npz')
    V, F = d['V'], d['F']
    ob = S.game_mesh(k, V.tolist(), F.tolist())
    S.render(str(out / f'{k}-matcap.png'), [ob], az, el, res, light='MATCAP')
    sh = d['shell']; cnt = np.bincount(sh); main = int(np.argmax(cnt))
    order = np.argsort(-cnt)
    rank = np.empty_like(order); rank[order] = np.arange(len(order))
    key = np.where(sh == main, 0, 1 + (rank[sh] % 11))
    key = np.where(d['slit'], 99, key)
    key = np.where(d['head'], 98, key)
    def pal(i):
        if i == 0: return (0.55, 0.60, 0.68)
        if i == 99: return (0.92, 0.12, 0.08)
        if i == 98: return (0.95, 0.85, 0.15)
        return colorsys.hsv_to_rgb([0.08, 0.33, 0.58, 0.83, 0.15, 0.5, 0.72, 0.25, 0.92, 0.42, 0.0][(i - 1) % 11], 0.45, 0.85)
    S.colour_faces(ob, key, pal)
    size = float(np.ptp(V, axis=0).max())
    w = S.wire_copy(ob, max(size * 0.0012, 0.05))
    S.render(str(out / f'{k}-wire.png'), [ob, w], az, el, res)
    print('rendered', k)
