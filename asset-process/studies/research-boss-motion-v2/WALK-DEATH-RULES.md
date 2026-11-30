# WALK-DEATH-RULES: walk, death and idle craft for `skelanim` bosses

**Every rule here is UNTESTED.** No owner verdict is tied to any of them yet. They come from measuring seven real
end-game bosses: Branda 12596, Tekton 7541, Sol Heredit 12821, Akkha 11789, Vardorvis 12223, Nex 11278 and Araxxor 13668.
Arm B (Kaelith, sitting 2026-11-30-g, motion "No") is used throughout as the worked counter-example. The numbers are in
`data/wd-*.json`, the definitions are in `wd_measure.py`, and the checker is `walkdeathcheck.py`. Arm B was measured
before the gate thresholds below were written, so the "Arm B fails, real bosses pass" result is partly circular. A gate
is a prompt to look at the film. Only the owner's judgment of the render is acceptance.

Units: H = the standing body height. One cycle = 20 ms, and one server tick = 30 cycles. A "unit" is one stored classic
rotation step: 256 per turn, about 1.4 degrees.

Rig names: **A1** = a classic humanoid (Branda, Tekton, Nex, Arm B). **B1** = a beast with many legs (Araxxor). Weighted
rigs (Sol, Akkha, Vardorvis) are kept for comparison; they key every cycle.

---

## WALK (W1–W6)

The NPC moves 128 units per 30 cycles (4.27 units per cycle) while the walk plays in place. Everything in a walk is a
consequence of that one number.

### W1 Cadence law: one hold pattern per STEP, repeated identically for left and right
- Branda repeats `3,3,3,3,3,4,4,4,3` for each 30-cycle step. Tekton uses all 3s. Nex repeats `2,3,3,3,2,2,2,3,3,3,2,2`
  for each step. Araxxor alternates 3,2.
- The hold pattern's period must divide the step (half the loop). Holds come from {3}, {3,4} or {2,3}. The CV of the holds
  is at most 0.20 (the real maximum).
- Arm B uses `3,2,4,3`, a 12-cycle period, against a 30-cycle step. Its left step takes 29 cycles over 10 frames and its
  right step 31, with a different rhythm. Its hold CV is 0.24 and it mixes three hold values. The two steps do not match:
  this is the stutter.
- Recipe: a 60-cycle loop is 2 steps of 30. Use 10 frames of 3 per step, or Branda's 9 frames. Key the RIGHT step and
  mirror it for the left, so frame k and frame k + n/2 are mirror poses with the same holds.

### W2 Stride phase table: four poses per step, the planted foot ON the floor for about half the loop
| phase (per step) | share of the step | planted (stance) leg | swing leg | pelvis |
|---|---|---|---|---|
| Contact | 0 % | heel down in front, knee almost straight | toe leaving the floor behind | **lowest** |
| Down | ~15–25 % | knee bends to take the weight; foot flat | lifts, knee folds | lowest point just after contact |
| Passing | ~50 % | straight under the hip | passes the stance leg, highest lift | **highest** |
| Up | ~75 % | pushes off, heel rises | reaches forward, knee opens | rising, then falling into the next contact |

- **Ground contact.** A planted foot stays within 1 % H of the floor for at least 50 % of the loop. Real: Branda 0.60,
  Tekton 0.70, Sol 0.84, Akkha 0.80, Vardorvis 0.79. Nex 0.16 is the exception: a winged, hovering step.
- **Flat stance.** The sole's height wobble during its stance half is at most 1 % H. Real median 0.5 %.
- **Arm B fails both.** Its feet touch the floor 12 % of the loop. The "planted" foot hovers about 3 % H (19 units) above
  the floor and drifts 4.7 % H up and down during stance (`board-v2-walk.png`, sole curves). Mechanism: the root bounces
  20 units (`root.move y 25 -> 5 -> 25`), while the stance shin is held at a constant 8 units for frames 7–16. The stance
  leg never extends to keep its foot down, so the whole leg rises with the root.
- Recipe: animate the root's bounce first (W3). For every stance frame, solve the stance leg so the sole stays on the
  floor: thigh, shin and ankle counter-turn, as in `research-boss-motion/plantleg.py` and MOTION-RULES M5. Recheck with
  `walkdeathcheck.py`: the `ground_frac` and `stance_flat_pct` lines.

