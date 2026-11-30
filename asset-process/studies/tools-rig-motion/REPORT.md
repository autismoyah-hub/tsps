# tools-rig-motion: report

Private to this machine (cache-derived). 2026-11-28. Priority #2 of the asset-adapter upgrade: an expressive weighted
humanoid motion layer over `research-rig3/rig_pose3.py`.

**Nothing here has an owner verdict, and every authoring rule is UNTESTED.** The gates passed below are research gates
written from real bosses. They are prompts to look at the films, not acceptance.

Tools and versions:
- Blender 5.2.2 LTS.
- venv Python 3.13.17, NumPy 2.5.5, Pillow 13.0.0, SciPy 1.18.1.
- The client harnesses as built (`arena_view.exe`, `asset_npc.exe`, `asset_bone.exe`).

Nothing was uploaded. No paid API, no image generation, no rented GPU.

## Documents and code (all in `studies/tools-rig-motion/`)

| file | what |
|---|---|
| `HUMANOID-MOTION.md` | the empirical study: walk and attack expressiveness of Sol 12821, Akkha 11789, Vardorvis 12223 and Branda 12596 against Kaelith v2, and the UNTESTED rules drawn from it |
| `RIG-MOTION-GUIDE.md` | copy-paste Stage 4 guide for an Astra author (pipeline, library, defaults, traps) |
| `study_humanoid.py` | the study's measurements (virtual joints from vertex regions; classic and weighted alike) -> `data/humanoid-*.json`, `data/humanoid-table.txt` |
| `rig_motion.py` | the library. Curves without bpy: `Track`, `anticipate_snap_settle`, `spring`, `lag`, `loop_check`, `Foot`, `ground_speed`. In Blender: `Motion` and `humanoid_walk` / `_idle` / `_attack` / `_death` |
| `make_template.py` | the research-rig3 template (run unmodified) with a bold test halberd and buckler |
| `anim_proof.py` | the five proof sequences authored with rig_motion |
| `build_fig.sh`, `proof.sh` | figure -> weights -> sequences -> export -> pack -> foot slip -> by-id -> checks |
| `checks.py` | walkdeathcheck, motioncheck, the M8 gate and the study, run on our packed NPC with every write redirected here |
| `pack_compare.py` | the Fortis pack beside Sol and Akkha (research-boss-motion-v2 `inscene_compare.py` and `verify.py`, read only) |
| `rmlib.py` | the redirection layer: bmlib / wdlib / inscene write folders pointed into this folder |
| `bl_run.py`, `bone_names.py`, `residual_probe.py`, `dump_frames.py`, `sheet.py`, `strips.py` | helpers |
| `logs/` | every run's output quoted below |
| `data/` | study JSON, the checker outputs (`check-wd.*`, `check-motion.*`, `check-m8.json`) |

Renders are in `render/tools-rig-motion-proof/`: `pack/` (the Fortis pack), `byid/` (by-id grids) and the contact
strips (section 4).

## 1. The study (numbers in HUMANOID-MOTION.md)

Kaelith v2's walk differs from all four real walks in five measured ways:
1. **Feet that never roll.** Ankle pitch 1.0 / 1.5 deg; real 29-74.
2. **A chest locked to the pelvis.** Relative twist 1.2 deg, correlation 0.99; real 10-55 deg.
3. **No pelvis roll** (0.5 deg; real 5-43) **and no chest pitch** (0.08 deg; real 2.6-57).
4. **A pure-sine bounce** (share 0.97 at two a loop; real 0.54-0.68).
5. **A small stance knee dip** (6-9 deg; Sol, Akkha and Vardorvis 19-33).

Two points correct the brief:
- **Counter-rotation in the absolute sense is real only on Branda.** Sol, Akkha and Vardorvis turn the chest WITH the
  pelvis, by less and 5-7 cycles late. The measured cure is a relative twist with a lag.
- **Sol's and Akkha's weapons barely move in their walks** (tip 3-5 % H).

Kaelith's attacks:
- **Its blows snap in 3 cycles.** Sol's take 6-12.
- **Its Cleave stops dead** (follow-through 1.2 % H) **with every region at its extreme within 7 cycles.** That is the
  tightest of 21 attacks measured.
