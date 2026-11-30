"""board03.py -> render/research-w3a-npc-anatomy-sculpt/board-03-cool-boss-design-grammar.png   UNTESTED.
34-boss design atlas (20 real + our 14 graded builds) on native client renders with the measured head outline (yellow)
and accent clusters (cyan); head readability at 3x and ~1x; design-grammar strips; laws; the Owner Concept Gate."""
import json, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import w3lib as W, boardlib as BL
from boardlib import font, fit, INK, INK2, DIM, BG, PANEL, VCOL

g = json.loads((HERE / 'data/grammar.json').read_text())
f = json.loads((HERE / 'data/form-audit.json').read_text())
gc = json.loads((HERE / 'data/grammar-corr.json').read_text())
IMG = HERE / 'work/img'
REAL20 = ['vorkath', 'sol', 'yama', 'araxxor', 'verzik2', 'verzik3', 'branda', 'nex', 'doom', 'phosani', 'whisperer',
          'vardorvis', 'duke', 'zebak', 'akkha', 'baba', 'leviathan', 'tekton', 'hydra', 'kephri']
OURS = ['kragox', 'hound3', 'watcher4', 'kaelith2', 'kaelith1', 'kaelith3', 'vaelgor2', 'vaelgor1', 'vaelgor3',
        'kaelith4', 'kaelith5', 'archonA', 'unsetB', 'watcher1']


