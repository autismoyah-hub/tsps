# REPORT · Wave 1 Track W1-C: concept adherence (D0.4), priority / inlay craft (D0.5), Blender workflow shootout (D0.6)

Folders: `{ROOT}/studies/research-w1c-concept-sculpt/` and `{ROOT}/render/research-w1c-concept-sculpt/`.
Nothing written elsewhere (checked: see "What I checked"). No paid API, no image generation, nothing sent off the
machine. **Every rule, gate, workflow and tool here is UNTESTED; nothing built here is accepted.**

Versions: Blender 5.2.2 LTS (headless, factory startup); venv Python 3.13 (NumPy 2.5.5, Pillow 13.0.0, OpenCV 5.1.0,
SciPy 1.18.1); revision-239 cache; renderers used read-only: `research-jagex-craft/craft_pose.exe` (worn),
`client-build/.../arena_view.exe` (NPCs in the Fortis Colosseum), `research-effects2` `asset_arena.exe` (objects),
`tools-render-quality/quality_npc.exe` (isolated NPCs).

## Bottom line

1. **D0.4: concept adherence is necessary, not sufficient, and our drifters drifted in PALETTE and ACCENTS, not in
   silhouette.** `concept_check.py` locks the camera exactly where a concept was painted over a client picture (331
   SIFT inliers, 0.76 px on the arena plate) and measures 15 versions of 8 assets. Across 13 graded versions no
   single measure separates Strong from the rest (closest: contour Hausdorff rho -0.53, p 0.06; newcomer colours -0.37; accent placement +0.34).
   Strong assets drift in shape (Kragox 0.60, Caldera 0.50) and size (Obelisk built at 0.38x its concept).
   But a palette-or-accent flag fires on 1 of 4 Strong versions and 8 of 9 weaker ones (in-sample): Vaelgor v2 18%
   and Kaelith v4 15% newcomer colours (indigo / violet / magenta not in their near-black + ember concepts), the
   Obelisk v2 gold left the concept's places (accent IoU 0.14 vs v1 0.56), the Warhelm's warm grey + gold became cool
   blue-grey. Astral Quiver v4 adheres well and is only Usable: the concept itself must be strong. The proposed gate
   is a **palette lock + accent placement check at Stage 3**, everything else reported. UNTESTED.

2. **D0.5: Jagex inlays are a split of the one skin, not a priority or decal trick.** Over 83 real models (911 accent
   clusters), 91% of emblems / eyes / gems / trim are welded into the skin (77% on a small fold, 14% flat), 96% carry
   the same priority as their border. Priority orders whole parts (helm interior 5 < shell 6 < frame 7; body torso 3 <
   plates 10; cape inside 0-1 < outside 5-6; weapons and shields one global 10). Rebuilt through our encoder, the
   Torva chest gem and Dizana's sun match the real items at **0 px** in every view and walk frame; a 1 u decal is
   almost as wrong as no emblem (Torva 794 vs 833 px walk), priority +1 changes nothing, a 2 u proud boss is 3-5x
   worse. The dark collar ring is real on helms (1.4x baseline) and back pieces (2.6x), not on bodies or shields.
3. **D0.6: of three headless-Blender workflows, the box-model cage (B) is the most controllable and reads best; none
   is Jagex-grade.** A (parametric loft, our default) produced the striped-tube / banded-barrel look. C (metaball
   sculpt -> projected retopo -> same detailing) gives the best head mass but tore the cuirass silently. Against
   Vorkath (190 plates, 27 colours) and Torva / Oathplate (108-112 plates, 14-18 colours), B has a third to a half
   of the plates and colours, and the bevel op made 32% slivers. The gap is design density, not paradigm.

## Deliverables

