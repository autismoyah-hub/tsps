# Headless Blender authoring paradigms for organic and armoured bosses (W3-A, Sub-Study 2)

2026-11-29. Board: `render/research-w3a-npc-anatomy-sculpt/board-02-sculpt-paradigm-shootout.png`.
Scripts: `paradigms.py` (all four paradigms), `sculptkit.py` (P4 as a reusable kit), `paint_export.py`, `shoot_render.py`,
`bl_autopsy.py`. Data: `data/paradigm-audit.json`. Blender 5.2.2 LTS, headless, `--factory-startup`.

**The declared winner and every recipe step are UNTESTED until the owner judges an asset built with them.**

## Setup

Two targets, each with one design spec shared by every paradigm.

| target | spec | real counterpart |
|---|---|---|
| A | draconic skull, sweeping S-neck and wing joint | Vorkath head, neck and shoulders, cut from the posed cache mesh (1,392 tris) |
| B | armoured humanoid bust: helm, neck, shoulders, chest | Sol Heredit (1,793) and Vardorvis (1,034), upper 45 % |

- **Budget ceiling:** about 1,400 triangles.
- **Paint:** the same geometric rule for every paradigm, from the W1-A dark-anchored palettes (zero hue clash). Only the
  authoring method varies.

## The four paradigms

| | method | how it was built here |
|---|---|---|
| P1 | procedural bmesh lofting (our baseline) | elliptical rings bridged into tubes at uniform spacing, cone "thorns", fan-folded plates laid ON the body: the primitives of `w1-proof-vaelgor-v3/build.py` and `w1-proof-kaelith-v5/model.py` |
| P2 | metaball → voxel remesh → smooth → crease-sharpen → decimate | metaball ellipsoids along the spec, `REMESH` voxel 3 u, Laplacian smooth, a geometric unsharp mask (stands in for flatten / pinch brushes, which need a window), collapse decimate to budget |
| P3 | one quad cage locked to the silhouettes → Catmull-Clark L1 | rings of 8–10 at the spec stations; horns, jaw, limbs and wings EXTRUDED from cage faces (oriented along the travel) so it stays one welded skin; edges folding > 40° creased 0.7; subdivide once; triangulate (no decimation: the cage sets the budget) |
| P4 | P3 base + fitted welded plates | on the subdivided QUAD surface, face regions are extruded outward 5–7 u (the step wall is welded to the base), a 2.5–3 u trim band is inset and the plate raised 1.5 u; triangulate once |

## Results (measured)

| | A-P1 | A-P2 | A-P3 | A-P4 | Vorkath crop | B-P1 | B-P2 | B-P3 | B-P4 | Sol crop | Vardorvis crop |
|---|---|---|---|---|---|---|---|---|---|---|---|
| triangles | 1,136 | 1,394 | 1,104 | 1,702 | 1,392 | 986 | 1,400 | 892 | 1,928 | 1,793 | 1,034 |
| separate skins | 24 | 3 | 1 | 1 | 3 | 11 | 3 | 1 | 1 | 5 | 1 |
| air-slit share | 11.4 % | 0.2 % | 0 | 0 | 0 | 27.8 % | 0 | 0 | 0 | 17.0 % | 0 |
| sliver share (area) | 9.6 % | 15.3 % | 4.3 % | 8.0 % | 6.7 % | 1.4 % | 2.7 % | 0.1 % | 2.4 % | 6.2 % | 3.5 % |
| crisp folds 25–75° | 21 % | 26 % | 16 % | 21 % | 36 % | 14 % | 13 % | 12 % | 22 % | 31 % | 30 % |
| triangle size range | 15× | 15× | 26× | 28× | 30× | 24× | 9× | 23× | 19× | 55× | 11× |
| build time | 0.15 s | 1.9 s | 0.17 s | 0.19 s | – | 0.16 s | 1.25 s | 0.17 s | 0.19 s | – | – |

Notes:

- Open edges come from the intended bust cut, not from defects.
- P2's open edges (68 and 30) also include decimation holes.

## Honest winner (UNTESTED): P4

P4 is the only paradigm that gives both properties the autopsy says our bosses lack:

- **One continuous skin.** 1 skin and 0 % air slit on both targets: joints and plates are welded, nothing floats.
- **Real plane changes.** Stepped plate edges of 5–7 u read at 1× as dark and light lines, and the trim rim sits on the
  step, as Jagex inlays do (W1-C: 91 % welded). P4 has the crisp-fold share closest to real (21–22 % against real
  30–36 %; P3 has 12–16 %).

