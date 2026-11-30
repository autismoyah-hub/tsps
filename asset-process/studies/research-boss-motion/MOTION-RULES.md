# Stage 4 motion playbook for original end-game bosses (Track 1 and Track 2)

**Every rule here is UNTESTED.** Each is read off nine real revision-239 bosses (`MOTION.md`, `data/`) and off where
our four judged motions sit outside them. None has yet been tied to an owner verdict, and none makes a motion good:
the owner's judgment of the moving render stays the only acceptance (AGENTS.md rule 1). A number written "a-b [m]"
is the real range with the median; [quoted words withheld] is the 25th-75th centile. A cycle is 20 ms; 30 cycles are one
600 ms server tick; H is the boss's standing height; turn values are stored units (1 = 1.40625 degrees). The tools
named are `studies/research-skeleton/skelc.py` and `skelanim.py` (read only), and this folder's `motioncheck.py` and
`plantleg.py`.

Archetypes: **A1** armoured / elemental biped with a held prop (Branda, Sol, Akkha: the Eclipse Archon, Arms A and B)
and **B1** many-legged ground beast (Araxxor: Track 2). Measured references beside the work: Branda 12596 (classic,
the construction template), Tekton 7541 (classic heavy biped), Sol 12821 and Akkha 11789 (weighted, timing only),
Araxxor 13668 (classic beast).

## M1. Skeleton: two trees under a translating root (UNTESTED)

A1 humanoid + prop, as Branda's base 2400 is built (`work/tree-branda.txt`). `"order": "child-first"` (51 of 56
Branda joints, 75 of 76 Vorkath, 64 of 64 non-root Araxxor). In skelc's DESC the joints are written leaf first:

```
root      pivot [floor]        channels [move, turn, scale, alpha]   owns nothing (the floor ring / decal if any)
 |-- waist   (UPPER tree root) pivot at ~50% H                       turn          owns the belt
 |    `-- chest  ~55% H                                               turn          owns the torso
 |         |-- neck/head ~76% H  turn;  jaw/visor  turn;  crown chain 3-7 joints, turn only (pivots 79-105% H)
 |         |-- R shoulder 66% -> R elbow 50% -> R wrist 45% -> WEAPON joint (owns the whole glaive: 100-130 vertices)
 |         |                                                     `-- 2 finger joints (grip open / close)
 |         |-- L shoulder 65% -> L elbow 46% -> L wrist 35% -> SHIELD / buckler joint; hand joint
 |         `-- pauldrons x2 (turn), cape / tabard / lappet chains 2-3 joints each (turn)
 `-- pelvis  (LOWER tree root) pivot ~44% H                           turn (+ move)  owns the hips
      |-- R thigh 38-40% -> R shin 22% -> R ankle 8% -> R toe 3%       turn each
      `-- L thigh -> L shin -> L ankle -> L toe                         turn each
