"""board03.py -> render/research-npc-n2-topology-blueprints/board-03-humanoid-boss-blueprint.png.  UNTESTED content."""
import sys, pathlib, json; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import n2lib as N, n2anat as A, boardparts as T
from boardkit import font, BG, PANEL, INK, INK2, DIM, GOOD, WARN, BAD, REAL, OURS

W = 2640
BPJ = json.loads((N.HERE / 'humanoid_blueprint.json').read_text())
keys = N.FAMS['humanoid']
M = {k: json.loads((N.DATA / 'measure' / f'{k}.json').read_text()) for k in keys}
out = []
hd = Image.new('RGB', (W, 92), BG); d = ImageDraw.Draw(hd)
d.text((16, 10), 'N2 Board 03: armoured humanoid bosses  ->  Valkyrion (Pitch A, knight-monarch)', fill=INK, font=font(30, True))
d.text((16, 52), 'Revision-239 cache, stand pose frame 0. Every rule and range is UNTESTED. Range set: Sol Heredit (primary), Vardorvis, Verzik P2, Nex, Branda, Akkha. '
       'Contrast: OURS Kaelith v5 (owner: Clearly below, 2026-11-30-k).', fill=DIM, font=font(15))
out.append(hd)
out.append(T.section(W, 'A. The references as the game draws them (3/4, stand frame 0)', 'Verzik P2 hangs from its ceiling rig; the chains and ring are excluded from every measure ("other").'))
out.append(T.lineup(keys, meas=M))

out.append(T.section(W, 'B. One dominant skin: every connected skin in its own colour (largest = blue, then orange, green, ...; white = beyond the 10th)',
                     'Skins = connected pieces after welding by position, counted when >= 0.2 % of the surface. Air slit = surface hovering 1.5 u to 2.5 % H from another skin without touching.'))
out.append(T.row([T.skin_tile(k, 'front', 318, M) for k in keys], gap=10))
out.append(T.text_panel(W, [
    'Real armoured bosses: 1-9 skins; the largest skin is 40-100 % of the surface (Branda 40 %, Akkha 49 %, Sol 72 %, Vardorvis / Verzik / Nex 100 %). '
    'Air slits are NOT zero in real armour: Sol 15 %, Akkha 20 % (plates over a body), the others 0-4 %. Kaelith v5: 74 skins, largest 8 %, slit 36 %: '
    'its armour is a scatter of loose plates, which is the construction fault W3-A found; P4 (welded plates on one cage) is the fix to test.'], size=14))

out.append(T.section(W, 'C. Weapon and face: front and 3/4 silhouettes (head red, weapon white, overlap amber, cape brown)',
                     'gap = smallest 2D distance from the weapon silhouette to the head silhouette / Hb; hidden = share of the head\'s own pixels whose nearest face is the weapon.'))
tiles = []
for k in ('sol', 'vardorvis', 'branda', 'akkha', 'kaelith5'):
    tiles.append(T.weapon_tile(k, 'front', 318, M))
tiles.append(T.weapon_tile('akkha', 'q34', 318, M)); tiles.append(T.weapon_tile('sol', 'q34', 318, M))
out.append(T.row(tiles, gap=10))

out.append(T.section(W, 'D. Arm flow and plate seating: girth from shoulder to hand, crease wires, and Sol\'s upper body at native resolution',
                     'Girth / Hb in 9 slabs from shoulder (0) to hand (1). Wire: grey 8-25 deg, yellow 25-75, red > 75 deg; region-tinted.'))
ser = []
cols = {'sol': (120, 180, 255), 'branda': (240, 140, 90), 'akkha': (120, 220, 140), 'nex': (200, 200, 200), 'kaelith5': OURS}
xs9 = [(i + 0.5) / 9 for i in range(9)]
for k, col in cols.items():
    for nm, v in M[k]['limbs'].items():
        if nm.startswith('arm'):
            ser.append((f"{N.SUBJECTS[k]['label'].replace('OURS ', '*')} {nm[-1]}", xs9,
                        [None if g is None else g * M[k]['H'] / M[k]['Hb'] for g in v['girth_profile_H']], col, 2))
ch = T.chart(ser, 700, 360, 'Arm girth profile (/ Hb): shoulder -> hand', 'proximal 0 -> distal 1', '', yr=(0, 0.2))
txt = T.text_panel(700, [
    'Girth jumps (adjacent slabs > 35 % apart) per arm: real 0.5-1.5, Kaelith v5 2.0. Real arms change girth in one or two steps '
    '(pauldron -> upper arm, or forearm -> gauntlet); Kaelith\'s steps are where loose plates start and stop.',
    'Hard edges (> 75 deg): real 13-19 % of edge length, Kaelith v5 6.7 %: its plates are bevelled soft.'], size=13)
wires = []
for k in ('sol', 'kaelith5'):
    V, F, R, _ = T.form(k)
    rgb = np.array([N.REGION_COL.get(r, (90, 90, 90)) for r in R]) * 0.55 + 40
    wires.append(T.label(T.wire(V, F, 'front', 560, face_rgb=rgb), f"{N.SUBJECTS[k]['label'].replace('OURS ', '*')}: wire + creases (front)",
                         f"hard {M[k]['folds']['ALL']['hard']:.3f}, crisp {M[k]['folds']['ALL']['crisp']:.2f}, skins {M[k]['construction']['shells']}"))
