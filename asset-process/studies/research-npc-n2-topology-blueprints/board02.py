"""board02.py -> render/research-npc-n2-topology-blueprints/board-02-monstrous-titan-blueprint.png.  UNTESTED content."""
import sys, pathlib, json; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import n2lib as N, n2anat as A, boardparts as T
from boardkit import font, BG, PANEL, INK, INK2, DIM, GOOD, WARN, BAD, REAL, OURS

W = 2640
BPJ = json.loads((N.HERE / 'monstrous_blueprint.json').read_text())
keys = N.FAMS['monster']
M = {k: json.loads((N.DATA / 'measure' / f'{k}.json').read_text()) for k in keys}
X = json.loads((N.DATA / 'extract.json').read_text())
out = []

hd = Image.new('RGB', (W, 92), BG); d = ImageDraw.Draw(hd)
d.text((16, 10), 'N2 Board 02: heavy monstrous bosses & siege-beasts  ->  Charybdon (Pitch C, four-armed siege-beast)', fill=INK, font=font(30, True))
d.text((16, 52), 'Revision-239 cache, stand pose frame 0. Every rule and range is UNTESTED. Range set: Tekton (primary for limbs), Yama, Araxxor, Ba-Ba. '
       'Construction-only: Duke Sucellus, The Leviathan (face-as-body). OURS Kragox = owner Strong (2026-11-30-h), shown beside, not in ranges.',
       fill=DIM, font=font(15))
out.append(hd)

out.append(T.section(W, 'A. The references as the game draws them (3/4, stand frame 0)'))
out.append(T.lineup(keys, meas=M))

order = ('head', 'jaw', 'torso', 'arm', 'leg', 'tail', 'wing', 'carapace', 'weapon')
out.append(T.section(W, 'B. Where they spend triangles (side view, region colours)', 'regions_n2.json; Tekton\'s glow ring and Araxxor\'s ground pool removed as "other".'))
out.append(T.row([T.region_tile(k, 'side', 318, M, order) for k in keys], gap=10))

out.append(T.section(W, 'C. Head proud, not swallowed: head silhouette vs the rest of the body',
                     'Bright red = head pixels outside the body outline; dark red = head behind / inside the body outline. Lines: head top (red), arm top (green).'))
tiles = []
for k in ('tekton', 'yama', 'baba', 'araxxor', 'kragox'):
    tiles.append(T.head_proud_tile(k, 'side', 318, M))
tiles.append(T.head_proud_tile('tekton', 'q34', 318, M)); tiles.append(T.head_proud_tile('yama', 'q34', 318, M))
out.append(T.row(tiles, gap=10))
out.append(T.text_panel(W, [
    'Measured: the head breaks the side outline on 79-83 % of its silhouette for Tekton, Yama and Ba-Ba; their bodies hide only 1-8 % of it at 3/4. '
    'Arms top out 0.11 Hb (Tekton), 0.18 Hb (Ba-Ba) and 0.03 Hb (Yama) BELOW the head top; only Yama\'s wings rise above it (+0.13 Hb). '
    'Araxxor\'s head is a low frontal mass (free 0.33 side) read through its legs. OURS Kragox (Strong): free 0.11 side, 0.43 at 3/4, raised claws +0.06: '
    'a Strong build that does NOT follow M1 in side view, so M1 is a tendency, not a law.'], size=14))

out.append(T.section(W, 'D. Pillar arms and fists: girth along the arm, and the crease wire that makes the plates read',
                     'Girth / Hb in 9 slabs from shoulder (0) to hand (1); both arms where present. Wire: grey 8-25 deg, yellow 25-75, red > 75.'))
ser = []
cols = {'tekton': (120, 180, 255), 'yama': (240, 120, 90), 'baba': (120, 220, 140), 'kragox': OURS}
xs9 = [(i + 0.5) / 9 for i in range(9)]
for k, col in cols.items():
    for nm, v in M[k]['limbs'].items():
        if nm.startswith('arm'):
            ser.append((f"{N.SUBJECTS[k]['label'].replace('OURS ', '*')} {nm[-1]}", xs9,
                        [None if g is None else g * M[k]['H'] / M[k]['Hb'] for g in v['girth_profile_H']], col, 2))
ch = T.chart(ser, 760, 360, 'Arm girth profile (/ Hb): shoulder -> fist', 'proximal 0 -> distal 1', '', yr=(0, 0.42))
wires = []
for k, v in (('tekton', 'front'), ('yama', 'q34'), ('kragox', 'q34')):
    V, F, R, _ = T.form(k)
    rgb = np.array([N.REGION_COL.get(r, (90, 90, 90)) for r in R]) * 0.55 + 40
    wires.append(T.label(T.wire(V, F, v, 560, face_rgb=rgb), f"{N.SUBJECTS[k]['label'].replace('OURS ', '*')}: wire + creases ({v})",
                         f"torso crisp {M[k]['folds'].get('torso', {}).get('crisp', 0):.2f}, hard {M[k]['folds'].get('torso', {}).get('hard', 0):.2f}"))
out.append(T.row([T.stack([ch, T.text_panel(760, [
    'Only Tekton is a pillar: forearm-fist girth equal to the upper arm (taper 1.06).',
    'Yama (0.55) and Ba-Ba (0.57) put the mass in huge shoulders and taper to the hand. Kragox (Strong) 1.95: the claw is the heaviest part.',
    'Upper-arm girth 0.12-0.22 Hb; arm girth 0.35-0.74 x the torso girth.'], size=13)], gap=8)] + wires, gap=10))

