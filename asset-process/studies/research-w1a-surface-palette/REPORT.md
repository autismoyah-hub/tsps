# REPORT: W1-A, wide-sample surface "texturing", crisp detail, depth, texture/alpha and endgame palettes

2026-11-28. Folders: `{ROOT}/studies/research-w1a-surface-palette/` (code, data, documents) and
`{ROOT}/render/research-w1a-surface-palette/` (the four boards).

Environment:
- Revision-239 cache; the game's own renderer (`client-build/.../examples/asset_npc.exe draw`).
- Python 3.13.17, NumPy 2.5.5, Pillow 13.0.0 (venv `{ADAPTER_DIR}`); Blender 5.2.2 LTS for the audit smoke
  test only.
- Nothing left this machine. No image generation, paid API or GPU.
- Nothing outside the two W1-A folders was written. Earlier tracks' modules (r2lib, itemlib, objlib, env_study,
  fxlib, r2_image) were imported read-only; r2lib's work and data paths were redirected into this folder.

**Every rule here is UNTESTED. Nothing here is acceptance. The boards are for the owner to judge.**

## The answer in eight lines

1. **The 8–12-colour ceiling was false.** Real bosses use 19 / 39 / 66 colours (p10 / p50 / p90), about 10 tones per
   family, one hero ramp of 13–23 tones and a median L step of 4. Kragox has 48 colours; Vaelgor v2 has 12 and
   Kaelith v4 17. The owner's Caldera V2-Roll over V2-Clean choice (31 against 9 colours, identical geometry) is
   consistent with this.
2. **"Texturing" on a real boss is micro-tonal.** 46% of colour-boundary length is a 1–8 L step, in coherent
   per-part ramps that follow no geometric formula and are only weakly light-baked. Vaelgor v2 8%, Kaelith v4 2%,
   Kragox 42%.
3. **The controlled proof says micro-tones alone are a small lever.** Adding them to frozen Vaelgor v2 and Kaelith v4
   (variant B) moves every paint metric into the real range, but the lit 3× picture changes only slightly and the 1×
   picture hardly at all.
4. **Value architecture and hue cohesion are the large levers on these two builds.**
   - Clash mass (a second big chromatic family 90° or more away) is 0 on all five judged winners. Vaelgor v2 0.26,
     Kaelith v4 0.19 and Quiver v4 0.28 all exceed the real p90 of 0.10.
   - Dark-theme real bosses keep 83–94% of the paint at L ≤ 32 (Kragox 83%, Yama 94%, Doom 94%). Vaelgor v2 has 52%
     (26% light bone); Kaelith v4 has 0% at L ≤ 15.
   - Kaelith v4 lost v2's 34% deep darks and gained the clash: that is the measured difference behind "far worse than
     v2 and v3".
   - Variant E (value architecture only) is the largest visible change of the six variants.
5. **Geometry has to carry about half the detail.** Real bosses: paint-only / geometry-only detail ratio 1.45; Kragox
   1.00, Yama 0.97. Vaelgor v2 is 2.06, with high-frequency relief at the real p10: its bold stripes sit on a smooth
   surface. That is the owner's [quoted words withheld].
6. **Six palette archetypes**, each with exact HSL16 ramps, value budgets and rules (MASTERY §3, board 02). Our
   Vaelgor v2 and Kaelith v4 aim at "Astral/abyssal" but carry warm-theme saturation and a complementary second
   family: mean sat 2.2 / 2.8 against the theme's 1.1.
7. **Textures are rare insets; creature depth is translucency.**
   - 0.7% of 2018+ models are textured, 70% of them as patches under half the area, framed by near-black HSL. No real
     boss or endgame armour body in the sample is textured.
   - 48% of real bosses use soft alpha 1–50 and 55% glass 51–150. Vaelgor v2 uses none.
   - Armour is opaque. Weapons use glass at priority 10.
8. **`surface_audit.py` reports, it never vetoes.** Kragox (Strong) itself falls below the real p10 on two metrics.

## Deliverables

| file | what |
|---|---|
| `SURFACE-DETAIL-PALETTE-MASTERY.md` | the specification: rules S1–S8 (surface), P1–P4 (palette and value), six archetypes with exact ramps, T1–T4 (texture/alpha), audit use, proof summary |
| `KRAGOX-BOSS-AUTOPSY.md` | 10-boss side-by-side table, why Kragox wins, the Kaelith v2→v4 regression, the controlled proof, a 7-step blueprint to beat Kragox |
| `TEXTURE-ALPHA-ATLAS.md` | texture census, framing, animated textures, alpha bands by class, exemplars, priorities |
| `surface_audit.py` | audit library and CLI (`python -I -B surface_audit.py MODEL.bin --cls boss`) plus `blender_audit(obj, cls)` for build scripts; compares against `data/norms.json` |
| `w1lib.py` | subject registry (40 bosses, 35 armour, 26 weapons, 22 scenery real; 6 atlas-only items; 12 of ours with verdicts), loaders, client-render wrapper |
| `w1_measure.py`, `w1_norms.py` | audit on every subject → `data/measure.json`; class distributions → `data/norms.json`, `norms-2020.json`, `norms-*.txt` |
| `w1_render.py` | client renders lit / paint-only / geometry-only at 3× and lit at approx. 1× → `work/img/`, `data/image.json`, `data/cams.json` |
| `w1_ramps.py`, `w1_cues.py` | ramp layout (coherence, light-bake) and cue tests → `data/ramps.json`, `data/cues.json` |
| `w1_palette.py` | clash mass, roles, archetypes → `data/palette.json`, `data/archetypes.json` |
| `w1_textures.py`, `w1_texatlas.py` | texture definitions and census (26,606 models), alpha bands, material-map renders → `data/texture-defs.json`, `textures.json`, `alpha-sample.json`, `texatlas.json`, `work/tex/`, `work/texatlas/` |
| `w1_proof.py` | controlled proof A–F with byte audit → `proof/*.bin`, `proof/build.json`, `proof/measure.json`, `work/proof-img/` |
| `w1_boards.py`, `w1_tables.py`, `w1_autopsy_doc.py` | boards, tables (`data/tables.md`), the autopsy document |
| `reproduce.ps1` | the full regeneration order |
| `render/.../board-01-wide-surface-texturing.png` | ours (winners and weak) vs real at lit / paint-only / geometry-only 3×, detail windows ×2, 1×; 43-model wide sample; strip plots of where ours sit |
| `render/.../board-02-endgame-palettes.png` | six archetypes: exemplar renders, real ramp swatches, painted and shown value budgets; our 12 builds with swatches, hue wheels, clash mass |
| `render/.../board-03-textures-alpha-craft.png` | the 24 most-used textures; 22 exemplars lit and as material maps (soft / glass / faint / hot / texture) |
| `render/.../board-04-kragox-vs-bosses-ablation.png` | Kragox vs Vaelgor v2 vs Kaelith v2/v3/v4 vs Vorkath, Araxxor, Sol, Yama, Verzik (lit, paint-only, geometry-only, 1×); proof A–F on both builds at two yaws, the same detail window and 1× |

