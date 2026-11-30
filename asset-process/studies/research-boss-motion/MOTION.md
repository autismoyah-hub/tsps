# How Jagex animates end-game bosses: measured (revision 239)

Private to this machine: every number here is derived from the game cache. Research of 2026-11-28 for the Asset
Teacher (DECISIONS A-034), feeding Stage 4 (rigging and animation) of Track 1 (Kaelith, the Eclipse Archon, Arm A
and Arm B) and Track 2. Folder `{ROOT}/studies/research-boss-motion/`; boards in
`{ROOT}/render/research-boss-motion-boards/`. The playbook drawn from this file is `MOTION-RULES.md`
(all UNTESTED). How it was run: `REPORT.md`.

Units: a **cycle** is the client's 20 ms animation tick; a server tick is 600 ms = 30 cycles. **H** is the boss's
standing height (vertical extent of its stand pose after the NPC scale). Angles in stored units: 1 = 360/256 =
1.40625 degrees. "%H/c" = percent of H per cycle; x 0.5 = boss heights per second.

## 0. Method, definitions and what was checked

**Corpus.** Revision 239 cache (`research-animation/animlib.CACHE`), read only. Nine real bosses: six on classic
(label + frame-base) rigs, three on weighted (bone + keyframe) rigs. Four of our builds from their packed cache
copies (read only): Armillary sentinel (classic, skelc.py), Zodiac ray (weighted), Unsetting A and B (classic).
Sequence roles and ids come from the owner's TSPS server checkout (read only): `research-fights/measure/*.json` tell
lines (Nex, Nightmare, Tekton, Araxxor, Vorkath, Vardorvis), `royaltitans/Shared.RoyalTitans.js` (Branda: melee 11974,
row 11976, minions 11978, blast charge 11981, blast fire 11982, death 11992; 11990 is "inactive", not death),
`colosseum/SolHeredit.Colosseum.js` (spear 10883, grapple 10884, shield 10885, triple 10886/10887),
`toa/Akkha.TombsOfAmascut.js` (melee 9770, ranged 9772, magic 9774, detonation 9776; Akkha's death plays 9792),
`bosses/data/nightmare.json` (death 8612), `npc-combat-defs.json` for the rest.

**Posing.** Every displayed pose is computed here, not guessed:
- classic: `animlib.apply_frame` (integer port of the client's `deform.rs`) on the rest mesh that `asset_bone.exe merged`
  prints (the client's own model combine), plus face alpha from type-5 groups; then the definition's scale.
- weighted: `rigmath.channel_table` + `skin_fast` (float64 port of `skeletal.rs`), sampled at clock frame 0..count-1,
  as `animation_runtime.rs` does (count = cached range end - start; one cycle per frame).
- **Check (`bm_verify.py`, `data/verify.json`): 192 frames (4 frames each of 3-4 sequences per subject, all 13
  subjects): the posed, scaled bounding box equals the box the client harness (`asset_npc.exe draw`) prints for the
  same row on 191 frames, and differs by 1 unit on one Akkha frame (float rounding).**

### 0.1 Silhouettes against the client's own pictures

This folder's rasteriser (4x4 supersampled, pixel-centre rule) against `quality_npc.exe` faithful 1x pictures of
the same 192 frames, after the best shift of at most 2 px (the two differ by a 1-2 px horizontal centring):
IoU median 0.92, 10th centile 0.86, worst 0.80; painted pixel count ratio 0.99-1.15 per subject. Worst subjects:
Vardorvis (IoU 0.81-0.84: a 2-tile boss only ~45 px tall at 1x, where a 1-px edge is a large share), Unsetting B
(0.80-0.86: translucent veils, which the client blends and this mask counts whole). Silhouette measures here are
therefore good to about +-0.05 IoU in absolute terms; every comparison in this study is between masks drawn by the
same rasteriser, so relative measures (break, lag-4 change) are steadier than that.

**Camera.** "1x" = the faithful review preset of `tools-render-quality` (pitch 128, distance 984, focal 256,
aim 50; 33.3 px per tile at the target); "3x" = focal 768. Yaw 192 (the default three-quarter view) and yaw 512
(a quarter turn: side-on). Geometry below the floor is clamped to it (terrain hides it in game). Faces with
stored alpha 254 are not painted (the client does not paint them either). Animated alpha (fades) is reported as an
opacity curve, not cut out of the outline.

**Measures** (all in `bm_measure.py`):
- **H** = vertical extent of the stand's first pose after scale (body vertices: painted, opaque, not ground decal
  or VFX region). L = the largest extent of that pose (for flat or long creatures).
- **step(t)** = mean distance the body vertices move between the poses shown at cycle t-1 and t. A classic pose is
  HELD for its length, so a classic step is 0 inside a hold and the whole jump on the cycle the next frame appears.
- **speed v(t)** = step box-filtered over 4 cycles (80 ms), centred, in % of H per cycle (x 0.5 = heights per
  second). The same window for classic and weighted, so [quoted words withheld] and [quoted words withheld] compare.
  "tip" variants use the 95th-centile vertex instead of the mean.
- **snap** = peak v / median v over the sequence. (Peak / mean also stored.)
- **beats** (attacks): strike peak = the last speed peak within 80% of the highest that comes before 75% of the
  length (a wind-up is often as fast as the hit); strike = the cycles around it with v >= 0.5 of it; apex hold = a
  run with v < 0.25 of it ending at most 2 cycles before the strike; anticipation = everything before the hold (or
  the strike); recovery = everything after the strike. Shares are % of the sequence's cycles.
- **break** = 1 - min IoU(outline, stand's first outline), 1x. **lag-4 change** = 1 - mean IoU(outline at t,
  outline at t-4): how much the outline changes in 80 ms. **outline snap** = peak / median of the per-cycle
  outline change (pixels that flip / stand area), 80 ms window.
- **feet** = body vertices within 4% of H of the floor in the stand pose, grouped by label (classic) or heaviest
  bone (weighted); drift = largest horizontal distance a vertex reaches from its place in the sequence's first
  pose, median over the vertices of a part; a part is "planted" when drift and lift are under 2% of H.
- **regions** (head / torso / arms / legs / props / vfx / ground): `research-boss-anatomy/regions.json` rules
  (read only), which include the two Unsettings; Tekton's from its joint tree (`bmlib.EXTRA_REGIONS`); the sentinel
  and the ray by a height/width heuristic.
- **effective hold** = run lengths between cycles on which the shown pose changes (weighted bosses key every 2-3
  cycles, so they also "hold").

## 1. Q1 - Tick timing and the anatomy of an attack

### 1.1 Frame holds

- **Real classic sequences do not use one constant hold.** 36 of 43 classic sequences (84%) mix hold lengths; only
  7 are constant (Branda's melee and minion summons 5-5, Tekton's walk and two swings 3-3, Vorkath's stand and death
  4-4). The mix is narrow: over all 1,434 classic playback frames of the six classic bosses, holds are 4 cycles
  (683), 3 (348), 5 (176), 2 (140), 1 (40), 6 (33); 7 or more only 14 times (Branda's stand 6-7, a cast of Nex's,
  and deaths: Nex's death holds one pose for 36 cycles, Araxxor's 14, Branda's 10).
- Per attack the median hold is 3-4 cycles (60-80 ms); holds of 1-2 cycles appear inside the fast part of an attack
  (Nex melee 1-5, Branda row and blast 2-5, Nightmare 2-4).
- **Weighted bosses key every 2-3 cycles too.** Their keyframes step to the next key; the shown pose changes on
  only every 2nd-4th cycle (effective hold, attacks: Sol 3, Akkha 1-3, Vardorvis 1-4; stands 3-15). So the real cadence is "a new
  pose every 40-80 ms" whatever the rig.
- Stand loops: 60-120 cycles (1.2-2.4 s), median 90. Walk: 60-120, median 60 (1.2 s). Attacks: 30-330, median 90
  (1.8 s = 3 server ticks); the 9 classic boss melees are 60-90 cycles. Deaths: 60-270, median 150 (3 s).
  Every duration is in T1; most are whole server ticks (60, 90, 120, 150 = 2, 3, 4, 5 ticks).

### 1.2 The beats of a real attack (35 real attacks, T2)

| | anticipation | apex hold | strike | recovery | peak speed at |
|---|---|---|---|---|---|
| real, median (range) | 43% (0-87) | 1% (0-74) | 6% (2-27) | 46% (6-96) | 50% of the length (4-90) |
| real classic (24) | 43% | 1% | 6% | 47% | 50% |
| real weighted (11) | 48% | 0% | 4% | 46% | 54% |

Read in cycles for a typical 60-90-cycle real melee: **about 25-40 cycles of anticipation, the hit in one pose
change (the strike is 4 cycles in 26 of 35 attacks: 4 is the measuring window, i.e. a single jump), then about
the same 25-45 cycles of recovery.** The hit sits in the middle, not at the end.

- **A dead-still apex hold is the exception**, not the rule: 21 of 35 real attacks have an apex hold under 3% of
  their length. The telegraph is a SLOWING pose (speed 25-50% of the strike), not a freeze. The real attacks that
  do hold still: Branda's row special (74%: a long channel), Vorkath's breath (35%), Sol's grapple (37%), Nex's cast
  9188 (26%) and melee (16%), the Nightmare's ranged (20%), Vardorvis's strangle (17%). These are the attacks whose
  tell is a held stance while something else (projectile, ground marker) happens.
- **Wind-up as fast as the hit is common**: in 14 of 35 attacks a speed peak within 80% of the highest comes
  before the strike (Akkha's melee raises its spear as fast as it thrusts; Branda's melee, Sol's spear, the
  Nightmare's melee). The beat rule therefore takes the LAST such peak before 75% of the length as the strike.
- **Snap (peak / median speed): real attacks 5.7 median (2.1-86).** Classic 5.9, weighted 5.1. Peak speed 3.7
  boss heights per second median (0.8-8.4); median speed 1.1 %H per cycle. The outline's own snap at 1x is 3.6
  (1.8-22.6).
- **Where the pose is furthest from stand**: 55% of the length median (IQR 44-64%): the extreme pose is just after
  the hit, which is what a player sees as [quoted words withheld].
- Attacks end near, not on, the stand pose: the jump from the last attack pose to stand frame 0 is 3.6% H median
  (0-35%: Branda's melee 19%, Tekton's 13%, they snap back).

### 1.3 Our motions against that (T1, T2 "ours", board 3)

| attack | length | beats A/H/S/R % | snap | peak H/s | tip reach % H | break 1x | joint step median / p90 |
|---|---|---|---|---|---|---|---|
| real median | 90 c | 43/1/6/46 | 5.7 | 3.7 | 75 | 0.73 | 4 / 14.5 units |
| Armillary sentinel 20102 (owner: Strong!) | 56 c | 12/25/7/52 | 13.7 | 4.4 | 68 | 0.69 | 5 / 20 |
| Unsetting A 20121 ("Neither") | 120 c | 0/59/7/34 | 6.2 | 0.68 | 23 | 0.35 | 1 / 1 |
| Unsetting B 29432 ("Neither") | 120 c | 16/43/7/34 | 7.8 | 0.86 | 23 | 0.36 | 1 / 2 |
| Zodiac ray 21212 (Strong) | 90 c | 43/0/4/52 | 17.3 | 2.5 per LENGTH | (flat: H = 43 units) | 0.70 | weighted |

- **The Unsettings' snap ratio is in the real band; their speed and reach are not.** Their peak speed is 0.68 and
  0.86 heights per second against a real median of 3.7 (4-5x slower; real minimum 0.82 is Branda's blast CHARGE, a
  wind-up animation), their furthest vertex reaches 23% of H against 75%, their outline breaks 0.35 against 0.73, and
  their joints move 1 stored unit (1.4 degrees) per frame where real attacks move 4 (median) and 14.5 (90th
  centile). They are a constant-4-cycle, 30-frame, 1-degree-per-frame drift with one held block: the measured form
  of "floaty". They also loop a 2.4 s idle-like bite with 43-59% of it held still.
- **The sentinel, graded Strong!, sits inside the real band** on speed (4.4 H/s), reach (68%), break (0.69) and step
  size; it differs by a long held telegraph (25%) and a high snap (13.7), the profile of Nex's and Vorkath's
  [quoted words withheld] attacks. That is the one of our motions the owner liked, and it measures like the real ones.
- The ray's numbers per HEIGHT are meaningless (it is 43 units thick); per length its strike peaks at 2.5 lengths
  per second, inside the real range of heights per second. The ray's own author noted "a quarter of the real ray's
  speed" against a different reference (research-rig2); this study did not re-measure that comparison.

## 2. Q2 - Amplitude, outline and secondary motion at played scale

Pixel figures are at the faithful 1x camera (33.3 px per tile at the target); the bosses stand 72 (Vardorvis) to 297
(Sol) px tall there (T3). 3x numbers are from focal 768 (same camera, three times the pixels).

### 2.1 Stand / idle (9 real stands, T3)

| measure | real median | real range | middle half |
|---|---|---|---|
| loop length | 90 cycles (1.8 s) | 60-120 | 60-90 |
| effective hold | 4 cycles | 3-15 | 4-6 |
| centroid bounce | 1.5% H | 0.16-5.8 | 0.9-2.1 |
| top-of-head range | 1.7% H (8 px at 1x) | 0.5-9.7 (2-13 px) | 1.6-5.6 |
| lateral sway (x) | 0.8% H | 0.08-3.7 | 0.6-1.6 |
| body vertices that move over 1% H | 92% | 39-100 | 90-99 |
| ... over 3% H | 44% | 2-89 | 19-78 |
| peak speed | 0.39 %H/cycle | 0.06-1.77 | 0.20-0.89 |
| snap | 2.9 | 1.3-4.3 | 2.2-3.2 |
| outline change in 80 ms (1x) | 0.075 | 0.026-0.145 | 0.035-0.111 |
| mean IoU with frame 0 (1x) | 0.82 | 0.74-0.94 | 0.80-0.87 |
| worst IoU with frame 0 (1x break) | 0.27 | 0.09-0.42 | 0.22-0.34 |
| foot drift | 0.17% H | 0-2.3 | 0-1.1 |

**A real idle is alive everywhere and large nowhere.** Almost the whole body moves (92% of vertices move more than
1% H) but under half moves more than 3% H; nothing pops (snap under 4.3); feet do
not move (median 0.17% H). The head top moves 2-13 px at 1x. The 1x outline is still a different picture every 80 ms (7.5% of its pixels change; at 3x
the same, 0.076), which is the [quoted words withheld] reading. Heavy armoured bosses sit at the quiet end (Tekton:
39% of the body moves, 0.16% H bounce, outline change 0.026; Sol 0.04); creatures at the loud end (the Nightmare
5.8% H bounce; Araxxor and Vorkath head tops 9.7% H).

Ours: the Unsettings' idles are inside the speed band but their outline barely changes (0.033 and 0.024: at or
below the real minimum) and their hover loop pops (snap 11 and 5.2 against a real maximum of 4.3: one large step in
a quiet loop, the loop seam). The sentinel's stand is outside on the loud side (snap 14, outline change 0.142,
break 0.53: its rings spin through the outline).

### 2.2 Walk (9 real walks, T4)

Cycle 60-120 cycles (median 60 = 1.2 s), pose change every 2-5 cycles (median 3). Centroid bounce 4.9% H (1.8-12.7),
head top 9% H (2-42), torso twist 17 degrees (0-64; Araxxor 0, Vardorvis 64), feet travel 39% H (20-54) from their
first position, sway 6.6% H. At 1x the outline changes 27% in 80 ms (0.08-0.41) and breaks 0.62 from stand. Snap is
low (2.3, 1.2-4.1): a walk is the evenly timed sequence; attacks are not.

### 2.3 Attacks: how far the outline breaks, and how different two attacks are (T2, T6)

- **Outline break from stand at 1x: 0.73 median (0.33-0.91)**, the same at yaw 512 (0.73) and at 3x (0.74). Real
  attacks replace three quarters of the standing outline at their extreme. Weighted bosses break more (0.82) than
  classic (0.71).
- **In 80 ms the attack outline changes 32% (0.09-0.52)** against 7.5% for an idle: four times the idle's change.
- Furthest vertex from stand: 75% of H (35-165); mean body vertex 30% H (17-88). Centroid drops or rises 16% H.
- 97-100% of body vertices move over 1% H in every real attack: nothing stays parked.
- **Distinctness (T6)**: between two attacks of one boss, the apex outlines differ by 1 - IoU = 0.71-0.80 median
  per boss for eight bosses (0.60-0.80) and 0.42 for Tekton (his three swings share a stance). The closest pair can be identical: **Akkha's ranged and
  magic (9772 / 9774) and Vorkath's fireball and acid (7960 / 7957) share their apex pose** - real bosses reuse one
  body animation for two attack styles and let the projectile and sound carry the difference. Nex's closest pair
  still differs by 0.60, Vardorvis's by 0.72.

### 2.4 Death (9 real deaths, T5)

Length 60-270 cycles (median 150 = 3 s). **Collapse curve: half the vertical drop is reached at 47% of the length
(8-60), 90% at 76% (46-87)**, so the fall is a late, fast drop after an upright struggle (death snap 5.8, up to 48
for the Nightmare), then a held settle of 14 cycles median (2-80; Nex holds 80). Final top height 34% of standing
(14-115; Akkha 115% because it vanishes upward). Three fade out with animated alpha (Branda opacity 0.09 at the end,
Nex 0.00, Tekton 0.00); the others end opaque and are removed by the server. Branda also sinks: her final
ground-clipped top is 46% of her height and the geometry goes 144 units under the floor.

## 3. Q3 - Classic skeleton craft and planted feet

### 3.1 The joint trees (work/tree-*.txt, data/joints-*.json)

| boss | base | groups (O/R/T/S/A) | joint blocks | labels on mesh | deepest chain | order | joints moving: stand / walk / attacks / death |
|---|---|---|---|---|---|---|---|
| Branda 12596 | 2400 | 224 (56/58/25/39/46) | 56 | 139 | 11 | 51 child-first, 1 parent-first, 4 roots | 32 / 37 / 42-49 / 21 |
| Nex 11278 | 1980 | 177 (83/81/10/2/1) | 83 | 194 | 10 | 72 child-first, 5 parent-first | 64 / 70 / 72-78 / 79 |
| Tekton 7541 | 1668 | 129 (45/41/28/8/7) | 45 | 89 | 9 | 41 child-first, 1 parent-first | 11 / 16 / 18 / 36 |
| Araxxor 13668 | 2351 | 222 (75/67/29/32/19) | 75 | 170 | 6 | 64 child-first | 55 / 56 / 59-66 / 53 |
| the Nightmare 9425 | 1888 | 255 (88/82/31/28/26) | 88 | 243 | 14 | 81 child-first | 56 / 70 / 75-79 / 77 |
| Vorkath 8061 | 1782 | 159 (76/75/5/2/1) | 76 | 251 | 18 | 75 child-first | 44 / 49 / 63-73 / 72 |
| ours: sentinel | 2700 | 46 | 17 | 34 | 5 | child-first | 12 / 11 / 15 / 15 |
| ours: Unsetting A / B | 2710 / 2715 | 48 / 55 | 23 / 26 | 46 / 52 | 4 / 5 | child-first | 22 / - / 22 / - ; 17 / - / 25 / - |

**Branda's tree is the Track 1 template** (`work/tree-branda.txt`):
- whole-body blocks j54 (rotate, scale, TRANSLATE, alpha; pivot at 44% H) and j55 (the floor ring and flame decals);
- **two separate trees under them, split at the pelvis**: an UPPER tree rooted at j43 (pivot 50% H, the waist) ->
  j44 -> chest j42 (55%) -> head j16 (76%) with a 7-joint crown-flame chain (j15 ... j8, pivots 79-105% H), a
  jaw/face j7 and j17; right arm j32 shoulder (66%) -> j31 elbow (50%) -> j30 wrist (45%) -> j27 the STAFF (owns 126
  vertices, two 3-joint flame chains at its head) plus finger joints j28 j29; left arm j40 (65%) -> j39 (46%) ->
  j38 (35%) -> j34 the BOOK (133 vertices) and j35-j37 hand parts; shoulder pads j33 / j41;
  and a LOWER tree rooted at j53 (pelvis, 44%) -> per leg thigh j48 / j52 (38-40%) -> shin j47 / j51 (22%) ->
  ankle j46 / j50 (8%) -> toe j45 / j49 (3%).
- The upper body can lean and twist (j43 turns -8 to +16 stored units in the melee) without moving the legs.

The others: Tekton is one tree with hips j25 / j37 under the pelvis, arms of shoulder -> elbow -> hand (the hammer
lives on the hand's labels), and 18 rotate+translate armour-plate joints (11 on the legs, 7 on the body) that move only in the death
(the plates fly off). Araxxor: a body, a head-and-mandible group of 16 joints and 8 legs of 3 joints each (24 leg
joints, depth 6). Vorkath: the deepest chains (neck 10, tail 10, wing "fans" of 11 joints on one pivot).

**Practical size.** A real humanoid raid boss moves 32-64 joints in its idle and 42-78 in its attacks (Tekton is the
lean exception: 11 / 18 of 45 blocks). The body itself is about 20-26 of them (pelvis, waist, chest, neck, head,
jaw; 2 x shoulder, elbow, wrist, prop; 2 x thigh, shin, ankle, toe); the rest are secondary chains (crown flames,
cape and plates, fingers). Our sentinel had 17 blocks and moved 15 in its attack; the Unsettings moved 22-25 small
fins by 1 unit each.

### 3.2 Rotation step sizes (stored units; 1 unit = 1.40625 degrees)

Per-frame change of every body joint that moves (data/joints-*.json "step"):

| sequence | real median step | real 90th centile | real max | ours |
|---|---|---|---|---|
| stand | 1-2 units (1.4-2.8 deg) | 2-5 | 2-14 | Unsettings 1 / 1; sentinel 1 / 8 (spinning rings) |
| walk | 2-4 | 3-12 | 9-127 | sentinel 1 / 8 |
| attacks | 2-8, median 4 (5.6 deg) | 5-33, median 14.5 (20 deg) | up to 128 (a half turn in one frame) | Unsettings 1 / 1-2; sentinel 5 / 20 |
| death | 1-8 | 2-33 | 7-128 | sentinel 4 / 14 |

Ranges of whole joints over a sequence (degrees, median / max of the joints in a region):

| | torso | head | arms | legs | props |
|---|---|---|---|---|---|
| stand | 4-22 / 6-22 | 8-20 / 10-34 | 10-21 / 15-56 | 4-17 / 8-65 | - |
| walk | 11-32 / 11-62 | 4-28 / 14-121 | 22-55 / 44-98 | 23-65 / 51-186 | - |
| melee | 8-107 / 34-153 | 32-112 / 55-197 | 14-171 / 98-297 | 32-75 / 52-240 | Branda staff 1 (the hand carries it) |
| death | 5-93 / 8-257 | 8-83 / 8-210 | 4-163 / 11-285 | 42-103 / 138-269 | |

So a real attack turns the weapon arm's joints by 60-170 degrees over the sequence and changes them by up to 30-45
degrees between two frames 3-4 cycles apart; the idle stays within 10-20 degrees per joint and 1-2 units per frame.

### 3.3 How the feet stay planted (data/joints-*.json "planted", board 4)

Measured foot drift (median foot vertex, % of H) in each attack, then the same frames re-posed with (a) every LEG
joint's transforms removed and (b) the whole-body root block removed:

| boss, sequence | as stored | legs removed | root removed | root channels used |
|---|---|---|---|---|
| Branda melee 11974 | 2.5 (lift 1.0) | 9.7 | 10.3 (lift 12.7) | root TRANSLATE only: y +72 (down 13% H), z -61 (forward 11% H), x 20 |
| Branda minions 11978 | 5.0 | 7.6 | 8.4 | translate y 19, z 43 |
| Araxxor jab 11480 | 6.5 (lift 1.1) | 31.9 (lift 32) | 21.3 | translate y 52 (16% H), z 54; root pitch 21 units |
| Araxxor acid 11476 | 5.9 | 28.0 (lift 37) | 17.0 | translate y 58, z 55 |
| Tekton crush 7484 | 2.6 (lift 5.1) | 0.0 (lift 5.6) | 2.6 (lift 10.4) | translate y 88 (14% H) |
| Nex melee 9180 | 22.8 | 14.2 | 22.5 (lift 16) | translate y 52 (17% H); she steps |
| Vorkath claw 7951 | 6.7 | 0.4 | 6.7 | translate y 36; legs re-plant (paws move) |

**The recipe the real classic bosses use**, read off these numbers and the frames:
1. **The whole-body root block only TRANSLATES in an attack.** Its rotate channel is at or near 0 in every real
   classic attack measured except Araxxor (pitch up to 21 units = 30 deg), Nex (7 units = 10 deg) and the
   Nightmare (who floats). The body drops (+y, 7-21% of H) and lunges (z, Branda 11%, Tekton 20%, Araxxor 30% of H)
   through the root translate.
2. **The legs counter-rotate frame by frame so the feet stay where they were**: with the leg joints removed,
   Branda's feet would drift 9.7% H instead of 2.5%, Araxxor's 32% instead of 6.5% and lift 32% off the floor.
   Thigh, shin and ankle are re-solved by hand for each key: a crouch of the root by d units needs the thigh to turn
   forward and the shin back by about the same angle (knee bend), and the ankle to take the difference so the sole
   stays flat (Branda melee, range over the sequence: thighs 10 and 152 deg, shins 27 and 72, ankles 58 and 60,
   toes 10 and 41).
3. **The upper body leans and twists on its own sub-root** (Branda's j43 at the waist), so no leg compensation is
   needed for it: in Branda's base the legs are not under the upper body's joints at all.
4. **Planted is a tolerance, not zero**: the stored attacks still drift 2.5-6.5% of H (13-21 units on Branda) and
   lift up to 1-5%; stands drift 0-2.3%. Real attacks that step (Nex, Sol, Vardorvis, Akkha's melee) move the feet
   20-36% of H on purpose, and the step is the telegraph.
5. Vorkath does the opposite of 2: its legs move (removing them would leave the feet in place), i.e. a beast shuffles
   its paws to a new plant; Araxxor keeps its 8 tips planted by bending every leg.

### 3.4 Secondary motion and follow-through (data/lag.json, T7)

- **Speed peaks coincide**: on a classic frame every joint changes on the same cycle, so the speed of every region
  peaks together (cross-correlation lag 0 for arms, props, head and legs against the torso, median of 30-35 attacks).
  Overlap shows up as different joints reaching their EXTREME on different frames.
- **Extremes do not coincide in real attacks**: arms reach their furthest pose a median -4.5 cycles from the torso
  (IQR -11.5 to +15.5), props 0 (-10.5 to +15.8), head 0 (-10 to +5), legs 0 (-10.5 to +5); only 13% (arms), 13%
  (props), 29% (head) and 31% (legs) of real attacks have a region peak on the same cycle as the torso.
  Examples: Sol's spear - torso extreme at cycle 82, spear (props) +9, arms +18, legs +12; Akkha's ranged/magic -
  arms +36, props +21-23, head and legs +24; Vardorvis's slash - arms and blade lead by 12, legs by 17, head trails
  by 4; Vorkath's breath - head and wings lead the body by 32 cycles (the head rears first, the body follows).
- **Ours peak all at once**: the sentinel, the ray and Unsetting B reach every region's extreme on the SAME cycle
  (lag 0 for every region in all their attacks); Unsetting A's head peaks 52 cycles before its body.
- **Independent secondary loops**: Branda's crown flames (7-joint chain) and staff flames (two 3-joint chains) run
  the SAME 34-79 degree flicker in all eight of her sequences, stand to death; Tekton's flame chain the same 22-42
  degrees in all six. Their secondary motion is a constant loop on its own joints, not driven by the attack.

## 4. Full tables (data/tables.md, regenerated by bm_tables.py)

### T1. Every measured sequence

Durations in 20 ms client cycles (30 cycles = one 600 ms server tick). Holds = classic frame lengths (weighted = keyframe poses sampled every cycle). Speed in % of boss height H per cycle (x 0.5 = heights per second). Snap = peak / median speed. Break = 1 - min IoU(outline, stand outline) at 1x, yaw 192. Beats A/H/S/R = anticipation / apex hold / strike / recovery as % of the length.

| subject | role | seq | what | cycles | s | ticks | frames | holds min/med/max | peak %H/c | median %H/c | snap | tip reach %H | break 1x 192 / 512 | lag-4 change | A/H/S/R % | peak at % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| branda | stand | 11970 | idle | 90 | 1.80 | 3.0 | 14 | 6/6/7 | 0.39 | 0.12 | 3.3 | 5 | 0.27 / 0.23 | 0.075 | - | - |
| branda | walk | 11972 | walk | 60 | 1.20 | 2.0 | 18 | 3/3/4 | 2.73 | 0.90 | 3.0 | 30 | 0.68 / 0.70 | 0.326 | - | - |
| branda | melee | 11974 | melee | 60 | 1.20 | 2.0 | 12 | 5/5/5 | 5.70 | 0.71 | 8.1 | 69 | 0.78 / 0.92 | 0.292 | 47/2/7/45 | 53 |
| branda | special | 11976 | row (fire row special) | 150 | 3.00 | 5.0 | 31 | 2/5/5 | 4.38 | 0.22 | 20.2 | 54 | 0.75 / 0.69 | 0.212 | 5/74/3/18 | 81 |
| branda | special | 11978 | minions summon | 90 | 1.80 | 3.0 | 18 | 5/5/5 | 2.90 | 0.43 | 6.7 | 76 | 0.62 / 0.68 | 0.187 | 64/1/4/30 | 69 |
| branda | magic | 11981 | blast charge | 180 | 3.60 | 6.0 | 42 | 4/4/5 | 1.63 | 0.24 | 6.8 | 57 | 0.64 / 0.68 | 0.154 | 0/2/2/96 | 4 |
| branda | magic | 11982 | blast fire | 180 | 3.60 | 6.0 | 45 | 2/4/5 | 4.07 | 0.97 | 4.2 | 53 | 0.74 / 0.73 | 0.372 | 44/4/2/49 | 50 |
| branda | death | 11992 | death | 150 | 3.00 | 5.0 | 36 | 4/4/10 | 0.46 | 0.09 | 5.0 | 93 | 0.79 / 0.80 | 0.079 | 53/3/11/34 | 63 |
| nex | stand | 9177 | idle | 90 | 1.80 | 3.0 | 16 | 5/6/6 | 0.52 | 0.18 | 2.9 | 7 | 0.30 / 0.27 | 0.085 | - | - |
| nex | walk | 9175 | walk | 60 | 1.20 | 2.0 | 24 | 2/2.5/3 | 3.08 | 1.32 | 2.3 | 56 | 0.80 / 0.70 | 0.377 | - | - |
| nex | melee | 9180 | melee auto | 68 | 1.36 | 2.3 | 27 | 1/2/5 | 7.47 | 1.94 | 3.9 | 74 | 0.73 / 0.72 | 0.390 | 21/16/15/46 | 50 |
| nex | magic | 9189 | smoke/shadow/zaros auto (cast) | 90 | 1.80 | 3.0 | 28 | 2/3/6 | 8.52 | 1.34 | 6.3 | 73 | 0.80 / 0.77 | 0.383 | 50/0/4/46 | 53 |
| nex | magic | 9188 | blood/ice auto, virus, ice prison (cast) | 90 | 1.80 | 3.0 | 33 | 2/2/8 | 10.90 | 0.92 | 11.8 | 61 | 0.83 / 0.87 | 0.354 | 21/26/4/49 | 50 |
| nex | special | 9186 | shadow smash / containment | 90 | 1.80 | 3.0 | 25 | 3/3/6 | 8.28 | 1.30 | 6.4 | 66 | 0.84 / 0.73 | 0.347 | 39/2/4/54 | 44 |
| nex | death | 9184 | death (also Wrath) | 236 | 4.72 | 7.9 | 65 | 1/1/36 | 4.54 | 0.19 | 24.1 | 116 | 0.95 / 0.91 | 0.166 | 50/0/2/49 | 51 |
| nightmare | stand | 8593 | idle | 60 | 1.20 | 2.0 | 16 | 3/4/4 | 1.12 | 0.37 | 3.0 | 37 | 0.36 / 0.31 | 0.145 | - | - |
| nightmare | walk | 8592 | walk | 120 | 2.40 | 4.0 | 24 | 4/5/6 | 5.82 | 1.41 | 4.1 | 89 | 0.62 / 0.67 | 0.249 | - | - |
| nightmare | melee | 8594 | melee auto | 90 | 1.80 | 3.0 | 28 | 2/3/4 | 13.54 | 3.95 | 3.4 | 162 | 0.77 / 0.85 | 0.422 | 66/0/8/27 | 72 |
| nightmare | magic | 8595 | magic auto | 120 | 2.40 | 4.0 | 39 | 2/3/5 | 13.72 | 3.58 | 3.8 | 165 | 0.66 / 0.71 | 0.320 | 26/0/3/71 | 28 |
| nightmare | ranged | 8596 | ranged auto | 120 | 2.40 | 4.0 | 33 | 2/4/4 | 15.25 | 0.18 | 86.4 | 125 | 0.64 / 0.70 | 0.186 | 29/20/3/48 | 52 |
| nightmare | special | 8598 | grasping claws | 240 | 4.80 | 8.0 | 60 | 3/4/5 | 10.56 | 1.76 | 6.0 | 130 | 0.83 / 0.89 | 0.385 | 22/0/2/76 | 22 |
| nightmare | death | 8612 | death (nightmare.json deathAnim) | 270 | 5.40 | 9.0 | 63 | 2/4/5 | 17.44 | 0.36 | 48.1 | 145 | 0.74 / 0.86 | 0.209 | 72/0/7/21 | 75 |
| tekton | stand | 7476 | idle | 60 | 1.20 | 2.0 | 18 | 3/3/4 | 0.20 | 0.09 | 2.2 | 4 | 0.09 / 0.09 | 0.026 | - | - |
| tekton | walk | 7477 | walk | 60 | 1.20 | 2.0 | 20 | 3/3/3 | 1.68 | 0.46 | 3.6 | 17 | 0.23 / 0.20 | 0.086 | - | - |
| tekton | melee | 7482 | swing (stab) | 60 | 1.20 | 2.0 | 20 | 3/3/3 | 1.84 | 0.41 | 4.4 | 35 | 0.33 / 0.48 | 0.093 | 43/0/7/50 | 43 |
| tekton | melee | 7483 | swing (slash) | 90 | 1.80 | 3.0 | 30 | 3/3/3 | 2.85 | 0.73 | 3.9 | 38 | 0.39 / 0.46 | 0.125 | 56/0/8/37 | 62 |
| tekton | melee | 7484 | swing (crush) | 60 | 1.20 | 2.0 | 21 | 2/3/3 | 4.66 | 0.90 | 5.2 | 49 | 0.37 / 0.48 | 0.181 | 43/0/7/50 | 48 |
| tekton | death | 7495 | death | 90 | 1.80 | 3.0 | 39 | 2/2/3 | 8.05 | 1.39 | 5.8 | 86 | 0.62 / 0.57 | 0.192 | 42/0/4/53 | 42 |
| araxxor | stand | 11473 | idle | 120 | 2.40 | 4.0 | 32 | 3/4/4 | 0.89 | 0.28 | 3.2 | 15 | 0.42 / 0.32 | 0.115 | - | - |
| araxxor | walk | 11474 | walk | 120 | 2.40 | 4.0 | 48 | 2/2.5/3 | 2.34 | 1.11 | 2.1 | 37 | 0.59 / 0.61 | 0.312 | - | - |
| araxxor | melee | 11480 | melee jab | 60 | 1.20 | 2.0 | 18 | 3/3/5 | 11.42 | 2.00 | 5.7 | 136 | 0.69 / 0.74 | 0.364 | 15/8/7/70 | 28 |
| araxxor | ranged | 11493 | acid shot | 60 | 1.20 | 2.0 | 18 | 3/3/5 | 9.50 | 1.68 | 5.6 | 104 | 0.61 / 0.73 | 0.318 | 48/0/7/45 | 48 |
| araxxor | magic | 11479 | magic shot | 60 | 1.20 | 2.0 | 19 | 2/3/4 | 4.57 | 1.65 | 2.8 | 71 | 0.67 / 0.72 | 0.314 | 43/3/10/43 | 52 |
| araxxor | special | 11476 | acid ball special | 66 | 1.32 | 2.2 | 20 | 2/3/5 | 4.07 | 1.34 | 3.0 | 82 | 0.70 / 0.76 | 0.284 | 68/0/6/26 | 73 |
| araxxor | special | 11487 | enraged cleave | 90 | 1.80 | 3.0 | 27 | 2/3/5 | 12.99 | 1.52 | 8.5 | 147 | 0.70 / 0.74 | 0.356 | 68/0/4/28 | 68 |
| araxxor | death | 11481 | death | 150 | 3.00 | 5.0 | 36 | 3/4/14 | 11.85 | 2.16 | 5.5 | 171 | 0.72 / 0.69 | 0.305 | 10/0/3/87 | 12 |
| vorkath | stand | 7948 | idle | 64 | 1.28 | 2.1 | 16 | 4/4/4 | 1.77 | 0.41 | 4.3 | 24 | 0.34 / 0.38 | 0.111 | - | - |
| vorkath | walk | 7947 | walk | 90 | 1.80 | 3.0 | 22 | 3/4/5 | 4.19 | 1.60 | 2.6 | 109 | 0.65 / 0.59 | 0.269 | - | - |
| vorkath | melee | 7951 | claw swipe | 90 | 1.80 | 3.0 | 23 | 3/4/4 | 15.40 | 3.39 | 4.5 | 159 | 0.87 / 0.87 | 0.468 | 50/0/9/41 | 50 |
| vorkath | ranged | 7952 | breath / ranged / magic auto | 60 | 1.20 | 2.0 | 15 | 3/4/6 | 9.77 | 1.20 | 8.1 | 97 | 0.72 / 0.73 | 0.288 | 0/35/7/58 | 40 |
| vorkath | special | 7960 | fireball / spawn | 90 | 1.80 | 3.0 | 20 | 4/4/6 | 6.14 | 0.84 | 7.3 | 97 | 0.72 / 0.73 | 0.243 | 17/11/9/63 | 36 |
| vorkath | special | 7957 | acid pools | 900 | 18.00 | 30.0 | 225 | 2/4/6 | 6.14 | 1.15 | 5.3 | 97 | 0.72 / 0.73 | 0.246 | 2/1/1/96 | 4 |
| vorkath | death | 7949 | death | 200 | 4.00 | 6.7 | 50 | 4/4/4 | 3.37 | 1.12 | 3.0 | 132 | 0.74 / 0.76 | 0.262 | 16/4/18/62 | 29 |
| sol | stand | 10874 | idle | 90 | 1.80 | 3.0 | 90 | 1/1/1 | 0.06 | 0.05 | 1.3 | 2 | 0.22 / 0.19 | 0.041 | - | - |
| sol | walk | 10878 | walk | 90 | 1.80 | 3.0 | 90 | 1/1/1 | 0.65 | 0.39 | 1.7 | 30 | 0.54 / 0.48 | 0.180 | - | - |
| sol | melee | 10883 | spear | 180 | 3.60 | 6.0 | 180 | 1/1/1 | 4.30 | 0.46 | 9.4 | 57 | 0.63 / 0.83 | 0.253 | 48/0/2/49 | 50 |
| sol | melee | 10885 | shield bash | 120 | 2.40 | 4.0 | 120 | 1/1/1 | 16.70 | 0.67 | 24.9 | 81 | 0.89 / 0.95 | 0.349 | 72/0/3/24 | 72 |
| sol | special | 10884 | grapple | 120 | 2.40 | 4.0 | 120 | 1/1/1 | 9.25 | 0.66 | 14.0 | 63 | 0.91 / 0.97 | 0.325 | 13/37/3/47 | 52 |
| sol | special | 10887 | triple (short) | 330 | 6.60 | 11.0 | 330 | 1/1/1 | 6.46 | 0.70 | 9.2 | 75 | 0.91 / 0.97 | 0.309 | 43/9/2/46 | 54 |
| sol | death | 10888 | death | 250 | 5.00 | 8.3 | 250 | 1/1/1 | 6.58 | 0.16 | 42.1 | 88 | 0.96 / 0.98 | 0.169 | 74/0/3/23 | 74 |
| akkha | stand | 9760 | idle | 60 | 1.20 | 2.0 | 60 | 1/1/1 | 0.19 | 0.08 | 2.2 | 4 | 0.18 / 0.24 | 0.035 | - | - |
| akkha | walk | 9764 | walk | 60 | 1.20 | 2.0 | 60 | 1/1/1 | 0.47 | 0.38 | 1.2 | 32 | 0.33 / 0.36 | 0.081 | - | - |
| akkha | melee | 9770 | melee | 60 | 1.20 | 2.0 | 60 | 1/1/1 | 4.21 | 2.00 | 2.1 | 74 | 0.82 / 0.88 | 0.323 | 50/0/27/23 | 68 |
| akkha | ranged | 9772 | ranged | 90 | 1.80 | 3.0 | 90 | 1/1/1 | 3.30 | 1.12 | 2.9 | 71 | 0.60 / 0.61 | 0.306 | 87/0/8/6 | 90 |
| akkha | magic | 9774 | magic | 90 | 1.80 | 3.0 | 90 | 1/1/1 | 3.40 | 1.04 | 3.3 | 71 | 0.60 / 0.61 | 0.306 | 87/0/4/9 | 90 |
| akkha | special | 9776 | detonation | 90 | 1.80 | 3.0 | 90 | 1/1/1 | 4.90 | 1.20 | 4.1 | 102 | 0.75 / 0.77 | 0.249 | 80/0/4/16 | 80 |
| akkha | death | 9792 | death (SHADOW_DEATH on Akkha) | 60 | 1.20 | 2.0 | 60 | 1/1/1 | 1.77 | 0.59 | 3.0 | 59 | 0.54 / 0.71 | 0.131 | 35/0/17/48 | 50 |
| vardorvis | stand | 10337 | idle | 90 | 1.80 | 3.0 | 90 | 1/1/1 | 0.37 | 0.00 | - | 5 | 0.27 / 0.29 | 0.031 | - | - |
| vardorvis | walk | 10338 | walk | 60 | 1.20 | 2.0 | 60 | 1/1/1 | 2.51 | 1.56 | 1.6 | 44 | 0.81 / 0.85 | 0.407 | - | - |
| vardorvis | melee | 10340 | slash auto | 60 | 1.20 | 2.0 | 60 | 1/1/1 | 9.42 | 1.86 | 5.1 | 80 | 0.73 / 0.72 | 0.378 | 32/3/7/55 | 43 |
| vardorvis | special | 10341 | dash | 30 | 0.60 | 1.0 | 30 | 1/1/1 | 14.12 | 3.48 | 4.1 | 85 | 0.82 / 0.85 | 0.519 | 27/7/13/50 | 43 |
| vardorvis | special | 10342 | strangle | 60 | 1.20 | 2.0 | 60 | 1/1/1 | 9.88 | 0.82 | 12.0 | 86 | 0.82 / 0.78 | 0.354 | 25/17/7/48 | 50 |
| vardorvis | death | 10346 | death | 120 | 2.40 | 4.0 | 120 | 1/1/1 | 6.10 | 0.19 | 32.1 | 117 | 0.94 / 0.91 | 0.238 | 40/0/3/57 | 42 |
| sentinel | stand | 20100 | stand | 128 | 2.56 | 4.3 | 32 | 4/4/4 | 3.06 | 0.21 | 14.2 | 37 | 0.53 / 0.45 | 0.142 | - | - |
| sentinel | walk | 20101 | float (walk) | 64 | 1.28 | 2.1 | 32 | 2/2/2 | 2.75 | 0.48 | 5.8 | 40 | 0.61 / 0.58 | 0.207 | - | - |
| sentinel | melee | 20102 | clamp attack | 56 | 1.12 | 1.9 | 12 | 2/4.5/10 | 8.81 | 0.64 | 13.7 | 68 | 0.69 / 0.74 | 0.323 | 12/25/7/52 | 46 |
| sentinel | death | 20104 | death | 113 | 2.26 | 3.8 | 20 | 3/4.5/30 | 6.02 | 0.38 | 15.8 | 67 | 0.81 / 0.80 | 0.235 | 49/0/4/48 | 49 |
| ray | stand | 21210 | stand | 96 | 1.92 | 3.2 | 96 | 1/1/1 | 1.14 | 0.94 | 1.2 | 111 | 0.30 / 0.43 | 0.120 | - | - |
| ray | walk | 21211 | move | 84 | 1.68 | 2.8 | 84 | 1/1/1 | 1.97 | 1.56 | 1.3 | 72 | 0.30 / 0.45 | 0.165 | - | - |
| ray | melee | 21212 | attack | 90 | 1.80 | 3.0 | 90 | 1/1/1 | 41.16 | 2.37 | 17.3 | 531 | 0.70 / 0.70 | 0.274 | 43/0/4/52 | 43 |
| ray | death | 21214 | death | 120 | 2.40 | 4.0 | 120 | 1/1/1 | 10.61 | 3.24 | 3.3 | 432 | 0.99 / 1.00 | 0.205 | 47/0/20/33 | 62 |
| unset_a | stand | 20120 | hover | 96 | 1.92 | 3.2 | 24 | 4/4/4 | 0.67 | 0.06 | 11.0 | 6 | 0.16 / 0.18 | 0.033 | - | - |
| unset_a | melee | 20121 | bite | 120 | 2.40 | 4.0 | 30 | 4/4/4 | 1.35 | 0.22 | 6.2 | 23 | 0.35 / 0.28 | 0.074 | 0/59/7/34 | 65 |
| unset_b | stand | 29431 | hover | 96 | 1.92 | 3.2 | 24 | 4/4/4 | 0.65 | 0.12 | 5.2 | 6 | 0.15 / 0.12 | 0.024 | - | - |
| unset_b | melee | 29432 | bite | 120 | 2.40 | 4.0 | 30 | 4/4/4 | 1.73 | 0.22 | 7.8 | 23 | 0.36 / 0.27 | 0.065 | 16/43/7/34 | 65 |

### T2. Attacks pooled: median (min-max)

| group | n | duration s | anticipation % | apex hold % | strike % | strike cycles | recovery % | peak at % | snap | peak H/s | median %H/c | tip reach %H | break 1x 192 | break 1x 512 | break 3x 192 | lag-4 change | outline snap | mean hold (classic) | foot drift %H |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| real classic | 24 | 1.80 (1.20-4.80) | 43.33 (0.00-68.18) | 1.39 (0.00-74.00) | 6.36 (1.67-14.71) | 4.00 (4.00-10.00) | 46.54 (18.00-95.56) | 50.00 (3.89-80.67) | 5.86 (2.78-86.37) | 3.94 (0.82-7.70) | 1.25 (0.18-3.95) | 75.13 (34.63-165.46) | 0.71 (0.33-0.87) | 0.73 (0.46-0.92) | 0.71 (0.33-0.87) | 0.32 (0.09-0.47) | 3.76 (2.26-22.64) | 3.33 (2.52-5.00) | 8.47 (2.50-82.49) |
| real weighted | 11 | 1.80 (0.60-6.60) | 48.33 (13.33-86.67) | 0.00 (0.00-36.67) | 4.44 (2.12-26.67) | 4.00 (4.00-16.00) | 46.06 (5.56-55.00) | 53.64 (43.33-90.00) | 5.05 (2.10-24.86) | 3.23 (1.65-8.35) | 1.04 (0.46-3.48) | 75.26 (56.86-102.01) | 0.82 (0.60-0.91) | 0.83 (0.61-0.97) | 0.82 (0.60-0.91) | 0.32 (0.25-0.52) | 2.74 (1.83-7.55) | - | 25.40 (1.79-35.77) |
| real all | 35 | 1.80 (0.60-6.60) | 43.33 (0.00-86.67) | 1.11 (0.00-74.00) | 6.06 (1.67-26.67) | 4.00 (4.00-16.00) | 46.06 (5.56-95.56) | 50.00 (3.89-90.00) | 5.72 (2.10-86.37) | 3.73 (0.82-8.35) | 1.12 (0.18-3.95) | 75.26 (34.63-165.46) | 0.73 (0.33-0.91) | 0.73 (0.46-0.97) | 0.74 (0.33-0.91) | 0.32 (0.09-0.52) | 3.63 (1.83-22.64) | 3.33 (2.52-5.00) | 11.13 (1.79-82.49) |
| ours | 4 | 2.10 (1.12-2.40) | 14.17 (0.00-43.33) | 34.17 (0.00-59.17) | 6.67 (4.44-7.14) | 6.00 (4.00-8.00) | 42.98 (34.17-52.22) | 55.71 (43.33-65.00) | 10.74 (6.24-17.34) | 2.64 (0.68-20.58) | 0.43 (0.22-2.37) | 45.45 (22.56-530.78) | 0.52 (0.35-0.70) | 0.49 (0.27-0.74) | 0.53 (0.35-0.70) | 0.17 (0.06-0.32) | 5.96 (5.15-8.78) | 4.00 (4.00-4.67) | 7.85 (0.00-101.56) |

### T3. Stand / idle

| subject | seq | cycles | holds | centroid bounce %H | head-top range %H | top bounce px 1x | height px 1x | sway x / z %H | moving >1% / >3% H | peak %H/c | snap | mean IoU vs frame 0 (1x) | lag-4 change 1x / 3x | foot drift %H |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| branda | 11970 | 90 | 6-7 | 0.25 | 1.04 | 7 | 173 | 1.60 / 0.96 | 0.77 / 0.24 | 0.39 | 3.3 | 0.82 | 0.075 / 0.076 | 0.17 |
| nex | 9177 | 90 | 5-6 | 2.08 | 1.60 | 2 | 88 | 0.82 / 0.32 | 0.99 / 0.44 | 0.52 | 2.9 | 0.81 | 0.085 / 0.087 | 1.08 |
| nightmare | 8593 | 60 | 3-4 | 5.83 | 5.61 | 10 | 149 | 1.65 / 3.56 | 0.90 / 0.83 | 1.12 | 3.0 | 0.74 | 0.145 / 0.148 | 0.71 |
| tekton | 7476 | 60 | 3-4 | 0.16 | 0.49 | 8 | 257 | 0.14 / 1.22 | 0.39 / 0.19 | 0.20 | 2.2 | 0.94 | 0.026 / 0.026 | 0.00 |
| araxxor | 11473 | 120 | 3-4 | 5.33 | 9.73 | 10 | 181 | 0.08 / 0.67 | 1.00 / 0.89 | 0.89 | 3.2 | 0.74 | 0.115 / 0.114 | 2.26 |
| vorkath | 7948 | 64 | 4-4 | 1.50 | 9.68 | 13 | 145 | 3.71 / 1.70 | 1.00 / 0.78 | 1.77 | 4.3 | 0.79 | 0.111 / 0.112 | 1.69 |
| sol | 10874 | 90 | 1-1 | 0.89 | 1.60 | 8 | 297 | 0.65 / 0.10 | 0.92 / 0.02 | 0.06 | 1.3 | 0.87 | 0.041 / 0.041 | 0.00 |
| akkha | 9760 | 60 | 1-1 | 0.91 | 1.70 | 3 | 152 | 0.72 / 0.29 | 0.90 / 0.07 | 0.19 | 2.2 | 0.91 | 0.035 / 0.035 | 0.17 |
| vardorvis | 10337 | 90 | 1-1 | 2.11 | 2.65 | 4 | 72 | 0.86 / 0.32 | 0.93 / 0.55 | 0.37 | - | 0.84 | 0.031 / 0.033 | 0.00 |
| sentinel | 20100 | 128 | 4-4 | 2.34 | 2.65 | 3 | 84 | 0.57 / 1.65 | 0.98 / 0.62 | 3.06 | 14.2 | 0.59 | 0.142 / 0.148 | 0.00 |
| ray | 21210 | 96 | 1-1 | 6.90 | 40.99 | 13 | 29 | 10.18 / 0.79 | 1.00 / 0.98 | 1.14 | 1.2 | 0.78 | 0.120 / 0.118 | 0.15 |
| unset_a | 20120 | 96 | 4-4 | 2.28 | 1.80 | 2 | 129 | 0.89 / 3.65 | 1.00 / 0.46 | 0.67 | 11.0 | 0.89 | 0.033 / 0.033 | 4.32 |
| unset_b | 29431 | 96 | 4-4 | 2.93 | 4.89 | 9 | 124 | 0.25 / 1.35 | 1.00 / 0.73 | 0.65 | 5.2 | 0.91 | 0.024 / 0.025 | 2.41 |

### T4. Walk

| subject | seq | cycle (cycles) | holds | centroid bounce %H | head-top range %H | torso twist deg | foot travel (median part) %H | peak / median %H/c | snap | break 1x | lag-4 change |
|---|---|---|---|---|---|---|---|---|---|---|---|
| branda | 11972 | 60 | 3-4 | 4.0 | 9.0 | 27 | 24 | 2.73 / 0.90 | 3.0 | 0.68 | 0.326 |
| nex | 9175 | 60 | 2-3 | 3.9 | 6.7 | 11 | 53 | 3.08 / 1.32 | 2.3 | 0.80 | 0.377 |
| nightmare | 8592 | 120 | 4-6 | 12.7 | 17.6 | 26 | 53 | 5.82 / 1.41 | 4.1 | 0.62 | 0.249 |
| tekton | 7477 | 60 | 3-3 | 2.4 | 2.1 | 10 | 20 | 1.68 / 0.46 | 3.6 | 0.23 | 0.086 |
| araxxor | 11474 | 120 | 2-3 | 5.5 | 13.7 | 0 | 43 | 2.34 / 1.11 | 2.1 | 0.59 | 0.312 |
| vorkath | 7947 | 90 | 3-5 | 7.8 | 42.3 | 17 | 44 | 4.19 / 1.60 | 2.6 | 0.65 | 0.269 |
| sol | 10878 | 90 | 1-1 | 4.9 | 5.7 | 14 | 39 | 0.65 / 0.39 | 1.7 | 0.54 | 0.180 |
| akkha | 9764 | 60 | 1-1 | 1.8 | 2.1 | 26 | 35 | 0.47 / 0.38 | 1.2 | 0.33 | 0.081 |
| vardorvis | 10338 | 60 | 1-1 | 7.4 | 23.8 | 64 | 27 | 2.51 / 1.56 | 1.6 | 0.81 | 0.407 |
| sentinel | 20101 | 64 | 2-2 | 3.6 | 4.3 | 86 | 0 | 2.75 / 0.48 | 5.8 | 0.61 | 0.207 |
| ray | 21211 | 84 | 1-1 | 8.3 | 56.3 | 6 | 3 | 1.97 / 1.56 | 1.3 | 0.30 | 0.165 |

### T5. Death

| subject | seq | cycles | s | holds | half drop at % | 90% drop at % | final top % of stand | lowest top % | final hold cycles | final opacity | peak %H/c | snap | break 1x |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| branda | 11992 | 150 | 3.00 | 4-10 | 59 | 64 | 46 | 45 | 10 | 0.09 | 0.46 | 5.0 | 0.79 |
| nex | 9184 | 236 | 4.72 | 1-36 | 25 | 51 | 18 | 18 | 80 | 0.00 | 4.54 | 24.1 | 0.95 |
| nightmare | 8612 | 270 | 5.40 | 2-5 | 52 | 87 | 34 | 34 | 4 | 0.79 | 17.44 | 48.1 | 0.74 |
| tekton | 7495 | 90 | 1.80 | 2-3 | 60 | 71 | 23 | 23 | 18 | 0.00 | 8.05 | 5.8 | 0.62 |
| araxxor | 11481 | 150 | 3.00 | 3-14 | 27 | 85 | 83 | 83 | 14 | 0.97 | 11.85 | 5.5 | 0.72 |
| vorkath | 7949 | 200 | 4.00 | 4-4 | 8 | 76 | 57 | 57 | 4 | 1.00 | 3.37 | 3.0 | 0.74 |
| sol | 10888 | 250 | 5.00 | 1-1 | 54 | 76 | 14 | 14 | 42 | 1.00 | 6.58 | 42.1 | 0.96 |
| akkha | 9792 | 60 | 1.20 | 1-1 | 47 | 82 | 115 | 100 | 2 | 0.94 | 1.77 | 3.0 | 0.54 |
| vardorvis | 10346 | 120 | 2.40 | 1-1 | 38 | 46 | 16 | 16 | 53 | 1.00 | 6.10 | 32.1 | 0.94 |
| sentinel | 20104 | 113 | 2.26 | 3-30 | 47 | 50 | 63 | 61 | 38 | 0.06 | 6.02 | 15.8 | 0.81 |
| ray | 21214 | 120 | 2.40 | 1-1 | 54 | 64 | 29 | 27 | 15 | 0.95 | 10.61 | 3.3 | 0.99 |

### T6. How different a boss's attacks are from each other (apex poses: the pose furthest from stand)

| subject | attacks | closest pair: pose distance %H | closest pair: 1 - outline IoU (1x) | median pair 1 - IoU |
|---|---|---|---|---|
| branda | 5 | 10.7 | 0.37 | 0.75 |
| nex | 4 | 20.4 | 0.60 | 0.77 |
| nightmare | 4 | 27.6 | 0.51 | 0.73 |
| tekton | 3 | 8.8 | 0.29 | 0.42 |
| araxxor | 5 | 10.0 | 0.51 | 0.60 |
| vorkath | 3 | 0.0 | 0.00 | 0.71 |
| sol | 4 | 17.4 | 0.61 | 0.80 |
| akkha | 4 | 0.0 | 0.00 | 0.71 |
| vardorvis | 3 | 21.3 | 0.72 | 0.78 |

### T7. Follow-through: when each region peaks relative to the torso, in cycles (attacks; + = later)

| subject | seq | role | torso peak cycle | arms | props | head | legs | vfx | torso twist deg |
|---|---|---|---|---|---|---|---|---|---|
| branda | 11974 | melee | 54 | -25 (xc +0) | -30 (xc +0) | -25 (xc +0) | -30 (xc +0) | - | 19 |
| branda | 11976 | special | 121 | +0 (xc +0) | +0 (xc +0) | +0 (xc +0) | +0 (xc +0) | - | 41 |
| branda | 11978 | special | 54 | +5 (xc +0) | +5 (xc +0) | +0 (xc +0) | +30 (xc +0) | - | 49 |
| branda | 11981 | magic | 4 | +0 (xc +0) | +0 (xc +0) | +0 (xc +0) | +0 (xc +0) | - | 12 |
| branda | 11982 | magic | 59 | +30 (xc +0) | -30 (xc +0) | +30 (xc +0) | +0 (xc +0) | - | 34 |
| nex | 9180 | melee | 4 | +27 (xc +0) | - | +29 (xc +0) | +29 (xc +0) | - | 124 |
| nex | 9189 | magic | 47 | +0 (xc +0) | - | -2 (xc +0) | +0 (xc +0) | - | 43 |
| nex | 9188 | magic | 44 | +0 (xc +0) | - | +0 (xc +0) | -2 (xc +0) | - | 5 |
| nex | 9186 | special | 37 | +0 (xc +0) | - | +0 (xc +0) | +37 (xc +0) | - | 86 |
| nightmare | 8594 | melee | 56 | +6 (xc +3) | - | -6 (xc +0) | +6 (xc +3) | - | 35 |
| nightmare | 8595 | magic | 31 | +3 (xc +0) | - | +0 (xc +0) | +0 (xc +0) | - | 355 |
| nightmare | 8596 | ranged | 98 | +0 (xc +0) | - | +0 (xc +0) | +0 (xc +0) | - | 306 |
| nightmare | 8598 | special | 53 | +126 (xc +0) | - | +0 (xc +0) | +0 (xc +0) | - | 19 |
| tekton | 7482 | melee | 26 | +0 (xc +0) | - | +24 (xc +0) | +0 (xc +0) | - | 16 |
| tekton | 7483 | melee | 53 | +0 (xc -6) | - | +0 (xc +0) | +6 (xc +0) | - | 20 |
| tekton | 7484 | melee | 29 | -3 (xc +0) | - | +0 (xc +0) | +0 (xc +0) | - | 29 |
| araxxor | 11480 | melee | 17 | - | - | +0 (xc +0) | +0 (xc +0) | - | 3 |
| araxxor | 11493 | ranged | 32 | - | - | -15 (xc +0) | -15 (xc +0) | - | 3 |
| araxxor | 11479 | magic | 30 | - | - | -16 (xc -9) | -16 (xc +0) | - | 1 |
| araxxor | 11476 | special | 47 | - | - | -16 (xc +0) | -20 (xc +0) | - | 1 |
| araxxor | 11487 | special | 61 | - | - | +0 (xc -3) | +0 (xc +0) | - | 3 |
| vorkath | 7951 | melee | 42 | +3 (xc +0) | - | +0 (xc +0) | +3 (xc +0) | - | 94 |
| vorkath | 7952 | ranged | 24 | +0 (xc +0) | - | +0 (xc +0) | +0 (xc +0) | - | 2 |
| vorkath | 7960 | special | 29 | -4 (xc +0) | - | -4 (xc +0) | +0 (xc +0) | - | 2 |
| sol | 10883 | melee | 135 | -48 (xc +0) | -48 (xc +0) | +0 (xc +0) | -51 (xc +0) | - | 165 |
| sol | 10885 | melee | 87 | +0 (xc +0) | +0 (xc +0) | +0 (xc +0) | +0 (xc +0) | - | 95 |
| sol | 10884 | special | 63 | +0 (xc +0) | +42 (xc +0) | +0 (xc +0) | +0 (xc +0) | - | 166 |
| sol | 10887 | special | 174 | +90 (xc +0) | +3 (xc +3) | +0 (xc +0) | +84 (xc +0) | - | 263 |
| akkha | 9770 | melee | 4 | +36 (xc +0) | +36 (xc +0) | +0 (xc +0) | +0 (xc +0) | - | 77 |
| akkha | 9772 | ranged | 78 | +3 (xc +0) | +3 (xc -12) | +3 (xc +0) | +3 (xc +0) | - | 11 |
| akkha | 9774 | magic | 78 | +3 (xc +0) | +3 (xc -12) | +3 (xc +0) | +3 (xc +0) | - | 11 |
| akkha | 9776 | special | 81 | -27 (xc -3) | -9 (xc -9) | -24 (xc +0) | +0 (xc +0) | - | 24 |
| vardorvis | 10340 | melee | 23 | +0 (xc +0) | +3 (xc +0) | +0 (xc +0) | -8 (xc +0) | - | 158 |
| vardorvis | 10341 | special | 11 | +2 (xc +0) | +0 (xc +0) | +0 (xc +0) | +2 (xc +0) | - | 180 |
| vardorvis | 10342 | special | 27 | +2 (xc +0) | +2 (xc +0) | +0 (xc +0) | +0 (xc +0) | - | 248 |
| sentinel | 20102 | melee | 23 | +0 (xc +0) | - | +0 (xc +0) | +0 (xc +0) | - | 23 |
| ray | 21212 | melee | 39 | +0 (xc +0) | - | +0 (xc +0) | +0 (xc +0) | - | 10 |
| unset_a | 20121 | melee | 71 | - | +0 (xc +0) | +0 (xc +0) | - | - | 10 |
| unset_b | 29432 | melee | 71 | - | +0 (xc +0) | +4 (xc +0) | - | - | 9 |

Cross-correlation lag (xc) of the region speed curve against the torso's, best shift in -12..+12 cycles. Real-boss medians: arms +0.0 (n 30), props +0.0 (n 16), head +0.0 (n 35), legs +0.0 (n 35)
### T8. Region extremes against the torso's (data/lag.json, bm_lag.py)

Cycle at which each region is furthest from its stand pose, minus the torso's; pooled over the 35 real attacks.

| region | n | median lag | 25th / 75th centile | share later than the torso | share on the same cycle |
|---|---|---|---|---|---|
| arms | 30 | -4.5 | -11.5 / +15.5 | 0.33 | 0.13 |
| props | 16 | +0.0 | -10.5 / +15.8 | 0.44 | 0.12 |
| head | 35 | +0.0 | -10.0 / +5.0 | 0.34 | 0.29 |
| legs | 35 | +0.0 | -10.5 / +5.0 | 0.31 | 0.31 |
| vfx | 12 | -20.0 | -38.0 / +7.5 | 0.25 | 0.08 |

Ours (sentinel, ray, Unsetting A and B): arms median +0.0 (n 2), head median +0.0 (n 4), legs median +0.0 (n 2), props median +0.0 (n 2).

### T9. Which attack measures separate real from ours (bm_separation.py, data/separation.json)

Each real boss's attacks marked against the band of the OTHER eight bosses (leave one out); ours against all nine. The ray's %H values are inflated by its 43-unit thickness.

| measure | real attacks outside the other eight: LOW / HIGH of n | sentinel 20102 | ray 21212 | Unsetting A 20121 | Unsetting B 29432 |
|---|---|---|---|---|---|
| v_peak | 1 / 1 of 35 | 8.81 ok | 41.16 HIGH | 1.35 LOW | 1.73 low |
| v_median | 1 / 2 of 35 | 0.64 low | 2.37 high | 0.22 low | 0.22 low |
| snap | 1 / 1 of 35 | 13.68 high | 17.34 high | 6.24 ok | 7.80 ok |
| disp_max | 1 / 1 of 35 | 26.20 ok | 163.37 HIGH | 7.24 LOW | 11.00 LOW |
| disp_tip_max | 3 / 2 of 35 | 67.86 ok | 530.78 HIGH | 23.04 LOW | 22.56 LOW |
| break | 3 / 3 of 35 | 0.69 ok | 0.70 ok | 0.35 low | 0.36 low |
| break512 | 3 / 3 of 35 | 0.74 ok | 0.70 low | 0.28 LOW | 0.27 LOW |
| lag4 | 2 / 1 of 35 | 0.32 ok | 0.27 ok | 0.07 LOW | 0.06 LOW |
| bounce | 1 / 1 of 35 | 5.57 LOW | 31.42 high | 2.51 LOW | 8.48 low |
| top | 1 / 2 of 35 | 7.28 LOW | 177.52 HIGH | 2.25 LOW | 15.40 low |
| step_med | 0 / 3 of 24 | 5.00 ok | - | 1.00 LOW | 1.00 LOW |
| step_p90 | 2 / 2 of 24 | 19.80 ok | - | 1.00 LOW | 2.00 LOW |
| hold | 0 / 1 of 35 | 25.00 high | 0.00 ok | 59.17 high | 43.33 high |
| anticip | 0 / 3 of 35 | 12.50 low | 43.33 ok | 0.00 low | 15.83 low |
