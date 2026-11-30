# Surface, Detail & Palette Craft Specification (W1-A)

2026-11-28. Research track W1-A (Map topics D0.1, D0.2, D0.3, D2.1). **Every rule here is UNTESTED until the owner
judges an asset built to it.** Passing `surface_audit.py` means an asset is ready to show, never that it is good.

Evidence base: 123 real revision-239 models measured and drawn by the game's own renderer: 40 bosses/creatures,
35 endgame armour/capes, 26 weapons/shields and 22 hero scenery pieces. 99 are from 2020–2025; the 2017–2019 ones
are kept because they are still the endgame reference (Vorkath, ToB, CoX). `data/norms-2020.json` gives the
2020–2025-only medians; they are close to the all-years ones (boss colours 41 vs 39, micro share 0.40 vs 0.46,
L step 4.5 vs 4.0, painted L ≤ 15 7.0% vs 7.1%). Our 12 judged builds
are measured on the same scale. All numbers come from `data/measure.json`, `ramps.json`, `cues.json`,
`palette.json`, `archetypes.json`, `alpha-sample.json`, `textures.json` and `image.json`. Boards 01–04 are in
`render/research-w1a-surface-palette/`.

## 0. What this replaces

| Earlier rule | Status after W1-A | Why |
|---|---|---|
| R2/R5 "≤ 12 colours bosses/helms, ≤ 16 weapons", [quoted words withheld] | **Withdrawn** | Real bosses use 19 / 39 / 66 colours (p10 / p50 / p90) and weapons 3 / 9 / 15. Ornate items go higher (Eye of ayak 37, Akkha 185). The owner already chose Caldera V2-Roll (31 colours, 62% micro-tonal boundaries) over V2-Clean (9 colours, 0%) on **identical geometry**. That is the one owner-judged paint-only A/B we have. |
| [quoted words withheld] (R2 V-rules) | **Narrowed** | It describes armour and steel weapons well: Torva helm uses 9 tones and Justiciar 4 tones per family. It does not describe bosses. Real bosses carry about 10 tones per family, and 46% of their colour boundaries are 1–8 L steps. |
| 0% flat shading; one smooth skin | **Kept** | Re-measured: every real boss, armour and scenery model is 0% flat. Weapons reach p90 5%. |

## 1. Surface "texturing" and crisp detail (D0.1)

**S1. Colour count follows the tonal ramps. It is never a target.** Do not cap it and do not strip it.

| class | colours p10 / p50 / p90 | tones per family p50 | longest ramp p50 | median L step p50 |
|---|---|---|---|---|
| boss | 19 / 39 / 66 | 9.8 | 13.5 tones | 4.0 (p10 2.9, p90 6.7) |
| armour | 8 / 11 / 19 | 5.4 | 6 | 8.3 |
| weapon | 3 / 9 / 15 | 4.1 | 5 | 9.0 |
| scenery | 5 / 11 / 23 | 4.6 | 5 | 4.5 |

**S2. Bosses: micro-tonal boundaries are the main kind of paint boundary.** Of the colour-boundary length on a real
boss, a share of **0.46** (p10 0.28, p90 0.74) is a step of only 1–8 L. Steps of 20 L or more make up 0.23.

Ours on the same measure:

| asset | verdict | micro share | bold share |
|---|---|---|---|
| Kragox | Strong | 0.42 | 0.11 |
| Vaelgor v2 | Usable | 0.08 | 0.63 |
| Kaelith v4 | Clearly below | 0.02 | 0.32 |
| Kaelith v3 | Usable | 0.21 | 0.28 |
| Kaelith v2 | (better than v4) | 0.14 | 0.43 |

Weapons sit at 0.33 and armour at 0.27. The Meridian helm v5 (Yes) has 0.00, so on armour micro-tones are optional.
Bold, flat plates are legitimate there (Justiciar, Torva).

**S3. One hero ramp per boss.** Real bosses put one family on a long ramp of 13–23 tones:

| boss | hero family | tones | L range |
|---|---|---|---|
| Sol | bronze h4 s6 | 22 | 6–64 |
| Branda | h2 s5 | 17 | 10–74 |
| Doom | h0 s5 | 15 | 10–44 |
| Vorkath | bone h16 s0 | 19 | 18–97 |
| Kragox | ember h6 s7 | 23 | 45–80 |

Vaelgor v2's longest ramp is 6 tones and Kaelith v4's is 4.

