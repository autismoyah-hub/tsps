# Research: how Jagex animates end-game bosses (revision 239) - report

Private to this machine (cache-derived). Commission: `{ROOT}/prompts/prompt-research-boss-motion.txt`
(DECISIONS A-034). Written only in `studies/research-boss-motion/` and `render/research-boss-motion-boards/`; every
other folder, the cache, the packed copies of our builds and the TSPS server checkout were read only. No network, no
paid API, no Blender. Nothing here is an owner verdict: all rules in `MOTION-RULES.md` are UNTESTED.

## Executive summary

Nine real bosses (Branda, Nex, the Nightmare, Tekton, Araxxor, Vorkath on classic rigs; Sol Heredit, Akkha, Vardorvis
on weighted rigs; 63 sequences) and four of our motions (Armillary sentinel, Zodiac ray, Unsetting A and B; 12
sequences) were posed frame by frame with ports of the client's own deformers (bounding boxes equal to the client's
on 191 of 192 checked frames, 1 unit off on the last) and drawn at the faithful 1x / 3x review cameras.

- **Q1 timing.** Real classic sequences change pose every 2-5 cycles (40-100 ms; 4 the most common), and 84% of them
  MIX hold lengths; weighted bosses key every 2-4 cycles too. Attacks: 60-90 cycles for melees (median 90 over all
  35 attacks = 3 server ticks). **Beat shape: ~43% anticipation, the hit in ONE pose change near the middle (strike
  6%, peak at 50% of the length), ~46% recovery**; a dead-still apex hold is rare (21 of 35 attacks hold under 3%)
  and belongs to casts. Snap (peak / median speed) 5.7 median (2.1-86); peak speed 3.7 boss heights per second.
