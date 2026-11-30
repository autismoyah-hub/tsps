# Authoring method v2 (geometry): replaces blind Python tube/loft scripting

**Status: UNTESTED.** Built from R1's measurements (PARADIGM-STUDY.md) and from what failed in its own shootout.
Nothing made with it has an owner verdict. It sits UNDER `{PROJECT_REPO}/docs/knowledge/OSRS-ASSETS-METHOD.md`
(section 0 corrections win where they differ) and does not change how assets are judged: the owner's verdict on the
render is the only acceptance; gates mean [quoted words withheld].

Module: `osrs_sculpt.py` (Blender 5.2, headless). Run Blender as
`"{BLENDER}" -b --factory-startup --python-exit-code 1 --python X.py -- args`.

## Step 1 · Autopsy the real same-function references before modelling

1. Pick 2-3 real models of the same function by LOOKING at them (method rule 0.6). Extract them
   (`extract.py` pattern: cache model id -> `data/<key>.json`, y-up game units, stored winding kept).
2. Run `osrs_sculpt.topology()` and `render_views()` on each (as `autopsy.py` does) and write a one-page
   **construction sheet** for the asset:
   - one skin or several shells; what each shell IS (Torva: 1 skin; Sol: body + pauldrons + weapon; Dizana: a tube
     plus arrows and straps as separate OPEN strips);
   - open where unseen? (real helms: yes);
   - flat-shaded share (every real model measured: 0);
   - step sizes where it steps (real helms 5-6 u), triangle-size range (real creatures 13-23x), head budget
     (Vorkath 3.6x, Kragox 2.0x), never-seen share (real <= 9%);
   - from the budget map (red/blue): WHERE the small triangles go (brow band, spike row, jaw/teeth) and where the big
     ones lie (face fields, flanks).
3. Choose the construction to match. Hits matched their counterpart (Caldera ~ Twisted bow, Obelisk ~ Wardens pillar,
   Kragox ~ Vorkath); misses did not (Quiver v4 ~ a box where Dizana is a soft tube; Vaelgor all flat-shaded;
   Kaelith layered without cutting).

## Step 2 · Envelope and silhouette first, at the reference's scale

4. Block the outer envelope only (ring_loft with 6-10 point rings, few rings) in game units, **sized from the real
   range** (method rule 0.4). For worn pieces, put the real worn model and the body kit in the same scene.
5. Render clay front / side / 3-4 at ONE fixed scale beside the references (`shootout_render.py` pattern: fixed
   `FOCUS`), and the client 3x and 1x (`client_render.py`). Fix size and silhouette here.
6. Pass the fit gate (`research-fit/fit.py X-labelled.bin head+hair+jaw`) on the blocked envelope BEFORE detail.
   R1's B and C skipped this and both ended 5 u off the head (fit FAIL) after all the detail work.

## Step 3 · Detail by explicit vertices, on one skin

7. Model the main form as ONE skin with folds, by explicit vertices (Kit / ring_loft / band / plate_with_holes in a
   script, parameters in one dict). Separate shells only where the reference has them (pauldrons, arrows, straps,
   weapon). Do NOT build main forms from a modifier stack + decimation: R1's Paradigm B gave irregular triangles,
   broken creases, lost paint regions and silent failures; every fix was indirect.
8. Steps that must read: 5-6 u at helm scale (~7 px at the 3x camera); drop steps under ~3 u.
9. Spend triangles on the silhouette idea and one band (crown, spike row, horn roots, jaw and teeth); keep fields as
   a few big planes. Check with the budget map, not with a count.
10. Few-sided sections where a part should show planes (4-sided horns show four tones); smooth shading everywhere
    unless the reference marks faces flat.
11. Cut what is covered (`cut_hidden`) and leave open what nobody sees. Target never-seen <= ~9% (real max measured).

## Step 4 · The render loop is the authority

12. Every revision: clay (fixed scale, wire, creases) + client 3x hero / front / side + 1x native, beside the real
    references. Write in the script what you changed and why, from what you saw (`REVS` dict in `paradigm_c.py`).
13. Check the export per tag (colours, priorities, face counts per tag): R1's c2 lost its gold face to a buried plate
    and only a per-tag check of the export showed why.
14. If several revisions of parameter tuning stay structurally wrong, change the modelling method (method step 3.1),
    do not keep tuning.

## Step 5 · Hand-over

15. Gates (fit, armourcheck/cleancheck, preflight) mean ready to show. Report what is worse than the reference in
    plain words, with the renders.

## Tools that work headless, and the traps (from `capability_audit.py`)

- Works: bmesh, edit-mode ops, all common modifiers, Geometry Nodes from Python, quadriflow / voxel remesh,
  Workbench / EEVEE / Cycles+Freestyle renders, BVHTree / KDTree.
- Dead end: sculpt-mode brush strokes (no window context).
- Traps: EXACT Boolean can silently drop parts (check the baked bounding box; MANIFOLD worked); bake the object
  transform before any integer snap; seam-delimited collapse decimation can stop far above target; Blender's Python
  has numpy but not scipy or PIL.
