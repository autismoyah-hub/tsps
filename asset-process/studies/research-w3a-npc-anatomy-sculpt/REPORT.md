# REPORT: W3-A — Boss/NPC design, 3D anatomical sculpting paradigm and structural defect autopsy

2026-11-29.

- Code, data and documents: `{ROOT}/studies/research-w3a-npc-anatomy-sculpt/`.
- The four boards: `{ROOT}/render/research-w3a-npc-anatomy-sculpt/`.

**Every rule, threshold, workflow and the declared paradigm winner is UNTESTED. Nothing here is acceptance. The pilot is
a research pilot: unjudged, unrigged, and not taken through a concept gate.**

## Environment

- Revision-239 cache.
- The game's own renderers: `asset_npc.exe draw` for model pictures, `arena_view.exe` for the Fortis Colosseum (classic
  mode, the client's map loader, actor path and software painter).
- Blender 5.2.2 LTS, headless, `--factory-startup`.
- Python 3.13.17 with NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0.0, OpenCV 5.1.0 (venv `{ADAPTER_DIR}`).
- Nothing left this machine: no paid API, no image generation, no GPU rental.
- Nothing was written outside the two W3-A folders. Imported modules' folders were checked for new files and none were
  found.
- Other tracks' modules were used read-only, with their work and data paths redirected into this folder:
  - `research-boss-motion/bmlib`
  - `research-r1-authoring-paradigm/osrs_sculpt`
  - `research-effects2/fxpack`
  - `research-w1a-surface-palette/surface_audit`
  - `research-boss-anatomy/regions.json`
  - `tools/author`, `tools/osrscache`

## The answer in ten lines

1. **Two different failures.**
   - **Kaelith v5 is structurally defective:** its armour is 74 loose skins laid on a body (largest skin 8 % of the
     surface, 36 % of it hovering in an air slit). Both are outside every real humanoid (real median 2 skins; slit at
     most 21 %).
   - **Vaelgor v3 is badly designed but well constructed:** one skin, no slit, Vorkath-level head density. It is a squat
     hunched block (L/H 1.48 vs Vorkath 2.22) whose head is walled in by upright wing slabs, under shard spikes.
2. **Within our six humanoid builds the grade tracks the head** (n = 6, post hoc):
   - head hidden, front and side views: ρ −0.93;
   - head breaking the profile: ρ +0.93;
   - see-through negative space: +0.83;
   - skin count: −0.74;
   - detail concentration: +0.68.
3. **Pooled over all 14 graded builds, archetype confounds everything** (every Strong build is a beast). No rule is drawn
   from pooled correlations.
4. **The audit cannot see bad design by itself.** Kragox (Strong) falls outside the real range on several metrics, and
   Vaelgor v3 passes almost all construction metrics. Design must be gated before polygons.
5. **Paradigm shootout, honest winner P4 (UNTESTED):** one quad cage locked to the silhouettes, Catmull-Clark L1, and
   armour as welded extruded plates with an inset trim ridge.
   - The only paradigm with both 1 skin / 0 % slit and real stepped plane changes (crisp folds 21–22 % vs P3's 12–16 %;
     real 30–36 %).
   - P1, our baseline, reproduces the Kaelith defect (11–24 skins, 11–28 % slit).
   - P2 (metaball, voxel, decimate) gives soft dough with 15 % slivers on the drake.
   - P3 is the clean base but plain.
6. **No paradigm fixed richness.** Real Vorkath's head alone spends 531 triangles on an open jaw, teeth and spikes. The
   paradigm makes the form clean; the concept makes it interesting.
7. **Design grammar (UNTESTED):**
   - one idea and one shape hook;
   - the head as focal point, breaking the outline;
   - detail focused in 2–3 zones with quiet dark rest zones;
   - an open, grounded stance with the weapon to the flank;
   - one continuous body with armour fitted in;
   - proportion before polygons.
   - Null result: accent-colour count and dominance showed no relation to grades.
8. **The Owner Concept Gate:** an 8-point checklist (identity and hook, front/side/3/4 turnaround with extents as numbers,
   1× black-fill test, head plan, stance, focal map, construction plan, real-boss line-up) before any 3D polygon.
