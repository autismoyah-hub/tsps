# Track P1 · Valkyrion N7 · crisp seam-locked AI-3D retopology + Jagex HSL paint (static Stage 3)

Research sub-agent report under Teacher Decision A-035. **Nothing here is accepted.** The owner's judgment of the render is the only acceptance; every claim below is a measurement or my own reading of the native renders.

- Boards (native rev-239 classic client, Fortis Colosseum, no upscaling of game pixels):
  - `{ROOT}/render/research-p1-crisp-ai3d-paint/board-01-p1-valkyrion-ablation-fortis.png`: columns Pitch A | N7 baseline | N9 | P1-B | P1-C | P1-D | Sol Heredit | Yama | Tekton. Rows: 550 px front ¾, 550 px rear ¾, 550 px profile, 600 px greathelm and cuirass close-up, and the 1× Fortis gameplay view.
  - `{ROOT}/render/research-p1-crisp-ai3d-paint/board-02-p1-seam-and-surface-proof.png`: native close-ups, then diagnostic rasteriser panels (labelled *not the game client*): colour + wireframe, normal-only grey, and rear colour + wireframe. The last column is the raw TRELLIS.2 textured master in Blender Workbench, a reference only. A measurement table closes the board.
  - Bonus diagnostic: raw TRELLIS.2 textured renders are in `render/research-p1-crisp-ai3d-paint/raw-trellis/`, and every native tile is in `render/.../tiles/<entry>/`.
- Cost: $0.00. Everything ran locally; nothing was uploaded. Game-cache-derived renders and measurements stay on this machine.
- Scope kept: static Stage 3 only. There is no new rig or animation. N7's own skeleton and stand sequence are reused **read-only** so the pose is the owner's N7 pose. No prior build folder and nothing in `tools/` was modified.

## 1. What I found in the masters (this changes the diagnosis)

1. **Every TRELLIS.2 master is a double-walled hollow skin.** Each surface has an outer wall plus an inward-facing inner wall about 1–2 game units behind it. Body cross-sections are in `work/section.png`. Ray-escape tests found 46,003 of 93,510 body faces, 50,882 of 97,396 glaive faces and ~60 % of the buckler on enclosed inner walls. This is why direct QEM [quoted words withheld] in N7's report and why N7 fell back to voxel fill + 2.1-voxel dilation. That dilation is the wing bloat the owner saw.
2. The raw masters are far better than what reached N7's `.bin`. They carry crisp raised trim ridges, thin swept feathered wings, a clean hexagonal buckler (N7 replaced it with a hand-built ring mesh) and forked blades with gold edges and crystals. Compare `raw-trellis/apose-body-helm.png` with N7's close-up.
3. The embedded baseColor is close to Pitch A: charcoal plate, khaki-bronze trim, an amber visor slit, black blades with gold edges, and a black buckler with gold rim and diamond boss. The rear cape exterior is olive-grey in the texture, so crimson there is semantic paint per the brief.

## 2. Method (`ai3d_crisp_osrs.py` + `crispqem.py` + `valkyrion_config.py`)

