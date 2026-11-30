# BOSS-ANATOMY-V2: why Kragox read native and Vaelgor and Kaelith v3 did not

Research track R4, Part A. Private to this machine (revision-239 cache-derived). **Every rule here is UNTESTED.** It was
found by looking at our three judged builds next to real bosses, after the verdicts were known. It is a hypothesis to put
in front of the owner, not a gate.

Boards: `render/research-r4-boss-vfx-craft/board-01-boss-autopsy-kragox-vaelgor-vorkath.png` and
`board-02-humanoid-autopsy-kaelith-sol-vardorvis.png`. Data: `data/autopsy-1.json`, `autopsy-2.json`, `paintstats.json`,
`weapon-orient.json`, `occlusion.json`.

**What is NOT repeated here.** The whole-figure bounding-box, fold, solidity and velocity tables of `ANATOMY.md` and
`MOTION-RULES.md` are not repeated. Vaelgor and Kaelith v3 passed them and were still judged "Clearly below" and "Usable".
Everything below is local: one region crop, one material or one part at a time, measured in the client's own picture
at the same pixels.

## 0. How the boards were made (and what to trust)

- **Camera and crops.** Each crop is a square window of one full-figure camera: stand pose frame 0, figure fitted to 60%
  of a 1,400 px cell, pitch 128 (or 320 for [quoted words withheld]).
- **Three modes per crop:**
  - **client**: `asset_npc.exe draw`, the client's lit Gouraud picture.
  - **wire**: my hidden-line wireframe over dimmed raw paint.
  - **flat**: my raw paint, each face's HSL16 colour, unlit.
- **Alignment.** My projection matches the client's to within 1–3 px on the bounding box (silhouette IoU 0.94–0.96 on
  four bosses: `probe_align.py`). The wire and flat panels can therefore be read against the client panel pixel for pixel.
- **Measures per crop:**
  - visible faces per figure-height² of silhouette (scale-free density);
  - median facet size;
  - shell layers per pixel;
  - raw-paint colours (≥ 1% of the crop);
  - raw-paint and lit lightness span (p5–p95);
  - client value-edge density (Canny inside the silhouette, outline excluded);
  - the share of those edges that sit on a raw-paint change;
  - dark share (lit luminance < 40).
- **Crop windows were placed by eye** on gridded framing pictures (`work/frame-*.png`). A different window gives
  somewhat different numbers. Read them as [quoted words withheld], not as fixed constants.

## 1. Monstrous: Kragox [Strong] vs Vaelgor [Clearly below] vs Vorkath 8061, Araxxor 13668 (+ Galvek, Kree'arra)

### 1.1 Measured differences that separate Kragox from Vaelgor

| line (whole mesh or region crop) | Kragox [Strong] | Vaelgor [Clearly below] | Vorkath | Araxxor | other real |
|---|---|---|---|---|---|
| **sliver triangles** (area share, longest edge / height > 6) | **1.9%** | **21.4%** (786 faces, almost all in the wings) | 8.4% | 3.7% | Galvek 6.5, Kree'arra 9.9, Sol 7.3, Branda 3.0, Vardorvis 3.6, Akkha 14.2 (cards) |
| **head density ÷ body density** (visible faces per unit, head crop vs median of the other four crops) | **2.22** | **0.34** (lowest of 9 bosses) | 1.06 | 4.26 | Sol 1.41, Branda 1.47, Vardorvis 1.23, Akkha 0.41 |
| saturated hue families ≥ 5% of area | 3 (black-brown, rust, tan) + orange emissive | **2, both desaturated** (blue-grey `h40 s0`, brown `h5 s1`) | 4 | 1 (+ red / orange accents) | Sol 2, Vardorvis 5 |
| median saturation (HSL16 s, 0..7) | 2 | **0** | 0 (cyan `s3` on 50% of area) | 2 | Sol 5, Galvek 5, Branda 4 |
| paint lightness p10 / p50 / p90 (0..127) | 12 / 20 / 50 | 11 / 20 / **40** | **45 / 55 / 88** | 10 / 20 / 39 | Galvek 8 / 39 / 53 |
| wing / claw crop: raw-paint lightness span | 102 (claws) | **34** | 65 | 56 | Kree'arra 66 |
| wing / claw crop: dark share (lit L < 40) | 38% | **80%** | 5% | 76% | Kree'arra 2% |
| value-edge density, median crop | **0.019** | 0.052 | 0.064 | 0.024 | |
| median facet (×1e4 of fig-height²) | 0.96 | 0.86 | 1.35 | 1.30 | |

