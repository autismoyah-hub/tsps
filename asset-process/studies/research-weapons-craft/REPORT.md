# REPORT: research-weapons-craft (New Research Track #2: endgame weapons, bows and off-hands)

Folder `{ROOT}/studies/research-weapons-craft/`; proofs `{ROOT}/render/research-weapons-craft-proof/`.
2026-11-28. Nothing outside these two folders was written: `tools/`, `client-build/`, `research-jagex-craft/craft_pose.exe`,
`research-items/` and `tools-blender-craft/` were only imported or run. Nothing left the machine. **Nothing here is an
acceptance and every authoring rule is UNTESTED**: no asset made with them has been judged by the owner.

Versions: Python 3.13.17, NumPy 2.5.5, Pillow 13.0.0, OpenCV 5.1.0; cache revision 239; TSPS server tables
(`item-gameplay.json`, `item-combat-styles.json`, `sequence-names.json`, read only). **Blender was not used** (see
departures).

## Deliverables

| | file | what it is |
|---|---|---|
| study | [weapons_study.py](weapons_study.py), [wlib.py](wlib.py) | `measure` (labels, slots, priorities, grip, bind axes, member sections, silhouette, paint, female, ground) -> `data/weapons.json`; `anim` (every frame of stand/walk/run/attack/block, client posing) -> `data/anim.json`; `icons` (client icon renderer) -> `data/icons.json`; `table` -> `data/tables.md` |
| findings | [WEAPONS-CRAFT.md](WEAPONS-CRAFT.md) | the measured tables and what they say; rules R1-R12 (UNTESTED) |
| checker | [weaponcheck.py](weaponcheck.py), [verify_check.py](verify_check.py) | `P weaponcheck.py WORN --class bow\|2h\|1h\|shield [--ground G] [--female F] [--grey] [--json]`; verification -> `data/verify-check.txt` |
| recipes | [weapon_recipes.py](weapon_recipes.py), [weapon_pose.py](weapon_pose.py) | 9 opaque osrs_paint roles + 6 translucent roles, each with its measured source; bind / ground pose copied from a real reference; `selftest` |
| boards | [boards.py](boards.py), [proof_selftest.py](proof_selftest.py) | `board-01-bows-and-2h.png`, `board-02-offhands-and-1h.png` (+ `.json` cameras/frames), `selftest-1h-held.png` |
| guide | [WEAPONS-CRAFT-GUIDE.md](WEAPONS-CRAFT-GUIDE.md) | Stage 1-4 handbook with the class sheet and copy-paste code |

## Commands (Git Bash, from this folder)

```bash
P="{PYTHON} -I -B"
$P weapons_study.py measure      # 2 s
$P weapons_study.py anim         # 2 min (17 items x 5-6 sequences, every frame)
$P weapons_study.py icons; $P weapons_study.py table
$P boards.py 1; $P boards.py 2   # ~30 s each
$P verify_check.py               # exit 0 = 17 real no FAIL (cache and .bin agree), 39 controls FAIL where aimed
$P weapon_recipes.py selftest; $P proof_selftest.py
```

## What was verified

- **Ids**: all 17 brief ids exist in the cache under the expected slot and in the server table (names match).
- **Checker on real items**: 17 of 17 with no FAIL, run from the cache and from `.bin` copies written through the
  project's encoder (`itemlib.save_bin`): identical level on every row. WARN on three real items at the thin end
  (Venator 2.0 u, Rapier 2.2 u, Avernic 1.7 u p10 members) and the Venator's 3-tone main material.
- **Checker on damaged copies**: 39 of 39 FAIL on the targeted check (unlabelled, priority 4, wrong class labels,
  40 u off the hand, upright, thinned members, paper-thin plate, stretched 2.6x, flat paint, grip slid along the shaft,
  ground tilted 35 deg, Venator string narrowed to 0.9 u), across bow / 2h / 1h / shield representatives.
- **End-to-end pipeline test**: a synthetic 1h built with osrs_mesh, posed with `weapon_pose.bind_like` onto the Fang,
  painted with the recipes (pure-array osrs_paint), labelled 50/29 priority 10, encoded, passes weaponcheck (with its
  ground model), and in `selftest-1h-held.png` it stays in the fist through stand 809, slash 390 frames 2/4/6 and walk
  819 exactly as the real Fang does. It is a pipeline test, not a design.
- **Boards**: both looked at in full and in crops; every panel is a client render (craft_pose actor path,
  live_ground, research_items icons) except the bind-pose grip diagrams and the paint-ramp bars, which are labelled as
  this study's own drawings.
