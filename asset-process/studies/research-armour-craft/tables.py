"""tables.py: markdown tables from data/*.json -> data/tables.md (printed too). Private: cache-derived."""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
D = pathlib.Path(__file__).resolve().parent / 'data'
H = json.load(open(D / 'helms.json'))
P = json.load(open(D / 'pieces.json'))
I = json.load(open(D / 'items.json'))
SC = json.load(open(D / 'scale.json'))
PX = SC['300']['px_per_unit']
ORDER = ['torva', 'oathplate', 'justiciar', 'faceguard', 'serpentine', 'v5', 'inquisitor', 'masori', 'virtus', 'ancestral',
         'armadyl', 'umbralA', 'umbralB', 'umbralC', 'v4a', 'v4b', 'v4c', 'v3a', 'v2a', 'umbralA2']
out = []


def f(v, d=2):
    if v is None:
        return '-'
    if isinstance(v, bool):
        return 'y' if v else 'n'
    if isinstance(v, (int,)) and not isinstance(v, bool):
        return str(v)
    return f'{v:.{d}f}'


def table(title, cols, rows_fn, keys=ORDER, src=H):
    out.append(f'\n### {title}\n')
    out.append('| helm | grp | ' + ' | '.join(c[0] for c in cols) + ' |')
    out.append('|---|---|' + '---:|' * len(cols))
    for k in keys:
        if k not in src:
            continue
        r = src[k]
        out.append(f'| {k} | {r["group"]} | ' + ' | '.join(f(rows_fn(r, c[1]), c[2] if len(c) > 2 else 2) for c in cols) + ' |')
    # bands
    for grp in ('ACC', 'REF'):
        ks = [k for k in keys if k in src and src[k]['group'] == grp]
        vals = []
        for c in cols:
            v = [rows_fn(src[k], c[1]) for k in ks]
            v = [x for x in v if isinstance(x, (int, float)) and not isinstance(x, bool)]
            vals.append(f'{min(v):.{c[2] if len(c) > 2 else 2}f}..{max(v):.{c[2] if len(c) > 2 else 2}f}' if v else '-')
        out.append(f'| **{grp} band** | | ' + ' | '.join(vals) + ' |')


get = lambda r, k: r.get(k)
table('Envelope: size against the bare head (22 wide, 32 high 164..196, 24 deep) and stand-off from it (units)', [
    ('w/head', 'w_ratio'), ('h/head', 'h_ratio'), ('d/head', 'd_ratio'), ('hull/head', 'hull_ratio'),
    ('low', 'bbox_low', 0), ('top', 'bbox_top', 0), ('front z', 'bbox_front', 0), ('so med', 'so_med', 1), ('so p10', 'so_p10', 1),
    ('brow', 'so_brow', 1), ('temple', 'so_temple', 1), ('cheek', 'so_cheek', 1), ('crown', 'so_crown', 1), ('jaw', 'so_jaw', 1),
    ('nape', 'so_nape', 1), ('cover', 'cover')], get)
table('Visor / face construction (front, 4 px per unit; void = painted L <= 12 in |x|<=10, height 168..192)', [
    ('void u2', 'void_area', 1), ('parts', 'void_parts', 0), ('dark share of face', 'face_zone_dark'), ('top', 'void_top', 1),
    ('bottom', 'void_bottom', 1), ('slit h', 'slit_h', 1), ('slit w', 'slit_w', 1), ('framed', 'visor_framed'),
    ('recess', 'visor_recess', 1), ('rim dL', 'visor_rim_contrast', 0), ('straight', 'void_straight'), ('corners', 'void_corners', 0),
    ('glow u2', 'glow_area', 1)], get)
table(f'Signature (crest / horns / fins / wings): parts more than max(3.5, stand-off+3) outside the bare head. Widths in units; x{PX:.2f} = pixels at game zoom', [
    ('thr', 'sig_thr', 1), ('area share', 'sig_area_share'), ('parts', 'sig_components', 0), ('paired', 'sig_paired'),
    ('rise', 'rise_above_crown', 0), ('behind', 'reach_behind', 0), ('wid/head', 'wid_head'),
    ('sil share F', 'sig_sil_share_front'), ('sil share S', 'sig_sil_share_side'),
    ('width F', 'sig_width_med_front', 1), ('width S', 'sig_width_med_side', 1), ('thin<2 F', 'sig_thin_share_front'),
    ('thin<2 S', 'sig_thin_share_side'), ('solid F', 'solidity_front'), ('solid S', 'solidity_side')], get)
table('Polygon budget and folds (shell; welded two-face edges, length-weighted)', [
    ('faces', 'faces', 0), ('verts', 'verts', 0), ('flat-shaded', 'flat_shaded'), ('flat<8', 'fold_flat'), ('soft 8-30', 'fold_soft'),
    ('firm 30-50', 'fold_firm'), ('sharp>50', 'fold_sharp'), ('>45', 'fold_fold45'), ('concave<=-30', 'fold_concave'),
    ('plates', 'plates', 0), ('plates>2%', 'plates_over_2pct', 0), ('big-plate share', 'plate_big_share')], get)