out.append(T.section(W, 'E. Dorsal ridge spacing (side silhouette of neck / torso / tail / carapace, peaks with prominence >= 1.5 % H circled)',
                     'Meaningful for horizontal bodies (Araxxor, Ba-Ba, Kragox). For upright Tekton and Yama the top contour is the shoulder / crest line, not a spine ridge.'))
out.append(T.row([T.dorsal_tile(k, 318, M) for k in keys], gap=10))

out.append(T.section(W, 'F. Height stations and accents: what a builder can loft from (monstrous_blueprint.json height_stations / body_stations)'))
hs = BPJ['height_stations']; ts = [r['t'] for r in hs['primary']]
ser = [('Tekton width', ts, [r.get('width_H') for r in hs['primary']], (120, 180, 255), 2),
       ('Tekton depth', ts, [r.get('depth_H') for r in hs['primary']], (60, 110, 230), 3),
       ('median width', ts, [r.get('width_H') for r in hs['median']], (200, 200, 200), 2),
       ('median depth', ts, [r.get('depth_H') for r in hs['median']], (130, 130, 130), 3),
       ('Kragox width', ts, [r.get('width_H') for r in hs['per_reference']['kragox']], OURS, 2)]
ch2 = T.chart(ser, 860, 340, 'Height stations (/ H): body width and depth, ground 0 -> top 1 (no arms / weapons)', 't', '', yr=(0, 1.6))
rows = [['boss', 'accent area', 'where (largest)', 'recessed share']]
for k in keys:
    ac = X[k]['accents']
    where = ', '.join(f'{r} {v:.0%}' for r, v in sorted(ac.get('accent_regions', {}).items(), key=lambda t: -t[1])[:2])
    rows.append([N.SUBJECTS[k]['label'].replace('OURS ', '*'), f"{ac['accent_area_share']:.0%}", where,
                 f"{ac.get('recessed_share_of_border', 0):.0%}" if 'recessed_share_of_border' in ac else '-'])
tb = T.table(rows, [180, 110, 260, 130], rowh=22, size=13)
acc = T.stack([tb, T.text_panel(tb.width, [
    'Accents = faces at least 30 lightness steps above the body median (or saturated and 12 above). Recessed = the non-accent neighbours stand > 0.5 u in front of the accent face. '
    'Yama 76 % and Kragox 67 % recessed, Tekton 34 %, Ba-Ba 35 %: no rule (M6). The "chest furnace" question is answered per boss, not by a law.'], size=13)], gap=4)
out.append(T.row([ch2, acc], gap=14))

out.append(T.section(W, 'G. Monstrous proportion & budget table (monstrous_blueprint.json checks) and the rules (UNTESTED)'))
show = ['tris', 'head_share', 'head_density', 'arm_share', 'leg_share', 'torso_share', 'head_size_Hb', 'head_free_q34', 'head_free_side',
        'head_occluded_q34', 'arm_top_vs_head_top_H', 'arm_girth_Hb', 'arm_dist_girth_Hb', 'arm_taper', 'arm_vs_torso', 'leg_girth_Hb',
        'dorsal_peaks', 'dorsal_spacing_L', 'dorsal_prominence_H', 'torso_crisp', 'torso_hard', 'fold_crisp', 'fold_hard', 'spikes', 'skins', 'slit']
ck = {c['id']: c for c in BPJ['checks']}
cols_k = ['tekton', 'yama', 'araxxor', 'baba', 'duke', 'leviathan', 'kragox']
rows = [['check'] + [N.SUBJECTS[x]['label'].replace('OURS ', '*').replace('The ', '').replace('Duke Sucellus', 'Duke') for x in cols_k] + ['real span (4)']]
colours = {}
def f_(v):
    if v is None: return '-'
    return f'{v:.0f}' if isinstance(v, int) or abs(v) >= 100 else f'{v:.2f}'
for j, cid in enumerate(show, start=1):
    c = ck[cid]; rr = [cid]
    for i, x in enumerate(cols_k, start=1):
        v = c['values'].get(x); rr.append(f_(v))
        if x == 'kragox' and v is not None and c['range'] and not (c['range'][0] - 1e-3 <= v <= c['range'][1] + 1e-3):
            colours[(j, i)] = WARN
    rr.append(f"{f_(c['range'][0])} to {f_(c['range'][1])}" if c['range'] else '-')
    rows.append(rr)
tb = T.table(rows, [210] + [92] * len(cols_k) + [150], rowh=21, size=13, colours=colours)
rules = T.text_panel(W - tb.width - 16, [f"{r['id']}  {r['rule']}" for r in BPJ['rules']] +
                     ['', 'Amber cells: OURS Kragox (owner Strong) outside the four-boss span: being outside the span did not stop a Strong grade. '
                          'Charybdon\'s own measurement is on board 04.'], size=13, title='Rules M1-M7 (UNTESTED)')
out.append(T.row([tb, rules], gap=16))
out.append(T.text_panel(W, [
    'Limits: four range bosses is a small sample of very different body plans; arm metrics exist for three of them (Araxxor has legs only). '
    'Regions are label / bone-subtree rules (regions_n2.json, Yama from research-boss-anatomy). Loop counts are estimates. Data: monstrous_blueprint.json, data/measure, data/extract.json (PRIVATE).'], size=13))
board = T.stack(out, gap=12, w=W)
p = N.RENDER / 'board-02-monstrous-titan-blueprint.png'; board.save(p); print(p, board.size)
