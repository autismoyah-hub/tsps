# ARMOUR-ANATOMY-V2 — structural anatomy of endgame helms, back-slot gear and full sets

Research track R3, 2026-11-28. **Every rule in this file is UNTESTED**: none has been judged by the owner. The owner's
verdict on a rendered asset is the only acceptance (AGENTS.md rule 1). Numbers below DESCRIBE real revision-239 models
and ours; none is a pass/fail bound (Sitting `i` showed that 51/51 `armourcheck` lines can still be `Rework`).

Sources: `data/anatomy.json`, `data/silhouette.json`, `data/parts.json`, `data/tables.md` (all from `extract.py`,
`anatomy.py`, `silhouette.py`, `parts.py`); boards `render/research-r3-armour-anatomy/board-01..03`. Frame: game units
(u), worn male, y up (feet 0, crown 196), front = -z.

## 0. What the numbers can and cannot do

The per-helm tables (data/tables.md) do **not** separate the owner's accepted helms from the rejected ones on any single
number. Inquisitor pinches at the jaw like the Warhelm (0.75); Oathplate loses crown depth like the Warhelm (0.62);
Masori uses 27 colours. So the rules below come from **looking at the dissections side by side** (board 01) and use
numbers only to say *how much*. A builder must still put the render next to Torva/Justiciar and look.

## 1. Helms

### H1 Volume archetype — a straight-walled helm, not a head-shaped egg (UNTESTED)
- Owner-judged good helms keep the jaw line straight or flared: width at y170 / width at y182 = Torva **1.13**,
  Oathplate 1.28, Justiciar 0.92, Meridian v5 0.93. Owner-rejected: **Eclipse Warhelm 0.76**, Umbral C 0.75 (they follow
  the skull and taper to the chin, so the silhouette reads as an egg with a mask).
  (Neitiznot faceguard 0.58 is an open faceguard, a different archetype; Inquisitor 0.75 is unjudged.)
- Keep the depth up to the crown: depth at y194 / max depth: Justiciar 0.99, Masori 0.86, Torva 0.84, v5 0.76;
  Warhelm **0.62**, Umbral C 0.63 (dome closing early). Torva then closes with a low lid and a central fin.
- Torva/Justiciar walls are a few big planes: horizontal cuts at y174 have 22 segments averaging 3.7 u on Torva vs
  40 segments of 1.9 u on the Warhelm (board 01, horizontal-cut column).

### H2 The envelope — layering lives INSIDE ~2 u of the head (UNTESTED; measured)
- The five reference helms keep the outer surface's stand-off median at **0.3–2.3 u** (`research-fit/fit.py`).
- Proof v2 stacked plates ON a full-size shell: `fit.py` failed **9 of 9** core lines (median 5.5 u) and it read as a
  bin at 3× and 1× (board history in `proof-v2*-internal/`). Proof v3 pulled the shell inside the hidden bare head so
  the plates ARE the surface: 6 of 9 pass (median 3.1 u still high).
- Rule: the head is hidden (`@head+hair+jaw`), so the base shell may sit at or inside the bare head; raised plates
  then reach ~1–2 u. Never build [quoted words withheld] at full size.

### H3 One face figure, value-framed (UNTESTED)
- Each good helm has ONE dominant face figure readable at 1×: Torva = light steel frame (L49–72) round a black T on a
  dark shell (L12–35); 132 u² of black seen from the front. Justiciar = pale shell (L49–74) with one gold star/cross.
  Masori = gold wing frame round red eyes. The Warhelm's black seen from the front is **70 u²**, framed by thin
  saturated gold strips (s5) — the frame is an outline, not a plate, so the face reads as strips painted on an egg.
- Few flat tones: Torva 10 colours, Justiciar 9, Inquisitor 8; Warhelm 25 (Masori 27 and Serpentine 23 show many
  colours are possible when the shapes carry the read — colour count alone is not the cause).

### H4 Visor depth is painted, not carved (UNTESTED — contradicts the R3 brief's premise)
- Front depth maps (board 01): the black void sits flush with its frame on Torva (**+0.21 u**) and Justiciar
  (**−0.11 u**); the darkness is colour 0 (L=0), not a cavity. Faceguard +2.1, v5 +1.4. The deepest cavity of all,
  **Umbral C +7.8 u, failed**.
- The Warhelm's −2.0 u means its T and frame stand 2 u PROUD of the surrounding shell — a mask stuck on the front.
- Rule: make the void a flat L=0 region framed by a lighter plate; a shallow 1–2 u step is enough.

### H5 Brow: a small step, not a shelf (UNTESTED)
- Median brow step (depth jump over 4 u of height, x −6..6): Torva 0.9 u, Justiciar 1.1, Inquisitor 1.6, v5 1.8;
  Masori 3.3 and Serpentine 9.4 are special designs. The Warhelm's 1.9 is in range — the brow was not its problem.

### H6 Crests, fins, horns — broad roots along the wall (UNTESTED)
- Torva's central fin and side fins start BELOW the crown (only 3 of its faces lie above y197): they are flat
  triangular plates whose bases run roughly 10–15 u along the brow/temple wall (by eye on board 01, not measured), so
  from the front they read as triangles.
- Root size where faces cross y197 (width × depth): Masori wings 16.0 × 23.4 u, Neitiznot wings 11.0 × 20.5,
  Justiciar crown 9.0 × 23.1 (the wall itself serrated upward); the Warhelm horns **3.2 × 5.8 u**, Umbral C 6.9 × 8.2.
