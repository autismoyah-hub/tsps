# HUMANOID-MOTION: what makes a humanoid boss's walk fluid and its attack read as authored

tools-rig-motion, 2026-11-28. Private to this machine (cache-derived). **Nothing here has an owner verdict. Every rule
is UNTESTED.** The numbers describe four real bosses and our Kaelith v2. They are not acceptance thresholds.

Measured by `study_humanoid.py` on the poses the client shows at every 20 ms cycle. The posing is research-boss-motion's
port (`bmlib.track`), read only, through `rmlib.py`. Full table: `data/humanoid-table.txt`. Per-subject JSON (with
curves): `data/humanoid-KEY.json`.

| key | boss | rig | H (after NPC scale) | walk | attacks measured |
|---|---|---|---|---|---|
| sol | Sol Heredit 12821 | weighted | 786 | 10878, 90 c | spear 10883, shield bash 10885, grapple 10884, triple 10887 |
| akkha | Akkha 11789 | weighted | 480 | 9764, 60 c | melee 9770, ranged 9772, magic 9774, detonation 9776 |
| vardorvis | Vardorvis 12223 | weighted | 238 | 10338, 60 c | slash 10340, dash 10341, strangle 10342 |
| branda | Branda 12596 | classic | 540 | 11972, 60 c | melee 11974, row 11976, summon 11978, blast charge 11981, blast fire 11982 |
| kaelith_v2 | Kaelith v2 (ours, sitting h: [quoted words withheld]) | classic | 635 | 28261, 60 c | Cleave 28262, Nova 28263 |
| rigmotion | this study's proof (`rig_motion.py` on the research-rig3 template) | weighted | 714 | 21241, 60 c | cleave 21242, slam 21243 |

## Method and its limits (read before using a number)

"Virtual joints" come from vertex regions. The regions are research-boss-anatomy's legs / arms / head / props / torso.
H is the body's height in the stand's first pose.
- Pelvis = torso vertices at 0.38-0.56 H. Chest = torso vertices at 0.66-0.84 H.
- Each segment's best rigid turn from the stand pose (Kabsch) gives its yaw, roll and pitch every cycle.
- Each leg has a hip ring, knee ring and ankle ring, placed as fractions of that leg's own height. Knee flexion =
  180 - angle(hip, knee, ankle).
- The foot = the stand's lowest vertex cluster. Its rigid turn gives the ankle pitch.
- The weapon tip = the props vertex farthest from the torso.
- Phases are fractions of a STEP after that foot's heel contact (its sole first within 1 % H of the floor).

Limits:
- **Absolute knee angles are biased** by plates and knee guards in the rings: Sol reads 49 deg "bent" standing. Compare
  the **stance dip** and the **swing range**, not the absolute angle.
- Branda's "legs" are her robe, so her knee lines are cloth.
- Vardorvis is a hunched, blade-armed creature, not an upright humanoid.
- Akkha's ranged 9772 and magic 9774 measure identically: probably one shared keyframe file. I did not check.
- Kaelith's tabard and train, and Branda's skirt, sit in the pelvis band and add noise there (also
  research-boss-motion-v2 limit 4).

## WALK: the measured difference between "fluid" and Kaelith v2's "a bit stiff"

