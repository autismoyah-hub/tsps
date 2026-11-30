"""board01.py -> render/research-npc-n2-topology-blueprints/board-01-dragon-anatomy-blueprint.png.  UNTESTED content."""
import sys, pathlib, json; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import n2lib as N, n2anat as A, boardparts as T
from boardkit import font, BG, PANEL, INK, INK2, DIM, GOOD, WARN, BAD, REAL, OURS

W = 2640
BPJ = json.loads((N.HERE / 'dragon_blueprint.json').read_text())
M = {k: json.loads((N.DATA / 'measure' / f'{k}.json').read_text()) for k in N.FAMS['dragon']}
keys = N.FAMS['dragon']
parts_out = []

# ---- header
hd = Image.new('RGB', (W, 92), BG); d = ImageDraw.Draw(hd)
d.text((16, 10), 'N2 Board 01: winged-dragon anatomy & polygon blueprint  ->  Ignithrax (Pitch B)', fill=INK, font=font(30, True))
d.text((16, 52), 'Revision-239 cache, stand pose frame 0. Every rule and range is UNTESTED until the owner judges an asset built from it. '
       'Client tiles are native renders of the game\'s own painter (zoom, never upscaled); orthographic tiles are drawn at final size.',
       fill=DIM, font=font(15))
parts_out.append(hd)

# ---- A. line-up
parts_out.append(T.section(W, 'A. The references as the game draws them (3/4, stand frame 0)',
                           'Range set: Vorkath (primary), King Black Dragon, Adamant, Rune. Construction-only: Galvek (wingless model), Great Olm head (a loc), Hueycoatl head. Contrast: OURS Vaelgor v3 (owner: Clearly below).'))
tiles = []
for k in keys:
    im = T.client(k, 1700, 128, target=270, out=318)
    s = N.SUBJECTS[k]; col = OURS if s['src'] == 'ours' else REAL
    T.label(im, s['label'].replace('OURS ', 'OURS '), f"{M[k]['tris']} tris" + (f"  {s.get('verdict')}" if s['src'] == 'ours' else ''), col)
    tiles.append(im)
parts_out.append(T.row(tiles, gap=10))

# ---- B. Vorkath skull dissection
parts_out.append(T.section(W, 'B. Vorkath 8061 skull, label group by label group (518 tris of 2,881; 3.3x body density)',
                           'Native close-ups of the head + collar faces only (the rest of the body removed so the painter can frame it). Part map = cache vertex labels. Circles = tip vertices (tooth / spike tips >= 0.8 % H).'))
k = 'vorkath'; p = N.posed(k); _, fr = N.regions(k); pid = N.parts(k); F = p['F']; fp = pid[F[:, 0]]
mask = np.isin(fr, ('skull', 'jaw', 'horns')) | np.isin(fp, list(range(162, 172)))
close = [T.label(T.client_subset(k, mask, 'head', yaw, target=470, out=520), t) for yaw, t in
         ((1536, 'lit native: right profile'), (1700, 'lit native: 3/4 front'), (0, 'lit native: face-on'))]
# part map (head only) with names
hm = np.isin(fr, ('skull', 'jaw', 'horns')) & N.form_faces(k)
Fh = F[hm]; fph = fp[hm]
PCOL = {160: (70, 140, 220), 158: (60, 200, 110), 157: (170, 90, 230), 147: (240, 220, 80), 149: (240, 220, 80),
        146: (230, 150, 60), 148: (230, 150, 60), 150: (240, 90, 90), 151: (240, 90, 90), 152: (240, 90, 90),
        153: (240, 90, 90), 155: (240, 90, 90), 144: (90, 230, 230), 145: (90, 230, 230), 161: (200, 200, 200), 165: (200, 200, 200)}
rgb = np.array([PCOL.get(int(q), (120, 120, 120)) for q in fph])
H = float(np.ptp(p['V'][np.unique(F[N.form_faces(k)]), 1]))
pm = []
for v, t in (('side', 'part map: side'), ('front', 'part map: front')):
    vv = N.VIEW_DEG[v]; box = N.view_box(p['V'][np.unique(Fh)], vv)
    im, _ = N.ortho_map(p['V'], Fh, rgb, v, 470, box=box)
    im, n = T.tips_overlay(im, p['V'], Fh, v, 470, box, H)
    pm.append(T.label(im, t, f'{n} tip vertices circled'))
