# REPORT · Heavy Research Track R1: 3D authoring paradigm & topology craft

Folders: `{ROOT}/studies/research-r1-authoring-paradigm/` and
`{ROOT}/render/research-r1-authoring-paradigm/`. Nothing was written anywhere else (checked: no file in
`tools/`, `research-fit`, `research-armour-craft`, `research-jagex-craft`, `tools-blender-craft`, `research-gap`,
`research-paint` or the Warhelm build is newer than this study's first file). No paid API, no image generation,
nothing sent off the machine. **Every rule, workflow and tool here is UNTESTED; nothing built here is accepted.**

Versions: Blender 5.2.2 LTS (d13f752e3b9c, bundled numpy), venv Python 3.13.17 with NumPy 2.5.5, Pillow 13.0.0,
OpenCV 5.1.0 (not used). GPU: Intel UHD 630.

## Bottom line

1. **The brief's main premise is falsified for helms.** Torva 49446 is ONE shell (214 tris); Justiciar and Oathplate
   are one skin plus an 8- or 22-triangle inner part. Real plates are folds of one skin, stepping 5-6 u; the Warhelm's
   steps are 2.1 u (under a pixel at 1x). Real helms are open where unseen; ours are closed.
2. **Our creature misses are construction mismatches**: Vaelgor is 100% flat-shaded (every real model measured: 0%)
   with a uniform 8x triangle-size range (real/Kragox 13-23x) and no head budget (1.35x vs Vorkath 3.6x, Kragox
   2.0x); Kaelith v3 spends 40% of its triangles where no camera can see (Sol 8%). Our hits copied their real
   counterpart's construction (Caldera ~ Twisted bow, Obelisk ~ Wardens pillar, Kragox ~ Vorkath).
3. **The Warhelm's construction numbers match the real helms**; its Rework is in silhouette idea, proportion, where the
   detail sits (2-3 u face pits that vanish at 1x) and paint. Summary numbers cannot see that, and I found no new
   number that can.
4. **Shootout: neither B (modifier stack -> reduce) nor C (stepped sub-plate kit) closes the gap to Torva/Justiciar,
   at 3x or 1x.** C beats B and has the clearest 3x front of A/B/C, but both are 5 u off the head (fit FAIL), read as
   oversized buckets at 1x, and C's face plate stands off the skull in side view. I would not show B or C as
   candidates. B is the worse paradigm: indirect control, irregular triangles after decimation, two silent failure
   modes. The honest next step is AUTHORING-METHOD-V2 (envelope + fit first, one skin, explicit vertices), not more
   shells or more modifiers.

## Deliverables

| file | what |
|---|---|
| `PARADIGM-STUDY.md` | the findings, measurements, shootout, capability audit |
| `AUTHORING-METHOD-V2.md` | step-by-step geometry workflow for agents (UNTESTED) |
| `osrs_sculpt.py` | Blender module: diagnose (topology, wire/matcap/budget renders), author (Kit, ring_loft, plate_with_holes, band, horn, collar, solidify, cut_hidden), reduce (modifier_bake, osrs_reduce, weld_snap) |
| `render/.../board-01-wireframe-autopsy.png` | 15 models: wire + creases, budget maps, matcap; findings |
| `render/.../board-02-paradigm-shootout.png` | A / B / C / Torva / Justiciar: clay x3 views at one scale, client hero 3x, front 3x, native 1x + x3 |
| `extract.py`, `autopsy.py`, `board01.py` | Part A pipeline |
| `paradigm_b.py`, `paradigm_c.py`, `shootout_common.py`, `shootout_render.py`, `client_render.py`, `board02.py` | Part B pipeline |
| `capability_audit.py`, `data/capabilities.json` | headless capability audit (29/30 OK) |
| `data/tables.md` | all numbers, generated from the JSON |
| `work/b1`, `work/b2`, `work/c1..c3` | blends, exports (`*-worn.bin`, `*-worn-labelled.bin`), tags, fit / armourcheck logs |
| `data/*.json` | PRIVATE cache-derived meshes and measurements: stay on this machine |

## Reproduce

```bash
P="{PYTHON} -I -B"
BL='"{BLENDER}" -b --factory-startup --python-exit-code 1 --python'
$P extract.py ; $BL autopsy.py ; $P board01.py                       # Part A (~15 s Blender)
$BL paradigm_c.py -- c3 ; $BL paradigm_b.py -- b1                    # c1, c2, b2 reproduce the same way
$BL shootout_render.py -- A=<warhelm stage3-male-worn.bin> torva=data:torva justiciar=data:justiciar b1=work/b1/b1-worn-labelled.bin c3=work/c3/c3-worn-labelled.bin
$P client_render.py A=<same> b1=work/b1/b1-worn-labelled.bin c3=work/c3/c3-worn-labelled.bin torva=item:26382 justiciar=item:22326
$BL work/b1/b1-dense.blend ... work/dense_render.py ; $P board02.py
$BL capability_audit.py
```

## What I checked

- Both boards inspected by eye at reduced size and in crops; every claim on them was checked against the JSON.
- Normals: found and fixed a sign error in my own measurement (inward normals in the y-up frame) before any number
  was used; verified the C3 export's faces face outward per tag.
- B and C exports: fit.py and armourcheck run (results in the study); per-tag colours/priorities checked on c1-c3.
- Shell composition of the real helms checked shell by shell (sizes and positions), not only counted.

## What I did not check / what is unknown

- No owner verdict on anything; my reading of the boards is mine.
- No female or ground forms of B/C; no motion test; no gapcheck/cleancheck/preflight on B/C.
- Head budget for humanoids (Sol, Kaelith) uses a box that includes helmet and shoulders: weak, flagged on the board.
- The b1 Mirror-modifier asymmetry was not diagnosed (isolated probe was symmetric).
- The px-per-unit figures are approximations from the camera focal/distance, not measured on renders.
- B got two design looks, C three builds (one a bug fix). A fuller loop for either might do better; I do not think it
  would change the B-vs-C order, but that is unknown.

## Departures from the written method (rule 3)

- I read `docs/knowledge/OSRS-ASSETS-METHOD.md` only after the Part B builds. It agrees with several findings (smooth,
  welded) and its rule 0.4 ([quoted words withheld]) is exactly what B and C broke (fit FAIL, 5 u off).
- The brief's 320-400 triangle cap conflicts with the method's [quoted words withheld]; I
  followed the brief. B ended at 409.
- References: the frozen Warhelm concept plus real Torva/Justiciar, as given; no new generated reference was made.
- Clay renders are Blender Workbench (method: judge in the game's renderer); every judgement on board 02 was made on
  the client rows, the clay rows are for construction only.