| measure | Sol | Akkha | Vardorvis | Branda | **Kaelith v2** | rig_motion proof |
|---|---:|---:|---:|---:|---:|---:|
| ankle pitch range per foot, deg (L / R) | 65 / 74 | 29 / 41 | 4 / 70 | 64 / 66 | **1.0 / 1.5** | 55 / 54 |
| toe up at heel contact, deg | 22 | 18 | -2 | 4 | **-0.3** | 8.5 |
| toe at toe-off, deg (down -) | 0.3 | 5 | -2 | -53 | **-0.1** | -29 |
| chest - pelvis twist, deg peak to peak | 9.9 | 22.6 | 41.3 | 55.1 | **1.2** | 11.8 |
| chest yaw vs pelvis yaw correlation (- = counter) | 0.83 | 0.77 | 0.81 | -0.73 | **0.99** | -0.29 |
| chest yaw lag behind pelvis, cycles | 7.3 | -6.6 | 4.8 | 23 | **0.0** | (anti-phase) |
| pelvis roll, deg | 5.2 | 5.7 | 43 | 12.5 | **0.5** | 5.3 |
| pelvis yaw, deg | 20 | 28 | 69 | 10.4 | **6.4** | 9.9 |
| chest pitch, deg | 6.9 | 2.6 | 57 | 20 | **0.08** | 2.7 |
| pelvis drop / rise, % H | 4.7 | 1.7 | 6.6 | 3.6 | 3.2 | 4.0 |
| bounce share at 2 per loop (1.0 = a pure sine) | 0.63 | 0.68 | 0.54 | 0.60 | **0.97** | 0.76 |
| pelvis lowest, step phase after heel contact | 0.20 | 0.13 | 0.53 | 0.00 | 0.20 | 0.10 |
| pelvis highest, step phase | 0.82 | 0.73 | 0.03 | 0.60 | 0.70 | 0.70 |
| lateral hip sway, % H (toward the stance leg) | 2.1 (yes) | 1.8 (no) | 6.1 (yes) | 0.3 | 2.5 (yes) | 1.3 (yes) |
| knee stance dip after contact, deg (L) | 33 | 23 | 19 | 0 (robe) | **8.7** | 9.6 |
| knee max in swing, deg (L) | 43 | 31 | - | 67 | 77 | 74 |
| head pitch / chest pitch (< 1 = stabilised) | 0.96 | 1.66 | 0.96 | 0.99 | 0.63 | 0.80 |
| foot on the floor, share of the loop | 0.87 | 0.90 | 1.00 | 0.60 | 0.65 | 0.60 |
| weapon tip fore-aft, % H | 4.5 | 2.9 | 73 | 27 | 10.6 | 14.2 (41 before the retune) |
| weapon tip lag behind its hand, cycles | -1.4 | 2.6 | - | -0.1 | 6.7 | 2.3 |
| off hand fore-aft, % H | 0.3 | 0.3 | 43 | 43 | 12.8 | 12.0 |
| off hand vs same-side foot, loop fraction (0.5 = opposed) | 0.33 | -0.22 | -0.31 | 0.41 | 0.48 | 0.47 |

What separates Kaelith v2 from every real walk above:

1. **Its feet are flat blocks.** Its ankle pitches 1-1.5 deg over the loop. Real ankles pitch 29-74 deg. Sol and Akkha
   strike with the toe 18-22 deg up; Branda rolls 53 deg onto the toe at toe-off. This is the largest gap measured, and
   none of the existing gates (W1-W6) measures it.
2. **Its chest is locked to its pelvis.** The relative twist is 1.2 deg with correlation 0.99. Every real walk twists
   10-55 deg between pelvis and chest.
   - Only Branda counter-rotates in the absolute sense (correlation -0.73).
   - Sol, Akkha and Vardorvis turn the chest WITH the pelvis, but less, and 5-7 cycles late (correlation 0.77-0.83).
   - So the measured "cure" is a relative twist with a lag, not necessarily shoulders opposing the hips.
3. **Its pelvis neither rolls nor pitches the chest.** Pelvis roll is 0.5 deg (real 5-43). Chest pitch is 0.08 deg (real
   2.6-57).
4. **Its bounce is a pure sine** (share 0.97 at two a loop). Real bounces are asymmetric (0.54-0.68): a quick drop into
   the stance knee after contact, then a long rise.
5. **Its knee barely takes the weight.** The stance dip is 6-9 deg; Sol, Akkha and Vardorvis dip 19-33 deg.

Kaelith v2 already matches the real walks on these, and they are not what makes it stiff: foot contact share (0.65),
bounce height (3.2 % H), sway toward the stance leg, and the off hand opposed to the same-side foot (0.48).

## ATTACK: what reads as authored and impactful

Real attacks (19 sequences) against Kaelith v2's Cleave and Nova:

