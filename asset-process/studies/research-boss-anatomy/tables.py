"""Markdown tables from data/regions.json and data/proportions.json (the numbers quoted in ANATOMY.md).
usage: tables.py > data/tables.md"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import *

R = json.loads((DATA / 'regions.json').read_text()); P = json.loads((DATA / 'proportions.json').read_text())
A = [k for k in BOSSES if BOSSES[k]['fam'] == 'A']; Bk = [k for k in BOSSES if BOSSES[k]['fam'] == 'B']; O = list(OURS)
BODY = ['head', 'torso', 'arms', 'legs', 'props']
def f(x, d=2):
    if x is None: return '-'
    if isinstance(x, (int, np.integer)): return str(x)
    return f'{x:.{d}f}'
def pct(x): return '-' if x is None else f'{100 * x:.0f}'
def name(k): return BOSSES[k]['name'] if k in BOSSES else OURS[k]['name']
def med(keys, fn):
    v = [fn(k) for k in keys]; v = [x for x in v if x is not None]
    return float(np.median(v)) if v else None
def rng(keys, fn):
    v = [fn(k) for k in keys]; v = [x for x in v if x is not None]
    return (min(v), max(v)) if v else (None, None)

out = []
def table(title, cols, rows):
    out.append(f'\n### {title}\n'); out.append('| ' + ' | '.join(cols) + ' |'); out.append('|' + '---|' * len(cols))
    for r in rows: out.append('| ' + ' | '.join(r) + ' |')

groups = [('A', A), ('B', Bk), ('ours', O)]
# T1 budget: share of ALL drawn faces
rows = []
for g, ks in groups:
    for k in ks:
        r = R[k]; rg = r['regions']
        rows.append([name(k), g, str(r['faces_drawn'])] + [pct(rg[x]['face_share_all']) for x in REGIONS])
    rows.append([f'**median {g}**', g, f(med(ks, lambda k: R[k]['faces_drawn']), 0)] + [pct(med(ks, lambda k, x=x: R[k]['regions'][x]['face_share_all'])) for x in REGIONS])
table('T1. Where the faces go: % of all drawn faces by region (translucent faces counted as vfx)', ['boss', 'fam', 'drawn faces'] + REGIONS, rows)
# T2 body budget: share of opaque body faces and density
rows = []
for g, ks in groups:
    for k in ks:
        rg = R[k]['regions']
        rows.append([name(k), g] + [f"{pct(rg[x].get('face_share_body'))} / {pct(rg[x].get('area_share_body'))} / {f(rg[x].get('density'))}" if rg[x]['faces'] else '-' for x in BODY])
    rows.append([f'**median {g}**', g] + [f"{pct(med(ks, lambda k, x=x: R[k]['regions'][x].get('face_share_body') if R[k]['regions'][x]['faces'] else None))} / {pct(med(ks, lambda k, x=x: R[k]['regions'][x].get('area_share_body') if R[k]['regions'][x]['faces'] else None))} / {f(med(ks, lambda k, x=x: R[k]['regions'][x].get('density')))}" for x in BODY])
table('T2. The body budget (opaque body faces only): face % / surface % / density (face share over surface share; >1 = finer than average)', ['boss', 'fam'] + BODY, rows)
# T3 surface split per region: median face size and folds
rows = []
for g, ks in groups:
    for k in ks:
        rg = R[k]['regions']
        rows.append([name(k), g] + [f"{f(rg[x].get('face_area_med_e4'), 1)} · {f(rg[x].get('aspect_med'), 2)} · {f(rg[x].get('fold_med'), 0)}°" if rg[x]['faces'] else '-' for x in BODY])
    rows.append([f'**median {g}**', g] + [f"{f(med(ks, lambda k, x=x: R[k]['regions'][x].get('face_area_med_e4')), 1)} · {f(med(ks, lambda k, x=x: R[k]['regions'][x].get('aspect_med')), 2)} · {f(med(ks, lambda k, x=x: R[k]['regions'][x].get('fold_med')), 0)}°" for x in BODY])
table('T3. How each region is split: median face (ten-thousandths of the body surface) · median triangle aspect (1 = equilateral) · median fold', ['boss', 'fam'] + BODY, rows)
rows = []
for g, ks in groups:
    for k in ks:
        rg = R[k]['regions']
        rows.append([name(k), g] + [f"{pct(rg[x].get('fold_smooth_lt30'))}/{pct(rg[x].get('fold_firm_30_50'))}/{pct(rg[x].get('fold_hard_ge50'))} c{f(100 * rg[x]['concave30_same_paint'], 1) if rg[x].get('concave30_same_paint') is not None else '-'}" if rg[x]['faces'] else '-' for x in BODY])
    rows.append([f'**median {g}**', g] + [f"{pct(med(ks, lambda k, x=x: R[k]['regions'][x].get('fold_smooth_lt30')))}/{pct(med(ks, lambda k, x=x: R[k]['regions'][x].get('fold_firm_30_50')))}/{pct(med(ks, lambda k, x=x: R[k]['regions'][x].get('fold_hard_ge50')))} c{f(100 * (med(ks, lambda k, x=x: R[k]['regions'][x].get('concave30_same_paint')) or 0), 1)}" for x in BODY])
table('T4. Edge length inside each region by fold: % smooth (<30°) / firm (30-50°) / hard (≥50°), and c = % concave ≥30° inside one paint', ['boss', 'fam'] + BODY, rows)
# T5 joints between regions
pairs = ['head|torso', 'arms|torso', 'legs|torso', 'arms|props', 'head|props', 'props|torso', 'arms|legs', 'head|arms']
rows = []
for g, ks in groups:
    for k in ks:
        j = R[k]['region_joints']
        rows.append([name(k), g] + [f"{j[p]['ring_vertices']} v · {f(j[p]['fold_med'], 0)}° · p{pct(j[p]['paint_change_share'])}" if p in j else '-' for p in pairs])
table('T5. Where regions meet (welded seams only): vertices on the seam · median fold across it · p = % of seam length that is also a paint change', ['boss', 'fam'] + pairs, rows)
# T6 rings
rows = []
for g, ks in groups:
    for k in ks:
        rr = R[k]['rings']
        rows.append([name(k), g] + [f"{f(rr[x]['mid_part_ring_med'], 0)} → {f(rr[x]['joint_ring_med'], 0)} ({rr[x]['joints']})" if x in rr and rr[x]['mid_part_ring_med'] is not None else '-' for x in ('head', 'torso', 'arms', 'legs')])
table('T6. Cross-section rings: median edges crossing a part at its middle → median vertices on the joint between two parts (number of joints)', ['boss', 'fam', 'head', 'torso', 'arms', 'legs'], rows)
# T7 shells and pieces
rows = []
for g, ks in groups:
    for k in ks:
        r = R[k]; pc = r['pieces']
        rows.append([name(k), g, str(r['shells']), pct(r['largest_shell_share']), str(pc['count']), str(pc['faces']), f(pc['gap_med_units'], 1), pct(pc['same_part_share_med']), pct(pc['open_share_med']),
                     ', '.join(f'{a}:{b}' for a, b in sorted(pc['faces_by_region'].items()) if b)])
table('T7. One skin and the pieces laid on it (opaque body): shells · % faces in the largest · separate pieces (4+ faces) · their faces · median gap to the skin (units) · % of piece vertices on the same part as the skin under them · % open edges · piece faces by region', ['boss', 'fam', 'shells', 'largest %', 'pieces', 'piece faces', 'gap', 'same part %', 'open %', 'by region'], rows)
# T8 marks
rows = []
for g, ks in groups:
    for k in ks:
        mk = R[k]['marks']
        rows.append([name(k), g, str(mk['count']), pct(mk['under_2px_share']), f(mk['med_px'], 1)])
table('T8. Small contrasting paint islands (marks) on the body: count · % smaller than 2 px at game size (0.445 px per unit at the definition scale) · median size in game px', ['boss', 'fam', 'marks', '<2 px %', 'median px'], rows)
# T9 proportions
rows = []
for g, ks in groups:
    for k in ks:
        p = P[k]; fr = p['front']; fn = p['front_noprops']; sd = p['side']
        rows.append([name(k), g, p['posed'], f(fn['h_over_w']), f(fn.get('shoulder_px_over_height')), f(fn.get('taper_shoulder_over_waist')), f(fn.get('shoulder_over_hip')),
                     f(fr.get('head_height_share')), f(fr.get('props_height_share')) if fr.get('props_height_share') else '-',
                     f(fr['base_over_max_width']), f(fr['solidity']), f(sd['solidity']), f"{fr['notches_over_4pct']}/{sd['notches_over_4pct']}", f(p['rest_lowest_height_over_body'])])
    rows.append([f'**median {g}**', g, ''] + [f(med(ks, fn_)) for fn_ in (
        lambda k: P[k]['front_noprops']['h_over_w'], lambda k: P[k]['front_noprops'].get('shoulder_px_over_height'), lambda k: P[k]['front_noprops'].get('taper_shoulder_over_waist'),
        lambda k: P[k]['front_noprops'].get('shoulder_over_hip'), lambda k: P[k]['front'].get('head_height_share'), lambda k: P[k]['front'].get('props_height_share'),
        lambda k: P[k]['front']['base_over_max_width'], lambda k: P[k]['front']['solidity'], lambda k: P[k]['side']['solidity'])] + ['', ''])
table('T9. Proportions in the stand pose (front view, pitch 0; props hidden for the first four): height/width · shoulder span/height · shoulder/waist · shoulder/hip · head height share · props height share · base width/max width · solidity front · side · notches front/side (concavities deeper than 4% of height) · rest lowest point (fraction of body height above the tile; negative = below)', ['boss', 'fam', 'pose', 'H/W', 'shoulder/H', 'sh/waist', 'sh/hip', 'head h', 'props h', 'base/max w', 'solid F', 'solid S', 'notches', 'clearance'], rows)
# T10 outline ownership
rows = []
for g, ks in groups:
    for k in ks:
        p = P[k]
        rows.append([name(k), g] + [pct(p['front']['outline_owner'].get(x)) + '/' + pct(p['side']['outline_owner'].get(x)) if (p['front']['outline_owner'].get(x) or p['side']['outline_owner'].get(x)) else '-' for x in BODY])
table('T10. Who draws the silhouette: % of the outline pixels owned by each region, front/side, stand pose', ['boss', 'fam'] + BODY, rows)
# T11 yaws
rows = []
for g, ks in groups:
    for k in ks:
        p = P[k]; ys = p['yaws']
        rows.append([name(k), g, f(p['game_px_min_over_max']), pct(p['head_visible_min']), pct(max(y['head_visible_share'] for y in ys)),
                     f"{f(p['solidity_yaw_range'][0])}-{f(p['solidity_yaw_range'][1])}", str(int(np.median([y['game_px'] for y in ys])))])
table('T11. Reading from every yaw (game camera pitch 192, eight yaws, 1x): smallest/largest silhouette area · head share of the figure, worst/best yaw · solidity range · median silhouette size in game pixels', ['boss', 'fam', 'area min/max', 'head % worst', 'head % best', 'solidity', 'game px'], rows)
(DATA / 'tables.md').write_text('\n'.join(out) + '\n', encoding='utf-8')