| file | what |
|---|---|
| `concept_check.py` | the reusable tool: (concept, client render [, plate]) -> diagnostic PNG + JSON + drift report (MD) on 4 axes + size |
| `CONCEPT-ADHERENCE-PROTOCOL.md` | making OSRS-grounded rework concepts; enforcing adherence at Stages 2 / 3; provisional gates |
| `PRIORITY-INLAY-CRAFT.md` | D0.5 findings, rebuild proofs, rules |
| `BLENDER-SCULPT-WORKFLOW-V3.md` | D0.6 shootout, measures, the V3 workflow |
| `w1c_render.py` | client render harness (worn / arena NPC / arena object) with plates; private caches kept in `work/caches` |
| `scripts/audit_render.py`, `scripts/audit_check.py`, `board01.py` | Part 1 pipeline |
| `pr_forensics.py`, `pr_common.py`, `pr_rebuild.py`, `scripts/pr_groups.py`, `scripts/pr_falsecolour.py`, `board02.py` | Part 2 pipeline |
| `wf_build.py`, `wf_render.py`, `wf_metrics.py`, `board03.py` | Part 3 pipeline |
| `scripts/name_index.py` | real item / NPC name -> id index from the private archive |
| `data/*.json` | PRIVATE cache-derived measurements (stay on this machine) |
| `render/.../board-01-concept-drift-autopsy.png` | winners vs drifters: concept / render / overlay / palettes / numbers, metric vs verdict |
| `render/.../board-02-priority-inlay-craft.png` | 83-model census, priority / construction false colour, two rebuild proofs |
| `render/.../board-03-workflow-shootout-head-cuirass.png` | A / B / C on head and cuirass at 3x and 1x beside Vorkath / Kragox and Torva / Oathplate |

## Reproduce

```bash
P="{PYTHON} -I"
BL='"{BLENDER}" -b --factory-startup --python-exit-code 1 --python'
$P scripts/name_index.py                                    # once (2 min)
$P scripts/audit_render.py ; $P scripts/audit_check.py <keys> ; $P board01.py         # Part 1 (camera searches ~5 min each)
$P pr_forensics.py ; $P pr_rebuild.py ; $P board02.py                                # Part 2
for w in A B C; do for b in head cuirass; do $BL wf_build.py -- $w $b work/wf; done; done
$P wf_render.py ; $P board03.py                                                       # Part 3 (board03 runs wf_metrics)
$P concept_check.py CONCEPT RENDER --plate PLATE --concept-plate CPLATE --register plate --out OUT   # the tool alone
```

## Part 1 · D0.4 concept adherence (detail in CONCEPT-ADHERENCE-PROTOCOL.md, board 01)