What these say together:
- **Kragox draws big, quiet plates.** It has the lowest edge density of all, few slivers, and facets as large as
  Araxxor's. Its detail is spent on the head: 2.2× its body density, like Araxxor's 4.3×.
- **Vaelgor does the opposite.**
  - Its body and wings are cut finest. Facets are smaller than Kragox's, and 2.7× more value edges per pixel.
  - A fifth of its area is long slivers that shade as scratches.
  - Its head is the coarsest region, at one third of its body density.

  The eye gets noise everywhere and no focal point.

### 1.2 What the close-ups show (board 01)

**Head / jaws.**
- **Kragox:**
  - one helmet-like carapace mass, near-black, with two brow horns that frame the face;
  - two large saturated orange eyes set into dark lids, the only hot colour on the front;
  - tan fangs and mandibles hanging below.

  That gives three value steps (near-black shell, mid grey-blue cheek, tan teeth) plus one hot accent. The face reads
  at played size as [quoted words withheld].
- **Vaelgor:**
  - a long wedge snout and a cluster of same-coloured dark spikes for horns;
  - a single orange slash for mouth and eye;
  - paint in two near-identical blue-greys (L 15 and 22, s 0).

  It has no brow ridge separating the eye from the snout, no teeth row, no lower-jaw volume and no horn colour. The wire
  panel shows fans of long triangles along the snout instead of a ridged skull.
- **Vorkath:**
  - a mid-value cyan skull, with lighting carving it (lit span 127 against a raw-paint span of 79);
  - bone-white horns, brow spikes and teeth (L 78–88) as the high accent;
  - mauve gums inside an open mouth.
- **Galvek (reference row):**
  - a skull with a hard brow over a gold eye;
  - a near-black painted jaw band carrying a gold zig-zag tooth row;
  - its head is coarse (0.66× its body density), but the painted graphic gives a 157-level span in the crop.
- **Araxxor:** a symmetric face mask with three pairs of gold-ringed red eyes and pale fangs, framed by orange
  carapace horns.

