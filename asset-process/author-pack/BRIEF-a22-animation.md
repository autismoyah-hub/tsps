# Brief: Archive 22 Boss Skeletal Animation (`A22`, Raids IV v2)

> **Supersedes** `BRIEF-original-animation.md` for all bosses.
> **Method Standard:** `{ROOT}/author-pack/STANDARD-v2.md` (read first alongside `RULES.md` and `TSPS-BUDGET.md`).
> **Technical Playbook:** `{ROOT}/studies/research-a22-skeletal-anim/A22-ANIMATION-PLAYBOOK.md`.
> **Shared Tools (`{ROOT}/tools/`):** `a22lib.py`, `stretchcheck.py`, `motiondelta.py`, `tsps_budget.py`.
> **Ironclad Acceptance Rule:** Passing `stretchcheck.py` AND `motiondelta.py` means the animations are ready to show, NOT accepted. Write `gate X/4.0`, never `Strong`, until the owner grades the renders and video.

You are rigging and animating a Stage 3 `v2-HD` boss using **OSRS rev-239 Archive 22 Maya weighted skeletal animation** (`SkinnedExtended` `0xFFFD`, 50 FPS C1 cubic Hermite splines). Your target boss, Stage 3 mesh, encounter attack list, and real Jagex benchmarks (`Sol Heredit 12821`, `Yama 14176`, `Vardorvis 12223`) are in the task line.

---

## 1. Rig Architecture (`45–60` Maya Bones, Zero Black Ball Spheres!)

First-gen A22 prototypes (`27–33` bones) proved zero tearing (`1.0000×` rigid strain), but lacked secondary overlap and used crude dark spheres at elbows/shoulders. v2.0 upgrades the rig standard:

- **Bone Count: `45–60` bones** (pure-translation Archive 1 Maya rest matrices via `a22lib.build_maya_base` so local axes match Maya world axes: `+X` pitch forward, `+Y` yaw left, `-Z` lifts right arm overhead, `+Z` lifts left arm overhead):
  - **Core:** `root -> pelvis -> spine1 -> spine2 -> spine3 -> chest -> neck -> head -> jaw` (`4` spine bones + articulated jaw!).
  - **Arms & Hands:** `R/L_clavicle -> R/L_upperarm -> R/L_forearm -> R/L_hand` + **`2`-bone mitt hand/claw fingers** + `weapon` bone + **`off-hand IK target`** bone for two-handed grips.
  - **Legs:** `pelvis -> R/L_thigh -> R/L_shin -> R/L_foot -> R/L_toe` (`2`-bone leg IK target driven at ankle for exact `0.000 u` foot slip!).
  - **Secondary Plates & Cloth:** `4+` bones per cape/tabard/wing/banner chain, PLUS **one dedicated bone per secondary armor plate** (`R/L_pauldron`, `tassets`, `helm_crest` / `halo`).
- **Articulation & Joint Fillers:**
  - Honour the Stage 3 armor-plate boundaries and **recessed under-armour gousset/mail fillers** (`BRIEF-hd-boss.md` §3).
  - **FORBIDDEN:** Exposed black ball spheres at elbows/shoulders, or floating disconnected plates at rest from `front34`/`rear34`/`profile`.
