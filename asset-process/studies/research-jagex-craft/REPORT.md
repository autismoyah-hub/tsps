# REPORT: research-jagex-craft (presentation harness, Jagex craft gap study, staged Teacher protocol)

Brief: `{ROOT}/prompts/prompt-research-jagex-craft.txt` (after sitting 2026-11-30-f, FINDINGS 109).
Folder: `{ROOT}/studies/research-jagex-craft/`; proofs: `{ROOT}/render/research-jagex-craft-proof/`.
`P` = `{PYTHON} -I`, run from Git Bash. Nothing left this machine; nothing outside
these two folders was written (shared tools, author-pack/, client-build/ and other builds were only read or run).
Versions: Python 3.13.17, NumPy 2.5.5, OpenCV 5.1.0, Pillow 13.0.0, rustc 1.100.0 (stable-x86_64-pc-windows-gnu). No
Blender was used. Nothing here is an acceptance: every board is for the owner to judge.

## Deliverables

| | file | proof |
|---|---|---|
| 1 | [inscene_boss.py](inscene_boss.py), [verify_inscene.py](verify_inscene.py) | [inscene-boss-proof.png](../../render/research-jagex-craft-proof/inscene-boss-proof.png) (Branda 12596, Sol Heredit 12821, OURS Warden-General IV; Fortis Colosseum), [inscene-check-nex-prison.png](../../render/research-jagex-craft-proof/inscene-check-nex-prison.png) (Nex 11278 + Unsetting A from its packed cache, Nex's prison); `inscene/verify.json`, `inscene-nex-prison/verify.json` |
| 2 | [equip_board.py](equip_board.py), [build_lenses.py](build_lenses.py) (-> `craft_pose.exe`), [proof_equip.py](proof_equip.py), [verify_equip.py](verify_equip.py) | [equip-board-proof.png](../../render/research-jagex-craft-proof/equip-board-proof.png) (Astrolabe Pack vs diving apparatus 7535 and Ava's assembler 22109; ground row vs 7535 and Ava's accumulator 10499), [equip-board-head-check.png](../../render/research-jagex-craft-proof/equip-board-head-check.png) (head slot, all real), `verify-equip.json`, raw panels in `equip-panels/` |
| 3 | [JAGEX-CRAFT.md](JAGEX-CRAFT.md), [PREREG-palette.md](PREREG-palette.md), [palette_study.py](palette_study.py), [posthoc_palette.py](posthoc_palette.py), [form_study.py](form_study.py) | [palette-board.png](../../render/research-jagex-craft-proof/palette-board.png), [form-board.png](../../render/research-jagex-craft-proof/form-board.png); `data/palette.json`, `data/palette-stats.json`, `data/palette-posthoc.json`, `data/form.json` |
| 3 | [STAGED-WORKFLOW.md](STAGED-WORKFLOW.md) (4 stages, copy-paste UNTESTED brief additions), [grey_gate.py](grey_gate.py) (the Stage 2 sheet) | [grey-gate-warden-iv.png](../../render/research-jagex-craft-proof/grey-gate-warden-iv.png) (WG IV grey export beside Sol, Branda, Tekton) |

## Commands

```bash
py={PYTHON}
J={ROOT}/studies/research-jagex-craft
R={ROOT}/render/research-jagex-craft-proof

# 1. bosses in a real arena with a player (any mix of npc:ID, submission:PATH.json, packed:CACHE_DIR:NPC_ID)
"$py" -I $J/inscene_boss.py $R/inscene "npc:12596=Branda the Fire Queen (12596)" "npc:12821=Sol Heredit (12821)" \
  "submission:{ROOT}/builds/boss-warden-general-4/boss-warden-general-4.json=Warden-General IV" \
  --board $R/inscene-boss-proof.png                    # --arena KEY (plane-0 arenas of research-arenas/arenas.py)
"$py" -I $J/verify_inscene.py $R/inscene               # exit 0 = every hard check passed

# 2. equipment board (build the pose lens once)
"$py" -I $J/build_lenses.py
"$py" -I $J/equip_board.py OUT.png --slot cape --ours model:drive:/.../male-worn-labelled.bin@cape --refs item:7535 item:22109 \
  --labels "OURS ..." "Diving apparatus 7535" "Ava's assembler 22109" --set "<set pieces joined by +>" --set-label "Meridian v5" \
  --ground-ours drive:/.../ground.bin --ground-refs 7535 10499 [--keep PANEL_DIR]
"$py" -I $J/proof_equip.py                              # the two proof boards exactly as made here
"$py" -I $J/verify_equip.py

# 3. studies and the Stage 2 sheet
"$py" -I $J/palette_study.py render; "$py" -I $J/palette_study.py measure; "$py" -I $J/palette_study.py board
"$py" -I $J/posthoc_palette.py
"$py" -I $J/form_study.py measure; "$py" -I $J/form_study.py board
"$py" -I $J/grey_gate.py OUT.png builds/NAME/grey.json REAL1 REAL2 REAL3
```
Times on this machine: in-scene proof 52 s (3 bosses x 2 views x 2 presets + plates); equipment board 8 s; palette
render 32 s; grey gate 16 s. A `submission:` boss is packed once into `caches/<hash>/` (217 MB, a full cache copy by
`research-effects2/fxpack.py`: every id checked free, read back byte for byte) and reused.

## 1. inscene_boss.py: what it does and what was verified

The client's own map loader, actor path and software painter (`arena_view.exe`, classic). The boss stands on the real
arena's boss tile, facing south; a standard player (`player` line, standard clothes unless `--player`) stands with two
clear tiles between it and the boss, at the boss's depth, facing it. Two cameras on the client's rig
(distance = 600 + 3 x pitch; PRESETS 984 at pitch 128): **played** (yaw 0, pitch 192, distance 1176) and **close
three-quarter** (yaw 14336 from the south-west, pitch 128, distance 984); the batch is fitted with the LENS, as the
client's zoom does (proof: focal 178.4 and 229.7 at 1x; default 256; zoom-in capped at 1.75x). One camera for all rows.
Faithful 1x (512 x 334) and high-res 3x (1536 x 1002) of each; the board shows 1x whole and 3x crops, unscaled.

`verify_inscene.py` on the proof, all hard checks pass:
- preset parity: my capture (arena_view, `plane 0`) against `tools-render-quality/scene_quality.py` (asset_arena, the
  shared preset path) at the PRESETS camera: **0 differing pixels at faithful 1x (512 x 334) and at hires 3x (1536 x 1002)**;
- magnified 2x = nearest repeat: 0 differing; repeat render byte-identical;
- 1x / 3x registration (phase correlation of the whole frame, 3x reduced by 3 x 3 means): the empty arena (0.11, -0.16)
  and (0.14, -0.15) px; boss frames at most (0.51, -0.22) px (Sol's thin spear): all under one native pixel. The constant
  ~0.2 px is the raster's sampling convention, not the camera. Boss mask boxes at 3x/3 differ from 1x by up to 6 px on
  thin parts (Branda's flame tips, Sol's spear) that 1x does not sample: reported, not a camera difference;
- player height 27 px at played 1x, 82 at 3x (ratio 3.04); 40 / 122 in the close view;
- board: 9 of 9 panels equal to their source crops.

## 2. equip_board.py: what it does and what was verified

Sections: A close-ups at the vanilla max zoom-in (focal 448 = 1.75 x default; pitch 128, distance 984) HIGH-RES 3x, front
3/4, rear 3/4, side; columns ours, ref 1, ref 2 on standard clothes, then the same on the matching set; one crop per row
cut to the slot's height band and the drawn pixels. B the same at 1x magnified 2x nearest. C whole figures at the
default zoom, 1x, spaced. D ground row (client ground-item light and placement): native close picture x2 nearest and
HIGH-RES 2x per item. A column legend replaces headers where columns are narrow.

`verify_equip.py`: `craft_pose.exe` at the stock lens = installed `asset_pose.exe`, 0 differing pixels at 3 yaws (pack,
diving apparatus, assembler, pack on the Meridian set); `live_ground.exe` at LIVE_FOCAL 700 = installed
`meridian_ground.exe`, 0 differing; magnified 2x exact; repeat byte-identical.

## 3. What the study found (details and tables in JAGEX-CRAFT.md)

- **Palette (pre-registered, 8 measures, 16 real vs 6 ours): nothing separates; all 8 point the wrong way.** Ours are
  not duller as a group. Post hoc: real endgame bosses = dark warm/neutral base (largest cluster L* median 8.8) + small
  strong accents (chroma p95 median 46); Warden-General IV and watcher IV ("Close") are inside the real band but at its
  weak-accent end on a mid-value cool base (the likely "dull"); the Unsettings ("Clearly below") are saturated beyond
  every real boss; the Astrolabe Pack is busier than every real piece of gear (4 hue families vs 1 to 2).
- **Form (descriptive):** real bosses taper, show daylight between limbs and body, carry one long diagonal and are
  asymmetric; WG IV is a wide symmetric block with merged limbs (also in grey: `grey-gate-warden-iv.png`). The pack's
  ground model has 59% of its area square to its own axes and 43% facing up, the real back pieces 1 to 8% and 1 to 14%;
  real ground items are not tilted (all within 4 degrees): they look sculpted because the form is slumped, not because
  the object is rotated. Ours is already turned 35 degrees and still reads as a slab.
- **What did NOT separate or support:** saturation, lightness range (again: GAP's P3), accent Delta E, focal contrast,
  hue count as group tests; whole-object tilt for ground items; axis-aligned area for bosses (real Sol 0.76, Branda 0.68
  vs WG IV 0.09: not a boxiness measure for creatures; reported so nobody tries it again).

## Departures from the brief, and limits

- **Ground on "OSRS terrain":** the ground row is drawn by the installed `live_ground.exe` (the client's ground-item code)
  on its own flat checker tiles with its fixed close camera, not on a map square and with no default-zoom view. A
  renderer with a free camera and terrain colour was compiled (`build_lenses.py --ground`) but **Windows Application
  Control blocked the compiled file** (WinError 4551); I did not try to work around the policy. Real-map ground items
  would need `arena_view` to support ground objects (a change to client-build, not allowed here).
- **Plane-0 arenas only:** `arena_view`'s `player` line stands the player on plane 0, so on Tekton's room (plane 1) the
  yardstick was not drawn (seen, then the tool was restricted). 21 of the 26 study arenas are plane 0.
- **Cameras:** played pitch 192 and the close yaw/pitch are my choices within the client's rig; the zoom cap 1.75x
  (zoom 896) is the vanilla inner limit as I know it, not read from the client source. Real fights also show the boss
  attacking and moving; the boards show stand frame 0 at client cycle 2 (motion boards stay with `quality.py` WebP).
- **Packed bosses without a submission JSON** (`packed:`): size comes from the client, height is a default
  (1.2 x size tiles) used only to fit the camera.
- **Ours as an NPC:** Warden-General IV is drawn through the client's NPC path from a packed cache copy under a free
  id (16420, model 62900); real NPCs from the source cache. The proof's arena is Sol Heredit's own; Branda and the
  Warden-General are guests there.
- **Studies:** see JAGEX-CRAFT.md section 3: one pose per subject, Doom overflowing its cell, the Nightmare small, gear
  on the male figure only, n = 1 for our gear, owner verdicts on only four of our creatures; every rule UNTESTED.
- **Not checked:** female figures; motion on the new boards (WebP left to quality.py); the equipment board for slots
  other than cape and head (the code handles all seven; bands for body/legs/weapon/hands/feet are untested by eye).

## What I think is wrong with my own work

- The in-scene played camera at 1x makes the player 27 px tall; the 3x crop is where scale really reads. The owner may
  want a third, closer played view at default zoom.
- The equipment close-up band for the cape cuts at mid-thigh; a long cape or a weapon will need its own band (`SLOTS`).
- Section C (1x strip) is honest but tiny; it is the game, and it answers [quoted words withheld], nothing more.
- The palette conclusion rests on two "Close" and two "Clearly below" assets; it is a lead for the next pre-registration.