| Stage | What it does | Departure from the written method? |
| --- | --- | --- |
| dense | Weld the raw `.glb` → (mode `closed`) N5 repair → **hemisphere ray-escape test** → delete the enclosed inner wall as connected regions (small islands flipped back) → cap openings with small fans. **No voxels, no dilation.** Texture sampled with 7 barycentric taps per raw face. | New step. Not in `docs/knowledge/`; needed because the masters are hollow. |
| dense (buckler only) | Mode `voxel`: the buckler's inner and outer walls meet in big rims, so stripping leaves huge holes (5,052 open edges, QEM stalled at 8–10k). Its closed topology comes from N7's own `solid.py` extraction (pitch 0.004, dil 2.1) + Blender collapse to 60k. Colours come from the stripped **true exterior**. Projecting the skin onto that exterior folded it (81 % slivers), so the skin stays on the voxel surface. | **Departure:** voxel on the buckler only. Measured offset from the true surface after the ×0.263 mount: **median 1.19 u, p95 1.34 u**. No wings or thin blades involved. |
| feat | Blender AO (48 cosine rays per vertex) and multi-scale convexity on the dense mesh. | — |
| segment | Per-face unary from TRELLIS colour (Lab), ridge convexity and N7's spatial priors (cape volume, tabard box, helm and wings, visor box). **Potts mean-field MRF + ICM on the dense mesh** (~49k / 47k / 60k faces). Edge weights drop ×0.3 across ≥30° creases, so seams settle onto real geometric trim ridges. Island cleanup. Rules: black visor slit walls and a gold cape hem with smoothed side bounds. Then a second MRF pass seeded from the rule output. | Graph-cut libraries are not installed (no pip installs), so this is mean-field + ICM rather than alpha-expansion. |
| tone | Inside each material, a smoothed AO/convexity field is quantised into 2–3 tonal sub-regions by its own MRF: plate lit bevel / plate / recess, gold crest / shadow, cape raised fold / cape / crease, wings tip → root, blade. These are **real labels**, so their seams are locked and faired too. | — |
| fair | Every seam polyline on the dense mesh gets tangential smoothing along itself (10 iterations), projected back onto the dense surface. Zig-zag share on the dense seams: body 22 % → 3.9 %, glaive 27 % → 2.7 %, buckler 42 % → 5.9 %. | — |
| reduce | `crispqem.py`, adapted from N5 `qem.py`. Each seam chain is simplified by **Douglas–Peucker on the dense mesh**, with tolerance searched so fixed seam vertices ≈ 45 % of the vertex budget. DP vertices and junctions are **frozen**. Other seam vertices may only slide along their own seam onto an existing neighbour position, never to an "optimal" point and never across a seam. Interior collapses add a normal-deviation penalty (vs. the original dense normal) and N5's sliver penalty. Then a tangential relaxation of interior vertices projected onto the dense surface. | N5 `qem.py` with `beta=0.002`, as N7 used it, is replaced. |
| paint B | Per (material, tone) packed HSL. No directional-sun baking: painted-light correlation is +0.09 / +0.10. | Brief asked for 4–6 tonal steps on plate; I used 3 locked steps plus the darker under-layer and visor black. More steps meant more locked seams and slivers. |
| paint C | Per low face, the TRELLIS baseColor luminance (area-weighted over dense faces of the **same** locked label), smoothed over same-label neighbours. Percentile-remapped into each material's L range with fixed Pitch-A hue/sat, quantised in steps of 3–4 L. 42 colours. | — |
| mount | N7 `assemble.py` transforms (forearm −48° rotation, cape push, glaive y −19°, buckler z 39° ×0.263), N5 `snap`, N7 `mounts.json` offsets. Joint labels come from the nearest N7 final vertex. Packed with N7's skeleton 2977 and stand 29780. | — |

**Palette calibration (measured, and corrected twice by looking):** OSRS sat 1 already renders ~19 % saturation (hue 8 / sat 1 came out olive-khaki in client), and sat 0 still carries ~6 % of its hue (hue 0 / sat 0 read mauve). The final neutrals are **hue 30, sat 0**: a cool steel-grey like N9's hue 32 and Tekton's sat-0 plate, not the banned blue 38. The final palette is in `p1_build.py`:

- plate L 26 / 18 / 12
- gold hue 7, sat 5, L 49 / 38
- crimson hue 0, sat 6, L 31 / 24 / 17
- wings tip 56 → root 27
- amber glow hue 6, sat 7, L 66
- slit black L 3

## 3. Candidates

| | P1-A N7 baseline | N9 | **P1-B** | **P1-C** | **P1-D** |
| --- | --- | --- | --- | --- | --- |
| Triangles (body / glaive / buckler) | 3,954 | 3,994 | 4,132 (3,050 / 732 / 350) | 4,132 (same mesh as B) | 5,800 (4,400 / 880 / 520) |
| Colours | 22 | 29 | 15 | 42 | 15 |
| Open / non-manifold edges | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Shells | 3 | 4 | 3 | 3 | 3 |
| Slivers (edge/height > 6) | 13.8 % | 9.9 % | **26.9 %** | 26.9 % | **24.9 %** |
| Area at L ≤ 12 | 0.3 % | 0.5 % | 17.1 % | 10.4 % | 17.4 % |
| Blue-hue area (h 30–46, s ≥ 1) | **48.2 %** | 0.9 % | 0.0 % | 0.0 % | 0.0 % |
| Painted-light correlation | +0.03 | +0.16 | +0.09 | +0.11 | +0.10 |
| Helm-wing local thickness, median (ray along −normal) | **20.2 u** | 4.1 u | **4.4 u** | 4.4 u | 6.0 u |
| cleancheck | 7/7 | 7/7 | 7/7 | 7/7 | 7/7 |
| splotch (not optimised, per the ban) | 6.5 % | 6.7 % | 8.9 % | 13.2 % | 12.4 % |
| Seam zig-zag share (see caution) | 39.8 % | 21.5 % | 34.6 % | 33.9 % | 27.9 % |