lg = T.legend([('160 cranium + snout + upper fangs (215)', PCOL[160]), ('158 lower jaw + lower teeth (100)', PCOL[158]),
               ('157 mouth floor / tongue (22)', PCOL[157]), ('147/149 brow horns (30/27)', PCOL[147]),
               ('146/148 horn bases, brow ridge (24/23)', PCOL[146]), ('150-155 cheek spikes (14+4+2 / 24+2)', PCOL[150]),
               ('144/145 eye + socket (2+10)', PCOL[144]), ('161/165 cheek, jaw hinge (8+8)', PCOL[161])], 470, size=13)
wire_side = T.label(T.wire(p['V'], Fh, 'side', 470), 'wire + creases: side', 'grey 8-25 deg, yellow 25-75, red > 75')
parts_out.append(T.row(close + [pm[0], pm[1]], gap=10))
rowB2 = [T.stack([lg, T.text_panel(470, [
    'How it is built (measured):',
    '- ONE welded block carries cranium, snout, brow and the UPPER fang row (part 160, 42 % of the head).',
    '- The LOWER jaw is its own label group (158) with its own tooth row, plus a mouth-floor plate (157); the jaw block spans the front 65 % of the head, so it hinges under the eye.',
    '- Horns are separate groups with separate bases; cheek spikes sit lower and further out and are the sharpest parts (internal crease 63-68 deg vs 32 for the cranium).',
    '- One skin, no air slit: every piece is welded into the head.'], size=13)], gap=6), wire_side,
    T.label(T.wire(p['V'], Fh, 'front', 470), 'wire + creases: front')]
# dissection table + head stations chart
VD = BPJ['vorkath_skull_dissection']
rows = [['part', 'name', 'tris', 'front', 'up', 'side', 'len/Lh', 'h/Lh', 'w/Lh', 'crease']]
for r in VD['parts']:
    rows.append([r['part'], r['name'][:46], r['tris'], f"{r['pos_front']:.2f}", f"{r['pos_up']:.2f}", f"{r['pos_side']:+.2f}",
                 f"{r['len_Lh']:.2f}", f"{r['height_Lh']:.2f}", f"{r['width_Lh']:.2f}", r['median_internal_crease_deg'] or '-'])
tb = T.table(rows, [52, 380, 46, 58, 50, 58, 64, 54, 54, 62], rowh=21, size=13)
tb = T.stack([T.text_panel(tb.width, ['Vorkath head parts (head length Lh = 0.38 H; front 0 = back of head .. 1 = snout tip; up 0..1; side -1..1)'], size=13), tb], gap=0)
hs = BPJ['head_stations']
ser = []
cols = {'vorkath': (120, 180, 255), 'rune': (200, 200, 200), 'adamant': (120, 220, 140), 'galvek': (240, 140, 90), 'vaelgor3': OURS}
for kk, col in cols.items():
    t = [x for x in hs.get(kk, {}).get('tables', []) if x['region'] in ('skull', 'head')]
    if not t: continue
    st = t[0]['stations']
    ser.append((N.SUBJECTS[kk]['label'].replace('OURS ', '*') + ' width', [s['t'] for s in st], [s.get('width_Lh') for s in st], col, 2))
ch1 = T.chart(ser, 560, 300, 'Skull width along the head (/ head length)', 't: back of head 0 -> snout 1', '', yr=(0, 1.2))
ser = []
for kk, col in cols.items():
    t = [x for x in hs.get(kk, {}).get('tables', []) if x['region'] in ('skull', 'head')]
    if not t: continue
    st = t[0]['stations']
    ser.append((N.SUBJECTS[kk]['label'].replace('OURS ', '*') + ' height', [s['t'] for s in st], [s.get('height_Lh') for s in st], col, 2))
ch2 = T.chart(ser, 560, 300, 'Skull height along the head (/ head length)', 't: back 0 -> snout 1', '', yr=(0, 1.2))
parts_out.append(T.row(rowB2 + [tb], gap=10))
parts_out.append(T.row([ch1, ch2, T.text_panel(W - 1140, [
    'Head stations (dragon_blueprint.json head_stations, 8 slabs, sizes / head length): Vorkath\'s skull block is widest at '
    't 0.44 (0.77 Lh, where the cheek spikes flare) and narrows to 0.20 Lh at the snout; its height falls from 0.50 to 0.24 Lh. '
    'The jaw is 0.55 Lh wide at the hinge and 0.17 Lh at the chin. '
    'KBD is left out of these two charts: its three heads make one very wide "skull".',
    'Teeth: 8 upper / 10 lower tip vertices of ~0.027 H on Vorkath; Galvek 7 / 5; no tip vertices were found on the Adamant / Rune heads.'], size=13)], gap=10))

