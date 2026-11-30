# PAINT-STUDY: how real top-tier Jagex models bake shading into per-face HSL

Status 2026-11-28 (after sitting 2026-11-30-h). Private to this machine (cache-derived numbers). Folder
`{ROOT}/studies/tools-blender-craft/`. Every rule drawn from this is **UNTESTED** until an asset built
to it has been judged by the owner. Nothing here is acceptance.

```
blender -b --factory-startup --python-exit-code 1 --python paint_study.py -- measure   -> data/study.json  (8 s)
P paint_study.py textures                                                             -> data/textures.json (+ renderer check)
P paint_study.py table | detail                                                       the tables below
```
`P` = `{PYTHON} -I -B`. Blender 5.2.2 LTS (bundled numpy, mathutils BVHTree).

## 1. What was measured, on what

**Real (13).** Equipment (male worn models, item recolours applied): Dizana's quiver 28951 (worn 50822, ground 52244),
Ava's assembler 22109 (worn 34628, ground 35041), Torva full helm 26382 (49446), Torva platebody 26384 (49450), Masori
body (f) 27238 (45258), Justiciar chestguard 22327 (35359), Oathplate helm 30750 (56300), Oathplate chest 30753 (56304).
Bosses: Sol Heredit 12821 (52580/82/78/85), Branda 12596 (55951), Araxxor 13668 (54289/90).
**Ours (6), with verdicts.** Quiver v3 worn + ground (Rework; measured on the bare-HSL controls, whose face HSL is
identical to the textured exports), Astrolabe pack v2 worn + ground (Rework; controls), Eclipse Archon B v2 (Close),
Kragox (Strong).

Per drawn opaque face: raw HSL; outward normal (y up); normalised height; the client's own light term; **openness**
(cavity/AO: share of a 48-ray cosine hemisphere that escapes within 0.22 x the model diagonal, `craftgeo.cavity`,
BVHTree, deterministic); signed dihedrals of its edges (convex ridge +, concave crease -). Materials: (hue, sat) pairs
merged greedily by area (hue within 2, sat within 2; s = 0 is one grey family); materials under 4% of area or 10
faces are skipped. All statistics area-weighted. Winding: the cache's (b-a)x(c-a) is outward in its own y-down frame
(checked: positive outward score on all 19 models once y is flipped AND winding reversed; the first run, without the
reversal, had all 19 negative, which is how this was found).

## 2. Findings

### 2.0 The mechanism (client source + a render test)

- A bare face is shown at `L_shown = L_painted x brightness / 128` (`model_light.rs` `shade`), one light
  `(-50, -10, -50)`: nearly horizontal (its up component is 0.14), no shadow, no ambient occlusion. **A dark face has
  almost no light range to show**: at L 12 the whole lit swing is a few steps. Shading has to be painted.
- A **textured face ignores its HSL completely**: `shade` returns brightness only. Render test (`data/textures.json`):
  the worn textured Quiver v3 with every textured face's lightness forced to 2, then to 120: **0 of 8,999 drawn pixels
  changed** (craft_pose, yaw 896, focal 1344).
- Real paint is **not** tied to the engine's light: r(L, client light term) inside a material is 0.02 (equipment
  median) and 0.02 (bosses). Paint is not "compensating" or "reinforcing" the light; it is its own design.

### 2.1 Within-material lightness spread and directional ramp

| | main material p10..p90 L (span) | tones | r(L, up) | up minus down faces | r(L, height) |
|---|---|---|---|---|---|
| Dizana's quiver, leather 2.3 | 20..47 (27) | 12 | +0.02 worn / +0.45 ground | +3 / +16 | (model) +0.31 / +0.36 |
| Dizana's quiver, gold 6.7 | 33..74 (41) | 6 | +0.45 / +0.33 | +16 / +13 | |
| Torva full helm, grey 0.0 | 0..49 (49) | 9 | +0.51 | +29 | +0.39 |
| Torva platebody, grey 0.0 | 18..47 (29) | 14 | -0.02 | -1 | +0.16 |
| Justiciar chest, silver 58.0 | 12..74 (62) | 5 | +0.50 | +50 | |
| Oathplate chest, red 0.2 | 12..39 (27) | 9 | +0.35 | +6 | |
| Ava's assembler, metal 10.0 | 0..92 (92) | 13 | -0.16 | -25 | |
| Sol Heredit, body 4.6 | 18..48 (30) | 22 | +0.09 | +2 | |
| Araxxor, body 0.1 | 10..22 (12) | 9 | +0.02 | +1 | |
| **OURS Quiver v3, leather 4.1** | **11..20 (9)** | 8 | 0.00 / +0.53 | 0 / +4 | |
| **OURS Astrolabe v2, body 42.0** | 9..29 (20) | 6 | +0.08 / +0.37 | +3 / +10 | |

