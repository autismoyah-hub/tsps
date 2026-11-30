# Endgame weapons, off-hands, powered staves and crossbows (D4.1–D4.4)

Wave 2, track W2-B, 2026-11-28. **Every rule here is UNTESTED until the owner judges an asset built from it.** It
extends `research-weapons-craft` (17 items, WEAPONS-CRAFT-GUIDE.md) to 30 real items and keeps its conventions: male
worn model, figure frame x = figure's left (+), height up, front = −z; hands kit labels 27 (right) and 28 (left).

Board: `render/research-w2b-weapons-humanoids-npcs/board-02-weapons-shields-staves-xbows.png`. Data:
`data/weapons.json`. Script: `w2_weapons.py` (measure | render), which reuses `wlib.worn/arrays`,
`weapons_study.geometry/surface` and W1-A `surface_audit` read-only. Paint richness is reported to keep the
**V2-Roll lesson**: do not strip colours. The owner chose 31 colours over 9 on identical geometry.

## 1. The roster and the measured sheet

| group | item (id) | faces | length u | colours | tones/family | micro | translucent | vertex labels | priorities | attack seq (cycles) |
|---|---|---:|---:|---:|---:|---:|---:|---|---|---|
| 2H | Scythe of vitur (22325) | 788 | 261 | 14 | 9.3 | 0.55 | – | 50 | 10 | 8056 (77) |
| 2H | Soulreaper axe (28338) | 424 | 162 | 12 | 5.3 | 0.40 | – | 50 | 10 | 10171 (26) |
| 2H | Noxious halberd (29796) | **122** | 266 | **7** | 1.3 | 0.40 | – | 50 | 10 | 440 (75) |
| 2H | Elder maul (21003) | 262 | 151 | 6 | 3.3 | 0.31 | – | 50 | 10 | 7516 (76) |
| 2H | Armadyl godsword (11802) | 388 | 170 | 9 | 5.4 | 0.14 | – | 50 | 10 | 7046 (43) |
| 2H | Ancient godsword (26233) | 486 | 176 | 8 | 3.6 | 0.25 | – | 50 | 10 | 7046 (43) |
| 2H | Colossal blade (27021) | 124 | 193 | 13 | 10.8 | 0.41 | – | 50 | **10 + 11** | 407 (55) |
| 2H | Dual macuahuitl (28997) | 500 | 70 | 8 | 2.4 | 0.15 | – | **27 + 28** | 10 | 401 (38) |
| 2H | Dragon claws (13652) | 364 | 84 | 4 | 4.0 | 0.67 | – | **50 + 161** | 10 | 7527 (80) |
| 2H | Burning claws (29577) | 200 | 92 | 7 | 1.9 | 0.27 | – | 50 + 161 | 10 | 7527 (80) |
| 1H | Voidwaker (27690) | 134 | 155 | 14 | 6.8 | 0.45 | – | 50 | 10 | 390 (39) |
| off-hand | Avernic defender (22322) | 116 | 56 | 8 | 4.9 | 0.36 | – | **28** | 10 | block 1156 (62) |
| off-hand | Elidinis' ward (f) (27251) | 394 | 102 | 8 | 7.0 | 0.07 | 0.74 | 161 | 10 | 1156 |
| off-hand | Elysian spirit shield (12817) | 294 | 137 | 1 | 1.0 | 0.00 | **0.89** | 161 | 10 | 1156 |
| off-hand | Spectral spirit shield (12821) | 292 | 136 | 1 | 1.0 | 0.00 | 0.89 | 28 + 161 | 10 | 1156 |
| off-hand | Dragonfire ward (22002) | 432 | 84 | 13 | 5.0 | 0.37 | – | 161 | 10 | 1156 |
| off-hand | Twisted buckler (21000) | 208 | 54 | 14 | 6.0 | 0.21 | – | 161 | 10 | 1156 |
| bulwark | Dinh's bulwark (21015) | 400 | 171 | 13 | 8.4 | 0.59 | – | 50 + 51 + 52 | 10 | 7507 (67) |
| staff | Tumeken's shadow (27275) | 604 | 301 | 15 | 4.9 | 0.01 | 0.08 | 50 | **10 + 11** | 9493 (85) |
| staff | Sanguinesti staff (22323) | 768 | 301 | 15 | 8.0 | 0.24 | – | 50 | 10 | 1167 (38) |
| wand | Kodai wand (21006) | 94 | 91 | 6 | 2.0 | 0.61 | – | 50 | 10 | 1167 |
| staff | Volatile nightmare staff (24424) | 722 | 255 | 15 | 4.5 | 0.65 | 0.06 | 50–56, 64–66, 88 | **4** + 10 | 1167 |
| sceptre | Accursed sceptre (27665) | 596 | 172 | 17 | 4.8 | 0.40 | 0.08 | 50 + 70 | 10 | 1167 |
| wand | Eye of ayak (31113) | 296 | 106 | **37** | 5.7 | 0.48 | – | 50 | 10 | 1167 |
| crossbow | Zaryte crossbow (26374) | 266 | 69 | 6 | 5.0 | 0.27 | – | 50 | 10 | 4230 (81) |
| crossbow | Dragon hunter crossbow (21012) | 266 | 63 | 10 | 6.0 | 0.22 | – | 50 | 10 | 4230 (81) |
| bow | Webweaver bow (27655) | 416 | 194 | 15 | 7.9 | 0.10 | 0.28 | 50 | 10 | 426 (58) |
| thrown | Toxic blowpipe (12926) | 145 | 98 | 7 | 4.4 | 0.44 | 0.37 | 50 | **0** + 10 | 5061 (83) |
| thrown | Eclipse atlatl (29000) | 154 | 125 | 10 | 3.5 | 0.34 | – | 50 + 161 | 10 | 11057 (64) |
| bow | Twisted bow (20997) | 380 | 162 | 10 | 7.7 | 0.50 | – | 50 | 10 | 426 (58) |