**S4. Ramps are authored per part. They are spatially coherent but follow no formula.**
- Inside a family, neighbouring faces carry similar L: area-weighted Moran's I is 0.94 on bosses. These are smooth
  bands, not speckle.
- No geometric cue explains them. Across 38 real bosses, the median |r| of L against radial distance, distance to the
  plate border, concavity and part extremity is ≤ 0.06 (`data/cues.json`). This matches R2's finding.
- They lean only weakly toward lighter up-facing faces (median r_up +0.12). Ours lean harder: Vaelgor v2 +0.31,
  Kaelith v4 +0.36, Caldera +0.40, Obelisk +0.57.
- This is a tendency, not a law: Vorkath (+0.30) and Verzik (+0.33) also lean.
- Rule: paint ramps along the anatomy you mean, such as segment rhythm, root-to-tip, lip and notch, as Kragox's
  `build_stage3.py` does. Do not bake the light. The client's Gouraud already brightens up-faces and ridges.

**S5. Do not over-brighten ridges.** On real bosses the convex-crease face sits a median +8 L above the model's median
(p90 +18). Vaelgor v2 is +22, above every real boss but a few: its bone spars and back plates are painted as
highlights on top of what the light already adds.

**S6. About half the visible detail must come from geometry.** In the client renders, the interior detail energy
(Sobel) of the paint-only render divided by that of the geometry-only render:

| | ratio |
|---|---|
| real bosses (p50) | 1.45 |
| Vorkath | 0.88 |
| Yama | 0.97 |
| Kragox | 1.00 |
| Kaelith v4 | 1.66 |
| Vaelgor v2 | 2.06 |
| real armour (p50) | 1.9 |
| real weapons (p50) | 1.05 |
| real scenery (p50) | 1.1 |

Vaelgor v2's high-frequency relief is at the real p10 (0.0048 of the bbox diagonal against p50 0.0069), and its
normal variation is also at p10 (27.9° against 32.8°). Its bold paint stripes are doing work its surface does not.
This is the measurable form of the owner's [quoted words withheld].

Rule: build the breakup in the mesh first, then let the paint follow it. That means spine ridges, plate lips,
segment notches and scale rows. Real crease density (folds ≥ 35°, per √area) is 29 / 44 / 52; Kragox 50, Vaelgor 36.
Crisp folds (35–75°) are about 20% of the edge length.

**S7. Dark lines, not dark stripes.** "Seam" faces are at least 15 L darker than their neighbours. On real bosses they
cover 2.4% of the paint area (p90 5.0%), with a median width of 5.6 u (2.6–13) and a mean drop of 24 L. Only about
35% are recessed, by a mean of −0.25 u: mostly flush-painted lines, as R1 and R5 found for visors and crests.
Vaelgor v2: 6.1% area, 11 u wide, heavy dark stripes. Kragox: 0.6%, because its whole body is already dark.

**S8. Keep smooth shading and avoid slivers** (re-confirmed). Flat faces are 0% on real bosses, armour and scenery.
Real boss slivers run 3.7 / 6.8 / 10.8%.

## 2. Palette and value architecture (D0.2)

**P1. Analogous main families.** The two largest chromatic families on a real boss sit a median **6 hue steps
apart** (34°).

**Clash mass** is the area of a second chromatic family, sat ≥ 2, lying ≥ 16 steps (90°) from the first. It is 0 on
78% of the whole real sample, and its p90 is 0.10. Ours:

| asset | verdict | clash mass |
|---|---|---|
| Kragox | Strong | 0.00 |
| Caldera V2-Roll | Strong | 0.00 |
| Obelisk | Strong | 0.00 |
| Brazier | Strong | 0.00 |
| Meridian helm v5 | Yes | 0.00 |
| Vaelgor v2 | Usable | **0.26** (blue h40 against bone h8, 32 steps = complementary) |
| Kaelith v4 | Clearly below | **0.19** (indigo h41 against magenta h58 s5) |
| Quiver v4 | Usable | **0.28** |

This is the cleanest single separator of our winners from our weak builds in this study. It is UNTESTED as a cause.
- A complementary accent is fine when it is small and bright, or desaturated. Whisperer puts cyan h32 s7 on an h42
  body: 10 steps. Justiciar puts its navy at 9%.
- Kaelith v3 has clash 0 and is still Usable: 85% s0 dead grey with a single hue family. P1 is necessary, not
  sufficient.

