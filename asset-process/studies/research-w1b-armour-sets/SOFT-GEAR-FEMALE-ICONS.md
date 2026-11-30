# SOFT-GEAR-FEMALE-ICONS: back gear and cloth (D1.3), female fit (D1.4), bank icons and dialogue heads (D1.5)

Wave 1, Track W1-B, 2026-11-28. **Every rule is UNTESTED** until the owner judges something built from it.

Boards: `board-03-soft-gear-cloth-quivers.png` (Part 3) and `board-04-female-fit-and-bank-icons.png` (Parts 4 and 5),
in `render/research-w1b-armour-sets/`. Data: `data/soft-gear.json`, `data/female-fit.json`, `data/icons.json`.
Scripts: `soft_gear.py`, `female_icons.py`.

---

## Part 3 (D1.3): soft gear vs Meridian Quiver v4

Subjects:
- Ours: Quiver v4 as shipped (Usable, *[quoted words withheld]*), and the same mesh with V1's smooth 10-colour role map
  (owner: *[quoted words withheld]*).
- Back gear: Dizana's quiver 28951, Ava's assembler 22109, Infernal cape 21295, Max cape 13342.
- Cloth: Ancestral top and bottom, Virtus top and bottom, Masori body (f) and chaps (f).

| | tris | parts | flat cards | folds < 30° | folds > 50° | mean flat plate (u²) | colours | priorities | vertex labels | stand-off from bare back / Torva body (median u) | closed (0 % open edges)? |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|---|
| **Quiver v4** | 508 | 1 | 0 | 62 % | 29 % | 34 | 46 | **3** (all) | 8 | **15.8 / 13.6** | yes |
| **Quiver v4 + V1 map** | 508 | 1 | 0 | 62 % | 29 % | 34 | 10 | 3 | 8 | 15.8 / 13.6 | yes |
| Dizana's quiver | 344 | 17 | **16** | 80 % | 11 % | **88** | 20 | **10** (+4 on 12) | 8 | **10.5 / 7.9** | no, 29 % open |
| Ava's assembler | 472 | 2 | 0 | 47 % | 36 % | 32 | 28 | 10 | 8 | 16.0 / 13.8 | 6 % open |
| Infernal cape | 432 | 1 | 0 | 27 % | 68 % | 164 | 11 | 0 / 5 | 8 + 9–15 | 16.7 / – | yes |
| Max cape | 642 | 1 | 0 | 68 % | 24 % | 95 | 18 | 1 / 4 / 5 | 8 + 9–16 | 12.5 / – | 4 % open |
| Ancestral top / bottom | 414 / 381 | 3 / 2 | 0 | 64 / 77 % | 20 / 19 % | 99 / 370 | 13 / 9 | 2–6, 10 / 1–2 | arms 17–26 / legs 29–44 | – | |
| Virtus top / bottom | 336 / 232 | 1 / 1 | 0 | 71 / 76 % | 16 / 18 % | 126 / 846 | 12 / 8 | 3, 10 / 1 | + skirt 76–83, 166–167 | – | |
| Masori body / chaps (f) | 814 / 750 | 2 / 3 | 0 | 63 / 68 % | 22 / 18 % | 47 / 108 | 24 / 15 | 2, 3, 10 / 0–2 | + 89–93, 166–167 | – | |

Swing in the client: the posed box of the item over Walk 819 and Run 824 (`soft-gear.json` swing).
- Capes travel 23–29 u in z and lift their hem 40–43 u in run, driven by cape labels 9–16.
- Quivers and assemblers are rigid on label 8 (2–9 u). Quiver v4 moves exactly as Dizana's does.
- Robe skirts travel 21–32 u in z through skirt labels.