Stances are each item's own server rows (TSPS `item-gameplay.json`, the RSProx-checked audit): scythe 8057, soulreaper
10169, godswords 7053, elder maul 7518, colossal 9460, bulwark 7508, Shadow 9494, crossbows 4591, others 808/813.

## 2. Labels and priorities: correcting the brief

- **L1. Weapon-slot models are labelled 50 on every vertex (face label 29), not 27/28.** That holds for 27 of the 30.
  The hand labels 27/28 belong to the body kit; the client merges the item and moves label 50 with the weapon bone.
  - Hand labels appear only where the item must follow both hands as separate pieces: the dual macuahuitl (27 + 28)
    and the Avernic defender (28).
  - Claws and the atlatl put the off-hand piece on **161**, the shield label. A 2-slot weapon paints its left-hand
    half as an off-hand.
- **L2. Shields and wards use 161 (face 55),** the defender uses 28 (face 16), and the spectral shield mixes 28 + 161.
- **L3. Extra labels mean moving parts.** Bulwark 50 + 51 + 52 (the folding shield plates); Volatile nightmare staff
  50–56, 64–66 and 88 (the animated orb cage); Accursed sceptre 50 + 70.
- **P1. Priority 10 on every opaque face of every item** (W1-B §4.1: arms and held items at 10 sort by depth against
  the body).
  - Priority 11 holds the glow over the weapon: Shadow's 48 translucent gold faces (alpha 140, L 66) and Colossal
    blade's 26 inlay faces.
  - Priority 4 holds the Volatile staff's 12 near-invisible (alpha 254) core faces, so they draw behind.
  - Priority 0 holds 2 blowpipe faces.
  - Rule: **opaque 10; glow or inlay meant to sit on top 11; a hidden or behind layer below 10.**

## 3. D4.1 Two-handed heavy melee

- **G1. Bind pose:** the long axis is level (elevation 0–1°; Noxious 25°, Colossal 16°) and runs front-back
  (azimuth 0°). The right hand (27) sits 0.1–4.4 u from the surface.