Costs: 1.5–2.2× P3's triangles. The knight bust (1,928) is near Sol's real bust crop (1,793).

How the other three compare:

- **P3, runner-up.** The cleanest topology (B: 0.1 % slivers) and a flowing S-neck with the deltoid running into the arm.
  It reads as a smooth mannequin, with all detail in paint. It is the right base, not a finished method.
- **P1, baseline.** It reproduces our defect: 11–24 loose skins, 11–28 % air slit, accordion rings, hovering fan plates,
  stuck-in shards. Retire it for bodies and armour; keep it for small props only.
- **P2.** Continuous organic volume, but no crisp planes: everything reads as soft dough. The decimator leaves 15 %
  slivers on the drake. Parts merge only when they overlap by about a third: the first attempt had floating arms.

What no paradigm fixed is **richness**. Vorkath's head alone spends 531 triangles on an open jaw, teeth, a horn cluster,
brow and cheek spikes. The paradigm decides whether the form is clean and continuous. The concept decides whether it is
interesting.

## P4 recipe (`sculptkit.py`, UNTESTED)

1. **Concept gate first** (Board 03). Take the front, side and top extents as numbers. They are the cage lock.
2. **Spine stations.** Write `(centre, half-width, half-depth, squareness)` per station: 9–13 stations, rings of 10–12.
   Use `frames_along` (parallel transport, so the rings never twist) and `loft`.
3. **Grow everything from cage faces.** Limbs, horns, jaw, claws, spurs: `extrude_path(face, targets, scales)`. Each step
   re-orients the face along its travel (`place_face`). Never place a separate primitive.
   - A hinged jaw is extruded from the throat face. The mouth is then real negative space, welded only at the hinge.
4. **Subdivide once:** `subdivide(ob, crease_deg=40, crease=0.7, where=...)`.
   - Crease only where the design wants crisp planes (head, brow, snout).
   - Creasing extruded limbs keeps their square section and makes box limbs.
5. **Plates on the quad surface, before triangulating:** `plate(bm, faces, depth 5–7 u, inset ≥ 2.5 u)`.
   - Select by position and normal (dorsal scutes in alternating bands; skull, snout and shoulder plates).
   - The step wall is welded, so there is no air gap.
6. **Teeth and claws:** `extrude_path` from mouth and limb faces with end scales of 0.12–0.15.
7. **Triangulate once** (BEAUTY), weld at 0.5 u, export with `export_json` (canonical order: byte-identical re-runs), then
   encode with `tools/author.Mesh` (`paint_export.encode`).
8. **Audit before showing.**
   - `npc_form_audit.py`: skins 1–3, slit ≤ 5 %, head clear, head hidden ≤ 10 %.
   - W1-A `surface_audit.py`: folds, colours, slivers.
   - Render natively, at 1× and 3×, beside real bosses.

## Headless gotchas found here (verified)

- **Metaball sizes clamp.** `MetaElement.size_x/y/z` clamp to small values. Pass the scale in `radius` and keep the sizes
  as ratios, or large ellipsoids silently collapse. My first B-P2 torso became a thin column.
- **Extrude orientation.** `extrude_discrete_faces` followed by a translate keeps the face's old orientation, which gives
  flat "fin" limbs. Rotate the face to its travel direction (`place_face`).
- **Order of plates and triangulation.** Extruding plates after triangulation costs more triangles. Cutting them on the
  quad surface took A-P4 from 1,847 to 1,766 and B-P4 from 2,480 to 2,384. The final 1,702 and 1,928 came from the
  orientation fix, a single-layer pauldron and dropping the gorget band.
- **Inset width.** Inset rims of 2.5 u on 15–25 u faces make thin triangles: the pilot is 15.9 % slivers by count under
  W1-A's definition. Use ≥ 4 u rims or merge rims into longer quads.
- **Nondeterministic welding.** Blender's internal hash-set order varies between runs. Face order changes, and
  `remove_doubles` can keep a different survivor: A-P4 re-run differed on 2 of 802 vertices, by at most 0.5 u.
  Canonical ordering on export makes geometry-identical builds byte-identical (pilot: verified, SHA-256 equal); it
  cannot remove the survivor difference.
- **Sculpt brushes are not available.** Sculpt-mode brushes need a window context, as R1 found. A real hand-sculpt plus
  retopology workflow was not tested.

## Not tested

- Interactive sculpting.
- Retopology of a dense sculpt.
- An equal-triangle P3 vs P4 comparison.
- Deformation of welded plates at joints under animation.
- Any owner verdict.
