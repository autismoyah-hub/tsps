# Pre-registration: palette vibrancy and material contrast (written 2026-11-28 BEFORE any value was computed)

Lead being tested: sitting 2026-11-30-e, a friend of the owner found watcher IV's colours dull (FINDINGS 104); the
owner's verdicts call our originals "Close" / "Usable" but not Jagex quality (FINDINGS 109). Question: do our recent
originals differ from real endgame bosses and gear in the COLOURS ON SCREEN, and if so, how?

## Corpus (fixed now)

- REAL bosses (10): Branda 12596, Sol Heredit 12821, Nex 11278, the Nightmare 9425, Doom of Mokhaiotl 14707, Yama 14176,
  Araxxor 13668, Vardorvis 12223, Akkha 11789, Tekton 7541.
- REAL gear (6): Torva platebody 26384, Oathplate chest 30753, Justiciar chestguard 22327, Neitiznot faceguard 24271,
  Ava's assembler 22109, Diving apparatus 7535. (Torva / Oathplate / Justiciar are sets; the chest piece is measured,
  the largest painted area. Decided before measuring.)
- OURS (6): Warden-General IV, watcher IV, star hound III (the owner preferred III to IV), the Unsetting A, the
  Unsetting B, the Meridian Astrolabe Pack (worn).

## Pictures (fixed now)

- Bosses / creatures: `quality_npc.exe` (the client's NPC path, tools-render-quality), HIGH-RES 3x lens (focal 768),
  distance fitted so each creature's height fills about 75% of a 900 x 900 cell, pitch 128, two views: yaw 192 (front
  three-quarter) and yaw 1216 (rear three-quarter), the stand sequence's frame 0 where the cache has the sequence
  (the Unsetting's own sequences are not in the source cache: rest pose). Pixels = every pixel not equal to the
  harness background.
- Gear: `craft_pose.exe` (asset_pose.rs, the client's player path), the standard male figure, stand 808 frame 0,
  HIGH-RES 3x at the close lens (focal 1344), aimed at the slot, yaws 192 and 1216. Pixels = those that differ from the
  bare figure drawn identically AND are not background (the item's own visible pixels).
- Colour conversion: sRGB 8-bit -> CIELAB (D65, OpenCV float path); HSL saturation by the standard HLS formula.

## The 8 measures (no others will be tested; anything else is labelled post hoc)

| id | name | definition | predicted (real vs ours) |
|---|---|---|---|
| V1 | `sat_mean` | mean HSL saturation of the pixels | real HIGHER |
| V2 | `chroma_p90` | 90th percentile of CIELAB chroma C* | real HIGHER |
| V3 | `L_range` | L* p95 minus L* p5 (NB: close to GAP's P3 `depth_close`, grey p90-p10, which FAILED on creatures; tested again because the lead is about colour; expected to fail again) | real HIGHER |
| V4 | `neutral_share` | share of pixels with C* < 10 | real LOWER |
| V5 | `accent_dE` | k-means, k = 5, on the pixels' Lab (seed 0, 6 inits, at most 40,000 pixels sampled with seed 0); primary = the largest cluster; accent = among clusters with share >= 3%, the one farthest from the primary; value = Delta E 76 (Lab distance) primary to accent | real HIGHER |
| V6 | `accent_dL` | the same pair: absolute L* difference | real HIGHER |
| V7 | `hue_families` | of pixels with C* >= 10, hue angle (Lab) in 12 bins of 30 degrees; number of bins holding >= 5% of them | real HIGHER |
| V8 | `focal_contrast` | L* p99 minus median L* (how far the brightest marks stand above the body) | real HIGHER |

## Test (fixed now)

- Main comparison: REAL 16 against OURS 6, each subject's value = mean of its two views.
- A measure SEPARATES if all hold: (1) the direction is the predicted one; (2) AUC (probability that a random real
  subject lies on the real side of a random ours subject) >= 0.80; (3) permutation p (20,000 label shuffles, one-sided,
  seed 0) <= 0.05; (4) at least 5 of the 6 ours lie on the ours side of the midpoint between the two medians.
- Expected false separations by chance at these settings: about 0.4 of 8 if the measures were independent; they are
  correlated (V1 / V2 / V4), so fewer independent chances.
- Secondary, descriptive only: real bosses (10) against our creatures (5); the pack against the 6 real gear (n = 1, no
  test). A wrong-way result is reported as such.
- Nothing is adjusted after seeing values; if a picture is broken (an empty mask, a missing model), it is reported and
  that subject is dropped, never re-framed to change a value.

## What this cannot show

The owner's eye judges the whole asset in scene; colour statistics of isolated renders can at most point at a cause.
A measure that separates is a candidate brief line (UNTESTED until an asset built to it is judged by the owner).
