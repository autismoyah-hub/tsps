# Track 2 · Phase 2 blind-rebuild target: Araxxor 13668

Private to this machine (cache-derived). `P` = `{PYTHON} -I`, run in
`{ROOT}/studies/research-boss-anatomy/`. Script: `araxxor_check.py inventory | merge | gate | controls | sheet | sheetbody`;
outputs `data/araxxor-*.json`, `work-araxxor/` (gate logs, sheets); board `render/research-boss-anatomy-boards/board-07-araxxor-target.png`.
Every shared tool was used UNCHANGED, with its temporary storage redirected into this folder the way `titan.py`'s setup does it.

## 1. Recommendation

**Rebuild Araxxor 13668 blind as Track 2's Phase 2, now.**
- It is the newest monstrous boss in the cache that is classic-rigged (2024, own base 2351).
- Every proven classic tool takes it with a two-part adapter that is already built and proven here (section 3). No new
  encoder, no weight assignment and no new gate is needed.
- It is the only family-B archetype whose construction Track 2 can rebuild today on the same footing as Branda (Phase 2,
  owner: [quoted words withheld], Strong).

Order after it:
1. **Vorkath 8061** as the second, classic control. Its single model runs through the tools with no adapter. Its base
   1782 is already proven by `research-skeleton/skelc.py` (0 of 32,774,400 pixels). It is 2018 work, though, and less
   instructive about the newest style.
2. **The Maggot King 15742** as the first WEIGHTED boss rebuild, once a weight-assignment route holds. FINDINGS records
   nearest-bone with a parts file reaching only BORDERLINE on the Maggot King, motion overlap 0.93.
3. **Doom 14707** last: weighted, five models, 90 bones.

## 2. What Araxxor is, verified in the cache (`data/araxxor-inventory.json`)

