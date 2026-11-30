# REPORT: Research track R2, true Jagex surface shading, Gouraud normals and "texturing"

2026-11-28. Folder `{ROOT}/studies/research-r2-jagex-shading/`, boards in
`{ROOT}/render/research-r2-jagex-shading/`. Everything rests on cache revision 239, the local client
renderer (`examples/asset_npc.exe draw`, `creature_light.exe`), Blender 5.2.2 (BVH cavity only) and the venv:
Python 3.13.17, NumPy 2.5.5, Pillow 13.0.0. Nothing left this machine. No image generation, no paid API, no GPU.
Nothing outside the two R2 folders was written; existing tools were imported read-only.

**Every rule and tool here is UNTESTED.** Nothing here is acceptance: the boards are for the owner to judge.

## Why this track existed

In sitting 2026-11-30-i the owner named "texturing" as a problem on five assets. That included builds painted with
osrs_paint v1, which sits inside every PAINT-STUDY histogram band. Meanwhile almost no top Jagex model uses a bitmap
texture. The question was what "texturing" is on a Jagex model, and why ours fail at it.

## Answer in five lines

1. **Jagex never flat-shades, and never splits a normal.** All 10 real models measured (2017–2025: gear, bosses,
   scenery, a cape) have 0 flat faces and 0 split normals. The Gouraud light draws most of the visible value: the
   paint share of shown-L variance has a median of 0.26. Four of our six builds are 6–100% flat-shaded. Vaelgor is 100%
   flat, and reads as crumpled foil. *(board-03)*
2. **Jagex's "texture" is a designed per-plate value map** (black slits, white frames, dark bands, lighter rims)
   placed on visible surfaces. It is **not predictable from geometry**: cues predict real paint at median r ≤ 0.36
   with flipping signs, and leave-one-model-out fits reach median r 0.14. *(SHADING-ANATOMY §3.2)*
3. **Our darks hide in cavities**: void openness 0.09–0.45, hidden faces 23–31 L darker than exposed ones on four of
   six builds. Jagex's near-black sits on exposed faces: 7–28% of the exposed area on five of nine models, ours 5% or
   less. Our main materials are 66–85% pure s0 grey, where Jagex uses tinted neutrals. *(§3.3–3.4)*
4. **The falsifiable test came out against formulas.** On three stripped real meshes, **osrs_paint_v2's automatic
   mode was WORSE than v1 on all three**: pattern r −0.12..+0.46 against +0.30..+0.71. Neither beat flat colours in
   the render on Dizana's quiver or Vorkath. A 4-level per-plate **role map** painted flat recovered r +0.61..+0.75 and
   the lowest render error. *(board-02)*
5. **Our Warhelm and Quiver v4 barely change under any repaint** (|dL*| 2–6 L*). Their "texturing" verdicts are
   mostly **design** (no role map, no graphic darks, grey s0) and **geometry**, and on the quiver **normals** (76%
   flat), not the shading formula.

## Deliverables

| file | what |
|---|---|
| `SHADING-ANATOMY.md` | the measurements: client light math, normals, paint structure, cue tests, dark placement, colour, HSL trajectories, texture census |
| `SHADING-GUIDE-V2.md` | rules V1–V8 (UNTESTED), each with its evidence and what would falsify it; how to use v2 |
| `osrs_paint_v2.py` | structural painter: one tone per plate, author role map (void/dark/body/light/glow), all-smooth normals, hue/sat shadow step. Pure-array, binary (`repaint_file`: colour + render-type bytes only) and Blender (`paint_objects`) layers |
| `r2lib.py` | subjects, byte-exact colour/render-type patching, **client-exact light port** (matches `creature_light.exe` on every corner of Vorkath, Sol, Warhelm and Quiver v4), `asset_npc` render wrapper |
| `r2_measure.py`, `r2_plates.py`, `r2_features.py`, `r2_image.py`, `r2_census.py` | Part A measurements → `data/*.json` |
| `r2_blender_cavity.py` | BVH openness (craftgeo.cavity, read-only) → `work/cav/*.open.npy` |
| `r2_dev.py`, `r2_proof.py` | Part B: dev-set tuning, then the held-out stripped-mesh proof → `data/dev.json`, `data/proof.json` |
| `r2_render.py`, `r2_boards.py` | client renders in colour variants; the three boards |
| `render/.../board-01-jagex-vs-ours-shading.png` | 10 real + 6 ours: lit / unlit albedo / paint deviation / grey normals-only / game 1× |
| `render/.../board-02-stripped-mesh-repaint-proof.png` | real vs stripped vs v1 vs v2 auto vs v2 + role map; Warhelm and Quiver v4 repainted |
| `render/.../board-03-normal-and-seam-craft.png` | lit / grey / render-type map / all-smooth grey / shipped paint all-smooth |

```bash
P="{PYTHON} -I -B -W ignore"; BL='"{BLENDER}" -b --factory-startup --python-exit-code 1 --python'
$P r2_measure.py ; $P r2_features.py prep ; $BL r2_blender_cavity.py ; $P r2_features.py fit
$P r2_plates.py ; $P r2_image.py ; $P r2_census.py          # census ~10 min (18,606 models)
$P r2_dev.py ; $P r2_proof.py ; $P r2_boards.py 1 2 3
```

## Part B method (the proof)

