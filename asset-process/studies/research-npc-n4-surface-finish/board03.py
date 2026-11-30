"""board03.py: board-03-boss-texture-and-emissive-atlas.png (Study 3).  Reads data/census.json and data/ablation.json.
UNTESTED."""
import json, math, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import n4lib as N
import ablate as AB
from n4board import Board, INK, DIM, OURS_C

D = json.loads((N.DATA / 'census.json').read_text()); S = D['subjects']
AJ = json.loads((N.DATA / 'ablation.json').read_text())
REAL = [k for k in S if S[k]['group'] == 'real']


def med(key, keys=REAL):
    v = [S[k][key] for k in keys if S[k].get(key) is not None and not (isinstance(S[k][key], float) and math.isnan(S[k][key]))]
    return float(np.median(v)) if v else float('nan'), len(v)


def role_colours(key):
    m = N.client_mesh(key); fc = N.face_classes(m)
    c = np.full(len(m['F']), N.MAPC['dark'])
    c[fc['pale']] = N.MAPC['pale']; c[fc['hot']] = N.MAPC['hot']; c[fc['trans']] = N.MAPC['trans']; c[fc['shimmer']] = N.MAPC['shimmer']
    return c


b = Board(2760)
b.h1('N4 · Board 03 — Where modern bosses put light: emissives, pale accents, translucency, shimmer shells and textures')
b.text('UNTESTED. Census of 24 real bosses (revision-239 cache) on the client\'s assembled mesh; pictures from the game\'s own NPC '
       'painter, native size, never enlarged. Material roles are measured from the painted HSL of each face: HOT = L >= 60 and '
       's >= 4 (emissive-like) · PALE = L >= 70 and s <= 2 (bone, teeth, horn, metal) · TRANSLUCENT = alpha 1..253 · SHIMMER = '
       'alpha 254, which the painter draws by copying the neighbouring pixel (a 1-px smear: effectively invisible).', 22, color=DIM)

b.h2('A. Lit and material-role map — dark grey: body · orange: HOT · white: PALE · cyan: TRANSLUCENT · magenta: SHIMMER '
     '(shown opaque here; in game it is a 1-px smear)')
keys = N.STUDY + N.OURS3
for g in range(0, len(keys), 6):
    grp = keys[g:g + 6]
    items = []
    for k in grp:
        a = S[k]; col = INK if a['group'] == 'real' else OURS_C.get(a['verdict'], INK)
        items.append((N.tile(k, 1750, 110, target=400, out=440), [a['label'][:32] + ('' if a['group'] == 'real' else f"  [{a['verdict']}]"),
                      f"hot {a.get('hot_area_share', 0):.1%} · pale {a.get('pale_area_share', 0):.1%} · textures {len(a['textures'])}"], col))
    b.grid(items, 6, (440, 440), label_h=56)
    items = []
    for k in grp:
        a = S[k]
        items.append((N.map_tile(k, role_colours(k), show_shimmer=True, yaw=1750, pitch=110, target=400, out=440),
                      [f"transl. {a['translucent_area_ratio']:.2f}x (bright {a['translucent_glow70_area_ratio']:.2f}x) · a254 {a['shimmer254_area_ratio']:.2f}x",
                       ('no hot paint' if math.isnan(a.get('hot_frame_contrast', float('nan'))) else f"hot frame +{a['hot_frame_contrast']:.0f} L") +
                       ('' if math.isnan(a.get('hot_head_share', float('nan'))) else f" · on head {a['hot_head_share']:.0%}")], DIM))
    b.grid(items, 6, (440, 440), label_h=56)

b.h2('B. Focal heads, native close-ups: how the eye / mouth / core is framed (head box ~420 px)')
HEADS = ['yama', 'doom', 'branda', 'araxxor', 'sol', 'vorkath', 'akkha', 'tekton', 'kragox', 'kaelith5']
items = []
for k in HEADS:
    a = S[k]
    items.append((AB.headshot(k, 420), [a['label'][:30], f"hot L {a.get('hot_mean_L', float('nan')):.0f} s {a.get('hot_mean_S', float('nan')):.1f} · frame +{a.get('hot_frame_contrast', float('nan')):.0f}"],
                  INK if a['group'] == 'real' else OURS_C.get(a['verdict'], INK)))