| item | value |
|---|---|
| NPC | 13668 "Araxxor", size 7, combat 890, options Attack, scale 128, ambient 0, contrast 0, no recolours |
| models | **54289**: 2,019 vertices, 3,350 faces, the spider. **54290**: 201 vertices, 380 faces, all alpha 254 and face label 255, a refraction dome. No position shared between the two. |
| other forms | 13669 "Araxxor" (size 3, model 54288, stand = death_loop 11485: the corpse); pet 13678 "Arancini" (54289 at scale 25, same base) |
| frame base | **2351**, classic, 222 groups, 187 labels in the base; the mesh uses 170 vertex labels |
| face labels (alpha groups) | 82 |
| sequences on the base (18) | idle 11473 (32 frames, 120 cycles), walk 11474, run 11475, attack_ranged 11476, acid_leak 11477, acid_spray 11478, magic 11479, **melee 11480** (the definition's attack), death 11481 (36 frames, 150 cycles), spawn 11482, slow_melee 11483, slow_ranged 11484, death_loop 11485, death_loot 11486, melee_enraged 11487, enrage_transition 11488 / 11489, acid_cannon 11493. All classic. |
| transparency bands (drawn faces) | 0: 2,806 · **10: 328** (162 two-triangle bristle cards on the legs, near-opaque, each its own shell) · 25: 58, 50: 44, 75: 44 (the pale spiral, label 5) · 100: 14, 150: 28, 200: 28 (the green acid pool disc, label 4) · **254: 380** (the dome, label 255). Ordinary translucent 544 faces (14.6%); with the dome 924 (24.8%), which is the "24% translucent" of the brief. |
| colour plan (opaque) | 35 colours. Near-black reds (hue 0, saturation 1-2, lightness 10-22) cover 52% of the opaque surface; the pale spiral 12%; orange (hue 2, saturation 6) about 8%; red (0, 7, 39) 4%. Dark anchor 0.47, accent 0.09, densest on the head. |
| anatomy (ANATOMY.md) | opaque body: head 12% of faces at density 2.2, carapace + abdomen 29%, **eight legs 59%**. Legs draw 79% of the front outline; H/W 0.39 in the stand. In-model effects: spiral 204 faces (58 opaque), pool 70, dome 380. |

## 3. Can the proven harness sheet and gate it? Yes, with a two-part adapter (both built and proven)

**Blocker found.** Every tool of the Royal Titans chain (`tools-titan-sheets/titan.py` and, through `research-tone/tl.py`,
`sheet_boss`, `poseset`, `decomp`, `detail`, `supplement`, `material_boards`) stops on Araxxor:
`tl.real_mesh: 'one-model NPCs only'`. `research-creatures/gate_npc.py` and `reencode_npc.py` already take two models.

**Adapter part 1: one model.** Concatenate 54289 then 54290 into one model file (faces and per-vertex data in order,
meshio / native codec). Proven:
- **Pixel identity.** The merged one-model definition against the real NPC, both drawn by the client harness: bind plus
  every frame of all 18 sequences, yaw 192 and 704. 1,136 cells, 3,687,548 figure pixels, **0 differing**
  (`data/araxxor-merge.json`).
- **The stock gate at the ceiling.** `gate_npc.py` on the re-encoded real for each of the eight attack sequences
  (11476-11480, 11483, 11484, 11487), with death 11481. Two-model ceiling: **PASS ×8**. One-model ceiling: **PASS ×8**,
  outline overlap 1.0 and tone 0.0 on every motion line (`data/araxxor-gate.json`, `work-araxxor/gates/`).
- **The gate separates on this boss** (damaged controls, attack 11480, `data/araxxor-controls.json`):

| control | verdict | the lines that moved |
|---|---|---|
| vertices jittered ±2, tones rounded to 16 | BORDERLINE | tone 8.2-8.5 in stand, walk, attack; overlap 0.92 |
| jitter ±5, tones 32, hue +3 | FAIL | colour distance 4.80; tone 12.2-17.3; overlap 0.86-0.88 |
| one leg's six labels (170-175) frozen to the body | FAIL | motion only: overlap 0.81-0.85, overlap lost 0.17-0.19; at rest identical |

**Adapter part 2: a sheet framed on the body.**
- The stock `sheet_npc.build` paints the alpha-254 dome as an opaque green hemisphere. In the front, side and top views
  it hides the spider (board 7): **not usable as is.**
- `sheet_boss.build` leaves out the dome but frames every view on the 1,244-unit-tall spiral, so the spider takes a thin
  strip of each cell.
- With the three effect parts (labels 4, 5, 255: 654 faces) set undrawn for the sheet only, `sheet_boss` runs and the
  spider fills all 18 views (`work-araxxor/sheet-body/`, `data/araxxor-sheet-body.json`). The effect parts are separate
  shells, so the body's lighting is unchanged.
- The effects need their own small sheet: spiral, pool, dome, with their alpha bands.

**What a Track 2 tools folder needs** (a new folder, for example `studies/tools-araxxor-sheets/`; `tools-titan-sheets` must
not be edited):
1. A wrapper that imports `titan.py` and sets:
   - `ROOT` to the new folder;
   - `ATTACKS[13668] = [11480, 11476, 11477, 11478, 11479, 11483, 11484, 11487]` (11493 acid_cannon too, if wanted);
   - `DEATH[13668] = 11481`.
2. `tl.real_mesh(13668)` returning the merged one-model mesh: `araxxor_check.merged_mesh`.
3. For the sheet actions only, the body-only filter: `araxxor_check.body_only`.
4. `tl.ours_mesh` accepts one model, so the author delivers **ONE model file**. Body first, then the dome as the last
   faces: label 255, face label 255, alpha 254. `gate_npc` would also take two.

Run in this folder: inventory, merge, gate (16 gates), controls (3) and both sheets. Not run: the titan wrapper's
`pose`, `detail`, `tone`, `phases`, `gallery` actions on Araxxor. They all go through the same `tl.real_mesh`, so the
adapter should carry them, but that is unproven.

## 4. Araxxor against the other Track 2 candidates

| | Araxxor 13668 | Vorkath 8061 | Maggot King 15742 | Doom 14707 |
|---|---|---|---|---|
| year, rig | 2024, classic base 2351 (222 groups) | 2018, classic 1782 (159 groups) | 2026, weighted 2653 (155 bones) | 2025, weighted 2441 (90 bones) |
| models / faces | 2 / 3,730 (3,350 + 380 dome) | 1 / 2,901 | 1 / 3,733 | 5 / 3,810 |
| labels / sequences | 170 / 18 | 251 / 15 | - / 15 | - / 18 |
| translucency | 14.6% ordinary + 10.2% alpha 254; 162 bristle cards at alpha 10 | 0.7% | 11% | 0.4% |
| classic harness today | **yes, with the adapter (section 3)** | yes, unchanged (one model) | bone harness only (`gate_bone`, `sheet_bone`, `compare_bone`); ceiling 0 differing (SKELETAL.md) | bone harness; 5 models |
| author route today | the Branda route (classic labels) | the Branda route | needs weight assignment: nearest-bone + parts file reached only BORDERLINE (FINDINGS) | same, harder |
| archetype taught | B1 many-legged ground beast, built-in effects | B2 winged quadruped | B4 parasite/host composite | B3 face-as-body |

## 5. What will be hard in an Araxxor rebuild (from the measurements)

- **Eight legs are 59% of the faces and 79% of the outline.** They are four mirrored pairs on labels 128-175, about four
  labelled segments each, with hard folds (51% of leg edge length ≥ 50°) and joint rings of about 4 vertices. A loft
  repeated eight times will fail anti-pattern 1. Build one pair from the sheet, mirror it, then vary the pairs.
- **162 two-triangle bristle cards at alpha 10**, each its own shell, about 20 per leg. Nothing in our past rebuilds has
  had these.
- **Built-in effects.** The 204-face pale spiral (label 5, alpha 0/25/50/75) is out of sight in the middle frame of
  17 of the 18 sequences. In the spawn 11482 a thin pale line rises above the spider, most likely the silk it descends on
  (`render/.../work/araxxor-seqs.png`; one frame per sequence looked at, not traced frame by frame). The
  70-face acid pool (label 4, alpha 100/150/200) and the dome (alpha 254) must exist, labelled, for the alpha groups and
  sequences to drive them. There are 82 face-label groups.
- **Palette.** About half the surface is near-black red in many close tones (lightness 10-22). The tone gate is
  sensitive here: the ±2 / 16-tone control already reads BORDERLINE on tone alone.
- **Head.** It is small (12% of faces) and fine (density 2.2): fangs, eyes and green chelicerae in a 2-4 px region at 1x.

## 6. Not established

- No blind author has attempted Araxxor; the effort is estimated from Branda (28 rounds over two authors).
- Only frame 0 of the stand was measured for proportions. All 18 sequences were drawn for the identity test, but no
  motion analysis was made.
- Whether the gate's provisional thresholds fit a spider's motion (thin legs move many pixels) is unknown. The controls
  show the gate CAN fail here, not that its PASS marks are calibrated for this body.
- The wrapper in section 3 is specified and its two parts are proven. The wrapper itself is not written as a tools folder,
  because this study may write only into its own folder.
