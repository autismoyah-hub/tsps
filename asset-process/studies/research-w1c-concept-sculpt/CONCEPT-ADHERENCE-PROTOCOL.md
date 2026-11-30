# CONCEPT-ADHERENCE-PROTOCOL · OSRS-grounded concepts and enforced adherence at Stages 2 and 3 (W1-C, D0.4)

**Status: UNTESTED.** Rules and thresholds below come from 15 audited versions of our own assets against their hero
concepts and the owner's recorded verdicts (sittings g-j). They are a proposal until an asset made under them is
judged. A clean `concept_check` report means *ready to show*, never accepted (AGENTS.md rule 1).

Tool: `studies/research-w1c-concept-sculpt/concept_check.py`. Board: `render/research-w1c-concept-sculpt/board-01-concept-drift-autopsy.png`.
Data: `data/concept-drift.json` (per version), `data/verdict-correlation.json` (metric vs verdict).

## Part 1 · Making an OSRS-grounded rework concept

What the record says about the concepts themselves:

| asset | concept | grounded how | verdict of the built asset |
|---|---|---|---|
| Caldera Bow | painted over the 1x client render of the bare standard figure (hero camera yaw 1792, focal 960) | figure + camera | Strong, [quoted words withheld] |
| Rift Obelisk v1 | painted over the client's Fortis Colosseum close-3/4 plate (Vaelgor stage-1 camera) | real arena + player + camera | Strong |
| Kragox | flat dark backdrop, OSRS low-poly style, no yardstick | style only | Strong |
| Solar Brazier | flat dark backdrop, isometric, no yardstick | style only | Strong |
| Vaelgor | painted over the same Fortis plate as the Obelisk | real arena + player + camera | Clearly below (v1), Usable (v2) |
| Eclipse Warhelm | painted over the 3x close render of the bare figure (yaw 128) | figure + camera | Rework (v1), Usable (v2) |
| Astral Quiver v4 | painted over the bare figure, rear 3/4 | figure + camera | Usable |
| Meridian Quiver v3 | a non-OSRS armoured figure, no client picture, no yardstick | none | Rework: [quoted words withheld] |

So a client yardstick does not by itself make a good concept (Vaelgor, Warhelm had one); a non-OSRS concept does make
a bad asset (Quiver v3). What the yardstick buys is **measurable adherence**: with a client plate under the concept,
`concept_check` locks the camera to the pixel (331 SIFT inliers, 0.76 px residual on the arena plate) and measures
size, silhouette and palette drift exactly. Without it the camera has to be fitted and size cannot be measured.

Rules (UNTESTED):

1. **Paint the concept over a client picture of the real yardstick**, drawn by our renderer at the review camera:
   - worn gear: the bare standard figure (`craft_pose` entry `none`) at the hero camera, 1x, upscaled nearest (that is
     what Caldera's and the Warhelm's concepts were painted over);
   - bosses and scenery: the empty arena plate with a standard player (`inscene_boss` close34 or played camera).
   Save the plate and its camera JSON beside the concept (`render/<asset>-stage1/refs/`). The image service keeps the
   plate's pixels outside the subject; that is what locks the camera.
2. **Keep the subject at a size the game can carry.** Vaelgor's and the Obelisk's concepts paint the subject 1.8-2.6x
   the size the build then used. The owner still graded Obelisk v1 Strong, so size drift alone did not decide; but
   decide the size in the concept, not after it (the concept's proportions were drawn for that size).
3. **Palette restraint, written down with the concept.** Name the concept's 3-5 palette families (e.g. Kragox: near-
   black chitin, warm umber plates, ember orange accents; Caldera: graphite limbs, gold and orange crystal) and the
   value structure (dark anchor / mass / light / accent). Read them off the frozen concept with
   `concept_check.kmeans_palette`, not from memory, and keep them as the asset's palette lock.