**P2. Value architecture per theme.** Ranges are wide across bosses (painted L ≤ 15: p10 0%, p50 7%, p90 46%), so
the budget is set by the archetype (Section 3), not one number.
- The decisive pattern: a dark-themed boss puts its body mass in L ≤ 32. Kragox has 83% there, Yama 94%, Doom 94%. Bright accents stay small: Kragox's ember is 6% of the area.
- Vaelgor v2 (an "ash-wing" eclipse wyvern) has only 52% at L ≤ 32 and 26% at L 56–80. That is 3× the real median
  light share, carried by the large bone areas.
- Kaelith v4 has 0% at L ≤ 15 and 57% mid (33–55), above the real p90 of 46%. It lost the 34% deep share that v2
  had, which explains "Far worse than v2 and v3" better than any geometry metric.

**P3. Saturation restraint scales with the theme.** Mean sat (0–7):
- Volcanic 3.8; Crimson/bronze 4.1; Desert 3.3. Warm themes carry high-sat ramps.
- Astral/abyssal 1.1; Aged steel 0.5. Cool and steel themes are near-neutral.
- Vaelgor v2 (2.2) and Kaelith v4 (2.8) carry warm-theme saturation in cool hues: a saturated blue body with
  saturated complements. That reads as "cartoon".

**P4. Tinted neutrals, not dead grey, on bosses.** S = 0 area on real bosses: p50 7%. Kaelith v3 has 85% (Usable).
Scenery and steel armour are the exception: 0–99% grey is normal there, as R6 found.

## 3. Six OSRS endgame palette archetypes (exact HSL16 ramps; UNTESTED as recipes)

HSL16: hue 0–63 (0–7 red→gold, 8–12 yellow, 16–28 green, 32–36 cyan, 40–44 blue, 48–52 violet, 56–63
magenta→crimson); sat 0–7; L 0–127. In the per-archetype tables, [quoted words withheld] is the area share in the five value
bins (L ≤ 15 | 16–32 | 33–55 | 56–80 | > 80) before the light; [quoted words withheld] is the same after the client light.
Swatches and renders are on board 02.

### A1. Volcanic / Obsidian (Yama, Doom of Mokhaiotl, Tormented Demon, Sotetseg, Eclipse Moon, Maggot King; ours: Kragox)

| | value |
|---|---|
| colours (p10 / p50 / p90) | 24 / 33 / 53 |
| tones per family | 8.5 |
| L step | 5.5 |
| mean sat / loud | 3.8 / 52% |
| top-2 hue distance | 5 |
| painted % | 42 / 40 / 9 / 9 / 1 |
| shown % | 69 / 21 / 7 / 1 / 0 |

Ramps:
- body near-black, warm: h1 s2 L 6, 8, 12, 16 (Yama); h62 s2 L12 (Kragox)
- blood-red mass: h0 s5 L 10, 11, 12, 14, 16 … 36, 44 in steps of 2 (Doom, 15 tones)
- crimson plate: h0 s6 L 0, 12, 14 … 32 in steps of 2, then 86 (Yama)
- ember accent ≤ 6–26% area: h6 s7 L 45 → 80 in 1–2 steps (Kragox, 23 tones); h3 s6 L 16, 36, 38, 52, 62, 72 (Doom)
- horn / bone: h9 s0 L 4, 30, 38, 54, 56, 72 (Yama)

Rule: body ≥ 80% at L ≤ 32; one hot ramp, its brightest tones only on edges and cores; all hues inside h62–h9.

### A2. Aged steel / restrained gold (Torva, Justiciar, Inquisitor, Scythe, Avernic, Twisted bow; ours: Meridian helm v5, Caldera)

| | value |
|---|---|
| colours | 8 / 10 / 15 |
| tones per family | 6.3 |
| L step | 8.8 |
| mean sat / loud | 0.5 / 3% |
| painted % | 14 / 39 / 25 / 21 / 2 |
| shown % | 53 / 26 / 15 / 4 / 0 |

Ramps:
- steel: h0 s0 L 0, 12, 18, 26, 35, 41, 49, 57, 72 (Torva helm)
- plate steel: h0 s0 L 12, 16, 18, 20, 22, 26, 35, 39, 41, 47, 57, 70, 72, 78 (Torva body, 14 tones)
- cool steel: h58 s0 L 0, 49, 61, 74 (Justiciar)
- restrained gold: h6 s3 L 53, 70, 74, 80 (Justiciar)
- navy cloth: h42 s2 L 22, 30, 35
- bow black: h0 s0 L 0, 8, 16, 24, 33, 41, 78, 94 with h12 s7 L 28, 39 accents at 5% (Twisted bow)

