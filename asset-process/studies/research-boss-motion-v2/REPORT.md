# Research v2: why Arm B's walk is janky and its death lazy, and a review pack that shows it

Private to this machine (cache-derived). This study answers sitting `2026-11-30-g`:
- `archon-motion`: "No". *"The death is incredibly lazy, the walk is janky."*
- `archon-b-grade`: "Usable". *[quoted words withheld]*
- `boards-clear`: "Yes". *"…are there any other ways to present the content that might make it easier for a human
  reviewer."*

Everything written is in `studies/research-boss-motion-v2/` and `render/research-boss-motion-v2-proof/`. The other
folders (`research-boss-motion/`, `research-jagex-craft/`, `research-boss-anatomy/`, `tools/`, `author-pack/`,
`boss-eclipse-archon-b/`, `client-build/`) and the cache were only read or run. Nothing left the machine. I used no
Blender, no network and no paid API.

**Nothing here is an acceptance.** Every rule in `WALK-DEATH-RULES.md` is UNTESTED. The gates were written AFTER I had
measured Arm B, so the [quoted words withheld] result is partly circular. Only the owner's judgment of the films
counts.

## Executive summary

Arm B's motion fails for concrete, mechanical reasons. Each one can be seen in the films and measured on every 20 ms
cycle against seven real bosses: Branda 12596, Tekton 7541, Sol Heredit 12821, Akkha 11789, Vardorvis 12223, Nex 11278
and Araxxor 13668.

**Walk ("janky").**
1. **The feet never plant.** A foot is on the floor 12 % of the loop. Real bosses: 60–84 %; Nex, which hovers, 16 %. The
   "planted" foot floats about 3 % H above the floor and drifts 4.7 % H up and down during its stance (real median 0.5
   %). Cause: the root bounces 20 units while the stance shin is held at a constant 8 units for frames 7–16, so the leg
   rises with the body.
2. **The stride is too long for the walk speed, so the feet skate.** Each foot sweeps 2.19 times the ground the NPC
   covers per step (real 0.51–1.74). The planted foot slides back at 2.45 times the NPC's travel speed (real 0.47–1.50).
3. **The cadence differs between the two steps.** The hold pattern `3,2,4,3` has a 12-cycle period against a 30-cycle
   step, so the left step takes 29 cycles and the right 31, with different rhythms. Real walks repeat one hold pattern
   per step: Branda `3,3,3,3,3,4,4,4,3`, Tekton all 3.
4. The halberd is bolted to the swinging wrist (`weapon.turn` constant on all 20 frames). It swings like a pendulum
   instead of trailing the arm.

**Death ("lazy").**
1. **Nothing happens for the first 43 %.** Stagger speed is 0.50 % H per cycle; real collapse deaths are 1.15–5.0.
2. **It tips over in one rigid piece.** At the most-tipped frame the body bends 10 % H off a rigid fit (real 12.8–46.7).
   The knees fold only late, during a slow creep from 60 to 44 % at 1–2 units per frame on 5-cycle holds.
3. **It ends propped in mid-air.** In the final pose only one foot touches the floor. Pelvis, chest and head hang 12–20 %
   H up, and the top ends at 43.7 % H. Real collapses end at 14–23 % with the trunk on or in the floor, or fade out
   (Branda), or flip over (Araxxor). Cause: the build's automatic ground correction (`stage4_build.py:148`) raises the
   root until the lowest vertex, a toe, is at the floor. The anim log shows the root lifted by up to 122 units.
4. **The fall uses slow frames.** Holds average 4.9 cycles during the fall. Real: Tekton 2.3, Nex 2.0 (1-cycle frames
   through its fall). There is no knee stage, no weapon release, no impact, no settle and no fade.

**Idle (not named by the owner, but measurably off).**
1. **Integer-step twitch.** Joints move 0–1 unit per 3-cycle frame. The halberd tip is still on 6 of 30 frames and then
   jumps up to 3.5 % H, and the body's speed is uneven from frame to frame (0.94; real 0.13–0.42). Branda changes frames
   every 6–7 cycles with even steps.
2. **A loop hitch.** The last frame nearly duplicates the first (seam 0.09; real classic 0.46–1.06), so the idle pauses
   about 6 cycles every 1.8 s.