Model medians (area-weighted over materials): r(L, up) equipment **0.18** (real p10..p90 -0.01..0.43), bosses 0.05;
r(L, height) equipment 0.23. Reading: real gear paints a **wide** ramp inside one material (spans 21-62 on gear, our
Rework quiver 9) and on armour/metal the up-facing and upper faces are clearly lighter (Torva helm, Justiciar,
Oathplate); leather/cloth and bosses use facing weakly. It is a lean, not a rule: Torva's body and Ava's metal go the
other way. **Real main materials sit mid-value**: equipment model median L 20-49 (Dizana 28-33); our quiver 20
(leather 15), astrolabe 14-16.

### 2.2 Cavity / crevice darkening

| | exposed minus occluded (openness quartiles), L steps | crease faces minus rest |
|---|---|---|
| Justiciar silver (s0) | **+43** | -8.5 |
| Ava's assembler metal (s0) | **+38** | **-29** |
| Sol's silver (s0) | **+29** | **-17** |
| Torva helm (s0) | **+24** | -2.5 |
| Masori trim 5.1 | +24 | -13 |
| Dizana's leather | **-6.5 / -12** (occluded LIGHTER) | -8 |
| Masori gold 6.5 | -16 | -2 |
| Branda body | -4.5 | +4 |
| OURS Quiver v3 steel 40.1 | +7 | **+22.5** (creases LIGHTER: polished chamfers inside the collars) |
| OURS Quiver v3 leather | +1 | -3 |