9. **Fortis pilot, the "Ashen Sand-Wyrm" (P4):**
   - Construction: 3,530 triangles, 1 skin, 0 % slit, 0 % flat.
   - Palette: 34 colours, 80 % of the area at L ≤ 32, zero clash.
   - Head: 92 % of its profile clear of the outline, 2 % hidden at 3/4.
   - In the Colosseum it reads as one clean creature beside Vorkath, Sol and Kragox, and beside Vaelgor v3 and
     Kaelith v5.
10. **The pilot is also plainer than every boss beside it.**
    - Fold-line density is below the real p10 (W1-A `surface_audit`).
    - Sliver share by count is 15.9 %, above the real p90 (2.5 u inset rims).
    - The forelimbs are thin stilts.
    - It tests the paradigm, not an owner-approved design.

## Deliverables

| file | what |
|---|---|
| `render/.../board-01-anatomy-defect-autopsy.png` | Vaelgor v3 vs Vorkath, Kaelith v5 vs Sol, Kragox vs Vardorvis: lit client render, Blender wire with skins / air slits (red) / head (yellow), clay matcap; measured captions; 16-boss real atlas (lit + matcap); 8 metric strips vs real distributions; native ~1× strip; findings |
| `render/.../board-02-sculpt-paradigm-shootout.png` | 4 paradigms × 2 targets beside real Vorkath / Sol / Vardorvis crops: client painter at 3/4, profile and front, Blender wire and clay, native ~1×; measured table; verdict |
| `render/.../board-03-cool-boss-design-grammar.png` | 34-boss atlas (20 real + our 14) with measured head outline and accent clusters; head readability at 3× and ~1×; 6 grammar strips; laws L1–L6; Owner Concept Gate |
| `render/.../board-04-paradigm-pilot-fortis.png` | Fortis Colosseum at played 1× and native 3× (same camera, 3× samples): pilot vs Vorkath / Sol / Kragox and vs Vaelgor v3 / Kaelith v5; pilot turnaround; wire and clay; measured table; W1-A surface audit; honest assessment |
| `NPC-ANATOMY-DEFECT-AUTOPSY.md` | Sub-Study 1 method, metrics, results, findings |
| `BLENDER-NPC-SCULPT-PARADIGMS.md` | Sub-Study 2 setup, results, winner, P4 recipe, headless gotchas |
| `ICONIC-BOSS-DESIGN-GRAMMAR.md` | Sub-Study 3 measures, laws, Owner Concept Gate |
| `npc_form_audit.py` | reusable audit (library + CLI): construction, plane changes, gesture, profile, silhouette, head |
| `sculptkit.py` | P4 as a reusable Blender kit: `loft`, `frames_along`, `extrude_path`, `subdivide(where=)`, `plate`, `export_json` (canonical order) |
| `paradigms.py`, `pilot.py` | Blender builds (shootout, pilot) |
| `w3lib.py`, `boardlib.py` | registry, posing, client rendering (`draw_fit`: native fit, never resampled up), board helpers |
| `pack_cache.py`, `fortis.py` | private packed caches (fxpack, ids checked free, read back byte for byte); Fortis staging |
| `w3_measure.py`, `w3_analysis.py`, `w3_export.py`, `w3_render.py`, `w3_grammar.py`, `w3_grammar_corr.py`, `paint_export.py`, `shoot_render.py`, `pilot_export.py`, `bl_autopsy.py`, `board01-04.py` | pipeline |
| `reproduce.ps1` | full regeneration order |
| `data/*.json`, `data/tables.md`, `data/pilot-surface-audit.txt` | all measurements (PRIVATE: cache-derived) |
| `pilot/` | pilot `.json` / `.blend` / `.bin` / `.def` |

## What I checked

