# R5 report: Endgame weapons and off-hands deepening, and the Caldera bow rear-fire diagnosis

Heavy Research Track R5, 2026-11-28. Research only. **The root cause, the fix copy and every rule are UNTESTED** until
the owner judges them. Private cache-derived material stays in this folder and in `render/research-r5-weapons-deep/`.
It is not committed and not uploaded. Nothing outside these two folders was edited.

## Part A: why Caldera's fire looks off from behind (board 01)

**Root cause.** In bind pose, the Caldera Ash-Wing Bow is **rolled 37.8° about its own long axis**.

- **Real bows.** Every real bow keeps its tips and belly in the vertical plane through the hand, x ≈ −31: Twisted bow
  tips at x −31.0, Bowfa −29.3, Venator −29.0.
- **Caldera.** Its tips sit 12.9 u outboard (x −43.9, y +16.6 above the grip) and its string sits 19–21 u outboard
  (x −52..−49, y 114–122).
- **What the client does with it.** In Fire 426 the client turns that plane sideways, so the bow is not
  facing-and-drawn like the real ones:
  - Grip bulge pointing away from the archer, cos over frames 0–9: Caldera **+0.03..+0.27**; Twisted bow
    +0.67..+0.83, Bowfa +0.70..+0.86, Venator +0.61..+0.80.
  - String pointing toward the archer: Caldera **−0.06..+0.18**. The string runs beside the bow, 29 u from the grip
    line.
  - Thin-axis alignment with x: 0.88. All 16 real items are 0.97–1.00.
- **What the owner sees from behind.** From the rear three-quarter clip the string appears on the target side and
  the limbs bow back toward the archer. Board 01 shows this at frames 3, 4, 5 and 7; Twisted bow and Bowfa show the
  opposite.
- **Not the cause.** It is not a hand, label or axis error. Labels are 50/29, as on Twisted bow. The long axis is
  level front-back, the grip station is 0.50, and the hand distance is 6.3 u. Caldera follows hand 27 like Twisted bow
  frame for frame: grip positions agree within about 3 u in every frame of `data/autopsy-before.json`.
- **Why it happened.** An in-plane string passes through the bow forearm. The roll-only copy has string crossings in
  walk, run and fire: 24, 26 and 46 faces. Rolling the bow cleared the crossing gate and turned the bow sideways.
  Weaponcheck checks the long axis only, so every gate passed.

**Minimal surgical fix (copy only).** `models/caldera-r5fix-male-worn.bin`, SHA-256
`7e57a3a8560cfbd9024575971b76f75ba40bf1bb8a2b0cc63f61aec8f5ea9052`.
1. Roll the whole worn model −37.8° about the grip line (x −31, y 96.5, along z).
2. Move only the string's 8 end-ring vertices 9 u outward (−x).

Faces, colours, labels and priorities are unchanged; the largest vertex move is in `data/fix-final.json`.

**Results:**
- **Draw geometry.** Bulge cos +0.63..+0.80 and string cos +0.44..+0.64. The thin axis is +x at 0.99. The edge leads
  the draw at 0.81 versus flat 0.22 (Twisted bow 0.71/0.18).
- **Weaponcheck.** `--class bow` against the unchanged ground form gives VERDICT PASS (`data/weaponcheck-after.txt`).
- **Crossings.** Zero strict crossings in stand 808, walk 819, run 824 and Fire 426 frames 1–9. **Fire frame 0
  still has 8 string triangles grazing the upper arm** (an 80 ms hold); none is visible in the board 01 frame 0 cells.

