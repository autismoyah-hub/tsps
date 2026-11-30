# REPORT: W2-B, humanoid bosses, endgame weapons and off-hands, modern NPCs and pets, player specials and chatheads

2026-11-28. Map topics D3.1–D3.3, D4.1–D4.4, D7.1–D7.2, D8.1, D8.3.

Folders:
- code, data and documents: `{ROOT}/studies/research-w2b-weapons-humanoids-npcs/`
- the four boards: `{ROOT}/render/research-w2b-weapons-humanoids-npcs/`

**Every rule is UNTESTED. Nothing here is acceptance. The boards are for the owner to judge.**

Environment:
- Revision-239 cache, plus the three private caches our Kaelith builds were judged in:
  - v2: NPC 16420, `boss-eclipse-archon-b-v2/cache/c78c…/463c…`;
  - v3: NPC 16450, `boss-eclipse-archon-v3/work/fig/cache-show`;
  - v4: NPC 16460, `val-v7a-kaelith-v4/work/fig/cache-v4`.
- The game's own renderer (client-build examples `asset_npc`, `asset_pose`, `asset_anim`).
- Python 3.13.17, NumPy 2.5.5, Pillow 13.0.0 (venv `{ADAPTER_DIR}`). No Blender, image generation, paid API or
  GPU.
- Read-only reuse: W1-A `w1lib` and `surface_audit`, R2 `r2lib`, research-weapons-craft `wlib` and `weapons_study`,
  research-effects `fxlib`.
- Names only from the TSPS gameval files (AnimationID/SpotanimID). Server graphic ids from the TSPS special-attack
  plugins and its RSProx-checked weapon audit.
- Nothing was written outside the two W2-B folders and nothing left the machine.

## The answer in ten lines

1. **Kaelith's crown is not too big.** Sol's crest is 2.6 head-heights tall and 6.5× the face's pixels; Kaelith v4's
   is 1.7 and 1.7×. Real crowns run 0.2–2.6.
2. **The face must separate from its frame by at least 5 L\*.** Every real humanoid boss does (+5 to +31, or −7 / −13
   for dark faces in bright frames). Kaelith v3 and v4 measure +1. Real bosses use one of two solutions: Sol's lit
   open face in a dark helm, or Branda's dark face with lit eyes (eye chroma 49).
3. **A big crown works when it is quieter than the face.** Sol's crest has chroma 12 against his face's 38. Kaelith v4's
   gold crown matches its face in value and chroma, so it competes.
4. **Kaelith v4's armour has no dark anchor and no hero ramp:** painted L ≤ 15 is 0 % (v2 34 %), its longest ramp is 4
   tones (Sol 22), micro share 0.02, clash 0.19. Its back holds 3 hue families (magenta cape on navy). Real bosses hold
   1–2.
5. **Weapon separation:** real weapons that read sit 25–59 dE from the body behind them (Sol, Akkha, Branda). Kaelith v3
   had 33. v4's navy halberd on navy armour has 11.
6. **Windup:** real bosses separate their attacks within 0–8 cycles; Kaelith v4 does so at cycle 3. This agrees with
   the owner's motion "Yes": keep the rig. Akkha's ranged and magic share an identical body animation; the projectile
   is the telegraph.
7. **Weapons (30 items):**
   - Worn weapons are labelled 50 / face 29, not 27/28 (hand labels only on the dual macuahuitl and the defender).
     Off-hands use 161 / 55; the off-hand half of claws and the atlatl is labelled 161.
   - Priority 10 on all opaque faces; 11 for glow shells and inlays drawn on top.
   - Colours 1–37 and micro 0.0–0.67: no cap. Noxious halberd is 122 faces and 7 colours; Eye of ayak 37 colours.
8. **Shields:** the plate normal points +x within 7°, the centre sits 6–17 u outboard of hand 28, and the label-161
   centroid stays outboard through walk and run. Spirit shields are one-colour translucent shells (89 %, alpha 75–150).
9. **Pets are mostly the boss rescaled.** 11 of 18 reuse the boss mesh at 0.88–1.00 of its triangles; median
   exaggeration is 0.97. There is no 1.3–2.2× head exaggeration. New pet models (Baron, Dom, Huberte) cut to 0.30–0.61
   of the triangles.
10. **Specials and chatheads:**
    - The caster spotanim's sequence is as long as the player sequence (claws 80 / 80, AGS 93 / 93, soulreaper
      60 / 60) and starts on the same tick.
    - Specials end on the stand pose (0–3 u).
    - NPC chatheads carry about 25 facial vertex labels at about 4× the body-head width. Helm chatheads carry only 0,
      15 and 33, and talk by nodding.
    - The Stone Watcher's features are welded into the skin and protrude less than real ones. Its "stuck-on" read
      tracks the feature paint step and hue (36 L, yellow and tan on blue), not topology.

## Deliverables

