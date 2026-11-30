# R1 · Paradigm study: how real Jagex meshes are built, and whether changing HOW we build closes the gap

**Status: every rule and conclusion here is UNTESTED.** No owner verdict exists on anything built in this study.
Boards: `{ROOT}/render/research-r1-authoring-paradigm/board-01-wireframe-autopsy.png`,
`board-02-paradigm-shootout.png`. Full numbers: `data/tables.md` (generated from `data/metrics-*.json`,
`data/shoot-metrics-*.json`; nothing hand-copied). Private: `data/*.json` are cache-derived and stay on this machine.

Measurement code: `osrs_sculpt.topology()` run inside Blender 5.2.2 (bmesh, mathutils BVHTree, numpy). Definitions:
- **shells**: connected components by shared vertex index. **open edges**: edges used by one face.
- **stacked area / step**: from each face a ray is cast inward (12 u cap). If the first surface hit faces the same
  way, this face lies over another layer and the hit distance is the *step*; if it hits the back of its own solid, the
  ray continues through it. Share is by area; step is the median over stacked faces. Units are game units (u).
- **never-seen tris**: no camera at 16 yaws x pitch -20/0/20/45/70 deg sees the face unoccluded by the model itself.
- **crease soft / firm / hard**: share of edge LENGTH with dihedral 8-25 / 25-50 / >= 50 deg.
- **tri size p90/p10**: ratio of the 90th to 10th percentile triangle area (how much the size varies).
- **head tris/area**: creatures only: share of triangles inside a head box divided by that box's share of area.

Pixel scale used below: at the worn-helm cameras of the Warhelm Stage 1 boards, the head sits ~984 u from the
camera; native focal 256 gives ~0.26 px per unit, the [quoted words withheld] hero focal 1344 gives ~1.37 px per unit. Approximate.

## Part A · Wireframe & sub-part autopsy (board 01)

Models: real Torva helm 26382 (worn 49446), Oathplate helm 30750 (56300), Justiciar 22326 (35349), Dizana's quiver
28951 (50822), Twisted bow 20997 (32674), Vorkath 8061 (35023), Sol Heredit 12821 (52580+52582+52578; the 8-vertex
translucent box 52585 left out), Wardens pillar 45582 (object loader of the obelisk build). Ours, as judged: Eclipse
Warhelm `stage3-male-worn.bin` (Rework), Quiver v4 `male-worn-labelled.bin` (Usable), Vaelgor `vaelgor-final.bin`
(Clearly below), Kaelith v3 `work/fig/export/part-0.bin` (Usable), Kragox `kragox-final.bin` (Strong), Caldera bow
`stage3-worn.bin` (bow "great"), Rift Obelisk `obelisk-final.bin` (Strong).

### A1. The layered sub-shell premise is false for helms

The brief asked how Jagex [quoted words withheld] on helms. Measured, it does not:

| helm | tris | shells | what the shells are | open edges | stacked area | step median |
|---|---|---|---|---|---|---|
| Torva 49446 | 214 | **1** | one skin | 4 | 3% | 6.25 u |
| Oathplate 56300 | 374 | 2 | 352-tri skin incl. the plume (as open strips) + 22-tri inner collar ring | 146 | 5% | 5.57 u |
| Justiciar 35349 | 292 | 2 | 284-tri skin + an 8-tri inner card | 18 | 19% | 4.94 u |
| Warhelm (Rework) | 364 | 1 | one skin | **0** | 5% | **2.11 u** |

Brow ridges, crowns, cheek returns and the Justiciar crown flare are **folds of one skin**, not separate plates.
What does differ from the Warhelm:
- **Step size.** Where a real helm steps over itself, the step is 5-6 u (~7-8 px at the 3x camera, ~1.5 px at 1x).
  The Warhelm's median step is 2.1 u (~3 px at 3x, ~0.5 px at 1x): below what survives at the judged size.
- **Open where unseen.** All three real helms are open at the neck/underside or along the plume strips; the Warhelm
  closes everything (0 open edges). Small budget cost, but it is a different habit.
