# WEAPONS-ANATOMY-V2: structure, colour economy and combat orientation of endgame weapons (rev 239)

Heavy Research Track R5, 2026-11-28. **Every rule, fix and number-band below is UNTESTED.** Nothing here is
accepted until the owner judges an asset made with it. This guide extends `research-weapons-craft/WEAPONS-CRAFT.md`.
It does not repeat that file's bounding-box, span, grip-station or priority tables. Read that file for those.

Sources are the posed client meshes (`pose-lens.exe` hook, read-only) and the bind models from `wlib.py`. The
measurements are in `data/measure.json` and `data/pose.json`, and the pictures are boards 01–03 in
`render/research-r5-weapons-deep/`. Coordinates are WORLD (x, y up, z) in the bind pose. Front is −z, the weapon hand
(label 27) is at (−30.8, 96.3, 0.7) and the off-hand (label 28) is at (+30.8, 96.3, 0.7).

---

## 1. Orientation: the rule that would have caught Caldera's rear-view bug

### O1. The thin axis is world x, exactly (UNTESTED)
Take the third principal axis, the direction the item is thinnest in. Every one of the 16 real items has it within
0.97–1.00 of ±x in bind. Caldera (Sitting i) has **0.88**. Weaponcheck tested only the *long* axis (level, front-back)
and never the roll about it, so Caldera passed every gate.

| item | head (blade/tip) | broad axis | thin axis |
|---|---|---|---|
| Scythe, Soulreaper, Maul, Fang, Voidwaker | −z | +y | +x (1.00) |
| Rapier, Saeldor | −z | −y | +x (1.00) |
| Tumeken's shadow | −z (0.88: shaft 28° up) | −y | +x (1.00) |
| Twisted bow / Bowfa / Venator | ±z (symmetric) | ±y | +x (1.00) |
| Ely / DFW / Elidinis / Buckler | plate | y or z | +x (1.00), the face looks outward |
| Avernic defender | −z (a dagger) | +x | −y (1.00), lies flat |
| **Caldera (Sitting i)** | +z | +y (0.88) | **+x (0.88), rolled 38°** |
| Caldera R5 fix copy | +z | +y (0.99) | +x (0.99) |

**Rule:** author every blade, haft and bow in the plane x = hand x. The blade's flats face ±x, its edges face ±y and it
points along −z. A bow's tips and belly stay in that plane too. **Proposed checker line:** `bind.thin_axis_x` WARN
below 0.97. Nothing real sits below that.

### O2. Bows: the grip bulges away from the archer in every draw frame (UNTESTED)
In posed Fire 426 frames 0–9, measure the cosine between the bow's bulge (grip minus tip chord, perpendicular to the
long axis) and the direction away from the archer's torso:

| | cos range, frames 0–9 |
|---|---|
| Twisted bow 20997 | +0.67 .. +0.83 |
| Bow of faerdhinen 25865 | +0.70 .. +0.86 |
| Venator bow 27610 (in 426) | +0.61 .. +0.80 |
| **Caldera, Sitting i** | **+0.03 .. +0.27** |
| Caldera, R5 fix copy | +0.63 .. +0.80 |

**Rule:** cos ≥ 0.6 in every frame of 426. A string, if present, must point toward the archer (fix copy +0.44..+0.64).
Caldera's Sitting i string pointed sideways (−0.06..+0.18). From the rear three-quarter view that reads as the string
on the target side.

### O3. The edge leads the swing (UNTESTED)
Take the speed-weighted |cos| between the tip velocity and the bind broad axis (EDGE), thin axis (flat) and long axis,
over the whole attack.

| item (attack seq) | EDGE | flat | axis |
|---|---|---|---|
| Soulreaper 10172 | 0.79 | 0.13 | 0.51 |
| Voidwaker 390 | 0.81 | 0.23 | 0.43 |
| Saeldor 390 | 0.80 | 0.25 | 0.43 |
| Scythe 8056 | 0.73 | 0.31 | 0.41 |
| Rapier 8145 | 0.68 | 0.24 | 0.57 (stab: axis high too) |
| Fang 9471 | 0.63 | 0.59 | 0.35 (stab-slash mix) |
| Maul 7516 | 0.59 | 0.36 | 0.52 |
| Twisted bow 426 / Bowfa 426 | 0.71 / 0.64 | 0.18 / 0.36 | |
| Tumeken's shadow 9493 (cast) | 0.23 | 0.78 | 0.42: the head is presented flat-first |
| **Caldera 426, Sitting i** | 0.64 | **0.51** | |
| Caldera 426, fix copy | 0.81 | 0.22 | |

