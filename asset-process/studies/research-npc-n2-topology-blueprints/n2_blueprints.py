"""n2_blueprints.py: the three family blueprints -> dragon_blueprint.json, monstrous_blueprint.json,
humanoid_blueprint.json (this folder; PRIVATE: numbers are cache-derived) + data/blueprint-checks.md.

STATUS: every rule, range and station table is UNTESTED until the owner judges an asset built from it.
Ranges are the min-max spread of the named real references (n = 4-6 each, revision-239 cache); they describe what
Jagex shipped, they are not thresholds of quality.  'primary' is the closest construction reference for the build.
"""
import sys, pathlib, json, datetime; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import n2lib as N, n2anat as A

HERE = N.HERE
M = {k: json.loads((N.DATA / 'measure' / f'{k}.json').read_text()) for k in N.SUBJECTS}
X = json.loads((N.DATA / 'extract.json').read_text())
SEG = json.loads((N.DATA / 'seg-agreement.json').read_text())

FAMILY = {
    'dragon': dict(file='dragon_blueprint.json', build='Ignithrax (Pitch B, owner build order #1: volcanic elder dragon)',
                   primary='vorkath', refs=['vorkath', 'kbd', 'adamant', 'rune'], wide=['galvek', 'olm', 'huey'], ours=['vaelgor3'],
                   note='Range refs are the winged quadrupeds (Ignithrax\'s body plan). Galvek (wingless seated form in this '
                        'model), the Great Olm head and the Hueycoatl head are dissected for head / neck / horn construction only.'),
    'monster': dict(file='monstrous_blueprint.json', build='Charybdon (Pitch C, owner build order #2: four-armed siege-beast)',
                    primary='tekton', refs=['tekton', 'yama', 'araxxor', 'baba'], wide=['duke', 'leviathan'], ours=['kragox'],
                    note='Primary for limb construction: Tekton (pillar arms, fists); for head/shoulder nesting: Yama and Ba-Ba. '
                         'Duke Sucellus and the Leviathan (face-as-body) are measured for head / jaw construction only. Kragox is OUR build graded Strong by the owner (2026-11-30-h): shown beside, not used for ranges.'),
    'humanoid': dict(file='humanoid_blueprint.json', build='Valkyrion (Pitch A, owner build order #3: humanoid knight-monarch)',
                     primary='sol', refs=['sol', 'vardorvis', 'verzik2', 'nex', 'branda', 'akkha'], wide=[], ours=['kaelith5'],
                     note='Primary: Sol Heredit (armoured spear-and-shield knight). Kaelith v5 (Clearly below, 2026-11-30-k) is '
                          'the contrast.'),
}