- Rule: grow a crest from the face design or the wall (Torva's fin continues the frame's centre line; Justiciar's
  spikes continue the wall). A horn needs a root bracket at least ~6 × 4 u and its broadside to the camera, tapering
  over 3–4 sections. Proof v3 did this, and the horns STILL read as sticks from the front (see REPORT), so root size
  is necessary but not sufficient: the blade must be broad (triangle) in the front view too.

### H7 Complete item (UNTESTED)
- Chathead (dialogue): Torva/Justiciar show a closed lower edge (collar/underside) and fill roughly 70 % of the frame height (by eye);
  the Warhelm chathead shows a detached gold sliver bottom-left and two thin spikes; its shell reads lighter than worn.
- Icon (36×32): Torva = one dark mass, light frame, black T; Justiciar = one pale mass, gold star. The Warhelm icon
  shows three ideas (gold strips, grey egg, two spikes). Rule: check the icon at 1× for ONE silhouette + ONE accent.

## 2. Back-slot gear (Dizana's quiver 28951 vs Meridian Astral Quiver v4)

- **Parts**: Dizana = 17 welded parts — one 216-tri barrel + rim + strap body and **16 flat 8-tri cards** (zero
  thickness, 6×8 u and 9×21 u: fletchings and arrow heads as cards). Quiver v4 = 1 welded 508-tri mesh (arrows modelled
  as solid lofts with oversized heads).
- **Barrel**: Dizana's emblem panel is 41.9 × 17.9 × 4.7 u (PCA of the panel faces) — a nearly flat front face of a
  slim barrel, **framed on both long edges by a dark leather border** (L20–22). Quiver v4's panel is 40.3 × 26.5 × 12.1 u:
  1.5× wider and wrapped round the barrel with no border, so the barrel reads as a blocky purple cylinder.
- **Emblem relief**: the Dizana sun is **painted flush** — from every emblem face the first surface inward is the far
  wall ~12 u away (no raised plate). (The brief assumed an embossed 3D sun: the cache says no.) The v4 crescent is
  also mostly flush (p10 8.8 u).
- **Surface**: Dizana 74 % of edge length folds < 20° (a smooth curved barrel), mean near-planar facet 48 u², top-5
  facets 42 % of the surface: few, big, smooth planes. Quiver v4: 49 %, 20 u², 26 % hard folds; **46 colours**
  (mathematical ramps) vs Dizana's 20 with one flat tone per part — the fletching cards each get their own grey
  (L43 / 51 / 64 / 76) to separate them.
- **Strap**: Dizana's strap is a thin band crossing to the front of the torso (model z down to −14) close to the
  body; v4's strap reads as lumps/brackets at the shoulder and hip (board 02 rear 3/4).
- Rules (UNTESTED): slim barrel with a dark border round a flat emblem panel; paint emblems flush; arrows/fletching
  as flat cards with one tone each; one tone per material; strap as a thin conformed band (`armour_kit.conform_strip`).

## 3. Platebody and platelegs

- **Separate shells**: Torva body = torso 248 t (y107–165) + two arm/pauldron shells 190 t each (y114–169, x to ±41)
  + an 8-tri waist cap (y114–121). Justiciar = torso 182 t + **two pauldrons 122 t (y142–172, x to ±41)** + two arms
  96 t + waist cap. Oathplate = torso 204 t + two arm/shoulder shells ~250 t + a **30-tri flat chest emblem plate**
  (z −15). Our accepted Meridian v5 cuirass has the same layout (torso + 2 pauldrons + 2 arms + cap).
- **Pauldron overhang**: pauldrons rise 4–7 u above the torso's top (169–172 vs 165) and set the widest line at
  y140–156: shoulder 81 u vs waist 67–68 u (ratio 0.82–0.84 on Torva/Justiciar; Oathplate 0.93, v5 0.90).
- **Legs**: Justiciar = a separate 322-tri tasset/skirt bell (y55–114) over 146-tri legs; Torva and Oathplate are
  one welded mesh with a thigh flare (Torva up to 55 u wide at y78–84). Knee cops: the knee front stands up to
  7–8.3 u ahead of the shin front on all three.
- Rules (UNTESTED): start a body from separate torso / pauldron / arm shells, pauldrons overhanging 4–7 u; a chest
  emblem may be its own flat plate; legs get a tasset band or bell over the thigh and knee cops 7–8 u proud of the shin.

## 4. armour_kit.py (UNTESTED builders, geometry verified by `kit_selftest.py`, Blender 5.2.2)

`octa_ring`/`loft`/`cap` (chamfered-box shell), `flange` (collar lip), `trim_band` (embossed band),
`conform_plate` (raised bevelled plate cast onto a shell: front / left / right / top), `profile_fin`, `blade`
(hexagon-section horn/spike/crest), `conform_strip` (strap on a body), `mirror`, `bvh_of`, `check`, `to_blender`.
Self-test: 9/9 PASS (no NaN, no zero-area triangle after whole-unit rounding, closed parts manifold with outward
winding, conformed parts never inside their base; strap min distance 0.6 u on the real torso kit).
Lessons the self-test forced: resampling plate outlines finer than ~3 u creates degenerate triangles after the
exporter's whole-unit rounding (default now: no resampling); a strap must project its EDGES, not just its centre line
(otherwise it cut 0.6 u into the torso).