- **Vertex Weights & Format Rules (`a22lib.py`):**
  - Every vertex weight list MUST sum to **exact `255`** (`a22lib.normalize_bone_weights` — `Model::skin` divides by `255.0` without renormalizing!).
  - Rigid plates & weapons: single-bone `[(bone, 255)]` (`1.0000×` strain). Record `rigid_vert_mask.npy`.
  - Soft cloth/capes/membranes: subdivide any edge `> 55 u` first, then assign smooth `2–4`-bone linear-ramp weights.
  - **Critical Rev-239 Euler Quirk:** ALWAYS use `a22lib.compose_rs` and `a22lib.decompose_compose_euler` (`R = R_y(ry) @ R_x(rx) @ R_z(rz)`). Never use standard XYZ/ZYX Euler decompositions!
  - **TSPS Budget Headroom:** Verify the weighted `<boss>_a22.bin` stays **`<= 60,000` bytes** via `tools/tsps_budget.py` (and fits sampled-animation vertex/frame limits in `TSPS-BUDGET.md` until TSPS's native skeletal channel lands).

---

## 2. Combat Choreography Rules (Weight, Readability & 2H Polearm IK)

Author one sequence per animation called by the encounter script (typically `idle`, `walk`, `melee`, `special_a`, `special_b`, `death` — NOT a rigid 5 if the encounter calls more!). All sequences share the exact same athletic combat guard pose (`idle[0] == attack[0] == attack[-1] == death[0]`).

1. **Two-Handed Polearm / Great-Weapon IK (MANDATORY):**
   - On ANY polearm, halberd, greatsword, or two-handed staff: **IK-lock the left hand onto the haft** through wind-up, strike, hit-stop, and follow-through.
   - **Diagonal or overhead strike arcs ONLY** — NEVER a level waist-height one-handed sweep!
   - Apply the **Polearm Counter-Rotation Rule**: counter-rotate `R_hand` + `weapon` by `+40°..+65°` (`+Z`) during overhead raises so the blade stays upright and gleaming inside the camera frame; assert 3D `(blade_tip, butt)` coordinates per frame in Python.
2. **Whole-Body Weight & Commitment (`body_disp_ratio >= 0.15 H`):**
   - Calibration proved **9/9 real Jagex attacks** (`Sol Heredit`, `Yama`, `Vardorvis`) move the boss's whole-body center of mass **`0.16–0.36 × H`**, while our stiff old Stage 4 and first-gen A22 humanoids only moved `0.04–0.14 × H`.
   - Drive every strike from the **feet, hips, and torso**: crouch/coil back on anticipation, step/lunge forward into the strike, twist pelvis -> chest -> shoulders -> weapon with overlapping lag on pauldrons, tassets, jaw, and cape!
3. **2-Game-Tick (`1.2 s` = `60` Client Ticks) Telegraph Rule:**
   - Every special attack's wind-up MUST break silhouette unmistakably (`idle_vs_windup_iou <= 0.48`) **within `<= 60` client ticks (`1.2 s`)** from the gameplay judging camera BEFORE the strike fires, because encounter mechanics time player reaction on it.
   - Distinct attacks must have unmistakably distinct silhouettes (`attack_pair_iou <= 0.47` across every pair — both at apex and ideally during wind-up!).
4. **Impact Hit-Stop & Death Collapse:**
   - Hold impact apex cleanly for **`2–6` client ticks** (`<= 5%` peak tip velocity, subtle weapon tremor allowed) before heavy recoil and recovery. Never `"snap"` out of wind-up on tick 1!
   - **Death (`loop_frames = 1`):** Stagger -> knee buckle -> backward/side 3/4 crash -> broad flat floor sprawl (**`death_sprawl_ratio >= 1.95×` hard gate, target `>= 2.50×`**, final height **`<= 40% H`**, `min_y >= 0.0 u`, weapon sliding flat beside gauntlet), holding the final fallen pose cleanly without snapping upright.
5. **Loop Opcodes (`seq.dat`):** `idle`/`walk` -> `loop_frames = T` (exact periodic wrap); one-shot attacks -> `loop_frames = -1`; `death` -> `loop_frames = 1`.

---

## 3. Dual Automated Hard Gates (BOTH Must Pass!)

Zero tearing alone is NOT enough (`Malakor A22` and `Sanguinor A22` passed `stretchcheck.py` while failing `motiondelta.py`). Both gates are mandatory:

### Gate A — `tools/stretchcheck.py` (Mesh Integrity & Zero Tearing)
```powershell
{PYTHON} -I -B {ROOT}/tools/stretchcheck.py ...
```
- Rigid armor/weapon edges: **`1.0000×`** (`0` edges `> 1.02×` / `> 1.12×`)
- Soft cloth/wing edges: **`0` edges `> 1.20×`** (`max_edge_strain <= 1.20×`)
- Inverted or collapsed faces: **`0`**
- Foot slip on planted stance frames: **`0.000 u`** (analytical 2-bone leg IK)
- Floor clearance: **`min_y >= 0.0 u`** across every frame of every sequence
- Blender `BVHTree.overlap` weapon-vs-body crossings: **`0`** outside the grip

### Gate B — `tools/motiondelta.py` (Empirically Calibrated Motion Readability)
During choreography iteration, run fast direct-file mode (`~2 s`):
```powershell
{PYTHON} -I -B {ROOT}/tools/motiondelta.py `
  --model <boss>_a22.bin --base base_<ID>.dat --rigid-mask rigid_vert_mask.npy `
  --anims idle:anim_idle.dat melee:anim_melee.dat special_a:anim_special_a.dat special_b:anim_special_b.dat death:anim_death.dat
```
**Before final showcase & hand-off, pack into a private rev-239 cache and run AUTHORITATIVE native `arena_view.exe` mode:**
```powershell
{PYTHON} -I -B {ROOT}/tools/motiondelta.py `
  --cache release-cache --npc <NPC_ID> --rigid-mask rigid_vert_mask.npy `
  --seqs idle=<ID>,melee=<ID>,special_a=<ID>,special_b=<ID>,death=<ID> --json motiondelta_metrics.json
```
Every row below MUST report **PASS** (exit code `0`):
- `idle_vs_apex_iou <= 0.48` (target `<= 0.40`)
- `idle_vs_windup_iou <= 0.48` on specials (`<= 0.52` on fast autos) within `<= 60` client ticks (`1.2 s`)
- `attack_pair_iou <= 0.47` (target `<= 0.40`) between EVERY pair of distinct attacks
- `weapon_tip_travel_ratio >= 2.80 H` (target `>= 3.20 H`)
- `body_disp_ratio >= 0.15 H` (whole-body commitment)
- `anticipation_frames >= 6` client ticks (`>= 120 ms`) AND `coil_depth >= 0.08 H`
- `hit_stop_frames >= 2` client ticks (`<= 5%` peak vel near impact)
- `death_sprawl_ratio >= 1.95×` (target `>= 2.50×`), `death_end_height_pct <= 40%`, `loop_frames == 1`

---

## 4. Native `1280×840` Showcase & Verification

Pack into a standalone private rev-239 cache via `a22lib.pack_a22_cache` (NEVER mutate the stock cache; verify byte-exact readback and `0` `arena_view.exe` `pending:` warnings). Remember `arena_view.exe` ticks once before drawing cycle `c`.

Render **TRUE NATIVE RESOLUTION (ZERO UPSCALING)**:
1. **Visual QA Contact Sheet (`qa-00-*.png`):** `front34`/`rear34`/`profile` guard pose + key windup/apex/hit-stop/sprawl beats. Inspect via `read_file` BEFORE rendering video.
2. **Comparison Board (`board-01-*.png`):** Key poses + high-focal articulation close-ups beside real rev-239 `Sol Heredit` (`12821`) / `Yama` (`14176`) / `Vardorvis` (`12223`), with `stretchcheck.py` + `motiondelta.py` metrics footer.
3. **Native `1280×840` Showcase Movie:** Real 1.0× speed (`25 fps` / `40 ms`, step = 2 ticks), synchronized side-by-side (`ours | real A22 boss`, or dual-angle + side-by-side clip), saved as BOTH **`H.264 .mp4`** (`libx264 -crf 14 -pix_fmt yuv420p -movflags +faststart`) AND lossless **`VP8L .webp`**. Visually inspect sampled frames via `read_file`.
4. **TSPS Real-Client Clip:** Once staged via TSPS sampled animation (or skeletal PR), capture one TSPS `vision_clip` of the same combat sequence for the owner sitting.

---

## 5. Report (`REPORT.md`)

State scripts, Blender/Python versions, bone count, `tsps_budget.py` packet bytes, full `stretchcheck.py` + `motiondelta.py` + BVH clip tables, paths to all native PNGs/MP4/WebP, what was NOT checked, and candid flaws worse than `Sol Heredit` / `Yama` / `Vardorvis`. NEVER claim `Strong` or accepted.