- **Every board was inspected section by section at full resolution.** Defects found and fixed:
  - `cv2.fillPoly` even-odd filling made fake holes;
  - nested-contour double counting;
  - crease runs merged into one network (now chained only through straight continuations);
  - translucent VFX and helper boxes counted as form (now opaque only);
  - mis-framed renders (aim point and probe direction in `draw_fit`, plus black fill when a crop exceeded the cell);
  - an unfair −52° hero angle that hid Kaelith's face (now −35°);
  - head outlines offset between draw paths (now registered by silhouette IoU);
  - metaball size clamping (P2's collapsed torso);
  - face orientation on extrusion (P3 fin arms);
  - plates cut after triangulation;
  - square creased limbs and a 100-colour speckled palette on the pilot.
- **Text corrections made after checking against the data:**
  - the 3/4-view head correlation is −0.46, not −0.93;
  - "only v2/v3 inside the real skin band" (v1 is also Usable);
  - the main-skin share is a median, not a range;
  - the pilot shares one-skin construction with Vaelgor v3, so it is not better on that point.
- **Posing fidelity.** Silhouettes of my posed meshes match the client path: identical pixel areas, IoU 1.0 where the
  centring agrees.
- **Packing.** Both private caches (`audit`, `fortis`) were read back byte for byte by fxpack.
- **Reproducibility.**
  - `pilot.py` re-run gives a byte-identical `pilot.json` (SHA-256 `07e6c6f3...`).
  - Paradigm A-P4 re-run differs on 2 of 802 vertices: `remove_doubles` keeps an order-dependent survivor. This is
    reported, not fixed.

## What I did not check, and departures

- **No owner verdict on anything.**
- **The pilot was not taken through the Owner Concept Gate.** The brief asked for the pilot directly. I designed it to the
  Board 03 laws myself.
- **The pilot has no rig or animation.** It is shown in bind pose. Kaelith v5 appears in Fortis as its stand-frame-0
  pose written as a static model: its weighted rig needs its own packer, and the static model is lit on posed normals.
- **Paradigm budgets are not equal.** P4 uses 1.5–2.2× P3's triangles; an equal-triangle comparison was not run.
- **Sculpt-mode brushes need a window context** and were not tested headless. P2's "flatten / pinch" is a geometric
  unsharp mask.
- **Head masks are approximate.** Hand-placed spheres for 19 subjects; Araxxor and Phosani head masks did not register.
- **The ~1× size in Boards 01 and 03 is approximate** (0.26 px per unit of height, R2 convention). Board 04's 1× is the
  true played camera.
- **Correlations are small-n and post hoc** with roughly 60 metrics tried; some will be chance.
- **Brief subject substitutions:**
  - Phosani's Nightmare is NPC 9416 (same model as The Nightmare).
  - Akkha is 11790.
  - The Great Olm was not included, because it is a loc and not a posable NPC. Hydra, Leviathan, Tekton, Kephri,
    Tormented Demon, Amoxliatl and Nylocas Vasilias were added instead.
  - Eldric was excluded (its opaque mesh is nearly empty).

## Worse than the reference, said plainly

- **None of the 8 paradigm busts approaches Vorkath's or Sol's richness.** They carry the spec's idea and no more.
- **The pilot is plainer than Vorkath, Sol and Kragox, and arguably than Vaelgor v3:** fewer crisp folds (18 % vs 33 %),
  thin forelimbs, a simple column body and a regular stack of scutes. Its slivers by count are above the real p90.
- **The design laws are hypotheses.** Accent and colour measures showed nothing; only the head and detail-focus measures
  tracked the owner, and only within the Kaelith family.

## Suggested owner questions and predictions

1. **Board 04:** "Beside Vaelgor v3 and Kaelith v5 in Fortis, is the pilot's construction (one clean continuous body,
   readable head) the right direction, even though it is plainer?"
   - Prediction: yes on construction; Clearly below or Usable on overall quality because of low detail.
2. **Board 03:** "Do laws L1–L6 match what you mean by 'cool' versus 'ugly'? Would you sign concepts through the
   8-point gate before modelling?"
   - Prediction: yes, with additions about theme and personality.
3. **Board 02:** "Which bust (P1–P4) is closest to how a Jagex boss is built?"
   - Prediction: P4.
