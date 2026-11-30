# N5-v2: N7 zero-fusion TRELLIS.2 masters → OSRS rev-239 native bosses (Ignithrax, Charybdon)

**Status:** research track N5-v2. Every rule here is **UNTESTED** until the owner judges a render built with it. A clean checker means [quoted words withheld], never "accepted" (AGENTS.md rule 1). No owner verdict exists for any model here.

**Board:** `{ROOT}/render/research-npc-n5v2-ai3d-bosses/board-01-n5v2-showdown-fortis.png` (3,718 × 5,570).
- Columns: concept | Pure-Blender | N5-v1 (M4) | **N5-v2** | Vorkath / Tekton | Yama / Kragox [Strong].
- Rows per boss: front ¾, rear ¾, head close-up, 1×.
- Every Fortis tile is a native `arena_view` capture pasted 1:1, with no upscaling. Only the concept art is reduced (LANCZOS) to fit.
- "Pure-Blender Stage 4" is the locked Stage 3 rest mesh (`v3N.bin`, `v2.bin`). The Stage 4 builds rig that mesh without changing a vertex or colour (`STAGE-4.md`: the rest digests match).

**Files:**
- Numbers: `metrics.json`.
- Pipeline: `trellis_to_osrs_v2.py`, with `roles_v2.py`, `features_v2.py`, `qem.py` (the region-budget copy) and `bl_wingvox_v2.py`.
- Method: `N5V2-METHOD.md`. Reproduce: `reproduce.ps1`.
- Outputs: `out/<boss>-v2.bin|.def|.blend`. Paint and geometry ablations are in `out/ablation/`.

## Verdict

N5-v2 fixes the four N5 failure modes on the checker and clearly beats N5-v1. It does **not** cleanly beat pure-Blender, and it does not close the gap to the Jagex bosses.

- **Charybdon-v2** is the strongest AI result so far:
  - best front concept IoU (0.814);
  - a blazing furnace core between dark ribs and blazing eyes;
  - splotch 2.6%.
  - But pure-Blender's skull still reads better: it has a row of teeth, while v2's snout is a dark mask with only side tusks.
- **Ignithrax-v2** keeps the open roaring jaw, fangs, golden eye and ember throat at 600 px and at 1×. But its silhouette is further from the concept than either earlier build (IoU 0.406 / 0.392), because the N7 pose (wings straight up, long neck and tail) is not the concept's pose. Height-matched, it also stands much larger than pure-Blender.

## Numbers (same audit code for every column)

| Model | Tris (head + body) | cleancheck | Splotch | Open / NM | Shells | Genus | Slivers | Up-corr | Dead L≤12 | Concept IoU / EMD (front · 2nd) |
|---|---|---|---|---|---|---|---|---|---|---|
| Ignithrax PB | 4,076 | 7/7 | 6.6% | 0/0 | 1 | 1 | 7% | 0.15 | 0.2% | 0.583 / 9.3 · side 0.712 / 11.5 |
| Ignithrax v1 (M4) | 3,804 | 5/7 | 6.5% | 0/0 | 23 | 99 | 29% | 0.76 | 0.2% | 0.494 / 7.2 · side 0.635 / 13.7 |
| **Ignithrax v2** | 3,900 (950 + 2,950) | **7/7** | **4.4%** | 0/0 | **1** | 9 | **13%** | **0.13** | 1.0% | **0.406** / 9.0 · side **0.392** / 13.9 |
| Charybdon PB | 4,194 | 7/7 | 4.7% | 0/0 | 1 | 0 | 3% | 0.33 | 0.8% | 0.781 / 9.5 · rear 0.773 / 13.7 |
| Charybdon v1 (M4) | 3,800 | 7/7 | 8.5% | 0/0 | 1 | 110 | 19% | 0.63 | 0.0% | 0.807 / 11.4 · rear 0.766 / 14.0 |
| **Charybdon v2** | 3,900 (950 + 2,950) | **7/7** | **2.4%** | 0/0 | 1 | 29 | **14%** | **0.15** | 0.1% | **0.814** / 10.9 · rear 0.727 / 14.0 |

Both v2 models also have:
- 0 split vertices, 0 flat faces and a 0/0 header;
- integer vertices and one HSL colour per face;
- small_lumps 0 and features_as_lumps 0.

The up-correlation (within-material lightness vs up-facing) is now inside the real 0.06–0.30 band. In N5 it was 0.54–0.76. Real bosses keep slivers at 3–10%; v2's 13–14% is still above that.

The concept IoU/EMD numbers for PB and v1 reproduce N5's exactly (same code, same cameras), so the comparison is consistent across tracks.

## What each N5 fix did

1. **Fixed head budget.**
   - The head is cut from the body by a neck plane. For Ignithrax the plane is oblique, so the swept-back horns stay with the head.
   - The head is 9.3% of the surface area on both bosses and receives exactly 950 tris (24%).
   - One QEM pass runs with per-region budgets. The neck seam is a locked feature curve, so both regions stay one welded skin. No stitching is needed, and there are 0 open and 0 non-manifold edges.
   - Result: the jaw gape, fangs, eye and horns survive. This is the first AI build where the face reads at 600 px.
