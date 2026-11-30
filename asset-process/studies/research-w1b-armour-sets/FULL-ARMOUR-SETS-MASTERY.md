# FULL-ARMOUR-SETS-MASTERY: how nine endgame sets work as one outfit (D1.2)

Wave 1, Track W1-B, 2026-11-28. **Every rule is UNTESTED until the owner judges a set built from it.** Numbers describe
the revision-239 cache and our Meridian v5 (owner: fashionscape **Yes**). They are not pass/fail bounds: Sitting i showed
a helm passing 51/51 checks and still graded Rework.

Board: `render/research-w1b-armour-sets/board-02-full-armour-sets-anatomy.png`. Data: `data/sets-mesh.json` (per slot,
male `"0"` and female `"1"`), `data/sets-motion.json` (gap test). Script: `armour_set_audit.py`
(`mesh | mannequin | motion | renders | board`). Roster: `sets.py`.

**Roster.** Each set contributes its own helm, body and legs. Torva, Oathplate, Justiciar, Inquisitor and Blood Moon
are melee; Masori (f) and Crystal are ranged; Virtus and Ancestral are magic.
- None of them has its own gloves, boots or cape. Those slots (marked *) are filled with what endgame players pair:
  - melee: Ferocious gloves 22981, Primordial 13239 (Oathplate: Avernic treads 31088), Infernal cape;
  - ranged: Zaryte vambraces 26235, Pegasian 13237, Dizana's quiver (Masori) or Ava's assembler (Crystal);
  - magic: Tormented bracelet 19544, Eternal 13235, an imbued god cape.
- Ours: Meridian helm v5, cuirass v5, legs v5, gauntlets v5, boots v5 and cape.
- Frame: worn male, game units, y up (feet 0, collar about 164), front = −z.

## 1. Triangle budget per slot and per set

| Set | helm | body | legs | hands* | feet* | cape* | core (h+b+l) | colours h/b/l | colours shared by ≥ 2 core slots | Jaccard helm–body / body–legs |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| Torva | 214 | 636 | 298 | 171 | 480 | 432 | 1148 | 10/18/11 | 12/25 | 0.33 / 0.26 |
| Oathplate | 374 | 736 | 652 | 171 | 434 | 432 | 1762 | 10/14/10 | 11/18 | 0.41 / 0.50 |
| Justiciar | 292 | 626 | 468 | 171 | 480 | 432 | 1386 | 9/15/16 | 11/22 | 0.41 / 0.55 |
| Inquisitor | 288 | 600 | 443 | 171 | 480 | 432 | 1331 | 8/9/11 | 9/14 | 0.55 / 0.67 |
| Blood Moon | 112 | 448 | 357 | 171 | 480 | 432 | 917 | 9/12/12 | 6/26 | 0.17 / 0.14 |
| Masori (f) | 402 | 814 | 750 | 88 | 480 | 344 | 1966 | 27/24/15 | 18/43 | 0.38 / 0.26 |
| Crystal | 178 | 314 | 316 | 88 | 480 | 470 | 808 | 8/5/6 | 6/9 | 0.44 / 0.83 |
| Virtus | 176 | 336 | 232 | 122 | 480 | 227 | 744 | 13/12/8 | 8/24 | 0.14 / 0.33 |
| Ancestral | 331 | 414 | 381 | 122 | 480 | 257 | 1126 | 13/13/9 | 12/19 | 0.37 / 0.69 |
| **Meridian v5 (ours)** | 354 | 812 | 628 | 284 | 397 | 232 | 1794 | 13/15/20 | **5/43** | **0.00 / 0.13** |

- **Budget.** Real core sets run 744–1966 triangles (median 1148). Median helm 288, body 600, legs 381, so
  helm : body : legs ≈ 1 : 2.1 : 1.3. The body is the largest piece on eight of nine sets (Crystal: legs 316 vs body
  314). Meridian v5's 1794 sits at the high end (between
  Oathplate and Masori), so budget is not its gap.
- **Gloves.** Real endgame gloves are cheap: 88–171 triangles. Our gauntlets use 284.

## 2. Palette discipline across the set: the system rule our set breaks (UNTESTED)