Model medians r(L, openness): equipment 0.25, bosses 0.28, ours 0.11. **Cavity darkening is a metal technique**: every
neutral (s 0) metal measured paints exposed faces 24-43 steps lighter than occluded ones. Leather and gold do not
(Dizana's is reversed: the inside of the mouth and strap undersides are lighter). Creases are darker on most real
materials (equipment median -3, metals to -29). Our quiver's steel is the inverse (creases +22).

### 2.3 Hue and saturation along the ramp

Neighbouring faces of one colour family (hue within 6, both sat >= 2) whose lightness differs by >= 4, length-weighted:

| | darker face hue step | darker = toward red/magenta end | darker less saturated / more saturated |
|---|---|---|---|
| Dizana's quiver | -1.3 | 0.71 of pairs (never the other way) | 0.33 / 0.20 |
| Branda | -1.1 | 0.65 | 0.58 / 0.11 |
| Sol Heredit | -0.6 | 0.53 | 0.35 / 0.23 |
| Araxxor | -0.4 | 0.52 | 0.44 / 0.03 |
| Masori body | -0.5 | 0.10 | 0.37 / 0.35 |
| Justiciar | -0.4 | 0.13 | 0.11 / 0.27 (opposite) |
| **OURS quiver, astrolabe** | **0** | 0 | 0 / 0 (one hue and one sat per part) |

Real darker faces step **one hue index down** (for these warm hues: toward red) and usually **drop saturation**; no
real model warms its shadows toward yellow. Neutral metals (Torva, Oathplate: s 0-2) have no hue to shift. Ours never
shift. (Hue [quoted words withheld] = lower index on the 64-step wheel; for hue 2-6 materials that is the red end.)

### 2.4 Trims, bevels and seams

- **No bevel highlight lift.** Ridge (convex) faces against flat faces of the same material: Dizana gold -22, leather
  -12, Justiciar silver -16, Sol silver -9.5; equipment median +0.9; only Ava's metal lifts (+26). Real rims are as
  often a darker trim as a lighter one. (`osrs_paint` therefore ships rim lift 0 or negative.)
- **Paint changes inside flat areas** (edges folding < 8 degrees, same material): real equipment **0.08-0.25** of that
  edge length (median 0.18; Torva body 0.25); **ours 0.01-0.05**. At folds >= 30 degrees real 0.20-0.56, ours 0.46-0.60.
  Ours changes paint only at folds and paints every plane flat: this is the measurable face of "flat constant HSL
  per part".
- **Contrast across material seams** (mean |dL| over edges between materials): real 12.6-32.4 (median ~23); **Quiver
  v3 38.6 worn / 35.1 ground** (brass L 76 against leather L 15). Boundary faces vs interior faces of a material: sign
  varies (-6.5 .. +9.7) on real models: no seam-darkening rule.
- Value budget (Kragox's terms: dark L < 20, accent s >= 5): real gear dark 0.02-0.44 (Dizana 0.02); quiver v3 0.41,
  astrolabe 0.57-0.69.

### 2.5 Texture vs bare HSL on small equipment

- **0 of the 13 real models use any texture.** Census (tools-textures-alpha REPORT.md, item definitions with a male
  worn model): cape slot 19 of 374 items textured (5%: IDs 12, 18, 40, 59, 88), body 0 of 619, head 3 of 1049, weapon
  0.8%. **Texture 95 is used by no worn item.**
- Tile 95 (sprite 4377): texel luminance mean 0.250, **sd 0.018** (near flat), definition average colour HSL
  (0, 0, 32): **neutral grey**. On Quiver v3 it replaced 60% of the ground model's area (the leather's hue-4 ramp of
  8 tones, L 11-20) with one neutral grey modulated only by the near-horizontal engine light. Tile 11: sd 0.028,
  neutral (5, 0, 35). Why it read muddy: (1) the painted ramp is discarded (2.0), (2) the hue goes neutral, (3) the
  texel contrast left is ~2% luminance, (4) the faces are 3-4 units across, so at 1x a face covers a handful of
  pixels (Stage 3: texture changed 74 pixels at game zoom in the hero view).
- Where texture can work: a LARGE, exposed, flat-ish panel, with a texture whose own hue matches the material and
  whose texel contrast survives (warm hide 32: avg (5, 3, 37), sd 0.028; wood 20: sd 0.102; 0: sd 0.068), accepting
  that those faces lose the painted ramp. On the quiver the selective rule (openness >= 0.75, fold <= 12 deg, face
  >= 0.4% of area) found only 5-6% of the area; the board shows that variant barely differs from bare HSL.

## 3. Rules for osrs_paint (UNTESTED)

R1 Paint the ramp: one material = 6-12 tones, p10..p90 span 20-30 L on gear (wider on polished metal), mid-value
base (gear main material L ~24-50). R2 Lean the ramp up on armour and metal (r(L, up) 0.3-0.5), weakly on leather and
bosses (0-0.2); never by the engine's light. R3 Darken occluded faces strongly on neutral metal, weakly or not at all on
leather/gold; darken creases. R4 One hue step down and one saturation step down on the darker faces of a hued
material. R5 No bevel highlight lift by default. R6 Vary paint inside flat areas (target 0.10-0.25 of flat edge
length), tone by plane, no splinters. R7 Keep cross-material seam contrast in 12-32 L (a 60-step jump reads as a
sticker). R8 No texture on small gear by default; if used, only on large exposed panels, with a matching-hue,
contrasting texture, and the bare-HSL control rendered beside it.

## 4. Limits

- 13 real models, chosen by hand (top tier). Bands are min..max or p10..p90 of that set, not population statistics.
- Materials by a hue/sat rule: Ava's assembler's grey metal (hue 10, s 0) spans L 0..92 and probably holds two
  substances; Masori splits into many small materials. The equipment medians are soft.
- Openness has no body around a worn item (measured alone), and its reach (0.22 x diagonal) is one choice; Dizana's
  [quoted words withheld] may partly be faces that face the absent body.
- Hue-shift pairs need sat >= 2 and a hue family; three real equipment pieces have too few pairs (n/a).
- Paint only. The lit picture was not measured here except the renderer check and the proof board's item-pixel L*.