**Chest / torso and back.**
- **Kragox:** segmented, rounded carapace plates that overlap the next segment. Each plate is a few big facets. Rust-red
  stripes are painted on the seams between plates (67% of the back crop's edges sit on a paint change). The segments
  read as built, interlocking armour.
- **Vaelgor:** a tube of small blue-grey facets with a row of identical small dorsal spikes. No plate overlaps the next
  one; layers are 1.63 on the back, against Kragox's 1.87.
- **Vorkath:** a ladder of cyan dorsal scutes with mauve rims and a bone-white spike on each. The pattern is regular,
  but each scute is a raised plate with a coloured edge.

**Wings.** This is where Vaelgor's verdict lives (board 01 rows 3 and 6, and the sliver strip).

| construction | Vorkath 8061 | Kree'arra | Vaelgor |
|---|---|---|---|
| arm / spar | bone-white and mauve finger bones with dark claw tips, each a fat tapered prism | feather cards on a brown arm | thin dark tubes, the same blue-grey as the body |
| membrane | **opaque, BODY colour (cyan), painted solid**; mauve band along the spars | opaque light-grey feathers | **near-black brown (L 18–26)**, within a few levels of the review background; reads as haze |
| silhouette | a scalloped edge between finger tips; one big shape | stepped feather fan | many long thin strips: 21% of the model's area in slivers, almost all here |
| value step membrane → spar | large (cyan L 47–59 vs bone L 78–88) | large | ~0 (spar L 15–22 vs membrane L 18–26) |

The real wings are **one big readable shape with light bones drawn on it**. Vaelgor's is a cluster of dark strips with
no value step between bone and skin, so the wing spars and the membrane merge.

**Legs / tail.**
- **Kragox:**
  - the tail is distinct segmented links ending in a big translucent orange bulb;
  - the legs are dark maroon with tan spur-blades, a second accent colour.
- **Vaelgor:** the legs and tail are the same blue-grey tube as the body, and the hind legs are hidden under the
  wings at 3/4.

### 1.3 Shading: why near-black paint with no accents fails

The client lights each vertex once in the rest pose (`light(64, 850, (-30, -50, -30))`). On Vorkath's mid-value paint,
that lighting adds form: its median lit span is 96 against a raw span of 79. On near-black paint it cannot. Vaelgor's
lit span (67) is no larger than its raw span (77), so the shading draws nothing.

Kragox is just as dark (dark share 49–68% per crop). **Kragox got away with it because its forms are drawn by paint
edges and accents**: tan, rust and orange on the seams. Vaelgor has neither mid-value paint for the light to work on nor
accent paint on its seams. Its only accent is 4.9% of the area at L 43.

## 2. Humanoid: Kaelith v3 [Usable] vs Sol Heredit 12821, Vardorvis 12223, Akkha 11789, Branda 12596

The owner named five things: **body, face, weapon, orientation, textures**.

### 2.1 Face (helm)

| | Kaelith v3 | Sol Heredit | Vardorvis | Akkha | Branda |
|---|---|---|---|---|---|
| helm crop density ÷ body | 0.89 | 1.41 | 1.23 | 0.41 | 1.47 |
| what is the focal thing | **nothing: a black visor wedge with a gold V** | a sculpted human face (nose, brow, lips, beard shadow) under a bronze brim | pale skull mask with red eye-slot | white plumed helm with gold horns | glowing face with orange eyes under a flame crest |

**Kaelith has no face.**
- The helm is a dark wedge, and the only features on it are a gold V and the crown flames above.
- Every real humanoid boss has one face-shaped focal: eyes or an eye-slot, a mouth or a jaw line.
- The crown (black horns plus orange flame cards) draws more attention than the head.

### 2.2 Body (torso, limbs)

- **Kaelith:**
  - The armour is one hue: `h4 s0`, grey, on 90% of the area. Seven greys from L 5 to L 65; gold is 5.7% of the area.
  - The plates are crumpled, irregular facets like broken rock. There is no muscle grouping, no rim on any plate, and
    no plate overlapping another in a way the paint confirms.
  - Torso facets are 2× Sol's size.
  - The limbs are lumpy grey knobs with no clear knee or elbow cap and no colour change at joints.
- **Sol:**
  - A muscle cuirass: pectorals and abdominals are sculpted as raised planes.
  - Four materials, each with its own hue: bronze metal, brown fur collar, red cloth with painted scratches, and
    blue / white trim.
  - Thirty colours carry 90% of the area (Kaelith 12), and median saturation is 5 (Kaelith 0).
  - Joints are clean: limbs taper to a knee or ankle cap.
- **Branda and Vardorvis** each use a two-tone body as well: lava orange on dark rock; red flesh on grey steel and
  bone.

### 2.3 Weapon

Measured (`weapon_orient.py`, `occlusion.py`):

| | Kaelith halberd | Sol spear (+ shield) |
|---|---|---|
| broad face edge-on (< 0.30) to the game camera, share of (cycle × 8 yaws) in attacks | **0.07–0.08** | 0.18–0.20 (spear head) |
| body hidden by the weapon, stand / apex, worst yaw | 0.16 (side) / 0.12 | 0.16 (front, shield) / 0.06 |
| weapon size ÷ body pixels | 0.08–0.45 | 0.02–0.43 |
| **weapon paint L (area mean, 0..127)** | **27, with 59% of its area at L < 12 (near-black)** | 46, with 0% near-black |

The hypothesis I was given was "the blade turns edge-on or awkward at 3/4 / side". **The measure does not support
it.**
- Kaelith's blade faces the camera more than Sol's spear head does.
- It hides no more of the body than Sol's shield does.

What separates them is **value**. The halberd's broad face is a near-black slab with one gold rim and no bevel
highlight. At any yaw it is a hole in the picture, and against the Fortis gate it merges with the architecture (as the
Sanctum report already noted). Sol's weapons are mid-value bronze with a saturated graphic: the shield's white / blue /
red sun rings.

The owner's word "orientation" may therefore mean something I could not settle from the numbers. It could be:
- the body's own facing, since Kaelith stands square to the target while every real humanoid stands turned (Sol leads
  with the shield, Branda with the staff);
- or where the strikes land: both of Kaelith's attack apexes put the blade low at his right side (board 03).

**Unknown; it needs the owner.**

### 2.4 Textures (shading)

- **Kaelith:** raw span 148 and lit span 116. Plenty of contrast, but it comes from black against pale grey with no
  hue, and the near-black lives on the weapon and visor.
- **Sol:** the span is similar (130 / 98), but it is spread across hues: a dark brown fur against bronze against red.
  The contrast reads as materials, not as holes.
- **Pattern in the real bosses:** each material has a 3–5 step ramp in its own hue, and the darkest steps sit in
  cavities and seams (Sol's ab lines, Branda's rock cracks).

## 3. Rules (all UNTESTED)

Each rule names the line that caught Vaelgor or Kaelith and would have passed Kragox.