**R-PAL-1: one ladder of exact colours shared across slots.**
- Real sets reuse the *same packed HSL values* from helm to body to legs. Helm–body Jaccard is 0.33–0.55 on seven of
  the nine sets. The two exceptions are Blood Moon (0.17: a bare-chested tribal set whose helm is a beast mask) and
  Virtus (0.14).
- Body–legs Jaccard is 0.26–0.83. The core outfit uses a union of only 9–26 colours (Masori 43), and half or more of
  them appear in at least two slots.
- **Meridian v5 shares zero colours between helm and body**, and 0.13 between body and legs: 43 colours in the union,
  of which only 5 recur.
- So each of our pieces was painted with its own ladder. On a real set the eye reads the *same* steel, trim and
  under-suit tone running from helm to boot, and the outfit reads as one object.
- This is the most concrete system-level difference found. It fits the owner's Sitting j remark that the work needs
  [quoted words withheld].

**R-PAL-2: value structure by slot (mean area-weighted L, 0–127 scale).**

| Set | mean L helm/body/legs | dark (L ≤ 14) share helm/body/legs | S = 0 grey share helm/body/legs |
|---|---|---|---|
| Torva | 27/28/16 | 24/1/38 % | 100/99/75 % |
| Oathplate | 23/21/18 | 33/42/40 % | 2/15/9 % |
| Justiciar | 64/46/32 | 1/14/29 % | 54/59/81 % |
| Inquisitor | 37/22/21 | 1/21/39 % | 70/38/19 % |
| Blood Moon | 45/59/37 | 0/0/22 % | 0/0/0 % |
| Masori (f) | 28/35/22 | 9/21/37 % | 25/8/37 % |
| Crystal | 86/66/71 | 6/0/0 % | 10/0/31 % |
| Virtus | 40/28/26 | 18/0/4 % | 94/83/89 % |
| Ancestral | 44/58/49 | 10/0/0 % | 0/10/50 % |
| **Meridian v5** | 43/40/36 | 3/25/6 % | 77/88/63 % |

- **Legs are the darkest piece** in seven of nine real sets (not Crystal or Ancestral): mean L 16–37 there, and 22–40 %
  of leg area at L ≤ 14 on all five melee sets and on Masori. The dark under-suit lives in the legs and waist.
- The helm is lighter than the body on five of nine sets (Torva equal; Blood Moon, Masori and Ancestral darker).
  There is no universal helm → body order. The firm rule is the dark legs.
- Meridian v5 keeps its legs light (L 36, 6 % dark) and puts its darks in the body (25 %). It is the only set whose
  dark share peaks in the torso.

**R-PAL-3: accent placement.** On board 02, the accent hue (Torva purple, Justiciar gold, Inquisitor red, Ancestral
gold, Virtus purple) appears in all three core pieces at matching places:
- the helm eye or face figure;
- the chest emblem, on a separate priority-4 plate on Oathplate and Meridian;
- the waist cap (labels 4/5, priority 2);
- the tasset trims.

Meridian v5 follows this placement, but with different colour values per piece (R-PAL-1).

## 3. Silhouette cascade (front, bind pose)

The torso core is measured with arm and hand labels 17–28 removed. "Shoulder" includes the pauldrons.

| Set | shoulder+pauldrons (u) | chest / waist / hips / thigh, torso core (u) | shoulder ÷ waist | chest ÷ waist | thigh ÷ waist | helm ÷ shoulder | pauldron rise over the torso top | top (u) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Torva | 82 | 40 / 40 / 41 / 56 | 2.05 | 1.00 | 1.40 | 0.82 | +4 | 205 |
| Oathplate | 73 | 38 / 31 / 38 / 40 | 2.33 | 1.21 | 1.27 | 0.89 | +12 | 212 |
| Justiciar | 82 | 40 / 38 / 42 / 48 | 2.16 | 1.05 | 1.26 | 0.88 | +7 | 201 |
| Inquisitor | 76 | 36 / 34 / 42 / 50 | 2.23 | 1.06 | 1.47 | 0.87 | +7 | 196 |
| Blood Moon | 64 | 36 / 34 / 42 / 44 | 1.88 | 1.07 | 1.30 | 0.88 | +1 | 203 |
| Masori (f) | 68 | 52 / 34 / 39 / 47 | 2.00 | 1.51 | 1.38 | 0.94 | +6 | 207 |
| Crystal | 80 | 38 / 30 / 39 / 46 | 2.67 | 1.27 | 1.53 | 0.65 | +6 | 202 |
| Virtus | 76 | 36 / 31 / 34 / 47 | 2.48 | 1.18 | 1.54 | 0.68 | +0 | 213 |
| Ancestral | 67 | 47 / 35 / 39 / 44 | 1.94 | 1.35 | 1.26 | 1.00 | +5 | 237 |
| **Meridian v5** | 76 | 38 / 38 / 44 / 44 | 2.00 | **1.00** | **1.16** | 0.91 | +3 | 202 |