- **Our own judged weapons** (Meridian set, final hue-21 exports; owner, 2026-11-26, COUNT.md: sword "I think this is a
  good weapon", close view graded Strong; glaive and staff "Ambitious and quite cool"): glaive PASS, staff
  PASS, sword WARN (`paint.main_tones`: its blade main material has 3 tones over 14 L). The first run FAILed the staff on
  `grip.contact` (26 u from the hand to the nearest VERTEX) although its axis passes 0.6 u from the fist: a long shaft
  has no vertex at the hand. I changed the check to hand-to-SURFACE distance (point-to-triangle, tested against dense
  sampling): real 0.1-7.0 u, staff 2.3 u; all 17 real and 39 controls re-verified after the change. A sword the owner
  liked drawing a WARN says the tone row is advice, not a quality gate. Reports: `data/meridian-*.json`.
- **Caldera Ash-Wing Bow, Stage 2 export** (another author's work in progress, read only; `stage2-worn.bin` and
  `stage2-ground.bin` of 12:48): VERDICT WARN, no FAIL. Labels 50/29, priority 10, level along the front-back axis,
  208 u span, ground flat. WARN `grip.station`: the grip is 0.39 of the length from the near end; all four real bows
  are 0.49-0.50. Near the edge though passing: hand-to-surface 7.7 u (real 0.1-7.0), hand-to-axis 11.9 u (real <= 10.3),
  568 faces (real bows 272-420). INFO: 80 % flat-shaded where every real opaque bow is 0 %. Whether the off-centre grip
  is a design choice is for its author and the Teacher. Report: `data/caldera-stage2-check.json`.
- **Female offset meaning**: read in the client source (`item_model.rs:116`: `translate([0, wear_offset[gender], 0])`).

## Headline findings (details in WEAPONS-CRAFT.md)

1. Weapons are labelled as a whole: every vertex 50 (face 29), or every vertex 27 = the hand's own label (Bowfa, Dark
   bow); off-hands every vertex 161 (face 55) or the left hand's 28 (Avernic). Bows sit on the same hand (27) as melee
   weapons. 17 of 17 have priority 10 on every opaque face; only translucent faces deviate (glow 11, inner crystal 4).
2. Bind pose: level along the front-back axis in the hanging hand; long axis through the hand centroid (0.2-5.5 u);
   bows at mid-length, 1h at 0.13-0.17 from the pommel, 2h 0.17-0.50. Plates face +x and wrap the forearm.
3. Real 2h weapons pass through the ground (-10 to -22 u) in stand or on impact and bring their own stand/walk/run;
   the server's generic combat table would play the wrong attack for Scythe, Soulreaper, Shadow and Venator.
4. Real endgame weapons are thin at 1x (p10 members 1.7-11.9 u = 0.4-3.1 px) and open (solidity 0.26-0.53); the only
   long strip measured, the Venator's string, is a 2 u flat ribbon. No item uses a texture.
5. Paint: opaque main material 4-11 tones over 10-86 L, within-material change 0.09-0.40; crystal = alpha 75, flat,
   one light value. **The 0.10-0.25 flat-area band of armour does not hold on weapons (real 0.00-0.31)**, so the
   checker reports it and does not test it.
6. Ground: a separate model, flat within 5 deg; the two biggest 2h shrink to 0.55-0.59 of worn. Female: the same
   vertices moved inward and 3-8 u down, or the male model with wear offset 6.

## Departures from the brief

- **No Blender.** Measuring, checking and the recipe self-test are pure Python (osrs_mesh and osrs_paint have
  pure-array APIs). The Blender half of the guide (`to_blender`, `paint_objects`, `blender_export.py --weapon`) is the
  existing tools' documented usage; I did not run it in Blender 5.2 for this study. It is untested here.
- **Scythe attack**: 8056 (the brief's, `SCYTHE_OF_VITUR_ATTACK`) is used; the server's own table plays 440. Cast 1167
  was measured on Tumeken's shadow (`anim.json`) but the board shows its real cast 9493.
- **"Draw priority 10 vs others" across combat animations**: priority is per face and does not change with the
  animation; it was measured on the model, the animations were measured as worn boxes per frame and shown on boards.
- **Grip [quoted words withheld]**: given as the hand centroid of the hands kit's label 27/28 vertices, the
  foot of it on the weapon's long axis, and the axis vectors (`data/weapons.json`, `worn.grip_point`, `worn.axis*`).
  That 27 is the anatomical right hand is itemlib's convention, not something I proved.
- **Ground**: on live_ground's flat checker tiles and close camera, not real terrain (as research-jagex-craft).
- **Female**: measured as geometry; not drawn (craft_pose draws the standard male figure only).
- Added beyond the brief: `weapon_pose.py` (pose copied from a real reference) and `--grey` in the checker (a grey
  Stage 2 model would otherwise fail the paint rows).

## What I think is wrong with my own work

- **The recipes' realised ramp is too narrow.** In the self-test `dark_metal` asked for a 40 L spread and realised 14 L
  (p10..p90 19-33): the blade renders near black, where the real dark metals reach p90 61-94. The guide tells authors to
  read the report and raise `spread`; the recipes themselves are not calibrated for realised spread.
- **Small classes.** Every band rests on 4-5 items per class; the checker's margins are my choice. The string rule rests
  on one item (Venator); the other bows' strings sit inside larger shells and were not isolated.
- **Accent and material splits are heuristics** (greedy hue/sat merge; accent = small and saturated or 25 L brighter).
  The [quoted words withheld] is a surface area divided by pixel area, not a measured on-screen patch.
- **1x readability is shown, not measured**: no pixel test says whether an accent survives at 1x.
- **The member p10 can mislead on very open shapes** (cuts through several shells per station); it agrees with the
  boards for these 17, untested beyond them.
- **bind_like picks axis signs automatically**; for symmetric or blobby shapes it can turn a model end for end. It needs
  the author to look (flip flags provided). It was exercised only on the self-test blade.
- Label 70 (Venator), ground placement height and bone-weighted animation were not examined.

## Not checked

The Blender path; the Caldera bow in pictures or in paint (only its grey Stage 2 files were checked); female
figures in pictures; motion as WebP; sequences other than the ones named; the owner's view of any of it.