| # | rule | Kragox | Vaelgor / Kaelith | real |
|---|---|---|---|---|
| A1 | **No lofted fins.** Keep sliver triangles (edge / height > 6) under 10% of the area; build wing spars, horns and fins as fat tapered prisms, never as long thin fans. | 1.9% | Vaelgor 21.4% | 3.0–9.9% (Akkha's cards 14.2%) |
| A2 | **The head is the densest or the loudest region.** Either cut it ≥ 1.2× the body's visible-face density, or give it a painted graphic with ≥ 120 levels of lit span (Galvek's jaw band). | 2.22× | Vaelgor 0.34× and span 63 | 1.06–4.26× (Akkha 0.41× but a white plumed helm) |
| A3 | **A face on every boss.** A readable eye pair or eye-slot plus a mouth or jaw line, at 1×, from front and 3/4. | eyes + fangs | Kaelith: none | all 9 |
| A4 | **Dark bosses need accent seams.** If more than 40% of the area is below L 25, put a second hue (tan, rust, gold, bone) on ≥ 30% of the plate seams, and give one hot accent (eyes, core) ≥ 2% of the front. | yes | Vaelgor: accents 4.9%, at L 43, desaturated | Araxxor: red / orange seams; Galvek: black bands on red |
| A5 | **Wings are one big shape with light bones.** The membrane is opaque and mid-value (in the body's hue or a related one), the spars are ≥ 25 L lighter (bone) or darker than it, and the trailing edge is scalloped between spar tips. | n/a | Vaelgor: Δ ≈ 0, membrane near-black | Vorkath Δ ≈ 30, Kree'arra feathers opaque |
| A6 | **Saturation lives somewhere.** Median HSL16 s ≥ 2 over the body, or a base hue with s ≥ 3 on ≥ 40% of the area. | 2 | Vaelgor 0, Kaelith 0 | Sol 5, Galvek 5, Branda 4, Vorkath cyan s3 on 50% |
| A7 | **The weapon is a mid-value object with a highlight.** Area-mean L ≥ 35 and near-black (L < 12) ≤ 20% of its area; one bright bevel / edge row. | (claws tan) | Kaelith 27 and 59% | Sol 46 and 0% |
| A8 | **Interlocking plates with painted seams.** Where armour or carapace overlaps, ≥ 50% of the lit value edges in the crop sit on a paint change (Kragox back 67%), and the overlapping plate stands proud (≥ 1.8 layers in the crop). | 1.87 layers, 67% | Vaelgor back 1.63 (its 81% are spike edges, not seams) | Vorkath 1.53 / 78%, Araxxor 1.44 / 81% |
| A9 | **Big quiet facets on the body, detail on the focal.** Body facet median ≥ 0.9 × 1e-4 fig-h², and value-edge density ≤ 0.065 per body crop. Busy small facets read as noise, not detail. | 0.96, 0.019 | Vaelgor 0.86, 0.052 | Vorkath 1.35, 0.064; Araxxor 1.30, 0.024 |

A8 and A9 are weak: the real bosses spread across both sides of them. A1, A3, A5 and A7 are the sharpest separations on
this sample.

## 4. Actionable upgrades

**Vaelgor (next model pass):**
1. Rebuild each wing as an opaque membrane panel:
   - one sheet per finger gap, scalloped trailing edge, painted in a related mid-value hue (charcoal-to-ember red, L 30–45);
   - 3–4 fat bone-coloured finger spars (L ≥ 60) with a dark claw at each tip and a thumb claw at the wrist;
   - replace the strip fans entirely (target sliver share < 8%).
2. Re-cut the head as the densest region:
   - a brow ridge over a recessed, saturated eye;
   - a separate lower jaw with a pale tooth row;
   - nostril ridges on the snout;
   - horns in a bone colour distinct from the skull.
3. Add a second paint family (ember-orange or bone) to the plate seams on neck, back and tail. Lift the base from
   `s0` blue-grey to a hued charcoal (s 2–3).

**Kaelith (next model pass):**
1. Give the helm a face: two lit eye slots and a jaw or mouth guard plate, at 1× from front and 3/4.
2. Paint the armour as metal with a hue: a gold-bronze or steel-blue ramp, 3–5 steps in one hue, darkest in seams.
3. Add a second material: a cloth tabard and cape in a saturated colour.
4. Rebuild the plates as overlapping layered shells with rims, instead of crumpled facets.
5. Repaint the halberd blade as dark steel (L 30–45) with a bright bevel edge row (L 80+) and the gold kept as inlay.
6. Turn the stance 20–30° so the weapon side leads.

**Validation:** test one rule per pair at a sitting, e.g. Vaelgor with A5 wings only beside the current Vaelgor,
before writing any rule into a brief.