**Rule:** for a slashing or chopping weapon, EDGE ≥ 0.6 and flat ≤ 0.36. A staff head may lead flat-first, as the
Shadow does. If O1 holds, O3 follows for weapons that use the generic sequences.

### O4. Off-hands (UNTESTED)
In bind the plate faces +x, outward (1.00). During block 1156 the plate normal swings to face the front: plate
normal · front reaches +0.96 for Ely, DFW, Buckler and Elidinis. Rule: author the face toward +x in bind; the block
sequence turns it to the enemy. The Avernic defender is a dagger. It lies flat (thin axis −y) and follows the 1H rules.

### O5. Bow strings versus the forearm (measured on the Caldera copies; UNTESTED)
A string in the hand plane passes through the bow forearm. The roll-only copy produced 24, 26 and 46 strict
string-face crossings over walk, run and fire. **No real endgame bow models a full string** (Twisted bow and Bowfa
have none; Venator's limbs carry their own glow). The fix copy keeps the string 9 u lateral of the forearm, leaving 0
crossings except fire frame 0 (8 string triangles, 80 ms). Prefer one of these, in order:
1. no full string: nock stubs only, the Jagex choice;
2. a string 8–10 u lateral, as in the R5 fix copy.

Never roll the whole bow to clear the string; that is the Sitting i bug.

---

## 2. Colour economy: what separates Caldera from all 16 real items

R3 found that summary histograms do not make the craft. This census confirms it: many single numbers overlap.
These are the measures where Caldera falls **outside every real item**:

| measure | 16 real items | Caldera (Sitting i) |
|---|---|---|
| unique colours | 3 (Bowfa) – 16 (Shadow) | **31** |
| top-5 same-colour regions, share of surface | 0.27 – 0.98 | **0.18** |
| mean same-colour region area | 66 – 1317 u² (median ~150) | **62** |
| thin axis on x | 0.97 – 1.00 | **0.88** |
| thinnest PCA extent, bows | 8 – 13.3 u | **24.7 u** |
| limb section (bows, 0.25–0.4 of length) | 13–25 × 4–9 u | **37–49 × 12–14 u** |
| smallest L step inside a material | 2 – 54 (median 4) | **1** |
| colours in the largest accent family | 1 – 4 (Elidinis 8 in a 26 % family) | **12** (gold, h7 s6) |

Measures that do **not** separate (do not gate on them): colours per family (real 1.3–8), coplanar panel mean area (real
21–89 u², Caldera 51), share of colour edges lying on a fold (real 0.57–1.00, Caldera 0.92) and colour change on flat
edges (real 0.00–0.50, Caldera 0.30).

### C1. One colour per part, a few large patches (UNTESTED)
Real items keep each part as one or a few large same-colour regions. Ely shield: 6 regions, top-5 cover 0.96. Bowfa:
11 regions, 0.98. Saeldor: 0.84. Twisted bow, the busiest bow: 68 regions, 0.27, but every region is one step of an
8-L ladder (below). Caldera breaks into 158 regions with no five covering even a fifth of the surface. That is the
[quoted words withheld] read.
**Rule:** count the same-colour regions; the top five should cover ≥ 0.27 of the surface.

### C2. The ladder is coarse (UNTESTED)
Main-material L values of real items:
- Twisted bow h0 s0: 0 8 16 24 33 41 78 94 (steps of 8, then a jump to the highlights)
- Scythe h0 s0: 16 20 24 28 33 37 41 49 61 78 (steps of 4)
- Elder maul h0 s0: 0 16 20 33
- Fang h21 s0: 39 47 49 57
- DFW h0 s0: 12 20 33 41 76 92 101
- Bowfa h32 s1: 51 105

Caldera's main ladder is 11 16 17 19 26 32 36 42 54 62, and its gold is 53 55 58 60 61 63 68 70 over 12 colours. Steps
of 1–3 L cannot be seen at 1× and show up only as noise.
**Rule:** steps ≥ 4 L inside a material, ≤ 8 tones in the main material, accent families 1–4 colours, one hue and
one saturation per accent family. Caldera's gold mixes hues 7 and 8 and saturations 6 and 7.

### C3. Accents are single colours on a whole part (UNTESTED)
- Maul's ember: two flat colours, h4 s7 L64 and h7 s7 L61, each covering a whole bar.
- Soulreaper: four families with 1, 1 and 2 colours besides the main.
- Rapier: one red colour (h62 s7 L30).
- Saeldor: one crystal value, L99/105, at alpha 75.

The accent is a flat label on a part, not a gradient.

### C4. Crystal and energy are one light value, translucent (confirms WEAPONS-CRAFT section 5)
Bowfa 348 of 394 faces at alpha 75 (2 L values); Saeldor 180 faces at alpha 75 on priority 4; Elidinis alpha
100/130; Ely alpha 75/150; Shadow 48 glow faces alpha 140 on priority 11.

---

## 3. Structural grammar (sections at 0.06–0.94 of the long axis, board 02 col 7)

### Blades (1H, UNTESTED)
- **Thin flat slabs.** Blade thickness is 2–6 u for widths of 9–14.5 u (Saeldor 10–14.5 × 2.0, Voidwaker 10–14 × 4–5,
  Fang 6–12 × 2–7). The width-to-thickness ratio is 2.5–7.
- **The hull is a 4- to 6-corner slab:** a diamond (Fang, 4 corners) or a flat hexagon with bevelled edges (Saeldor,
  Voidwaker, 4–6). No real blade is round.
- **The rapier is the exception:** a 2–4 u round-ish rod (4–6 corners) after a 23 × 10 u guard.
- **Guards** are a sudden jump. Rapier guard 22.8 u, then the blade at 4 u (break −11.6 at 0.23). Fang's break sits at
  0.7–0.8, from the 12 u blade to the 4 u grip. Voidwaker has a single +25 u jump at the hilt.

### 2H heads (UNTESTED)
- **The head is one large block on a 6 u haft.** Every 2H haft is 5.4–8.6 u square-ish (4–6 corners). The head is
  2.5–8 times wider: Maul 47 × 23, Soulreaper 51 × 9 (a thin axe blade 6–9 u), Scythe blade 87 × 10, Shadow head 46 × 46.
- **Each has one silhouette break.** Scythe, Soulreaper, Shadow and Maul each show exactly one width jump of 17–87 u
  where the haft meets the head. Elsewhere the haft is constant.
- **The Shadow's head floats.** It is built from 4 shells: staff 392 tris, plus head parts of 116, 48 and 48. The 48
  glow faces are alpha 140 on priority 11, drawn over the staff. One shell floats off the main shell's box.
- **Scythe** is 8 shells. It hangs its blade, collar and pommel as separate shells of 476, 180 and 32 × 4 tris; none float.

### Bows (UNTESTED)
- **The limbs are thin flat slabs in the hand plane:**
  - Twisted bow: 13–18 × 4.6–6.3 u (4 corners), with a hidden middle at 0.5.
  - Venator: 20–25 × 4 u (3 corners, wedge).
  - Bowfa: 10–15 × 5–9 u.
- **Caldera's limbs** are 37–49 × 12–14 u with 8-corner hulls, and the whole bow is 24.7 u thick. A planar bow
  reads as a crisp line from behind; a fat, rolled one reads as a wedge of spurs.
- **Breaks:** real bows have 0–3, at the grip only. Caldera has 9, from its collars and its spurs.

### Shields (board 03, UNTESTED)
| | face z × y (u) | dome (core − rim) | rim / core thickness | front relief p90 |
|---|---|---|---|---|
| Elysian | 129 × 79 | +2.8 | 1.9 / 4.0 | 1.1 |
| Dragonfire ward | 85 × 69 | +8.4 | 4.7 / 14.8 | 5.5 (skull crest) |
| Twisted buckler | 41 × 55 | +4.5 | 4.0 / 4.2 | 2.1 |
| Elidinis' ward (f) | 100 × 82 | +2.0 | 2.0 / 3.2 | 0.6 |

- **Shallow domes.** The dome is 2–10 % of the face width.
- **Thin rims.** The rim is 2–4.7 u, and the core is barely thicker except DFW's.
- **Front relief.** The relief is painted on the flat; it is not carved. DFW is the one with real crest relief: its
  0.5 section shows a raised central skull ridge.
- **Silhouette carries the identity:** Ely's wing sweep, Elidinis' ankh-ray star, DFW's skull and the buckler's
  diamond.
- The Avernic defender is a dagger. Its height map is not meaningful.

---

## 4. Checklist for the next weapon (UNTESTED; use with WEAPONS-CRAFT-GUIDE.md)
1. Bind: blade and bow in the plane x = hand x; thin axis |x| ≥ 0.97. Shield face +x.
2. Bows: bulge-away cos ≥ 0.6 in all 10 frames of 426. A string points toward the archer and sits 8–10 u lateral of
   the forearm, or is left out.
3. Render from behind (yaw 1024) and at rear three-quarter (1280) in the real attack, beside a real item, before
   handing over.
4. Paint: ≤ 16 colours. Steps ≥ 4 L inside a material. Accents 1–4 colours of one hue and one saturation. Top-5
   same-colour regions ≥ 0.27 of the surface.
5. Sections: blade 2–6 u thick with a 4–6 corner slab hull; haft about 6 u; one big jump at the head or guard.
