# ARMOUR-CRAFT: how revision-239 end-game helms and armour sets are built, measured

Status 2026-11-28. Private to this machine (cache-derived numbers and pictures). Folder
`{ROOT}/studies/research-armour-craft/`; boards in `{ROOT}/render/research-armour-craft-proof/`.
Every authoring rule drawn from this is **UNTESTED** until an asset built to it has been judged by the owner.
Nothing here is acceptance.

`P` = `{PYTHON} -I -B`, run in this folder.

```
P armour_study.py helms|pieces|items|scale|test   the survey -> data/helms.json, pieces.json, items.json, scale.json, test.json/.md
P label_map.py                                    vertex labels and priorities of real pieces -> data/labels.json
P tables.py                                       every table below -> data/tables.md
P armour_recipes.py table|validate                ARMOUR_RECIPES; repaint real geometry -> data/recipe-validation.md
P armourcheck.py WORN.bin --slot helm|body|legs [--ground G.bin] [--female F.bin] [--pair OTHER.bin]
P armourcheck.py --calibrate                      the checker on every real and judged piece -> data/calibration.md
P boards.py 1|2|3                                 the proof boards
```
`armlib.py` holds the loaders and every measure. `PREREG.md` fixed the nine tested measures before any helm was measured.

## 0. What was measured

