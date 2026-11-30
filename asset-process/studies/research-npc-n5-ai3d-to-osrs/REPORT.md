# N5: TRELLIS.2 master sculpt → OSRS rev-239 native boss model

**Status:** research track N5. Every rule here is **UNTESTED** until the owner judges a render built with it. A green checker means a model is ready to be shown, not that it is good (AGENTS.md rule 1).

**Boards** (in `{ROOT}/render/research-npc-n5-ai3d-to-osrs/`):
- `board-01-n5-method-ablation.png`: M1–M4 on Valkyrion and Ignithrax.
- `board-02-n5-pure-blender-vs-ai3d-fortis.png`: concept | pure-Blender | AI M4 | real bosses.
- `rig-audit-<boss>.png`: rigging audit for each boss.

Every Fortis tile is a native `arena_view` capture pasted 1:1. Only the concept art is reduced to fit. The wireframe row is a labelled diagnostic raster of the shipped mesh, not the client.

**Numbers:** `metrics.json`. **Pipeline:** `trellis_to_osrs.py` (method in `N5-AI3D-TO-OSRS-METHOD.md`). **Reproduce:** `reproduce.ps1`.

## Verdict in one paragraph

AI-3D → local conversion **does not close the gap** to the Jagex bosses, and on two of three bosses it is behind the pure-Blender builds.

What it wins:
- Charybdon massing: front silhouette IoU 0.807 against 0.781.
- Valkyrion's sculpted plate volumes.
- Ignithrax wing spars.

What it loses is what the owner looks at first: **the face**. The TRELLIS masters do have faces:
- Ignithrax: an open jaw, separate fang shells and glowing eyes.
- Charybdon: a skull with glowing eyes and a rib cage.

At 3,800 triangles with a colour palette inferred from texture, the conversion erases them. Ignithrax-AI has a closed, blunt muzzle with a smear of glow. Charybdon-AI has a blank face.

The texture side is weak too. TRELLIS's albedo is very dark (Ignithrax median L* = 5). Its ORM map is uniform, so there is no metallic signal. It hallucinates the parts the concept did not show:
- Valkyrion's crimson tabard is gone.
- Valkyrion's rear has an invented black cape with a gold diamond emblem, where the concept has a crimson panel.
- Charybdon's trim is stripe noise.

## Numbers (same audit code on every model; concept checks from keyed Fortis frames on identical cameras)

| Model | Tris | cleancheck | Splotch | Open / non-manifold | Shells | Genus | Slivers | Concept IoU (front / 2nd view) | Concept EMD | Blueprint inside |
|---|---|---|---|---|---|---|---|---|---|---|
| Ignithrax pure-Blender v3-N | 4,076 | 7/7 | 6.6% | 0 / 0 | 1 | 1 | 7% | 0.583 / 0.712 (side) | 9.3 / 11.5 | 19/40 |
| **Ignithrax-AI M4** | 3,804 | **5/7** (small lumps, features as lumps) | 6.5% | 0 / 0 | 23 | 99 | 29% | **0.494** / 0.635 | 7.2 / 13.7 | 18/40 |
| Valkyrion pure-Blender G | 4,194 | 7/7 | 6.4% | 0 / 0 | 3 | 2 | 22% | 0.638 / 0.734 (rear) | 10.3 / 15.5 | 13/27 |
| **Valkyrion-AI M4** | 3,820 | **6/7** (small lumps) | 4.8% | 0 / 0 | 14 | 153 | 29% | 0.650 / 0.743 | 10.7 / 15.3 | 12/27 |
| Charybdon pure-Blender v2 | 4,194 | 7/7 | 4.7% | 0 / 0 | 1 | 0 | 3% | 0.781 / 0.773 (rear) | 9.5 / 13.7 | 17/26 |
| **Charybdon-AI M4** | 3,800 | **7/7** | 8.5% | 0 / 0 | 1 | 110 | 19% | **0.807** / 0.766 | 11.4 / 14.0 | 16/26 |

Every AI M4 model has:
- 0 flat faces and 0 split vertices (N4 audit);
- a 0/0 header (ambient / contrast);
- integer vertices;
- one HSL colour per face;
- dead-black (L ≤ 12) area of 0.0–0.5% (cap 6%).

The N4 within-material correlation of lightness with up-facing is **too high**: 0.54–0.76 against a real range of +0.06 to +0.26. The ±5 top-light dominates because the inferred albedo carries almost no variation. This is a known defect of the paint step.

The blueprint checks used the n2seg auto template. The script itself warns that this is unreliable on humanoids and monsters, so treat those counts as weak.

## Ablation (Valkyrion / Ignithrax, board 01)

| Method | Valkyrion | Ignithrax | What happened |
|---|---|---|---|
| M1: Blender COLLAPSE + raw texture colour | 5/7, splotch 12.0%, open 172 / non-manifold 373, slivers 36%, IoU 0.677 | 4/7, splotch **25.6%**, dead black **54%**, open 104 / non-manifold 209 | Every predicted failure appeared. Raw RGB→HSL turned Valkyrion navy. Huge spikes and fans; holes and fins are inherited from the master. |
| M2: seam-locked QEM + N4 palette | 5/7, splotch 5.2%, 0 / 0, slivers 29%, IoU 0.668 | 5/7, splotch 6.5%, 0 / 0 | Gold trim, visor and wing-spar edges stay crisp; colour boundaries never cross a triangle. |
| M3a: QuadriFlow + N4 | **7/7**, splotch 7.0%, **open 227**, slivers 16%, IoU **0.492** | **7/7**, open 130, 2,589 tris, IoU 0.521 | **A green checker on a wrecked model.** The glaive is shredded, the helm and torso are holed and the claws are gone. QuadriFlow crashes Blender (C++ exception) on Charybdon. |
| M3b: M2 + region weighting | 6/7, splotch 4.8%, 0 / 0 | 5/7, 6.5%, 0 / 0 | Weighting is almost a no-op: unweighted QEM already gives landmarks 26–29% of the budget (from 13–16% of the area). Weighting moved this +2–3 points to 29% / 33% / 26%, still above the 18–25% target on Valkyrion and Ignithrax. |
| M4 = M3b settings, all three bosses | as M3b (identical file) | as M3b (identical file) | — |