k = 'sol'; _, fr = N.regions(k)
mask = np.isin(fr, ('head', 'torso', 'arm')) & N.form_faces(k)
sol_close = T.label(T.client_subset(k, mask, 'upper', 1700, target=500, out=560), 'Sol: head + torso + arms, lit native 3/4',
                    'weapon, shield and legs removed so the painter frames the upper body')
out.append(T.row([T.stack([ch, txt], gap=8)] + wires + [sol_close], gap=10))

out.append(T.section(W, 'E. Height stations a builder can loft from (humanoid_blueprint.json height_stations) and the stance'))
hs = BPJ['height_stations']; ts = [r['t'] for r in hs['primary']]
ser = [('Sol width', ts, [r.get('width_H') for r in hs['primary']], (120, 180, 255), 2),
       ('Sol depth', ts, [r.get('depth_H') for r in hs['primary']], (60, 110, 230), 3),
       ('6-boss median width', ts, [r.get('width_H') for r in hs['median']], (200, 200, 200), 2),
       ('6-boss median depth', ts, [r.get('depth_H') for r in hs['median']], (130, 130, 130), 3),
       ('Kaelith v5 width', ts, [r.get('width_H') for r in hs['per_reference']['kaelith5']], OURS, 2)]
ch2 = T.chart(ser, 900, 340, 'Height stations (/ H): body width and depth, ground 0 -> top 1 (head, torso, legs; no arms, weapon, cape)', 't', '', yr=(0, 0.8))
st = T.text_panel(W - 900 - 10, [
    'Stance (feet slabs below 12 % of Hb): width 0.21-0.32 Hb, front-to-back stagger 0.19-0.47 Hb. Sol 0.21 / 0.42: a narrow but deep, walking stance.',
    'Head unit 0.22-0.32 Hb tall (Sol 0.32 with the crest) except Vardorvis, whose head is buried in its own growths (0.06).',
    'Shoulder span 0.34-0.54 Hb (Vardorvis aside: its arm region is one thin limb, 0.06; Kaelith v5 0.47 inside). Arms top out 0.10-0.34 Hb below the head top.',
    'Kaelith v5 sits inside most proportion spans; it is outside on construction (skins, main skin, slit), hard edges and arm girth jumps. '
    'Proportion was not its problem; construction was (W3-A said the same).'], size=14)
out.append(T.row([ch2, st], gap=10))

out.append(T.section(W, 'F. Humanoid proportion & budget table (humanoid_blueprint.json checks) and the rules (UNTESTED)'))
show = ['tris', 'head_share', 'head_density', 'torso_share', 'arm_share', 'leg_share', 'weapon_share', 'head_height_Hb', 'head_free_front',
        'head_occluded_q34', 'shoulder_span_Hb', 'stance_width_Hb', 'stance_depth_Hb', 'arm_top_vs_head_top_H', 'arm_girth_Hb', 'arm_taper',
        'arm_girth_jumps', 'leg_girth_Hb', 'weapon_gap_front_H', 'weapon_head_occluded_front', 'weapon_head_occluded_q34', 'weapon_reach_H',
        'fold_crisp', 'fold_hard', 'skins', 'main_skin_share', 'slit']
ck = {c['id']: c for c in BPJ['checks']}
cols_k = keys
rows = [['check'] + [N.SUBJECTS[x]['label'].replace('OURS ', '*').replace('Sol Heredit', 'Sol') for x in cols_k] + ['real span (6)']]
colours = {}
def f_(v):
    if v is None: return '-'
    return f'{v:.0f}' if isinstance(v, int) or abs(v) >= 100 else f'{v:.2f}'
for j, cid in enumerate(show, start=1):
    c = ck[cid]; rr = [cid]
    for i, x in enumerate(cols_k, start=1):
        v = c['values'].get(x); rr.append(f_(v))
        if x == 'kaelith5' and v is not None and c['range'] and not (c['range'][0] - 1e-3 <= v <= c['range'][1] + 1e-3):
            colours[(j, i)] = BAD
    rr.append(f"{f_(c['range'][0])} to {f_(c['range'][1])}" if c['range'] else '-')
    rows.append(rr)
tb = T.table(rows, [220] + [92] * len(cols_k) + [150], rowh=21, size=13, colours=colours)
rules = T.text_panel(W - tb.width - 16, [f"{r['id']}  {r['rule']}" for r in BPJ['rules']] +
                     ['', 'Red cells: Kaelith v5 outside the six-boss span. Post-hoc contrast with one graded build.'], size=13, title='Rules H1-H8 (UNTESTED)')
out.append(T.row([tb, rules], gap=16))
out.append(T.text_panel(W, [
    'Limits: weighted rigs (Sol, Vardorvis, Akkha) are posed by bmlib\'s float port of the client skinning; Verzik P2 hangs and has no feet (stance n/a). '
    'Regions are label / bone-subtree rules (regions_n2.json; Sol, Vardorvis, Akkha, Branda from research-boss-anatomy). Capes: only Nex (loincloth) and Verzik (robe) have one. '
    'Data: humanoid_blueprint.json, data/measure (PRIVATE).'], size=13))
board = T.stack(out, gap=12, w=W)
p = N.RENDER / 'board-03-humanoid-boss-blueprint.png'; board.save(p); print(p, board.size)