- Audited: Kragox, Caldera v1 + V2-Roll, Rift Obelisk v1 + v2, Solar Brazier, Vaelgor v1 + v2, Kaelith v1-v4,
  Eclipse Warhelm v1 + v2, Astral Quiver v4 (15 versions). Meridian Quiver v3 cannot be checked: its concept is a
  non-OSRS armoured figure with no client yardstick, which is itself the finding the owner gave ("the reference
  doesn't read OSRS").
- Cameras: LOCKED (concept painted over a client picture) for Caldera, Warhelm, Quiver v4 (bare figure at the hero
  camera, 1x nearest-upscaled) and Vaelgor, Obelisk (Fortis close-3/4 plate); FITTED by a yaw x pitch sweep for Kragox,
  Kaelith, Brazier (flat backdrops; size not measured; Kaelith v3 / v4 fitted from a partly turned yaw).
- Per version (value-light EMD dE / newcomer share / accent IoU / tolerant shape IoU / size where locked):

| version | verdict | EMD | newcomers | accent | shape | size |
|---|---|---|---|---|---|---|
| Kragox | Strong | 8.2 | 0% | 0.16 | 0.60 | - |
| Caldera V2-Roll | Strong | 14.8 | 0% | 0.46 | 0.50 | x1.17 |
| Rift Obelisk v1 | Strong | 11.0 | 0% | 0.56 | 0.77 | x0.38 |
| Solar Brazier | Strong | 11.7 | 0% (18% dropped) | 0.45 | 0.86 | - |
| Kaelith v2 | Close | 7.5 | 0% | 0.31 | 0.68 | - |
| Vaelgor v2 | Usable | 23.8 | 18% | 0.08 | 0.59 | x0.47 |
| Kaelith v1 / v3 | Usable | 7.9 / 8.8 | 0% / 0% | 0.27 / 0.16 | 0.59 / 0.51 | - |
| Warhelm v2 | Usable | 22.8 | 0% | 0.43 | 0.70 | x1.18 |
| Quiver v4 | Usable | 12.4 | 0% | 0.50 | 0.78 | x1.02 |
| Obelisk v2 | lost to v1 | 18.8 | 0% | 0.14 | 0.72 | x0.50 |
| Warhelm v1 | Rework | 15.1 | 0% | 0.55 | 0.70 | x1.19 |
| Vaelgor v1 | Clearly below | 6.7 | 0% | 0.00 | 0.50 | x0.56 |
| Kaelith v4 | Clearly below | 16.7 | 15% | 0.17 | 0.54 | - |

  (Caldera v1, [quoted words withheld], ungraded as a model: 12.7 / 0% / 0.47 / 0.51 / x1.18.)
- Correlations (Spearman, n 13): contour Hausdorff -0.53 (p 0.06), newcomers -0.37, shape +0.37, accent +0.34, size
  -0.30 (n 7), value-light EMD -0.15, edge density +0.08. None p < 0.05. The detail axis (edge density) is report-only: concept paint carries lighting the client
  cannot draw.
- Caveats: n = 13, one owner; the gates are in-sample; Vaelgor and the Warhelm reverse the within-asset palette
  pattern (their geometry changed more than their palette between versions). Solar Brazier (Strong) drops 18% of
  its concept colours (the light-grey stone and bright flame are darker in the build): "dropped" stays report-only.

## Part 2 · D0.5 priority / inlay craft (detail in PRIORITY-INLAY-CRAFT.md)

- Sample: 13 shields / off-hands, 14 helms, 9 bodies, 7 back pieces, 12 weapons, 28 bosses (83).
- Accent constructions: flush inlay 14%, bevel inlay 77%, decal shell 3%, proud shell 6% (shells mostly boss teeth /
  eyes and helm crests). Relief of welded accents 0.2-0.7 u median on gear.
- Priority vs border: equal in 96% of clusters. 47 of 83 models use per-face priority, for parts, as tabled.
- Per-face depth offsets: 35 of 83 models, gear 0-13 faces (values 2 / 4); bulk only on effect bosses (Akkha 256).
- Decal pairs: 1,505 on 24 models; 86% equal priority, 24% with a depth offset, 5% higher priority.
- Rebuild proofs (craft_pose, 3 close views + 1x + walk 0-5): inlay 0 / 0 px on both; decal 1 u 316 / 794 (Torva),
  570 / 1,485 (Dizana); decal + priority 318 / 803 and 570 / 1,485; coplanar duplicate + priority 292 / 670 and 275 /
  741; proud 2 u 1,772 / 4,176 and 2,088 / 5,229; no-collar 143 / 364 and 549 / 1,501.
- Brief premises that did not hold: [quoted words withheld] (it does not; equal
  priority + split geometry), [quoted words withheld] as a general rule (only helms / back /
  bosses), "0.5 u decal" (not representable: integer coordinates).

## Part 3 · D0.6 workflow shootout (detail in BLENDER-SCULPT-WORKFLOW-V3.md)

- A / B / C built by `wf_build.py` (one design each, same palette roles and paint rule, same export / labels).
- Measures: heads A 490 tris 32 plates 7% slivers; B 648 / 47 / 32%; C 660 / 64 / 31%; Vorkath head (approx box) 599 /
  190 / 3%. Cuirasses A 264 / 10 / 0%; B 514 / 40 / 11%; C 570 / 42 / 17%; Torva 636 / 108 / 12%; Oathplate 736 / 112 /
  12%.
- Each workflow got two fix rounds after I looked at it (eyes, brow step, jaw, sculpt scale, outer-surface projection);
  the final C cuirass still tears at the waist. B and C exceed the brief's tri caps (noted, not trimmed).
- Verdict (mine): B for the next proof, with the V3 fixes (5-6 u steps, chamfers only on long ridges >= 2.5 u,
  per-region density pass against the real reference). Use sculpting only to find the mass.

## What I checked

- Every board inspected by eye at full resolution in crops; numbers on the boards come from the JSON, not typed.
- The concept camera lock: our arena plate vs the stage-1 plate differs in 0.2% of pixels (the player); concept ->
  plate registration 331 SIFT inliers, 0.76 px median residual (Vaelgor), 328 / 0.87 px (Obelisk), 35 / 0.63 px
  (Caldera), 23 / 0.79 px (Warhelm), 8 / 1.5 px (Quiver v4: weakest).
- Re-encoding real items through our encoder: 0 px difference (Torva platebody `@body+arms`, Dizana's `@cape`).
- Several tool bugs found and fixed by looking, before any number was used: wrong concept plate for worn concepts (the
  concept was painted over the 1x nearest-upscaled figure, not the hi-res one), scale-free fit falling into local
  optima on thin shapes (tolerant objective + multiple starts), hole-filling closing the Obelisk's arch, a size ratio
  inverted, the decal offset of 0.5 u collapsing, nearest-point shrinkwrap tearing the retopo, and (late) the flat-backdrop
  concept mask keeping only the bright fragments of Kaelith's dark armour on its dark olive backdrop: fixed with a
  GrabCut refinement; the four Kaelith versions re-searched, Kragox and Brazier re-checked on their earlier fitted
  cameras (their old masks were already clean); all 15 re-checked before the gates were calibrated.
- Nothing written outside the two folders (find over tools/, builds/, render/, client-build/ for files newer than this
  study's first file, excluding this study: the only hits were other sessions' work, the parallel Wave tracks `research-w1a-surface-palette` and `research-w2a-vfx-scenery-organic` and three `render/w1-proof-*/hero-concept.jpg`; none written by this track). Private packed caches went to `work/caches` here (`inscene_boss.CACHES` redirected), never to `research-jagex-craft/caches`.

## What I did not check / unknown

- No owner verdict on anything here; my readings are mine. The adherence gates are calibrated on 13 graded versions:
  weak statistics (see Part 1).
- Flat-backdrop concepts (Kragox, Kaelith, Brazier) have no camera lock: their silhouette numbers depend on a fitted
  camera and pose; size is not measured for them.
- Concept paint contains lighting the client cannot draw; value (L) drift partly reflects that, not authoring.
- Part 2: male worn models only; only flush features were rebuilt; NPC (depth-buffered) behaviour of decals untested.
- Part 3: bind-pose heads; sleeveless cuirasses (not like-for-like with Torva / Oathplate); one design per benchmark;
  scripted sculpting is not an artist's sculpt.

## Departures from the written method (AGENTS.md rule 3)

- I read `docs/knowledge/OSRS-ASSETS-METHOD.md` only after building the shootout pieces (the same slip R1 reported).
  It is research, not an asset build, so the method's stage gates and owner reviews were skipped on purpose; but one
  rule bears directly on the result: rule 0.2, "do not split a vertex or add a bevel to get a hard edge; a crisp edge
  is a tight ring a few units from its neighbour ... plus a step of tone". Workflows B and C used Blender's bevel op
  (welded, smooth, so no split vertices) and it is exactly what produced their 31-32% slivers. Workflow V3 replaces
  it with authored ridge loops >= 2.5 u wide, which is the method's [quoted words withheld] rule.
- The method's concept rules (section 3 steps 2-5: one grounded hero image as sole authority, real same-function
  sheets attached, never measure from AI side views) agree with the adherence protocol; the protocol adds the client
  plate under the concept so its camera can be locked.
- No new reference / concept images were generated (none requested; no image service used).
- The brief's tri caps were applied as targets and exceeded by B and C (method: no arbitrary low budgets).