Rules (UNTESTED):
- **R-SIL-1 The waist is the narrowest torso band.** Eight of nine real sets have chest ÷ waist ≥ 1.05 (median 1.18).
  Torva is a barrel at 1.00. Meridian v5 is also 1.00, so our cuirass has no waist taper.
- **R-SIL-2 Thighs flare out over the waist.** Thigh ÷ waist is 1.26–1.54 on every real set (median 1.38), from
  tassets, skirts or flared cuisses. **Meridian v5 is 1.16, the lowest of all ten:** the legs have no tasset bell.
  This repeats R3's note that Justiciar has a separate tasset bell over the thigh.
- **R-SIL-3 Pauldrons rise 4–12 u above the torso's top** on the plate sets (Torva +4, Justiciar/Inquisitor +7,
  Oathplate +12). Shoulder width with pauldrons is 73–82 u on melee sets. Meridian v5: +3 u and 76 u.
- **R-SIL-4 The helm is 0.82–0.94× the shoulder width** on the five melee sets and Masori. Crystal (0.65) and Virtus
  (0.68) are narrower, and Ancestral's hat brim is 1.00.
- Board 02's cascade overlay shows the ten silhouettes stacked. Meridian sits inside the real envelope except at the
  thigh, where it runs straight.

## 4. Motion and seam engineering

### 4.1 Priority ladder (identical on every real set; Meridian v5 follows it)