Rule: near-black void slits on visible faces (R2); gold ≤ 15–36% and s ≤ 4; bold plate boundaries are acceptable.

### A3. Crimson / bronze / bone (Sol Heredit, Branda, Verzik P2, Oathplate, Dizana's quiver, Blood Moon, Max cape)

| | value |
|---|---|
| colours | 12 / 28 / 65 |
| tones per family | 8.7 |
| L step | 5.0 |
| mean sat / loud | 4.1 / 60% |
| top-2 hue distance | 3 |
| painted % | 16 / 43 / 33 / 7 / 1 |
| shown % | 58 / 30 / 8 / 1 / 0 |

Ramps:
- bronze: h4 s6 L 6, 16 … 58 in steps of 2, then 64 (Sol, 22 tones)
- dark leather: h3 s2 L 14, 20, 22, 26, 28, 30
- pale steel accent: h42 s2 L 38, 40, 42, 62, 68, 78, 88, 94, 108 (4%)
- crimson mass: h2 s5 L 10 … 74 (Branda, 17 tones); h0 s2 L 6, 12, 16, 18, 24
- oxblood plate: h0 s2 L 12, 14, 18, 20, 24, 28, 33, 39, 45 (Oathplate) with h0 s0 L0 voids at 15%

### A4. Astral / abyssal (Whisperer, Nightmare, Blue Moon, Virtus, Voidwaker, Duke Sucellus; the theme Vaelgor v2 and Kaelith v4 reach for)

| | value |
|---|---|
| colours | 12 / 28 / 54 |
| tones per family | 6.8 |
| L step | 5.0 |
| mean sat / loud | **1.1 / 7%** |
| top-2 hue distance | 6 |
| painted % | 16 / 30 / 37 / 12 / 6 |
| shown % | 50 / 27 / 17 / 4 / 0 |

Ramps:
- abyssal body: h42 s1 L 9, 14, 20, 40, 42, 46, 56 … 68, 85 (Whisperer)
- glow accent: h32 s7 L 28 → 86 in 12 tones (Whisperer, 18%, translucent-lit)
- moon armour: h42 s3 L 22 … 104 (Blue Moon, 17 tones) with h37 s3 L 80–104 highlights
- void steel: h0 s0 L 0, 12, 18, 33, 35, 66, 74, 80, 90, 94, 97 with h48 s4 L 20, 37 trim (Virtus)
- void: h0 s0 L 0, 4, 12, 20 with magenta tendrils h60 s7 L 37–68 (Nightmare)

Rule: the body is a low-sat (s ≤ 1–3) cool ramp. One accent, under 20%, at most 10 steps away, often translucent. A
blue body never shares the stage with a saturated yellow/orange family of 25%+ (Vaelgor) or a magenta family of 19%
at s5 (Kaelith v4).

### A5. Desert / gilded, ToA (Akkha, Kephri, Ba-Ba, Tumeken Warden, Masori, Tumeken's shadow, Elidinis' ward, Wardens pillar; ours: Obelisk, Brazier)

| | value |
|---|---|
| colours | 13 / 41 / 117 |
| tones per family | 7.0 |
| L step | **3.5** |
| mean sat / loud | 3.3 / 52% |
| painted % | 13 / 21 / 27 / 27 / 10 |
| shown % | 39 / 29 / 19 / 7 / 3 |

