# REPORT: Wave 1 Track W1-B: full armour sets, ground vs worn, soft gear, female fit, bank icons (D1.1–D1.5)

2026-11-28. Research only. **Nothing here is accepted. Every rule is UNTESTED** until the owner judges a picture made
from it. Private cache-derived material stays in this folder and in `render/research-w1b-armour-sets/`. Nothing was
committed or uploaded. Nothing outside those two folders was written: `tools/`, `client-build/` and other build folders
were only read or run.

## Deliverables

| | file |
|---|---|
| Board 01 | `render/research-w1b-armour-sets/board-01-ground-vs-worn-mystery.png`: 6 helms × (S0–S7 single-variable chain from the judged ground cell to the judged worn hero cell + F1–F7 flips); effect-size charts; each helm on its set at the game's pitches 0/128/256 (dark and grass); the owner's Sitting j crops; the same helms at default game zoom; findings panel |
| Board 02 | `board-02-full-armour-sets-anatomy.png`: 9 real endgame outfits + Meridian v5. Front, 3/4, rear and side (hi-res lens); 1× default zoom; 6-pose motion strip; cascade plot; worst gap frame; per-set measures; cascade overlay and system table |
| Board 03 | `board-03-soft-gear-cloth-quivers.png`: Quiver v4 (shipped and V1 map), Dizana, Ava, Infernal, Max, Ancestral, Virtus and Masori cloth. Client rear 3/4, side, over a Torva body, walk swing, ground; local paint, wire, vertex-label and priority views; measures |
| Board 04 | `board-04-female-fit-and-bank-icons.png`: male vs female helm+body+legs (front, side) for 10 sets; neck/collar close-ups incl. Warhelm v1 and v2; 36-item bank grid at 1× and 3×; dialogue heads 1× and 4×; icon measure table |
| Docs | `GROUND-VS-WORN-AUTOPSY.md` (D1.1), `FULL-ARMOUR-SETS-MASTERY.md` (D1.2), `SOFT-GEAR-FEMALE-ICONS.md` (D1.3–D1.5) |
| Data | `data/ground-vs-worn.json`, `ground-validate.json`, `light-analytic.json`, `weld-census.json`, `sets-mesh.json`, `sets-motion.json`, `soft-gear.json`, `female-fit.json`, `icons.json` |
| Scripts | `build_lab.py` → `w1b_lab.exe`; `lab.py`; `sets.py`; `ground_vs_worn.py`; `armour_set_audit.py`; `soft_gear.py`; `female_icons.py`; `find_ids.py`; `reproduce.sh` (all steps in order) |

**Versions.** Python 3.13.17 (venv), NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0.0, rustc 1.100.0
(stable-x86_64-pc-windows-gnu). No Blender. `w1b_lab.exe` SHA-256 `70520781946bb3bd9f57fac5b6ca96466caad157d38680dfc7e7aa2b47c54113`.

**The renderer.** `w1b_lab.exe` is the client's `examples/research_pose.rs`, compiled against the installed client
libraries into this folder. It has four exact-string patches, each in `build_lab.py`:
- light from the env variable `W1B_LIGHT`;
- background from `W1B_BG`;
- the lens from `CRAFT_FOCAL`;
- `model:inv=ID` to load an item's inventory model as the client does, plus a definition print in `info` mode.

Everything else (Model::combine weld, Model::light, the actor priority painter, poses) is the client's own code.
- Ground cells reproduce `live_ground.exe` to 67–85 % of pixels within 12 RGB; the remaining differences are raster
  edges (`data/ground-validate.json`).
- Icons come from the installed `research_items.exe`, read-only.
- Windows Application Control did not block the new exe.

## The answers in one paragraph each (detail in the three docs)

**D1.1 Ground vs worn (board 01).** The judged worn rows used camera pitch 0. That is a level view the game's camera
does not use: the player rig default is 128, and the game's minimum is my understanding, not measured here.
- At pitch 0 our three helms lose about 20 % of their on-screen height and 23 luma in the face band. Real Torva and
  Justiciar lose ≤ 2 px. Our horns and crests sweep backwards, so they only read tall from above, which is where the
  ground camera sits (39°).
- Two more presentation effects hit every helm equally:
  - The player light is a top light (front faces at 0.58–0.74 of L vs 0.75–0.85 under the ground light).
  - The board's dark cell erases a dark helm's silhouette (Warhelm v2: edge step 62 → 2).
- The red shirt does not change helm pixels, but it sets the scale cue: helm width / shoulder width is 0.52–0.56 for
  ours vs 0.43–0.44 for Torva and Justiciar.
- Real helms and Meridian v5 weld to the torso's neck ring (4 shared vertices). Warhelm v2 has none.
- At the game's default zoom a dropped helm and a worn helm are the same 6–11 px.

**D1.2 Full sets (board 02).**
- The system rule our set breaks is **palette sharing**. Real sets reuse exact colours across helm, body and legs
  (helm–body Jaccard 0.33–0.55 on 7 of 9; 9–26 colours in total). **Meridian v5 shares none between helm and body**:
  43 colours, 5 shared.
- Meridian v5 also has **no waist taper** (chest ÷ waist 1.00, real median 1.18) and **no thigh flare** (1.16, real
  1.26–1.54, the lowest of ten).