- **Q2 amplitude at played scale.** Idle: almost all of the body moves (92% over 1% H) but little (bounce 1.5% H,
  head top 2-13 px at 1x), the 1x outline changes 7.5% per 80 ms, feet still (0.17% H). Walk: 60 cycles, bounce
  4.9% H, torso twist 17 degrees. **Attacks break the standing outline by 0.73 (1 - IoU at 1x, both yaws), change 32%
  of it in 80 ms, the furthest vertex travels 75% of H, and 97-100% of the body moves.** Two attacks of one boss
  differ by 0.60-0.80 in apex outline, except where a projectile carries the difference (Akkha's ranged/magic and
  Vorkath's fireball/acid share an apex). Death: 150 cycles, half the drop at 47%, 90% at 76%, ends at 34% of the
  standing height, holds 14 cycles; three of nine fade out.
- **Q3 classic craft.** Child-first skeletons (non-root joints: Branda 51 of 52, Nex 72 of 77, Tekton 41 of 42,
  Araxxor 64 of 64, the Nightmare 81 of 81, Vorkath 75 of 75).
  Branda's base is two trees under a whole-body root: the upper body from the waist (50% H) and the legs from the
  pelvis (44% H); weapon and book are their own joints under the hands; crown and staff flames are 3- and 7-joint
  chains on a loop that is the same in all eight sequences. Idle joints change 1-2 units (1.4-2.8 degrees) per
  frame; attack joints 4 median and 14.5 at the 90th centile (up to a half turn); the weapon arm turns 100-300
  degrees over an attack. **Feet stay planted because the whole-body root only TRANSLATES (down 7-21% H, forward
  11-30% H) and the thigh / shin / ankle counter-turn at every frame**: with the legs' turns removed Branda's feet
  would drift 9.7% H instead of 2.5%, Araxxor's 32% instead of 6.5%. Regions reach their extremes on different
  frames (only 13-31% of real attacks have a region at its extreme on the torso's cycle).
- **Ours.** The Unsettings ("Neither") are 4-5 times slower than real attacks (0.68 / 0.86 heights per second against
  a median 3.7), reach a third as far (23% H against 75%), break the outline half as much (0.35 against 0.73), move
  their joints 1 unit per frame (real median 4), hold still for 43-59% of the bite, and put every part's extreme on
  the same frame. The sentinel (Strong!) measures inside the real attack band on every gate line (speed 4.4 H/s,
  reach 68% H, break 0.69, steps 5 / 20). The ray's per-height numbers are meaningless (43 units thick); per length
  it is in the real range.
- **Q5 tool.** `motioncheck.py` prints each sequence against the real band. Held out (each real boss against the
  other eight) a real attack falls outside on only 0-3 of 35 attacks per gate measure, while both Unsettings fall
  outside on 6-8 measures and the sentinel on none; but every real boss also collects 22-31 marks on its idiosyncratic
  stand / walk / death / timing lines, so marks are prompts, not a pass count. `plantleg.py` gives the planted-leg
  turns for a skelanim key.

## Deliverables

| file | what |
|---|---|
| `MOTION.md` | method (section 0), Q1-Q3 analysis, full tables T1-T9 |
| `MOTION-RULES.md` | M1-M8 Stage 4 playbook and a copy-paste brief addition, all UNTESTED |
| `motioncheck.py` | the diagnostic (real NPC, a packed build, or a loose submission + loose sequences) |
| `plantleg.py` | planted-foot leg turns for one skelanim key (self-test: foot error under 3.2 units after integer turns) |
| `bmlib.py` | shared: subjects and their sequence ids, mesh load, classic and weighted posing, camera, rasteriser, regions |
| `bm_measure.py`, `bm_joints.py`, `bm_lag.py`, `bm_tables.py`, `bm_separation.py`, `bm_verify.py`, `bm_boards.py` | the measurement pipeline |
| `data/measure-*.json`, `data/curves-*.json` | every sequence: timing, speeds, beats, feet, regions, silhouettes; per-cycle curves |
| `data/joints-*.json` | classic joint trees, per-sequence joint ranges and steps, planted-feet counterfactuals |
| `data/verify.json`, `data/tables.md`, `data/summary.json`, `data/distinct.json`, `data/lag.json`, `data/separation.json`, `data/bands.json` | checks, tables, bands |
| `data/motioncheck/*.txt / .json` | motioncheck runs: Branda and Tekton (in the band and held out), Sol and Akkha (held out), sentinel, ray, Unsetting A (packed and loose files), Unsetting B (packed) |
| `work/tree-*.txt` | readable joint trees with per-sequence rotation ranges (private, with the merged meshes) |
| `render/research-boss-motion-boards/board-01-attack-beats.png` | stand / wind-up / apex / strike / recovery strips with tick times and speed curves: Branda, Sol, Akkha, Nex, Tekton, Araxxor x2, sentinel, Unsetting B |
| `.../board-02-idle-walk-death.png` | idle, walk and death strips, all 13 subjects |
| `.../board-03-velocity-profiles.png` | speed profiles (normalised on the peak and absolute), snap and peak-speed bars, real vs ours |
| `.../board-04-planted-feet.png` | (extra) attack pose as stored vs legs removed vs root removed: Branda, Tekton, Araxxor, Nex |

## Commands (run in this folder; P = `{PYTHON} -I -B`)

```
P bm_verify.py                 # pose boxes vs asset_npc.exe; silhouettes vs quality_npc.exe faithful 1x -> data/verify.json
P bm_measure.py [KEY ..]       # -> data/measure-KEY.json, data/curves-KEY.json   (all 13 subjects: ~35 min)
P bm_joints.py branda nex tekton araxxor nightmare vorkath sentinel unset_a unset_b   # -> data/joints-*.json, work/tree-*.txt
P bm_tables.py                 # -> data/tables.md, summary.json, distinct.json
P bm_lag.py                    # -> data/lag.json
P bm_separation.py             # -> data/separation.json
P bm_boards.py [1 2 3 4]       # -> render/research-boss-motion-boards/board-0N-*.png
P motioncheck.py --npc 12596 --no3x [--leave-out branda] [--json OUT]
P motioncheck.py --npc 16360 --cache {ROOT}/studies/research-skeleton/cache-packed-r8 --no3x
P motioncheck.py --submission ../boss-unsetting-a/submission.json --seq stand=../boss-unsetting-a/hover --seq melee=../boss-unsetting-a/bite --no3x
P plantleg.py --test ;  P plantleg.py -148,0 -81,-6 -30,0 30 20
```

Versions: Python 3.13.17, numpy 2.5.5, opencv 5.1.0, Pillow 13.0.0 (matplotlib is not installed; charts are drawn
with Pillow). Client harnesses used as built: `client/rust-client/target/release/examples/asset_npc.exe`
(draw, dump), `asset_bone.exe` (merged), `studies/tools-render-quality/quality_npc.exe` (faithful camera).
Read-only libraries imported: `research-animation/animlib.py`, `research-bosses/bonecodec.py`,
`research-rig2/rigmath.py`, `research-npc/npc.py` (`to_npcdef`, writing into this folder's `work/defs`).

## What was checked

- **Posing**: 192 frames, every subject: posed + scaled bounding box equal to the client harness's on 191, 1 unit off
  on one Akkha frame. Classic is the integer port; weighted is float64.
- **Silhouettes**: same 192 frames against the client's faithful 1x pictures: IoU median 0.92 (0.80-0.98); pixel
  count 0.99-1.15 of the client's. Worst on the smallest figure (Vardorvis, 45 px tall) and on translucent veils.
- **motioncheck**: runs on a real NPC, on two packed builds and on a loose submission (Unsetting A from
  `submission.json` + `hover/` + `bite/`) and on its packed copy (NPC 16380): the same 12 `LOW`/`HIGH` marks;
  values differ by up to 2% H because the loose run has no region rules (1,596 vs 1,593 body vertices). Held-out check
  (`--leave-out`) on Branda, Tekton, Sol and Akkha; leave-one-out on every real attack (`bm_separation.py`).
- **plantleg**: forward kinematics with the client's integer turn after rounding: foot error under 3.2 units on 20
  crouch / lunge cases (one stored unit moves a 145-unit leg's foot about 3.5 units).
- **Boards**: looked at, all four. Board 2's black figures are faces a death has faded (animated alpha), drawn by the
  harness on its plain background.

## Not checked, and limits (read before using a number)

1. **No rule is tied to an owner verdict.** The bands describe nine bosses; the gate thresholds in M8 were chosen by
   me from those bands and from the same four of our motions they are said to catch (circular for those four).
2. **Beats are a heuristic**: thresholds (strike >= 0.5 of the hit's speed, hold < 0.25, the last peak within 80%
   of the highest before 75% of the length) are mine; the 4-cycle window makes 4 cycles the shortest strike that can
   be measured (26 of 35 real strikes are exactly that, i.e. one jump). On Akkha's ranged/magic and Branda's blast
   charge the "hit" is the end or the start of the sequence, so their shares are odd. Board 1 shows where the rule
   put each beat; look at it before quoting a share.
3. **Weighted alpha curves are not applied**: the death fades of Sol, Akkha and Vardorvis are not in their opacity
   numbers (shown as 1.00); their geometry is exact.
4. **Silhouettes are this folder's rasteriser**, not every frame drawn by the client (the client drew the 192 check
   frames and the boards). No lighting, no terrain: geometry under the floor is clamped to it; translucent faces count
   whole. Only yaw 192 and 512, pitch 128, the faithful distance; the live camera zooms and turns.
5. **Normalising by height** misleads for flat or long creatures: the ray (H 43, length 356) by 8x, Araxxor and
   Vorkath (H about 0.45 of their length) by about 2x on speeds and reach. Board 3 draws the ray per length.
6. **Regions** come from research-boss-anatomy's hand rules (read only), from Tekton's joint tree (`bmlib.EXTRA_REGIONS`,
   written here) and from a height/width heuristic for our builds; follow-through numbers depend on them.
7. **Feet** = body vertices within 4% of H of the floor in the stand pose. The Nightmare's "feet" are her lower
   tendrils; the Unsettings and the sentinel float (motioncheck skips the foot line when nothing is near the floor).
8. **Walk vs travel speed** (foot travel per cycle against the NPC's movement per cycle), hit timing against the
   server's damage tick, interrupts and blends were not measured.
9. **Q3 counterfactuals** remove all of a region's joints at once; they show that the legs compensate, not the exact
   per-joint solution Jagex used. The leg recipe and `plantleg.py` are planar (x turns) and were not tried on a built
   skeleton or rendered.
10. Sequence roles are the TSPS server's (read only); Branda's death is 11992 (11990 is "inactive"), Akkha's death is
    9792 (its SHADOW_DEATH, played on Akkha), the Nightmare's 8612 from nightmare.json. Vorkath's 7957 (acid phase,
    900 cycles) is left out of the pooled attack numbers (over 400 cycles).
11. The Zodiac ray's author's [quoted words withheld] (FINDINGS 52) compared it with a different real
    creature; it was not re-measured here.

## Departures from the brief

- Pixel measures are on this folder's rasteriser, validated against client-drawn frames, rather than client renders
  of every frame (about 9,000 poses at two yaws and two scales); the boards are client pictures.
- 3x = the hires preset's focal 768 on the same camera (not a 3x upscale of 1x).
- Added: `plantleg.py` (the `skelc` / `skelanim` planted-foot recipe as a calculator), board 4, the leave-one-out
  separation test (it changed how motioncheck's marks should be read), and `--leave-out` in motioncheck.