```

- The upper body is NOT a child of the legs and the legs are NOT children of the upper body: leaning and twisting
  the waist never moves a foot (that is how Branda keeps her feet with no foot solver).
- Give the weapon and the shield their OWN joint under the hand (Branda's staff j27 and book j34 are separate
  joints that own 126 and 133 vertices); the hand joint then only opens and closes.
- Size: 20-26 body joints + secondary chains. Real A1 bosses move 32 joints in the idle and 42-49 in attacks
  (Branda; Tekton the lean end at 11 / 18, Nex 64 / 72-78). Our sentinel had 17 blocks; the Unsettings moved 22-25
  fins by 1 unit. Aim for 30-45 joints that move in the attacks.
- Secondary loops (crown flames, embers, cape flutter) may run on their own chains with the SAME loop in every
  sequence: Branda's crown and staff flames turn 34-79 degrees in all eight of her sequences; Tekton's 22-42.
- **B1 beast (Araxxor's base 2351)**: root (translate + pitch), body, a head group of ~16 joints (mandibles, fangs,
  head), 8 legs of 3 joints each (24 leg joints), max depth 6, child-first. Each leg's tip is its "foot".

## M2. Stand / idle (UNTESTED)

| target | real band [median] (middle half) |
|---|---|
| loop length | 60-120 cycles [90] (60-90); a whole number of server ticks |
| pose change every | 3-6 cycles [4] |
| centroid bounce | 0.2-5.8% H [1.5] (0.9-2.1); head top 0.5-9.7% H [1.7], 2-13 px at 1x |
| lateral sway | 0.1-3.7% H [0.8] |
| share of the body moving | over 1% H: 39-100% [92]; over 3% H: 2-89% [44] |
| joint change per frame | 1-2 units median, 90th centile 2-5 units; nothing larger than 14 |
| snap | 1.3-4.3 [2.9]: no pops, including the loop seam |
| 1x outline | changes 0.03-0.15 [0.075] in 80 ms; mean IoU with frame 0 0.74-0.94 [0.82] |
| feet | 0-2.3% H drift [0.17]: still |

How: breathe with the chest and waist (1-2 units), counter with the head, let both arms hang and swing 1-3 units
out of phase, run the secondary chains on their loop, keep the legs and the root still. An armoured A1 sits at the
quiet end (Tekton, Sol: outline change 0.03-0.04); a creature at the loud end (the Nightmare 0.145).

## M3. Walk (UNTESTED)

60 cycles [60-120] per cycle; pose change every 2-5 cycles [3]; centroid bounce 2-13% H [4.9] (twice per cycle);
head top 2-42% H [9]; torso counter-twist 0-64 degrees [17] (Branda 27, Sol 14, Akkha 26); feet travel 20-54% H
[39] from their first position; the 1x outline changes 0.08-0.41 [0.27] in 80 ms. Snap 1.2-4.1 [2.3]: the walk is
the one evenly timed sequence. The NPC slides along the ground at its own speed while the walk plays in place, so
foot travel per cycle should match the movement per cycle (not measured here: see REPORT limits).

## M4. Attacks: timing, telegraph and the hit (UNTESTED)

| target | real band [median] | Unsetting A / B ("Neither") | sentinel (Strong!) |
|---|---|---|---|
| length | 30-330 cycles [90]; melee 60-90 (2-3 server ticks) | 120 | 56 |
| pose change every | 1-5 cycles [3]; 4 the most common classic hold, then 3, 5, 2; mix them | 4, constant | 2-10 |
| anticipation | 0-87% [43] (middle half 24-53) | 0 / 16 | 12 |
| apex hold (speed under a quarter of the hit's) | 0-74% [1]; 21 of 35 real attacks under 3% | 59 / 43 | 25 |
| strike (speed over half the hit's) | 2-27% [6]: one pose change in 26 of 35 attacks | 7 | 7 |
| recovery | 6-96% [46] | 34 | 52 |
| the hit at | 4-90% of the length [50]; extreme pose at [55] | 65 | 46 |
| snap = peak / median speed | 2.1-86 [5.7] | 6.2 / 7.8 | 13.7 |
| peak speed | 0.8-8.4 boss heights per second [3.7] | 0.68 / 0.86 | 4.4 |
| furthest vertex from stand | 35-165% H [75] | 23 / 23 | 68 |
| outline break vs stand, 1x | 0.33-0.91 [0.73], both yaw 192 and 512 | 0.35 / 0.36 | 0.69 |
| outline change in 80 ms, 1x | 0.09-0.52 [0.32] (idle: 0.075) | 0.07 / 0.07 | 0.32 |
| joint change per frame | median 2-8 units [4], 90th centile 5-33 [14.5], max up to 128 | 1 / 1-2 | 5 / 20 |
| weapon-arm joint range over the attack | 98-297 degrees (max of the arm joints) | - | 107 |

Rules:
1. **Put the hit in the middle.** About 40% of the length to wind up, ONE pose change for the hit, about 45% to
   recover. For a 60-cycle cleave: wind-up keys at cycles 0-24 (holds 4-5), a telegraph pose at 24-28 that is still
   creeping (not frozen), the strike between two frames 3-4 cycles apart at about cycle 30, the extreme just after
   (cycle 30-34), recovery 34-60 back to near stand (real attacks end a median 3.6% H, three quarters of them
   under 12% H, from stand frame 0 and let the stand absorb the rest).
2. **The telegraph is a pose, not a freeze.** Freeze only for an attack whose tell is a held stance while a
   projectile or ground marker plays (Vorkath's breath 35%, Branda's row 74%, Nex's cast 26%): the Archon's solar
   beam qualifies (visor lined over the buckler, then fire), the cleave does not.
3. **Move the whole body.** 97-100% of the body moves more than 1% H in every real attack; the body centroid drops
   or rises 6-57% H [16]; the root translates down 7-21% H and forward 11-30% H (M6). An attack that moves arms
   only reads as half an attack.
4. **Big steps.** Joints change 4 units per frame at the median and 14 at the 90th centile; the weapon arm turns
   100-300 degrees over the sequence. A 1-unit-per-frame drift (both Unsettings) is the measured form of "floaty".
5. **Break the outline by at least 0.6 at 1x** (real median 0.73) from BOTH yaw 192 and 512: the telegraph must be
   readable in one frame at played scale.
6. **Two or three attacks, distinct where the body is the tell.** Real bosses' attack apexes differ by 1 - IoU
   0.60-0.80 per boss (Tekton 0.42). Two attacks may share one body animation when the projectile and sound carry the
   difference (Akkha's ranged / magic, Vorkath's breath for three styles). For the Archon: a melee cleave (weapon
   arm leads, root lunges), a solar beam (held cast pose, apex hold 20-35%), an eclipse nova (crown and chest lead,
   arms flung out, centroid rises then drops): apex outlines at least 0.5 apart.
7. **Length in whole server ticks** (60, 90, 120 cycles) unless the server timing says otherwise; the hit lands on
   the server tick the fight file names (research-fights).

## M5. Death (UNTESTED)

60-270 cycles [150 = 3 s]. A late, fast collapse: half the vertical drop by 8-60% of the length [47], 90% by 46-87%
[76]; death snap 3-48 [5.8]. End lying low: final top height 14-115% of standing [34] (Akkha alone rises); hold the
final pose 2-80 cycles [14]. Optional fade by animated alpha (Branda, Nex and Tekton end at opacity 0.00-0.09; the
other six stay opaque). Branda sinks 144 units below the floor: terrain hides it. skelanim's "ground" option keeps a
falling body on the floor.

## M6. Planted feet: tolerance and the skelc / skelanim recipe (UNTESTED)

Tolerance from the real ones: a planted foot drifts 0-2.3% H in a stand [0.17] and 2.5-9% H in an attack that does
not step (Branda melee 2.5, Tekton crush 2.6, Araxxor jab 6.5), and lifts under 5% H. An attack that steps on
purpose moves the foot 20-36% H (Nex, Sol, Vardorvis): do it as a visible step, not a slide.

The recipe the real classic bosses use (MOTION.md 3.3, board 4):
1. **Move the body with the root's MOVE channel only.** Real attacks translate the whole-body root (Branda melee:
   down 72 units = 13% H, forward 61 = 11% H) and leave its turn at 0 (Araxxor pitches up to 30 degrees, a beast).
   Lean and twist with the UPPER tree (`waist.turn`, `chest.turn`), which the legs do not hang from (M1).
2. **Re-solve the legs at every key the root moves**: thigh, shin and ankle turn so the ankle stays where it was and
   the sole keeps its angle. With the legs' turns removed, Branda's feet would drift 9.7% H instead of 2.5%, and
   Araxxor's 32% H (lifting 32%) instead of 6.5%. `plantleg.py` gives the three numbers for one key:

```
{PYTHON} -I -B plantleg.py HIP_Y,HIP_Z KNEE_Y,KNEE_Z ANKLE_Y,ANKLE_Z DOWN FORWARD
e.g. a 370-unit Archon leg (hip -148,0 knee -81,-6 ankle -30,0), body down 30 and forward 20:
thigh.turn [-12, 0, 0]   shin.turn [50, 0, 0]   ankle.turn [-38, 0, 0]   (foot error 1.4 units)
```
   Put those three values in the SAME skelanim key as `root.move [0, DOWN, -FORWARD]` (skelanim's +y is down), for
   each leg, at every key where the root moves; interpolation between two solved keys drifts a little (real ones
   drift 2.5-6.5% H). Use the rest pivots of YOUR rig (`rig.json` / the mesh). The calculator is planar (x turns);
   a foot turned out by a y turn needs its own solution.
3. **Check with motioncheck**: `foot drift` under 3% H on stand and on non-stepping attacks, with `--feet` naming
   the sole labels.
4. B1 beasts: the same per leg tip (Araxxor keeps 8 tips within 6-9% H while its body drops 16-20% H and lunges).
   A quadruped may instead re-plant (Vorkath's paws move; the legs are the motion): then each re-plant is a step.

## M7. Follow-through (UNTESTED)

On a classic skeleton every joint changes on the same cycle, so overlap is made by WHERE each joint is, frame by
frame: different parts reach their extreme on different frames. Real attacks: only 13% (arms) to 31% (legs) have a
region at its extreme on the torso's cycle; arms -4.5 cycles median from the torso (middle half -11.5 to +15.5),
head and props 0 (-10 to +16). Sol's spear: torso, then spear +9, legs +12, arms +18 cycles; Vorkath's breath: head
and wings 32 cycles before the body. All four of our attacks put every region's extreme on ONE cycle (Unsetting A:
head 52 cycles early). Rule: lead with the hips / root (anticipation), the weapon arm and prop reach their extreme 3-9
cycles after the torso's, trailing parts (crest, cape, lappets, buckler) 6-18 cycles after; secondary flames keep
their own loop.

## M8. Anti-patterns for the Stage 4 Teacher Gate (UNTESTED thresholds)

Run `motioncheck.py` on the build (it prints the real band beside every number; `LOW`/`HIGH` = outside every real
sequence of that kind; `low`/`high` = outside the real middle half). Look at the moving 1x render as well; these are
prompts to look, not passes.

**Which marks mean something (leave-one-boss-out, `bm_separation.py`, `data/separation.json`).** Each real boss is
idiosyncratic: checked against the other eight, a real boss collects 22-31 `LOW`/`HIGH` marks over its stand, walk,
death and timing lines (Tekton's quiet idle and compact swings, Sol's per-cycle keys, Akkha's rising death). So a
COUNT of marks is not a verdict. On the ATTACK lines below, though, a held-out real attack is outside the other
eight bosses on only 0-3 of 35 attacks per measure, while both Unsettings are `LOW` on six to eight of them and the
sentinel (Strong!) on none of them:
peak speed (Unsetting A), furthest pose and furthest vertex, outline break at yaw 512, 80-ms outline change, joint
step median and 90th centile. Those are the Stage 4 gate lines; the rest are descriptions.

| anti-pattern | what motioncheck shows | measured on |
|---|---|---|
| floaty / half-speed attack | joint step median under 2 units or 90th centile under 5 (outside every real attack); peak speed under 1.6 %H/cycle (outside), under 4.2 (real lower quarter: look hard) | Unsetting A, B: steps 1 / 1-2; peak 1.35 / 1.73 %H/c |
| half-amplitude attack | furthest vertex under 35% H; mean pose distance under 17% H; outline break at yaw 512 under 0.46; 80-ms outline change under 0.09 (all outside every real attack) | Unsettings: 23%, 7-11%, 0.27-0.28, 0.06-0.07 |
| sine-wave drift (no hit) | constant holds AND snap under 3 AND strike over 20% of the length | (real: holds mixed in 84% of classic sequences) |
| frozen telegraph that is not a cast | apex hold over 35% on a melee | Unsetting A 59%, B 43% |
| frozen torso, flapping arms | under 90% of the body moving over 1% H in an attack; root and waist ranges 0 | (real: 97-100%) |
| everything peaks together | every region's extreme on one cycle (bm_lag.py) | all four of ours |
| sliding feet | foot drift over 3% H in stand or a non-stepping attack | Unsettings 4.3 / 2.4 in stand (floating, no feet) |
| idle pops / loop seam | stand snap over 4.3; stand step max over 14 units | Unsetting A 11, B 5.2; sentinel 14 (its spinning rings) |
| statue idle | stand outline change under 0.03 at 1x and under 40% of the body moving over 1% H | Unsetting B 0.024 |
| indistinct attacks | two attacks whose apex outlines differ by 1 - IoU under 0.3 without a different projectile / sound | (real closest pairs 0.29-0.72 where the body is the tell) |

## Copy-paste brief addition: Stage 4 (rigging and animation) of a boss (UNTESTED)

> **Stage 4 motion targets (UNTESTED, from `studies/research-boss-motion/MOTION-RULES.md`; the owner's judgment of the
> moving 1x render is the only acceptance).** Build the skeleton with `skelc.py` child-first, with a translate-only
> whole-body root and TWO trees under it: the upper body from a waist joint at ~50% H, and the legs from a pelvis at
> ~44% H (Branda's base 2400 is the template). Give the weapon and the shield their own joints under the hands.
> Author with `skelanim.py`: stand 90 cycles (60-120), pose changes every 3-6 cycles, chest/waist 1-2 units, head
> top bob 1-5% H, feet still; walk 60 cycles, bounce ~5% H twice a cycle, torso counter-twist ~15-25 degrees.
> Each attack 60-90 cycles (whole server ticks): ~40% anticipation that creeps rather than freezes, the hit in ONE
> pose change at about the middle, the extreme just after, ~45% recovery; holds mixed from 2-5 cycles; joints move
> 4 units per frame typically and 15-30 at the hit; the weapon arm turns 100-300 degrees over the attack; the root
> moves the whole body down 7-21% H and forward 10-30% H while `plantleg.py` re-solves thigh / shin / ankle at every
> such key so the feet stay within 3% H. Lead with the hips; the weapon reaches its extreme 3-9 cycles after the
> torso, trailing parts 6-18 after. Make the 2-3 attacks' apex outlines differ (1 - IoU 0.5+ at 1x) unless a
> projectile carries the difference, and break the standing outline by 0.6+ at 1x from yaw 192 and 512. Death 120-180
> cycles: upright struggle, half the drop after ~45% of the length, settle low (top ~35% of standing), hold ~15
> cycles. Before showing it, run `motioncheck.py` and report every `LOW`/`HIGH` line and what you did about it,
> render the moving 1x preset beside Branda (12596) and Tekton (7541), and say plainly what is worse than them.