CHECKS = {
 'dragon': [
  ('tris', 'tris', 'total opaque triangles'), ('L_H', 'L_H', 'body length / height'),
  ('head_share', 'budget.HEAD_TOTAL.share', 'skull + jaw + horns share of triangles'),
  ('head_density', 'budget.HEAD_TOTAL.density', 'head triangles per area vs the whole (detail focus)'),
  ('jaw_of_head', 'ratio:budget.jaw.tris/budget.HEAD_TOTAL.tris', 'lower jaw + mouth floor share of the head'),
  ('neck_share', 'budget.neck.share', ''), ('torso_share', 'budget.torso.share', ''),
  ('foreleg_share', 'budget.foreleg.share', ''), ('hindleg_share', 'budget.hindleg.share', ''),
  ('wing_share', 'budget.wing.share', ''), ('tail_share', 'budget.tail.share', ''),
  ('head_size_Hb', 'head.size_Hb', 'head height extent / body height without wings (Hb)'), ('head_lift', 'head.head_lift', 'head centroid height minus body centroid height / H (negative = carried low)'),
  ('head_reach', 'head.head_reach', 'horizontal reach of the head from the body centroid / L'),
  ('head_free_q34', 'head.head_free_q34', 'share of the head silhouette clear of the body outline at 3/4'),
  ('teeth_upper', 'head.teeth_upper', 'down-pointing tips on the skull, front 60 % of the head'),
  ('teeth_lower', 'head.teeth_lower', 'up-pointing tips on the jaw'),
  ('gape_deg', 'head.gape_deg', 'hinge angle between upper-lip line and jaw line (stand pose)'),
  ('mouth_negative', 'head.mouth_negative_share', 'see-through mouth wedge / head side silhouette'),
  ('neck_length_Hb', 'neck.length_Hb', 'neck main-axis length / Hb'), ('neck_rise_deg', 'neck.rise_deg', 'neck main-axis angle above horizontal'),
  ('neck_inflections', 'neck.inflections', 'S-curve bends of the neck+head centreline'),
  ('fore_girth_Hb', 'limb:foreleg:girth_prox_Hb', 'upper foreleg girth / Hb'), ('hind_girth_Hb', 'limb:hindleg:girth_prox_Hb', 'thigh girth / Hb'),
  ('hind_vs_torso', 'limb:hindleg:girth_vs_torso', 'thigh girth / torso girth (heavy legs vs sticks)'),
  ('hind_taper', 'limb:hindleg:taper', 'distal / proximal girth (low = muscle mass at the top)'),
  ('chest_pelvis', 'torso.front_back_ratio', 'chest girth / pelvis girth'),
  ('wing_span_L', 'wings.span_L', ''), ('wing_top_above_head_Hb', 'wings.top_above_head_Hb', 'wing top minus head top / Hb'), ('H_over_Hb', 'H_over_Hb', 'total height / body height (how far wings rise above the body)'),
  ('wing_head_occluded_q34', 'wings.head_occluded_q34', 'share of the head hidden by a wing at 3/4'),
  ('wing_head_occluded_front', 'wings.head_occluded_front', ''),
  ('wing_scallops', 'wings.scallop_notches', 'notches deeper than 2 % H on the wing outline'),
  ('wing_tips', 'wings.finger_tips', 'finger / claw tips on the wings'),
  ('dorsal_peaks', 'dorsal.ridge_peaks', 'side-view ridge peaks over neck / torso / tail'),
  ('fold_crisp', 'folds.ALL.crisp', 'edge-length share at 25-75 deg'), ('fold_hard', 'folds.ALL.hard', 'edge-length share > 75 deg'),
  ('crease_median_deg', 'folds.ALL.median_crease_deg', 'median dihedral of edges > 8 deg'),
  ('skins', 'construction.shells', 'connected skins'), ('slit', 'construction.slit_share', 'air-slit area share')],
 'monster': [
  ('tris', 'tris', ''), ('head_share', 'budget.HEAD_TOTAL.share', ''), ('head_density', 'budget.HEAD_TOTAL.density', ''),
  ('arm_share', 'budget.arm.share', ''), ('leg_share', 'budget.leg.share', ''), ('torso_share', 'budget.torso.share', ''),
  ('head_size_Hb', 'head.size_Hb', ''), ('head_free_q34', 'head.head_free_q34', 'head clear of the body outline at 3/4 (proud head)'),
  ('head_free_side', 'head.head_free_side', ''), ('head_occluded_q34', 'head.head_occlusion_q34', 'head hidden by its own body at 3/4'),
  ('arm_top_vs_head_top_H', 'shoulder_vs_head.arm_top_minus_head_top_H', 'negative = shoulders / arms below the head top'),
  ('arm_girth_Hb', 'limb:arm:girth_prox_Hb', 'upper-arm girth / Hb'), ('arm_dist_girth_Hb', 'limb:arm:girth_dist_Hb', 'forearm-fist girth / Hb'),
  ('arm_taper', 'limb:arm:taper', '>= 1: pillar forearm / fist as heavy as the upper arm'),
  ('arm_vs_torso', 'limb:arm:girth_vs_torso', ''), ('leg_girth_Hb', 'limb:leg:girth_prox_Hb', ''),
  ('dorsal_peaks', 'dorsal.ridge_peaks', ''), ('dorsal_spacing_L', 'dorsal.mean_spacing_L', ''), ('dorsal_prominence_H', 'dorsal.mean_prominence_H', ''),
  ('torso_crisp', 'folds.torso.crisp', 'carapace / plate plane changes'), ('torso_hard', 'folds.torso.hard', 'carapace overlap steps (> 75 deg)'),
  ('fold_crisp', 'folds.ALL.crisp', ''), ('fold_hard', 'folds.ALL.hard', ''), ('spikes', 'sum_spikes', 'all tips >= 2.5 % H'),
  ('skins', 'construction.shells', ''), ('slit', 'construction.slit_share', '')],
 'humanoid': [
  ('tris', 'tris', ''), ('head_share', 'budget.HEAD_TOTAL.share', ''), ('head_density', 'budget.HEAD_TOTAL.density', ''),
  ('torso_share', 'budget.torso.share', ''), ('arm_share', 'budget.arm.share', ''), ('leg_share', 'budget.leg.share', ''),
  ('weapon_share', 'budget.weapon.share', ''), ('head_height_Hb', 'humanoid.head_height_Hb', 'head (with helm / crest) height / Hb (body without weapon)'),
  ('head_free_front', 'head.head_free_front', 'head clear of the body outline from the front'),
  ('head_occluded_q34', 'head.head_occlusion_q34', ''), ('shoulder_span_Hb', 'humanoid.shoulder_span_Hb', ''),
  ('stance_width_Hb', 'humanoid.stance_width_Hb', ''), ('stance_depth_Hb', 'humanoid.stance_depth_Hb', ''),
  ('arm_top_vs_head_top_H', 'shoulder_vs_head.arm_top_minus_head_top_H', ''),
  ('arm_girth_Hb', 'limb:arm:girth_prox_Hb', ''), ('arm_taper', 'limb:arm:taper', ''),
  ('arm_girth_jumps', 'limb:arm:girth_jumps', 'adjacent arm stations differing > 35 % (deltoid -> bicep -> gauntlet breaks)'),
  ('leg_girth_Hb', 'limb:leg:girth_prox_Hb', ''),
  ('weapon_gap_front_H', 'humanoid.weapon_head_gap_front_H', 'min gap weapon -> head silhouette, front'),
  ('weapon_head_occluded_front', 'humanoid.weapon_head_occluded_front', 'share of the head hidden by the weapon / shield, front'),
  ('weapon_head_occluded_q34', 'humanoid.weapon_head_occluded_q34', ''), ('weapon_reach_H', 'humanoid.weapon_reach_H', ''),
  ('fold_crisp', 'folds.ALL.crisp', ''), ('fold_hard', 'folds.ALL.hard', ''), ('skins', 'construction.shells', ''),
  ('main_skin_share', 'construction.main_shell_share', 'largest skin / surface'), ('slit', 'construction.slit_share', '')],
}