A probe with a stronger sliver penalty (qpen 1.5, qmin 0.15) cut slivers by only ~3 points and visibly melted the Valkyrion helm into the pauldron. It was rejected. Its numbers are kept in `work/*-M4-qpen1.5.metrics.json`.

## What broke, and why (measured)

1. **Genus.** The voxel remesh of the TRELLIS masters (first plan) had genus 274 / 422 / 1,802.
   - TRELLIS builds plates and helms as 1–2 u thin walls, and a 2 u voxel perforates them.
   - Every handle pins triangles, so neither my QEM nor Blender's COLLAPSE could reach 3,800. Both stalled at about 4,060–4,400. Their last collapses cost up to 10⁶–10⁷ and dropped volume to 32%.
   - An OpenVDB SDF regrid or closing cut genus to 13–26 but shattered the helm into 37–59 shells.
   - Working fix: repair the master itself (welded, genus 99–153) and decimate that. Costs then rise smoothly to 3,800.
2. **Separate shells.** TRELLIS emits fangs, claws, shield bits and blade fragments as separate closed shells: 23 on Ignithrax, 14 on Valkyrion.
   - They do not intersect the skin, so an exact boolean self-union merged nothing.
   - This alone is why Valkyrion is 6/7 and Ignithrax 5/7 (`small_lumps`, `features_as_lumps`).
3. **Slivers 19–29%.** These are the rims of thin plates. A 2 u thick plate at a 15 u edge budget cannot avoid long thin rim triangles. Real bosses have 3–10%.
4. **Faces lost.**
   - Teeth and eyes are 1–3 u features.
   - Island dissolution and the 3,800 budget erase them.
   - The bone colour is tan in the TRELLIS albedo, so Charybdon's teeth and ribs classify as trim rather than pale (pale area 0%).
5. **Rear and hidden hallucination.** The TRELLIS rear of Valkyrion has a black cape with a gold diamond emblem where the concept has a crimson panel, and the front tabard has no red at all (median chroma 3.9). I did not hand-repaint either; that would no longer test the AI pipeline.
6. **Scale.** Height-matched, the TRELLIS Ignithrax is 981 u long and 721 u wide, against the pure-Blender 651 × 625. The TRELLIS dragon has a much longer tail and neck.

## Rigging audit (visual inspection of the repaired masters, `rig-audit-*.png`; not measured)

- **Valkyrion.** The glaive is fused into the fist and runs through one skin with the arm. The cape is one skin with the back and legs. The fists are mittens (no separable fingers). The shield is welded to the forearm. Stage 4 needs: glaive separated (it is a weapon and must follow the hand), the cape split from the legs, and the shield split from the arm.
- **Ignithrax.** The jaw is open in the master, but the converted M4 muzzle reads closed. Fangs and horn tips are separate shells (good for a jaw bone, bad for cleancheck). Wings are one skin with the body, which is normal. Claws are attached. Stage 4 needs: a jaw split along the gape and the wing membranes thickened or made single-sided.
- **Charybdon.** One skin. The two small claw arms hang free of the rib cage except at the shoulder, which is good. The face sits inside a closed horn and armour ring, and the fists are fused into the forearm gauntlets (no wrist). Stage 4 needs: wrist cuts, and a decision on whether the face ring moves with the head.

## What to try next (all UNTESTED)

1. **Budget the face explicitly.** Decimate the head, jaw and teeth region to a fixed budget (for example 900 tris) separately from the body, then stitch. The vertex-weight approach was too weak.
2. **Keep TRELLIS feature shells (fangs, claws, eyes) as deliberate inlaid parts**, and score them with a cleancheck variant that knows they are intended. Alternatively, sink each one 1–2 u into the skin and union it.
3. **Paint roles from the concept, not the TRELLIS albedo.** Project the concept's palette regions onto the mesh from the concept camera. This fixes the tabard, the cape, the bone colour and the eyes, and gives the within-material variation the N4 up-correlation needs.
4. **Thin-plate handling.** Collapse plate rims to single-sided strips before QEM to remove the 20–29% rim slivers.
5. **Use the AI sculpt as a reference**, not as the final mesh, for the pure-Blender builds where it helps. That covers Charybdon's massing and Valkyrion's plate volumes.

## Departures from the written method (AGENTS.md rule 3)

- `HEAVY-RESEARCH-SYNTHESIS.md` (R1) records that "Blender high-res modifier/sculpt + decimate" broke creases and lost to explicit OSRS modelling. This track is a deliberate test of decimation because the brief asks for it. The result agrees with R1 on faces and features.
- Blender's DECIMATE `delimit` works only in planar DISSOLVE mode, so M2 uses my own seam-locked QEM (`qem.py`), not Blender's COLLAPSE.
- The Valkyrion visor relabel (front-facing gold on the helm centre line → glow) is a scripted rule, not hand paint.
- Symmetry was not used: the masters are not symmetric.

## What I did not check

- No animation or rig was built.
- Mesh self-intersections were not measured.
- The `off_concept` / `dropped` palette fields came back empty from `concept_check` and are not reported.
- Region shares come from my own head boxes. The blueprint auto-regions are flagged unreliable by their own script.
- No owner verdict exists for any of these models.
