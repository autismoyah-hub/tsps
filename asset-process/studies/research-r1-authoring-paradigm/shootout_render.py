"""Clay renders for the Part B shootout, all helms at ONE fixed scale and framing (worn space).
BL shootout_render.py -- key=path.bin|key=data:<extract key> ...
Writes work/shoot/<key>-{front,q34,side}-wire.png, -{front,q34,side}-matcap.png, -{front,side}-mask.png and
data/shoot-metrics-<key>.json (osrs_sculpt.topology)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, pathlib
import bpy
HERE = pathlib.Path(_AP.fix(r'<ROOT>/studies/research-r1-authoring-paradigm'))
sys.path[:0] = [str(HERE), _AP.fix(r'<ROOT>/tools')]
import osrs_sculpt as S
import osrscache as o

OUT = HERE / 'work/shoot'; OUT.mkdir(parents=True, exist_ok=True)
FOCUS = ((0.0, -1.0, 192.0), 34.0)          # Blender coords (x, game z, height), half-size: every helm the same
VIEWS = {'front': (0, 4), 'q34': (35, 14), 'side': (90, 4)}


def load(spec):
    if spec.startswith('data:'):
        d = json.loads((HERE / f'data/{spec[5:]}.json').read_text())
        return d['V'], d['F'], d['flat']
    m = o.decode_model(pathlib.Path(spec).read_bytes(), preserve_layout=True)
    return [(x, -y, z) for x, y, z in m['vertices']], [list(f) for f in m['faces']], [int(r == 1) for r in m['render_types']]


for arg in sys.argv[sys.argv.index('--') + 1:]:
    key, spec = arg.split('=', 1)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    V, F, flat = load(spec)
    ob = S.game_mesh(key, V, F, flat)
    m, pf = S.topology(V, F, flat)
    (HERE / f'data/shoot-metrics-{key}.json').write_text(json.dumps(m, indent=1))
    S.colour_faces(ob, [0] * len(F), lambda k: (0.62, 0.64, 0.68))
    w = S.wire_copy(ob, 0.12)
    tubes = S.edge_tubes(key + '_crease', V, pf['hard_edges'], 0.17)
    for name, (az, el) in VIEWS.items():
        S.render(OUT / f'{key}-{name}-wire.png', [ob, w, tubes], az, el, res=520, focus=FOCUS)
        S.render(OUT / f'{key}-{name}-matcap.png', [ob], az, el, res=520, light='MATCAP', focus=FOCUS)
    print(key, json.dumps({k: m[k] for k in ('F', 'shells', 'boundary_edges', 'hidden_tri_share', 'stacked_share', 'step_median', 'size')}))