pg = lambda r, k: r['paint'].get(k) if k in r['paint'] else None
table('Paint (shell; L = painted lightness 0..127; main = largest material family)', [
    ('colours', 'colours', 0), ('L min', 'L_min', 0), ('L max', 'L_max', 0), ('main p50', 'main_p50', 0), ('main span', 'main_span', 0),
    ('r(L,up)', 'main_r_up'), ('r(L,h)', 'main_r_height'), ('cavity dL', 'cavity_dL', 1), ('crease dL', 'crease_dL', 1),
    ('flat change', 'flat_change'), ('across dL', 'across_dL', 1), ('dark<=20', 'dark_share'), ('grey', 'grey_share'),
    ('accent s>=3', 'accent_share')], pg)

# ----------------------------------------------------------------------------------------- pieces
out.append('\n### Body pieces (male worn, bind; clearance = armour minus bare kit on horizontal rays, units)\n')
cols = [('faces', 'faces', 0), ('shoulder w', 'width_shoulder', 0), ('w/bare sh', 'width_ratio_shoulder'), ('overhang x>33', 'pauldron_overhang', 0),
        ('pauldron top', 'pauldron_top', 0), ('clear sh med', 'clear_shoulder_med', 1), ('clear sh p90', 'clear_shoulder_p90', 1),
        ('clear chest', 'clear_chest_med', 1), ('clear waist', 'clear_waist_med', 1), ('taper', 'waist_taper'), ('relief', 'chest_relief', 1),
        ('emblem u2', 'emblem_area', 0), ('emblem w', 'emblem_w', 0), ('emblem h', 'emblem_h', 0), ('>45', 'fold_fold45'), ('concave', 'fold_concave'),
        ('flat chg', None), ('main span', None), ('L min', None)]


def prow(r, c):
    if c[1] is None:
        p = r['paint']
        return dict(zip(['flat chg', 'main span', 'L min'], [p['flat_change'], p.get('main_span'), p['L_min']]))[c[0]]
    return r.get(c[1])


out.append('| set | ' + ' | '.join(c[0] for c in cols) + ' |'); out.append('|---|' + '---:|' * len(cols))
for k, s in P.items():
    out.append(f'| {k} | ' + ' | '.join(f(prow(s['body'], c), c[2] if len(c) > 2 else 2) for c in cols) + ' |')
out.append('\n### Leg pieces\n')
cols = [('faces', 'faces', 0), ('hips w', 'width_hips', 0), ('w/bare hips', 'width_ratio_hips'), ('clear waist', 'clear_waist_med', 1),
        ('clear hips', 'clear_hips_med', 1), ('clear hips p90', 'clear_hips_p90', 1), ('clear thigh', 'clear_thigh_med', 1),
        ('clear shin', 'clear_shin_med', 1), ('hip layers med', 'hip_layers_med', 1), ('p90', 'hip_layers_p90', 0),
        ('>45', 'fold_fold45'), ('concave', 'fold_concave'), ('flat chg', None), ('main span', None), ('L min', None)]
out.append('| set | ' + ' | '.join(c[0] for c in cols) + ' |'); out.append('|---|' + '---:|' * len(cols))
for k, s in P.items():
    out.append(f'| {k} | ' + ' | '.join(f(prow(s['legs'], c), c[2] if len(c) > 2 else 2) for c in cols) + ' |')
out.append('\n### Body/legs seam, labels and priorities\n')
out.append('| set | body low | legs top | overlap | coplanar pairs | same prio | body waist prio | legs waist prio | body prio hist | legs prio hist | body labels | legs labels |')
out.append('|---|---:|---:|---:|---:|---:|---|---|---|---|---|---|')
for k, s in P.items():
    se = s['seam']
    out.append(f"| {k} | {se['body_low']:.0f} | {se['legs_top']:.0f} | {se['legs_top'] - se['body_low']:.0f} | {se['coplanar_pairs']} | "
               f"{se['coplanar_same_prio']} | {se['body_waist_prio']} | {se['legs_waist_prio']} | {s['body']['prio']} | {s['legs']['prio']} | "
               f"{sorted(map(int, s['body']['labels']))} | {sorted(map(int, s['legs']['labels']))} |")

# ----------------------------------------------------------------------------------------- items
out.append('\n### Complete item: female, ground (inventory) model, chathead, icon fields\n')
out.append('| item | slot | female ids same | female same topology | F/M extent x,h,z | F-M centre x,h,z | inv faces / worn | inv tilt deg | inv bounds | chat ids M/F | chat/worn extent | chat/worn faces | zoom | xan,yan,zan | offset |')
out.append('|---|---|---|---|---|---|---:|---:|---|---|---|---:|---:|---|---|')
for k, r in I.items():
    cm = r.get('chat_m'); cf = r.get('chat_f')
    out.append(f"| {r['name']} {k} | {r['wear_positions']} | {f(r['f_same_ids'])} | {f(r['f_same_topology'])} | {r['f_over_m_extent']} | "
               f"{r['f_minus_m_centre']} | {r['inv_over_worn_faces']} | {r['inv']['long_axis_tilt']} | {r['inv']['lo']}..{r['inv']['hi']} | "
               f"{(cm or {}).get('ids', '-')}/{(cf or {}).get('ids', '-')} | {(cm or {}).get('over_worn_extent', '-')} | "
               f"{(cm or {}).get('face_ratio', '-')} | {r['zoom']} | {r['angles']} | {r['offset']} |")
(D / 'tables.md').write_text('\n'.join(out) + '\n')
print('\n'.join(out))