| file | what |
|---|---|
| `HUMANOID-BOSS-MASTERY.md` | D3.1–D3.3 tables and findings H1–H4, A1–A4, W1–W2, T1–T3; the Kaelith v5 blueprint (6 ordered single-variable steps, keep v4's rig) |
| `WEAPONS-SHIELDS-STAVES-MASTERY.md` | D4.1–D4.4: the 30-item sheet; labels and priority rules L1–L3, P1; 2H G1–G5; shields S1–S3; staves ST1–ST3; ranged R1–R3 (fwd test) |
| `NPCS-PETS-SPECS-CHATHEADS.md` | D7.1 faces F1–F3 (with the Watcher test); D7.2 pets P1–P2 (18 pairs); D8.1 specials SP1–SP4; D8.3 chatheads C1–C5 |
| `w2lib.py` | shared loaders, renderer wrappers (asset_npc / asset_pose / asset_anim), sequence info, board helpers |
| `w2_bosses.py`, `w2_bosses_measure.py`, `w2_bosses_windup.py`, `w2_annot_sheets.py` | Part 1 renders, segmentation, measures, windup |
| `w2_weapons.py` | Part 2 measure and render |
| `w2_npcs_pets.py` | Part 3 faces, pets and renders |
| `w2_specs_chat.py` | Part 4 specials and chatheads |
| `w2_boards.py` | the four boards |
| `reproduce.sh` | the full regeneration order |
| `data/*.json` | `bosses`, `windup`, `boss-annotations` (hand), `boss-weapon-seg`, `boss-groups`, `boss-cams`, `weapons`, `npc-faces`, `pets`, `specs`, `chatheads` |
| `render/.../board-01-humanoid-boss-craft.png` | 8 real bosses + Kaelith v2/v3/v4: 3/4 at 3×, annotated face and crown crops, shared-camera 1×, back views, weapon masks, windup strips (Sol, Akkha, Vardorvis, Kaelith v4), summary table |
| `render/.../board-02-weapons-shields-staves-xbows.png` | 30 real items worn, with facts; the 8-yaw attack/block rows for 10 ranged, staff and shield items; 2H attack keyframes |
| `render/.../board-03-modern-npcs-and-boss-pets.png` | 10 modern NPC chatheads, heads and bodies; Minotaur, Tekton and Watcher III/IV heads; 18 boss/pet pairs at one 1× camera + pet 4× |
| `render/.../board-04-player-specs-and-talking-heads.png` | 8 special/attack strips with speed lines and spotanim strips; 6 talking chatheads (588, 614); the chat-sequence table |

I inspected all four boards at full resolution in tiles. Two framing faults were fixed and re-rendered: the NPC and
creature head crops in board 03, and the chathead zoom in board 04.

## What I did not check, and what is weak

- **Hand annotations.** Skull, eye and chin heights and the face spans were read by eye (±1.5 height points). Akkha's
  face is partly behind his shield in the front view. Vardorvis's head is bowed.
- **Eldric's weapon segmentation is unreliable** (translucent ice); his weapon numbers are flagged low-confidence.
  Akkha's weapon ring includes his black rim and ground shadow.
- **Image metrics that did not discriminate:** the "stripes" rhythm number (0.5–0.9 on every subject) and the
  anisotropy number. They are reported, not used. Kaelith v4's pleat fault is a visual reading only.
- **Shield clearance:** asset_pose reports the union box of both held items, so the inner-edge clearance is not
  valid. The label-161 centroid offset is used instead.
- **Not measured:** Eclipse atlatl motion (skeletal 11057 returned no track rows); spotanim height offsets (none in the
  plugins); female models; ground models and icons; live TSPS.
- **Inferred, not verified:** the scythe's swing graphics, by name only (DRAGON_HALBERD_SPECIAL_*_RED).
- **Board flaw:** the 8-yaw cells clip the top of the 301 u staves (Shadow, Sanguinesti).
- **The Watcher hypothesis is a hypothesis.** The measures showed what the fault is *not* (topology, protrusion).
  The paint-step reading needs the proposed single-variable test.

## Proposed controlled tests (one variable each, before any multi-change rebuild)

1. Kaelith v4 frozen geometry and rig, **value only**: under-suit and plate gaps to L ≤ 15 (15–35 % of the area),
   beside v4, v2, Sol and Branda at 1× and 3×.
2. Then **face only**: a dark face with lit amber eyes (Branda's solution) against a lit bronze face in a dark helm
   (Sol's solution).
3. Then **weapon only**: the halberd at ≥ 25 dE from the armour.
4. Watcher IV frozen geometry: (a) a dark socket ring around the eyes and nostrils; (b) feature hue within 6 steps of
   the skin. The owner asks [quoted words withheld] of each.
5. A pet test: the Kragox mesh at scale 128 ÷ tiles × 1.0 on its own stand, beside Vorki, Nid and Smol at 1×.