2. **Shells.**
   - Ignithrax: the 19 "fang/claw/eye shells" in the N7 master were **hidden inner duplicates**. All of their vertices lie 1.8–3.3 u below the skin, so they were deleted (nothing visible was lost).
   - Charybdon: the master was already a single shell (genus 27).
   - Ignithrax's real blocker was different: thin, interpenetrating wing sheets at the wrists, with a local Euler characteristic of −197 (about 100 handles per wrist; genus 283 after repair).
     - They pinned about 3,000 faces, and the first build wrecked the body into huge triangles.
     - Fix: Solidify only the wing vertices (+4 u), then voxel-remesh at 1.6 u and pre-collapse to 160k faces. Genus fell from 283 to 9.
     - This **departs from N5-R1**. The thin walls are thickened first, and only on the wings.
   - Slivers fell from 29% (N5-v1) to 13–14%:
     - the stronger quality penalty (qpen 0.6, beta 0.004) chosen to get Charybdon's firm-fold share inside its band;
     - plus a same-role, near-coplanar edge-flip pass (15.0% → 12.8% on Ignithrax).
3. **Concept paint.**
   - Roles come from anatomy masks first: head, wing, chest, back, spikes, gape ray-march, carapace grooves.
   - The TRELLIS albedo is used only as a local cue inside a mask. The palettes are the brief's.
   - One HSL level per role plus per-part value steps:
     - dorsal / back-slab top bevel +2 to +4;
     - darker legs, lighter pauldrons;
     - alternating belly plates.
   - Ablation on Charybdon: three albedo levels gave 12.3% splotch. The dark steps fall below cleancheck's commit threshold, so those patches count as splotch. One level gave 2.6%, and even ±1 top-light on Ignithrax pushed up-correlation to 0.51.
   - Thin roles are painted after decimation: wing seam, belly crack, eye growth, eye mirror, core centre and talon restore. While they were locked into QEM, about 730 tiny seam faces starved the body.
4. **Rig clearance (measured, `data/rig-*.json`).**
   - Ignithrax: the jaw is open in the raw N7 master in 21 of 24 vertical slices, from the snout tip back 120 u. The gape is up to 85.6 u, and the shipped v2 keeps 82.5 u. Upper and lower fangs are 34–43 u apart.
   - Charybdon: the inner talons are clear, 67–68 u from both the ribcage and the siege arms (ratio of surface path to gap 2.8–8). **The skull is not clear:** the chin corners touch the top rib/collar at x ±41 (gap 1.0 u, surface path 1.7 u, effectively welded). A Stage 4 jaw bone would need a cut there.

## What is worse than the references (looked at, full resolution)

- **Ignithrax-v2:**
  - The pose and proportions come from the N7 input picture, not the concept. Silhouette IoU is the worst of the three builds.
  - The body and legs are thinner than Vorkath's broad limbs.
  - The wing seam is only a few orange slivers. The belly cracks did not survive as thin lines; only 0.03% of the area remains.
  - The eye is a 2–3 face chevron.
- **Charybdon-v2:**
  - There are no front teeth; pure-Blender has a toothed skull.
  - The mirror-eye rule also lit two small glow patches beside the mouth.
  - The inner-talon glow is barely visible (0.07% of area, restored from 0% by the vote rule).
  - The rear reads less like the concept's slabbed back than pure-Blender does (IoU 0.727 against 0.773).
  - TRELLIS invented the carapace geometry; it was repainted, not remodelled.
- **Both:** slivers are still about 2× the real-boss range. The v2 eye, core and fissure glows are brighter and larger than Vorkath's and Tekton's.

## Departures from the written method (AGENTS.md rule 3)

- **Wing-only voxel remesh (N5-R1).** Explained in fix 2 above.
- **Neck lock.** The brief says to lock the shared neck vertices. They are feature-locked (they slide only along the seam, and corners never move), not frozen. Frozen vertices would keep the master's full seam density.
- **Paint.**
  - One level per role instead of N5's two, and top-light 0 instead of ±5.
  - Post-decimation roles are scripted rules, not hand paint.
- **Head close-up aim.** The AI head close-ups are re-aimed from each mesh's own head centroid, using N5's scaling rule (`headaim.py`). N5-v1's Charybdon head shot therefore differs slightly from N5's board.
- **Repaint idempotence.** The tuning repaints were not idempotent (each one grew the eyes another ring). Every shipped file comes from the scripted `build` path. The tuned paint parameters were then frozen as `DEFAULTS`.

## Not checked

- No animation and no self-intersection count.
- The concept palette fields `off_concept` / `dropped` were not used.
- The blueprint check was not run: N5 found its auto-template unreliable on monsters.
- The 1× Ignithrax crop is N5's 280 × 300 convention. In the v2 tile the whole dragon appeared inside the crop on visual inspection; nothing measured that.

Blender 5.2.2 LTS. Python 3.13 with numpy, scipy and Pillow; versions are in `metrics.json`. No paid API, no GPU time, no new packages.
