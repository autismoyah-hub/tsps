# JAGEX-CRAFT: what separates our "Close / Usable" originals from Jagex's best endgame bosses and gear

Status 2026-11-28 (sitting 2026-11-30-f, FINDINGS 109). Private to this machine (cache-derived pictures and numbers).
Folder `{ROOT}/studies/research-jagex-craft/`. `P` = `{PYTHON} -I`.
Every rule below is UNTESTED until an asset built to it has been judged by the owner. The owner's eye is the test.

```
PREREG-palette.md        the 8 colour measures and the test, written before any value was computed
P palette_study.py render | measure | board   -> data/pictures/, data/palette.json, data/palette-stats.json, palette-board.png
P posthoc_palette.py     POST-HOC chroma / lightness structure -> data/palette-posthoc.json (labelled post hoc)
P form_study.py measure | board               -> data/form.json, form-board.png (descriptive only)
```

Boards (open at 100%): `{ROOT}/render/research-jagex-craft-proof/palette-board.png`,
`.../form-board.png`, `.../inscene-boss-proof.png`, `.../equip-board-proof.png`, `.../inscene-check-nex-prison.png`.

## 0. The short answer

1. **Colour is NOT what separates us, at least not as [quoted words withheld].** None of the 8 pre-registered measures
   separates; all 8 point the wrong way (ours are, as a group, MORE saturated and MORE contrasted than real). What the
   numbers and the swatches show instead is a **structure** our originals lack: real endgame bosses are built on a
   **dark, warm or neutral base** (largest colour cluster L* median 8.8; 6 of 10 below L* 10) carrying **small,
   strongly saturated accents** (chroma p95 median 46; 7 of 10 at 44 to 54). Our two "Close" creatures sit INSIDE the
   real band on almost everything but at its weak-accent end with a **mid-value cool blue base** (Warden-General IV
   chroma p95 22, base L* 13.6 neutral; watcher IV chroma p95 26, base L* 20 blue): that is the likeliest content of
   [quoted words withheld]. The Unsettings (graded [quoted words withheld]) are **outside the real band the other way**:
   saturated all over (median chroma 38 to 45 against a real maximum of 28; 45 to 57% of pixels vivid against a real
   maximum of 33%). The Astrolabe Pack is **busier than every real piece of gear**, not duller (4 hue families against
   1 to 2; chroma p90 37.6 against 4.3 to 29.7).
2. **Form is where the gap is seen**, and it is construction, not placement. Real bosses taper, cut daylight between
   limbs and body, break the outline with one long diagonal (spear, staff) and are asymmetric left to right; the
   Warden-General IV is a wide symmetric block with merged limbs, the Unsettings a solid mass. Our ground pack is a box
   with a flat lid: 59% of its surface is square to its own axes and 43% faces straight up, against 1 to 8% and 1 to 14%
   on the diving apparatus and both Ava's devices; real ground items are NOT tilted either (all within 4 degrees): they
   read as [quoted words withheld] because the FORM is slumped and irregular, not because the object is rotated.

## 1. Gap 1: palette vibrancy and material contrast (pre-registered, `PREREG-palette.md`)

Pictures: HIGH-RES 3x, client NPC path (`quality_npc.exe`) for creatures, client player path (`craft_pose.exe`) for gear
(item pixels only: those that differ from the bare figure), front and rear three-quarter, mean of the two.

### 1.1 Result: 0 of 8 separate; all 8 point the wrong way

