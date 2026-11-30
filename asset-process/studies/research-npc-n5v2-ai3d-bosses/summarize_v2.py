"""Collect every N5-v2 number into metrics.json (build folder and render folder).  UNTESTED: nothing here is acceptance."""
import json, platform, shutil
from pathlib import Path
import numpy as np
import scipy, PIL
H = Path(__file__).resolve().parent; R = H.parents[1] / 'render' / H.name; V1 = H.parent / 'research-npc-n5-ai3d-to-osrs/out'
L = lambda p: json.loads(Path(p).read_text(), parse_constant=lambda v: None)
CS = L(H / 'data/concept-summary.json')


def row(m, key):
    a = m['audit']; t = a['native_topology']; c = a['cleancheck']; n4 = a['n4'] or {}
    return dict(tris=t['tris'], verts=t['verts'], colours=a['colours'], cleancheck_inside=a['cleancheck_inside'],
                cleancheck_outside=a['cleancheck_outside'], splotch=c['splotch'], firm_share=c['firm_share'],
                hard_over_firm=c['hard_over_firm'], small_lumps=c['small_lumps'], features_as_lumps=c['features_as_lumps'],
                open_edges=t['open_edges'], nonmanifold_edges=t['nonmanifold_edges'], shells=t['shells'],
                genus=a['native_genus']['genus_total'], sliver_share=t['sliver_share'], flat_faces=a['flat_faces'],
                n4=dict(split_verts=n4.get('split_verts'), flat_count=n4.get('flat_count'), ambient=n4.get('ambient'),
                        contrast=n4.get('contrast_stored'), dead_black_L12=n4.get('dark_dead12_share'), pale=n4.get('pale_area_share'),
                        hot_area=n4.get('hot_area_share'), hot_frame=n4.get('hot_frame_contrast'), wm_corr_up=n4.get('wm_corr_up'),
                        wm_corr_side=n4.get('wm_corr_side')),
                concept={k.split('-')[-1]: v for k, v in CS.items() if k.rsplit('-', 1)[0] == key})


out = dict(status='UNTESTED: owner verdict pending; nothing here is acceptance', builds={}, prepare={}, rig_clearance={},
           versions=dict(blender='5.2.2 LTS', python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__, pillow=PIL.__version__))
for boss, s in (('ignithrax', 'ign'), ('charybdon', 'cha')):
    v2 = L(H / f'out/{boss}-v2.metrics.json')
    out['builds'][f'{s}-v2'] = row(v2, f'{s}-v2') | dict(region_tris=v2['region_tris'], qem=v2['qem'], params=v2['params'],
                                                       sliver_before_flips=v2['sliver_before_flips'], flips=v2.get('flips'),
                                                       role_area=v2['role_area'], crumb_faces_dropped=v2.get('crumb_faces_dropped'))
    out['builds'][f'{s}-v1'] = row(L(V1 / f'{boss}-M4.metrics.json'), f'{s}-v1')
    out['builds'][f'{s}-PB'] = row(L(V1 / f'{boss}-PB.metrics.json'), f'{s}-PB')
    p = L(H / f'work/{boss}/prep.json'); p.pop('small_shells', None); out['prepare'][boss] = p
    rg = L(H / f'data/rig-{boss}.json')
    for m in rg.values():
        if 'jaw_slices' in m: m['jaw_slices'].pop('slices', None)
    out['rig_clearance'][boss] = rg
out['head_aim'] = L(H / 'data/head_aim.json')
(H / 'metrics.json').write_text(json.dumps(out, indent=1, default=float)); R.mkdir(parents=True, exist_ok=True)
shutil.copyfile(H / 'metrics.json', R / 'metrics.json')
for k, v in out['builds'].items():
    print(f"{k:8s} {v['tris']:5d} clean {v['cleancheck_inside']}/7 {v['cleancheck_outside']} splotch {v['splotch']:.3f} open {v['open_edges']} nm {v['nonmanifold_edges']} "
          f"shells {v['shells']} genus {v['genus']} sliver {v['sliver_share']:.3f} dead {v['n4']['dead_black_L12']:.4f} up {v['n4']['wm_corr_up']:.2f} split {v['n4']['split_verts']} "
          f"flat {v['n4']['flat_count']} amb/con {v['n4']['ambient']}/{v['n4']['contrast']} concept {v['concept']}")