items.append((AB.headshot('vaelgor3', 420, 'F15'), ['Vaelgor v3 F15 (board 02)', 'C + P + header 15/20, glow unchanged'], (120, 190, 250)))
items.append((AB.headshot('vaelgor3', 420, 'A'), ['Vaelgor v3 A (shipped)', f"hot L {S['vaelgor3']['hot_mean_L']:.0f} s 6.9 · frame +{S['vaelgor3']['hot_frame_contrast']:.0f}"],
              OURS_C['Clearly below']))
b.grid(items, 6, (420, 420), label_h=56)

b.h2('C. Played size (~1x, W3-A per-boss zoom, native pixels) — does the focal light survive?')
items = [(AB.onex(k, k), [S[k]['label'][:18]], INK if S[k]['group'] == 'real' else OURS_C.get(S[k]['verdict'], INK)) for k in keys]
items.append((AB.onex('F15'), ['Vaelgor F15'], (120, 190, 250)))
b.grid(items, 10, (260, 220), label_h=30)

b.h2('D. Measured (shares of opaque area; frame = HOT mean L minus the mean L of the faces bordering it)')
hdr = ['boss', 'tex', 'hot', 'hot L', 'hot max', 'hot s', 'frame', 'on head', 'pale', 'pale L', 'transl.', 'transl. L', 'shimmer', 'head L rng', 'body L rng']
rows, cols = [], []
f = lambda x, p='{:.2f}': '' if x is None or (isinstance(x, float) and math.isnan(x)) else p.format(x)
for k in REAL + N.OURS3:
    a = S[k]
    rows.append([a['label'][:24], len(a['textures']), f(a.get('hot_area_share'), '{:.1%}'), f(a.get('hot_mean_L'), '{:.0f}'), f(a.get('hot_max_L'), '{:.0f}'),
                 f(a.get('hot_mean_S'), '{:.1f}'), f(a.get('hot_frame_contrast'), '{:+.0f}'), f(a.get('hot_head_share'), '{:.0%}'),
                 f(a.get('pale_area_share'), '{:.1%}'), f(a.get('pale_mean_L'), '{:.0f}'), f(a['translucent_area_ratio']), f(a.get('translucent_mean_L'), '{:.0f}'),
                 f(a['shimmer254_area_ratio']), f(a.get('head_L_range'), '{:.0f}'), f(a.get('body_L_range'), '{:.0f}')])
    cols.append(INK if a['group'] == 'real' else OURS_C.get(a['verdict'], INK))
b.table(hdr, rows, [330, 60, 110, 90, 100, 80, 90, 110, 100, 90, 100, 110, 110, 140, 140], size=19, colors=cols)

