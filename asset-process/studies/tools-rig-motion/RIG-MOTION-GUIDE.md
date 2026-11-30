# RIG-MOTION-GUIDE: rig and animate a weighted humanoid boss with research-rig3 + rig_motion.py (Stage 4)

For an Astra author making a boss like a Kaelith v3. 2026-11-28. **Every authoring rule here is UNTESTED: no owner
verdict.** The mechanics are proven on the research-rig3 template (REPORT.md). The craft defaults come from
`HUMANOID-MOTION.md`. Read that, `research-rig3/WEIGHTED-BOSS-GUIDE.md` and
`research-boss-motion-v2/WALK-DEATH-RULES.md` first. The owner's judgment of the moving render is the only acceptance.

`P` = `{PYTHON} -I -B`
`BL` = `"{BLENDER}" -b --python-exit-code 1`
Run from `studies/tools-rig-motion/`. Never edit `research-rig3/` or `research-boss-motion*/`. Import them, or run them
through `bl_run.py` (no bytecode written next to them).

## 1. Pipeline (copy, paste, replace NAME, SCALE and the ids)

```sh
# 1. mesh on the template armature, every vertex in its bone's vertex group (research-rig3 WEIGHTED-BOSS-GUIDE 1-3)
$BL -P make_template.py -- work/NAME/mesh.blend           # or your own mesh with the template's 30 bone names
# 2. weights (rings, hinges), the research-rig3 tool run unmodified
$BL work/NAME/mesh.blend -P bl_run.py -- ../research-rig3/rig_weights3.py work/NAME/weighted.blend --method groups --rings medium --blend 0 --snap 0 --floor 0.06 --parts ../research-rig3/template/template.parts.json
# 3. sequences with rig_motion (copy anim_proof.py; author for the NPC scale you will pack at)
$BL -P anim_NAME.py -- work/NAME/weighted.blend work/NAME/boss.blend work/NAME/anim-report.json --scale SCALE
#    read the printed lines: leg IK gap 0, arm gap 0, no [quoted words withheld], walk seam ~1, prop clamps few
# 4. game files; every residual must be < 1e-4
$BL work/NAME/boss.blend -P bl_run.py -- ../research-rig3/rig_export.py work/NAME/export --base-id BASE
# 5. private packed cache + by-id proof (0 differing) + foot slip (<= 0.25 world units a cycle)
$P ../research-rig3/rigpack.py work/NAME/export work/NAME/cache-packed NAME.pack.json
$P ../research-rig3/rig_byid.py work/NAME/cache-packed work/NAME/export work/NAME/boss.npcdef
$P ../research-rig3/hb/foot_slip.py work/NAME/export/base_BASE.dat work/NAME/export/anim_walk.dat FOOT_L_INDEX,FOOT_R_INDEX SCALE
# 6. checkers (copy checks.py: set PACKED, pack.json, SEQ, regions) and the Fortis pack beside Sol and Akkha
$P checks.py all            # walkdeathcheck (target 0 FAIL), motioncheck, M8 gate (target 0 flags), study_humanoid
$P pack_compare.py render ; $P pack_compare.py verify       # ALL HARD CHECKS PASS
```

`proof.sh` runs steps 3-6 on the template. Bone indices come from `bone_names.py` (`work/NAME/bones.json`).

## 2. The library in one screen

```python
import rig_motion as RMo
rig = RMo.load(BLEND); H = RMo.Humanoid(rig)          # template bone names; Humanoid(rig, names={...}) for your own
HT = RMo.figure_height(rig); SCALE = 240               # author the walk for the scale you pack at
RMo.humanoid_idle(rig, H, 'stand', 90, height=HT, scale=SCALE)          # loops
RMo.humanoid_walk(rig, H, 'walk', 60, scale=SCALE, height=HT)           # loops; no foot slip at SCALE
RMo.humanoid_attack(rig, H, 'melee', 60, BEATS, delays=DL, height=HT, scale=SCALE)               # feet IK-planted
RMo.humanoid_attack(rig, H, 'special', 90, BEATS2, delays=DL, steps={'L': [(20, 32, (0, -30, 0)), (66, 80, (0, 30, 0))]}, ...)   # a stepping attack
RMo.humanoid_death(rig, H, 'death', 150, height=HT, scale=SCALE)        # 4 beats, halberd drop, ground fit
RMo.save(OUT)
```

- Every sequence is baked ONE KEY A CYCLE (20 ms) from Python functions. Nothing is held unless you hold it, and
  there is no integer-step stutter.
- Turns are rig_pose's: `(bone, 'X'|'Y'|'Z', deg)` about the armature axes through the joint (+X leans an upright part
  forward), and `(bone, 'MOVE', (dx, dy, dz))` in game units with y BACK.
