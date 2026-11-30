"""summarize.py: cross-set aggregates cited in the W2-A documents -> data/summary.json (and printed)."""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import w2alib as W

FIRE = ['yama', 'skullimpact', 'voidflare', 'firewall', 'flamingrock', 'branda', 'akkhaburn', 'javelin', 'solexplode', 'doomexplode',
        'doomslam', 'doomrock', 'scarab', 'jugbreak']
FLOOR_RES = ['doom', 'doomslam', 'bloodpool', 'yamaportal', 'wexplode', 'leviexplode', 'olmbomb', 'dukemelee', 'hueyslam', 'akkhaburn',
             'vzacid', 'solmelee', 'clap', 'doomrock', 'scarab', 'jugbreak', 'babarock']


def q(v): v = [x for x in v if x is not None]; return dict(n=len(v), p10=round(float(np.percentile(v, 10)), 3), p50=round(float(np.median(v)), 3), p90=round(float(np.percentile(v, 90)), 3)) if v else None


def main():
    d = json.loads((W.DATA / 'p1-vfx.json').read_text())
    real = [k for k, e in d.items() if not k.startswith('_') and e['owner'] == 'real' and e['summary'].get('visible')]
    ours = [k for k, e in d.items() if not k.startswith('_') and e['owner'] == 'ours']
    S = {}
    S['n_real_visible'] = len(real)
    S['real_hot_at_peak'] = q([d[k]['ext']['peak_shape']['hot_share'] for k in real])
    S['real_whitehot_class_at_peak'] = q([d[k]['ext']['peak_shape']['heat']['white-hot'] for k in real])
    S['real_with_hot_over_30pct'] = [k for k in real if d[k]['ext']['peak_shape']['hot_share'] > 0.3]
    S['real_with_any_whitehot_over_5pct'] = [k for k in real if d[k]['ext']['peak_shape']['heat']['white-hot'] > 0.05]
    S['real_height'] = q([d[k]['summary']['max_height'] for k in real])
    S['real_width'] = q([d[k]['summary']['max_width'] for k in real])
    S['real_solidity_maxheight'] = q([d[k]['ext']['maxheight_shape'].get('solidity') for k in real])
    S['real_fragments_maxheight'] = q([d[k]['ext']['maxheight_shape'].get('fragments') for k in real])
    S['real_single_fragment_solidity_over_0.5'] = [k for k in real if d[k]['ext']['maxheight_shape'].get('fragments') == 1 and d[k]['ext']['maxheight_shape'].get('solidity', 0) > 0.5]
    S['fire_set'] = FIRE
    S['fire_heat_peak_mean'] = {h: round(float(np.mean([d[k]['ext']['peak_shape']['heat'][h] for k in FIRE])), 3) for h in W.HEAT}
    S['fire_solidity'] = q([d[k]['ext']['maxheight_shape'].get('solidity') for k in FIRE])
    S['fire_fragments'] = q([d[k]['ext']['maxheight_shape'].get('fragments') for k in FIRE])
    S['fire_hot'] = q([d[k]['ext']['peak_shape']['hot_share'] for k in FIRE])
    S['floor_residue_set'] = FLOOR_RES
    S['floor_residue_cv'] = q([(d[k]['ext']['residue'].get('radial') or {}).get('cv') for k in FLOOR_RES])
    S['floor_residue_jag'] = q([(d[k]['ext']['residue'].get('radial') or {}).get('jag') for k in FLOOR_RES])
    S['floor_residue_spikes'] = q([(d[k]['ext']['residue'].get('shape') or {}).get('spikes') for k in FLOOR_RES])
    S['floor_residue_dL'] = q([d[k]['ext']['residue'].get('dL') for k in FLOOR_RES])
    S['real_flash'] = q([d[k]['summary']['flash'] for k in real if d[k]['summary']['flash'] < 100])
    S['real_lead'] = q([d[k]['summary']['lead'] for k in real])
    # model side
    mods = [m for k in real for m in d[k]['model']]
    S['real_model_top_L'] = q([max(h[2] for h, s in m['ladder']) for m in mods if m['ladder']])
    S['real_model_hotL_share'] = q([m['L_hot_share'] for m in mods])
    S['real_model_opaque_share'] = q([m['opaque_share'] for m in mods])
    S['real_model_colours'] = q([m['colours'] for m in mods])
    fm = [m for k in FIRE for m in d[k]['model']]
    S['fire_model_top_L'] = q([max(h[2] for h, s in m['ladder'] if h[1] >= 5) for m in fm if any(h[1] >= 5 for h, s in m['ladder'])])
    S['fire_models_with_L_over_90'] = [m['id'] for m in fm if any(h[2] > 90 for h, s in m['ladder'])]
    S['ours'] = {k: dict(H=d[k]['summary'].get('max_height'), hot=d[k]['ext'].get('peak_shape', {}).get('hot_share'),
                         core_width=d[k]['ext'].get('peak_shape', {}).get('core_width_ratio'),
                         solidity=d[k]['ext'].get('maxheight_shape', {}).get('solidity'),
                         fragments=d[k]['ext'].get('maxheight_shape', {}).get('fragments'),
                         residue=d[k]['ext'].get('residue', {}).get('radial')) for k in ours}
    # floors
    f = json.loads((W.DATA / 'p2-floors.json').read_text())
    FL = ['fortis', 'verzik', 'baba', 'inferno']
    S['floors'] = {}
    for k, v in f.items():
        es = [v.get(x, {}).get('edge_contrast', 0) if v.get(x, {}).get('frames') else 0 for x in FL]
        S['floors'][k] = dict(edge=es, min_edge=min(es), pass_all_C1=all(v.get(x, {}).get('pass_C1', False) for x in FL),
                              edge20_all=all(e >= 20 for e in es))
    # architecture
    a = json.loads((W.DATA / 'p3-arch.json').read_text())
    realA = [k for k in a if k not in ('obelisk_v1', 'obelisk_v2') and 'error' not in a[k]]
    free = [k for k in realA if a[k]['sil']['min_over_max_width'] >= 0.3]   # free-standing (not a wall disc / gate panel)
    S['arch_n'] = len(realA); S['arch_freestanding_n'] = len(free)
    for nm, fn in (('min_over_max_width', lambda r: r['sil']['min_over_max_width']), ('openings_max', lambda r: r['sil']['openings_max']),
                   ('crown_peaks', lambda r: r['sil']['crown_peaks']), ('top_taper', lambda r: r['sil']['top_taper']),
                   ('concave', lambda r: r['env']['geometry']['folds_all']['concave']), ('sharp', lambda r: r['env']['geometry']['folds_all']['sharp']),
                   ('colours_1pct', lambda r: r['paint']['colours_1pct']), ('s0_share', lambda r: r['paint']['s0_share']),
                   ('gold_share', lambda r: r['paint']['gold_share']), ('faces_per_tile', lambda r: r['env']['geometry']['tris_per_tile']),
                   ('front_solidity', lambda r: r['sil']['front_solidity']), ('broad_planes', lambda r: r['env']['geometry']['broad_plane_share'])):
        S['arch_' + nm] = q([fn(a[k]) for k in free])
        S['arch_' + nm]['obelisk_v1'] = fn(a['obelisk_v1']); S['arch_' + nm]['obelisk_v2'] = fn(a['obelisk_v2'])
    S['arch_with_openings_over_15pct'] = [k for k in free if a[k]['sil']['openings_max'] > 0.15]
    S['arch_with_crown_peaks_ge_3'] = [k for k in free if a[k]['sil']['crown_peaks'] >= 3]
    # organic
    o = json.loads((W.DATA / 'p4-organic.json').read_text())
    S['org_n'] = len(o)
    trees = [k for k in o if o[k]['family'] == 'tree']
    S['trees_textured'] = {k: o[k]['organic']['textured_share'] for k in trees if o[k]['organic']['textured_share'] > 0.05}
    S['trees_untextured'] = [k for k in trees if o[k]['organic']['textured_share'] <= 0.05]
    S['tree_canopy_clusters_untextured'] = q([o[k]['organic']['canopy_clusters'] for k in S['trees_untextured']])
    S['tree_colours_untextured'] = q([o[k]['paint']['colours_1pct'] for k in S['trees_untextured']])
    S['tree_colours_textured'] = q([o[k]['paint']['colours_1pct'] for k in S['trees_textured']])
    S['uv_span_all'] = q([v for k in o for v in o[k]['organic']['uv_span'].values()])
    S['sunk_by_family'] = {fam: q([o[k]['organic']['sunk'] for k in o if o[k]['family'] == fam]) for fam in {o[k]['family'] for k in o}}
    S['flare_trees'] = q([o[k]['organic'].get('trunk_flare') for k in trees if o[k]['organic'].get('trunk_flare')])
    S['twist_trees'] = q([o[k]['organic'].get('trunk_twist_deg') for k in trees if o[k]['organic'].get('trunk_twist_deg')])
    S['lean_trees'] = q([o[k]['organic'].get('trunk_lean') for k in trees])
    S['rock_concave'] = q([o[k]['env']['geometry']['folds_all']['concave'] for k in o if o[k]['family'] in ('rock', 'cliff')])
    S['rock_strata'] = q([o[k]['organic'].get('strata_levels', 0) for k in o if o[k]['family'] in ('rock', 'cliff')])
    S['rock_colours'] = q([o[k]['paint']['colours_1pct'] for k in o if o[k]['family'] in ('rock', 'cliff')])
    S['crystal_alpha'] = {k: (o[k]['organic']['alpha_share'], o[k]['organic']['alpha_values'][:5], o[k]['ambient'], o[k]['contrast']) for k in o if o[k]['family'] == 'crystal'}
    S['water_alpha'] = {k: (o[k]['organic']['alpha_share'], o[k]['organic']['alpha_values'][:5], o[k]['animated'], o[k]['ambient'], o[k]['contrast']) for k in o if o[k]['family'] == 'water'}
    W.jdump(W.DATA / 'summary.json', S)
    print(json.dumps(S, indent=1)[:12000])


if __name__ == '__main__':
    main()
