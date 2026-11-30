# Boss anatomy: where Jagex spends triangles, how the figure is proportioned, how surfaces and joints are built

Private to this machine (cache-derived, revision 239). Study of 2026-11-28 for DECISIONS A-034 (Track 1 and Track 2).
Folder `{ROOT}/studies/research-boss-anatomy/`; boards in `{ROOT}/render/research-boss-anatomy-boards/`.
`P` = `{PYTHON} -I`, run in this folder. Every number below was run; section 6 says what was not.

```
P parts.py KEY..          part tables + part maps (labels, or heaviest bone)          -> data/parts/, render/.../work/parts-KEY.png
P bonetree.py KEY         bone tree with owned vertices (weighted bosses)            -> data/parts/KEY-tree.txt
regions.json              hand-written rules: part -> anatomical region (first match wins)
P segment.py [KEY..]      region per face; region maps                               -> board-02-region-maps.png
P measure_regions.py      Q1 + Q3: budget, face size, folds, seams, rings, shells, marks  -> data/regions.json
P proportions.py          Q2: region-coded copies drawn by the client in the STAND pose -> data/proportions.json
P budget_fit.py           face share ~ surface share law                              -> data/budget-fit.json
P colour_plan.py          mass / dark anchor / accent shares and where they sit       -> data/colour-plan.json
P tables.py               every table quoted here (all rows)                           -> data/tables.md
P standsheet.py, boards.py   stand renders, boards 1, 3-7
P araxxor_check.py inventory|merge|gate|controls|sheet|sheetbody    Q5 (TRACK2-TARGET.md)
```

## 0. Method in one paragraph

