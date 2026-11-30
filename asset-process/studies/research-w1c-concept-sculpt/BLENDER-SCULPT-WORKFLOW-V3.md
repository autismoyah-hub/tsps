# BLENDER-SCULPT-WORKFLOW-V3 · authoring in headless Blender without [quoted words withheld] (W1-C, D0.6)

**Status: UNTESTED.** Nothing built here has been shown to the owner. The shootout picks a workflow for the next
proof; it does not show that any workflow reaches Jagex craft (none did). Board:
`render/research-w1c-concept-sculpt/board-03-workflow-shootout-head-cuirass.png`. Build script: `wf_build.py`;
renders `wf_render.py`; measures `wf_metrics.py` -> `data/workflow-metrics.json`; board `board03.py`.
Blender 5.2.2 LTS (factory startup, headless), Python 3.13 venv (NumPy 2.5.5, Pillow 13.0.0, OpenCV 5.1.0, SciPy 1.18.1).

This extends R1's `AUTHORING-METHOD-V2.md` (envelope and fit first, one skin, explicit vertices) and the D0.5 inlay
rules in `PRIORITY-INLAY-CRAFT.md`.

## The shootout

One design per benchmark, built three ways. Same palette roles, same flat-per-plate paint (R2 law), all faces
smooth-shaded, the same export (`tools/blender_export.py`) and, for the cuirass, the same labelling
(`tools/label_armour.py body --sleeveless`). Only the authoring method differs.

- **Benchmark 1, boss head** (~150 u long, at Vorkath-head scale): skull, snout, brow plates, two swept horns, cheek
  spikes, recessed eyes, open jaw, fangs. Budget 450-600 tris.
- **Benchmark 2, endgame cuirass** (sleeveless; fitted 2-3 u outside the Torva torso envelope): breastplate, abdominal
  lames, recessed seams, gorget, pauldron caps, inlaid emblem. Budget 350-500 tris.

| workflow | how | head tris | cuirass tris |
|---|---|---|---|
| A parametric loft | elliptical rings and tubes from formulas, roles painted by facing and ring index | 490 | 264 |
| B box-model cage | hand-placed half cross-sections with deliberate plate corners (explicit vertices), mirrored and welded; then bmesh ops: extrude 5 u brow and 2.5-3 u pec / lame steps, 1-segment bevel on 30-80 deg ridges, inset + recess sockets and seams, a flush inset emblem with a collar ring, horns extruded out of the skull, two wear nicks | 650 | 514 |
| C sculpt -> retopo | metaball mass + numpy sculpt brushes (draw / pinch / flatten), scaled to the design envelope; a generic UV-sphere / cylinder cage projected onto the sculpt's outer surface and relaxed; then the same detailing ops as B | 660 | 570 |

B and C ran over the head budget (650 / 660 against 600) and C over the cuirass budget (570 against 500), mostly
from the bevel op. Not trimmed: noted as a fault of both.

## Measures (cache-format meshes as exported; real heads cut by an approximate front box)

| | tris | colours | plates | slivers | size range p95/p5 | edge CV | folds 35-60 |
|---|---|---|---|---|---|---|---|
| A head | 490 | 7 | 32 | 7% | 11.6 | 0.54 | 13% |
| B head | 648 | 10 | 47 | 32% | 49.7 | 0.69 | 10% |
| C head | 660 | 10 | 64 | 31% | 112.9 | 0.85 | 12% |
| Vorkath head (approx.) | 599 | 27 | 190 | 3% | 15.7 | 0.54 | 16% |
| A cuirass | 264 | 4 | 10 | 0% | 2.1 | 0.21 | 2% |
| B cuirass | 514 | 7 | 40 | 11% | 84.8 | 0.60 | 6% |
| C cuirass | 570 | 8 | 42 | 17% | 63.7 | 0.80 | 13% |
| Torva platebody | 636 | 18 | 108 | 12% | 14.7 | 0.55 | 21% |
| Oathplate chest | 736 | 14 | 112 | 12% | 24.9 | 0.60 | 14% |

Plates = edge-connected regions of one colour. Edge CV = coefficient of variation of edge length (A's cuirass 0.21 =
every edge the same length: the "tube" signature). All 0% flat-shaded.