def rnd(v, n=4):
    if v is None: return None
    if isinstance(v, (int, np.integer)): return int(v)
    return round(float(v), n)


def checks(fam, cfg):
    out = []
    for cid, spec, why in CHECKS[fam]:
        vals = {k: rnd(A.get_metric(M[k], spec)) for k in cfg['refs'] + cfg['wide'] + cfg['ours']}
        rv = [vals[k] for k in cfg['refs'] if vals[k] is not None]
        out.append(dict(id=cid, metric=spec, why=why, primary=vals.get(cfg['primary']),
                        range=[rnd(min(rv)), rnd(max(rv))] if rv else None, median=rnd(float(np.median(rv))) if rv else None,
                        values=vals, n=len(rv)))
    return out


def median_stations(keys, field):
    tabs = [X[k][field] for k in keys if field in X[k]]
    out = []
    for i in range(len(tabs[0])):
        row = dict(t=tabs[0][i]['t'])
        for col in ('centre_h_H', 'centre_z_H', 'width_H', 'height_H', 'depth_H'):
            v = [t[i][col] for t in tabs if col in t[i]]
            if v: row[col] = round(float(np.median(v)), 4)
        out.append(row)
    return out


def region_table(cfg):
    regs = sorted({r for k in cfg['refs'] + cfg['wide'] + cfg['ours'] for r in M[k]['budget']})
    out = {}
    for r in regs:
        vals = {k: dict(tris=M[k]['budget'].get(r, {}).get('tris', 0), share=rnd(M[k]['budget'].get(r, {}).get('share', 0.0), 3),
                        density=rnd(M[k]['budget'].get(r, {}).get('density'), 2)) for k in cfg['refs'] + cfg['wide'] + cfg['ours']}
        rv = [vals[k]['share'] for k in cfg['refs']]
        out[r] = dict(primary=vals[cfg['primary']], share_range=[min(rv), max(rv)], values=vals)
    return out


def per_region(cfg, field, keys=('crisp', 'hard', 'median_crease_deg')):
    out = {}
    regs = sorted({r for k in cfg['refs'] for r in M[k][field]})
    for r in regs:
        row = {}
        for kk in keys:
            v = [M[k][field][r][kk] for k in cfg['refs'] if r in M[k][field] and kk in M[k][field][r]]
            if v: row[kk] = dict(primary=rnd(M[cfg['primary']][field].get(r, {}).get(kk), 3), range=[rnd(min(v), 3), rnd(max(v), 3)])
        out[r] = row
    return out