### W3 Stride length matches travel: no skating
- Over its stance, the planted foot slides backward at about the NPC's travel speed. Real ratios are 0.47–1.50 (median
  0.85). The foot's fore-aft sweep is at most 1.8 times the ground the NPC covers in half a loop (real 0.51–1.74, median
  1.41).
- **Arm B:** the sweep is 2.19 times the travel and the planted foot slides at 2.45 times travel speed. Its stride (44.5 %
  H fore-aft) is far longer than the 128 units the NPC moves per step, so in game the feet skate.
- Recipe: stride (fore-aft distance between the two feet at contact) is about the travel per step, 128 units for a
  1-tile-per-tick walker, at any boss size. A large boss takes the same tile per tick, so it needs a SHORTER relative
  stride and more knee, not a longer leg swing. Spread the stance foot's backward travel EVENLY over the stance frames,
  about 4.3 units per cycle, so it reads as planted while the NPC moves.

### W4 Pelvis bounce and sway
- The pelvis dips once per step, at contact or down, and peaks at passing. That is 2 dips per loop: a 2nd-harmonic share
  of at least 0.45 (real 0.50–0.69). The bounce is 1.7–7.4 % H (median 3.3), larger for lighter and faster bosses.
- Both steps peak alike: an asymmetry at most 0.2 (real 0.04–0.18; Arm B 0.15 is fine).
- Lateral sway runs once per loop over the stance foot. Real 0.3–9.8 % H; heavy bosses use 2–3 % H.

### W5 Torso and shoulders: carry the weight, do not swivel
- Real bosses differ a lot here. Nex counter-rotates shoulders against hips (correlation -0.99). Branda, Sol and
  Vardorvis turn hips and shoulders together. The measured yaw is noisy wherever a skirt, tabard or train sits in the hip
  band; Arm B's 53-degree "hip" yaw is its tabard and train swinging with the waist.
- Rule: give the chest a small counter-turn to the leading leg (5–10 degrees). Damp cloth such as a tabard or train
  so it lags the pelvis by 2–4 cycles, instead of swinging rigidly with the waist.

### W6 Weapon carry
- Real carried weapons keep their path smooth: energy at harmonic 3 or above is at most 0.10 (Arm B 0.01 is fine). They
  lag the arm (Branda's staff, Vardorvis's blades).
- Arm B's weapon joint is constant (`weapon.turn -8,0,12` on all 20 frames). The halberd is bolted to the swinging wrist,
  so its 1.2 H shaft swings like a pendulum fixed to the arm.
- Recipe: give the weapon joint its own small counter-swing that trails the shoulder by 2–4 cycles (secondary motion),
  so the tip arcs less than the hand.

---

## DEATH (D1–D6)

The real deaths are not one gesture. Each boss uses one of three endings:
- **Collapse to the ground**: Tekton 23 %, Sol 14 %, Vardorvis 16 %, Nex 18 % of the standing top.
- **Fade while slumping**: Branda, 81 % → 9 % opacity starting at 8 % of the length.
- **Flip over**: Araxxor, 179 degrees, legs up.

Akkha's death is a weighted alpha fade that this measure cannot see.

### D1 Four-beat storyboard (collapse deaths; times as % of the length, from Tekton, Sol, Vardorvis and Nex)
| beat | when | what the body does | evidence |
|---|---|---|---|
| 1 Stagger / recoil | 0–25 % | the hit throws the trunk back or sideways; the head snaps; the weapon arm flies wide; the knees give a little | Sol's top drops 100 → 80 % in its first frames; Nex rises to 103 % first; stagger speed ≥ 1.15 % H/cycle |
| 2 Knee buckle + weapon release | 15–50 % | **hips drop before the head** (Nex and Vardorvis: hips lead by 9 cycles); a kneel plateau at 50–80 % of the standing top; the weapon tips away or slams | Vardorvis 100 → 75 % then holds; Nex 100 → 51 % then holds; Sol plateaus at ~83 % then ~57 % |
| 3 Heavy collapse + impact | 40–75 % | the trunk falls fast to the ground; the limbs splay; the weapon lands | Tekton 85 → 23 % in about 25 cycles; Vardorvis 72 → 16 % |
| 4 Settle / optional fade | last 25–45 % | a small rebound (Nex 27 → 38 → 18.5 %), then a long held final pose; optional fade in steps | final holds 18–80 cycles; Nex fades 1.0 → 0.66 → 0.22 → 0; Tekton fades over its last 15 % |