- **Budget into the face, not the silhouette** (board 01 budget maps). Real helms cover the face fields with a few
  LARGE triangles and spend small ones in ONE horizontal brow band and in the silhouette (Torva's spike row,
  Justiciar's crown). The Warhelm's small triangles cluster in 2-3 u eye pits, the T recess and the lozenge; its
  triangle-size range is 12x (real helms 3.5-9x).
- **Silhouette.** Warhelm: a small dome with two thin cones. Torva / Justiciar: a row of spikes or a flared crown on a
  big dome. In matcap the Warhelm reads as a smooth hood; the real ones read as big planes plus spikes.

**Honest limit.** On almost every summary number (shell count, crease mix, silhouette share, chamfer strips) the
Warhelm sits inside the spread of the three real helms. The numbers do not explain the Rework; what does is visible
only in the pictures (proportion, silhouette idea, where the detail is) and in paint. Sitting i was right to falsify
summary metrics; this study does not replace them with better ones for helms.

### A2. Creatures: why Kragox landed and Vaelgor / Kaelith did not

| | Vorkath | Sol | **Kragox** (Strong) | Vaelgor (Clearly below) | Kaelith v3 (Usable) |
|---|---|---|---|---|---|
| flat-shaded faces | 0% | 0% | 9.5% | **100%** | 18% |
| tri size p90/p10 | 13.0x | 22.5x | 18.3x | **8.0x** | **9.2x** |
| head: tris share / area share | 19% / 5% (3.6x) | (0.98x, box too big) | 22% / 11% (2.0x) | 15% / 11% (1.35x) | (1.04x, box too big) |
| never-seen tris | 0.7% | 7.9% | 5.4% | 1.0% | **40.1%** |
| shells | 21 | 11 | 4 | 1 | 13 |

1. **Shading model.** All 8 real models measured have 0 flat-shaded faces (smooth, welded: matches correction 0.1-0.2
   of `docs/knowledge/OSRS-ASSETS-METHOD.md`). Vaelgor is flat-shaded on all 3,578 faces: a faceted low-poly-art
   body. On its own this is not decisive (the Caldera bow is 27% flat and was "great"), but on an organic creature it
   is the opposite of the Vorkath read.
2. **A hierarchy of sizes.** The real creatures and Kragox vary triangle size 13-23x: big masses in large triangles,
   small ones at the jaw, teeth, eyes, claws. Vaelgor and Kaelith vary 8-9x: the same mid-size rings everywhere.
3. **Budget to the head.** Vorkath puts 19% of its triangles on 5% of its area; Kragox 22% on 11%. Vaelgor's head is
   the same triangles as its flank (1.35x), and its teeth are a few big wedges where Vorkath has a row of many small
   separate fangs (board 01, head close-ups).
4. **Hidden budget.** 1,322 of Kaelith's 3,296 triangles (40%) can be seen from no outside camera: armour shells laid
   over an intact body. Sol is layered the same way (11 shells, plates over a body, step 8 u) but only 7.9% is
   hidden: the body under the plates was cut away. Those 1,300 triangles are the budget the owner asked for on
   Kaelith's [quoted words withheld].
5. **Not separators** (reported because they were tested): crease-run continuity (Kragox 0.08 and Sol 0.09 are as
   low as Kaelith 0.05), shell count, stacked share.

### A3. Same-function pairs: our hits copied their real counterpart's construction

| pair | construction match | owner |
|---|---|---|
| Caldera bow vs Twisted bow | both: swept limbs of long hard-creased strips; long crease runs 0.61 vs 0.58; hard 0.27 vs 0.37 | bow [quoted words withheld] |
| Rift Obelisk vs Wardens pillar | both: big planes (42% vs 68% of area), almost no soft creases (0.04 vs 0.02), firm folds | Strong |
| Kragox vs Vorkath | both: smooth welded skin, 2-3.6x head budget, 13-18x size range | Strong |
| Quiver v4 vs Dizana's quiver | **mismatch**: Dizana is a SOFT tapered tube (hard creases 0.09, 0 flat) with arrows and straps as 17 separate OPEN strips; Quiver v4 is one closed hard-edged box (hard 0.29, 72% flat-shaded): a leather case built like a steel slab | Usable, [quoted words withheld] |
| Vaelgor vs Vorkath | **mismatch** (A2) | Clearly below |
| Kaelith vs Sol | **mismatch**: layered without cutting (A2) | Usable |
| Warhelm vs Torva | **matched on the numbers**, lost anyway (A1) | Rework |

The rule this suggests (UNTESTED): *choose the construction from the real same-function reference before modelling*.
The Warhelm row shows it is necessary-looking but not sufficient: for a helm, silhouette idea, proportion and paint
decided the verdict.

## Part B · Paradigm shootout on the Eclipse Warhelm (board 02)

**Fair-test set-up.** Same brief (the frozen Stage 1 concept: dark steel dome, gold frame round a black T with angled
eye arms, gold brow lozenge, stepped brow, cheek guards, swept horns, neck lip), same proportions (B was given C's c3
envelope, T outline and horn path), same tags, same `osrs_paint` recipes as Warhelm Stage 3 (A keeps its Stage 3
hand tweaks, an advantage to A), same priorities, same `blender_export.py --priority 6` and `label_armour.py head
--template 26382`, same clay scale/framing and the same client cameras.

| | A baseline | B: modifier stack -> reduce | C: stepped sub-plate kit | Torva | Justiciar |
|---|---|---|---|---|---|
| how | hand-placed patch boundaries, one skin (Sitting i) | UV sphere + Lattice + Subsurf; mask/brow/cheeks = boxes with SimpleDeform bend/taper + Bevel; horns = cone on a CURVE modifier; collars/neck = tori; MANIFOLD Boolean union; T by Boolean difference; Bevel; then `osrs_reduce` + `weld_snap` | 14 explicit low-poly parts by vertex: open skull ring-loft, gold plate with a real T hole over a recessed void, stepped brow band, lozenge, solidified cheek plates, 4-sided horns in 6-sided bevelled collars, neck lip; `cut_hidden` | real | real |
| tris | 364 | 4,298 dense -> **409** (9 over the 400 cap) | 504 built, 104 never-seen cut -> **400** | 214 | 292 |
| size u | 34 x 43 x 32 | 44 x 55 x 41 | 44 x 55 x 37 | 30 x 41 x 31 | 28 x 40 x 34 |
| shells / open edges | 1 / 0 | 4 / 73 | 12 / 162 | 1 / 4 | 2 / 18 |
| step median | 2.1 u | 8.7 u | 1.3 u | 6.3 u | 4.9 u |
| fit.py (so_med) | PASS 1.8 | **FAIL 5.0** | **FAIL 5.0** | | |
| armourcheck | 0 FAIL 0 LOOK | 0 FAIL 8 LOOK (void area 0, darkest paint 21: no black face) | 0 FAIL 5 LOOK (stand-off cheek/jaw/nape, solidity front, cross-material dL 47) | | |

Revisions (each decided by looking at the previous one's clay + client renders):
- **c1**: 56 x 61 u, a bucket; the brow band wrapped into a hoop; the face plate a flat slab; 445 tris.
- **c2**: sized down; but with plate curve 0.07 the skull's front was AHEAD of the plate beyond |x| ~5.4 u, so the
  gold plate was buried and `cut_hidden` removed it (frame faces 30 -> 17): the client showed a dark face. A geometry
  bug, found by checking per-tag colours in the export.
- **c3**: plate 1.5 u forward with a gentler curve, skull face 1 u back. Entered.
- **b1**: first run had the EXACT Boolean silently drop the back of the skull and both horns (bbox ended at z -2), and
  an un-applied object scale made `weld_snap` collapse 4,450 tris to 29. Both fixed (MANIFOLD solver; `modifier_bake`
  now bakes the world transform). Then: mask floats ~5 u in front of the skull, cheeks stand off like doors. Entered.
- **b2**: lattice front pulled in, mask bent harder, taper sign reversed, cheeks turned in. WORSE: the taper flared
  the chin into a bib and the T opening dissolved into a broad dark area. Not entered.
- So C had 3 builds (one was a bug fix) and B had 2 design looks. Neither was given more; both stop short of what a
  fuller loop could do.

### Result (my reading of the renders; not the owner's)

**Neither paradigm closes the gap to Torva or Justiciar, at 3x or at 1x. I would not show B or C as candidates.**

- **C beats B.** From the front at 3x, C reads most clearly of A/B/C: gold frame, black T with eye glints, lozenge,
  stepped brow, rooted horns. But it is a pot helm with a face shield bolted on: the side view shows the plate
  standing off the skull; it sits 5 u off the head (fit FAIL); at 1x it is a larger gold bucket than either real helm;
  horns + collars read "Viking", not the concept's swept temple horns. Its stacked plates gave a 1.3 u median step:
  the kit did not even deliver the 5-6 u steps it was meant to.
- **B lost on craft control.** The dense modifier result was smooth and soft; collapse decimation to 409 tris made
  irregular triangles and broke the creases; the T's void paint disappeared. Every correction is indirect (a lattice
  point, a bend angle, a taper sign), and b2 shows one wrong sign undoes a revision. Two silent failure modes on the
  way (EXACT boolean dropping parts, un-applied scale) would have shipped garbage without the render check.
- **A vs C** is not settled by me: A fits the head and carves its face into one skin like Torva; C has the stronger 3x
  face read. Neither has Torva's big-plane + spike-row silhouette, which is what survives at 1x.

**What would actually have to change** (from A and B together, UNTESTED): block the envelope against the real helm
at the same scale FIRST and pass fit before any detail (B and C both skipped this, a departure from method rule 0.4
[quoted words withheld]); keep ONE skin with folds and 5-6 u steps (A1), not a kit of shells; put the
budget into the silhouette idea (crown, spike row, horn roots) and one brow band; keep face fields as a few big planes.

## Capability audit (headless Blender 5.2.2 on this machine; `capability_audit.py`, `data/capabilities.json`)

29 of 30 probes worked, each checked on its output, not just [quoted words withheld]:

| works headless | dead end / caution |
|---|---|
| bmesh ops (create, bisect_plane, extrude, bevel, triangulate, remove_doubles); edit-mode `bpy.ops.mesh.*` | **Sculpt-mode brush strokes**: `bpy.ops.sculpt.brush_stroke` poll fails without a window. No headless sculpting. |
| Modifiers: Subsurf, Bevel (incl. CUSTOM profile preset), Solidify, Remesh (voxel), Decimate (collapse), Weld, Triangulate, Smooth, Cast, Displace (procedural texture), Shrinkwrap, Lattice, SimpleDeform (bend/taper/twist), Curve, Mirror (with mirror_object, rotated object: symmetric in the probe) | **EXACT Boolean** passed the small probe but silently dropped half the helm in paradigm_b b1; MANIFOLD and FLOAT kept it. Always check the bake's bounding box. |
| Boolean EXACT / MANIFOLD / FLOAT on a 3-solid union | Mirror in b1 (rotation + SimpleDeform + Bevel parts) came out asymmetric; the isolated probe did not reproduce it. Not diagnosed; b1 mirrors baked meshes instead. |
| Geometry Nodes built from Python (mesh line -> instance cones -> realize) | Blender's Python has numpy but **no scipy, no PIL** (use the venv for those). |
| `quadriflow_remesh`, `voxel_remesh` | Collapse decimation with `delimit={'SEAM'}` can stop far above its target: the first (broken-scale) b1 run asked for 420 and stopped at 831. Check the count after reducing. |
| Workbench (1.2 s), EEVEE (19 s on the UHD 630), Cycles + Freestyle lines | |
| mathutils BVHTree ray casts, KDTree | |