# ---- C. whole-body Vorkath + stations + limbs
parts_out.append(T.section(W, 'C. Body construction: regions, crease wire, station table, limb girth',
                           'Regions from regions_n2.json (label rules, checked on maps). Stations: 20 slabs along the body (no wings, legs). Girth = sqrt(width x depth) of 9 slabs along each limb, proximal -> distal.'))
V, Ff, Rf, _ = T.form(k)
rgbR = np.array([N.REGION_COL.get(r, (90, 90, 90)) for r in Rf])
cl = [T.label(T.clay(V, Ff, rgbR, v, 400)[0], f'regions: {v}') for v in ('side', 'front', 'top')]
wr = T.label(T.wire(V, Ff, 'side', 800, face_rgb=rgbR * 0.55 + 40), 'wire + creases: side (region-tinted)',
             'grey 8-25 deg, yellow 25-75, red > 75. Tail softest (hard 5 %), jaw hardest (19 %)')
lgR = T.legend([(r, N.REGION_COL[r]) for r in ('skull', 'jaw', 'horns', 'neck', 'torso', 'foreleg', 'hindleg', 'wing', 'tail')], 400, cols=1)
bs = BPJ['body_stations']
ts = [r['t'] for r in bs['primary']]
ser = [('Vorkath centre h', ts, [r.get('centre_h_H') for r in bs['primary']], (120, 180, 255), 2),
       ('Vorkath section height', ts, [r.get('height_H') for r in bs['primary']], (60, 110, 230), 3),
       ('4-dragon median centre h', ts, [r.get('centre_h_H') for r in bs['median']], (200, 200, 200), 2),
       ('4-dragon median section height', ts, [r.get('height_H') for r in bs['median']], (130, 130, 130), 3),
       ('Vaelgor v3 centre h', ts, [r.get('centre_h_H') for r in bs['per_reference']['vaelgor3']], OURS, 2)]
ch3 = T.chart(ser, 860, 320, 'Body stations along the length (/ H): centre-line height and section height', 't: tail tip 0 -> snout 1', '', yr=(0, 0.9))
ser = []
lcol = {'vorkath': (120, 180, 255), 'kbd': (200, 200, 200), 'adamant': (120, 220, 140), 'vaelgor3': OURS}
xs9 = [(i + 0.5) / 9 for i in range(9)]
for kk, col in lcol.items():
    for nm, v in M[kk]['limbs'].items():
        if nm.startswith('hindleg'):
            ser.append((f"{N.SUBJECTS[kk]['label'].replace('OURS ', '*')} {nm[-1]}", xs9,
                        [None if g is None else g * M[kk]['H'] / M[kk]['Hb'] for g in v['girth_profile_H']], col, 2))
ch4 = T.chart(ser, 860, 320, 'Hind-limb girth profile (/ Hb): thigh -> foot', 'proximal 0 -> distal 1', '', yr=(0, 0.32))
txtC = T.text_panel(860, [
    'Read the station table in dragon_blueprint.json body_stations (primary = Vorkath, median = 4 winged quadrupeds): '
    'loft the neck / torso / tail cage through these centre heights and section sizes.',
    'Chest-to-pelvis: section height rises from 0.24 H at the hip (t 0.38) to 0.47 H at the shoulder (t 0.68): the chest is the big end (girth ratio 1.18-1.48).',
    'Heavy legs: the thigh slabs are 1.4-2x the shin slabs; thigh girth 0.21-0.24 Hb = 0.52-0.74 x the torso girth. Vaelgor v3 0.35 x.',
    'Vorkath\'s right forelimb is not a separate leg: the folded right wing (labels 26-51) reaches the ground on that side.'], size=13)
parts_out.append(T.row([T.stack(cl[:2], gap=8), T.stack([cl[2], lgR], gap=8), wr, T.stack([ch3, ch4, txtC], gap=8)], gap=10))