- **Test meshes:** Torva full helm, Dizana's quiver, Vorkath.
- **What was kept:** each face's material tag only, as an author's label: hue ±1 and saturation ±1, with greys split
  by their stored hue, so lightness never enters. Per material, one base colour: modal hue and saturation, median L.
- **Painters:** v1 (`osrs_paint.py` recipes) and v2 auto, with the same BVH openness.
- **Controls:** the stripped flat colours, and a role map. The role map gives each plate (one material, folds < 30°) a
  role (void, dark, body or light) from its modal shipped lightness relative to its material. That carries design
  information from the original at plate granularity. It is reported separately from v2 auto, painted both flat
  ("rolesflat") and with v2.
- **Tuning discipline:** v2's field weights were chosen on a **dev set of six other real models** (Oathplate,
  Justiciar, Twisted bow, Sol, Araxxor, Wardens pillar), by a criterion fixed beforehand, and locked before the test
  meshes were scored.
  - First tuning used loose tags: dev median r 0.28, against v1's 0.13.
  - I then switched to strict tags, because the loose merge had folded Dizana's red star into the leather and Vorkath's
    bone into its membranes. Under strict tags the dev landscape was flat: locked config 0.23, best grid point 0.26.
    I did not re-tune.

| test mesh | stripped | v1 | **v2 auto** | role map flat | v2 + role map |
|---|---|---|---|---|---|
| Torva: pattern r / render dL* | 0 / 8.6 | +0.71 / 7.3 | **+0.46 / 11.4** | +0.75 / 7.1 | +0.72 / 9.3 |
| Dizana | 0 / 2.4 | +0.31 / 3.0 | **−0.12 / 4.3** | +0.61 / 1.9 | +0.51 / 2.6 |
| Vorkath | 0 / 2.9 | +0.30 / 3.9 | **+0.28 / 4.1** | +0.73 / 2.5 | +0.64 / 3.3 |

Pattern r is the correlation of the repaint's lightness with the real lightness, z-scored inside each material.
Render dL* is the mean |ΔL*| from the real lit client render over the drawn pixels, at the board camera.

Ours, repainted on frozen geometry. dL* is the distance from our own judged original, not from any real model:

- **Warhelm:** v1 2.6, v2 auto 5.6, v2 + own role map 4.5. It has no flat faces, so the all-smooth variant is
  identical to the original.
- **Quiver v4:** v1 2.3, v2 auto 3.5, v2 roles 2.1. Shipped paint made all-smooth: 4.3. v2 roles all-smooth: 4.7.
  **Normals move the quiver's picture about twice as much as any repaint.**

## Brutally honest assessment of osrs_paint_v2

- **v2 automatic mode is not closer to Jagex paint than v1.** It lost on all three held-out meshes, and its dev-set
  advantage did not transfer. On Torva it is plainly worse: too dark, the steel loses v1's light shell. I would not
  ship v2 auto as an improvement over v1.
- **No formula reproduces Torva.** Its look is a white bevel frame against a black slit on a mid-grey shell; neither v1
  nor v2 finds it. Given the role map, v2 places the slit but still does not get the frame bright enough. The flat
  role map is at least as good.
- **On Dizana and Vorkath the right answer was [quoted words withheld].** Flat material colours under smooth Gouraud light
  are closer to the real render than either painter. Their richness comes from the colour design (blue field, red
  star, cream bone spikes) and the geometry's light, not from shading paint.
- **What v2 does contribute** is the infrastructure for the thing that does work: per-plate tones, an author role map,
  all-smooth normals, and byte-exact repainting. Its value depends on the role map being authored well. R2 has not
  shown that we can author one: every role map here was read from a shipped original.
- **Paint versus geometry on our builds:** on the Warhelm and Quiver v4, the shading formula is a few L* of the
  picture. The verdicts' "texturing" is the missing value design: no graphic darks on visible plates, no light frames,
  grey s0 mass. Then the geometry (the grey render shows soft, under-articulated forms) and, on the quiver, flat
  shading. I cannot apportion that between geometry and design numerically. The boards show it.

## What was checked, and what was not

**Checked:**
- Patching changes only the colour (and render-type) bytes; geometry round-trips on every file.
- The Python light port is exact against the client executable on four models.
- Every board image was looked at at full resolution; the crops were inspected.
- v2's binary and Blender APIs passed a smoke test: geometry identical, flat faces removed; a Blender 5.2 sphere was
  painted and smoothed.

**Not checked:**
- Any owner judgment.
- Worn-on-figure rendering: items were drawn alone with the worn light; on a figure, `combine` also welds the item to
  the body.
- The object light direction for scenery: drawn with the NPC direction.
- Animation (light is computed once at rest, so it is unaffected).
- Female or chathead models.
- Whether "texturing" in the owner's words means exactly what R2 measured. It may also cover pattern and motif design
  (Dizana's sun, the pillar bands), which R2 folds into the role map but did not study as design.
- v2's `trim` strip rule and seam step have no measured support beyond anecdotes.

## Recommendation to the Teacher

1. Make **all-smooth normals** a standing rule for the next builds (V1). It is cheap, and every real model agrees.
2. Give each brief a **role map**, written per plate from the concept: what is black, what is the light frame, what
   is dark banding.
3. Test it the way R2 did: same mesh, v1 against an author role map against role map + all-smooth, judged by the
   owner. That is the experiment that would confirm or falsify V3 and V4.
4. Retire [quoted words withheld] as a lever: R2 found no formula that gets there.