Real bosses, same measures:

| | Sol Heredit | Yama | Tekton |
| --- | --- | --- | --- |
| Triangles | 3,872 | 3,070 | 2,073 |
| Colours | 66 (before the NPC recolour) | 31 | 20 |
| Slivers | 10.2 % | 10.5 % | 7.4 % |
| Seam zig-zag share | 33.4 % | 41.8 % | 20.9 % |
| Open edges | 174 | 44 | 120 |

**Caution: the seam zig-zag index does not discriminate.** It counts opposite-sign turns > 30° at adjacent seam vertices. It gives real Jagex 21–42 % and N7 40 %, so it is **not** a crispness gate; I report it only to be transparent. On the dense mesh it does show the fairing working (22 % → 4 %). The crispness evidence is the renders.

Seam-lock QEM runs (`work/*-low*.json`): body 3,050 and 4,400 reached target with no relax level. Glaive at 600 **stalled at 732**, which is why P1-B/C total 4,132 rather than ~4,000; at 880 it reached target. Buckler 350 and 520 reached target after one relax level. DP tolerance on the body was 4.8 u (P1-B) and 2.4 u (P1-D).

## 4. What I see in the native renders (my reading, not acceptance)

Better than N7 (the owner's [quoted words withheld]):

- **The sawtooth splotch paint is gone.** Gold reads as continuous trim bands following TRELLIS's raised ridges: pauldron lips, helm crest and brow frame, the chest chevron, knee and boot cuffs, belt, glaive edges, buckler rim and diamond frame. There are no gold blotches on plate.
- **Wing bloat is gone.** Helm wings are swept, blade-thin and pale-tipped (median 4.4 u vs N7's 20.2 u), not rabbit-ear lobes.
- **No accidental blue or yellow**: 0.0 % blue-hue area. The plate reads as Pitch A charcoal, the gold as burnished antique gold rather than canary, and the cape as deep crimson with a crisp gold side hem.
- **The real TRELLIS buckler survives**: hexagonal gold rim, black face, faceted diamond boss.
- The plates are planar facets with crisp breaks, not N7's lumpy [quoted words withheld] (board-02 normal row). That panel is low-contrast; judge from the native close-ups.

**Still worse than Sol Heredit / Yama / Tekton or Pitch A (every flaw I can see):**

1. **The cuirass is bare.** Pitch A and N9 have several gold panel lines on the chest, abdomen and belt; P1 keeps one chest chevron plus the collar. TRELLIS's own chest ridges are shallow, so at a 3,050-tri body most did not survive as gold. The torso reads as a large flat charcoal mass at 550 px.
2. **The visor is TRELLIS's pointed amber slit, not Pitch A's T-visor.** The black recess is only thin slit walls. The glow has no crossbar. At 600 px it reads, but it is not the concept's T.
3. **The wings lost their feathers.** They read as two swept horn-blades; the 3–4 feather fingers in the raw master collapsed at this budget. P1-D keeps slightly more of them.
4. **Thin dashed dark streaks inside the pauldron gold** (visible at 600 px). They are recess-tone plate slivers in the gaps between overlapping pauldron lips: real crevices, but rendered as broken dashes.
5. **The waist and tassets read lumpy and noisy**, with many small facets, and the front three-point tabard is weak (Pitch A's red tabard is a clear shape).
6. **Slivers are about double** N7/N9 and the real bosses (25–27 % vs 7–14 %). This is the cost of keeping thin gold strips and seams exactly on the dense curves.
7. **The tonal steps barely read in-client.** P1-B and P1-C look almost identical at 550 px; the client's Gouraud lighting dominates small L steps. P1-C has 42 colours, inside the 25–65 real range, but the extra colours don't add visible richness. P1-B's 15 colours is below the real 20–66 range.
8. **The cape is flatter than N9's.** Clean crimson and hem, but less fold relief; fold-crease tones are subtle.
9. **The buckler rim is slightly irregular** on its left edge, and its back is busier. The buckler is the voxel exception: about 1.2 u bloat and softer rim bevels.
10. **At 1×, all P1 variants read darker and plainer than Sol Heredit or Yama.** They have no hot accent beyond the small visor and glaive crystals, while Tekton and Yama use bright lava/glow accents.

**P1-D (5,800) vs P1-B (4,132):** at 600 px the pauldron double-rims, wing tips and visor frame are slightly more defined. At 550 px and 1× I can barely tell them apart. A higher budget alone is **not** what closes the gap to Jagex; points 1, 2 and 5 are design/segmentation issues, not budget. **P1-C vs P1-B:** no visible win from TRELLIS texture shading. If one paint goes forward, I would carry B's locked tones with C's colour count.

**Bottom line (honest):** P1 fixes the three defects the owner named: sawtooth paint, wing bloat and the blue/yellow palette. It keeps N7's TRELLIS proportions, greathelm, pauldrons, cape, forked glaive and the real hexagonal buckler. It **does not yet reach Jagex crispness** at the level of Sol Heredit or Yama, mainly because of the bare cuirass, the non-T visor, the featherless wings and the lumpy waist. I would not predict Strong. My guess is that it lands nearer "Usable/close", and that guess is ungraded and should be treated as such.

## 5. Checked / not checked

Checked:

- Topology of every part: 0 open and 0 non-manifold edges after the buckler fix (an earlier build had 8 from Blender's decimate; now repaired).
- Byte-exact encode/decode round trip of every `.bin`.
- cleancheck 7/7 for all three P1 builds.
- Native renders at 550 px (span 549–550 px measured), 600 px close-ups and 1×, all viewed by me.
- Real-boss colour, lightness, sliver and seam statistics from the local cache.
- Wing thickness by ray cast.
- A reproduction run (`ai3d_crisp_osrs.py --work work-repro`); its result is in section 7.

Not checked:

- Any animation or pose other than N7's stand frame 0. The forearm rotation is per-vertex as in N7, so elbows stretch exactly as N7's do. No walk/death checks or `inscene_compare`: out of scope.
- A running TSPS server.
- The Q1 calibrated judge (does not exist yet). No owner verdict.
- Intersections between body and props: mounts are N7's, not re-fitted to the new surface. Not measured.
- Whether the caps hidden under the left pauldron (~1,545 fan faces in the body) are ever visible from any game camera. They were not visible in my 5 views.

## 6. Running it (Charybdon transfer next)

```
cd {ROOT}/studies/research-p1-crisp-ai3d-paint
{PYTHON} -B ai3d_crisp_osrs.py --config valkyrion_config            # dense, feat, segment, tone, reduce (~20 min)
{PYTHON} -B p1_build.py      # paint + N7 mount + pack: P1-B, P1-C, P1-D
{PYTHON} -B p1_render.py     # native tiles
{PYTHON} -B p1_metrics.py; {PYTHON} -B p1_boards.py
```

For **Charybdon N7**, write `charybdon_config.py` with the same interface:

- `RAW='research-ai3d-hybrid-ab/raw-n7/charybdon-clearlimb-trellis2.glb'`, using `{part}` if it is split into parts.
- `PARTS` with mode `closed` (try `closed` first; use `voxel` only for hollow rim parts), AO and convexity radii, and budgets.
- `MAT`, `unary()`, `post()`, `tone_field()`, `tone_splits()`.

Then run `ai3d_crisp_osrs.py --config charybdon_config --work work-charybdon`. Steps 1–5 are boss-agnostic. Painting and mounting (`p1_build.py`) are Valkyrion-specific; Charybdon needs its own palette and its N7 mount transforms.

## 7. Files and versions

- Code: `ai3d_crisp_osrs.py` (library + CLI), `crispqem.py`, `valkyrion_config.py`, `stage_*.py`, `p1_build.py`, `p1_render.py`, `p1_metrics.py`, `p1_boards.py`, `calib_real.py`.
- Diagnostics: `inspect_*.py`, `chk_*.py`, `viz_*.py`, `render_raw_blender.py`, `test_qem.py`.
- Models: `P1-B/`, `P1-C/`, `P1-D/` (`valkyrion.bin`, `mesh.npz`, `submission.json`).
- Intermediate data: `work/` (dense, segmentation, tones, low meshes, QEM logs).
- Measurements: `metrics.json`, `calib-real.json`.
- Versions: Blender 5.2.2 LTS (headless); Python 3.13.17; numpy 2.5.5; scipy 1.18.1; trimesh 5.2.2; Pillow 13.0.0; OpenCV 5.1.0. Renderer: the existing rev-239 `arena_view` via `inscene_boss` / `inscene_compare`, untouched.
- Reproduction: see `work-repro.log` and the note appended below.

**Reproduction note (verified):** `ai3d_crisp_osrs.py --work work-repro` reran all five stages from the raw `.glb` masters through the config-driven CLI in about 11 minutes (QEM about 6.5 minutes). All six low meshes came out with identical faces and labels and 0.0 maximum vertex difference against `work/`, the meshes that `P1-B/C/D` were built from.