**Why Quiver v4 still reads as a stiff box beside Dizana's (UNTESTED):**
1. **It stands off the back.** Median stand-off from the bare back is 15.8 u (Dizana's 10.5). Over a Torva platebody it
   is 13.6 u (Dizana's 7.9). Dizana's hugs the back and its strap crosses to the front (extent in depth 38 u against
   v4's 23 u, of which 1.6 % of the surface is in front of the chest). v4 is a slab parked behind the shoulders.
2. **It is one closed solid.** v4 is one welded 508-tri part with 0 open edges, so it is modelled all round, back
   included.
   - Dizana's is 17 parts: one barrel shell open at the back (29 % open edges) plus 16 flat 8-tri cards for fletching
     and arrowheads.
   - Its silhouette breaks up into feathers. v4's arrows are lofted solids, and the outline stays a block.
3. **Few big smooth planes.** Dizana's mean flat plate is 88 u² against v4's 34. 80 % of its fold length is under 30°
   (v4: 62 %), and only 11 % is sharp (v4: 29 %).
   - V1's smooth role map changed paint and shading only (0 geometry bytes changed): 46 → 10 colours, flat faces off.
     The owner said the bag got better. The plate sizes, the stand-off and the solid arrows are untouched, which fits
     *[quoted words withheld]*.
4. **Priority.** Real back gear is painted at **priority 10**: Dizana's (332 of 344 faces) and Ava's (all 472). The
   client interleaves 10 by depth with the figure's 0–5 groups, so it sorts against the torso and arms in every pose.
   v4 is entirely priority 3, the same group as the torso shell. Capes are the exception: 0/5 (Infernal), 1/4/5 (Max).
5. **Labels.** Quivers and assemblers ride on label 8 (rigid). Capes add labels 9–16 for swing. Robe skirts use their
   own labels (Virtus 76–83 and 166–167; Masori 166–167; Ancestral's bottom uses only leg labels 29–44, so it swings
   with the legs).

**Rules for the next back item (UNTESTED):**
- Stand-off ≤ about 10 u from the bare back, and ≤ 8 u over a platebody.
- A strap crossing the chest.
- An open-backed shell.
- Arrows, feathers and tassels as flat cards: zero thickness, 8 triangles, one tone each.
- Few big plates (mean ≥ 80 u²) and ≥ 75 % soft folds.
- Priority 10 for rigid back gear. Cape labels 9–16 if it should swing.

---

## Part 4 (D1.4): how Jagex remodels female armour

Male vs female worn meshes for every set's helm, body and legs, plus our Warhelm v1 and v2
(`female-fit.json`; board 04 sections A and B).

**F-1 Female bodies are separate meshes, not warps.**
- Every one of the nine real female bodies has a different topology from the male one (face counts within ±20, but
  the faces differ).
- Female helms are sometimes the male mesh scaled (Oathplate, Blood Moon, Masori, Virtus): x ×0.87–0.93, y ×0.89–0.96,
  z ×0.89–1.00, residual 0.5–1.0 u. The others are remodelled (Torva, Justiciar, Inquisitor, Crystal, Ancestral).
- **Meridian v5's female cuirass, legs and helm are all the male mesh warped**: cuirass x ×0.83, y ×0.87, z ×0.87,
  residual 2.5 u.

**F-2 The female collar is cut low and narrow, and set back** (body piece, height band y 160–175):

| | collar width m → f (u) | collar depth m → f | collar front z m → f | top of body m → f |
|---|---|---|---|---|
| Torva | 64 → 48 | 23 → 17 | −11 → −9 | 169 → 164 |
| Oathplate | 64 → 57 | 33 → 20 | −16 → −10 | 177 → 170 |
| Justiciar | 72 → 34 | 24 → 16 | −12 → −8 | 172 → 167 |
| Inquisitor | 66 → 32 | 24 → 10 | −12 → −7 | 172 → 165 |
| Blood Moon | 56 → 38 | 20 → 8 | −11 → −3 | 166 → 162 |
| Masori (f) | 64 → 54 | 19 → 10 | −10 → −5 | 171 → 164 |
| Crystal | 52 → 34 | 18 → 11 | −8 → −3 | 171 → 164 |
| Virtus | 52 → 10 | 14 → 8 | −10 → −3 | 165 → 162 |
| Ancestral | 52 → 18 | 26 → 15 | −15 → −7 | 170 → 163 |
| **Meridian v5** | **68 → 60** | 31 → 15 | −18 → −7 | 168 → 163 |

- Real female collars keep 0.19–0.89 of the male width (median 0.65). Their depth halves and the front edge moves
  back 2–8 u. The top of the body drops 3–7 u.
- Meridian v5 keeps 0.88 of the width. Its depth and drop are in range.

**F-3 The female helm does not grow a neck guard.**
- The female helm's lower rim sits 1–4 u below the male's on every real helm (Masori −1).
- The female helm loses 15–20 % of its skull depth (Torva 29 → 25, Oathplate 30 → 25, Justiciar 32 → 26, Inquisitor
  32 → 28). Its front pulls back about 4–5 u (z −20/−21 → −16), because the female head is smaller and set back, and
  its width barely changes.
- **Warhelm v2's female rim drops 12 u** (163 → 151; height 47 → 52). That is the [quoted words withheld] its author
  added to hide bare skin above the shirt, and it is what `armourcheck` flagged.
- No real helm covers the female neck. The female *body's* low, set-back collar does that job, and the bare-shirt
  view shows the neck, as Torva's and Justiciar's female 1× cells do on the Sitting j board.
- Meridian v5's female helm drops 3 u (in range). Its skull grew wider (24 → 27) where real ones keep their width.

**F-4 Torso: shoulders narrow most, the chest keeps its depth.** Female ÷ male, torso band widths: shoulders 0.70–0.87
(Justiciar 0.73, Crystal 0.70), chest 0.73–0.92, waist 0.79–0.88 (Ancestral's robe 1.03). The chest front stays within
0–3 u of the male (−14…−17), while the waist front recedes by up to 4 u, so the profile from chest to waist steepens. Meridian v5: shoulders 0.86,
chest 0.84, waist 0.83. These are in range; only the collar is wide.

**F-5 Legs change least:** hips ×0.67–1.00 (Oathplate 36 → 24), thighs ×0.84–1.04; several real female legs keep the
male topology (Torva, Blood Moon).

**Rules (UNTESTED):**
1. Remodel the female body; do not warp the male one.
2. Cut the collar to about 0.5–0.7× the male width, halve its depth, set it back 3–8 u and drop it 4–7 u.
3. Never extend a female helm below the male rim by more than about 4 u. Shrink the skull depth 15–20 % from the
   front, keep the width.
4. Narrow the shoulders more (×0.75–0.85) than the waist (×0.80–0.88), and keep chest depth.

---

## Part 5 (D1.5): bank-grid icons and dialogue heads

All icons are drawn by the client's own icon code (`research_items.exe icons`: definition zoom and angles, Model::light
with the definition's ambient and contrast, outline 1, shadow 302020), placed in a simulated bank grid (8 columns,
48 × 36 pitch, bank brown 3e3529) at 1× and 3× nearest (board 04 C). Measures are in `icons.json` (board 04 E).

| group | n | sprite pixels (of 1152) | box fill | luma range p5–p95 | accent blobs | typical view (xan2d, yan2d; zoom) |
|---|---:|---|---|---|---|---|
| real helms | 8 | 349–701, median ≈ 434 | 0.40–0.81 | 69–174 | 0–3 (Masori 12) | xan 22–157, yan within ±185 of front; offsets within ±5 (hat −12); zoom 540–1236 |
| real bodies | 6 | 496–635 | 0.73–0.85 | 58–117 | 3–18 | xan 432–518, yan 0; zoom 1240–1480 |
| real legs | 3 | 351–400 | 0.54–0.81 | 60–119 | 0–15 | xan 279–444; zoom 1690–1720 |
| real back | 3 | 346–510 | 0.40–0.70 | 74–137 | 6–7 | |
| real weapons | 5 | 198–341 | 0.23–0.37 | 89–132 | 0–9 | xan 319–720, yan ≈ 1500 diagonal; zoom 1598–2105 |
| Warhelm v1 / v2 | | 407 / 420 | 0.66 / 0.69 | 140 / 123 | **9** / 4 | 34,2047 / 38,100; zoom 830 / 920 |
| **Meridian helm** | | **283** | 0.59 | 121 | 5 | **160,152; offset −7,+9; zoom 1003** |
| Meridian cuirass / legs | | 673 / **288** | 0.88 / 0.79 | 107 / 109 | 10 / 7 | 488,0 / 444,0 |
| Caldera Bow | | 250 | 0.34 | 108 | **23** | 480,0; zoom 2500 |
| Quiver v4 (C) | | 384 | 0.44 | 165 | 0 | Dizana's own view, borrowed (v4 has no icon view) |

**Findings (UNTESTED):**
- **Real helm icons are big and seen from a low, near-frontal angle.** About 430 px median, xan2d 22–157, yan2d within
  ±185 of front, offsets within ±5.
  - Meridian v5's helm icon is the smallest helm in the grid (283 px, 65 % of the real median) and is pushed
    off-centre by offset (−7, +9). Its angles (160, 152) are inside the real range.
  - Our Warhelms are drawn at the right size. Warhelm v1's icon reuses Torva's angles (34, 2047).
- **One accent idea.** Real helm icons show 0–3 separate accent blobs (Torva 0, Justiciar 3; Masori's gold wings are
  the exception at 12). Warhelm v1 shows 9 and v2 shows 4.
  - Weapon icons: real 0–9, the **Caldera Bow 23**. Its 31-colour paint, which the owner preferred worn ("Strong"),
    breaks into speckle at 36 × 32.
  - The icon may need its own simplified recolour (a definition recolour, not a new model).
  - R3's H7 note ("ONE silhouette + ONE accent") is now measured.
- **Body icons fill the cell** (box fill 0.73–0.85, xan2d ≈ 512 = straight on). Meridian's cuirass follows this (0.88).
  Meridian's legs are under-scaled (288 px vs real 351–400; zoom 1946 vs Torva's 1720).
- **Dialogue heads** (board 04 D; head mode, widget painter, the Sitting j board's camera yaw 1882, pitch 40, zoom 1800)
  are lit by the same side light as ground items (64, 768, −50,−10,−50).
  - So the chathead behaves like the ground drop, not like the worn helm. The face plate gets the light.
  - On board 04 D, at 1×, the real heads read as one mass with one face figure. Warhelm v1's and v2's gold face
    frames read as one gold shape at 1×; the separate amber eyes are lost (v2's Stage 4 noted the same on its icon).
    This is my reading of the board, not a measurement.

**Rules (UNTESTED):**
1. Helm icon: low near-frontal view (xan2d ≤ about 160, yan2d within about ±185 of 0), ~400–450 px in the 36 × 32
   cell, centred (offsets within ±5).
2. Body: xan2d ≈ 500–520, yan2d 0, box fill ≥ 0.75.
3. At 1× count accent blobs: ≤ 3 for armour, ≤ 9 for weapons. If more, recolour the icon's accent tones in the
   definition.
4. Always check the icon inside a bank grid of real neighbours, not alone.

---

## Not checked

- The real dialogue widget's exact frame and size were not reproduced. The heads use the Sitting j board's camera.
- Icon accent blobs use a saturation threshold. Metallic gold on a desaturated helm counts; subtle hue accents may not.
- Female motion (gap test) is in FULL-ARMOUR-SETS-MASTERY §4.3. Female collar renders are on board 04 B.
- No back item or robe was rebuilt; Part 3 is analysis only.