def limbs(cfg, regs):
    out = {}
    for r in regs:
        profs = []
        for k in cfg['refs']:
            for nm, v in M[k]['limbs'].items():
                if nm.rsplit('_', 1)[0] == r: profs.append(v['girth_profile_H'])
        if not profs: continue
        arr = np.array([[np.nan if x is None else x for x in p] for p in profs], float)
        prim = [v['girth_profile_H'] for nm, v in M[cfg['primary']]['limbs'].items() if nm.rsplit('_', 1)[0] == r]
        out[r] = dict(stations='9 slabs along the limb main axis, proximal (body) -> distal (foot / hand); girth = sqrt(w x d) / H',
                      median_profile_H=[rnd(x, 4) for x in np.nanmedian(arr, 0)], primary_profiles_H=prim,
                      length_H=dict(primary=[rnd(v['length_H'], 3) for nm, v in M[cfg['primary']]['limbs'].items() if nm.rsplit('_', 1)[0] == r],
                                    range=[rnd(min(v['length_H'] for k in cfg['refs'] for nm, v in M[k]['limbs'].items() if nm.rsplit('_', 1)[0] == r), 3),
                                           rnd(max(v['length_H'] for k in cfg['refs'] for nm, v in M[k]['limbs'].items() if nm.rsplit('_', 1)[0] == r), 3)]))
    return out


def loops(cfg):
    out = {}
    for k in [cfg['primary']] + [x for x in cfg['refs'] if x != cfg['primary']]:
        out[k] = {r: dict(loop_stations=v['loop_stations'], verts_per_ring=v['verts_per_ring'], stations_per_H=rnd(v['stations_per_H'], 1))
                  for r, v in M[k]['loops'].items()}
    return out


def c(fam, cid):
    return next(x for x in BP[fam]['checks'] if x['id'] == cid)


def fr(x, n=2):
    return '-' if x is None else (f'{x:.{n}f}' if isinstance(x, float) else str(x))


def rng(fam, cid, n=2):
    q = c(fam, cid); r = q['range']
    return f"{fr(r[0], n)} to {fr(r[1], n)}" if r else '-'


BP = {}
for fam, cfg in FAMILY.items():
    BP[fam] = dict(checks=checks(fam, cfg))