- **Arms are IK** with the hand target in the CHEST's frame: `pos` is the offset of the hand from its bind position,
  so a body twist carries the weapon. `aim` is the direction of the held prop's shaft. `edge` is where its +z (blade)
  side faces. Make the edge face the direction of the cut.
- Lower level: `Motion(rig, H, name, L, loop=, scale=)` with `.drive(fn)`, `.arm(side, fn)`, `.plant(foot, path, keep=)`,
  `.drop(bone, t0, t1, where, yaw)`, `.floor_clamp(bone)`, `.release(foot, at)`, `.build()`.
- Curves: `Track(keys, loop=, mode='mono'|'cr'|'flat')`, `anticipate_snap_settle`, `spring`, `lag`, `loop_check`,
  `Foot` (a walking foot with heel-strike / toe-off roll), `ground_speed(scale)`. These import WITHOUT Blender: test
  your curves in the venv.
- Built-in guards: the floor clamp turns the hand until the weapon clears the floor. The pole guard turns a bone by
  under a degree when it lands on the keyframe format's Euler pole, which otherwise gives an export residual of ~1e-2.
  The build prints every cycle with an IK gap over 1 unit.

## 3. Craft defaults (UNTESTED; real numbers in HUMANOID-MOTION.md)

**Walk** (`humanoid_walk` defaults):
- Feet planted 60 % of the loop at the client's ground speed: 4.27 x 128 / SCALE model units a cycle.
- Heel strike 18 deg toe up, toe-off 26 deg about the ball. The ankle is raised by the depth the rolled sole would sink.
- Pelvis drop 4.5 % H, lowest just after heel contact, highest before the next. Not a sine.
- Sway 2.2 % H toward the stance leg. Pelvis yaw 16 deg and roll 5 deg.
- Chest twisted 20 deg against the pelvis, 3 cycles late, shared over spine1 / spine2 / chest.
- Chest pitch 4 deg twice a loop. The head keeps 0.65 of the chest's turn.
- Buckler hand swings 22 units opposed to its leg. The weapon hand swings 6 units, and the weapon's aim follows it 3
  cycles late through a spring.
- **Kaelith v2 measured 1 deg of ankle roll and 1 deg of chest-pelvis twist. Those two are where to start.**

**Attack** (beats): guard -> anticipation (weight BACK 8-20 % H onto the rear foot, chest and pelvis coiled the
other way) -> coil held 3-5 cycles that still creeps (x1.06) -> SNAP of 6-8 cycles (not 3: Kaelith's 3-cycle blows read
as a pop) -> impact with overshoot -> impact hold -> recoil and settle back to the guard.
- Give the weapon 3+ keys along the cut (`arm_mode='cr'`) for a curved arc. Aim for path / chord 1.5-3.5.
- `delays`: the proof used head 2, neck 1, chest 1, spine2 0.5, clavicles 1, cape 3/5/7, tabard 2/4, `R_aim` 1 (the
  blade trails the hand) and `L` 2 (the off hand trails). **That was too little.** motioncheck's regions still reached
  their extremes within 3 cycles on the melee and 1 on the special (REPORT.md limit 6a). Try weapon 4-6, head 4, cape
  8-14, or key the regions' beats at different cycles, and check the extremes with `checks.py m8` (values ->
  extremes).
- Keep the 1x outline break at the snap >= 0.5 at yaw 192 and 512 (`study_humanoid.py` prints it).

**Death:** struck -> stumble step -> two lurches (body speed > 1 % H a cycle) -> knee buckle onto the knees (the
plateau is the second drop stage) -> weapon `drop` (falls, never through the floor, one bounce) -> prone over the
planted feet -> feet `release`d with no pop -> impact bounce -> settle -> hold of 50+ cycles. `ground_fit` builds
twice so the trunk lies on the floor.

## 4. Traps found while building the proof

- **Reach.** A hand or foot target beyond the limb's length silently straightens the limb, and the build prints the
  IK gap. Check it with the shoulder at (+-40, 0, 252) and arm length ~112 on the template: chest-frame `pos` must stay
  within that.
- **In a prone pose the chest's frame is rotated.** Chest "forward" (-y) points at the FLOOR. Hand targets there need
  y near 0.
- **Loop arrays** must hold exactly L samples and be indexed t % L. L + 1 samples gives a seam (we measured it).
- **Foot roll about the ankle** sinks the heel into the floor, and walkdeathcheck then fails ground contact (we hit
  0.13). Use `Foot(sole=...)`: `humanoid_walk` reads the sole from the mesh.
- **Never let an attack's weapon tip run faster than ~50 % H a cycle** for a long weapon. Our slam is 79: see REPORT.md.
- **Death "top <= 25 % H"** is met only narrowly by the template (24.85 %). A cape or pauldron sticking up decides it;
  drape the cape.
