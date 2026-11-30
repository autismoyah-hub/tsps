"""board01.py: board-01-real-boss-surface-autopsy.png (Study 1).  Reads data/census.json.  UNTESTED."""
import json, math, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import n4lib as N
from n4board import Board, OURS_C, INK, DIM

D = json.loads((N.DATA / 'census.json').read_text())
S = D['subjects']; H = D['headers']
KF = json.loads((N.DATA / 'raw-checks.json').read_text())['kragox_flat']
REAL = [k for k in S if S[k]['group'] == 'real']
for k, a in S.items():
    a['_group'] = a['group']; a['_verdict'] = a['verdict']; a['_short'] = a['label'].split(',')[0].split(' (')[0]
    for kk, vv in a['image_hero'].items():
        a['img_' + kk] = vv
    a['split_vert_pct'] = 100 * a['split_vert_share']


def med(key, keys=REAL):
    v = [S[k][key] for k in keys if S[k].get(key) is not None and not (isinstance(S[k][key], float) and math.isnan(S[k][key]))]
    return float(np.median(v)), float(np.percentile(v, 25)), float(np.percentile(v, 75)), len(v)


def finish_colours(key):
    m = N.client_mesh(key); fc = N.face_classes(m)
    c = np.full(len(m['F']), N.MAPC['base'])
    for k in ('dead', 'crevice', 'strip', 'flat'):
        c[fc[k]] = N.MAPC[k]
    return c, fc


b = Board(2760)
b.h1('N4 · Board 01 — Real boss surface autopsy: how 24 Jagex bosses get a crisp, non-matte finish, and where ours differ')
b.text('Every rule here is UNTESTED until the owner judges an asset built from it. Pictures: the game\'s own NPC painter '
       '(asset_npc, revision-239 cache, stand frame 0), drawn natively (largest side 400 px), never enlarged. Measures: the '
       'client\'s own assembled rest mesh (single-model NPC kept as stored; multi-model NPC welded by Model::combine) and a '
       'port of model_light.rs. All shares are of OPAQUE area (alpha-254 "shift" shells and translucent faces counted '
       'separately). Real band = 15 study bosses + 9 more (24).', 22, color=DIM)

b.h2('A. Lit (3/4 hero) and finish map — grey: smooth surface · blue: touches a concave >= 35° crevice · cyan: narrow '
     '<= 3 u bevel strip · orange: flat-shaded (render type 1) · red: painted L <= 12 ("dead" black)')
keys = N.STUDY + N.OURS3
for g in range(0, len(keys), 6):
    grp = keys[g:g + 6]
    items = []
    for k in grp:
        a = S[k]; col = INK if a['group'] == 'real' else OURS_C.get(a['verdict'], INK)
        items.append((N.tile(k, 1750, 110, target=400, out=440),
                      [f"{a['label'][:30]}" + ('' if a['group'] == 'real' else f"  [{a['verdict']}]"),
                       f"{a['models']} model{'s' if a['models'] > 1 else ''} ({'welded' if a['models'] > 1 else 'kept as stored'}) · amb {a['ambient']} con {a['contrast_stored']}"], col))
    b.grid(items, 6, (440, 440), label_h=56)
    items = []
    for k in grp:
        a = S[k]; c, fc = finish_colours(k)
        items.append((N.map_tile(k, c, yaw=1750, pitch=110, target=400, out=440),
                      [f"split {a['split_verts']} · flat {a['flat_area_share']:.1%} · strip {a['bevel_strip_area_share']:.1%}",
                       f"crevice {a['concave35_len_share']:.3f} · dead {a['dark_dead12_share']:.0%} · dark-S {a['S_dark']:.1f}"], DIM))
    b.grid(items, 6, (440, 440), label_h=56)