- **It winds its weight back only 4-5 % H.** Sol's big attacks wind back 10-35 % H.

These are my reading of the owner's [quoted words withheld]. That reading is UNTESTED.

## 2. The library

`rig_motion.Motion` subclasses `rig_pose3.Anim3` and bakes EVERY cycle (one key a cycle) from Python drive functions:
- body turns are applied parents first;
- legs are planted with rig_pose3's exact two-bone IK;
- the arms have a two-bone IK of their own, with hand targets in the chest's frame;
- the held prop is aimed by its shaft and blade edge;
- props are clamped above the floor;
- a dropped prop falls, strikes and bounces;
- a planted foot can be released without a pop;
- the Euler pole is guarded (see the traps).

The four sequence builders encode the study's defaults. The curve layer (`Track` with monotone / Catmull-Rom / flat
cubic Hermite, `spring`, `lag`, `loop_check`, `Foot` with heel-strike / toe-off roll about the sole's lowest point)
imports without Blender.

## 3. End-to-end proof (all numbers from `logs/`)

The proof figure is the research-rig3 30-bone template (unmodified script) with a 300-unit halberd (crescent axe
blade, back spike, spear point) and a 42-radius buckler:
- `make_template.py`: 1,431 vertices, 2,605 faces, 18 colours, height 337 model units.
- `rig_weights3`: 0 vertices by nearest, sums not 255: 0.

Packed at NPC scale 240 (H 714 after scale; Kaelith v2 is 635), size 3. Ids: NPC 16440, model 62640, base 12750,
sequences 21240-21244, groups 3140-3144, all checked free by rigpack.

| sequence | cycles | what |
|---|---|---|
| stand 21240 | 90 loop | guard, two breaths, a slow weight shift, halberd aim on an ellipse (never still), buckler a cycle behind the chest |
| walk 21241 | 60 loop | two steps at the client's ground speed for scale 240; heel strike 18 deg / toe-off 26 deg; pelvis drop 4.5 % H, sway, yaw, roll; chest twisted 20 deg against the pelvis 3 cycles late; head stabilised; buckler swing; halberd on a spring |
| melee 21242 | 60 | diagonal cleave, both feet IK-planted. Coil 0-14 (weight back 22 units, chest and pelvis turned right), creep 14-18, snap 18-26 through 3 arm keys, follow to 30, impact hold to 38, recoil and settle to 60 |
| special 21243 | 90 | overhead slam with a step: rise 0-14, step forward 20-32, creep 30-36, slam 36-44, overshoot 47, impact hold to 62, step back 66-80, recover |
| death 21244 | 150 | struck, stumble step, two lurches, knee buckle, kneel plateau, halberd released (falls 40-56, one bounce), prone collapse over the planted feet, feet released at 80, bounce, settle, 57-cycle hold; ground fit built twice |