## What I see (Teacher-side; the owner has not judged)

- **A is the slop we were warned about**: a striped tube head and a banded barrel cuirass. Uniform rings (edge CV
  0.21-0.54), paint by ring index. It should no longer be the default for anything organic or armoured.
- **B reads most like a designed object.** Big planes come from section corners placed on purpose; the 1-segment
  bevels give catchlight strips along ridges; the 5 u brow step, recessed glowing eye and fangs read at 3x and survive
  at 1x. Every fault was visible and fixable by editing a number.
- **C gives the best mass taper on the head** (the cranium-to-snout volume follows the sculpt) but its plate network
  is noisy (64 plates, size range x113) and on the cuirass it **tore silently** at the waist: detail ops picked by
  geometric predicates misfire on irregular retopo faces. Scripted blind, C is the least controllable.
- **None is Jagex-grade.** Against Vorkath's head (190 plates, 27 colours, 3% slivers) and Torva / Oathplate
  (108-112 plates, 14-18 colours, sleeves and spiked pauldrons), ours have a third to a half of the plates and colours.
  The bevel op made 31-32% slivers on the heads (thin chamfer strips). The gap is design density, not paradigm.

## Workflow V3 (UNTESTED): B, with the fixes the shootout showed

0. **Concept first** (`CONCEPT-ADHERENCE-PROTOCOL.md`): an OSRS-grounded hero concept painted over a client plate,
   frozen; keep its camera.
1. **Envelope** (R1): block the outer volume from the real range; pass fit before detail.
2. **Section cage by hand.** Author 6-8 half cross-sections as explicit (x, z) lists, each with its plate corners
   where the concept has a ridge (brow ledge, cheek corner, keel, pec edge). Loft them, mirror, weld. This is where
   silhouette and big planes are decided; spend the time here, not later.
3. **Steps, not bumps.** Brow plates, pecs, lames and pauldrons are `extrude_face_region` steps of **5-6 u** (R1),
   along a chosen direction, with the side walls painted as their own role.
4. **Chamfers as explicit loops, not a blanket bevel.** The written method's rule 0.2 already says it: no bevel for
   a hard edge; [quoted words withheld]. Author the ridge ring as its own
   section corner pair >= 2.5 u apart on ridges longer than 6 u (narrower is a sub-pixel sliver at 1x; the blanket
   bevel op drove slivers to 31-32%). Check slivers < 10% after.
5. **Sockets and seams by inset + recess** on ONE chosen face each (eyes 4-5 u deep, seams 1.5-2 u), floor painted
   void / glow, rim painted the socket tone.
6. **Emblems by flush inset** (depth 0) with a collar ring where the design has one; same priority as the plate
   (D0.5).
7. **Extrude appendages out of the skin** (horns from crown faces, fangs from the jaw edge) so they share the skin's
   welded normals, unless the real counterpart keeps them as a separate part.
8. **Density pass, per region, against the real reference.** Count plates and colours on the face of the asset the
   camera sees most (head, chest) and keep adding authored plates there until they are within 0.7x of the real
   counterpart. This is the step all three workflows were missing.
9. **Asymmetry and wear on purpose:** 2-4 nicks, a chipped horn tip, a dented lame corner: a few explicit vertex moves.
10. **Render, compare, count** at 3x and 1x beside the real reference and the concept (`concept_check.py`), and only
    then paint the final ramps (W1-A).

Use C only to **find the mass** (sculpt, look, then hand-place B's sections over it); never let a scripted retopo
drive the detail ops.

## Departures and limits

- The sculpt in C is metaballs plus scripted brushes, not an artist's sculpt; a real hand sculpt might retopo better.
  That is the honest limit of "C inside headless Blender by an agent".
- The cuirasses are sleeveless (the kit arms stay), so they are not like-for-like with Torva / Oathplate; the
  comparison is about the torso surface only.
- Heads are drawn in bind pose (no animation); the real heads in their stand frame 0.
- The real-head measures use an approximate front box (Kragox's box likely includes claw parts).
- The brief's 350-500 (cuirass) and 450-600 (head) caps were exceeded by B and C; R1 and the method warn against
  imposing arbitrary low budgets, so this is noted, not fixed.