# ---- D. region maps line-up with budget
parts_out.append(T.section(W, 'D. Where every dragon spends its triangles (side view, region colours, share of opaque triangles)'))
tiles = []
for kk in keys:
    V2, F2, R2, _ = T.form(kk)
    im, _ = T.clay(V2, F2, np.array([N.REGION_COL.get(r, (90, 90, 90)) for r in R2]), 'side', 318)
    b = M[kk]['budget']
    txt = ' '.join(f"{r[:4]} {100 * b[r]['share']:.0f}" for r in ('skull', 'jaw', 'horns', 'neck', 'torso', 'foreleg', 'hindleg', 'wing', 'tail') if r in b)
    T.label(im, N.SUBJECTS[kk]['label'].replace('OURS ', '*'), None, OURS if N.SUBJECTS[kk]['src'] == 'ours' else REAL)
    bar = Image.new('RGB', (318, 58), PANEL); dd = ImageDraw.Draw(bar); x = 4
    for r in ('skull', 'jaw', 'horns', 'neck', 'torso', 'foreleg', 'hindleg', 'wing', 'tail'):
        if r in b:
            w_ = int(310 * b[r]['share']); dd.rectangle([x, 4, x + w_, 20], fill=N.REGION_COL[r]); x += w_
    dd.text((4, 24), f"head {100 * b['HEAD_TOTAL']['share']:.0f} % at {b['HEAD_TOTAL']['density']:.1f}x | {M[kk]['tris']} tris", fill=INK2, font=font(12))
    dd.text((4, 40), f"L/H {M[kk]['L_H']:.2f}, skins {M[kk]['construction']['shells']}", fill=DIM, font=font(12))
    tiles.append(T.stack([im, bar], gap=0))
parts_out.append(T.row(tiles, gap=10))

# ---- E. table + rules
parts_out.append(T.section(W, 'E. Dragon proportion & budget table (dragon_blueprint.json checks) and the rules (UNTESTED)'))
show = ['tris', 'head_share', 'head_density', 'jaw_of_head', 'neck_share', 'wing_share', 'hindleg_share', 'head_size_Hb', 'head_lift',
        'head_reach', 'teeth_upper', 'teeth_lower', 'gape_deg', 'mouth_negative', 'neck_length_Hb', 'neck_rise_deg', 'hind_girth_Hb',
        'hind_vs_torso', 'hind_taper', 'chest_pelvis', 'wing_top_above_head_Hb', 'H_over_Hb', 'wing_head_occluded_q34', 'wing_scallops',
        'wing_tips', 'fold_crisp', 'fold_hard', 'crease_median_deg', 'skins', 'slit']
ck = {c['id']: c for c in BPJ['checks']}
cols_k = ['vorkath', 'kbd', 'adamant', 'rune', 'galvek', 'huey', 'vaelgor3']
rows = [['check'] + [N.SUBJECTS[x]['label'].replace('OURS ', '*').replace(' dragon', '').replace('King Black Dragon', 'KBD').replace('The Hueycoatl (head)', 'Huey head') for x in cols_k] + ['real span']]
colours = {}
def f_(v):
    if v is None: return '-'
    return f'{v:.0f}' if isinstance(v, int) or abs(v) >= 100 else f'{v:.2f}'
for j, cid in enumerate(show, start=1):
    c = ck[cid]; rr = [cid]
    for i, x in enumerate(cols_k, start=1):
        v = c['values'].get(x); rr.append(f_(v))
        if x == 'vaelgor3' and v is not None and c['range'] and not (c['range'][0] - 1e-3 <= v <= c['range'][1] + 1e-3):
            colours[(j, i)] = BAD
    rr.append(f"{f_(c['range'][0])} to {f_(c['range'][1])}" if c['range'] else '-')
    rows.append(rr)
tb = T.table(rows, [200] + [92] * len(cols_k) + [150], rowh=21, size=13, colours=colours)
rules = T.text_panel(W - tb.width - 16, [f"{r['id']}  {r['rule']}" for r in BPJ['rules']] +
                     ['', 'Red cells: Vaelgor v3 outside the span of the four winged quadrupeds. Post-hoc contrast with one graded build: '
                          'a lead, not evidence that these numbers cause the grade.'], size=13, title='Rules D1-D11 (UNTESTED)')
parts_out.append(T.row([tb, rules], gap=16))

# ---- footer
parts_out.append(T.text_panel(W, [
    'Not measured / limits: loop counts are estimates (vertex rings along each region axis); teeth are tip vertices, so fused tooth strips count low; '
    'the gape is a hinge-angle estimate (by eye on the side close-up Vorkath opens ~15-19 deg, measured 12.7); Galvek, Olm and Huey have other body plans and are not in the ranges; '
    'regions are label rules written by looking (work/partmaps, work/regionmaps). Data: dragon_blueprint.json, data/measure/*.json, data/tables.md (PRIVATE).'], size=13))

board = T.stack(parts_out, gap=12, w=W)
out = N.RENDER / 'board-01-dragon-anatomy-blueprint.png'
board.save(out); print(out, board.size)