4. **One camera per concept, the review camera.** The Stage 2 and 3 boards must include the concept camera.
5. **The concept must read as OSRS** to the owner before modelling (Sitting g: hero concept beats cache-only). Show it
   beside 2 real assets of the same function in the same client picture.
6. **Adherence is necessary, not sufficient.** Astral Quiver v4 adheres closely (shape IoU 0.71, size x1.02, value-light EMD 12.4, no newcomers)
   and was graded Usable: a well-followed mediocre concept stays mediocre. Judge the concept first.

## Part 2 · Enforcing adherence at Stage 2 (grey) and Stage 3 (paint)

Run at the concept's camera on the client render, with the plate:

```
P -I studies/research-w1c-concept-sculpt/concept_check.py CONCEPT.png RENDER.png --plate PLATE.png \
    --concept-plate CONCEPT_PLATE.png --register plate --allow-shift 24 --name "<asset> stage N" --out <render dir>/concept-check
```

(`--register similarity` with no plates for a flat-backdrop concept: camera and size are then fitted, not measured;
use `concept_check.fit_camera` with a yaw / pitch sweep, as `scripts/audit_render.py` does.)

It writes `concept-check.png` (concept | render | silhouette overlay | palettes | edge maps), `.json` and `.md`
(which region drifted, in words). The author attaches all three to the Stage 2 / 3 submission and answers each
flagged line: **fixed** (with the new numbers) or **deliberate** (with the reason).

At **Stage 2 (grey)** only the silhouette, proportion and size axes count (paint is not there yet).
At **Stage 3 (paint)** all four axes count.

### Provisional gates (calibrated on our own record; UNTESTED)

Measured on the 13 graded versions (Strong: Kragox, Caldera V2-Roll, Obelisk v1, Brazier; Close: Kaelith v2; Usable:
Vaelgor v2, Kaelith v1 / v3, Warhelm v2, Quiver v4; Rework: Warhelm v1; Clearly below: Vaelgor v1, Kaelith v4).
Scale-free shape for every version; size only where the camera is locked.

| measure | Strong (4 versions) | Close (Kaelith v2) | Usable (6) | Rework / Clearly below (3) | Spearman rho vs grade (n) | provisional gate |
|---|---|---|---|---|---|---|
| shape IoU, tolerant | 0.50-0.86 | 0.68 | 0.51-0.78 | 0.50-0.69 | +0.37 (13, p 0.21) | LOOK if < 0.50 (worst Strong) - does NOT separate the record |
| Hausdorff95 % of diagonal | 4.88-10.21 | 5.32 | 4.43-10.64 | 8.32-12.96 | -0.53 (13, p 0.06) | LOOK if > 10.21 (worst Strong) - does NOT separate the record |
| palette EMD (dE) | 10.64-22.69 | 9.31 | 9.30-32.54 | 8.41-20.49 | +0.12 (13, p 0.69) | LOOK if > 22.69 (worst Strong) - does NOT separate the record |
| palette EMD value-light (dE) | 8.22-14.81 | 7.52 | 7.86-23.84 | 6.71-16.73 | -0.15 (13, p 0.63) | LOOK if > 14.81 (worst Strong) - does NOT separate the record |
| off-concept colour share | 0.00-0.00 | 0.00 | 0.00-0.18 | 0.00-0.15 | -0.37 (13, p 0.22) | LOOK if > 0.00 (worst Strong) - does NOT separate the record |
| dropped concept colour share | 0.00-0.18 | 0.00 | 0.00-0.05 | 0.00-0.01 | -0.12 (13, p 0.70) | LOOK if > 0.18 (worst Strong) - does NOT separate the record |
| accent placement IoU | 0.15-0.56 | 0.31 | 0.07-0.50 | 0.00-0.55 | +0.34 (13, p 0.25) | LOOK if < 0.15 (worst Strong) - does NOT separate the record |
| edge density ratio | 0.31-1.52 | 0.75 | 0.42-6.52 | 0.35-1.29 | +0.08 (13, p 0.80) | report only |
| size ratio (locked only) | 0.38-1.17 | - | 0.47-1.18 | 0.56-1.19 | -0.30 (7, p 0.51) | report only |