**What I saw on board 01.**
- **Rear three-quarter (the owner's clip).** The fixed copy's limbs bulge toward the target with the string on the
  archer side, matching Twisted bow and Bowfa.
- **Directly behind.** The bow now reads closer to edge-on, as the real bows do.
- **Front three-quarter (the views the owner liked).** Nearly unchanged.
- **At 1×, rear three-quarter frame 4.** It reads as a bow seen from behind, not a reversed one.

**Still worse than the real bows.** Caldera stays much thicker: its limbs are 37–49 × 12–14 u where Twisted bow's are
13–18 × 5–6. The end-on bind panel shows the spur fins still hanging lateral-down. From directly behind it is a broad
dark wedge, not Twisted bow's thin line.

**Not done or not checked:**
- the female copy (apply the same transform before the +[3, 5, 0] offset);
- a live server equip;
- animated WebPs of the fix;
- weaponcheck has no `bind.thin_axis_x` or bulge test yet; both are proposed in WEAPONS-ANATOMY-V2 section 1.

## Part B: teardown (boards 02 and 03, WEAPONS-ANATOMY-V2.md)

I dissected 16 real items and Caldera in Blender:
- flat faces plus wire;
- UNLIT raw packed HSL;
- coplanar panels;
- same-colour regions;
- exploded shells;
- the outer-face height map for shields;
- sections at 9 stations.

Each item was also shown by the client: 3× and 1× standing, the real attack at front three-quarter, directly behind
and rear three-quarter, and block for the shields. The main findings, all UNTESTED:

1. **Orientation rule.** Every real item's thin axis is ±x at 0.97–1.00. Blades point −z with their flats on ±x,
   bows keep their tips in the hand plane and shield faces look +x. In each item's real attack the edge leads (EDGE
   0.59–0.81 versus flat 0.13–0.36), except the Shadow's flat-first cast and Fang's stab-slash. In block 1156 the
   shield face turns to the front (cos up to +0.96).
2. **Colour economy.** Caldera is outside all 16 real items on four colour measures:
   - 31 colours (real 3–16);
   - top-5 same-colour regions cover 0.18 of its surface (real 0.27–0.98);
   - mean region 62 u² (real 66–1317);
   - L steps of 1 inside a material and a 12-colour gold family (real accent families 1–4; Elidinis has 8).

   Real ladders are coarse: Twisted bow 0 8 16 24 33 41 78 94, Maul 0 16 20 33, Bowfa 51 105. Colours per family,
   coplanar-panel size and colour-edges-on-folds do **not** separate Caldera from real items. Do not gate on them.
3. **Structure:**
   - **Blades** are 2–6 u thick slabs with 4–6 corner hulls; the Rapier is a round 2–4 u rod.
   - **2H** weapons are a constant 5–9 u haft with **one** width jump of 17–87 u into the head.
   - **Shadow** floats its head from 4 shells, with 48 glow faces at alpha 140 on priority 11.
   - **Bow limbs** are flat 4–6 u slabs with 0–3 breaks; Caldera has 9 breaks.
   - **Shields** have shallow domes (+2.0..+8.4 u), 2–4.7 u rims and painted, not carved, relief (p90 0.6–2.2 u).
     DFW's skull crest, 5.5 u, is the exception.

## What remains open
- **No owner verdict yet.** The fix copy is a proposal for Sitting judgment. I cannot say whether it makes the rear
  fire "good".
- **The fix only re-orients.** A Caldera that is thinner and more planar, nearer Twisted bow's 8 u, may matter as
  much. It needs a geometry revision, not a roll.
- **The string remedy is unproven.** The [quoted words withheld] option for O5 was not built or rendered.
- **The proposed checker lines are not added to weaponcheck.** They are `bind.thin_axis_x` (WARN below 0.97), the
  bow bulge cos (at least 0.6 in all 426 frames) and region concentration (top-5 at least 0.27).
- **The silhouette-break counter is noisy.** It works from sampled widths. Treat its counts as approximate (Twisted
  bow 3, all at the grip).
- **Unattributed thin axes.** Avernic and the Shadow carry thin axes I did not attribute to an animation reason.
- **Rejected candidates are left in the folder.** `models/` holds the Part A scan candidates: wrong-sign
  `roll+19/+38/19/38` and correct-sign `roll19n/38n/45n`. A removal was blocked by the safety check, so they are left
  and must not be used.

## Files and reproduction
Run each step in order. Use `{PYTHON} -I -B` for every step except the Blender
stage.
1. `autopsy.py` → `data/autopsy-before.json`
2. `fix.py` → roll scan, `data/fix-candidates.json`
3. `make_fix.py` → fix copy and `data/fix-final.json`
4. `board01.py`
5. `r5_measure.py` → `data/measure.json` and `*.npz`
6. `r5_pose.py` → `data/pose.json`
7. `board02.py`
8. `board03.py`. Boards 02 and 03 call Blender: `bl_r5.py` runs in Blender 5.2.2 LTS Workbench in background mode.

`posedump.py` reads posed meshes through `hd-original-astrolabe-pack/pose-lens.exe` (PACK_FIT_DIR hook, read-only).
Client pictures are drawn by `research-jagex-craft/craft_pose.exe` (`rlib.py`).

Versions: Python 3.13.17, NumPy 2.5.5, Pillow 13.0.0, SciPy 1.18.1, Blender 5.2.2 LTS, revision-239 cache.