| measure | REAL median (p10..p90), n 16 | OURS median, n 6 | AUC (pred. dir.) | perm. p | ours on our side | separates |
|---|---|---|---|---|---|---|
| V1 `sat_mean` | 0.34 (0.14..0.50) | 0.38 | 0.38 | 0.82 | 3 of 6 | no (wrong way) |
| V2 `chroma_p90` | 28.1 (14.7..47.0) | 36.1 | 0.38 | 0.82 | 2 of 6 | no (wrong way) |
| V3 `L_range` (p95-p5) | 40.9 (28.4..61.9) | 45.9 | 0.38 | 0.81 | 3 of 6 | no (wrong way; GAP's P3 failed too) |
| V4 `neutral_share` (C* < 10) | 0.62 (0.26..0.83) | 0.23 | 0.25 | 0.96 | 2 of 6 | no (wrong way) |
| V5 `accent_dE` | 47.1 (28.8..60.9) | 50.5 | 0.34 | 0.87 | 3 of 6 | no (wrong way) |
| V6 `accent_dL` | 32.3 (17.0..51.5) | 40.0 | 0.41 | 0.75 | 3 of 6 | no (wrong way) |
| V7 `hue_families` | 2.0 (1.75..3.0) | 2.25 | 0.45 | 0.65 | 3 of 6 | no (wrong way) |
| V8 `focal_contrast` (L* p99 - median) | 38.2 (27.0..48.8) | 48.7 | 0.27 | 0.95 | 2 of 6 | no (wrong way) |

Descriptive, real bosses (10) against our creatures (5): the one direction that holds is `hue_families` (AUC 0.70: real
2.5, ours 2.0); `neutral_share` is the clearest WRONG way (real 0.47, ours 0.05: three of our five have almost no
neutral pixels). The pack against six real gear pieces (n = 1, no test): above the real maximum on chroma p90, accent
dE, accent dL, hue families, focal contrast; mean saturation 0.48 against 0.08..0.34.

**Honest reading.** The "dull" lead, as a claim that our originals are less vibrant than Jagex's, is NOT supported:
the group is not duller, and the two originals the owner liked best (watcher IV, Warden-General IV: "Close") are the
least saturated of ours while the two the owner rejected ([quoted words withheld]) are the most. Saturation as such does not track the
verdicts here.

### 1.2 What the swatches show (POST HOC, not counted; `posthoc_palette.py`, `palette-board.png`)

| | base cluster L* (largest k-means cluster) | chroma median C50 | chroma p95 C95 | vivid share (C* >= 40) | median L* |
|---|---|---|---|---|---|
| REAL bosses, band (min / median / max) | 1.2 / 8.8 / 29.6 | 3.5 / 11.1 / 27.8 | 20.6 / 46.4 / 54.1 | 0.00 / 0.09 / 0.33 | 5.1 / 15.2 / 31.6 |
| Warden-General IV ("Close") | 13.6 (neutral) | 3.7 | **22.0** (low end) | 0.02 | 20.2 |
| watcher IV ("Close") | 20.2 (blue, hue 254) | 10.2 | **26.3** (low end) | 0.03 | 22.2 |
| star hound III | 30.0 (blue, hue 284) | 21.4 | 35.6 | 0.00 | **33.2** (above) |
| Unsetting A ("Clearly below") | 30.6 (gold) | **44.8** (above) | **77.1** (above) | **0.57** (above) | **42.9** (above) |
| Unsetting B ("Clearly below") | 18.3 (orange) | **37.9** (above) | **64.4** (above) | **0.45** (above) | 27.6 |

What a real endgame palette is, read off the board: a near-black or very dark warm base (Akkha, Araxxor, Branda,
Vardorvis, Yama, Oathplate, Torva; the Nightmare's near-black violet), one body hue a step lighter, and ONE small
saturated accent family (Tekton's and Branda's orange glow, the Nightmare's teal, Araxxor's green and orange, Sol's red
crest on gold). Gear is even more restrained: Torva C50 1.9, Oathplate 6.3, Justiciar 5.6, Ava's assembler one muted
green-grey with one red eye. The pattern of ours: either no dark base and no strong accent (WG IV, watcher IV: the
"dull" reading), or no base at all because everything is saturated (Unsetting A/B, hound III's all-blue).

In scene (`inscene-boss-proof.png`) the Warden-General's mid-grey and blue sits on the Colosseum sand with nothing in it
as dark as Branda's body or as bright as Sol's crest; the gold marks are 1 to 2 pixels at 1x. In Nex's prison
(`inscene-check-nex-prison.png`) Unsetting A's orange-brown checker reads as patchwork against the grey arena, while Nex
reads as a dark purple figure with a pale bone accent.

### 1.3 Palette rules (UNTESTED; for the next pre-registration and for briefs)

- P1. Build the value structure first: a DARK base (largest paint group L* about 5 to 15 on the lit 3x render, warm or
  neutral) under one lighter body hue. Check with `palette_study.py`-style numbers against the real band above.
- P2. ONE accent family, small and strong: about 2 to 15% of the drawn pixels at C* >= 40, placed at the focus (face,
  chest core, weapon head). Not two competing accents; not accents spread as trim on every plate.
- P3. Do not saturate the whole body: median chroma inside the real band (about 4 to 28). Outside it is what the two
  rejected Unsettings share.
- P4. Equipment: at most two hue families plus metal neutrals; median chroma under about 13 (real gear 2 to 13).
- P5. Every accent must survive at 1x in the in-scene board: at least 3 x 3 native pixels, value-separated from the
  body. Look, do not count.
- Next test (pre-register before measuring anything new): base-cluster L*, chroma p95 and vivid share, as BANDS
  (inside the real band vs outside), on a corpus with more owner verdicts.

## 2. Gap 2: non-primitive form language (descriptive; GAP's dead silhouette measures not repeated)

Seen on `form-board.png` (black silhouettes from the 3x pictures, scaled to one height), `inscene-boss-proof.png` and
`equip-board-proof.png`; mesh numbers in `data/form.json`.

### 2.1 Bosses: what the real silhouettes have that ours do not

| feature | Sol Heredit | Branda | Nex | Tekton | Warden-General IV | Unsetting A / B |
|---|---|---|---|---|---|---|
| taper (narrow at one end) | narrow legs to a crest | thin limbs to a horned crown | wasp waist, legs to points | spike crown to a base | wide at shoulders AND hips; a block | crescent: a solid mass |
| daylight between limbs and body | yes, both arms | yes, both arms and legs | yes, wings and legs | yes, arms | almost none: arms merged with torso and pads | none |
| one long diagonal breaking the outline | spear (and trident) | staff | wing blades | sword held low | short weapon held at the hip | none |
| left/right asymmetry | shield one side, spear the other | staff one side | wings differ in pose | weapon one side | near mirror | rotational |
| focal point | red sun crest and shield disc | glowing chest and flame tips | pale face and chest | orange eye slit and chest | small gold star on the chest | the eye (lost in the checker) |

Mesh numbers, honestly: the [quoted words withheld] number does NOT support "boxy" for bosses: real Sol 0.76, Branda 0.68,
Vardorvis 0.47, Tekton 0.43 against Warden-General IV 0.09 (real creatures are cut in hard square-on slabs and flat
flames; ours are bevelled at 45 degrees). The boxiness the owner sees on the Warden-General is the bevelled box and the
silhouette without taper or daylight, which GAP.md already named ([quoted words withheld], "a rectangular outline with no
taper") and which no whole-mesh number has caught. Do not chase a number for it; look at the black silhouette.

### 2.2 Worn and ground equipment

| | axis-aligned area | flat-top area | lift (height / long side) | tilt (principal axis) | turn on the tile |
|---|---|---|---|---|---|
| OURS Astrolabe Pack, ground | **0.59** | **0.43** | 0.47 | 4 deg | 35 deg |
| Diving apparatus 7535, ground | 0.01 | 0.01 | 0.36 | 1 deg | 36 deg |
| Ava's accumulator 10499, ground | 0.03 | 0.07 | 0.48 | 3 deg | 28 deg |
| Ava's assembler 22109, ground | 0.08 | 0.14 | 0.53 | 3 deg | 9 deg |
| real chest armour, ground (Torva, Oathplate, Justiciar) | 0.22 to 0.33 | 0.15 to 0.22 | 0.39 to 0.44 | 0 deg | 0 to 2 deg |
| OURS Astrolabe Pack, worn | **0.55** | 0.08 | 1.15 | 43 deg | 7 deg |
| real back pieces, worn (12758, 34628, 20423) | 0.17 to 0.32 | 0.11 to 0.12 | 1.20 to 1.32 | 45 to 78 deg | 5 to 8 deg |

Reading: our pack's ground model is not lying flatter (lift 0.47 is inside 0.36 to 0.53) and is already turned on the
tile; what differs is that it is a box with a flat lid and a straight cylinder. The three real ground pieces have almost
no plane square to their own axes and almost no flat top: the diving apparatus is a slumped sack with the hose falling
over it, the accumulator a rounded lump with a hood and a red eye, the assembler a hump. Worn, the real back pieces lean
back with the body (tilt 45 to 78 degrees, rounded sack, hose curving over the shoulder); ours stands upright (43)
with a flat panel face, a straight tube and strap loops standing clear of the body (daylight where real pieces sit
close).

Capes are a different class (Fire / Infernal cape ground = one flat plane: axis and flat-top 0.74 to 1.00): the ground
rules below are for objects with volume, not capes.

### 2.3 Form rules (UNTESTED)

- F1 Silhouette taper. Name the narrow end and the wide end of the black shape at 1x. A boss that is widest at both
  shoulders and hips, or a pack that is a rectangle, fails before paint.
- F2 Daylight. At the played camera there are gaps between at least one arm and the body, and between the legs.
- F3 One long diagonal and one asymmetry. A prop, limb or crest that crosses the outline diagonally, carried on one side.
- F4 Focal hierarchy. One focus (face, chest core or weapon head) that is both the brightest accent (P2) and the most
  detailed form; everything else quieter.
- F5 No primitives left as primitives. Every box, slab and cylinder that survives the blockout is broken: the lid
  bulges or sags, edges are uneven, a cylinder bends or tapers, straps wrap and press into the form. For equipment:
  under about 0.15 of the surface square to the model's own axes and under about 0.15 facing straight up (the three
  real back pieces: 0.01 to 0.08 and 0.01 to 0.14); check with `form_study.py`'s `numbers()`, then LOOK.
- F6 Ground staging. A ground item is the object dropped and settled: slumped under its own weight, straps and hoses
  fallen across it, a rounded underside, a silhouette with no straight edge longer than about a third of its length.
  Rotating a box on the tile is not staging (ours is already turned 35 degrees and still reads as a slab).
- F7 Worn posture. A back piece leans with the back (principal axis 45 to 80 degrees from the ground plane on the rest
  figure) and sits close to the body; no straps standing clear of the shirt.

## 3. Limits (what this did not and cannot establish)

- No owner verdict has been tied to any of these numbers. Two "Close" and two "Clearly below" creatures line up with
  [quoted words withheld], which is a lead from four assets, not a finding.
- Palette pictures: one pose per subject (stand frame 0; the Unsettings' own sequences are not in the source cache, so
  rest pose); Doom of Mokhaiotl overflows its 900 px cell (its pixels are all Doom's, measured as drawn); the Nightmare's
  stand frame is small in its cell (17,000 pixels). Translucent faces are drawn as the client draws them. Gear is on
  the standard male figure only.
- The colour test treats bosses and gear as one REAL group (as pre-registered); gear is more muted than bosses, which
  pulls the real medians down. The boss-only and gear-only lines are descriptive.
- Form numbers are descriptive on 3 to 10 items per question; the boss "axis-aligned" number is not interpretable and is
  reported only so nobody tries it again.
- The ground pictures use flat checker tiles (the client's ground-item light and placement, not a map square).