- **Arm B:** it barely moves for its first 43 % (stagger speed 0.50 % H/cycle against a real ≥ 1.15). It then tips over
  in one drop (100 → 60 % in about 20 cycles) and creeps 60 → 44 % over the next 35 %, 1–2 units per frame on 5-cycle
  holds. It ends at 43.7 % H with no fade. It has no knee stage (hip lead 0), no impact and no rebound. The [quoted words withheld]
  count calls it 2 only because the creep is counted as a second stage.

### D2 Final state
End in one of: top at most 25 % H (prone, sprawled or kneeling-folded); a fade to opacity 0.2 or less (Branda); or a
flip of at least 150 degrees (beasts). Arm B ends at 43.7 % with opacity 0.98: none of these.
- **The fallen trunk lies ON the ground.** At the end, the lowest point of the trunk (torso and head) is at most 2 % H
  above the floor. Real collapses let it touch or sink 0.3–9 % H below the floor, where the terrain hides it: Tekton
  −0.7, Sol −3.9, Vardorvis −5.0, Nex −1.3, Araxxor −9.4.
- **Arm B: +6.3 %.** In its final pose only ONE foot (label 46) touches the floor. Pelvis, chest and head hang 12–20 %
  H in the air: a rigid plank tilted 78 degrees, resting on its toe (`board-v2-death.png`; the death film). Cause: the
  build's automatic ground correction (`stage4_build.py:148`, `ground` with `settle_from 50`, which `skelanim` applies
  to `root.move`) raises the root until the LOWEST vertex is at the floor. The anim log shows the root lifted by up to
  122 units: `root.move y 194 -> 72`. With a body that does not bend, the lowest vertex is a toe, so the corpse is held
  up by its foot.
- Recipe: animate the collapse so the trunk itself reaches the floor (D1, D4). Clamp the ground on the TRUNK, not on the
  lowest vertex. Allow limbs, weapon and cloth to sink 3–5 % H below the floor, as real deaths do.

### D3 Pacing: fast frames DURING the fall, long holds only at the end
- The mean hold during the fall is at most 4 cycles: real Tekton 2.3, Nex 2.0 (1-cycle frames through its fall), Araxxor
  3.9, Branda 4.0. Arm B holds 4.9 during its fall (a repeating 5,4,6 pattern) and 5.0 before it.
- Recipe: holds of 3–4 in the stagger, 2–3 in the buckle, **1–2 in the collapse**, then 6+ and one long final hold of 18
  or more cycles. Do NOT use one hold pattern for the whole death.

### D4 The body bends while it falls: no plank
- At the most-tipped frame, the body is at least 12 % H off a rigid fit (real 12.8–46.7, median 17.3).
- **Arm B: 10.1 %.** It tips 78 degrees almost as one rigid block. Its legs bend only 16–27 units, and that happens late,
  in the creep.
- Recipe: the knees fold (shins 60–90 degrees) during beat 2, before the trunk falls. The arms trail the trunk by 2–4
  frames and splay at impact. The head snaps back on the stagger and drops last.

### D5 Weapon and crown separate from the body
- Real regions reach half their drop at different times: a spread of 6–66 % of the length (median about 25 %).
- Arm B spreads 10 % (15 cycles): head, torso and weapon fall together.
- Recipe: the weapon's own joint releases in beat 2. It tips away from the hand and hits the floor before the trunk. The
  crown or flame chain lags the head by 2–4 frames and keeps settling after the impact.

### D6 Settle and hold
- After the body first reaches 95 % of its drop, a small rebound or settle of 0.1–10 % H is allowed (Nex). Then hold the
  final pose for 18 cycles or more (real median 18; Nex holds 80).
- In game the NPC disappears when the death ends. Use the hold for the read, and a fade if the design wants one.

---

## IDLE (I1–I4)

