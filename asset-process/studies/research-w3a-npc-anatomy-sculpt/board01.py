"""board01.py -> render/research-w3a-npc-anatomy-sculpt/board-01-anatomy-defect-autopsy.png
Native client renders (asset_npc draw, stand frame 0), Blender 5.2 wire-over-skin-tint and clay matcap of the same
posed mesh, 16-boss real atlas, metric strips vs the real distribution, native ~1x strip.   UNTESTED."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import w3lib as W
import boardlib as BL
from boardlib import font, fit, INK, INK2, DIM, BG, PANEL, VCOL

d = json.loads((HERE / 'data/form-audit.json').read_text())
IMG = HERE / 'work/img'; BLD = HERE / 'work/bl'
ATLAS = ['vorkath', 'sol', 'yama', 'araxxor', 'verzik2', 'verzik3', 'branda', 'nex', 'doom', 'phosani', 'whisperer',
         'vardorvis', 'duke', 'zebak', 'akkha', 'baba']
for k in ATLAS:                                         # native atlas tiles (rendered at their final size)
    f = IMG / f'{k}-atlas.png'
    if not f.exists():
        im, _ = W.draw_fit(k, 1850, 110, 340, 400); im.save(f)

Wd = 3360; T = 540
H = 7000
B = Image.new('RGB', (Wd, H), BG); D = ImageDraw.Draw(B)
y = BL.header(D, Wd, 'Board 01 — Structural, silhouette & anatomical autopsy: why our bosses read "ugly / defective"',
              ['Every picture of a model is drawn natively: lit = the game\'s own software painter (asset_npc, stand frame 0, '
               'no upscaling); wire / clay = Blender 5.2.2 Workbench of the SAME posed mesh.',
               'Wire tint: grey-blue = the largest continuous skin; other colours = separate skins; RED = surface hovering in an '
               'air slit over another skin (1.5 u-2.5 % of height, not touching); YELLOW = head.',
               'Verdicts are the owner\'s (docs/verdicts). Every rule and threshold here is UNTESTED. Numbers: npc_form_audit.py on '
               'the posed opaque mesh; real ranges = p10-p90 of real bosses of the same archetype.'])


def triple(x, y, key, verdict_label):
    tiles = [fit(Image.open(IMG / f'{key}-hero.png'), T, T, (0x30, 0x2b, 0x25)),
             fit(Image.open(BLD / f'{key}-wire.png'), T, T, (40, 40, 44)),
             fit(Image.open(BLD / f'{key}-matcap.png'), T, T, (40, 40, 44))]
    for i, t in enumerate(tiles): B.paste(t, (x + i * T, y))
    v = d[key]['verdict']; c = VCOL.get(v, INK)
    D.rectangle((x, y, x + 3 * T - 1, y + 40), fill=(0, 0, 0))
    D.text((x + 12, y + 6), f"{W.SUBJ[key]['label']}", fill=INK, font=font(24, True))
    D.text((x + 3 * T - 12, y + 8), verdict_label or v, fill=c, font=font(20, True), anchor='ra')
    for i, lab in enumerate(['lit (client painter)', 'wire + skins / slits / head', 'clay matcap']):
        D.text((x + i * T + 10, y + T - 26), lab, fill=DIM, font=font(15))


def r(k, c, f='{:.2f}'):
    v = d[k].get(c); return f.format(v) if v is not None else '-'


PAIRS = [
    ('vaelgor3', 'vorkath',
     [f"VAELGOR v3 — owner (k): \"ugly npc with a bad design\". Construction is NOT the defect: {r('vaelgor3','shells','{:.0f}')} continuous skin, "
      f"air-slit share {r('vaelgor3','slit_share','{:.1%}')}, slivers {r('vaelgor3','sliver_share','{:.1%}')}, head triangle density "
      f"{r('vaelgor3','head_density','{:.1f}')}x the body (Vorkath {r('vorkath','head_density','{:.1f}')}x).",
      f"The defect is the DESIGN of the mass: a squat hunched block (length/height {r('vaelgor3','aspect_LH')} vs Vorkath {r('vorkath','aspect_LH')}), "
      f"no neck (head reach {r('vaelgor3','head_reach')} of length vs {r('vorkath','head_reach')}), folded wings standing as two upright "
      f"slabs that wall in the head (front view: {r('vaelgor3','head_free_front','{:.0%}')} of the head breaks the outline; 3/4: "
      f"{r('vaelgor3','head_free_q34','{:.0%}')}), and shard spikes everywhere (thin-appendage share front {r('vaelgor3','thin_front','{:.0%}')}, real creature p50 "
      f"{np.percentile([d[k]['thin_front'] for k in d if d[k]['grp']=='real' and d[k]['arch'] in ('drake','beast')],50):.0%}).",
      "Vorkath: a long low horizontal S (snout -> neck -> back -> tail), wings folded LOW and BACK along the body, spikes in ordered "
      "rows on the spine only, head clear of the body in profile."]),
    ('kaelith5', 'sol',
     [f"KAELITH v5 — owner (k): \"clear defects ... design and appearance look terrible\". Structurally an outlier among humanoids: "
      f"{r('kaelith5','shells','{:.0f}')} separate skins, the largest only {r('kaelith5','main_shell_share','{:.0%}')} of the surface "
      f"(real humanoid median {np.median([d[k]['main_shell_share'] for k in d if d[k]['grp']=='real' and d[k]['arch']=='humanoid']):.0%}; Sol {r('sol','main_shell_share','{:.0%}')}).",
      f"{r('kaelith5','slit_share','{:.0%}')} of its surface hovers in an air slit over another skin (Sol {r('sol','slit_share','{:.0%}')}, real humanoid max "
      f"{max(d[k]['slit_share'] for k in d if d[k]['grp']=='real' and d[k]['arch']=='humanoid'):.0%}): armour laid ON a body, not fitted INTO it -> the "
      "visible gaps at back, gauntlet and shoulders the owner saw.",
      f"The head does not read: {r('kaelith5','head_occlusion_q34','{:.0%}')} of it is hidden at 3/4 (Sol {r('sol','head_occlusion_q34','{:.0%}')}); only "
      f"{r('kaelith5','head_free_side','{:.0%}')} of its profile breaks the outline (Sol {r('sol','head_free_side','{:.0%}')}): crown, pauldrons, cape "
      "collar and the diagonal halberd swallow it. Upright column stance; no shoulder-to-arm flow."]),
    ('kragox', 'vardorvis',
     [f"KRAGOX — owner (h): Strong, \"looks native\". {r('kragox','shells','{:.0f}')} skins (largest {r('kragox','main_shell_share','{:.0%}')}), slit "
      f"{r('kragox','slit_share','{:.1%}')}, slivers {r('kragox','sliver_share','{:.1%}')}; one readable idea (scorpion): low wide body, radiating legs, "
      "a single tail arc as the hero hook, claws forward.",
      f"Honest counter-evidence: Kragox is OUTSIDE the real creature range on taper ({r('kragox','taper')}), profile periodicity "
      f"({r('kragox','periodicity')}) and head-breaks-outline ({r('kragox','head_free_side','{:.0%}')}) — its repeated segments ARE the design. "
      "These metrics describe; they do not grade.",
      "Vardorvis: one continuous skin, strong S-curve lean, sword and head held clear of the torso."]),
]
for ours, real, cap in PAIRS:
    triple(30, y, ours, None); triple(30 + 3 * T + 60, y, real, 'REAL')
    D.line((30 + 3 * T + 30, y, 30 + 3 * T + 30, y + T), fill=DIM, width=2)
    yy = y + T + 10
    D.rectangle((30, yy, Wd - 30, yy + 150), fill=PANEL)
    BL.text_block(D, (44, yy + 8), cap, 18, INK, width=Wd - 110, gap=3)
    y = yy + 170

# ---------------------------------------------------------------- real atlas
D.text((30, y), 'Sixteen real Jagex bosses (revision-239 cache, stand frame 0): lit native + clay matcap of the same posed mesh', fill=INK, font=font(28, True))
y += 46
At = 400
for i, k in enumerate(ATLAS):
    cx, cy = 30 + (i % 8) * (At + 12), y + (i // 8) * (2 * At + 74)
    B.paste(Image.open(IMG / f'{k}-atlas.png'), (cx, cy))
    B.paste(fit(Image.open(BLD / f'{k}-matcap.png'), At, At, (40, 40, 44)), (cx, cy + At))
    D.text((cx + 6, cy + 4), W.SUBJ[k]['label'], fill=INK, font=font(18, True))
    q = d[k]
    D.text((cx + 6, cy + 2 * At + 4), f"skins {q['shells']}  main {q['main_shell_share']:.0%}  slit {q['slit_share']:.0%}", fill=INK2, font=font(15))
    hf = q.get('head_free_side'); D.text((cx + 6, cy + 2 * At + 24),
                                         f"L/H {q['aspect_LH']:.2f}  head clear (side) {hf:.0%}" if hf is not None else f"L/H {q['aspect_LH']:.2f}  head n/a",
                                         fill=INK2, font=font(15))
y += 2 * (2 * At + 74) + 10
D.text((30, y), 'Translucent parts (Duke\'s haze, Verzik\'s alpha planes, Phosani\'s glass) are excluded from every form metric; Eldric is excluded (its opaque mesh is nearly empty).', fill=DIM, font=font(16))
y += 40

# ---------------------------------------------------------------- strips
D.text((30, y), 'Where our builds sit (dots coloured by the owner\'s verdict) against real bosses of the same archetype (blue ticks, band = p10-p90, bright tick = median)', fill=INK, font=font(26, True))
y += 46
RH = [k for k in d if d[k]['grp'] == 'real' and d[k]['arch'] == 'humanoid']
RC = [k for k in d if d[k]['grp'] == 'real' and d[k]['arch'] in ('drake', 'beast')]
OH = [k for k in d if d[k]['grp'] == 'ours' and d[k]['arch'] == 'humanoid']
OC_ = [k for k in d if d[k]['grp'] == 'ours' and d[k]['arch'] in ('drake', 'beast')]
short = lambda k: W.OURS[k]['label'].replace('Kaelith ', 'K').replace('Vaelgor ', 'Va').replace('Stone Watcher ', 'W').replace('Star Hound ', 'H').replace(' (Arm B)', '').replace('Kaelith Arm A', 'ArmA')
PLOTS = [
    ('HUMANOIDS: separate skins', RH, OH, 'shells', '{:.0f}', True, 'armour as many loose pieces'),
    ('HUMANOIDS: largest skin / surface', RH, OH, 'main_shell_share', '{:.2f}', False, 'one continuous sculpted body'),
    ('HUMANOIDS: air-slit share', RH, OH, 'slit_share', '{:.2f}', False, 'plates hovering over the body'),
    ('HUMANOIDS: head clear of outline (side)', RH, OH, 'head_free_side', '{:.2f}', False, 'rho +0.93 with grade, n=6 (post hoc)'),
    ('HUMANOIDS: head hidden at 3/4', RH, OH, 'head_occlusion_q34', '{:.2f}', False, 'crown, collar, weapon over the face'),
    ('HUMANOIDS: see-through holes (side)', RH, OH, 'holes_side', '{:.2f}', False, 'negative space: rho +0.83, n=6 (post hoc)'),
    ('CREATURES: length / height', RC, OC_, 'aspect_LH', '{:.2f}', False, 'squat block vs long gesture'),
    ('CREATURES: head reach (/ length)', RC, OC_, 'head_reach', '{:.2f}', False, 'neck carries the head out of the mass'),
]
pw, ph = 812, 250
for i, (title, rk, ok, col, fmt, lg, note) in enumerate(PLOTS):
    bx, by = 30 + (i % 4) * (pw + 14), y + (i // 4) * (ph + 14)
    BL.strip(D, (bx, by, bx + pw, by + ph), title, [d[k].get(col) for k in rk],
             [(short(k), d[k].get(col), d[k]['verdict']) for k in ok], fmt, log=lg, note=note)
y += 2 * (ph + 14) + 10

# ---------------------------------------------------------------- 1x strip
D.text((30, y), 'Approximate played size (~0.26 px per unit of height, native pixels, NOT enlarged): what survives at 1x', fill=INK, font=font(26, True))
y += 44
xs = 30
for k in ['vaelgor3', 'vorkath', 'kaelith5', 'sol', 'kragox', 'vardorvis', 'kaelith2', 'nex']:
    im = Image.open(IMG / f'{k}-1x.png'); b = W.bbox(im)
    im = im.crop((b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6))
    B.paste(im, (xs, y + 30)); D.text((xs, y), W.SUBJ[k]['label'].replace('OURS ', '') + f" ({d[k]['verdict']})", fill=VCOL.get(d[k]['verdict'], INK), font=font(16))
    xs += max(im.width, 230) + 40
y += 260

# ---------------------------------------------------------------- findings
D.rectangle((30, y, Wd - 30, y + 330), fill=PANEL)
F = [('FINDINGS (UNTESTED; small n; correlations are post hoc and uncorrected for the ~60 metrics tried)', INK),
     ('1. Two different failures, not one. Kaelith v5 fails STRUCTURALLY (armour as 74 loose skins hovering over a body: largest skin 8 %, air-slit share 36 %, '
      'both far outside every real humanoid). Vaelgor v3 fails in DESIGN: its mesh construction matches or beats Vorkath on every construction metric, yet the mass '
      'is a squat block with no neck and upright wing-slabs. More surface detail cannot fix either: the owner said exactly this.', INK),
     ('2. Within our six humanoid builds the grade tracks the HEAD: head hidden by other geometry in front / side views (rho -0.93; 3/4 view only -0.46) and head breaking the profile outline (rho +0.93), then '
      'see-through negative space (+0.83) and skin count (-0.74). Kaelith v1 / v2 (Usable / Close) keep the head clear at 3/4 (61-64 %); v4 / v5 / Arm A (Clearly below) bury it (19-26 %) — but v3 (Usable) '
      'also buries it (21 %). Real humanoids Sol 89 %, Nex 85 %, Branda 72 %; Yama and Tekton are low. A tendency, not a law.', INK),
     ('3. Pooled over all 14 graded builds, archetype confounds everything: every Strong build is a beast (Kragox, Star Hound 3, Watcher 4), so pooled correlations '
      '(e.g. profile periodicity rho +0.75) mostly say "beasts scored higher", not "periodic profiles are good". I do not draw a rule from them.', BL.WARN),
     ('4. Joint continuity is measurable: real bosses are one welded skin (median 2 skins; main skin median 99 %, humanoids 94 %) with armour fitted INTO the body. Where real models do '
      'stack armour (Sol, Akkha) the slit share stays <= 21 %. Kaelith v1-v5 and Arm A range 7-74 skins; only v2 (Close) and v3 (Usable) sit inside the real band (v1, Usable, has 26).', INK),
     ('5. The audit cannot see "bad design" by itself. Vaelgor v3 passes nearly every construction metric; Kragox (Strong) falls outside the real range on taper, '
      'periodicity and head-clear. Concept-level judgment (silhouette idea, proportion, where the head is) must come BEFORE polygons: see Board 03 and the Owner Concept Gate.', BL.BAD),
     ('6. Head metrics use region rules for 10 real bosses and hand-placed spheres for the rest (approximate; Watcher 4 and Verzik P2 spheres are least certain).', DIM)]
BL.text_block(D, (46, y + 12), F, 19, INK, width=Wd - 120, gap=4, bold_first=True)
y += 350
B = B.crop((0, 0, Wd, y))
out = W.RENDER / 'board-01-anatomy-defect-autopsy.png'
B.save(out); print(out, B.size)