b.h2('B. Measured against the 24 real bosses (grey dots, white tick = real median; triangles = ours, coloured by owner verdict)')
MET = [('split_vert_pct', 'Surviving split vertices (% of used vertices)', 0, 2, '{:.1f}'),
       ('flat_area_share', 'Flat-shaded faces (share of opaque area)', 0, 0.45, '{:.2f}'),
       ('ambient', 'NPC header ambient (as stored)', 0, 40, '{:.0f}'),
       ('contrast_stored', 'NPC header contrast (as stored; the client x5, it DIVIDES the light)', 0, 100, '{:.0f}'),
       ('bevel_strip_area_share', 'Narrow <= 3 u bevel strips (area share)', 0, 0.1, '{:.3f}'),
       ('concave35_len_share', 'Concave >= 35° crevice edges (length share)', 0, 0.2, '{:.3f}'),
       ('dark_dead12_share', 'Painted L <= 12 "dead black" (area share)', 0, 0.6, '{:.2f}'),
       ('S_dark', 'Saturation of dark paint (L <= 25, area mean, 0..7)', 0, 5, '{:.1f}'),
       ('wm_corr_up', 'Painted L vs up-facing, within material (baked top light)', -0.3, 0.5, '{:.2f}'),
       ('wm_corr_side', 'Painted L vs the side-sun, within material (baked directional light)', -0.3, 0.5, '{:.2f}'),
       ('pale_area_share', 'Pale neutral accent L >= 70, s <= 2 (bone / teeth / metal)', 0, 0.35, '{:.2f}'),
       ('hot_frame_contrast', 'Hot (L >= 60, s >= 4) emissive vs its neighbours (L steps)', 0, 70, '{:.0f}'),
       ('img_p99', 'Picture: 99th-percentile luma (hero render)', 100, 210, '{:.0f}'),
       ('img_bright160_share', 'Picture: share of pixels at luma >= 160', 0, 0.15, '{:.3f}'),
       ('img_crush20_share', 'Picture: share of pixels at luma <= 20', 0, 0.4, '{:.2f}'),
       ('img_sat_shadow', 'Picture: saturation of the darkest quarter of pixels', 0, 0.8, '{:.2f}')]
order = REAL + N.OURS3
b.strips(MET, S, order, cols=2)

b.h2('C. NPC definition lighting headers (as stored) — 39 boss-class NPCs; the client lights with light(64 + ambient, 850 + 5 x contrast)')
rows = []; cols_ = []
for i, v in sorted(H.items(), key=lambda kv: (kv[1]['ambient'] == 0 and kv[1]['contrast'] == 0, kv[1]['label'])):
    den = ((850 + 5 * v['contrast']) * 65) >> 8
    rows.append([v['label'][:30], v['models'], v['ambient'], v['contrast'], f"{(64 + v['ambient']) / 64:.2f}x",
                 f"{256 * 65 / den:.0f} (flat {256 * 65 / (den + den // 2):.0f})"])
zero = sum(1 for v in H.values() if v['ambient'] == 0 and v['contrast'] == 0)
half = (len(rows) + 1) // 2
y0 = b.y
hdr = ['NPC', 'models', 'ambient', 'contrast', 'base light', 'directional swing ±']
b.table(hdr, rows[:half], [400, 90, 110, 120, 140, 260], size=19)
y1 = b.y; b.y = y0
x_saved = 30
# second column
from n4board import Board as _B
d = b.d
x0 = 30 + 1340
f = N.font(19); fb = N.font(19, True); x = x0
for hd, w in zip(hdr, [400, 90, 110, 120, 140, 260]):
    d.text((x, b.y), hd, fill=(250, 210, 120), font=fb); x += w
b.y += 29
for i, r in enumerate(rows[half:]):
    x = x0
    if i % 2 == 0: d.rectangle((x0 - 4, b.y - 2, x0 + 1120, b.y + 23), fill=(34, 33, 31))
    for cell, w in zip(r, [400, 90, 110, 120, 140, 260]):
        d.text((x, b.y), str(cell), fill=INK, font=f); x += w
    b.y += 26
b.y = max(b.y, y1) + 10
b.text(f'{zero} of {len(H)} keep 0 / 0. Base light = brightness multiplier on every painted L at a surface edge-on to the sun. '
       'Directional swing = how far brightness moves between a face turned to the sun and one turned away (smooth faces; flat '
       'faces get 2/3 of it). Raising stored contrast SHRINKS the swing: it softens, it does not sharpen.', 20, color=DIM)

r = {k: med(k) for k in ('dark_dead12_share', 'S_dark', 'wm_corr_up', 'wm_corr_side', 'pale_area_share', 'concave35_len_share',
                         'bevel_strip_area_share', 'hot_frame_contrast', 'img_p99', 'img_bright160_share', 'dark25_share')}