### I1 Even integer steps: hold long enough that every moving joint ticks every frame
- Real classic idles change frames every 6–7 cycles (Branda), 5–6 (Nex) or 3–4 (Tekton, Araxxor). Each shown frame
  moves the body by about the same amount: speed unevenness 0.13–0.42.
- **Arm B: unevenness 0.94.** Its joints move 0–1 unit per frame on 3-cycle holds, so on some frames nothing turns and on
  others several joints tick at once. The body step per frame runs 0.03 % → 0.79 % → 0.04 % H.
- Recipe: if a joint must move less than about 1 unit per frame, LENGTHEN the holds (5–7 cycles, as Branda and Nex)
  until every moving joint changes by at least 1 unit on every frame. Never let a joint alternate 0 and 1.

### I2 A long weapon amplifies every tick: keep its tip moving evenly
- Real classic idles move the weapon tip on every shown frame: still frames 0–6 %, jump-per-frame CV 0.19–0.52.
- **Arm B:** the halberd tip is still on 6 of 30 frames and jumps up to 3.5 % H on others (CV 0.82). One unit on the
  wrist or weapon joint moves a 1.2 H halberd's tip about 2.7 % H.
- Recipe: drive the weapon from the shoulder and elbow, which have short levers. Keep the wrist and weapon joints
  constant, or ramp them in whole units on long holds.

### I3 Outline stays composed: profile break at most 0.30
- Real bipeds stay at 0.09–0.30 in both views. Arm B breaks 0.40 in profile and 0.37 front: the halberd sways too far.
- Halve the weapon's idle arc. Breathing lives in the chest and shoulders: 0.2–3 % H.

### I4 Loop seam: no duplicate frame at the wrap
- In real classic idles, the last → first step is 0.46–1.06 of the median step.
- **Arm B: 0.09.** Its last frame nearly equals its first, so the loop holds still for about 6 cycles at every wrap: a
  hitch every 1.8 s.
- Recipe: key the loop so that frame n-1 → frame 0 is a normal step. Do not end on a copy of frame 0.

---

## Attacks: one weapon rule (A1, from the same measurements)
- In real attacks, the weapon tip's fastest moment comes on or just before the body's fastest moment (median 0 % of the
  length; 22 of 23 real attacks are within +12 %). After the hit, the body's speed drops: the mean speed in the
  recovery is 0.05–0.48 of the peak (median 0.20).
- **Arm B's Eclipse Cleave:** the blade is about as fast in the recovery (tip peak at 75 % of the length) as at the
  strike (body peak at 48 %), so the measured tip peak lands +28 % late. Its recovery speed is 0.33 of the peak: inside
  the real range, but in its busy upper part. `board-v2-attack.png` shows the recovery as three or four equal jerks on
  the repeating `4,3,5,2` holds, where a real recovery eases out. With the Stage-4 note that the blade turns edge-on in
  part of the swing, the hit does not stand out from the rest of the motion. Solar Nova is +8 % (ok).
- This is the weakest finding in this study: one gate line on one attack. Look at `attack-vs-real.webp` before
  acting on it.
- Recipe: put the weapon joint's biggest change on the strike frame or frames. Then let it decelerate through the
  recovery on LONGER holds (ease out), not on a repeating hold pattern.

## Copy-paste brief addition (Stage 4 motion; UNTESTED)
> Walk: hold pattern repeats per step (W1). The planted foot is on the floor ≥ 50 % of the loop and within 1 % H during
> stance; stride ≈ 128 units per step; planted foot slides back ≈ 4.3 units/cycle (W2–W3). Pelvis lowest at contact,
> highest at passing (W4). Weapon trails the arm (W6).
> Death: four beats, stagger → knee buckle with weapon release → fast collapse → settle. Holds 1–3 during the fall. Ends at
> ≤ 25 % H or faded. Knees fold before the trunk falls (D1–D5).
> Idle: holds long enough that every moving joint ticks every frame. Weapon tip never still-then-jump. Profile break
> ≤ 0.30. No duplicate frame at the loop seam (I1–I4).
> Before submitting: `walkdeathcheck.py --submission PATH --seq stand=… --seq walk=… --seq death=…` and look at the
> `inscene_compare.py` films beside Branda and Sol. Report every FAIL line and what you saw in the film.
