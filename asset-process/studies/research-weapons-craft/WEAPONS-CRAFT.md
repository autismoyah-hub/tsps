# WEAPONS-CRAFT: how 17 real endgame weapons and off-hands are built (revision-239 cache)

Research track #2, 2026-11-28. Folder `{ROOT}/studies/research-weapons-craft/`; proofs in
`{ROOT}/render/research-weapons-craft-proof/`. Every number below comes from `weapons_study.py` (data in
`data/weapons.json`, `data/anim.json`, `data/icons.json`, tables in `data/tables.md`). Every picture was drawn by the
client's own code. **The rules in section 9 are UNTESTED**: no asset made with them has been judged by the owner.

Coordinates: game units (128 to a tile). WORLD = (x, up, z) with the figure's right at -x and its front at -z
(itemlib.py's convention; the cache stores y down). "At 1x" = the default zoom on the faithful rig, about 3.8 units per
pixel; "close" = the vanilla inner zoom limit (1.75x), about 2.2 units per pixel.

## 1. The study set (all ids verified in the cache and in the TSPS server's item table)

| class | items |
|---|---|
| bow | Twisted bow 20997, Bow of faerdhinen 25865, Venator bow 27610, Dark bow 11235 |
| 2h | Scythe of vitur 22325, Soulreaper axe 28338, Tumeken's shadow 27275, Elder maul 21003 |
| 1h | Osmumten's fang 26219, Ghrazi rapier 22324, Blade of saeldor 23995, Voidwaker 27690 |
| shield / off-hand | Elysian spirit shield 12817, Dragonfire ward 22002, Twisted buckler 21000, Elidinis' ward (f) 27251, Avernic defender 22322 |

Sequences: stand/walk/run/block from the server's `item-gameplay.json`; attack = the sequence the real item plays
(names from `sequence-names.json`): bows 426 `HUMAN_BOW` (Venator 9858 `..VENATOR01_SHOOT`), Scythe 8056
`SCYTHE_OF_VITUR_ATTACK`, Soulreaper 10172 `ANCIENT_AXE_CRUSH`, Shadow 9493 `TOA_SOT_CAST_B` (and 1167 `HUMAN_CASTWAVE_STAFF`),
Maul 7516, Fang 9471, Rapier 8145, Saeldor and Voidwaker 390, shields block 1156 / 424. **The server's own combat-style
table uses generic sequences for several of these** (Scythe 440, Soulreaper 395/401, Shadow 0, Venator 426): a server row
for a new weapon must name its own attack sequence, or it plays the generic one. Elidinis' ward (f) has no stand/walk row
in the server table (defaults used here).

## 2. Hand attachment, slots and labels (the rig facts)

| item | slot / hides | vertex labels | face labels | priorities | bind elev / az (deg) | grip from near end | hand to long axis (u) |
|---|---|---|---|---|---|---|---|
| Twisted bow | 3 / [5] | 50 x190 | 29 | 10 | 0 / 180 | 0.50 | 3.0 |
| Bow of faerdhinen | 3 / [5] | 27 x200 | 15 | 10 | 15 / 0 | 0.50 | 5.5 |
| Venator bow | 3 / [5] | 27 x130, 50 x4, 70 x8 | 15, 29 | 10 | 0 / 180 | 0.49 | 10.3 |
| Dark bow | 3 / [5] | 27 x214 | 15 | 10 | 16 / 0 | 0.50 | 0.9 |
| Scythe of vitur | 3 / [5] | 50 | 29 | 10 | 1 / 1 | 0.50 | 4.9 |
| Soulreaper axe | 3 / [5] | 50 | 29 | 10 | 1 / 0 | 0.32 | 2.3 |
| Tumeken's shadow | 3 / [5] | 50 | 29 | 10 (556), 11 (48 alpha faces) | 28 / 0 | 0.41 | 0.2 |
| Elder maul | 3 / [5] | 50 | 29 | 10 | 0 / 0 | 0.17 | 0.9 |
| Osmumten's fang | 3 / [] | 50 | 29 | 10 | 1 / 180 | 0.13 | 0.3 |
| Ghrazi rapier | 3 / [] | 50 | 29 | 10 | 0 / 180 | 0.13 | 1.0 |
| Blade of saeldor | 3 / [] | 50 | 29 | 10 (238), 4 (24 alpha faces) | 2 / 0 | 0.16 | 1.6 |
| Voidwaker | 3 / [] | 50 | 29 | 10 | 9 / 180 | 0.17 | 3.0 |
| Elysian spirit shield | 5 / [] | 161 | 55 | 10 | plate faces +x (2 deg) | | centre 11 u outboard |
| Dragonfire ward | 5 / [] | 161 | 55 | 10 | plate faces +x (0 deg) | | centre 17 u outboard |
| Twisted buckler | 5 / [] | 161 | 55 | 10 | plate faces +x (0 deg) | | centre 6 u outboard |
| Elidinis' ward (f) | 5 / [] | 161 | 55 | 10 | plate faces +x (0 deg) | | centre 9 u outboard |
| Avernic defender | 5 / [] | 28 x64 | 16 | 10 | 0 / 180 (a 1h shape) | 0.26 | 1.8 |

What this says:
- **Which hand.** The standard male hands kit (model 176) carries label 27 on the hand at (-30.8, 96.3, 0.7) and 28 on
  the hand at (30.8, 96.3, 0.7). Every weapon, bows included, sits on the label-27 hand (-x, the figure's right in
  itemlib's convention); every off-hand on the label-28 hand. Hand centroid to the model's surface: 0.1-7.0 u
  (to the nearest VERTEX 2.4-9.5 u: a long shaft can have no vertex near the fist, so the checker uses the surface).
- **Two real label schemes, both whole-model.** (a) Every vertex label 50 (face label 29): the dedicated weapon label,
  which the player skeleton lists in the whole-body, right-arm and hand groups (FINDINGS 18). 12 of 12 non-bow weapons,
  the Twisted bow. (b) Every vertex label 27 (face 15) = the hand's own label: Bow of faerdhinen, Dark bow; the Venator
  bow is 130 x 27, 4 x 50 and 8 x 70 (label 70 on 8 vertices: a part that some bow sequence moves separately; not
  examined further). Shields: every vertex 161 (face 55), or the left hand's own 28 (face 16) for the Avernic defender.
  No real item mixes labelled and unlabelled vertices. Face labels pair 1:1 with the vertex scheme (29/15/55/16).
- **Slot.** Bows and 2h weapons are `wear_positions [3, 5, -1]`: worn in 3 and blanking the shield slot 5 (that is
  what makes them two-handed; the server's `doubleHanded` flag is separate and missing on the Venator and Soulreaper
  rows). 1h weapons `[3, -1, -1]`; off-hands `[5, -1, -1]`.
- **Priority.** Every opaque face of all 17 items is priority 10. Only translucent faces deviate: Tumeken's shadow's 48
  alpha-140 glow faces on 11 (drawn over the staff), Blade of saeldor's 24 inner crystal faces on 4 (drawn under).
- **Bind pose.** The weapon lies **level** (elevation 0-16 deg; the Shadow 28) along the **front-back axis**
  (azimuth within 1.2 deg of +-z) in the hanging hand. The animations raise it; nothing is modelled upright.
  1h weapons point their blade forward (-z) with the grip 0.13-0.17 of the length from the pommel; bows are gripped at
  mid-length (0.49-0.50); 2h shafts 0.17 (Maul) to 0.50 (Scythe, whose blade sweeps both ways). The long axis passes
  0.2-5.5 u from the hand centroid (Venator 10.3: its string pulls the axis).
- **Off-hand plates** face outward (+x) within 2 deg, centre 6-17 u outboard of the hand, and the inner face reaches
  5-11 u INSIDE the hand's x: the plate wraps the forearm; there is no gap (board 02, rear 3/4 row).

## 3. Behaviour through stand, walk, run, attack, block (posed by the client: craft_pose.exe, all frames)

| item | seq stand / walk / run / attack / block | attack frames (ticks) | lowest (u) | highest (u) | furthest forward (u) |
|---|---|---|---|---|---|
| Twisted bow | 808 / 819 / 824 / 426 / 424 | 10 (58) | 47 | 251 | 96 |
| Bow of faerdhinen | 808 / 819 / 824 / 426 / 424 | 10 (58) | 51 | 234 | 92 |
| Venator bow | 9857 / 9859 / 9860 / 9858 / 424 | 7 (40) | 69 | 201 | 78 |
| Dark bow | 808 / 819 / 824 / 426 / 424 | 10 (58) | 16 | 267 | 110 |
| Scythe of vitur | 8057 / 819 / 824 / 8056 / 435 | 22 (77) | **-22** | 247 | 203 |
| Soulreaper axe | 10169 / 10170 / 11170 / 10172 / 424 | 10 (29) | **-22** | 269 | 154 |
| Tumeken's shadow | 9494 / 1703 / 1707 / 9493 / 424 | 17 (85) | **-10** | 364 | 152 |
| Elder maul | 7518 / 7520 / 7519 / 7516 / 7517 | 19 (76) | **-17** | 281 | 179 |
| Osmumten's fang | 809 / 819 / 824 / 9471 / 424 | 14 (49) | 47 | 266 | 177 |
| Ghrazi rapier | 809 / 819 / 824 / 8145 / 4177 | 16 (58) | 58 | 244 | 184 |
| Blade of saeldor | 809 / 819 / 824 / 390 / 424 | 10 (39) | 61 | 261 | 161 |
| Voidwaker | 808 / 819 / 824 / 390 / 424 | 10 (39) | 74 | 269 | 175 |
| Elysian spirit shield | 808 / 819 / 824 / - / 1156 | 17 (62) | 39 | 209 | 112 |
| Dragonfire ward | 808 / 819 / 824 / - / 424 | 8 (63) | 61 | 220 | 110 |
| Twisted buckler | 808 / 819 / 824 / - / 424 | 8 (63) | 78 | 207 | 93 |
| Elidinis' ward (f) | 808 / 819 / 824 / - / 424 | 8 (63) | 59 | 221 | 114 |
| Avernic defender | 808 / 819 / 824 / - / 424 | 8 (63) | 84 | 194 | 81 |

- **Real 2h weapons go through the ground.** The Scythe's blade is 13 u below the ground in all 12 frames of its own
  stand (8057), -21 in walk; the Soulreaper (-22) and Maul (-17) on impact; the Shadow's foot -10 in block. Bows and 1h
  weapons stay above 16 u. Ground crossing is part of the real look, not a defect (the checker does not test it).
- **2h weapons bring their own stand/walk/run** (Scythe 8057; Soulreaper 10169/10170/11170; Shadow 9494/1703/1707; Maul
  7518/7520/7519; Venator 9857/9859/9860). Bows, 1h and off-hands use the generic 808 or 809 stand and 819/824. A new
  2h weapon without its own stand set will hang from the hand the way the bind pose holds it.
- Every weapon follows the hand in every frame (whole-model labels); proof for our own model:
  `selftest-1h-held.png` (section 8).

## 4. Silhouette, proportion and 1x readability

Worn model, measured along its own principal axes (L >= W >= T). "Members" = cross-sections cut at 48 stations along
the long axis, per connected shell, measured across the section itself (a diagonal limb or string is measured across
its own width); p10 = the thinnest tenth of all sections (tips excluded by the percentile, not by hand).

| item | faces | L x W x T (u) | members p10 broad / narrow (u) | p10 broad at 1x (px) | solidity broad / edge |
|---|---|---|---|---|---|
| Twisted bow | 380 | 162 x 36 x 8 | 11.9 / 4.9 | 3.1 | 0.46 / 0.81 |
| Bow of faerdhinen | 394 | 150 x 49 x 13 | 5.0 / 4.5 | 1.3 | 0.40 / 0.71 |
| Venator bow | 272 | 128 x 32 x 12 | 2.0 / 0.0 | 0.5 | 0.44 / 0.49 |
| Dark bow | 420 | 209 x 62 x 22 | 8.1 / 7.6 | 2.1 | 0.28 / 0.53 |
| Scythe of vitur | 788 | 261 x 117 x 35 | 5.5 / 4.8 | 1.4 | 0.26 / 0.50 |
| Soulreaper axe | 424 | 162 x 69 x 10 | 5.5 / 2.2 | 1.4 | 0.38 / 0.67 |
| Tumeken's shadow | 604 | 301 x 48 x 54 | 5.9 / 5.8 | 1.5 | 0.38 / 0.39 |
| Elder maul | 262 | 151 x 48 x 28 | 4.6 / 4.0 | 1.2 | 0.42 / 0.48 |
| Osmumten's fang | 186 | 149 x 24 x 12 | 4.0 / 2.0 | 1.0 | 0.53 / 0.62 |
| Ghrazi rapier | 94 | 128 x 25 x 20 | 2.2 / 2.2 | 0.6 | 0.39 / 0.46 |
| Blade of saeldor | 262 | 138 x 27 x 6 | 6.0 / 2.0 | 1.6 | 0.50 / 0.68 |
| Voidwaker | 134 | 155 x 38 x 6 | 5.5 / 1.2 | 1.4 | 0.43 / 0.80 |
| Elysian spirit shield | 294 | 137 x 83 x 23 | 3.5 / 2.0 | 0.9 | 0.55 / 0.44 |
| Dragonfire ward | 432 | 84 x 68 x 36 | 6.0 / 0.0 | 1.6 | 0.79 / 0.67 |
| Twisted buckler | 208 | 54 x 40 x 20 | 9.5 / 4.2 | 2.5 | 0.92 / 0.65 |
| Elidinis' ward (f) | 394 | 102 x 79 x 21 | 4.4 / 2.0 | 1.1 | 0.60 / 0.55 |
| Avernic defender | 116 | 56 x 18 x 14 | 1.7 / 0.9 | 0.4 | 0.51 / 0.62 |

- **Spans.** Bows 128-209 u (1.0-1.6 tiles), 2h 151-301 u (the Shadow is 1.5 figure heights), 1h 128-155 u, shields
  54-137 u. Ground models of the largest 2h weapons are SMALLER than their worn models (Scythe 0.59, Shadow 0.55).
- **Thickness: real endgame weapons are thin at 1x and accept it.** The p10 member is 1.7-11.9 u: 0.4-3.1 px at the
  default zoom. Thin members read at the close zoom (2.2 u/px) and as a continuous 1 px line at 1x because the client
  rasterises every triangle; nothing real is thicker [quoted words withheld]. The one hard floor: the thinnest real long strip
  is the Venator's string, **a flat ribbon 2 u wide and 0 u thick** (a single plane, both sides drawn by the other
  faces' winding). Nothing real is narrower than 1.7 u at p10.
- **Silhouette.** Weapons are open, branching shapes: broad-view solidity 0.26-0.53 (Scythe 0.26, Dark bow 0.28);
  only the round off-hands are solid (buckler 0.92, ward 0.79). Enclosed holes are rare (Twisted bow 8 %, Bowfa 7 %).
- **Faces.** Bows 272-420, 2h 262-788, 1h 94-262, off-hands 116-432.
- **1x readability (board 01/02, GAME rows):** at true size every real weapon is 30-55 px long; what reads is the
  silhouette's one long diagonal plus one coloured accent (Shadow's gold head, Venator's purple string, Twisted bow's
  green inlay). Fine paint detail does not survive 1x; it lives at the close zoom.

## 5. Per-face HSL paint and surface craft

| item | flat-shaded | alpha share (values) | main material h/s: tones, L p10/50/90 | within-mat change | flat-area change | seam abs dL | dark / bright / accent share | largest accent patch u2 (px at 1x) |
|---|---|---|---|---|---|---|---|---|
| Twisted bow | 0.00 | 0 | h0 s0: 8, 8/24/94 | 0.28 | 0.29 | 28.1 | 0.29 / 0.13 / 0.05 | 121 (8.2) |
| Bow of faerdhinen | 0.88 | 0.95 (a75) | h32 s1: 2, 105/105/105 | 0.01 | 0.00 | 33.7 | 0.00 / 0.95 / 0.00 | - |
| Venator bow | 0.24 | 0.38 (a150) | h48 s5: 3, 70/88/88 | 0.11 | 0.06 | 25.2 | 0.03 / 0.45 / 0.00 | - |
| Dark bow | 0.00 | 0 | h1 s4: 6, 10/28/39 | 0.09 | 0.06 | 17.2 | 0.37 / 0.00 / 0.20 | 257 (17.4) |
| Scythe of vitur | 0.00 | 0 | h0 s0: 10, 16/24/61 | 0.13 | 0.12 | 7.8 | 0.28 / 0.00 / 0.12 | 874 (59.2) |
| Soulreaper axe | 0.00 | 0 | h42 s0: 8, 41/55/66 | 0.16 | 0.11 | 13.6 | 0.00 / 0.00 / 0.00 | - |
| Tumeken's shadow | 0.00 | 0.08 (a140) | h6 s7: 7, 59/76/88 | 0.22 | 0.04 | 35.4 | 0.26 / 0.08 / 0.00 | - |
| Elder maul | 0.00 | 0 | h0 s0: 4, 0/16/33 | 0.30 | 0.26 | 18.4 | 0.52 / 0.00 / 0.23 | 1135 (76.8) |
| Osmumten's fang | 0.00 | 0 | h21 s0: 4, 39/47/49 | 0.25 | 0.01 | 20.7 | 0.00 / 0.00 / 0.03 | 68 (4.6) |
| Ghrazi rapier | 0.39 | 0 | h42 s0: 7, 14/39/82 | 0.29 | 0.01 | 14.7 | 0.21 / 0.37 / 0.05 | 62 (4.2) |
| Blade of saeldor | 0.84 | 0.75 (a75) | h32 s1: 3, 99/99/105 | 0.11 | 0.13 | 44.4 | 0.00 / 0.84 / 0.00 | - |
| Voidwaker | 0.00 | 0 | h0 s0: 8, 16/39/45 | 0.29 | 0.31 | 16.0 | 0.22 / 0.00 / 0.08 | 154 (10.4) |
| Elysian spirit shield | 0.00 | 0.89 (a75, a150) | h35 s7: 2, 37/84/84 | 0.00 | 0.00 | 28.6 | 0.00 / 0.62 / 0.11 | 894 (60.5) |
| Dragonfire ward | 0.00 | 0 | h0 s0: 7, 12/20/101 | 0.39 | 0.11 | 19.0 | 0.10 / 0.12 / 0.13 | 631 (42.7) |
| Twisted buckler | 0.00 | 0 | h7 s1: 11, 8/35/78 | 0.40 | 0.26 | 17.0 | 0.17 / 0.03 / 0.08 | 169 (11.5) |
| Elidinis' ward (f) | 0.00 | 0.74 (a100, a130) | h29 s7: 4, 37/61/68 | 0.39 | 0.18 | 12.6 | 0.00 / 0.08 / 0.11 | 426 (28.8) |
| Avernic defender | 0.66 | 0 | h0 s0: 8, 12/12/43 | 0.32 | 0.30 | - | 0.61 / 0.00 / 0.00 | - |

Materials = greedy (hue, saturation) merge by area (paint_study.py's rule); "accent" = a material of <= 20 % area that
is saturated (s >= 4) or 25+ L brighter than the main material; patches = accent faces joined by shared edges.

- **No textures.** 0 of 17 items use a texture on any face. All surface detail is per-face HSL.
- **Two surface families.** (1) OPAQUE: smooth-shaded, the main material carries 4-11 tones over a p10..p90 span of
  10-86 L (Fang 10, Twisted bow 86), and paint changes along 0.09-0.40 of same-material edges. (2) TRANSLUCENT
  (crystal, spirit glass, energy): alpha 75-150, 1-3 tones, often flat-shaded (Bowfa 0.88, Saeldor 0.84): crystal is
  ONE light value (L 99-105, h32 s1) and lets the figure and light through instead of being painted.
- **Dark anchor + one accent family.** The dark metals sit at L p50 12-39 with highlights up to 61-101 (Twisted bow 94,
  Dragonfire ward 101): the ramp is lopsided, mostly dark with a few bright faces. Accents are one saturated family
  (s 4-7): red (Scythe h0 s4, Dark bow h3 s7), gold (Shadow h6 s7, Elidinis h7 s7), ember (Maul h4/h7 s7), void
  (Voidwaker h50 s4). Largest accent patch at 1x: 4-77 px, median about 17 px (only items with an accent).
- **The armour band for flat-area paint change (0.10-0.25, PAINT-STUDY.md) does not hold on weapons**: real values are
  0.00-0.31 (median 0.12); Fang 0.01, Rapier 0.01 and every crystal 0.00-0.13. The checker reports it but does not test it.
  The within-material change (0.09-0.40 on opaque items) is the test that separates flat, lazy paint.
- **Seams between materials** carry a mean |dL| of 7.8-44 (Saeldor's crystal against its grip 44); the gear band
  12.6-25.3 is narrower than weapons.

## 6. Ground drops and female forms

- **Ground** (inventory model, definition scale 128 on all 17): lies flat (long-axis elevation 0-5.2 deg; thin axis
  0-6 deg from vertical except the round Shadow), lowest point -15 to +25 u. Yaw on the tile 44-164 deg: not one rule;
  most weapons near 135 (the ground camera sees them diagonal). Ground models carry no labels; their priorities differ
  from worn (Twisted bow 0/7, Maul 0/5, Shadow 1). All 17 use a separate inventory model id; only the Twisted buckler's
  is a near-rigid copy of the worn one (rms 0.4 u); the other four with equal vertex counts are reshaped (rms 4-24 u),
  the rest differ in vertex count (Twisted bow 194 vs 190). Ground length / worn length
  0.55-1.20; the two largest 2h weapons shrink to 0.55-0.59.
- **Female**: 4 items reuse the male model (Bowfa, Dark bow, Dragonfire ward, Twisted buckler) and carry
  `wear_offsets [0, 6]`: the client (`item_model.rs:116`, `m.translate([0, d.wear_offset[gender], 0])`) moves the female
  copy 6 u DOWN. The other 13 have their own female model with the same vertices, moved: weapons 1-6 u inward (+x) and
  3-7 u down; off-hands 3-8 u inward (-x) and 4-8 u down; the Twisted bow's female copy is reshaped (rms 16 u).
- **Inventory icons** (client icon renderer, 36 x 32): every weapon draws corner to corner (screen angle 39-53 or
  129-141 deg), box 26-33 px, filled 17-30 %; off-hands 27-31 px box, 26-56 % filled. zoom2d: weapons 1382-2128, shields
  717-1789; xan2d 0-720; offsets mostly within +-20 (Maul yof2d -58, Soulreaper 36: long heads re-centred).

## 7. The checker (weaponcheck.py), verified

17 of 17 real items: no FAIL, through the cache AND through `.bin` files written by the project's encoder (row-for-row
the same levels). Three real items WARN on their thinnest members (Venator 2.0 u, Rapier 2.2 u, Avernic 1.7 u: the
thin end of real) and the Venator on its 3-tone main material. 39 damaged copies (unlabelled, priority 4, the other
class's labels, 40 u off the hand, stood upright, members thinned to 12 %, plate thinned, stretched 2.6x, flat paint,
grip slid along the shaft, ground tilted 35 deg, the Venator's string narrowed to 0.9 u) each FAIL on the check they
target (`data/verify-check.txt`).

## 8. What I did not establish

- Which hand is the figure's anatomical right: taken from itemlib.py's convention; the data only show that bows and
  melee weapons share hand 27 and off-hands hand 28.
- What label 70 (Venator, 8 vertices) does; which sequences move it.
- Bone-weighted (archive 22) animation: none of these 17 items' sequences needed it in craft_pose; not examined.
- Ground placement height: the inventory model's lowest point is -15 to +25 u, but I did not measure where the client
  puts it relative to the tile (all looked seated in the live_ground pictures).
- Translucency layering was read from the data (alpha, priority); its look is only on the boards, not measured.

## 9. Authoring rules derived (UNTESTED until the owner judges an asset made with them)

R1 Whole-model labels: weapons every vertex 50 (face 29) or every vertex 27 (face 15); off-hands 161 (face 55) or 28
(face 16). Never unlabelled vertices. R2 Priority 10 on every opaque face; translucent glow over the body 11, an inner
crystal under 4. R3 Bind pose: level, along the front-back axis, long axis through the label-27 (or 28) hand centroid;
1h grip 0.13-0.17 from the pommel with the blade forward; bows at mid-length; 2h at 0.17-0.50. R4 Off-hand plate faces +x,
centre 6-17 u outboard, inner face 5-11 u inside the hand x. R5 Spans and faces inside the class bands of section 4.
R6 No member below 1.7 u at p10, no strip narrower than 2 u; nothing needs to be thicker than real (1.7-12 u).
R7 Opaque main material 4-11 tones over >= 10 L, lopsided toward the dark anchor; one saturated accent family; no
textures. R8 Crystal = alpha 75, flat-shaded, 1-3 tones at L 99-105 h32 s1; spirit/ward glass alpha 75-150, s7.
R9 2h weapons need their own stand/walk/run and attack rows on the server; ground crossing on impact is real.
R10 Ground: a separate model lying flat (<= 5 deg), unlabelled, 0.55-1.2x the worn length. R11 Female: the same
vertices moved inward and 3-8 u down, or reuse the male model with wear offset 6. R12 Icon: corner-to-corner diagonal
filling a 26-33 px box. R13 Opaque weapons are smooth-shaded (11 of 17 real items 0 % flat); flat shading is for
crystal (0.84-0.88) and small hard parts.
