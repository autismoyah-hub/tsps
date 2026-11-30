# REPORT: research-armour-craft (New Research Track #1, end-game helms and armour sets)

2026-11-28. Private to this machine (cache-derived). Nothing here is acceptance; every authoring rule is UNTESTED.

## What I made

| file | what |
|---|---|
| `PREREG.md` | the nine tested measures, fixed before any helm was measured; amendment A1 (made on references only, before the test) |
| `armlib.py` | loaders (real worn / female / inventory / chathead, ours) and every measure |
| `armour_study.py` | survey of 20 helms, 10 sets, 28 complete items, pixel scale; the pre-registered test |
| `label_map.py`, `tables.py` | label and priority map; all tables (`data/tables.md`) |
| `armour_recipes.py` | `ARMOUR_RECIPES` (13 osrs_paint recipes, each citing its real source) + `validate` |
| `armourcheck.py` | the CLI checker (helm / body / legs, `--ground`, `--female`, `--pair`, `--calibrate`) |
| `boards.py` | the three boards |
| `ARMOUR-CRAFT.md` | the study (sections 0-8) |
| `ARMOUR-CRAFT-GUIDE.md` | Stage 1-4 handbook for the Eclipse Warhelm, and notes for a full set |
| `work/mats.py`, `work/grid.py` | per-material ramp survey (`data/materials.txt`); the 16-setting calibration of `plate_dark_steel` |
| `render/research-armour-craft-proof/board-01-helms-anatomy.png` | 6 real helms beside Meridian v5 (Strong), Umbral A and C (failed): close front and 3/4, 1x front / 3/4 / side, 1x blown up x3 with the whole figure, measure maps (void red, crest cyan), numbers |
| `.../board-02-armour-sets-and-ground.png` | 7 real sets: male and female worn (front 3/4 and back), ground drops, chatheads male / female, icons, numbers |
| `.../board-03-recipes.png` | real paint beside ARMOUR_RECIPES on the same geometry (5 real pieces, Torva with `visor_frame`, Umbral C repainted) |

Python 3.13.17, numpy 2.5.5, scipy 1.18.1, opencv 5.1.0, Pillow 13.0.0 (the adapter-step0 venv). Blender was not
needed: `osrs_paint.paint_faces` and `craftgeo.cavity` ran on their numpy path. Client pictures: `tools/pose.py`,
`research_pose.exe` (female, chathead), `research_items.exe icons`, `meridian_ground.exe`. Nothing in `tools/` or
another `builds/*` folder was changed (checked: no file newer than PREREG.md in `tools`, `research-items`,
`research-fit`, `tools-blender-craft`).

## Commands run (all exit 0) and what they gave

```
P armour_study.py helms        20 helms measured
P armour_study.py test         0 of 9 survive; expected by chance 0.059 (data/test.md)
P armour_study.py scale        1.733 px/unit at zoom 300, 4.133 at zoom 130
P armour_study.py pieces       10 sets;   P armour_study.py items   28 items
P label_map.py ; P tables.py
P armour_recipes.py validate   data/recipe-validation.md
P armourcheck.py --calibrate   data/calibration.md
P armourcheck.py work/real-torva.bin --slot helm --ground ... --female ...      0 FAIL 0 LOOK 50 ok (data/demo-torva-helm.txt)
P armourcheck.py work/real-torva-body.bin --slot body --pair ... --ground ... --female ...   0 FAIL 0 LOOK 35 ok
P armourcheck.py builds/umbral-helm-c/umbral-helm-c-labelled.bin --slot helm   0 FAIL 0 LOOK (data/demo-umbralC-helm.txt)
P boards.py 1 ; P boards.py 2 ; P boards.py 3
```

## What separates real from failed helms, and what does not

1. **The pre-registered test failed: 0 of 9** (crest pairing, lit frame, void recess, rim contrast, straight void
   outline, concave creases, paint change in flat areas, cavity darkening, big-plate share). This is the third study
   in a row (HELM2: one family of 713, which C then passed; HELM3: 0 of 17).
2. **The earlier rejects are measurably off**, and the checker now flags them on 2..11 lines each: darkest paint L
   4..10 (every real helm reaches 0), hard-fold share under 0.214 (accepted 0.27+), concave creases 0.01..0.08,
   v2-a / v3-a 4..8 units off the head, v4-a's crest 0.5 units wide (0.9 px).