The gates `concept_check.py` now flags with (in `TH`; LOOK = worse than the worst Strong version, DRIFT = clearly
past it). Only the starred ones are proposed as Stage 3 gates; the rest are reported:

| axis | LOOK | DRIFT | use |
|---|---|---|---|
| **palette, value-light EMD** (L weighted 0.35) | > 15 dE | > 20 dE | * Stage 3 |
| **newcomer colours** (render pixels with no concept colour within dE 20) | > 2% | > 10% | * Stage 3 |
| dropped concept colours | > 3% | > 6% | report |
| **accent placement** (tolerant IoU of chroma >= 35 regions) | < 0.30 | < 0.15 | * Stage 3 |
| silhouette, tolerant IoU (scale-free) | < 0.50 | < 0.40 | Stage 2: report, look at the overlay |
| contour Hausdorff 95% | > 13.6% | > 18% | report |
| proportion (radial spans off by > 25%) | 1+ directions | 6+ directions | report (fires on nearly everything) |
| size (camera-locked only) | x0.87-1.15 outside | x0.74-1.35 outside | report |
| detail (edge density) | - | - | report only |

What the record does and does not support:

- **No single measure separates the record.** Spearman rho against the grade (n = 13): contour Hausdorff -0.53
  (p 0.06), newcomer colours -0.37, tolerant shape IoU +0.37, accent placement +0.34, value-light EMD -0.15, edge
  density +0.08, size -0.30 (n 7). With n = 13 nothing below |rho| 0.55 is distinguishable from chance. Adherence is not quality.
- **Palette + accent is where our drifters went.** A palette or accent flag on the three starred gates (value-light
  EMD > 15, newcomers > 2%, accent IoU < 0.30) fires on 1 of 4 Strong versions (Kragox: accent 0.16, its eye-glow
  sits elsewhere in the fitted pose) and on 8 of the 9 versions graded lower or beaten (the exception: Quiver v4).
  "Dropped" colours would also flag the Strong Solar Brazier (18%: its build is darker than the concept's light
  stone and bright flame), so it stays report-only. This is
  IN-SAMPLE: the gates were set on the same record. It is a hypothesis for the next sitting, not a validated rule.
- **Within one asset the palette / accent numbers track the owner's order** in Kaelith (v2 Close 7.5 dE, accent 0.31,
  no newcomers; v4 Clearly below 16.7 dE, 15% newcomers, accent 0.17) and the Obelisk (v1 11.0 dE / accent 0.56 beat
  v2 18.8 / 0.14). They do not in Vaelgor (v2 drifted more in palette, 18% newcomers, yet graded higher than v1:
  its geometry improved) or the Warhelm (v2 drifted more and graded higher).
- **Silhouette and size did not decide alone.** Strong assets drift in shape (Kragox 0.60, Caldera 0.50: the stand pose and
  limb design differ from the concept), the Obelisk was built at 0.38x the concept's size and graded Strong.
- **Detail did not track at all.** Concept paint carries lighting the client cannot draw; the edge measure stays
  report-only until a better crispness measure exists (W1-A).
- **Fitted cameras are weak** for posed humanoids: Kaelith v3 / v4 were best matched from a partly turned yaw, so
  their silhouette numbers mean little; their palette numbers do not depend on it. Lock the camera (Part 1 rule 1).

## Part 3 · How the Teacher uses the report

- A DRIFT flag is a question for the author, never a grade. Several Strong assets drift on some axis (Kragox's legs,
  the Obelisk's size, Caldera's limb value); the owner judged the whole.
- The two numbers to read first are the **palette lock** (value-light EMD and off-concept share) and **accent
  placement** (where the glow / gold sits): these are where the drifters in our record actually went wrong.
- Never report a concept-check as evidence of quality to the owner. Show the concept beside the render instead; the
  owner judges.