| Region | vertex labels (standard kits) | face priority |
|---|---|---|
| feet / boots | 32, 38, 45–48 | **0** |
| legs / tassets | 29–42 | **1–2** (0 on some under-faces) |
| waist cap (8–30 tris) | 4, 5 | **2** |
| torso shell | 8 (chest), 2 (neck ring) | **3** |
| chest emblem plate (Oathplate, Meridian) | 8 | **4** |
| helm | 1, 2, 3 | **5–6** (4 or 7 on trims) |
| arms, pauldrons, sleeves | 19–26 | **10** |
| gloves | 19, 22, 27, 28 | **10** |
| capes | cape labels | 0/5 (Infernal), 10 (Crystal's assembler), 4/10 (Dizana) |

(From `sets-mesh.json`: per-slot priority and label histograms, and the face-by-face check of Torva, Justiciar,
Oathplate, Virtus and Meridian bodies.)
- Why 10 on the arms: the client paints priority 10/11 faces interleaved by depth with priorities 0–5 (see §4.3).
  Arms therefore sort correctly in front of or behind the torso as they swing, while the torso, legs and helm stack
  in a fixed order.

### 4.2 Bind-pose overlaps at each seam (u; + = the pieces overlap in height)

| Set | neck (helm rim vs collar) | waist (body vs legs) | wrist (sleeve vs glove) | ankle (legs vs boot) |
|---|---|---|---|---|
| Torva | +1, p5,6 / 3,10 | +7, p2,3,10 / 1 | +7, p3,10 / 10 | +8, p1 / 0 |
| Oathplate | +2 | +2 | +5 | +3 |
| Justiciar | +4 | +4 | +3 | +8 |
| Inquisitor | +4 | +7 | +3 | +8 |
| Blood Moon | −8 (open-necked mask) | +2 | +5 | +8 |
| Masori (f) | +10 | 0 | 0 | +8 |
| Crystal | +1 | +1 | 0 | +8 |
| Virtus | +7 | 0 | 0 | +11 |
| Ancestral | +6 | +2 | 0 | +8 |
| **Meridian v5** | +2 | 0 | +1 | **+1** |

- The paired real boots (Primordial, Pegasian, Eternal) all reach 8–11 u up over the shin. Meridian's boots reach only
  1 u over its legs. A boot cuff 6–8 u high is the measured norm. Ankle gaps were not separated out in the gap test.
- Waist overlap is 0–7 u. The waist cap (labels 4/5, priority 2) is what hides the seam: a small band of 8–30
  triangles, not a large overlap.

### 4.3 Gap test in motion (client; male and female)

Method:
- The outfit (helm, body, legs, hands, feet) is drawn together with a magenta copy of the standard body kits, inset
  2 u along its normals, using the client's per-pixel depth painter.
- Magenta pixels are body that no armour covers from that view: a hole you would see through in game.
- Sampled at every frame of Walk 819, Run 824, Slash 390, 2H 7045, Bow 426 and Cast 1167, from front, rear and side.
- The worst frame per set is on board 02.
- Two first designs were invalid and were discarded:
  - priority-0 mannequin with the actor painter: the client interleaves priority 10/11 faces by depth;
  - un-inset mannequin with the depth painter: platebodies reuse the kit's own torso surface and z-fight.

Maximum magenta pixels per sequence (170 × 230 cell, figure ≈ 140 px tall):

| Set | male walk/run/slash/2H/bow/cast | female |
|---|---|---|
| Torva | 34/36/40/60/32/18 | 46/41/57/63/32/24 |
| Oathplate | 23/25/68/99/53/47 | 47/50/34/68/4/4 |
| Justiciar | 42/78/82/109/71/38 | 45/47/68/66/46/47 |
| Inquisitor | 54/68/89/98/54/48 | 126/151/113/153/118/118 |
| Blood Moon | 97/85/112/106/98/105 | 24/40/46/52/29/27 |
| Masori (f) | 92/81/103/147/101/78 | 25/23/27/47/32/24 |
| Crystal | 132/134/194/251/188/189 | 152/179/166/149/119/111 |
| Virtus | 49/96/77/115/55/48 | 51/43/47/86/61/35 |
| Ancestral | 117/138/58/173/67/51 | 31/33/29/31/18/6 |
| **Meridian v5** | 97/72/71/168/61/64 | 18/22/48/22/40/31 |

**Finding (contradicts the brief's premise):** no real set is gap-free. Every one shows uncovered body in nearly every
frame, at the armpits when arms lift (2H, bow), at the inner thigh in run, and at the wrists. The 2H slash is the worst
pose for every set.
- Jagex does not engineer [quoted words withheld]. It engineers gaps that sit where the eye does not look: under the arm, between
  the legs, in shadow.
- Meridian v5 (male max 61–168) sits inside the real range (18–251), so seams are not where it falls short.
- **Rule (UNTESTED):** test a new set's worst 2H/run frames against Torva and Justiciar (60–109 px here), not against zero.

## 5. Rules for the next full set (UNTESTED; for the Wave 1 proof set)

1. **One colour ladder for the whole set**: 9–26 packed colours across helm, body and legs. Helm–body and body–legs
   should share at least a third of their colours, especially the base metal, the trim and the dark under-suit.
2. **Dark legs:** the legs are the darkest piece, with the dark under-suit (L ≤ 14, about 20–40 % of leg area) in the
   legs and waist, not the chest.
3. **Silhouette:** chest ÷ waist ≥ 1.05 (a real waist), thigh ÷ waist 1.26–1.54 (tasset or skirt bell), pauldrons
   rising 4–12 u, helm 0.82–0.94× the shoulder width, boots overlapping the shin by 6–8 u.
4. **Priority ladder** exactly as §4.1: torso 3, emblem plate 4, waist cap 2, legs 1–2, boots 0, helm 5–6, arms and
   gloves 10.
5. **Budget:** about 1100–1800 core triangles split helm : body : legs ≈ 1 : 2.1 : 1.3. Gloves are cheap (90–170).
6. **Judge the set worn together** at the game's pitch (128/256), at 1× and close, beside Torva and Justiciar. Judge
   each piece alone as well (ground, icon, female).

## 6. Not checked / caveats

- The paired gloves, boots and capes are not part of any real set's own design, so cross-slot palette numbers use
  only helm, body and legs.
- Widths come from the bind pose, front view only. A posed silhouette may differ.
- Seam overlap is a height measure. It does not prove the pieces cover each other in plan.
- The gap test's magenta detector is a colour threshold with a 2 × 2 opening. Painted magenta on a real set would be
  counted (none was seen in the worst frames on board 02).