# ------------------------------------------------------------------------------------------------ rules (UNTESTED)
V = M['vorkath']; VD = X['vorkath']['skull_dissection']
vparts = {p['part']: p for p in VD['parts']}
RULES = {
 'dragon': [
  dict(id='D1', rule='Spend the budget like a winged quadruped: total opaque triangles in the real span, head (skull + jaw + horns) '
       'as the densest region, wings and the four legs as the two big blocks.',
       evidence=f"tris {rng('dragon', 'tris', 0)} (Vorkath {V['tris']}); head share {rng('dragon', 'head_share')} at "
                f"{rng('dragon', 'head_density')}x body density (Vorkath {V['budget']['HEAD_TOTAL']['tris']} tris, "
                f"{V['budget']['HEAD_TOTAL']['density']:.1f}x); wings {rng('dragon', 'wing_share')}; hind legs {rng('dragon', 'hindleg_share')}."),
  dict(id='D2', rule='Build the skull as ONE welded cranium-snout block that carries the upper fang row, plus a SEPARATE lower-jaw '
       'block (with its own tooth row) spanning the front ~65 % of the head and hinged under the eye, and a mouth-floor plate. Do not model fangs as loose shells.',
       evidence=f"Vorkath part 160 = {vparts[160]['tris']} tris ({100 * vparts[160]['tris'] / VD['head_tris']:.0f} % of the head), "
                f"part 158 jaw = {vparts[158]['tris']} tris, part 157 mouth floor = {vparts[157]['tris']} tris; one skin, 0 % slit. "
                f"Jaw length {V['head'].get('jaw_length_head', 0):.2f} of the head length."),
  dict(id='D3', rule='Open the mouth only a little in the stand pose, but make the mouth wedge see-through, and give the jaws a '
       'readable tooth count (tips about 2.5 % of H).',
       evidence=f"gape {rng('dragon', 'gape_deg', 1)} deg (Vorkath {V['head']['gape_deg']:.1f}); mouth negative space "
                f"{rng('dragon', 'mouth_negative')}; Vorkath {V['head']['teeth_upper']} upper / {V['head']['teeth_lower']} lower tips, "
                f"mean {V['head']['teeth_mean_len_H']:.3f} H."),
  dict(id='D4', rule='Place horns as a symmetric pair swept back from the brow (40 % from the back of the head, 70 % up, at the '
       'outer quarter), with separate horn-base / brow-ridge blocks and smaller cheek spikes lower and further out.',
       evidence=f"Vorkath horns 147/149 = {vparts[147]['tris']}/{vparts[149]['tris']} tris at pos_front {vparts[147]['pos_front']}, "
                f"pos_up {vparts[147]['pos_up']}, side +-{abs(vparts[147]['pos_side']):.2f}; bases 146/148 = {vparts[146]['tris']}/"
                f"{vparts[148]['tris']}; cheek spikes 150/153 at pos_up {vparts[150]['pos_up']}, side +-{abs(vparts[153]['pos_side']):.2f}, "
                f"internal crease {vparts[153]['median_internal_crease_deg']} deg (sharper than the skull's {vparts[160]['median_internal_crease_deg']})."),
  dict(id='D5', rule='Carry the head LOW and FORWARD on a neck rising 30-45 deg: the head centroid sits at or below the body '
       'centroid, reaching ~0.39 L ahead of it. A tall vertical neck lifting the head above the body is outside every real winged quadruped.',
       evidence=f"head_lift {rng('dragon', 'head_lift')} (real); reach {rng('dragon', 'head_reach')}; neck rise {rng('dragon', 'neck_rise_deg', 0)} deg "
                f"(KBD 3, metal dragons 31, Vorkath 45). OURS Vaelgor v3 (Clearly below): lift {M['vaelgor3']['head']['head_lift']:+.2f}, rise "
                f"{M['vaelgor3']['neck']['rise_deg']:.0f} deg. Not a law for every dragon form: the seated, wingless Galvek model ({M['galvek']['head']['head_lift']:+.2f}) "
                f"and the serpentine Hueycoatl head ({M['huey']['head']['head_lift']:+.2f}) carry the head high."),
  dict(id='D6', rule='Raise the wings ABOVE the head and keep them off it: wing tips about 0.27-0.48 of the body height (Hb) above the head top, and no wing '
       'face in front of the head at front or 3/4.',
       evidence=f"wing top - head top {rng('dragon', 'wing_top_above_head_Hb')} Hb; head occluded by wings 0 % front and 3/4 on all four "
                f"references. Vaelgor v3: {M['vaelgor3']['wings']['top_above_head_Hb']:+.2f} Hb (wings below the head)."),
  dict(id='D7', rule='Make the legs heavy at the top: thigh girth about half to three-quarters of the torso girth and tapering '
       'to ~0.55-0.7 of that at the shin. Muscle mass sits in the proximal third.',
       evidence=f"thigh girth {rng('dragon', 'hind_girth_Hb', 3)} Hb = {rng('dragon', 'hind_vs_torso')} x torso; taper {rng('dragon', 'hind_taper')}; "
                f"Vaelgor v3 {A.get_metric(M['vaelgor3'], 'limb:hindleg:girth_vs_torso'):.2f} x torso (torso too heavy for its legs)."),
  dict(id='D8', rule='Taper chest to pelvis: the front third of the torso is the larger girth.',
       evidence=f"chest / pelvis girth {rng('dragon', 'chest_pelvis')} (Vorkath {V['torso']['front_back_ratio']:.2f})."),
  dict(id='D9', rule='Keep plane changes crisp: median crease ~37-41 deg; crisp (25-75 deg) ~37-39 % of edge length; hard (> 75 deg) '
       '15-19 %; the tail is the softest region.',
       evidence=f"crisp {rng('dragon', 'fold_crisp')}, hard {rng('dragon', 'fold_hard')}, median {rng('dragon', 'crease_median_deg', 1)} deg; "
                f"Vaelgor v3 median {M['vaelgor3']['folds']['ALL']['median_crease_deg']:.0f} deg, torso {M['vaelgor3']['folds']['torso']['median_crease_deg']:.0f} deg."),
  dict(id='D10', rule='Give the wing a jagged trailing edge and articulated tips: 4-10 notches deeper than 2 % H, 6-10 finger / claw tips.',
       evidence=f"scallops {rng('dragon', 'wing_scallops', 0)}, tips {rng('dragon', 'wing_tips', 0)}; Vaelgor v3 {M['vaelgor3']['wings']['scallop_notches']} / {M['vaelgor3']['wings']['finger_tips']}."),
  dict(id='D11', rule='Construct as one skin with no air slit (the W3-A P4 recipe already does this).',
       evidence=f"skins {rng('dragon', 'skins', 0)}, slit {rng('dragon', 'slit', 3)}."),
 ],
 'monster': [
  dict(id='M1', rule='Keep the head PROUD: it breaks the outline in side and 3/4 views and is barely hidden by its own body. '
       'Shoulders and arms top out BELOW the head top (wings may rise above it: Yama).',
       evidence=f"head free side {rng('monster', 'head_free_side')}, 3/4 {rng('monster', 'head_free_q34')}; head occluded at 3/4 "
                f"{rng('monster', 'head_occluded_q34', 3)}; arm top - head top {rng('monster', 'arm_top_vs_head_top_H')} Hb "
                f"(Tekton {M['tekton']['shoulder_vs_head']['arm_top_minus_head_top_H']:+.2f}, Ba-Ba {M['baba']['shoulder_vs_head']['arm_top_minus_head_top_H']:+.2f}, "
                f"Yama {M['yama']['shoulder_vs_head']['arm_top_minus_head_top_H']:+.2f}; Yama's wings top {M['yama']['wings']['top_above_head_Hb']:+.2f} Hb above the head). "
                f"OURS Kragox (Strong) {M['kragox']['shoulder_vs_head']['arm_top_minus_head_top_H']:+.2f} with claws raised and head free only "
                f"{M['kragox']['head']['head_free_side']:.2f} in side view: a Strong build outside M1, so M1 is a tendency, not a law."),
  dict(id='M2', rule='Choose the arm mass deliberately. Only Tekton has a true pillar arm (fist end as heavy as the upper arm, '
       'taper ~1.06); Yama and Ba-Ba carry the mass in huge shoulders and taper to ~0.55 at the hand. A siege brute that should '
       'read as smashing with its fists follows Tekton; a 4-armed beast repeats that choice per arm pair.',
       evidence=f"arm taper {rng('monster', 'arm_taper')} (Tekton {A.get_metric(M['tekton'], 'limb:arm:taper'):.2f}, Yama "
                f"{A.get_metric(M['yama'], 'limb:arm:taper'):.2f}, Ba-Ba {A.get_metric(M['baba'], 'limb:arm:taper'):.2f}); upper-arm girth "
                f"{rng('monster', 'arm_girth_Hb', 3)} Hb; Kragox claws {A.get_metric(M['kragox'], 'limb:arm:taper'):.2f}."),
  dict(id='M3', rule='Concentrate detail in the head: about 11-16 % of triangles at 2-3x body density.',
       evidence=f"head share {rng('monster', 'head_share')}, density {rng('monster', 'head_density')} (Tekton "
                f"{M['tekton']['budget']['HEAD_TOTAL']['density']:.1f}x)."),
  dict(id='M4', rule='Space the dorsal ridge as a few big steps, not a comb: 2-6 side-view peaks, each about 5-16 % of H proud.',
       evidence=f"peaks {rng('monster', 'dorsal_peaks', 0)}, prominence {rng('monster', 'dorsal_prominence_H', 3)} H, spacing "
                f"{rng('monster', 'dorsal_spacing_L')} L."),
  dict(id='M5', rule='Step the carapace: torso plates meet at crisp (23-36 %) and hard (8-18 %) plane changes.',
       evidence=f"torso crisp {rng('monster', 'torso_crisp')}, hard {rng('monster', 'torso_hard')}; Kragox torso crisp "
                f"{M['kragox']['folds']['torso']['crisp']:.2f}."),
  dict(id='M6', rule='No rule yet on recessed chest cores: accent faces sit recessed in some bosses (Yama 76 %, Kragox 67 %) and '
       'not in others (Tekton 34 %, Ba-Ba 35 %). Measured, not prescribed.',
       evidence='data/extract.json accents.recessed_share_of_border.'),
  dict(id='M7', rule='One or two skins; air slit at most a few percent.',
       evidence=f"skins {rng('monster', 'skins', 0)}, slit {rng('monster', 'slit', 3)}."),
 ],
 'humanoid': [
  dict(id='H1', rule='Armour belongs to ONE dominant skin: the largest skin is at least ~40 % of the surface; a few separate '
       'pieces (weapon, shield, crest) are normal, dozens are not.',
       evidence=f"skins {rng('humanoid', 'skins', 0)}, main skin {rng('humanoid', 'main_skin_share')}; Kaelith v5: "
                f"{M['kaelith5']['construction']['shells']} skins, main {M['kaelith5']['construction']['main_shell_share']:.2f}."),
  dict(id='H2', rule='Air slits are not zero in real armoured bosses but stay below ~20 % (Sol 15 %, Akkha 20 %).',
       evidence=f"slit {rng('humanoid', 'slit', 3)}; Kaelith v5 {M['kaelith5']['construction']['slit_share']:.2f}."),
  dict(id='H3', rule='Make the head unit (helm + crest) 22-32 % of the body height (Hb, weapon excluded) and keep it clear of the outline from the front.',
       evidence=f"head height {rng('humanoid', 'head_height_Hb')} Hb (Vardorvis' buried head is the exception), head free front "
                f"{rng('humanoid', 'head_free_front')}."),
  dict(id='H4', rule='Let the arm flow: shoulder -> bicep -> gauntlet with at most one girth break; arms top out about 0.1-0.3 Hb below the head top.',
       evidence=f"arm girth jumps {rng('humanoid', 'arm_girth_jumps')} (Kaelith v5 {A.get_metric(M['kaelith5'], 'limb:arm:girth_jumps'):.1f}); "
                f"arm top - head top {rng('humanoid', 'arm_top_vs_head_top_H')} Hb."),
  dict(id='H5', rule='Hold the weapon to the flank with a gap to the face: about 0.1-0.14 Hb from the head silhouette in front view; long '
       'weapons reach ~0.8-1.1 Hb. A shield over the face exists (Akkha) but is the exception.',
       evidence=f"weapon gap front {rng('humanoid', 'weapon_gap_front_H')} Hb; head hidden by weapon front {rng('humanoid', 'weapon_head_occluded_front')} "
                f"(Akkha 0.25 with the shield raised); reach {rng('humanoid', 'weapon_reach_H')} Hb."),
  dict(id='H6', rule='Open the stance: feet 0.2-0.3 Hb apart and staggered 0.2-0.47 Hb front to back.',
       evidence=f"width {rng('humanoid', 'stance_width_Hb')}, depth {rng('humanoid', 'stance_depth_Hb')}."),
  dict(id='H7', rule='Keep hard plane changes: 13-19 % of edge length above 75 deg.',
       evidence=f"hard {rng('humanoid', 'fold_hard')}, crisp {rng('humanoid', 'fold_crisp')}; Kaelith v5 hard {M['kaelith5']['folds']['ALL']['hard']:.3f}."),
  dict(id='H8', rule='Tatter capes and wings at the hem (Nex: 5 notches deeper than 1.5 % H in the back view).',
       evidence=f"Nex {M['nex']['humanoid'].get('cape_hem_notches')}, Verzik's robe {M['verzik2']['humanoid'].get('cape_hem_notches')} (a smooth robe)."),
 ],
}

