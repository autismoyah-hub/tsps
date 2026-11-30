"""Collect every N5 number into metrics.json (build folder and render folder)."""
import json, platform, shutil
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; R = H.parents[1] / 'render' / H.name
def L(p): return json.loads(Path(p).read_text(), parse_constant=lambda v: None)
CS = L(H / 'data/concept-summary.json'); short = {'valkyrion': 'valk', 'ignithrax': 'ign', 'charybdon': 'cha'}
out = dict(status='UNTESTED: owner verdict pending; nothing here is acceptance', builds={}, prepare={}, rig_audit=L(H / 'data/rig-audit.json'),
           versions=dict(blender='5.2.2 LTS', python=platform.python_version(), numpy=np.__version__),
           probes={b: L(H / f'work/{b}-M4-qpen1.5.metrics.json')['audit']['cleancheck'] | {'note': 'M4 first pass with qpen 1.5 / qmin 0.15 (rejected: distorted helm)'} for b in short if (H / f'work/{b}-M4-qpen1.5.metrics.json').exists()})
for b in short:
    out['prepare'][b] = L(H / f'work/{b}/prep.json')
    for f in sorted((H / 'out').glob(f'{b}-*.metrics.json')):
        m = L(f); a = m['audit']; key = f.name.replace('.metrics.json', ''); meth = key.split('-', 1)[1]
        n4 = a['n4'] or {}; bp = a.get('blueprint') or {}
        out['builds'][key] = dict(
            method=meth, tris=a['native_topology']['tris'], verts=a['native_topology']['verts'], colours=a['colours'],
            cleancheck_inside=a['cleancheck_inside'], cleancheck_outside=a['cleancheck_outside'], splotch=a['cleancheck']['splotch'],
            hard_over_firm=a['cleancheck']['hard_over_firm'], firm_share=a['cleancheck']['firm_share'], largest_piece=a['cleancheck']['largest_piece'],
            open_edges=a['native_topology']['open_edges'], nonmanifold_edges=a['native_topology']['nonmanifold_edges'], shells=a['native_topology']['shells'],
            genus=a['native_genus']['genus_total'], sliver_share=a['native_topology']['sliver_share'], flat_faces=a['flat_faces'],
            n4=dict(split_verts=n4.get('split_verts'), flat_count=n4.get('flat_count'), ambient=n4.get('ambient'), contrast=n4.get('contrast_stored'),
                    dead_black_L12=n4.get('dark_dead12_share'), pale=n4.get('pale_area_share'), hot_frame=n4.get('hot_frame_contrast'),
                    wm_corr_up=n4.get('wm_corr_up'), wm_corr_side=n4.get('wm_corr_side')),
            blueprint_outside=[f"{c['id']} {c['status']}" for c in bp.get('checks', []) if c.get('status') not in ('inside', None)] if bp else None,
            blueprint_inside=f"{sum(c.get('status') == 'inside' for c in bp.get('checks', []))}/{len(bp.get('checks', []))}" if bp else None,
            blueprint_warnings=bp.get('warnings') if bp else None,
            concept={k[len(short[b]) + len(meth) + 2:]: v for k, v in CS.items() if k.startswith(f'{short[b]}-{meth}-')},
            landmark_face_share=m.get('landmark_face_share'), qem=m.get('qem'), params=m.get('params'), seconds=m.get('seconds'))
(H / 'metrics.json').write_text(json.dumps(out, indent=1, default=float)); shutil.copyfile(H / 'metrics.json', R / 'metrics.json')
for k, v in out['builds'].items():
    print(f"{k:16s} {v['tris']:5d} clean {v['cleancheck_inside']}/7 splotch {v['splotch']:.3f} open {v['open_edges']:3d} nm {v['nonmanifold_edges']:3d} shells {v['shells']:2d} genus {v['genus']:3d} sliver {v['sliver_share']:.2f} dead {v['n4']['dead_black_L12']} split {v['n4']['split_verts']} flat {v['n4']['flat_count']} bp {v['blueprint_inside']} {v['blueprint_outside']}")