- Its boots reach 1 u over its legs (real paired boots 8–11 u). It puts its darks in the torso where real sets put
  them in the legs.
- The **priority ladder** is identical across every real set, and Meridian follows it: boots 0, legs 1–2, waist cap 2,
  torso 3, emblem plate 4, helm 5–6, arms, pauldrons and gloves 10.
- The **gap test** contradicts the brief's premise: no real set is gap-free in motion (18–251 px worst frame). Meridian
  sits inside that range.

**D1.3 Soft gear (board 03).**
- Quiver v4 reads as a stiff box because it is one closed 508-tri solid standing 13.6–15.8 u off the back (Dizana's:
  7.9–10.5 u).
- Dizana's is an open-backed barrel plus 16 flat 8-tri cards, with mean flat plate 88 u² (v4: 34) and 80 % soft folds
  (v4: 62 %).
- Real rigid back gear is painted at priority 10; v4 is at priority 3. Capes swing on labels 9–16, and quivers ride
  rigid on label 8.
- V1's role map changed only paint, which fits the owner's [quoted words withheld].

**D1.4 Female (board 04).**
- All nine real female bodies are separately remodelled meshes. Meridian's female pieces are warped copies.
- Real female collars keep 0.19–0.89 of the male width (median 0.65), halve their depth, set back 2–8 u and drop 3–7 u.
  Meridian keeps 0.88 of the width.
- Real female helm rims sit only 1–4 u below the male's, with the skull 15–20 % shallower. **Warhelm v2's female rim
  drops 12 u**: the neck guard `armourcheck` flagged. No real helm guards the female neck; the body's collar does.

**D1.5 Icons (board 04).**
- Real helm icons are about 430 px of the 1152-px cell, near-frontal and centred, with 0–3 accent blobs.
- Meridian's helm icon is 283 px and pushed off-centre (−7, +9).
- The Caldera Bow icon breaks into 23 accent blobs (real weapons 0–9).
- Dialogue heads use the ground-item side light, not the worn light.

## Checked

- Every board was opened at full resolution, region by region, and corrected where it was wrong:
  - board 01: crowded panels and missing findings;
  - board 02: a stale method note, a waist that included the arms, and empty width;
  - board 03: a black local paint view caused by a colour-unit bug;
  - board 04: clipped dialogue heads and overlapping labels.
- Numbers quoted in the docs were re-checked against the JSON. Five overstated counts in the first drafts were
  corrected (legs-darkest 7/9 not 8/9; helm lighter than body 5/9; chest ÷ waist 8/9; the helm/shoulder outliers;
  icon yaw range).
- Three test designs were found invalid and replaced. Each is recorded in its script's docstring:
  - the priority-0 mannequin (the client interleaves priority 10 by depth);
  - the un-inset mannequin (platebodies reuse the kit torso surface and z-fight);
  - the waist band including the hanging arms.

## Not checked / limits

- **No owner verdict.** Whether the owner's [quoted words withheld] follows the measured causes needs a sitting.
  Suggested: Warhelm v2 worn at pitch 0/128/256 on dark and on grass, judged blind, plus Torva for reference.
- The OSRS camera pitch range (128–383) is my understanding, not measured on this machine.
- The lab's ground cells are close to `live_ground`, not byte-identical.
- Gap-test pixels are a colour-threshold count at one lens. Seam overlaps are bind-pose height measures.
- Gloves, boots and capes on real sets are endgame pairings, not designed parts of those sets. Cross-slot palette
  numbers use helm, body and legs only.
- The dialogue camera is the Sitting j board's, not a verified copy of the real dialogue widget.
- No asset was built. The Wave 1 proof set (Helm + Body + Legs + Gloves + Boots from one OSRS-grounded concept) is the
  next step. These rules should be applied there one at a time, not all at once (Master Map core discipline 1).

## Departures from the brief

- **"Zero tearing, zero bare-skin gaps" was not achievable as a target.** It was measured instead: real sets are not
  gap-free (§D1.2), so the docs give a comparative bound.
- **Gloves, boots and capes for the real sets are paired items.** None of the nine sets has its own; the roster is in
  `sets.py`.
- **Quiver v4 has no authored icon view.** Its icon on board 04 borrows Dizana's definition view (stated on the board).
- **Blood Moon and Crystal were measured with the same tools.** The brief listed Blood Moon as melee heavy. It is a
  bare-chested design, which explains its outlying palette and neck numbers.
- **Wireframe and label views on board 03 are a local painter, not Blender.** They are a flat painter's sort of the
  worn mesh, labelled "(local)". Client renders are in the other columns.

## Suggested next step for the Teacher

Two cheap A/B sittings would test the biggest claims before any rebuild:
1. **Presentation-only A/B.** The same Warhelm v2 and Meridian v5 worn at pitch 0 vs 128 vs 256, on dark vs grass. If
   the owner's ranking moves, the worn-row camera of every future armour board should change. Tell the owner
   explicitly that this is a presentation change.
2. **Palette-sharing A/B.** Meridian v5 repainted with one shared ladder across helm, body and legs (definition
   recolours only, geometry frozen), shown beside the shipped set and Torva and Justiciar. This tests R-PAL-1 in
   isolation.

Then the Wave 1 proof set can take the silhouette rules: waist taper, thigh flare, boot cuff 6–8 u, helm width ≤ 30 u,
pitch-robust helm identity, and neck-ring weld.