Each boss's mesh is the client's own assembled rest (classic) or bind (weighted) mesh (`asset_bone.exe merged`, models
combined and recoloured, labels and bone weights per vertex). Every vertex belongs to a PART (its classic vertex label, or
the bone with its heaviest weight); I wrote rules mapping parts to seven regions (`regions.json`: head / torso / arms
(incl. wings, claws, fore-limbs) / legs (incl. tail, lower body) / props (weapons, shields, loose armour shells) / vfx /
ground) after looking at part maps, bone trees and the stand renders, and checked every boss on board 2. A face with
ordinary alpha 30..253 or the alpha-254 refraction byte is counted as **vfx** whatever it is attached to (its anatomical
home is kept); alpha 1..29 is near-opaque body paint (Araxxor's leg cards at 10, Doom's at 17-18). For proportions each
mesh was re-encoded with every face painted a code colour of its region and drawn **by the client in the boss's own stand
pose** (frame 0) at pitch 0 front and side, and at the game camera's pitch from eight yaws; the region of every pixel is
read back from the colour. Our Warden-General III/IV and Watcher IV are drawn in the real cache stand sequences they borrow
(Tekton's 7476, 10840); the Unsetting's sequences live only in private packed caches, so it is drawn at rest.

The ten named bosses, verified in the cache by the census and the merged-mesh header: Branda 12596, Sol Heredit 12821,
Nex 11278, **the Nightmare 9425** ("The Nightmare", model 39182, base 1888; Phosani's 9416 shares the model), Vardorvis
12223, Akkha 11789 (family A, Track 1); Araxxor 13668, Yama 14176, Doom of Mokhaiotl 14707, Maggot King 15742, and
Vorkath 8061 as the classic beast control (family B, Track 2).

Boards: `board-01-stand-lineup.png` (the eleven as the game draws them), `board-02-region-maps.png` (the segmentation,
for checking), `board-03-silhouette-grammar.png` (region-coded stand pose, all sixteen meshes), `board-04-face-budget.png`,
`board-05-folds-and-seams.png`, `board-06-every-yaw.png`, `board-07-araxxor-target.png`.

## 1. Where Jagex spends triangles (question 1)

**T1. Share of all drawn faces by region** (translucent faces as vfx; all rows in `data/tables.md`):

| boss | fam | drawn faces | head | torso | arms | legs | props | vfx | ground |
|---|---|---|---|---|---|---|---|---|---|
| Branda | A | 2,497 | 16 | 20 | 23 | 12 | 17 | 12 | 0 |
| Sol Heredit | A | 3,872 | 17 | 24 | 20 | 27 | 11 | 0 | 0 |
| Nex | A | 3,050 | 27 | 25 | 23 | 25 | 0 | 0 | 0 |
| The Nightmare | A | 4,041 | 10 | 7 | 6 | 15 | 0 | 36 | 26 |
| Vardorvis | A | 1,995 | 3 | 46 | 4 | 30 | 10 | 7 | 0 |
| Akkha | A | 5,906 | 13 | 9 | 14 | 21 | 23 | 11 | 9 |
| Araxxor | B | 3,730 | 10 | 24 | 0 | 49 | 0 | 18 | 0 |
| Yama | B | 3,070 | 16 | 9 | 49 | 15 | 9 | 3 | 0 |
| Doom of Mokhaiotl | B | 3,810 | 46 | 25 | 23 | 6 | 0 | 0 | 0 |
| Maggot King | B | 3,733 | 4 | 38 | 35 | 12 | 0 | 11 | 0 |
| Vorkath | B | 2,901 | 18 | 24 | 28 | 29 | 0 | 1 | 0 |
| Warden-General III | ours | 3,580 | 13 | 23 | 24 | 29 | 10 | 0 | 0 |
| Warden-General IV | ours | 3,454 | 11 | 22 | 24 | 33 | 10 | 0 | 0 |
| Stone Watcher IV | ours | 2,614 | 17 | 28 | 17 | 38 | 0 | 0 | 0 |
| Unsetting A / B | ours | 3,840 / 4,353 | 4 / 2 | 54 / 50 | 0 | 0 | 16 / 18 | 26 / 31 | 0 |

**T2. The opaque body budget, medians: face % / surface % / density** (density = face share over surface share; 2 =
faces half the average size):

| | head | torso | arms | legs | props |
|---|---|---|---|---|---|
| family A (6) | 17 / 9 / **1.97** | 23 / 22 / 1.17 | 19 / 20 / 1.05 | 27 / 29 / 0.96 | 15 / 22 / **0.65** |
| family B (5) | 16 / 5 / **2.44** | 25 / 20 / 1.09 | 34 / 55 / 0.76 | 15 / 19 / 0.99 | (Yama's axe 10 / 6 / 1.49) |
| ours (WG III, IV, Watcher IV) | 11-17 / 5-13 / 1.4-2.3 | 22-28 / 18-28 / 1.0-1.2 | 17-24 / 19-23 / 0.9-1.2 | **29-38 / 40-46 / 0.65-0.96** | 10 / 7-9 / **1.2-1.4** |

Findings:
1. **The budget follows one law, not a focal multiplier.** Over the 48 body regions of the eleven real bosses, face share ≈
   0.56 × (surface share)^**0.59** (R² 0.72, `data/budget-fit.json`): a region with a quarter of the surface gets about a
   third of its "uniform" face density less than a region with a twentieth. Small parts are cut finer because they are
   small, not because they are important. Against the law, **heads get ×1.18** (family A ×1.30) and **props ×0.73**
   (A ×0.68, B ×0.80); torso, arms and legs sit within ±6%. Family B's legs get ×0.76 (eight spider legs, Vorkath's legs:
   many long thin repeats cut coarsely).
2. **The focal head is a small region cut 2 to 4 times finer.** Head density 1.4 (Sol) to 3.8 (Vorkath); Nex spends
   27% of her faces on 9% of her surface. The exception proves the law: Doom's face IS its body (the mask is 68% of the
   surface) and is cut COARSE (density 0.68), while its small arms (2.54) and insect legs (1.93) are fine.
3. **Props are big and coarse.** Real weapons and shields hold 15-56% of the body surface on 11-29% of the faces
   (density 0.52-0.80): Akkha's shield and spear 56% of surface, Branda's staff and book 25%. Large, few, flat planes.
4. **Effects are a budget line of their own, and it varies by design**: 0-3% (Sol, Nex, Yama, Doom, Vorkath), 7-18%
   (Vardorvis, Akkha, Branda, Maggot King, Araxxor), and the Nightmare spends **62% of her faces on effects and ground**
   (rune ring, pool, floating motes, a 204-face spiral in the rest mesh): her body is only 1,549 faces. Araxxor carries
   the same kind of 204-face spiral (label 5; out of sight in the middle frame of 17 of its 18 sequences, a thin silk line
   in the spawn) and a 380-face alpha-254 refraction dome (its whole second model, 54290).
5. **Ours obey the same law** (k 0.56, head ×1.15, props ×0.80): the face budget is NOT where our bosses differ. What
   differs is the shape the budget is spent on: our Warden-Generals put 29-33% of faces and 45-46% of the surface into the
   legs (coarse, density 0.65-0.72: big plain columns), and their props are small and fine (density 1.2-1.4) where real
   props are big and coarse.

## 2. Proportion and silhouette grammar (question 2)

**T9 (stand pose, front, pitch 0; the first four with props hidden).** Shoulder span = width of torso + arms in the top
fifth of the torso; head height includes crests, crowns, horns and hoods; solidity = silhouette area over its convex
hull (low = open, cut silhouette).

| boss | H/W | shoulder / height | shoulder / waist | shoulder / hip | head height | props height | solidity front / side | notches F/S |
|---|---|---|---|---|---|---|---|---|
| Branda | 2.01 | 0.28 | 2.79 | 1.62 | 0.34 | 0.94 | 0.45 / 0.69 | 5/4 |
| Sol Heredit | 3.23 | 0.25 | 1.86 | 1.51 | 0.32 | 0.47 | 0.53 / 0.33 | 5/6 |
| Nex | 1.43 | 0.22 | 2.00 | 1.06 | 0.21 | - | 0.49 / 0.58 | 7/6 |
| The Nightmare | 1.52 | 0.35 | 3.35 | 0.72 | 0.33 | - | 0.45 / 0.47 | 7/7 |
| Vardorvis | 1.89 | 0.25 | 3.10 | 1.18 | (headless) | 0.78 | 0.47 / 0.43 | 8/6 |
| Akkha | 3.39 | 0.25 | 2.57 | 1.13 | 0.29 | 0.69 | 0.64 / 0.40 | 6/6 |
| **median A** | **1.95** | **0.25** | 2.68 | **1.16** | **0.31** | 0.73 | **0.48 / 0.45** | |
| Araxxor | 0.39 | - | - | - | 0.36 | - | 0.37 / 0.40 | 8/9 |
| Yama | 0.86 | (wings) | | | 0.29 | 0.34 | 0.67 / 0.63 | 9/5 |
| Doom | 0.56 | | | | 1.00 (mask) | - | 0.63 / 0.60 | 6/8 |
| Maggot King | 1.35 | | | | 0.16 | - | 0.58 / 0.57 | 3/5 |
| Vorkath | 0.69 | (wings) | | | 0.46 | - | 0.52 / 0.58 | 5/7 |
| **median B** | **0.69** | | | | 0.36 | | **0.58 / 0.58** | |
| Warden-General III (stand 7476) | 2.03 | **0.46** | 2.48 | **1.99** | **0.13** | 0.42 | **0.65 / 0.75** | 6/3 |
| Warden-General IV, "Close" | 1.86 | **0.53** | 2.90 | **2.40** | **0.13** | 0.43 | **0.65 / 0.73** | 6/5 |
| Watcher IV, "Close" (stand 10840) | 1.84 | **0.48** | 3.45 | 0.97 | 0.26 | - | 0.58 / 0.63 | 6/5 |
| Unsetting A / B, "Clearly below" (rest) | 0.97 / 1.03 | (no limbs) | | | 0.09 / 0.08 (eye) | 1.00 / 0.93 (spikes) | 0.69 / 0.72-0.77 | 8-10 |

**T10. Who draws the outline** (share of silhouette-edge pixels by region, front/side): in family A the TORSO owns only
1-9% of the front outline (Vardorvis 27%, his torso is thorned); limbs, props and head draw the figure: Branda's props
28/23%, Akkha's 45/48%, Nex's wings 50/34%. Family B: Araxxor's legs 79/70%, Maggot King's wings 58/67%, Doom's mask
65/62%. Ours: Warden-General legs 35-37% front and **61% side**, props 22-23% front and **0-1% side** (the weapon
vanishes in profile); the Unsetting's body owns 62-77%: a blob with spikes.

**T11. Every yaw at the game camera (pitch 192, eight yaws).** Real humanoids keep the head at 15-19% of the figure in the
worst yaw and 33-39% in the best (Branda, Sol, Akkha); ours 11% worst, 16-27% best. Silhouette area varies 0.56-0.85
(smallest/largest yaw) on real bosses, 0.42-0.45 on the flat-spread beasts (Araxxor, Vorkath); ours 0.56-0.66: no yaw
collapses on either.

What makes an OSRS endgame boss read as one, in numbers:
1. **A big head unit.** Crest, crown, hood, horns or helm plume make the head 0.29-0.34 of the standing height on five of
   six family-A bosses (Nex 0.21). It is the region cut finest (section 1) and the one that stays readable from every yaw.
2. **A narrow core and an open outline.** Shoulders span only 0.22-0.35 of the height; shoulder/hip 0.7-1.6. The figure
   is opened by things that LEAVE the body: a staff the full height (Branda 0.94), spear and shield (Akkha 0.69), wings,
   claws, branches; front solidity 0.45-0.64 with 5-8 deep notches per view. The torso is almost never on the outline.
3. **A committed, asymmetric stance.** Every real humanoid stands weighted, knees bent, one hand on a weapon or out
   (board 3): Sol's crouch, Branda leaning on the staff, the Nightmare hunched with claws down, Vardorvis with the blade
   arm dragging. The silhouette in profile (side solidity 0.33-0.69) is as open as the front.
4. **Family B is wide and low or one huge mass**: H/W 0.39-0.86 for spider, dragon, winged demon and mask; the locomotion
   or display appendages (legs, wings) draw 58-79% of the outline; the Maggot King alone stands tall (1.35), and its
   outline is its wings.

Why ours felt off, in the same numbers:
- **Warden-General III/IV ("Close").** A human-armour build at twice the real shoulder span (0.46-0.53 of height
  against 0.22-0.35) on narrow hips (shoulder/hip 2.0-2.4 against 0.7-1.6), with a small head (0.13 against 0.31: no
  crest, no plume), standing straight and symmetric in Tekton's stand. The solid block (solidity 0.65 front, 0.73-0.75
  side against 0.48 / 0.45) is drawn by big leg columns (61% of the profile outline), and the weapon disappears in profile.
  That is the [quoted words withheld] read, not a boss figure: a real boss would carry a head unit a third of the height, a
  slimmer core, and a prop or appendage that cuts the profile.