Ramps:
- gold: h5 s7 L 28 → 89 (Akkha, 18 tones)
- sandstone: h5 s2 L 10 → 97 (Ba-Ba, 25 tones)
- shadow black: h63 s0 L 4 → 30 in steps of 2–4 with gold h6 s5 L 33, 35, 45, 47, 55, 59, 64, 78 (Tumeken)
- ward gold: h7 s7 L 47, 57, 59, 61, 64, 70, 88 (Elidinis' ward)

The brightest of the six: 37% of the paint is L 56+.

### A6. Crystalline / venom / frost (Vorkath, Great Olm, Alchemical Hydra, Venator bow, Zebak, Amoxliatl, essence crystals, Noxious halberd)

| | value |
|---|---|
| colours | 6 / 15 / 46 |
| tones per family | 3.8 |
| L step | 4.8 |
| mean sat | 1.6 |
| top-2 hue distance | 12 |
| painted % | 7 / 26 / 30 / 8 / **29** |
| shown % | 34 / 29 / 21 / 10 / 4 |

Ramps:
- ice: h34 s3 L 47, 51, 55, 59, 64, 70 (Vorkath) with bone h16 s0 L 18 → 97 (19 tones)
- olm green: h28 s2 L 12 … 43 with crystal h32 s0 L 12 … 121
- frost: h35 s2 L 74, 86, 88, 92 (Amoxliatl, 89% translucent)
- violet energy: h46 s2 L 33, 41, 49, 53 with glow h48 s5 L 64, 70, 88 (Venator)

Crystal reads are carried by hot L > 80 paint and translucency, not textures.

## 4. Textures, transparency and emissive layering (D0.3)

Details and the atlas are in `TEXTURE-ALPHA-ATLAS.md` and board 03.
- **T1.** Bitmap textures are rare and insets. In 26,606 models from 2018 on, 0.7% carry a texture. Of those, 70%
  cover under half the model; the median is 36% and only 7% wrap more than 90%. They are used for lava (tex 40, 59),
  ice (53), foliage and bark (8, 60, 194, 202, 203, 209, 210), sparkle overlays (34, animated, 94% transparent
  texels) and glass (2).
- In the sample, no real boss, armour or weapon body is textured; only the Infernal cape and the Varlamore oak are.
  Lava and ice insets are framed by near-black bare HSL: frame L median 16 on the lava dragon mask, 0 on the frozen
  whip.
- **T2.** Creature depth comes from soft translucency. 48% of real bosses carry "soft" alpha 1–50 regions (median 9%
  of area): Araxxor 17%, Duke 22%, Olm 21%, Maiden 29%, Muspah 100%. 55% carry glass 51–150 (median 23%), often as
  shells at priorities 0–6 over an opaque core. Vaelgor v2 has none.
- Armour is opaque: no soft alpha, and glass on 6% of pieces. Weapons use glass only (27% of weapons, median 38% of
  area) at priority 10–11, for orbs, limbs and sigils.
- **T3.** Hot cores: 15% of real bosses and 29% of translucent models carry translucent faces at L ≥ 90. This agrees
  with R4: opaque or near-opaque white-hot cores inside faint shells.
- **T4.** Scenery "translucency" is mostly ground-shadow decals: faint 151–253, near-black, on the ground plane
  (Javelin Colossus 26%, the ToA statues). Do not count it as glow.

## 5. Using the audit (`surface_audit.py`)

```
python -I -B surface_audit.py MODEL.bin --cls boss|armour|weapon|scenery [--json out.json]
# in Blender: from surface_audit import blender_audit; rep, flags = blender_audit(obj, 'boss')   (face INT attr 'hsl16')
```

- It prints each key metric beside the real p10/p50/p90 for the class and flags values outside the band.
- It never says pass or fail. Kragox (Strong) is itself [quoted words withheld] on tones per family and mean ramp span.
- Read the flags as questions for the author, against the concept. Never strip colours or flatten a silhouette to
  clear one.
- The flags most associated with our weak builds:
  - `clash_mass` above p90
  - micro-tonal share below p10 (bosses and weapons only)
  - high-frequency relief below p10
  - the value budget far from the chosen archetype (Section 3)

## 6. What the controlled proof showed (details in KRAGOX-BOSS-AUTOPSY.md, board 04)

On frozen Vaelgor v2 and Kaelith v4 geometry, one variable at a time:
- **B (micro-tonal ramps only)** moves the paint metrics into the real range (micro 0.08 → 0.52, colours 12 → 57).
  The picture changes only slightly: visible mottling in the paint-only view, a marginal change lit at 3×, almost
  none at 1×. So micro-tonal paint is necessary for the real-boss look, as Caldera V2-Roll's win suggests, but it is
  not the main lever.
- **E (value architecture only, hue and saturation frozen)** is the largest visible change: a darker body, the bone
  spars and gold separate, a heavier read.
- **C (hue only, L frozen)** fails: moving a mid-value blue to a warm neutral at the same L gives mauve or pink.

My expectation, to be judged by the owner: E and F > B > A > C. If the owner prefers B or C, P2 and S2 are wrong as
stated.