- **G2. Grip station** (fraction of the length from the butt):
  - scythe 0.50 (mid-shaft, a two-handed pole);
  - Noxious 0.42;
  - godswords 0.30–0.33;
  - soulreaper 0.32;
  - elder maul 0.17;
  - colossal blade 0.14.
  So a sword-type 2H is gripped near the pommel and a pole-type near its middle.
- **G3. Thinnest member at 1×** (`members.broad_min`):
  - The scythe snath is 4.1 u, and the godswords 1.9–2.0 u.
  - The Noxious and Soulreaper hafts are 0.7–1.1 u, under a pixel at 1× (3.85 u per px).
  - Real 2H weapons let the haft vanish at 1× and keep the head large: blade length 151–266 u, thickness 10–35 u.
- **G4. Budget and paint vary widely, so do not cap.**
  - Faces run 122 (Noxious) to 788 (scythe); colours 6–14; tones per family 1.3–10.8.
  - The 2024 Noxious halberd is 122 faces and 7 colours. The scythe carries micro-tonal ramps (0.55) on 788 faces.
  - V2-Roll (31 colours, tpf 12, micro 0.62) sits above the 2H range on colours and inside it on micro share. Keep it
    that way: a rich hero weapon is legitimate (Eye of ayak 37 colours).
- **G5. Attack reach.**
  - `top_over_head` (the item's top minus 196 u, the figure's crown) at 5 attack frames peaks between +25 and +85 u:
    maul +85, colossal +68, soulreaper +59, Noxious +55, godswords +50, scythe +41. It drops to −141 u at the maul's
    smash.
  - The forward share of the item's depth swings between 0.15 and 0.86 through the attack. The maul goes from 0.72
    (wind-up behind) to 0.16 (over the shoulder) to 0.84 (smash in front).
  - Attacks last 26–80 cycles (godswords 43, scythe 77).

## 4. D4.2 Shields and off-hands (left-hand bind, extending the V2 roll check)

| item | plate normal vs +x | centre outboard of hand | centre front of hand | inner face vs hand x | walk/run label-161 offset from hand (x, h, z) |
|---|---:|---:|---:|---:|---|
| Elidinis' ward (f) | 0° | 9 u | −1 u | −9 u | (8.3–8.9, 2–6, −0.2–5) |
| Elysian | 2° | 11 | −1 | −7 | (10.6–11.1, −2–0.5, −3–3.5) |
| Spectral | 7° | 8 | −5 | −8 | label-161 part only |
| Dragonfire ward | 0° | 17 | +1 | −8 | (16.4–16.9, 2–4, −3–2) |
| Twisted buckler | 0° | 6 | +1 | −5 | (5.8–6.2, 3–6.5, −2–6.5) |
| Avernic defender | (hand-shaped, labels 28) | −2 | +7 | −11 | rides the hand |

- **S1. The plate faces +x (outward), 0–7° off,** with its centre 6–17 u outboard of the left hand. The inner face
  sits 5–11 u *inside* the hand's x: the grip passes through the plate. This is the shield version of the V2 roll
  check.
  - Test: in the bind pose the plate normal must point to +x within 10°.
  - Test: in walk, run and block the label-161 centroid must stay outboard (+x) of hand 28. Real: +5.8 to +17 u in
    walk and run. During block 1156 the Elysian and the ward swing to −0.6 to +6 u, in front of the body (z −8 to −16).
- **S2. Spirit shields are one colour, 89 % translucent.** Elysian: alpha 75/150, L 84, hue 35. Spectral: alpha
  75–125, L 68, hue 42–43. The emblem is geometry, not paint. Elidinis' ward is 74 % translucent at L 61 around an
  opaque frame.
  - Rule: an energy core is a translucent shell (alpha 75–150) at priority 10 inside an opaque rim. It is not a
    textured face.
- **S3. Arm clearance is measured, not drawn.** The asset_pose box for an outfit is the union of both held items, so I
  could not read an inner-edge clearance from it. The label-161 offsets above are the measure. The board's 8-yaw
  block row is the visual check.

