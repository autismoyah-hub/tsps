# REPORT: tools-blender-craft (OSRS Blender Craft Toolkit, priority #1 after sitting 2026-11-30-h)

Folder `{ROOT}/studies/tools-blender-craft/`; proof boards `{ROOT}/render/tools-blender-craft-proof/`.
Blender 5.2.2 LTS (bundled numpy, mathutils); venv Python 3.13.17, NumPy 2.5.5, Pillow 13.0.0.
`P` = `{PYTHON} -I -B`; `BL` = `"{BLENDER}" -b --factory-startup --python-exit-code 1 --python`.
**Every authoring rule and default here is UNTESTED. Nothing here is accepted: both proofs are for the owner to judge.**
Nothing was sent off this machine; no image was generated; no paid API was used.

## Deliverables

| | file | what |
|---|---|---|
| 1 | `paint_study.py`, `PAINT-STUDY.md`, `data/study.json`, `data/textures.json` | facet-paint study: 13 real models vs 6 of ours |
| 2 | `osrs_paint.py` (+ shared `craftgeo.py`) | recipe-driven facet paint with BVHTree cavity/AO, ramps, hue/sat steps, seam breaks, selective texture, diagnostics |
| 2 | `proof_quiver.py` (Blender), `proof_quiver_board.py` (venv) | Proof 1 `quiver-v3-paint-ab.png`, `out/quiver/` |
| 3 | `osrs_mesh.py` | beveled_plate (+ socket cut in), recessed_socket, tapered_limb, carved_chitin_segment, faceted_blade, slumped_ground_drop, to_blender, fuse, snap_integer |
| 3 | `proof_mesh.py` (Blender), `proof_mesh_board.py` (venv) | Proof 2 `mesh-primitives-proof.png`, `out/mesh/` |
| 4 | `blender_preflight.py` | `preflight(objs, mode)` in Blender; `P blender_preflight.py X.bin --mode ...` on exports |
| 5 | `BLENDER-CRAFT-GUIDE.md`, `CONCEPT-RULES.md`, this report | handbooks |

```bash
BL paint_study.py -- measure ; P paint_study.py textures ; P paint_study.py table
BL proof_quiver.py ; P proof_quiver_board.py          # identity, gate, crossings, pixels, board
BL proof_mesh.py   ; P proof_mesh_board.py            # gate, cleancheck, gapcheck, preflight, board
```
Times: study 8 s; quiver Blender 2 s, board+checks ~35 s; mesh Blender ~3 s, board+checks ~25 s.

## 1. Study: what real Jagex paint does (detail in PAINT-STUDY.md)