3. **Profile break 0.40** (real at most 0.30).

**Attacks.**
- Eclipse Cleave's blade is about as fast in its recovery (75 % of the length) as at its strike (48 %). Its recovery
  pulses on the repeating `4,3,5,2` holds instead of easing out. Its recovery speed (0.33 of the peak) is still inside
  the real range (0.05–0.48), so this is the weakest finding.
- Solar Nova measures inside the real bands.

**Checker.** `walkdeathcheck.py` flags Arm B on **17 lines**. With each real boss held out of its own bands, the real
bosses get 0–4 lines:
- Tekton, Sol, Vardorvis and Araxxor: 0.
- Branda: 1 (one attack's tip timing).
- Nex: 3 (its hovering walk and front idle break).
- Akkha: 4 (its death is a weighted alpha fade, which this measure cannot see).

**Review pack (Part 2).** `inscene_compare.py` makes a Fortis Colosseum review pack. Everything is drawn by the client
and unscaled, with the player yardstick standing at the bosses' depth:
- 24-angle turntables of ours beside Branda and beside Sol, at 1× and 2×;
- a height-matched 3× close-up board: head, torso, back, profile, weapon;
- four synchronized action films per reference (idle, walk front and side, both attacks, deaths started on the same
  cycle), each with the 1× played view above a 2× close view;
- a `--blind` mode.

`verify.py` checks every WebP frame by frame against the composed frames, and re-renders sample cycles to prove the
per-boss composite equals one run with both bosses. The results are in "What was checked" below.

## Deliverables

| file | what |
|---|---|
| `WALK-DEATH-RULES.md` | W1–W6 walk, D1–D6 death and I1–I4 idle craft rules, plus one attack weapon rule and a copy-paste brief addition, all UNTESTED, each with its real numbers and Arm B's |
| `walkdeathcheck.py` | the diagnostic. Real bands, gates, held-out bands (`--leave-out`, `--all`); accepts `--key`, `--npc`, `--submission PATH --seq role=ID`, `--packed CACHE:NPC` |
| `wd_measure.py` | the measurements: walk feet, stance, stride, slide, bounce, twist, weapon; death height, stages, holds, rigidity, trunk, fade; idle break, stutter, seam, tip steps; attack tip timing. Writes `data/wd-*.json` and `data/wdcurves-*.json` |
| `wd_boards.py` | the four diagnosis boards (client pictures plus measured curves) |
| `wdlib.py` | shared code. Imports `research-boss-motion/bmlib.py` and `research-jagex-craft/inscene_boss.py` read only, with their write folders redirected here; packs Arm B into `caches/` |
| `inscene_compare.py` | the Human-Judge Boss Review Pack (Part 2) |
| `verify.py` | checks a pack: WebP timelines, frame identity, composite = one run, determinism, detail-board identity |
| `data/check/*.txt`, `all.json` | checker output for the 7 real bosses (each held out) and Arm B |
| `boards/board-v2-walk.png` | profile walk, 8 moments, with both feet's sole-height curves (a planted foot is a flat line at 0) and hip and fore-aft curves. Arm B, Branda, Tekton, Sol, Nex, Vardorvis |
| `boards/board-v2-death.png` | 9 moments of each death, with the top-height curve, the 25 % line, opacity and hold ticks. Arm B, Tekton, Sol, Vardorvis, Nex, Branda |
| `boards/board-v2-idle.png` | the weapon tip's jump and the body step on every shown frame, with profile pictures. Arm B, Branda, Nex, Tekton |
| `boards/board-v2-attack.png` | body and weapon-tip speed over each attack, with 7 pictures. Cleave, Nova, Branda melee and blast, Sol spear, Nex melee, Tekton crush |
| `render/research-boss-motion-v2-proof/` | copies of the four boards and the proof pack in `pack/` (next section) |

### Proof pack: `render/research-boss-motion-v2-proof/pack/` (Arm B vs Branda 12596 and Sol Heredit 12821, Fortis Colosseum)

| file | what to look at |
|---|---|
| `turntable-inscene-2x.webp`, `turntable-inscene-1x.webp` | Kaelith and Branda turning together through 24 facings, 120 ms each (front, 3/4, profile, back), with the player between them |
| `turntable-inscene-2x-sol.webp`, `-1x-sol.webp` | the same beside Sol |
| `detail-crops-3x.png` | height-matched 3× close-ups. Rows: head (front 3/4), torso and arms, back (rear 3/4), profile, held weapon. Columns: ours, Branda, Sol |
| `idle-vs-real.webp`, `idle-vs-real-sol.webp` | idles, played 1× above close 2× |
| `walk-vs-real.webp`, `walk-vs-real-sol.webp` | walks in place: played 1×, close 2× front, close 2× side view. Watch the feet against the floor tiles |
| `attack-vs-real.webp`, `attack-vs-real-sol.webp` | Cleave then Nova beside the reference's first and second attacks, started on the same cycles |
| `death-vs-real.webp`, `death-vs-real-sol.webp` | both deaths start on cycle 10. A boss whose death has ended is removed, as in the game |
| `manifest.json`, `verify.json` | cameras, tiles, schedules, per-frame hashes; verification results |

## Commands (P = `{PYTHON} -I -B`; run in this folder)

```
P wd_measure.py [KEY ..]        # all 8 subjects: ~35 s  -> data/wd-*.json, data/wdcurves-*.json
P walkdeathcheck.py --all       # real bosses held out + Arm B -> data/check/
P walkdeathcheck.py --submission ../boss-eclipse-archon-b/submission.json --seq stand=28250 --seq walk=28251 \
     --seq melee=28252 --seq special=28253 --seq death=28254
P walkdeathcheck.py --npc 7541 --leave-out tekton
P wd_boards.py [walk death idle attack]
P inscene_compare.py {ROOT}/render/research-boss-motion-v2-proof/pack \
   --ours "submission:{ROOT}/builds/boss-eclipse-archon-b/submission.json=Kaelith (Arm B)" \
   --ours-seqs stand=28250,walk=28251,attack1=28252,attack2=28253,death=28254 \
   --ref "npc:12596=Branda 12596" --ref "npc:12821=Sol Heredit 12821" \
   --window "Sol Heredit 12821=0.0,0.52,0.48,1.0" --film-refs 0,1        # add --blind [--seed N] for a blind pack
P verify.py {ROOT}/render/research-boss-motion-v2-proof/pack
```

Versions: Python 3.13.17, NumPy 2.5.5, OpenCV 5.1.0, Pillow 13.0.0. These client harnesses were used as built:
`client/rust-client/target/release/examples/arena_view.exe` (the scene, through `inscene_boss.py`),
`asset_npc.exe` (board pictures) and `asset_bone.exe` (merged meshes). Nothing was compiled, and nothing was run that
Windows Application Control would block.

## What was checked

**`verify.py` on the proof pack: all hard checks pass** (`pack/verify.json`; log in `../pack-verify.log`).
- **12 WebPs, all ok.** Each decodes with loop 0. Its frame count equals the plan, and every hold is a positive multiple
  of 20 ms. The films are one frame per client cycle (20 ms), because the footer shows the cycle number for frame
  stepping. The turntables are 24 frames at 120 ms. **0 corrupted frames:** every decoded frame's RGB hashes to the
  frame as composed.
- **Composite = one run.** For all 8 films, at 3 sample cycles each with both bosses on screen, the per-boss composite
  re-made from fresh renders equals ONE arena run with both bosses and the player: **0 differing pixels** on the 1×
  played views.
- **Determinism:** a repeated render is byte-identical.
- **Detail board:** all 15 panels equal their source crops. The front-3/4 drawn heights are 839 / 846 / 803 px at 3×
  (ours / Branda / Sol), a 5.1 % spread.
- **Blind mode** was tested on a separate pack (`pack-blind/`: turntables, idle and attack vs Branda, seed 7; all hard
  checks pass, `../pack-blind-verify.log`). Columns are shuffled and labelled Boss A / B. Sequence ids and move names
  are removed from the captions: the first blind run leaked them, which I saw and fixed. The key is in
  `blind-key.json`. **Give the owner only the WebPs:** `manifest.json` and `blind-key.json` in that folder reveal the
  order, and our boss is recognisable by design anyway.

- **Posing** is research-boss-motion's validated port: bounding boxes equal the client's on 191 of 192 checked frames.
  It was not re-validated here. Arm B is posed from its packed cache like a real NPC (fxpack.py: ids checked free,
  everything read back byte for byte).
- **Checker separation:** with each real boss held out of its own bands, the real bosses get 0–4 FAIL lines and Arm B
  gets 17. The loose-submission path (`--submission`) gives Arm B the same 17.
- **Boards:** I looked at all four. The Arm B observations in this report were checked against the pictures as well as
  the numbers: the hovering corpse, the never-flat sole curves, and the tip bars alternating with zero.

## Not checked, and limits

1. **No rule is tied to an owner verdict.** Gate thresholds were chosen by me from the real bands after measuring Arm
   B. The separation is therefore partly circular, and a second boss of ours is needed to test the gates.
2. **Weighted alpha is not applied.** Akkha's death (a weighted fade) looks like [quoted words withheld], and it fails
   four death lines. Sol's and Vardorvis's opacities read 1.0. Their geometry is exact.
3. **Araxxor's walk feet are not measured.** Its 8 leg tips are 1–3 vertices at different heights, and the foot lines
   are skipped. Its death "flip" is judged by rotation.
4. **Torso twist (W5) is noisy.** Skirts, tabards and trains in the hip band dominate the yaw measure (Arm B's
   53-degree "hip" yaw is cloth). W5 is a weak rule.
5. **Foot = body vertices in the lowest 4 % of H, clustered.** Branda's "feet" are her robe hem. Contact is "within 1 %
   H of that foot's own lowest point".
6. **Travel speed is assumed to be 1 tile per tick** (4.27 units per cycle) for every boss. NPCs that walk faster or
   slower were not checked against the server.
7. **Board pictures** come from `asset_npc.exe` on a plain background. Faces that a death has faded are drawn BLACK
   there (Tekton, Sol, Vardorvis and Nex at the end; Branda's fade). In the arena films they fade properly.
8. **The detail board's weapon window** comes from the model (the top 30 % of the prop vertices) for ours and Branda. For
   Sol it was set by eye (`--window`), because his tallest prop is his shield, not his spear. Head windows come from
   each model's head region; Sol's head region includes his back-shield. Bosses are height-matched on their model
   height, including the shield and staff tops.
9. **Walks are played in place,** as the client shows them on a stationary NPC. Skating shows as feet sliding against
   the floor tiles while the body stays put, which is the same relative motion as in game. A marching film (the NPC
   moving across tiles) was not made: `arena_view` has no movement line, and I did not modify client-build.
10. **Films are composited per boss** (one run per boss, split between their pixel boxes). This is proven equal to one
    joint run at sample cycles on the 1× views. The 2× views use the same code but were not separately re-rendered for
    that proof.
11. **Camera:** the client rig (distance = 600 + 3 × pitch). The lens was fitted per film and zoomed out automatically
    if any figure touched the frame edge, so lens values differ between films and are recorded in `manifest.json`. The
    played view is pitch 192; the close view is pitch 128.
12. Arm B's attacks were judged on tip timing and recovery speed only. The research-boss-motion motioncheck lines in
    `boss-eclipse-archon-b/STAGE-4.md` were not re-run.

## Departures from the brief

- The brief named `turntable-inscene-2x.webp` with "Branda or Sol". I made one turntable per reference: ours + Branda,
  and ours + Sol (`-sol`). The figures are larger than in a three-boss lineup.
- Each motion film carries 1× and 2× in ONE file (1× played above 2× close), not separate files. The walk film adds a 2×
  side view.
- Added: the trunk-on-the-ground measure (D2), the idle integer-tick measures (I1–I2), the attack tip-timing line, the
  arena frame cache (`work/arena-frames/`, private, **2.0 GB**: every rendered cycle as a lossless PNG, so a caption
  change re-composes in minutes instead of re-rendering for about an hour; safe to delete), and `--window` for the
  detail board.

## What I think is wrong with my own work

- The 2× close views are at the default lens or wider, so the figures are about 250–330 px tall. Craft reads better in
  `detail-crops-3x.png` than in the films.
- The detail board's columns are as wide as the widest panel in each row, so a narrow profile leaves empty space.
- The attack finding rests on one gate line on one attack. I would not rework the Cleave on that alone.