## 5. D4.3 Powered staves and wands

- **ST1. Head and glow layering:**
  - Shadow: opaque gold head, plus 48 translucent faces at priority 11 (alpha 140, L 66, s7) drawn over it.
  - Accursed sceptre: 8 % translucent at L 84.
  - Volatile: 12 hidden core faces at priority 4.
  - Sanguinesti: an **opaque** red orb (0 % alpha) with an 11-tone ramp.
  - Rule: an orb reads by its ramp or by a priority-11 translucent shell, never by a flat bright blob.
- **ST2. Staves are long (255–301 u),** held at 0.41–0.46 of their length, tilted 20–28° from level at bind. Wands are
  91–172 u long, gripped near the butt (Kodai 0.74 from the head end, Eye of ayak 0.17 from the butt).
- **ST3. Cast sequences:** 1167 HUMAN_CASTWAVE_STAFF, 38 cycles, is shared by Sang, Kodai, Volatile, Accursed and Ayak.
  Shadow has its own 9493, 85 cycles, with its own stand 9494. In the 8-yaw cast row the staff head stays above the
  figure at every yaw.
- Caveat: the 8-yaw cells clip the top of the 301 u staves at this zoom (board flaw, noted).

## 6. D4.4 Crossbows, bows and thrown (rear-fire check from 8 yaws)

`fwd` is the share of the item's depth (along −z) in front of the gripping hand, at 5 frames of the attack. It does
not depend on the camera.

| item | fwd through the attack | reading |
|---|---|---|
| Zaryte crossbow | 0.93, 0.76, 0.27, 0.68, 0.95 | aimed forward at release (frame 0 and the end); 0.27 is the reload tilt |
| Dragon hunter crossbow | 0.95, 0.64, 0.26, 0.56, 0.98 | same pattern |
| Twisted bow | 0.48, 0.43, 0.44, 0.39, 0.46 | the bow is centred on the hand, limbs vertical; the V2 limb-curve cosine is the right test for bows |
| Webweaver bow | 0.38–0.42 | same as a bow |
| Toxic blowpipe | 0.20, 0.81, 0.82, 0.81, 0.20 | raised to the mouth and pointed forward while firing |
| Eclipse atlatl | not measured | asset_anim returned no rows for seq 11057 (skeletal); visual only |

- **R1. Crossbow test (proposed):** fwd ≥ 0.85 at the release frame and the final frame of 4230; the reload dip
  (0.26–0.27) is normal.
- **R2. Bow test:** keep V2's limb-curve cosine. fwd sits near 0.4–0.5 for any bow and does not detect a reversed
  limb.
- **R3. 1H vs 2H ranged.** Crossbows are worn `[3, -1, -1]` (1H; a shield may be worn). Bows, the blowpipe and the
  atlatl are `[3, 5, -1]` (2H). The crossbow bind lies across the body (its long axis is the prod, azimuth −90°/180°,
  grip 0.52–0.55).

## 7. What this means for our next weapon (UNTESTED)

- Export the worn weapon with labels 50/29 and priority 10. Use 161/55 for a plate off-hand and 27 + 28 only for a
  true dual-wield. Put a glow shell at priority 11.
- 2H sword-type: grip 0.14–0.33 from the butt. Pole-type: 0.42–0.50. Keep the head ≥ 10 u thick, and expect the haft
  to vanish at 1×.
- Shield: plate normal +x within 10°, centre 6–17 u outboard of hand 28, the label-161 centroid outboard through walk
  and run. Energy core as a translucent alpha-75–150 shell in an opaque rim.
- Crossbow: run the fwd test on 4230 (≥ 0.85 at release and end) in addition to the 8-yaw visual.
- Paint: keep tonal ramps; real 2H weapons reach micro 0.55 and up to 14 colours, and hero items 37.

Not checked:
- female worn models;
- ground models and icons (covered in research-weapons-craft);
- the atlatl's motion numbers;
- shield arm clearance as a pixel or mesh test;
- live TSPS.
