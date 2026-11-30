# N5 method: TRELLIS.2 textured master → OSRS native boss model

**Status:** every rule is **UNTESTED**. It stays untested until the owner judges a render built with it.
**Evidence:** `REPORT.md`, `metrics.json` and boards 01–02 in this track.

**Script:** `trellis_to_osrs.py`, run with venv Python 3.13 (`{ADAPTER_DIR}/venv`) and Blender 5.2.2 LTS.

```
python -I -B trellis_to_osrs.py all BOSS M4          # prepare + build
python -I -B n5arena.py pack ; python -I -B n5arena.py capture     # native Fortis captures
python -I -B concept_n5.py ; python -I -B boards.py ; python -I -B summarize.py
```

To add a boss, put an entry in `BOSSES` (GLB name, pure-Blender height, NPC size, family, landmark weight) and in `roles.py` (Lab colour rules and the HSL swatch per role).

## Pipeline (what M4 does)

1. **Stage (Blender, `bl_stage.py`).**
   - Import the GLB and weld by 1e-5. TRELLIS meshes arrive split along UV seams into 2–3k islands with 39–45k open edges.
   - Scale to the pure-Blender build's height in game units, ground at z = 0, centre on the bounding box. The front stays at −Y, which becomes model −z.
   - Save the base-colour and ORM textures.
   - Also produce M1 (Blender COLLAPSE) and the voxel/QuadriFlow inputs for M3a.
2. **Repair the master, not a voxel remesh (`repair.py`).**
   - Drop crumbs under 60 faces.
   - Delete faces on non-manifold edges (fins).
   - Fan-fill every boundary loop, splitting loops at pinch vertices.
   - Result: 0 open, 0 non-manifold, genus 99–153.
   - **Do not voxel-remesh TRELLIS output** at 1.5–4 u. Thin plates perforate (genus 274–1,802), or cavities fill (volume ×2.5), or an SDF regrid shatters the helm.
3. **Colour roles.**
   - Take the mean of four barycentric UV samples per face.
   - Classify by Lab rules per boss (`roles.py`).
   - Apply four rounds of area-weighted majority smoothing.
   - Dissolve colour islands smaller than 1.5 × the final mean triangle area. The hot role is allowed 0.06× that.
   - The TRELLIS ORM map is uniform, so metallic cannot identify gold. Use hue and chroma.
4. **Seam-locked quadric collapse (`qem.py`) to 3,800.**
   - Colour-role boundaries are hard constraints:
     - an interior vertex may only collapse onto a boundary vertex;
     - two boundary vertices may only collapse along a boundary edge;
     - corners never move.
   - Boundary planes carry weight 20 × |e|².
   - Edges at 35° or more get soft crease planes.
   - Flip guard 0.3. Link condition enforced.
   - |e|² regulariser 0.002, quality penalty 0.3, qmin 0.05.
   - Landmark vertices (the head box plus hot/small roles) cost W× more: 2 for Valkyrion, 3 for Ignithrax, 5 for Charybdon. This shifts their budget share by only 2–3 points.
5. **Post-repair** removes the few fins QEM leaves.
6. **Integer snap.** Round to whole units. Two vertices may never merge, and no face may reach zero area; offenders step 1 u along their normal. Plain rounding made 21–58 non-manifold edges on thin rims.
7. **N4 paint.**
   - Each role gets its HSL swatch, copied from the pure-Blender paint of the same boss so the palettes match.
   - Albedo lightness is graph-smoothed within the role and split into 2 levels.
   - Add ±5 L top-light from up-facing only; the master's baked side light is dropped.
   - The L ≤ 12 floor applies only to socket and mouth roles.
   - Every face smooth, no split vertices, header 0/0.
8. **Encode** with `tools/author.py` `Mesh.vert(x, z, y)` and reversed winding, then audit:
   - cleancheck;
   - `npc_surface_audit`;
   - `blueprint_check`;
   - topology, genus and slivers.
   - Save `out/BOSS-M4.blend` with `packed_hsl` materials and an `n5_role` face attribute.

## Rules this track proposes (all UNTESTED)

- **N5-R1.** Repair and decimate the welded master surface. Never decimate a voxel remesh of a thin-walled AI sculpt: handles make the budget unreachable, and the final collapses destroy volume.
- **N5-R2.** Lock colour boundaries topologically during collapse; do not hope a weighted collapse keeps them. M1 → M2 cut splotch from 12–26% to 5–6.5% and dead black from 54% to 0.2% on Ignithrax.
- **N5-R3.** Never trust cleancheck alone on a retopologised AI mesh. QuadriFlow scored 7/7 on holed, shredded models (227 open edges, IoU 0.49).
- **N5-R4.** Snap to the integer grid with a no-merge guard.
- **N5-R5.** Region vertex weights do not buy face detail at 3,800 tris. Give the head its own fixed budget (next test).
- **N5-R6.** Expect TRELLIS to lose or invent anything the input views do not show (tabard, cape rear, bone colour). Paint roles from the concept, not from TRELLIS albedo (next test).

## Versions

Blender 5.2.2 LTS (d13f752e3b9c). Python 3.13 venv with numpy, scipy, Pillow and OpenCV; exact versions are in `metrics.json`. No new packages were installed. No paid API or GPU time was used: the GLBs were supplied.