## The proof, briefly

Byte audit: in all 12 variant files every changed byte lies inside the colour stream. The decoded vertices, faces,
render types, priorities, alpha, textures and labels are identical to the shipped file.

| variant | Vaelgor v2 | Kaelith v4 |
|---|---|---|
| A shipped | 12 col, micro 0.08 | 17 col, micro 0.02 |
| B ramps only | 57 col, micro 0.52 (real range); image high-frequency energy +0.5% | 59 col, micro 0.45; +0.6% |
| C hue only | reads mauve | reads pink-steel |
| E value only | body to navy-black, bone separates | navy-black armour, gold separates |

My predicted owner order is E ≈ F > B ≥ A > C. If the owner ranks B above E, rule P2 is wrong.

Suggested question for the owner: "Which of A–F on board 04 moves Vaelgor and Kaelith closer to Kragox: B (texture
ramps), C (hue), E (value) or F (value + hue)?"

## What I checked

- All four boards were inspected at full resolution, section by section. Defects found and fixed:
  - near-plane clipping of small worn items (camera minimum 105);
  - a clipped 1× Araxxor;
  - black palette swatches (brightness curve missing);
  - the proof detail window landing on a horn tip;
  - overlapping strip-plot labels;
  - a stale sample count (121 corrected to 123).
- The proof byte audit (above).
- `surface_audit.py`:
  - CLI on Vaelgor v2, Kragox and proof B;
  - `blender_audit` in Blender 5.2.2 on an ico-sphere with an `hsl16` face attribute: 320 faces, 5 colours, runs
    clean.
- Vaelgor v2's shipped bin: the SHA-256 of `vaelgor-v2-final.bin` and `vaelgor-v2-painted.bin` are identical, so
  the judged file is the measured one.
- Kaelith v4 is the `work/fig/export/part-0.bin` listed in its SHA256SUMS.
- The helm v5 measured is the Astra author's version, the one the owner chose ("Yes").

## What I did not check, and departures from the method

- **Light and pose.**
  - Real NPCs are drawn at stand frame 0; ours at rest pose. Our custom sequences are not in the cache and
    `asset_npc` can only use cache sequences. Rest poses looked natural for Kragox, Vaelgor v2 and Kaelith; the
    pose difference is flagged on boards 01 and 04.
  - Scenery (and the Olm head, which is a loc) is lit with the NPC light: ambient matched, contrast matched, light
    direction different. The R2 convention, flagged on the boards.
- **1× scale** is approximate: R2's convention of 0.455 px/unit worn and 0.26 px/unit for NPCs and scenery. Kragox
  comes out at about 100 px, close to the 96 px measured in the live Fortis view.
- **Substitutions:**
  - Moons use their `_vis` NPC ids (13011–13013); the combat ids carry no model.
  - Scurrius is the Deadman breach id 15548; no plain Scurrius id is named in the gameval table.
  - The Olm head is loc 29881.
  - Doom of Mokhaiotl is `dom_boss` 14707.
  - The Maggot King (15742) is included.
- **Sample age:** 24 of the 123 real subjects predate 2020 (Vorkath, ToB, CoX, Tekton, Justiciar, Ancestral,
  Twisted bow and others). The 2020+ medians are reported beside the all-years medians.
- **Not measured:** per-face depth offsets (D0.5); texture UV quality; motion; worn-on-player views (D1.1); concept
  adherence (D0.4).
- **Archetype membership** is my thematic grouping. The numbers inside each archetype are measured.
- **Image metrics** compare poorly across sizes: small worn items are drawn at about 200 px at the closest safe
  camera. The image-based claims rely on within-subject ratios (paint-only vs geometry-only, A vs B).
- **Muspah and Frost dragon** have no opaque paint (fully translucent), so they are absent from the palette
  statistics.
- **Kaelith v3's dead-grey problem** (85% s0) is not explained by clash or value. P4 covers it, untested.

## Worse than the reference, said plainly

- Variant B (my hypothesis going in) did not produce the visible "texturing" step I expected.
- Variant E's Vaelgor mouth turned patchy orange: an artifact of remapping the h4 s6 family.
- Variant F collapses Vaelgor to 7 colours, which this very study warns against.
- None of the variants touch the geometric breakup that the measurements say Vaelgor v2 lacks most. A real Vaelgor v3
  needs mesh work, per the blueprint in `KRAGOX-BOSS-AUTOPSY.md`.