o = {k: S[k] for k in N.OURS3}
nsingle = sum(1 for k in REAL if S[k]['models'] == 1)
b.h2('D. Findings (UNTESTED)')
F = [
    f"1. SPLIT NORMALS: 0 of 24 real bosses carry one. Their raw model files hold 0-4 duplicate positions in 1,000-3,000 vertices, so Jagex's exporter welds, even on the {nsingle} single-model NPCs whose split vertices the client WOULD keep. Every hard edge on a real boss is made by geometry (crevices, folds, separate parts), never by a normal split. Ours: Kragox 0, Vaelgor v3 0, Kaelith v5 55.",
    f"2. FLAT FACES: 0% of opaque area on 22 of 24. Branda 0.2%; Eldric 40%, the ice crystal king. Kragox [Strong]: 344 flat faces, 236 of them opaque (5.0% of opaque area); {KF['flat_sat_ge6']} of those 236 are molten glow paint (s 6-7: {dict(KF['flat_labels']).get(86, 0)} on the stinger, the rest on the glowing pincer teeth and mouth; flat mean L {KF['flat_mean_L']:.0f} vs {KF['smooth_mean_L']:.0f} smooth), and 108 more are the translucent stinger bulb. Jagex-style flat shading = crystal / glowing material, NOT chitin or armour plates.",
    f"3. HEADERS: {zero} of 39 keep ambient 0 / contrast 0 (10 of the 15 study bosses). The Fortis family uses 25/20 (Sol, Javelin Colossus, Manticore); soft, ghostly or furred bosses use contrast 60-100 (Nightmare, Scurrius, Whisperer 76, Hueycoatl). Ambient multiplies every value by (64+a)/64; stored contrast c cuts the directional swing from 77 to 77*850/(850+5c). A global value and softness knob, not a crispness one.",
    f"4. VALUE CRUSH: painted L <= 12 covers a real median {r['dark_dead12_share'][0]:.1%} of opaque area (IQR {r['dark_dead12_share'][1]:.1%}-{r['dark_dead12_share'][2]:.1%}; Yama 57% is the dark outlier). Ours: Kragox {o['kragox']['dark_dead12_share']:.0%}, Vaelgor v3 {o['vaelgor3']['dark_dead12_share']:.0%}, Kaelith v5 {o['kaelith5']['dark_dead12_share']:.0%}. Real darks keep chroma: the median saturation of L <= 25 paint is {r['S_dark'][0]:.1f} (ours 0.9-1.1). Matte = dead, grey darks.",
    f"5. PAINTED LIGHT: within each material, real bosses paint top-lighter (L vs up-facing, median {r['wm_corr_up'][0]:+.2f}) but do NOT paint the sun's side direction (median {r['wm_corr_side'][0]:+.2f}). Kragox {o['kragox']['wm_corr_up']:+.2f} and Vaelgor {o['vaelgor3']['wm_corr_up']:+.2f} have none; Kaelith {o['kaelith5']['wm_corr_up']:+.2f} does. Crevice darkening is mild (L vs concavity median {med('wm_corr_cavity')[0]:+.2f}).",
    f"6. PALE ACCENT: real bosses put a median {r['pale_area_share'][0]:.1%} of their area into a light neutral material (bone, teeth, horn, metal trim: L >= 70, s <= 2; Vorkath 30%, Nex 24%, Vardorvis 20%). Ours: 0%, 0%, 0%. That is why our pictures never reach real highlights: p99 luma 142-157 vs real median {r['img_p99'][0]:.0f}, pixels >= 160: 0.3-0.8% vs real median {r['img_bright160_share'][0]:.1%}.",
    f"7. CREVICES AND STRIPS: real concave >= 35° crevice share median {r['concave35_len_share'][0]:.3f}. Vaelgor v3 0.132 is above every real boss (max {max(S[k]['concave35_len_share'] for k in REAL):.3f}); whether its many deep folds add to the dead black was not tested. Kaelith v5 0.035 is low. W3-B's narrow-strip law is an ARMOUR law: real median {r['bevel_strip_area_share'][0]:.3f}, and only the armoured humanoids carry strips (Sol 0.079, Nex 0.058, Vardorvis 0.058). Creatures do not need them.",
    f"8. EMISSIVES are already in band on ours. Real 'hot' faces (L >= 60, s >= 4) average L {med('hot_mean_L')[1]:.0f}-{med('hot_mean_L')[2]:.0f} (IQR) at s {med('hot_mean_S')[0]:.1f} (median), cover a median {med('hot_area_share')[0]:.1%} of area, and sit {r['hot_frame_contrast'][0]:.0f} L above their neighbours (median). Vaelgor v3: L {S['vaelgor3']['hot_mean_L']:.0f}, framed +{S['vaelgor3']['hot_frame_contrast']:.0f}. Kragox: +{S['kragox']['hot_frame_contrast']:.0f}, the weakest frame. See board 03.",
]
for t in F:
    b.text(t, 22); b.y += 4
w, h = b.save(N.RENDER / 'board-01-real-boss-surface-autopsy.png')
print('board-01', w, h)