**Helms (20).** Accepted by the owner (ACC, 6): Torva full helm 26382, Oathplate helm 30750, Justiciar faceguard 22326,
Neitiznot faceguard 24271, Serpentine helm 12931, our Meridian helm v5 (Strong). Rejected (REJ, 8): Umbral A, B, C,
Meridian v4-a/b/c, v3-a, v2-a. Real but unjudged (REF, 5): Inquisitor's great helm 24419, Masori mask (f) 27235, Virtus
mask 26241, Ancestral hat 21018, Armadyl helmet 11826. Unjudged ours: Umbral A2 (HELM2's test helm, never shown).

**Sets (8 real + 2 ours).** Torva 26384/26386, Justiciar 22327/22328, Oathplate 30753/30756, Inquisitor's 24420/24421,
Masori (f) 27238/27241, Virtus 26243/26245, Ancestral 21021/21024, Bandos 11832/11834; Meridian v5 cuirass and legs
(Strong) and the Umbral set ([quoted words withheld]).

**Complete items (28).** Every helm, body and legs above: male and female worn models, ground/inventory model,
chathead models, icon fields (`data/items.json`).

IDs were read from the revision-239 definitions (`research-items/data/items.jsonl`). Correction to the brief: **Torva
platelegs is 26386** (26385 is not it; 30304 and 33194 are later variants with other models).

Conventions: worn space, game units, y up (feet 0, collar ~164, crown of the bare head 196, front of the face z -20).
Pixels at game size: **1.73 px per unit** at zoom 300 (Torva helm, 30 units wide = 52 px; `data/scale.json`); close
zoom 130 = 4.13 px per unit. So 1 square unit = 3.0 px at game size.

## 1. The verdict test (pre-registered): nothing separates, a third time

Nine measures of the face, the crest, creases and paint were fixed in `PREREG.md` before measuring (HELM3 had asked
for face-construction measures). Rule as HELM3: correct direction, leave-one-out 12 of 14, and Umbral C called rejected.

| measure | ACC band | LOO /14 | C called REJ | survives |
|---|---|---:|---|---|
| `sig_paired` (crest parts mirror-paired or self-symmetric) | 0.00..1.00 | 5 | yes | no |
| `visor_framed` (void edge bordered by lit helm) | 0.00..0.94 | 8 | yes | no |
| `visor_recess` (void depth behind its rim) | -0.30..2.83 | 5 | no | no |
| `visor_rim_contrast` (rim L minus void L) | 21..72 | 10 | yes | no |
| `void_straight` (void outline in straight runs) | 0.87..0.96 | 5 | no | no |
| `fold_concave` (edge length creased <= -30 deg) | 0.06..0.17 | 10 | no | no |
| `flat_paint_change` (paint change inside flat areas) | 0.10..0.28 | 6 | yes | no |
| `cavity_dL` (open minus occluded L on the main metal) | -0.5..42.7 | 7 | no | no |
| `plate_big_share` (area in plates of >= 4 % each) | 0.04..0.50 | 8 | yes | no |

**0 of 9 survive** (expected by chance 0.06; `data/test.md` has every value). With HELM2 (713 measures, one clean
family that C then passed) and HELM3 (0 of 17), three studies agree: **the earlier rejected helms are measurably
unlike the real ones, and Umbral C is not.** C fixed every measured gap (folds, darkest paint, stand-off, stripes)
and sits inside the accepted band on everything this study measures except three numbers that real helms also
reach: face count 386 (Masori 402), paint change inside flat areas 0.07 (Inquisitor 0.07) and contrast across
materials 8.6 (Armadyl 2.0). One amendment was made before the test, on references only (A1 in PREREG: the
research-fit shell rule deleted colour-0 faces, which are the real visor voids).

What the earlier rejects (v2-v4, Umbral A/B) DO share, for the record: darkest paint L 4-10 (every real helm reaches
L 0), fold45 under 0.214 (accepted 0.27+), concave creases 0.01..0.08 (accepted 0.06+; C 0.17), and v2-a/v3-a sit
4-8 units off the head. `armourcheck.py` flags these (section 6).

## 2. The helm, measured (descriptive bands; ACC = accepted 5 real + v5)

### 2.1 Envelope: how the helm sits on the head

| | ACC band | REF band | notes |
|---|---|---|---|
| width / bare head (22) | **1.27..1.55** | 1.18..3.05 | 28..34 units with the signature; Ancestral's brim 3.05 |
| height / bare head (32) | 1.19..1.50 | 1.09..2.12 | |
| depth / bare head (24) | 1.29..2.08 | 1.33..2.67 | faceguard's wings 2.08 |
| convex hull / bare head's | 1.61..3.40 | 1.65..6.07 | |
| lowest point (height) | **161..165** | 156..169 | the front edge meets the collar (164) |
| top (height) | 201..212 | 196..237 | crown 196: the signature rises 5..16 |
| front of the helm (z) | -20..-26 | -22..-39 | face plane 0..6 in front of the face (-20) |
| stand-off median / p10 | **0.3..2.3 / -1.7..1.0** | 0.2..7.1 | on the head, not round it (PLAYER-GEAR H1 confirmed) |
| stand-off brow / temple / cheek | -0.2..2.0 / -0.4..2.2 / -1.1..2.1 | | |
| stand-off crown / jaw / nape | 0.2..3.0 / -0.1..4.1 / 1.0..6.9 | | the nape flares (neck guard) |
| head covered | 0.96..1.00 | 0.85..0.99 | |

Masori (4.2) and Virtus (2.3) masks and the Ancestral hat (7.1) stand off like hoods and hats: the [quoted words withheld] rule is
a war-helm rule. Umbral C (2.0) and every Meridian helm since v4 are inside.

### 2.2 The face (visor) at the front

Void = shell pixels painted L <= 12 inside |x| <= 10, height 168..192 (front raster, 4 px per unit).

| helm | void area (u2) | parts | top / bottom | largest part h x w | rim minus void L | lit frame share | construction (by eye, board 01) |
|---|---:|---:|---|---|---:|---:|---|
| Torva | 81 | 1 | 186 / 168 | 18 x 16 | 72 | 0.94 | one black T in a light raised face plate |
| Oathplate | 82 | 6 | 184 / 168 | 10.5 x 5 | 33 | 0.87 | dark fanged grille in dark lacquer |
| Justiciar | 24 | 2 | 185 / 182 | 3 x 6.8 | 61 | 0.36 | two black slits under a gold star, pale plate |
| Neitiznot faceguard | 46 | 2 | 185 / 182 | 3 x 9 | 59 | 0.00 | one black visor band; the bars below are steel |
| Serpentine | 99 | 7 | 185 / 168 | 13.5 x 7 | 21 | 0.72 | dark fanged mouth, yellow eyes (glow 21 u2) |
| Meridian v5 | 48 | 5 | 186 / 173 | 4.5 x 8 | 26 | 0.43 | barred grille under a brow band with a jewel |
| Inquisitor (REF) | 20 | 2 | 183 / 180 | 3 x 6 | 37 | 1.00 | two slits in a plain dark mask |
| Masori (REF) | 58 | 1 | 186 / 178 | 8 x 16 | 24 | 0.55 | black face band, red eyes (glow 8 u2) |
| Umbral C (failed) | 67 | 6 | 189 / 168 | 5.5 x 4.8 | 48 | 0.58 | (by eye) pale soft face slab, small slits, no frame edge |

Read across the table:
- **The top of the void sits at 184..186 on every accepted helm** (the brow line; the bare head's eyes are at ~182).
  Umbral C's is 188.8, the highest of all 20.
- The void is **painted, not carved**: recess behind the rim -0.3..2.8 units on the accepted helms. The black of Torva's
  T is colour 0 at nearly the depth of its frame; depth did not separate (`visor_recess` 5/14).
- Two constructions cover the accepted helms: **one big dark shape** (Torva T, Oathplate and Serpentine grilles, 81..99
  u2 = 240..300 px at game size) or **thin black slits in a pale plate** (Justiciar, faceguard, 24..46 u2, slits 3 units
  = 5 px tall). Both read at 1x (board 01, game-size row). C's face is neither: its dark is split into six small parts.
- Glow is rare and tiny: Torva 3 u2 (9 px), Masori 8, Serpentine's yellow eyes 21. Justiciar's 2.4 is gold trim.

### 2.3 The signature (crest, horns, fins, wings)

Parts more than max(3.5, stand-off + 3) units outside the bare head. Widths are the median medial-axis width of the
signature's own silhouette (front / side); x1.73 = pixels at game size.

| | ACC band | notes |
|---|---|---|
| share of shell area | 0.12..0.47 | Oathplate's plume and fins 0.47; v5 0.12 |
| rise above the crown (196) | 5..16 | REF Virtus 17, Ancestral 41 |
| reach behind the skull (z 4) | 7..21 | |
| share of the front / side silhouette | 0.04..0.34 / 0.16..0.41 | |
| median width front / side (units) | 1.0..4.0 / 1.0..3.6 | 1.7..6.9 px / 1.7..6.3 px |
| thin share (< 2 units) front | 0.02..0.99 | Torva's fins seen edge-on are 1 unit (1.7 px) and read fine |
| mirror-paired or self-symmetric share | 0.00..1.00 | **does not hold as a rule**: 3 of 6 accepted helms have unpaired parts |

Torva and the faceguard are fully paired (fins, wings); Justiciar (0.00), Serpentine (0.13) and Oathplate (0.48) are
not. Caution: Justiciar's 0.00 is probably partly my measure (its ring of crown spikes merges into one component that
is not mirror-exact within 1 unit); I did not hand-check every component. Umbral C's crescent is measured as two
unpaired horns of different size (areas 99 and 182, at x -8 and +11): the measure sees what HELM3's eye saw, but real
accepted helms carry unpaired parts too, so the number cannot say whether an asymmetry is designed or a mistake.

Minimum width: on the real helms a blade seen EDGE-ON may be 1 unit (1.7 px); seen broadside it is 2..6 units. Below
1 unit in its broad view a blade becomes a broken line at 1x (v4-a's front width 0.5 units = 0.9 px is the only helm
under the band).

### 2.4 Form: polygon budget and folds (shell, welded two-face edges, length-weighted)

| | ACC band | REF band | REJ (earlier five) | Umbral C |
|---|---|---|---|---|
| faces | 214..377 | 139..402 | 224..382 | 386 |
| flat-shaded render type | 0..0.04 | 0 | 0..0.05 | 0 |
| flat < 8 deg / soft 8..30 | 0.17..0.38 / 0.25..0.37 | | | 0.24 / 0.26 |
| firm 30..50 deg | 0.09..0.19 | 0.09..0.14 | | 0.14 |
| sharp > 50 deg | 0.24..0.40 | 0.20..0.31 | 0.02..0.17 | 0.36 |
| > 45 deg (HELM2) | 0.27..0.44 | 0.21..0.33 | 0.03..0.21 | 0.39 |
| concave <= -30 deg | 0.06..0.17 | 0.02..0.08 | 0.01..0.06 | 0.17 |
| plates (joined under 20 deg) | 73..132 | 41..101 | 36..66 | 152 |
| share in big plates | 0.04..0.50 | 0.25..0.75 | 0.47..0.70 | 0.08 |

Real helms: every face smooth-shaded (render type 0), a quarter to two fifths of the edge length folded over 50 degrees,
a tenth creased inward. C has the most plates of any helm (152) and almost no big ones (0.08; only Oathplate is lower,
0.04, a spiky helm): the measured face of HELM3's [quoted words withheld], but Oathplate shows a small-plate helm
can be accepted.

### 2.5 Paint (shell; HSL lightness 0..127)

| | ACC band | REF band | notes |
|---|---|---|---|
| darkest L | **0..2** | 0 | every real helm reaches colour 0 (the void); v2-v4 stopped at 8-10, Umbral A at 4 |
| colours | 8..22 | 7..27 | |
| main material median L | 24..76 | 16..72 | dark steel 24-28 (Torva, Oathplate), pale 61-76 (Justiciar, faceguard) |
| main material span p10..p90 | 19..84 | 29..78 | Torva 49 (incl. void), steel alone 18/26/49 |
| r(L, up) main | 0.01..0.51 | | |
| open minus occluded L | -0.5..42.7 | | metal: Torva +24, faceguard +43 |
| crease faces minus rest | **-36..-2.6** | | creases are darker on every accepted helm |
| paint change inside flat areas | 0.10..0.28 | 0.07..0.26 | C 0.07, A2 0.08, v3-a 0.03 |
| mean dL across materials | 15.5..43.8 | 2.0..18.0 | |
| area painted L <= 20 | 0.01..0.44 | 0.00..0.44 | |

Per-material ramps with the voids removed (`data/materials.txt`): Torva steel 18/26/49 (8 tones, open +14, crease -9);
Torva platebody 18/22/47 (14 tones); Justiciar silver 49/61/74 and gold (6,3) 53/74/80; faceguard 35/76/119 (open +36,
crease -29); Oathplate red lacquer (0,2) 12/24/33; Masori leather (6,5) 28/41/59. Every real neutral steel is s 0.

## 3. Armour sets (male worn, bind pose)

### 3.1 Body: shoulders, chest, waist

| | real band (8 sets) | Meridian v5 (Strong) | notes |
|---|---|---|---|
| faces | 336..759 (Bandos 732) | 812 | |
| shoulder width / bare (150..166) | 1.14..1.43 | 1.32 | Oathplate 1.14 is the slimmest |
| pauldron overhang past the bare arm (x > 33) | 2..8 (Bandos 23) | 5 | pauldrons stay close to the arm |
| pauldron top (height) | 160..182 | 168 | Virtus robe 160; Bandos 182 |
| clearance over shoulders, median / p90 | -0.1..3.5 / 2.8..14.8 | 5.0 / 10.7 | v5 stands off more than any real set |
| clearance chest / waist | -0.3..2.4 / **-1.5..0.7** | 2.8 / 1.2 | the waist hugs the body on every real set |
| waist / chest width | 0.85..1.24 | 0.92 | |
| chest relief p90-p10 | 1.8..6.6 (Bandos 30) | 2.2 | |
| central emblem / motif area | 30..318 u2 (90..950 px) | 200 | Torva 238 (14 x 23), Justiciar 70, Virtus 318 |
| fold > 45 / concave | 0.18..0.36 / 0.05..0.12 | 0.22 / 0.09 | |
| paint change inside flat areas | 0.02..0.25 | 0.13 | |

### 3.2 Legs

| | real band | Meridian v5 | notes |
|---|---|---|---|
| hip width / bare | 1.00..1.24 | 1.29 | |
| clearance waist / hips / thigh | 0.0..4.4 / 0.5..3.5 / 1.8..6.0 | 1.0 / 3.5 / 0.3 | |
| clearance shin | plate -0.9..1.5; robes 7.8..11.4 | 1.0 | |
| hip layers (surface layers crossed front-on, 98..115) | 2..4 median | 3 | tassets and skirts: 2 layers on plate, 3-4 on Justiciar, Masori, Ancestral |

### 3.3 Seam, labels and priorities (what keeps a set from tearing or flickering)

- **Overlap at the waist**: body lowest point 92..114, legs top 114..121; overlap 0..7 (Bandos 24, its skirt).
  Near-coplanar body/legs face pairs on the SAME priority: **0 on every real set** (a few coplanar pairs exist, always
  on different priorities). Our v5 set: 0 / 0.
- **Priorities.** Helms: the shell on 6 (Torva 192 of 214 faces), small inner faces on 5, Justiciar / faceguard /
  Serpentine put most faces on 7; a few faces on 0..4, 8 or 9 (Masori, Virtus, Ancestral). Bodies: an under-layer on **3** and the outer plates on **10**
  (10 is sorted by depth in the actor draw; real share of faces on 10: 0.27..0.67). Legs: **1** (and 0, 2; Inquisitor 4).
  So in the actor draw (no depth test between the figure's faces) the body's outer plates always draw over the legs'
  top edge, and the legs never fight the body.
- **Vertex labels** (what the animation moves; `data/labels.json` gives the height and x range of every label):
  helm 1 (head: nearly every helm vertex), 2 (neck ring at 164), 3 (jaw), 49 and 69 rare. Body 8 (torso, height
  107..171), 2 (collar), 4 / 5 / 30 / 86 (waist band 114..126), 17..26 (arms: 21/25 upper arm and shoulder, 18/24
  elbow, 19/22 forearm), 27/28/67/68 (wrist). Legs 29 (pelvis), 30 / 5 (waist), 31..44 (thighs, knees, shins, feet
  edges), small helpers 57, 76..83, 89, 90, 166, 167. The brief's guess "chest 8, arms 9/11, legs 16+" is wrong on
  arms and legs: copy the labels of the nearest real piece by position (`tools/label_armour.py` already does this).

## 4. Complete item: female, ground, chathead, icon (`data/items.json`, board 02)

| | helms (10) | bodies (8) | legs (8) |
|---|---|---|---|
| female model id same as male | 0 | 0 | 0 |
| female same topology (a moved / reshaped copy) | 3 (Virtus, Masori, Oathplate) | 0 | 1 (Torva) |
| female / male extent x, height, z | 0.71..0.94, 0.90..1.03, 0.69..0.96 | 0.73..0.95, 0.87..1.06, 0.88..0.97 | 0.85..1.00, 1.04..1.09, 0.81..1.07 |
| female centre minus male, height | **-6.5..-2.0** (median -4; Armadyl +0.5) | -6..-1 | +2..+3 |
| inventory model faces / worn | 0.53..1.04 (modern plate helms 0.87..0.98) | 0.17..1.04 (modern 1.01..1.04) | 0.53..1.02 |
| ground resting | upright, base at height -4..+1 (Ancestral -10) | **lying on its back**: 23..33 high, 47..65 long | lying flat |
| chathead model / worn extent | **3.0..5.0x** (median 4.2) | - | - |
| chathead faces / worn | 1.00..1.77 | - | - |
| chathead same id male / female | 6 of 10 | - | - |
| icon zoom | 540..1236 (plate helms 540..984) | 854..1480 | 854..2000 |
| icon xan | 22..215 (Virtus 2047) | 432..568 (~90 deg: seen from the front of a lying body) | 279..555 |

- Female forms are separate models, narrower (Justiciar chest 0.73 of male width), and the female head sits ~4 units
  lower; a female helm is the male helm scaled about 0.9 in x and z and moved down 2..6.5, or re-modelled. Do not
  apply a uniform scale (ITEMS.md: waist, wrists and ankles move).
- Ground: the inventory model IS the ground model. Helms stand upright with the base near height 0; bodies lie on
  their back with the front up; legs lie flat. On modern sets the inventory model has the worn model's face count
  (1.0x): it is the worn mesh posed, not a reduced copy.
- Chathead: a separate model at ~4x the worn size with up to 1.8x the faces, in dialogue space (ITEMS.md section
  "Making a dialogue helm" has the registration). Male and female share it on 6 of 10 helms.

## 5. Paint recipes (`armour_recipes.py`, UNTESTED)

`ARMOUR_RECIPES`: `helm_dark_steel` (0,0,27) spread 30; `plate_dark_steel` (0,0,25) spread 28, 12 tones, calibrated on the
Torva platebody; `bright_steel` (0,0,61); `polished_steel` (0,0,74) spread 60; `dark_lacquer` (0,2,25); `gold_trim`
(6,4,66); `blue_cloth` (42,2,32); `hide_plate` (6,5,41); `pale_robe` (6,1,64); `visor_frame` (0,0,60); `void` flat
colour 0; `eye_glow` flat (48,6,38); `lining` flat (0,0,10). Each line in the file names the real piece it came from.

Validation: the same real geometry repainted by the recipes (`data/recipe-validation.md`, board 03):

| piece | | p50 | span | r(L,up) | open-occl | crease | flat change |
|---|---|---:|---:|---:|---:|---:|---:|
| Torva helm | real / recipe | 26 / 29 | 49 / 40 | +0.51 / +0.63 | +24 / +25 | -11 / -12 | 0.14 / 0.21 |
| Torva body | real / recipe | 22 / 24 | 29 / 28 | -0.02 / +0.06 | +6 / +9 | +3 / -3 | 0.25 / 0.20 |
| Justiciar helm | real / recipe | 61 / 64 | 25 / 24 | +0.01 / +0.00 | +14 / +16 | -12 / -17 | 0.15 / 0.20 |
| Oathplate helm | real / recipe | 24 / 28 | 21 / 20 | +0.29 / +0.58 | +7 / +10 | -3 / -8 | 0.10 / 0.09 |
| faceguard | real / recipe | 76 / 79 | 84 / 61 | +0.16 / +0.55 | +43 / +35 | -36 / -36 | 0.10 / 0.14 |

The numbers come close. **By eye (board 03) they do not all come close**: the recipe paints Torva's light face plate,
which frames the black T at L 49..72, mid-dark, so the face loses its frame. The steel ramp is driven by facing,
openness and creases, and Torva's frame is none of these: it is a decision. Hence `visor_frame`, a separate part the
author tags. With it the rim lightens but the whole face plate does not (board 03, `torva_helm_framed`). Repainting
Umbral C with the recipes made it darker and dropped its pale crescent trim (the trim fell into the grey family); the
recipes do not rescue C, which agrees with section 1: C's problem is not paint numbers.

## 6. The checker (`armourcheck.py`)

FAIL only for hygiene that every real piece obeys (vertex labels outside the real slot's set, priorities outside the
real set, a ground model floating more than 3 above the tile). LOOK for anything outside the band of real items
(core = accepted, wide = every real one). NOTE for things accepted helms do too (an unpaired crest part).
Calibration (`data/calibration.md`):

| | FAIL | LOOK |
|---|---:|---:|
| 10 real helms | 0 | 0 (by construction: the bands are theirs) |
| Meridian v5 (Strong) | 0 | 1 (darkest paint L 2) |
| earlier rejects v2-a, v3-a, v4-a/b/c, Umbral A, B | 0 | 2..11 each |
| **Umbral C (failed)** | 0 | **0** |
| Umbral A2 (never shown) | 0 | 0 |
| 8 real bodies / legs | 0 | 0 (1 LOOK on Torva and Inquisitor legs: zero-area faces) |
| Meridian v5 body / legs (Strong) | 0 | 5 / 3 (stands off more than any real set) |

So: the checker catches the mistakes of 2026-11-25..27 and **does not catch what failed C**. It is a guard against
known faults and a way to put real numbers beside a new piece, nothing more. The v5 set, graded Strong, is outside
the real body bands on 5 lines: those lines describe the game, not the owner's limit.

## 7. What the eye sees and the numbers do not (opinion, board 01)

At game size, front and three-quarter, the accepted helms each show **one face figure that reads in a few pixels**:
Torva's black T inside a light plate, Justiciar's two black slits under a gold star, the faceguard's black band,
Serpentine's dark mouth under yellow eyes, v5's barred grille under a lit brow band and jewel. Umbral A and C show a
mid-grey slab with small dark marks; the crescent is the loudest thing on the helm. This is HELM3's reading again
(a face with no decided frame; a lopsided crescent; a patchwork of small planes). I could measure pieces of it (C's
void top is the highest of 20 helms; its dark is split into six parts; its crescent is two unequal unpaired horns;
its big-plate share is 0.08), but each number has an accepted real helm beside C, so none of them is a rule.

## 8. Limits

- The verdict groups are HELM3's: 6 accepted (one of ours) and 8 rejected (five from one design line). Everything
  except section 1 is descriptive.
- Bind pose only. No motion measures; the owner judged C in motion and in an outfit.
- Void = painted L <= 12 in a fixed face zone; Serpentine's and Oathplate's voids include their fanged mouths.
- Signature components: welded-vertex components of faces past a radial threshold. Ring crests (Justiciar) can merge
  into one non-symmetric component; I did not check each component by hand.
- Clearance rays are horizontal from the body axis; pauldrons above the arm are measured by bounding box only.
- Female numbers are from extents and centres, not from vertex correspondence (most female models are different meshes).
- Chathead and icon numbers are from the definitions and model extents; I did not render our own chathead or icon.
- The recipes were validated on numbers and by eye on five real pieces; nothing painted with them has been judged.