- **Watcher IV ("Close")** is closer: head 0.26 with horns, shoulder/hip 0.97, solidity 0.58; still 0.48 shoulder span
  and legs drawing 43-55% of the outline.
- **The Unsetting A/B ("Clearly below")** has no body plan at all: no head unit (an eye of 0.08), no limbs, a torso owning
  62-77% of the outline, a near-square box (H/W ~1, solidity 0.69-0.77) floating 9-13% of its height above the tile, with
  repeated small spikes (8-10 notches of the same kind). Every real boss in the sample has a head unit and at least one
  class of appendage that draws the outline.

## 3. Edge flow, plane sizing, joints, plates (question 3)

**Plane size and triangle shape (T3).** Median face per region (ten-thousandths of the body surface) runs head 0.6-3.5,
torso 1.0-6.8, arms 0.5-6.6, legs 1.0-5.5. Real triangles are near-regular: median aspect (1 = equilateral) **2.0-2.1 on
heads**, 2.0-2.3 elsewhere. **Our heads are slivers: 2.73-3.04** (Warden-General, Watcher), legs 2.53-2.58: long thin
triangles where a real artist would re-split into rounder ones.

**Folds by region (T4: % of edge length smooth <30° / firm 30-50° / hard ≥50°).** Medians: family A head 67/15/22, torso
60/14/24, limbs 60/11-14/25-29, **props 58/5/36**; family B head 52/18/31, legs 56/13/33 (Araxxor's legs 38/11/51).
- **Props are committed: almost no firm folds** (Sol 3%, Vardorvis 2%, Akkha 6%, Yama 5%; Branda's staff 12% is the
  exception) and 29-47% hard. Ours: **9-16% firm** (Warden-General III 16%), 20-23% hard: weapon facets that neither shade
  smoothly nor read as edges.
- Monstrous bodies fold harder than humanoids: family B heads and legs carry 31-51% hard edges.
- Inward folds of 30°+ inside one paint (the GAP study's "concave", per region): heads ~5% in both families, the torso
  3-5%; the Warden-General IV pushed its torso to 7.5% and legs to 6.5%, above every real median.

**Seams between regions (T5: vertices on the seam · median fold · share of seam length that is a paint change).**
- Real bosses mark where regions meet: **20-50% of the seam length changes paint** (medians: neck ~31%, shoulder ~30%,
  hip ~27%; Branda 39/40/28, Doom 42/47/10, Vorkath 42/52/34). Some seams are pure smooth skin (Nex's neck 0%, 8°).
- **Warden-General III and IV: 0% on all three seams** (neck, shoulders, hips). Their regions meet as a continuous paint
  across a fold. Watcher IV 4/16/16. This is the GAP study's post-hoc lead ("join_line") now measured on the named seams.
- Seam folds: neck 8-47°, shoulder 6-47°, hip 7-40°; the seams do not have a typical fold.

**Rings through limbs (T6: median edges crossing a part at its middle → vertices on the joint to the next part).** Real
limbs carry **about 8-13 edges around a segment and 4-10 vertices at the joint**: arms median ~10 → ~8, legs ~13 → ~9
(Akkha's padded legs 29 → 14). The joint ring is usually SMALLER than the segment ring: the bend is narrowed. Our
Warden-Generals carry **19-20 edges around each arm segment** (2× real) and 8 at the joint; their whole helm is one part
crossed by 63-93 edges. Board 5 shows the result: our limbs are stacks of evenly spaced horizontal rings; real limbs are
fewer, uneven sections with long diagonals.

**One skin, or pieces laid on it (T7).**
- Three ways, all real: **one welded skin** (Nex, Vardorvis, Vorkath, Watcher IV: one shell); **one skin plus near-opaque
  cards** (Araxxor: one 89% shell plus 162 two-triangle cards at alpha 10 on the legs, bristles); **a body plus rigid
  pieces** (Branda: the largest shell is only 44%, legs, apron, staff and book are separate; Akkha: shield and spear
  1,232 faces in 7 pieces; Doom: two 391-face mask halves).
- **How a plate sits without looking stuck on**: Sol's 258-face chest plate comes within 0.4 units of the chest, has 39
  vertices within 3 units of it, and 82% of its vertices follow the SAME bone as the skin under them; it moves with what
  it covers. Akkha's shield and spear touch the hands (0.9-2.1 units, 42-110 vertices within 3 units) and are rigid props.
  The Nightmare's leg pieces sit at 0.2-0.6 units, fully in contact. Real held props may float free in the bind pose
  (Yama's axe 68 units, Maggot King's 556-face piece 83 units) because the animation puts them in place.
- **Ours**: Warden-General III/IV build 13-16 pieces (908-1,194 faces) at 2.0-2.2 units, but **0% (IV) to 36% (III)** of
  their vertices follow the part of the skin under them. Plates that ride a different label than the limb they cover
  slide over it in motion; that is a mechanical cause of [quoted words withheld].

**Painted marks at game size (T8).** Small contrasting islands are 103-905 per real boss; the median mark is 7-22 px at
game size and fewer than 5% are under 2 px on any boss, ours included. Sub-2-px noise is not what separates us; our
marks are fewer (88-376) and larger (17-25 px median).

**Colour plan (`data/colour-plan.json`).** The surface split into a quiet MASS (not dark, not accent), a DARK ANCHOR
(painted lightness under 20 of 127) and an ACCENT (saturation 5+, lightness 30+, outside the main hue family or its top
tones):

| | mass | dark anchor | accent | accent densest on |
|---|---|---|---|---|
| Branda / Sol / Nex | 0.43 / 0.70 / 1.00 | **0.44** / 0.14 / 0.00 | 0.12 / 0.16 / 0.00 | props / legs / - |
| Nightmare / Vardorvis / Akkha | 0.61 / 0.83 / 0.65 | **0.34** / 0.13 / 0.02 | 0.05 / 0.04 / 0.32 | legs / head / props |
| Araxxor / Yama / Doom | 0.44 / 0.37 / 0.48 | **0.47 / 0.57 / 0.35** | 0.09 / 0.06 / 0.17 | head / arms / legs |
| Maggot King / Vorkath | 0.44 / 1.00 | **0.56** / 0.00 | 0.00 (red cap: head ×58) / 0.00 | head / head |
| **median real (11)** | 0.61 | **0.34** | 0.06 | |
| Warden-General III / IV, Watcher IV | 0.85 / 0.81 / 0.92 | **0.04 / 0.12 / 0.05** | 0.11 / 0.08 / 0.03 | legs / legs / head |
| Unsetting A / B | 0.73 / 0.91 | 0.07 / 0.03 | 0.20 / 0.06 | |

Six of eleven real bosses carry a third to over half of their surface in near-black darks; all five of our judged builds
carry 3-12%. A friend of the owner called the watcher's colours dull (FINDINGS 104); this is the measured form of it:
**no dark anchor**, so the mid tones have nothing to read against. Where the accent sits varies (props, head, legs, arms):
there is no single [quoted words withheld] rule in this sample.

## 4. Each boss in one line (what the numbers say it is built as)

- **Branda**: a slim figure (shoulders 0.28 of height) with a head unit a third of her height, leaning on a full-height
  staff; built as separate rigid segments (largest shell 44%), half her surface near-black.
- **Sol Heredit**: one gold mass (0.70), a crest that doubles his head, a chest plate laid tight on the chest bone,
  trident and shield as big coarse props; crouched, profile solidity 0.33.
- **Nex**: one welded skin, 27% of faces in the head, wings drawing half the front outline; no props, no darks.
- **The Nightmare**: 1,549 body faces inside 2,492 faces of pool, rune ring, motes and spiral; claws and legs draw 80% of
  her outline; contrast 500 in the definition.
- **Vardorvis**: headless body (3% head); torso + back thorns 46%; the branch-blade arm is the prop; outline drawn by
  thorns, blade and legs.
- **Akkha**: five-model package: crested head, 56% of the surface in shield and spear, a ground disc stack.
- **Araxxor**: 59% of opaque faces in eight legs (and 162 bristle cards), a fine head (density 2.2), coarse carapace;
  wide and low (H/W 0.39); legs own 79% of the outline; a hidden spiral and a refraction dome as built-in effects.
- **Yama**: wings and arms 50% of faces; huge scale (160); dark anchor 0.57 with a red mass; the axe floats free in bind.
- **Doom**: a mask that is 68% of the surface cut coarse, with fine small arms and insect legs; H/W 0.56.
- **Maggot King**: a segmented grub standing out of a host; wings 40% of faces and 63% of surface draw the outline;
  half of it near-black; the red cap is the accent.
- **Vorkath**: classic beast: wings 28%, legs 29% of faces, head cut 3.75× finer than average.

## 5. What this does and does not tell an author

These are construction facts of eleven real bosses. They say what real ones share and where our judged builds sit outside
them. They do not say that matching them makes a boss good: no owner verdict has yet been tied to any number here. The
rules drawn from them are in `DESIGN-RULES.md`, every one marked UNTESTED.

## 6. Honest limits

- **Regions are my rules** (`regions.json`), checked by eye on board 2, not ground truth. Choices that move numbers: Doom's
  mask counted as head; the Maggot King's grub body as torso and only its red cap as head (head 4%); Vardorvis' branch-blade
  as props and his back thorns as torso; capes as torso; Sol's skirt strips as legs; wings as arms; the Unsetting's spikes
  as props (A: parts of 24 vertices or fewer). Translucent faces are counted as vfx (alpha 30+); their anatomical home is in
  `regions.json` -> `translucent_home`.
- **Pose**: proportions are frame 0 of the stand only. The harness camera is the client's perspective camera, not
  orthographic. Our Warden-Generals stand in Tekton's borrowed stand (their own pose was never authored); the Unsetting
  at rest.
- **Taper and shoulder measures** assume a humanoid torso; they are left blank for family B where they mean nothing
  (Yama's and Vorkath's "shoulders" include wings). Shoulder span counts the arms beside the top fifth of the torso, so
  pauldrons count.
- **Rings** are PCA slices of each part at its middle and vertex counts on part-to-part seams: a proxy for cross-sections,
  not a reconstruction of edge loops. Joints between parts are counted only for parts of 12+ faces.
- **Pieces**: contact is measured on the rest/bind mesh; weighted bosses are measured in their spread bind pose (props
  float there). "Same part" for weighted bosses means sharing any bone.
- **Colour plan** thresholds (lightness 20, saturation 5, lightness 30) are mine; hue families are 8 fixed sectors.
- **Sample**: 11 real bosses and 5 of our builds. Medians, not laws. Nothing was compared with the official client.
- **Not looked at**: animation (how joints actually bend in motion), effects outside the NPC model (spot animations,
  projectiles), arenas.