| check | result |
|---|---|
| leg and arm IK gaps (every cycle, `logs/fig-anim.log`) | 0.00 units in all five sequences |
| export decompose residuals (`logs/residuals.log`) | stand 7.3e-6, walk 2.3e-5, melee 2.7e-5, special 8.7e-5, death 8.7e-5: **all < 1e-4** |
| pack (`logs/pack.log`) | read back OK |
| **by id** (`logs/byid.log`) | **0 of 28,925,922 figure pixels differ** (900 cells, 81 M pixels, two views, every cycle of all 5 sequences) |
| walk foot slip, `hb/foot_slip.py` at scale 240 (`logs/foot_slip.log`) | **0.00 and 0.15 world units a cycle** (target <= 0.25; template 0.02-0.22; Sol's own 1.0-1.5) |
| walkdeathcheck (`data/check-wd.txt`) | **0 FAIL** |
| M8 gate (`data/check-m8.json`) | **0 flags** (with the special's "planted" line scoped out: see limit 3) |
| motioncheck (`data/check-motion.txt`) | 6 measures outside every real sequence; listed in section 5 |
| Fortis pack, `verify.py` (`logs/pack-verify.log`, `render/.../pack/verify.json`) | **ALL HARD CHECKS PASS**. 12 WebPs ok, 0 corrupted frames. Composite = one run: 0 px on all 8 films at 3 cycles each. Determinism byte-identical. Detail board: 15 panels equal their sources; drawn heights 704 / 727 / 699 px (spread 3.9 %) |

Idle (walkdeathcheck idle lines, weighted):
- outline break front 0.29 and profile 0.25 (brief: profile <= 0.25);
- weapon tip still on 0 of 90 frames;
- tip step CV 0.19, speed unevenness 0.11, feet drift 0.12 % H.

Walk:
- ground contact 0.55, stance wobble 0.9 % H, stride / travel 1.40, slide x1.00;
- bounce share at 2 per loop 0.75, tip wobble 0.00.

Death:
- final top 24.85 % H (gate 25: narrow);
- stagger 2.08 % H a cycle, 2 drop stages, body bend 13.7 % H;
- trunk 0.10 % H above the floor, final hold 57 cycles.

M8 values (`data/check-m8.json`):

| | peak %H/c | pose %H | reach %H | break 512 | 80 ms change | active | hold % |
|---|---:|---:|---:|---:|---:|---:|---:|
| melee | 6.35 | 21.2 | 77.6 | 0.67 | 0.35 | 0.95 | 32 |
| special | 6.9 | 23.6 | 69.2 | 0.73 | 0.29 | 0.97 | 42 |

- Attack separation: 0.57 (yaw 192) / 0.79 (yaw 512).
- Idle: snap 1.37, active 0.45, 80 ms change 0.10.
- Joint-step lines: n/a on a weighted rig.
- **The M8 "stagger" line passes only formally.** By motioncheck's regions, the melee's torso, arms, legs, head, props
  and cloth reach their extremes on cycles 29-32, and the special's on 47-48. The line asks only for more than one
  distinct cycle. See limit 6a.

## 4. Fortis pack and what I saw

`render/tools-rig-motion-proof/` holds four groups of files.

**The Fortis pack, `pack/`.** Ours beside Sol Heredit 12821 (`*-vs-real.webp`) and Akkha 11789 (`*-real-akkha.webp`):
- `turntable-inscene-1x/2x[-akkha].webp`;
- `detail-crops-3x.png`;
- `idle`, `walk`, `attack` and `death` films;
- `manifest.json` and `verify.json`.

**Contact strips** taken from the films by client cycle: `strip-walk.png`, `strip-melee.png`, `strip-special.png`,
`strip-death.png`.

**`author-sheet-walk-melee.png`**: Blender orthographic, flat-shaded, side and front. A working picture, NOT the client.

**`byid/`**: the client's by-id grids for all five sequences at two views.

I looked at the strips, at crops of our side of the walk, attack and death films at 2x, at the detail board and at the
author sheet. What reads, and what does not:

- **Walk: the counter-twist reads.** In the 2x front view the shoulders visibly swap their twist between the two heel
  contacts (cycles 0 and 30). The swing foot lifts and the legs alternate cleanly; the halberd tilts a little behind
  the hand.
- **Walk: the figure looks crouched and hunched.** The knees never straighten and the chest leans forward. It reads
  more as a stalk than a stride. The numbers agree:
  - knee flex at contact is ~45 deg on our ring measure (Sol 14-20; absolute angles are biased, but the stance dip is
    the honest number);
  - **the stance dip is 9.6 deg against Sol and Akkha's 19-33**: the weight-absorption dip is weaker than the real
    walks.
- **Walk side view: the buckler hides the legs.** At 42 units across, the buckler covers the hips and thighs, so the
  knee dip and heel roll are mostly hidden there. This is the test figure's problem, not the library's. A real boss
  should carry its shield higher in the walk.
- **Melee: a large, curved, readable arc, but only at the strike.**
  - The author sheet shows it clearly. The halberd is raised behind the right shoulder (cycles 14-18 of 60), passes
    over the top (20-22), goes level forward (24) and lands low at the front-left (26-38). Its tip path / chord is 3.2.
  - **At the played camera the halberd is visible only at the snap (21-24) and in the recovery.** During the coil it
    is behind the body. During the impact hold the blade lies low behind the body's outline and nearly vanishes.
  - The coil and the hold do not carry the silhouette the way Sol's levelled spear does. A wind-up that stays to the
    side of the body (or a camera-facing edge) would read better. I did not try one.
- **Special (slam with a step): reads at 40-42 and no later.**
  - At cycles 40-42 the halberd is high overhead, then driven straight down in front of the boss.
  - The wind-up behind the head (14-36) is again almost hidden from the front.
  - After the strike the blade sits small at the low front.
  - The tip peaks at 79 % H a cycle: faster than any real attack measured (max 58). At 1x the strike may look like a
    jump cut. **This is my main doubt about the special.**
- **Death reads as four stages.** Struck, a stumbling step, two lurches, a drop to the knees, a pause, the halberd
  falling (clear of the floor) and landing ahead, the topple forward, a bounce, and a still prone body.
- **Death: a one-cycle pop at the very end.** On the last cycle of the death (cycle 159 of the films, sequence frame
  149) our boss is drawn in its STAND pose for one cycle before it is removed at 160. Kaelith v2's classic death in its
  own pack holds its last pose through cycle 159, so this is specific to our weighted sequence under this harness.
  - **Cause not established.** The likely cause is that the client's clock for a keyframe sequence runs one cycle
    ahead of the harness's removal cycle; I did not confirm it.
  - It matters in game only if the NPC outlives its death sequence. Not fixed.
- **Detail board.** It is now height-matched. Our torso, back and profile panels are correct. **Our head and
  weapon windows are misplaced**: the head window catches the axe blade and the weapon window catches the head.
  Akkha's head window is also clipped, so the tool's window rule is imprecise for weighted rigs. Use the other rows.
- **The figure.** Next to Sol and Akkha the template is plainly a test object: tubes, flat gold, no face. Judge the
  motion, not the model.

## 5. Honest limits and what is still wrong

1. **No owner verdict on anything.** Every gate passed here was written from real bosses by earlier studies (partly
   after measuring Arm B). Passing them does not make the motion good.
2. **Study method.** Virtual joints from vertex regions are approximations:
   - absolute knee angles are biased by plates;
   - Branda's legs are a robe; Vardorvis is not an upright humanoid;
   - cloth in the pelvis band adds noise;
   - Akkha's ranged and magic share one keyframe file, so two of its four attacks are the same data.
   It is a sample of four real bosses.
3. **M8 "planted" on the special is scoped out, not passed.**
   - M8's own table limits [quoted words withheld] to [quoted words withheld]. Kaelith v2's gate applied it to every
     attack because its attacks were planted.
   - Our special steps on purpose (`steps=`), so its foot drift is 7.9 % H, which is the step. I report it as n/a, not
     as passing.
   - The melee has both feet IK-planted: worst drift 1.28 % H, which comes from the right shin's low vertices as the
     knee bends; the feet themselves are 0.0003 % H.
4. **motioncheck: 6 measures outside every real sequence.**
   - stand furthest pose 1.1 % H (real 1.4-10.7: the idle is quieter than any real one);
   - walk 1x outline-change snap 1.3 (real 1.7-4.4: very even);
   - melee body share moving 0.95 (real 0.97-1.00: planted feet do not move);
   - melee and special foot drift 0.0 / 1.8 % H (below every real attack, all of which move their feet);
   - death 1x outline break 0.96 (at the real maximum).
   42 more are outside the real middle half (`data/check-motion.txt`). These are descriptions, not gates.
5. **The walk's knee dip is weaker than real** (9.6 deg against 19-33). The pelvis's lowest point comes at 0.10 of the
   step, not the 0.18 asked: the drop is shaped by the bob track, but the leg geometry shifts it. More drop at that
   phase without the leg locking at contact needs more work.
6. **Tip speed.** Melee 52 and special 79 % H a cycle against a real maximum of 58. The halberd is long: 465 world units
   from hand to tip at scale 240.
6a. **The attacks still peak together.**
    - By motioncheck's regions, every region reaches its farthest point within 3 cycles on the melee and within 1
        cycle on the special. M7 asks the weapon 3-9 cycles after the torso and trailing parts 6-18.
    - My study's measure (other regions, plus the tip and the off hand) gives 19 and 30 cycles.
    - The follow-through delays I gave (head 2, chest 1, clavicles 1, cape 3-7, blade 1, off hand 2) are too small to
        separate where the regions' extremes land. The body's big moves (pelvis, chest) and the arm IK all key on the
        same beats.
    - This is the same [quoted words withheld] pattern I diagnosed in Kaelith's Cleave (7 cycles), only partly cured. **It is the
        first thing to fix:** larger delays (weapon 4-6, head 4, cape 8-14) or offset beat keys per region.
7. **Follow-through of the tip past the snap is ~0** on the melee. The floor clamp stops the blade at the floor (4
   clamps, up to 20 deg). The follow-through is in the body (staggered region extremes over 19 cycles), not the tip.
8. **Death top 24.85 % H against a gate of 25.** The template's prone trunk with pauldrons is ~24.5 % H on its own.
   After the drape the cape still sinks 18 units into the floor, and the toes sink 9 units. The floor hides both in
   game, but a cape-floor contact rule would be better.
9. **The pole guard and floor clamps change the authored pose slightly.**
   - Pole guard: under 1 deg, 1 nudge in the melee (forearm_L, cycle 59); without it the melee's residual was 8.8e-3.
   - Prop clamps: special 27 cycles, up to 60 deg; death 10 cycles (buckler, up to 75 deg).
   A 60-75 deg clamp is a big correction that the author should have avoided with a better pose.
10. **The proof is one figure.** rig_motion has not been tried on a real boss mesh or on Kaelith v3. The `Humanoid`
    names map makes it possible but untried.
11. **Departures from the brief and the tools' defaults:**
    - inscene_compare's gap between bosses is widened from 3 to 5 tiles in my wrapper, because our halberd's cut
      overlapped Sol's screen box ([quoted words withheld]; the tool stops there);
    - size and height are supplied for our packed spec (the tool has none for `packed:`);
    - the detail board was re-made once with the stand pose's height (632 -> 714) after verify failed it at 17 %
      spread, and merged into the same manifest;
    - all films were rendered after the last motion change.
    - The idle's profile break is exactly 0.25 and the front break 0.29: the brief asked for a profile break <= 0.25.
12. **Read-only folders.** No file in `tools/`, `research-rig3/`, `research-boss-motion/`, `research-boss-motion-v2/`,
    `research-jagex-craft/`, `boss-eclipse-archon-b-v2/` or `research-skeleton/` is newer than this study's first file
    (checked with `find -newer`).
    - The `research-jagex-craft` directory's own timestamp changed once during a pack render. A temporary entry was
      created and removed there by the imported renderer; nothing in it persists.
    - Kaelith v2's existing packed cache was READ (its digest folder already existed, so nothing was packed).
13. **Private and large.** `work/arena-frames/` is 3.4 GB of rendered cycles: a private cache, safe to delete, and it
    makes a re-compose fast. `work/` (223 MB without it) holds the figure, exports, the packed cache copy and the
    merged-mesh dumps. All are cache-derived and stay on this machine.

## 6. Reproduce

```sh
cd {ROOT}/studies/tools-rig-motion
P="{PYTHON} -I -B"
$P study_humanoid.py                  # the real bosses + Kaelith v2 (-> data/humanoid-*.json, humanoid-table.txt)
sh proof.sh fig byid                  # figure, weights, sequences, export, pack, foot slip, by-id, walkdeathcheck
$P checks.py all                      # walkdeathcheck, motioncheck, M8, study on our NPC
$P pack_compare.py render ; $P pack_compare.py detail ; $P pack_compare.py verify
$P strips.py ../../render/tools-rig-motion-proof/pack ../../render/tools-rig-motion-proof/strip-walk.png walk-vs-real-akkha.webp:0,8,15,22,30,38,45,52:full --scale 0.42
```