| measure | real range (median) | Kaelith Cleave / Nova | proof cleave / slam |
|---|---|---|---|
| snap: cycles at >= 50 % of the tip's peak speed | 3-12 (6); Sol 6-12 | **3 / 3** | 8 / 5 |
| anticipation: mean tip speed before the snap / peak | 0.03-0.25 (0.09) | 0.07 / 0.06 | 0.14 / 0.05 |
| tip peak speed, % H a cycle | 2.7-58 (26) | 48 / 30 | 52 / **79** |
| tip follow-through past the snap's end, % H | 0-48 (6.7) | 1.2 / 7.2 | 0.0 / 0.7 |
| every region's extreme within ... cycles (spread) | 9-110 (30) | **7** / 32 | 19 / 30 (motioncheck's regions: 3 / 1, see REPORT.md limit 6a) |
| chest coiled the opposite way before the strike | Sol 3 of 4, Vardorvis 2 of 3, Akkha 0 of 4, Branda 1 of 5 | yes / yes | yes / no (the slam is a pitch) |
| body weight back at the strike's onset, % H | Sol -10 to -35, Vardorvis -11, Akkha detonation -10; casts ~0 | -4.9 / -4.2 | -8.2 / -5.1 |
| weight shift into the blow, % H | Sol 22-42 (not the spear), Vardorvis 24-37, Branda melee 19 | 16 / 16 | **11.1 / 11.2** |
| tip arc path / chord (1 = a straight chop) | 1.0-4.6 (1.8) | 1.9 / 1.5 | 3.2 / 4.0 |
| tip arc sweep about the chest, deg | 6-163 (91) | 104 / 54 | 82 / 63 |
| off hand moves against the tip (cos < 0) | 10 of 19 | yes / no | weakly / no |
| 1x outline break at the snap (yaw 192 / 512) | 0.47-0.89 | 0.81 / 0.83 | 0.62 / 0.59 and 0.69 / 0.72 |

What the numbers say about the owner's [quoted words withheld] (inference, UNTESTED):
- **Kaelith's blows happen in 3 cycles.** Real heavy humanoid strikes take 6-12 (Sol), and only shorter casts and
  Vardorvis's dash take 3.
- **Kaelith's blows stop dead.** Follow-through is 1.2 % H on the Cleave.
- **On the Cleave every region peaks within 7 cycles.** That is the tightest of all 21 attacks measured.
- Together these read as a pose POP rather than a swing.
- Its coil and its weight shift into the blow are within the real range; its wind-back of the weight is not (-5 % H
  against Sol's -10 to -35).

## Rules written from this (all UNTESTED; `rig_motion.py` uses them as defaults)

**Walk**
- W-a. Roll the foot. Heel strike toe up ~18 deg, then flat by ~16 % of the stance. Heel-off from ~68 % of the stance,
  turning about the ball to ~26 deg. The ankle is raised by the depth the rolled foot would sink.
- W-b. Twist the chest against the pelvis by 10-25 deg relative, a few cycles late. Pelvis yaw 10-20 deg; pelvis roll
  ~5 deg, the swing side dropping.
- W-c. Shape the bounce. Lowest just after heel contact (~0.15-0.2 of the step), highest at ~0.75-0.8; not a sine.
  Drop 3.5-5 % H. Keep the leg long at contact so that the knee dips 15-30 deg after it. (Our proof reached only 9.6
  deg: see REPORT.md.)
- W-d. Pitch the chest 2-7 deg twice a loop, and counter it with the head (keep ~0.6-0.8 of it).
- W-e. A heavy two-handed or polearm weapon stays nearly still in the walk on Sol and Akkha (tip 3-5 % H). Its lag
  behind the hand is 0-3 cycles. Our proof's halberd swept 41 % H before I halved its swing. It now sweeps 14 % H,
  still more than Sol's or Akkha's weapons.

**Attack**
- A-a. Snap in 5-8 cycles, not 3. Peak tip speed under ~50 % H a cycle for a long weapon.
- A-b. Load the back foot in the anticipation: weight back 8-20 % H, then 15-30 % H into the blow, the pelvis leading.
- A-c. Curve the cut: weapon path / chord 1.5-3.5 through 3+ keys; coil the chest the other way for a horizontal or
  diagonal cut.
- A-d. Stagger the extremes: pelvis, chest, arm, weapon, head and cloth spread 15-40 cycles. Carry the tip on past the
  snap by 5-15 % H unless the weapon strikes the floor.
- A-e. Check the 1x outline: break >= 0.5 at the snap at yaw 192 and 512.