nt = sum(1 for k in REAL if S[k]['textures'])
uses_trans = [S[k]['label'].split(' (')[0] for k in REAL if S[k]['translucent_area_ratio'] > 0.1]
glow_trans = [S[k]['label'].split(' (')[0] for k in REAL if S[k]['translucent_glow70_area_ratio'] > 0.05]
uses_sh = [S[k]['label'].split(' (')[0] for k in REAL if S[k]['shimmer254_area_ratio'] > 0.1]
hotS = med('hot_mean_S'); hotL = med('hot_mean_L'); hotmax = med('hot_max_L'); fr = med('hot_frame_contrast'); ha = med('hot_area_share')
pale = med('pale_area_share')
hh = [k for k in REAL if not math.isnan(S[k].get('head_L_range', float('nan')))]
hc = (sum(1 for k in hh if S[k]['head_L_range'] > S[k]['body_L_range']), len(hh))
b.h2('E. Findings (UNTESTED)')
T = [
    f"1. TEXTURES: {nt} of 24 real bosses carry a single textured face on their body model. Modern Jagex bosses are painted HSL only. Their "
    "glow, metal and magic come from paint, alpha and spot-animation effects. Custom textures stay deferred (A-034) with no loss.",
    f"2. EMISSIVES are saturated mid-highs, not white: HOT faces average L {hotL[0]:.0f} (median), peak L {hotmax[0]:.0f}, at s {hotS[0]:.1f}, over a median "
    f"{ha[0]:.1%} of the area. No real boss pushes a glow to L 100+ at s 7. What makes it pop is the FRAME: hot paint sits {fr[0]:.0f} L above "
    "its neighbours (median). Yama +55 and Branda +63 sit on near-black. A pale 'white-hot core' (tried here on Vaelgor) reads as bone, not fire.",
    "3. WHERE: beasts and drakes put the glow in the HEAD. Yama, Doom and Vorkath have 100% of their hot faces in the head (eyes, mouth); Sol has 30%. Elementals "
    "and armoured bosses put it in the BODY CORE: Branda's fire torso, Tekton's lava armour, Akkha's runes all sit at 0-3% on the head. Kragox: 0% on "
    "the head, all on the stinger. Vaelgor v3: 24% on the head.",
    f"4. PALE ACCENT is the other light source: bone, teeth, horn and metal at L >= 70, s <= 2, on a median {pale[0]:.1%} of the area. Real heads use it "
    "as teeth, horn and mask frames around the dark mouth or eye (Vorkath's teeth and horns, Ba-Ba's skull mask, Akkha's crest). Ours have none (board 01 #6; board 02 P).",
    f"5. TRANSLUCENCY: {len(uses_trans)} of 24 real bosses carry translucent faces worth more than 10% of their opaque area, but much of it is a ground "
    "shadow disc (Verzik, Akkha, Tekton) or a glacial back (Duke). Bright translucent faces (L >= 70) over the dark body read as a soft glow "
    f"with no hard edge: {len(glow_trans)} bosses carry more than 5% of them ({', '.join(glow_trans)}): Branda's blue fire core, Araxxor's acid, Akkha's aura. "
    "Kragox's stinger bulb uses a little; Vaelgor and Kaelith use none.",
    f"6. ALPHA-254 HULLS: {len(uses_sh)} of 24 ({', '.join(uses_sh)}) carry large simple volumes at alpha 254: an upright box (Sol, Branda), a capsule "
    "(Vardorvis), a dome (Araxxor), a ground disc (Yama, Doom). The painter draws them by shifting the background one pixel, so they are effectively "
    "invisible. Their purpose is NOT established here (it could be a click or hull volume or a deliberate shimmer). Do not copy them as a 'glow'.",
    f"7. HEAD CONTRAST is not a universal law: the head's painted L range (p90-p10) exceeds the body's on {hc[0]} of the {hc[1]} real bosses with a head mask. "
    "The rule that holds is local: a dark socket or mouth, a saturated glow inside it, and pale teeth or horn around it.",
]
for t in T:
    b.text(t, 22); b.y += 4
b.h2('F. Recipes for the three approved concepts (UNTESTED; to be checked at 480 px AND ~1x beside the real boss named)')
R = [
    "#1 IGNITHRAX (caldera dragon; compare Vorkath, Yama): charcoal-basalt body painted at L 13-30 with s 2 in the darks (no L <= 12 outside "
    "crevices); top light ±5 L within each plate. Horns, teeth, claws and dorsal spikes PALE (L 78-90, s 0-1, 5-10% of area). Molten throat, eyes and "
    "the cracks between plates HOT (hue 4-6, s 6-7, L 64-84), framed by L <= 25 paint so the frame is >= +40. Concentrate >= 60% of the hot paint in the "
    "head and throat. Optional translucent heat layer (alpha 100-150, L 70+) over the throat. Header 15/20. No split vertices, no flat faces.",
    "#2 CHARYBDON (obsidian siege-beast; compare Araxxor, Doom): obsidian armour L 14-28 s 2. Furnace ribcage = a HOT core (s 7, L 70-85) "
    "visible between dark ribs (frame >= +45). Skull: pale bone (L 80-90) around a hot maw. Plate breaks: crevices (concave >= 35°, real median "
    "0.08) rather than strips. Header 0/0 or 15/20 (both real).",
    "#3 VALKYRION (knight-monarch; compare Sol, Nex, Vardorvis): the armoured humanoid case is where W3-B's narrow bevel strips belong (Sol "
    "0.079, Nex and Vardorvis 0.058 strip share). Steel, silver or bone trim PALE (L 70-90, s <= 2; Sol's pale share is 7%, Nex's 24%). Gold is a saturated mid, not pale. Dark plate "
    "L 18-35 with s 2-3, a hot visor slit or crown gems in the head (s 6-7, frame >= +40). Header 25/20 (Sol, the Fortis family).",
]
for t in R:
    b.text(t, 22); b.y += 4
w, h = b.save(N.RENDER / 'board-03-boss-texture-and-emissive-atlas.png')
print('board-03', w, h)