def overlay(k, size):
    im = Image.open(IMG / f'{k}-hero.png').convert('RGB')
    a = np.asarray(im).copy()
    fig = W.mask_of(im)
    lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).astype(float)
    L = lab[..., 0] * 100 / 255; C = np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
    acc = (fig & (((C > 30) & (L > 35)) | (L > 72))).astype(np.uint8)
    n, labs, st, _ = cv2.connectedComponentsWithStats(acc, connectivity=8)
    keep = np.zeros_like(acc)
    for i in range(1, n):
        if st[i, 4] >= 0.003 * fig.sum(): keep[labs == i] = 1
    cs, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(a, cs, -1, (80, 230, 255), 2)
    hp = IMG / f'{k}-headmask.png'
    if hp.exists():
        hm = np.asarray(Image.open(hp).convert('L')) > 128
        cs, _ = cv2.findContours(hm.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(a, cs, -1, (255, 225, 40), 2)
    return fit(Image.fromarray(a), size, size, (0x30, 0x2b, 0x25))


Wd = 3360; TS = 360
B = Image.new('RGB', (Wd, 9000), BG); D = ImageDraw.Draw(B)
y = BL.header(D, Wd, 'Board 03 — What separates "cool / iconic" OSRS boss designs from "ugly / generic" ones (34-boss design atlas)',
              ['Native client renders (stand frame 0, yaw 1850, pitch 110, object 480 px, shown downscaled). YELLOW outline = the measured head; '
               'CYAN outline = accent clusters (chroma > 30 or L* > 72, >= 0.3 % of the figure).',
               'Under each tile: hook = largest accent blob / all accents; detail = share of interior edges in the densest 20 % of the figure '
               '(focused vs busy-everywhere); head-clear = head silhouette not covered by the body (side view).',
               'Laws below are UNTESTED design hypotheses drawn post hoc from 20 real bosses and our 14 owner-graded builds.'])


def tiles(keys, y, title):
    D.text((30, y), title, fill=INK, font=font(28, True)); y += 44
    per = 9
    for i, k in enumerate(keys):
        x = 30 + (i % per) * (TS + 10); yy = y + (i // per) * (TS + 78)
        B.paste(overlay(k, TS), (x, yy))
        v = g[k]['verdict']; c = VCOL.get(v, INK)
        D.text((x + 6, yy + 4), W.SUBJ[k]['label'].replace('OURS ', ''), fill=INK, font=font(17, True))
        if v != 'REAL': D.text((x + TS - 6, yy + 4), v, fill=c, font=font(15, True), anchor='ra')
        hf = f[k].get('head_free_side')
        D.text((x + 4, yy + TS + 4), f"hook {g[k]['hook_share']:.0%}   detail {g[k]['detail_conc']:.2f}   edges {g[k]['edge_density']:.3f}", fill=INK2, font=font(15))
        D.text((x + 4, yy + TS + 24), f"head-clear {hf:.0%}   rest(dark) {g[k]['rest_share']:.0%}" if hf is not None else f"head n/a   rest(dark) {g[k]['rest_share']:.0%}", fill=INK2, font=font(15))
        D.text((x + 4, yy + TS + 44), f"skins {f[k]['shells']}  slit {f[k]['slit_share']:.0%}  L/H {f[k]['aspect_LH']:.2f}", fill=DIM, font=font(14))
    return y + ((len(keys) + per - 1) // per) * (TS + 78) + 10


y = tiles(REAL20, y, 'Twenty real Jagex bosses')
y = tiles(OURS, y, 'Ours, ordered by the owner\'s verdict: Kragox / Star Hound 3 / Watcher 4 (Strong) -> Kaelith v2 (Close) -> ... -> Watcher 1 (Rework)')

# ---------------------------------------------------------------- head readability at 3x and ~1x
D.text((30, y), 'Head readability: the measured head box cut from the native hero render (3x-class, left) and from the native ~1x render (right, NOT enlarged)', fill=INK, font=font(26, True)); y += 44
x = 30
for k in ['sol', 'nex', 'branda', 'akkha', 'kaelith2', 'kaelith5', 'kaelith4', 'vorkath', 'vaelgor3', 'kragox']:
    hp = IMG / f'{k}-headmask.png'
    if not hp.exists(): continue
    hm = np.asarray(Image.open(hp).convert('L')) > 128
    ys, xs = np.nonzero(hm)
    if not len(xs): continue
    pad = 26
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, 559), min(ys.max() + pad, 559))
    crop = Image.open(IMG / f'{k}-hero.png').crop(box)
    crop = fit(crop, 250, 250, (0x30, 0x2b, 0x25)) if max(crop.size) > 250 else crop
    one = Image.open(IMG / f'{k}-1x.png'); b = W.bbox(one); one = one.crop((b[0] - 3, b[1] - 3, b[2] + 3, b[3] + 3))
    D.rectangle((x, y, x + 318, y + 300), fill=PANEL)
    B.paste(crop, (x + 4, y + 26)); B.paste(one, (x + 318 - one.width - 4, y + 300 - one.height - 4))
    D.text((x + 6, y + 3), W.SUBJ[k]['label'].replace('OURS ', '') + f"  ({g[k]['verdict']})", fill=VCOL.get(g[k]['verdict'], INK), font=font(16, True))
    x += 328
y += 320

# ---------------------------------------------------------------- strips
RH = [k for k in g if g[k]['grp'] == 'real' and g[k]['arch'] == 'humanoid']
RA = [k for k in g if g[k]['grp'] == 'real']
OA = [k for k in g if g[k]['grp'] == 'ours']
OH = [k for k in OA if g[k]['arch'] == 'humanoid']
sh = lambda k: W.OURS[k]['label'].replace('Kaelith ', 'K').replace('Vaelgor ', 'Va').replace('Stone Watcher ', 'W').replace('Star Hound ', 'H').replace(' (Arm B)', '').replace('Kaelith Arm A', 'ArmA').replace('The Unsetting B', 'Unset')
P = [('ALL: detail concentration (focused vs uniform)', RA, OA, g, 'detail_conc', '{:.2f}', 'rho +0.46 pooled, +0.68 humanoids (n.s.)'),
     ('ALL: interior edge density', RA, OA, g, 'edge_density', '{:.3f}', 'busy surfaces: rho -0.35 pooled (n.s.)'),
     ('HUMANOIDS: head clear of outline (3/4)', RH, OH, f, 'head_free_q34', '{:.2f}', 'Board 01: head-clear side rho +0.93'),
     ('HUMANOIDS: head contrast vs its ring (L*)', [k for k in RH if g[k].get('head_align', {}).get('iou', 1) >= 0.6], OH, g, 'head_contrast', '{:.1f}', 'v5 = 0: a dark head on dark armour (rho +0.62, n.s.)'),
     ('ALL: accent clusters', RA, OA, g, 'accent_clusters', '{:.0f}', 'no relation to grade (null result)'),
     ('ALL: largest accent / all accents', RA, OA, g, 'hook_share', '{:.2f}', 'no relation to grade (null result)')]
pw, ph = 1090, 250
for i, (t, rk, ok, src, c, fm, note) in enumerate(P):
    bx, by = 30 + (i % 3) * (pw + 10), y + (i // 3) * (ph + 12)
    BL.strip(D, (bx, by, bx + pw, by + ph), t, [src[k].get(c) for k in rk], [(sh(k), src[k].get(c), g[k]['verdict']) for k in ok], fm, note=note)
y += 2 * (ph + 12) + 14

# ---------------------------------------------------------------- laws + concept gate
LAWS = [('OSRS BOSS CONCEPT & SILHOUETTE DESIGN LAWS — ALL UNTESTED (evidence: post hoc, n = 14 graded builds, 20-24 real bosses)', INK),
        ('L1  ONE IDEA, ONE HOOK. Every real boss reads as one sentence (scorpion; armoured gladiator with spear and shield; hooded queen of fire; swimming '
         'leviathan). Kragox = "scorpion, tail arc". Kaelith v5 = horns + crown + pauldrons + cape + halberd + gem: six ideas, none dominant. The hook is a SHAPE '
         '(tail arc, crest, wings), not a colour: accent count and accent dominance did NOT relate to the owner\'s grades.', INK),
        ('L2  THE HEAD IS THE FOCAL POINT AND IT BREAKS THE OUTLINE. Humanoids: never cover it with a weapon, collar, crown or pauldron (head hidden: '
         'front / side views rho -0.93 over our six humanoids, 3/4 view only -0.46; at 3/4 Sol 9 %, Kaelith v5 59 %). Give it a clear brow / jaw / eye silhouette and a value step to its surround (real humanoid '
         'median 11 L*, n = 8; Kaelith v5 0, v2 35). Creatures: carry the head OUT of the mass on a neck (Vorkath reach 0.39 of length; Vaelgor v3 0.30 and walled in by wing slabs).', INK),
        ('L3  FOCUS THE DETAIL; LEAVE REST ZONES. Detail sits in 2-3 zones (head, hook, weapon) with quiet dark planes between: real detail concentration 0.39-0.57 '
         '(p10-p90). Kaelith v3 / v4 / v5 and Arm A spread busy detail everywhere (0.32-0.38, edge density up to 0.129 vs real median 0.092); v1 / v2 (Usable / Close) '
         'were focused (0.48-0.51). (v3, also 0.37, was graded Usable: the law is a tendency.)', INK),
        ('L4  COMMANDING, OPEN STANCE WITH A GROUND ANCHOR. Weight low and wide (feet / claws spread), weapon held to the FLANK or planted, never diagonally across '
         'the body or face; asymmetric hero line (Sol\'s spear vs shield, Vardorvis\'s lean). Negative space between limbs and body reads at 1x (see-through holes '
         'rho +0.83 within our humanoids).', INK),
        ('L5  ONE CONTINUOUS SCULPTED BODY; ARMOUR FITTED INTO IT. Real bosses: median 2 skins, main skin median 99 % (humanoids 94 %), air slit <= 21 %. Our structural defects '
         '(Kaelith v4 / v5, Arm A) are loose plates hovering over a body: 18-74 skins, 14-36 % slit (Board 01, Board 02: P4).', INK),
        ('L6  PROPORTION BEFORE POLYGONS. A creature\'s length / height, neck reach, wing fold and head size are concept decisions; no audit number or surface pass '
         'rescues a squat, neckless mass (Vaelgor v3 passes nearly every construction metric and was still "an ugly npc with a bad design").', INK)]
yy = BL.text_block(D, (46, y + 12), LAWS, 19, INK, width=Wd - 120, gap=4, bold_first=True)
D.rectangle((30, y, Wd - 30, yy + 10), outline=(70, 72, 78), width=2)
y = yy + 30
GATE = [('OWNER CONCEPT GATE — proposed checklist, to pass BEFORE any 3D polygon is made (UNTESTED)', BL.GOOD),
        ('[ ] 1. One-sentence identity and the ONE silhouette hook named (e.g. "a molten wyvern whose wings fold into a burning hood over its head").', INK),
        ('[ ] 2. Turnaround locked: FRONT + SIDE + 3/4 drawings at one scale, with a player figure for size; front / side / top extents written as numbers '
         '(these become the P3 cage\'s silhouette lock).', INK),
        ('[ ] 3. Black-fill silhouette test at ~1x (the in-game size): the hook and the head read with no colour; a stranger can name the creature type.', INK),
        ('[ ] 4. Head plan: brow / jaw / eye shapes drawn; the head breaks the outline in 3/4 AND profile; no weapon, collar or crown crosses it in the idle pose.', INK),
        ('[ ] 5. Stance: idle pose drawn; weapon to the flank or planted; ground contact wide; negative space between limbs and body visible at 1x.', INK),
        ('[ ] 6. Focal map: head + hook + one secondary accent marked; everything else marked as a quiet dark rest zone (value plan, W1-A archetype named).', INK),
        ('[ ] 7. Construction plan: which parts are ONE continuous skin, which armour plates are WELDED onto it (P4), nothing floating; triangle budget per region '
         '(head 2-4x body density).', INK),
        ('[ ] 8. Real-boss line-up: the concept shown beside 3+ real bosses of the same archetype at 1x and 3x; the owner signs "[quoted words withheld]" before modelling.', INK)]
yy = BL.text_block(D, (46, y + 12), GATE, 19, INK, width=Wd - 120, gap=4, bold_first=True)
D.rectangle((30, y, Wd - 30, yy + 10), outline=(90, 140, 90), width=2)
y = yy + 30
B = B.crop((0, 0, Wd, y))
out = W.RENDER / 'board-03-cool-boss-design-grammar.png'; B.save(out); print(out, B.size)