3. **Umbral C is inside every band I measured** except three numbers that a real helm also reaches (faces 386, flat
   paint change 0.07, cross-material contrast 8.6). The checker gives it 0 FAIL, 0 LOOK. I say this plainly: the
   checker does not catch what failed C.
4. What I see on C at 1x (board 01, opinion): no single face figure; a mid-grey slab with six small dark marks where
   each accepted helm has one dark figure in a lit frame (Torva's T, Justiciar's slits under the star); the crescent
   is two unequal, unpaired horns and the loudest thing on the helm; many small planes on the temple. Pieces of this
   are measurable (C's void top 188.8 is the highest of 20 helms; its crest parts are unpaired, areas 99 vs 182; its
   big-plate share 0.08) but each has an accepted helm beside it (Oathplate 0.04 big-plate share; Justiciar,
   Serpentine and Oathplate have unpaired parts), so none is a rule.
5. Measured facts that should change how we build (descriptive, ARMOUR-CRAFT sections 2-4): the void is PAINTED colour
   0 at the frame's depth (recess -0.3..2.8), its top sits at the brow line 184..186 on every accepted helm; signatures
   are 1..4 units wide, rising 5..16 above the crown; every real helm face is smooth-shaded; helm shell on priority 6,
   trim on 7; bodies 3 + 10, legs 1; body/legs never share coplanar faces on one priority; female models are separate
   meshes, helms ~0.9 in x/z and ~4 lower; ground models are the worn mesh posed (helms upright, bodies on their back);
   chatheads ~4x the worn size.
6. Corrections: Torva platelegs is 26386 (not 26385). The brief's label guess "arms 9/11, legs 16+" is wrong: arms are
   17..26, legs 29..44 (`data/labels.json`).

## Paint recipes

Thirteen recipes, each from a named real piece. On real geometry they come close on numbers (Torva helm span 49/40,
cavity +24/+25, crease -11/-12; Torva body after calibration span 29/28, r(L,up) -0.02/+0.06, flat change 0.25/0.20).
By eye they miss one thing: Torva's light face plate framing the T comes out mid-dark, so I added `visor_frame` (a
part the author tags); it lightens the rim, not the whole plate. Repainting Umbral C with them does not help it (darker,
and its pale crescent trim was lost because the trim fell into the grey family in my automatic mapping).

## Departures from the method, and why

- **Amendment A1** to my own pre-registration: the research-fit shell rule drops colour 0 as the wearer's eye black,
  which deleted every real visor void. Found on the Torva lightness map before any group comparison; recorded in
  PREREG.md.
- `plate_dark_steel` was tuned on the Torva platebody itself (16 settings, `work/grid.py`): it reproduces that piece
  by construction; it is not an independent test.
- Checker fixes after the first calibration run (zero-area faces made LOOK because real Torva and Inquisitor legs have
  them; the waist-priority line made NOTE because Inquisitor's legs use 4; the wide band now includes the core;
  ground floor became a band, because real drops sit up to 15 below the tile; a 0.005 rounding tolerance). After the
  tolerance fix C's one LOOK (flat paint change 0.07, the same as Inquisitor's) became an ok*.
- `docs/knowledge/` in the project repository has no armour section; I followed the working folder's STAGED-WORKFLOW.md,
  BLENDER-CRAFT-GUIDE.md and CONCEPT-RULES.md.

## Not checked / limits

- No asset was built to the guide; no rule is tested. The guide's mesh snippet shows the API, not finished geometry.
- Bind pose only; no motion. The owner judged C in an outfit and in motion.
- The verdict groups are small (6 accepted, one of ours; 8 rejected, five from one line).
- Signature components can merge (Justiciar's crown ring) and I did not check every component by hand.
- Female, ground, chathead and icon numbers come from definitions and extents; I did not render our own female,
  ground, chathead or icon (no warhelm exists yet).
- The checker's real-helm bands are in-sample: real helms pass by construction.
- Board 02's 1x ground crops are fixed offsets into meridian_ground's picture; Ancestral's legs are cut at the edge.

## What I think the next step should be (opinion)

Build the Eclipse Warhelm with the face decided first (Stage 1 phrase, then a 1x black-and-white check of the T in its
frame beside Torva and Justiciar) and show it with Umbral C and Torva at 1x. Treat the checker as the floor and the
1x board as the test. If the owner accepts it, the next study should measure that helm against C, the only comparison
that has not been tried: one new pass against one known fail of the same type.