for fam, cfg in FAMILY.items():
    bp = BP[fam]
    doc = dict(status='UNTESTED: no asset built from this blueprint has been judged by the owner. Ranges describe the real '
                      'references; they are not quality thresholds. Never report an asset as accepted on these numbers.',
               family=fam, for_build=cfg['build'], generated=str(datetime.date.today()), cache='revision 239 (private)',
               sources='n2_measure.py -> data/measure/*.json; n2_extract.py -> data/extract.json; regions_n2.json',
               conventions=dict(axes='x across, h up, z with the creature FACING -z (OSRS); game units after the NPC '
                                     'definition scale; pose = stand sequence frame 0',
                                H='height of the opaque form', L='z extent (body length)', f='0 rear .. 1 front',
                                tris='opaque form triangles only (translucent effect faces excluded)'),
               primary=cfg['primary'], note=cfg['note'],
               references=[dict(key=k, label=N.SUBJECTS[k]['label'], npc=N.SUBJECTS[k].get('npc'), year=N.SUBJECTS[k].get('year'),
                                tris=M[k]['tris'], role=('primary' if k == cfg['primary'] else 'range' if k in cfg['refs'] else
                                                         'construction-only' if k in cfg['wide'] else 'OURS contrast (' + N.SUBJECTS[k].get('verdict', '') + ')'))
                           for k in cfg['refs'] + cfg['wide'] + cfg['ours']],
               rules=[dict(r, status='UNTESTED') for r in RULES[fam]],
               checks=bp['checks'],
               budget=dict(total_tris=c(fam, 'tris'), regions=region_table(cfg)),
               folds_by_region=per_region(cfg, 'folds'),
               loops_estimate=dict(note='loop stations = distinct vertex rings along each region main axis (clustered at 0.8 % of its '
                                        'length, >= 4 vertices): an ESTIMATE of edge loops for station counts, not a topological count',
                                   values=loops(cfg)),
               limbs=limbs(cfg, A.LIMBS[fam]),
               segmentation=dict(auto_template_agreement={k: rnd(SEG[k]['agreement'], 3) for k in cfg['refs'] + cfg['wide'] + cfg['ours']},
                                 advice=('auto template usable for winged quadrupeds' if fam == 'dragon'
                                         else 'auto template NOT reliable for this family: give blueprint_check a region file')))
    if fam in ('dragon', 'monster'):
        doc['body_stations'] = dict(note='20 slabs along the body length over head/neck/torso/tail (no limbs, wings, weapons), '
                                         't 0 = rear tip .. 1 = front tip; centre_h, width (x span), height (h span) / H',
                                    primary=X[cfg['primary']]['body_stations'], median=median_stations(cfg['refs'], 'body_stations'),
                                    per_reference={k: X[k]['body_stations'] for k in cfg['refs'] + cfg['ours']})
    if fam in ('humanoid', 'monster'):
        doc['height_stations'] = dict(note='20 slabs up the height over head/torso/legs (no arms, weapons, capes), t 0 = ground .. '
                                           '1 = top; centre_z, width (x span), depth (z span) / H',
                                      primary=X[cfg['primary']]['height_stations'], median=median_stations(cfg['refs'], 'height_stations'),
                                      per_reference={k: X[k]['height_stations'] for k in cfg['refs'] + cfg['ours']})
    doc['head_stations'] = {k: X[k].get('head_stations') for k in cfg['refs'] + cfg['wide'] + cfg['ours'] if X[k].get('head_stations')}
    doc['accents'] = {k: X[k]['accents'] for k in cfg['refs'] + cfg['wide'] + cfg['ours']}
    if fam == 'dragon':
        doc['vorkath_skull_dissection'] = VD
        doc['vorkath_collar_dissection'] = X['vorkath']['collar_dissection']
        doc['head_summary'] = {k: {kk: rnd(M[k]['head'].get(kk), 3) for kk in ('tris', 'size_H', 'length_L', 'width_W', 'teeth_upper',
                               'teeth_lower', 'teeth_mean_len_H', 'gape_deg', 'jaw_length_head', 'mouth_negative_share', 'head_lift', 'head_reach')}
                               for k in cfg['refs'] + cfg['wide'] + cfg['ours']}
        doc['neck'] = {k: M[k].get('neck') for k in cfg['refs'] + cfg['wide'] + cfg['ours']}
        doc['wings'] = {k: M[k].get('wings') for k in cfg['refs'] + cfg['wide'] + cfg['ours'] if M[k].get('wings')}
    (HERE / cfg['file']).write_text(json.dumps(doc, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)), encoding='utf-8')
    print(cfg['file'], len(json.dumps(doc)) // 1024, 'KB')

# checks as markdown
lines = ['# Blueprint checks (generated by n2_blueprints.py). PRIVATE. UNTESTED.\n']
for fam, cfg in FAMILY.items():
    lines.append(f"\n## {fam} -> {cfg['build']}\n\n| check | metric | primary ({cfg['primary']}) | real range | " +
                 ' | '.join(cfg['ours']) + ' | why |\n|---|---|---|---|' + '---|' * len(cfg['ours']) + '---|')
    for q in BP[fam]['checks']:
        lines.append(f"| {q['id']} | `{q['metric']}` | {fr(q['primary'], 3)} | {fr(q['range'][0], 3) if q['range'] else '-'} - "
                     f"{fr(q['range'][1], 3) if q['range'] else '-'} | " + ' | '.join(fr(q['values'].get(o), 3) for o in cfg['ours']) + f" | {q['why']} |")
    lines.append('\n### Rules (UNTESTED)\n')
    for r in RULES[fam]:
        lines.append(f"- **{r['id']}** {r['rule']}  \n  *Evidence:* {r['evidence']}")
(N.DATA / 'blueprint-checks.md').write_text('\n'.join(lines), encoding='utf-8')
print('ok')
