# N5-v2 method: N7 TRELLIS.2 master → OSRS native boss (head-budgeted, concept-painted)

**Status:** every rule is **UNTESTED** until the owner judges a render built with it. The evidence is in `REPORT.md`, `metrics.json` and board 01.

**Run:** `reproduce.ps1`, or per boss with the venv Python 3.13 and Blender 5.2.2 LTS:

```
python -I -B trellis_to_osrs_v2.py stage BOSS      # import, weld 1e-5, height-match, front -Y, textures
python -I -B trellis_to_osrs_v2.py prepare BOSS    # hidden shells, repair, (wing thicken + voxel), head region, features, roles
python -I -B trellis_to_osrs_v2.py build BOSS      # two-region seam-locked QEM, flips, crumbs, post roles, snap, N4 paint, encode, audit
python -I -B trellis_to_osrs_v2.py rig BOSS        # rigging-clearance measurements
python -I -B trellis_to_osrs_v2.py repaint BOSS v2 tag=X k=v   # paint ablation only (not idempotent; never ship from it)
```

**To add a boss:**
- an entry in `BOSSES`;
- a `head_mask`, `ROLES`, `SWATCH`, `SMALL`, `HOT` and `RESTORE` entry in `roles_v2.py`;
- any anatomical features it needs in `features_v2.py`.

Check `work/BOSS/roles-preview.png` (the last tile tints the HEAD_REGION) before building.

## Steps

1. **Delete enclosed shells.** A shell whose every vertex lies under the main skin is a hidden TRELLIS duplicate (the Ignithrax N7 master had 19). Never union these; they are not features.
2. **Repair (N5).** Remove fins, fan-fill loops, drop crumbs under 60 faces.
3. **Look for handle knots.** Compute the local Euler characteristic per region box.
   - If thin, interpenetrating sheets carry dozens of handles (Ignithrax wing wrists: χ −197), Solidify those vertices only (+4 u).
   - Then voxel-remesh at 1.6 u, pre-collapse to 160k, repair, and transfer the albedo by nearest surface samples.
   - Without this, QEM spends the budget on the knots and destroys the body.
4. **HEAD_REGION.**
   - Cut along a neck plane; make it oblique so swept horns stay with the head.
   - Keep the largest connected head component; enclosed islands swap sides.
   - Ignithrax: y < −345 + 0.75 (z − 300), z > 200. Charybdon: y < −40, z > 296, |x| < 84.
5. **Roles from anatomy first, albedo second.**
   - Wings: |x| > 105, z > 230.
   - Spars: wing faces with L* ≥ 25 and C < 8.5.
   - Mouth: pink albedo inside the snout, plus a normal ray-march across the gape. Throat ember: the back 28% of the mouth.
   - Charybdon chest: tan → dark ribs, dark centre gaps → ember, glow → core.
   - Back carapace: faces > 5 L* darker than their 18 u neighbourhood → fissure.
   - Spikes and horns: tip-ness > 0.55 → ember tip.
6. **Smoothing and island dissolve (N5).**
   - The minimum island area is set per region (head triangles are about 3× smaller).
   - Small-on-purpose roles are allowed 0.06× that minimum.
   - Voting never crosses the neck seam.
7. **Two-region QEM** (`qem.py`, region + targets): head 950 and body 2,950.
   - Labels = role + n_roles × region, so the neck seam is a locked feature curve. The result is one welded skin with no stitching.
   - Settings: beta 0.004, qpen 0.6, qmin 0.05, crease 35°, boundary weight 20.
8. **Post-repair (N5).** Then run the flip pass: same role and region, dihedral ≤ 12°, only when min quality rises 15% and both normals agree.
9. **Drop crumb shells under 8 faces.** These are back-to-back pairs that count as a cleancheck lump.
10. **Post-decimation roles** (one triangle wide on purpose):
    - wing seam (thin membrane faces on the arm edge);
    - belly crack (thin faces on plate borders);
    - Charybdon core centre;
    - talon restore (≥ 25% master vote);
    - eye mirror across x = 0, then one ring of growth.
11. **Integer snap (N5)**, with the no-merge guard.
12. **N4 paint.** One HSL per role at the middle of its swatch, plus per-part value steps:
    - Ignithrax: legs −1.5, tail +1, outer membrane +2, dorsal top bevel +2, alternating belly plates +3.
    - Charybdon: back-slab top bevel +4, legs −2, pauldrons +2, rib tops +2.
    - No top-light: the steps give an up-correlation of 0.13–0.15.
13. **Encode and audit.** Encode with `tools/author.py` and run cleancheck and the N4 audit. Write the `.blend` with `packed_hsl` materials plus `n5v2_role` and `n5v2_region` face attributes.

## Rules this track proposes (UNTESTED)

- **N5v2-R1.** Give the head a fixed triangle budget in the same collapse, with the neck as a locked feature curve. At 950 of 3,900 tris the open jaw, fangs and eyes survived at 600 px; at N5's region weighting they did not.
- **N5v2-R2.** Before decimating an AI sculpt, measure handles locally. Thicken and voxel-fuse only the thin, interpenetrating parts.
- **N5v2-R3.** On dark materials, paint one level per role and put value in per-part steps. Albedo-noise levels below cleancheck's commit step become splotch: 12.3% against 2.6%.
- **N5v2-R4.** Paint one-triangle-wide roles after decimation. Locking them into the collapse pins hundreds of faces.
- **N5v2-R5.** A pose generated from a picture other than the concept costs silhouette fidelity. Ignithrax N7 front IoU was 0.406 against pure-Blender's 0.583. Generate the master from the concept's own pose.