1. **Mechanism.** The client shows a bare face at `L x brightness / 128` under one near-horizontal light, with no AO;
   a **textured face ignores its HSL** (render test: forcing textured faces' L to 2 or 120 changed 0 of 8,999 pixels).
   Real paint does not follow the engine's light (r = 0.02).
2. **Wide ramps, mid values.** Real main materials span 21-62 L (p10..p90) on gear; Quiver v3's leather 9 (L 11-20).
   Up-facing faces are lighter on armour/metal (r(L, up) 0.3-0.5; equipment median 0.18; bosses 0.05).
3. **Cavity is a metal technique.** Neutral metals paint exposed faces +24..+43 L over occluded ones; leather and gold
   do not (Dizana's leather is reversed). Creases darker on most real materials; Quiver v3's steel creases are +22 lighter.
4. **Shadows step hue down and lose saturation** (Dizana -1.3 hue, Branda -1.1, Sol -0.6; less saturated on the darker
   side in 4 of 6 hued models). Ours: zero hue or sat steps on every equipment build.
5. **No bevel highlight lift** (ridges often darker: Dizana gold -22, Justiciar -16). **Paint varies inside flat areas**
   on real gear (0.08-0.25 of flat edge length) and almost never on ours (0.01-0.05): the measurable face of "flat
   constant HSL per part". Cross-material seam contrast: real 12.6-32 L, Quiver v3 35-39.
6. **Texture.** None of the 13 real models uses a texture; tile 95 is on no worn item. Tile 95 is neutral grey with
   texel sd 0.018: on Quiver v3 it replaced 60% of the ground model's area, discarding the leather's hue and ramp for a
   near-flat grey lit only by the engine. That is the mechanism of "muddy".

## 2. Proof 1: same-mesh A/B on Quiver v3

Opened the frozen `meridian-quiver-stage2.blend` read-only, kept the Stage 3 author's part map (which faces are leather /
steel / brass: the design), and painted every face with `osrs_paint`: (a) bare HSL, (b) + texture 32 (warm hide) only
where the selective rule allows (5-6% of area). Exported with `blender_export.py` exactly as Stage 3 (worn `--priority 3
--labels 8,4`; ground `--priority 3`).

Verification (`out/quiver/verify.json`):
- **Geometry identity**: all four exports equal the frozen Stage 2 grey binaries in vertices, faces and order, flat/
  smooth, priorities, alpha, vertex and face labels (also the Stage 3 binaries as judged).
- **tools/gate.py original-object** (Stage 3 bands `--faces 300,580 --size 68,76,12,26,30,60`): **VERDICT PASS** on
  both ground variants (`gate-ground-facet*.txt`).
- **Posed crossings** (quiver audit method; idle 12, walk 8, run 8, slash 10, stab 6): **0 strict crossing pairs in
  44/44 frames** on standard clothes and on Meridian v5, both variants.
- Reproducible: a second fresh Blender run gave byte-identical binaries (hashes in this report's appendix).
- Paint numbers (bare, worn / ground): paint change inside flat areas **0.18 / 0.09** (Stage 3: 0.01 / 0.03; real gear
  0.08-0.25); across-material |dL| **21.1 / 15.8** (Stage 3: 38.6 / 35.1; real 12.6-32); leather L p10/50/90 16/24/33
  (Stage 3 11/15/20); 2 hues and 2 sats per hued material; dark share 0.23 / 0.22 (Stage 3 0.41 / 0.40).
- Lit item pixels at the hero cameras (L*, p10/p50/p90; probe-masked, `pixels` step):

| yaw 896 / 1216 | Dizana 28951 | Stage 3 as judged | osrs_paint bare | osrs_paint + tex 32 |
|---|---|---|---|---|
| L* p10/p50/p90 | 2.2/13.2/24.6 · 4.9/18.0/29.1 | 4.2/11.0/33.4 · 7.0/11.5/39.0 | 5.3/11.5/29.8 · 5.5/11.8/37.9 | 5.1/13.1/29.8 · 5.5/13.2/37.9 |

**Honest visual critique** (I looked at `quiver-v3-paint-ab.png` at 100% and at 2x crops):
- Better than Stage 3, in my reading: the case now reads as **warm brown leather** instead of charcoal; its planes step
  in tone from face to face (the top and the outer face lighter, the underside and the strap returns darker) so the
  form reads without texture; the steel collars are neutral grey (an s1 hue-40 first try read **lavender**: fixed to
  s0 after looking, as every real metal measured is s0); the gold clasp is less blown-out (L 47-62, not 76-92).
- Not better: the overall lit value hardly moved (median L* 11.5 vs 11.0); at 1x game zoom the four columns are hard
  to tell apart; the selective-texture variant differs from bare HSL only by faint warm streaks on the upper case.
- **Still far from Dizana's quiver 28951**, and paint cannot close that: Dizana's reads by a large **saturated blue
  field with a red-and-gold sun motif** on a simple tapered tube; ours has no motif field and stays a dark object
  with a gold clasp. That is design and concept (CONCEPT-RULES.md), not facet paint. Whether the repaint "beats" Stage
  3 is the owner's call; I would show the bare-HSL variant and not the textured one.
- r(L, up) on our small metal and gold parts came out 0.5-0.8, above the real 0.02-0.51: the ramp leans more on facing
  than real gear does on those parts. Not tuned further.

## 3. Proof 2: primitives composite ("Keystone pauldron")

`beveled_plate` (curve 9, keel 2.5, taper .22) with an amber `recessed_socket` cut into its rings, three
`carved_chitin_segment` lames over the crown, a bevelled `faceted_blade` fin; parts **fused into one skin**
(`om.fuse`: exact boolean, then `snap_integer` repair); ground version by `slumped_ground_drop` (face up, level:
roll 3, yaw 31, tilt 0.1 deg, axis_share 0.089, up_share 0.160 against the chest-armour band 0.22); painted with
`osrs_paint` (neutral steel, blackened lames, dark seams, gold collar, amber gem: two hue families + neutral metal).

Verification on the exported ground item (`out/mesh/`): **gate.py original-object VERDICT PASS** (`--faces 300,900
--size 50,80,15,35,40,70`; 778 faces, 66 x 21 x 58, base 0, flat share 0.93); **cleancheck INSIDE on all 7 lines**
(one skin 1.00); **gapcheck concave 0.071 PASS** (cut 0.047); **preflight 0 FAIL, 1 LOOK** (paint change inside flat
areas 0.308, above the real gear 0.10-0.25: risk of mottle). The upright review copy: cleancheck 7/7, gapcheck PASS,
but **preflight FAIL: 4 same-direction edges** left by the boolean at whole-unit scale (a construction view only, not
an export target; not repaired).

What it took to get there (all caught by the preflight or the board, all fixed in the module): all faces first exported
smooth (gate needs flat share < 1; hard-surface tags now flat, gem smooth); separate shells (cleancheck one-skin 0.48 ->
`fuse`); the exact boolean left 79-105 triangles that collapse at whole units and 144-175 winding flips (->
`snap_integer`: snap, merge, dissolve, drop extra faces on non-manifold edges, fill, recalc); the first drop lay
**face-down** hiding the keystone (-> `show=` vector); the plate back was one radial fan shading as a "pie" (-> back
rings); a 25-degree roll lifted it to 36 units (-> level rolls for plate-like items).

**Honest visual critique** (`mesh-primitives-proof.png`): the keystone reads at 1x (amber in a gold ring) and the
object lies level and face-up like the real chest pieces. But it is a **generic grey slab** beside Justiciar and Torva:
no silhouette idea, the lames and fin merge into one dark block at native size, the plate front shows faceted mottle
rather than designed planes, and there is no trim language. It proves the primitives build clean, welded, gate-passing
geometry; it says nothing about whether they make good-looking OSRS gear.

## 4. Preflight on the judged Quiver v3 (read-only use)

`P blender_preflight.py builds/hd-original-meridian-quiver-v3/ground.bin --mode ground`: 0 FAIL; LOOK on 12 separate
shells (largest 0.505 of faces), 6 small closed shells sunk into the housing (bolts, fletches), paint change inside
flat areas 0.034, textured share 0.603. (A first version of the floating-shell test flagged the fallen strap as
detached; it passes through the housing with no vertex near it. Fixed by adding an edge-through-triangle test.)

## 5. Known limits and what I did not check

- No owner verdict on anything here. The study bands come from 13 hand-picked models.
- Preflight numbers are proxies; the gates decide. The Blender-side and binary-side preflight differ a little on the
  same asset (flat-area paint change 0.154 in Blender before fusing vs 0.349 on the first exported binary); I did not
  trace it fully.
- `osrs_paint` part maps still have to be written by the author (`tag` function); for Quiver v3 I reused the Stage 3
  author's map. Weights were set once from the study and adjusted once after looking (plane term added, up/height
  weights lowered, steel to s0); no search was run against the owner's taste.
- `fuse` at game scale is fragile (see section 3); prefer building one loft or cutting into rings when possible.
- `tapered_limb` and `recessed_socket` (standalone) were unit-tested for closed, consistent, outward topology outside
  Blender, but not rendered or gated; `slumped_ground_drop` was only tried on the proof asset.
- No motion test for Proof 2 (it is a ground item); the worn quiver used the existing audit method only.
- Housekeeping: research-clean/cleancheck.py and research-gap/gapcheck.py write merged-model caches into
  `studies/research-gap/data/merged/` and `studies/research-paint/data/merged/` whenever they read a new def. My first
  run left 8 such files there; I deleted exactly those 8, and `proof_mesh_board.py` now snapshots those folders and
  removes whatever the gates add. The folders' contents are as found; their directory timestamps changed. Nothing in
  `tools/` or any other build was written.

## Appendix: SHA-256 of the exports (reproduced byte for byte by a second fresh Blender run)

```
f64ee05ff440f2a304855d30ca96ced565f983952199fb9732d577b1bee4d40c  out/quiver/worn-facet.bin
8982888f4c21b811495b0b9ee90713be9de25911a6b53ce490565539f9e8b927  out/quiver/ground-facet.bin
080f0988b4f8baf274743e9baf71ff33def671cacedd951380fee57eb417c7ab  out/quiver/worn-facet-tex.bin
b1701f2d05629fae5feb4889f78f793927aced61549de34b45845f36525d82b3  out/quiver/ground-facet-tex.bin
e61815a67c8102705003e635af7fb7d9a483377888dd2920e6d183a66d071184  out/mesh/ground.bin
2663150f48d4961bc156de72eccfa2dcd9e0fc25f6500f40a3ba5eb8f9c15096  out/mesh/grey-ground.bin
da5862d2d7978945da131c22fdcfc20be05282232306842ba316b0d7e7b4b69f  out/mesh/upright.bin
```
