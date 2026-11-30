# SHADING-ANATOMY: how real Jagex surfaces are shaded, face by face and normal by normal

Research track R2, 2026-11-28. Cache revision 239, local client renderer only. Private: every number here is derived from
the game cache and stays on this machine. **Analysis, not acceptance. Every rule drawn from it is UNTESTED until the
owner judges an asset built to it.**

Subjects (all lit as the client lights them: worn and NPC models `light(64 + ambient, 850 + 5·contrast, (-30,-50,-30))`):

- **Real (10):** Torva full helm 26382 (model 49446), Oathplate helm 30750 (56300), Justiciar faceguard 22326 (35349),
  Dizana's quiver 28951 (50822, recolour 64033→37409), Twisted bow 20997 (32674), Sol Heredit 12821 (4 parts),
  Vorkath 8061 (35023), Araxxor 13668 (2 parts), Wardens pillar loc 45582 (45422), Infernal cape 21295 (33103, textured).
- **Ours (6):** Eclipse Warhelm (Rework), Quiver v4 (Usable), Vaelgor (Clearly below), Kaelith v3 (Usable),
  Rift Obelisk (Strong), and the Caldera bow as a positive control (judged [quoted words withheld]).

Scenery is drawn by `asset_npc` with the NPC light direction, not the object light `(-50,-10,-50)`. The contrast is
matched; the direction is not. Every board says so.

PAINT-STUDY's global histograms (lightness span, flat-area change share) were deliberately not repeated.

## 1. The client's light, read from the source (`model_light.rs`, `model_merge.rs`, `gouraud_raster.rs`)

1. **Vertex normals are summed by vertex INDEX.** Each smooth face (render type 0) adds its normal, scaled to length
   about 256, to its three corner vertices. The corner brightness is
   `ambient + dot(Σn, D) / ((contrast·|D| >> 8) · count)`. A hard normal break therefore needs two vertex indices at
   one position.
2. **`Model::combine` welds equal integer coordinates.** It runs on every multi-part NPC, every item with more than
   one model, and every player figure (body plus all worn items). A worn item can therefore never have a split normal,
   and its normals at the neck, wrist or waist are averaged with the body's.
3. **A flat face (render type 1) gets one brightness, with the divisor ×1.5:** two thirds of the smooth light swing.
   With worn light (64 / 850, |D| = 65, denominator 215), a smooth corner ranges about 64 ± 77 before clamping. A flat
   face ranges 64 ± 51.
4. **Shown lightness = (L_painted · brightness) >> 7, clamped to 2..126.** The rasteriser interpolates that per-corner
   value across the triangle (Gouraud). Hue and saturation bits are fixed per face, so only lightness varies inside it.
   A dark face (L 12) shows almost no light range, so shading on dark materials has to be painted.
5. **The worn/NPC light is mostly from above:** (-30,-50,-30) has an up share of 0.77. The object light (-50,-10,-50) is
   nearly horizontal. The same paint reads differently on a loc than on an NPC.
6. **A textured face ignores its HSL** (PAINT-STUDY 2.0, confirmed in the source: `shade` returns brightness only).

## 2. Normals: what Jagex does (measured on the cache binaries; `r2_measure.py`)

| | flat-shaded faces | split normal positions | Gouraud range inside one face (brightness, of 128) |
|---|---|---|---|
| Torva / Oathplate / Justiciar helms | **0** / **0** / **0** | 0 / 0 / 0 | 33 / 33 / 24 |
| Dizana's quiver / Twisted bow | **0** / **0** | 0 / 0 | 26 / 45 |
| Sol / Vorkath / Araxxor | **0** / **0** / **0** | 0 / 0 / 0 | 22 / 32 / 31 |
| Wardens pillar / Infernal cape | **0** / **0** | 0 / 0 | 37 / 3 (a flat sheet) |
| OURS Warhelm / Quiver v4 / Vaelgor | 0 / **76%** / **100%** | 0 / 0 / 0 | 30 / 37 / 0 |
| OURS Kaelith v3 / Obelisk / Caldera bow | **21%** / **6%** / **16%** | 0 / 0 / 0 | 33 / 33 / 32 |

**Finding N1.** None of the 10 real models, spanning 2017 to 2025 and covering gear, bosses, scenery and a cape, has a
single flat-shaded face or a single split normal. Most of them do not even store a render-type stream. Jagex never
makes a hard edge with normals. Every crisp line on a Jagex model is a paint step or a silhouette.

**Finding N2.** On real models the light is continuous across the whole form, and one face spans about a fifth to a
third of the brightness range across its corners. Measured as log-variance of the shown lightness, the painted L
explains a median of only **0.26** (range 0.05 to 0.64). On a typical Jagex model the Gouraud light draws most of the
value you see. Vorkath is 0.05: almost all light. On our models the share is 0.17 to 0.59.

**Finding N3.** Our flat faces turn every triangle into its own tone step (board-03, columns 2 and 4). On Vaelgor
(100% flat) the body reads as crumpled foil rather than a sculpted form. Forcing all faces smooth on the same mesh
softens Quiver v4's strap and leather facets visibly (board-02, last two columns).

**Not supported.** Narrow [quoted words withheld] and [quoted words withheld] as Jagex techniques. There is no normal
control in the format beyond smooth versus flat, and Jagex uses only smooth. Bevel strips (thin faces) are 0 to 7% of
the area on the real models. Their lightness relative to the rest is mixed: Torva +4, Dizana +12, Twisted bow −13,
Vorkath bone −24.

## 3. Paint: where light and dark go

### 3.1 Per-face structure does not separate Jagex from us

These were measured inside each main material and area-weighted:

- Moran's I of L on the surface graph: real 0.39–1.01, ours 0.60–0.86.
- Single-face islands: real 0.00–0.05, ours 0.00–0.10.
- Neighbour/random roughness ratio: real 0.10–0.48, ours 0.22–0.41.
- Share of within-material L explained by plates (faces joined across folds under 30°): real 0.46–0.97, ours 0.57–0.94.
- Share of colour-change edges lying on plate boundaries: real 0.33–0.94, ours 0.59–0.99.

All of these overlap. **Both Jagex and our osrs_paint builds paint coherent plate-wise tones.** The owner's
"texturing" complaint is not about noise or jitter in the paint statistics.

### 3.2 Geometry does not predict Jagex's light and dark (`r2_features.py fit`)

Each cue below is correlated with lightness z-scored inside its material. The table shows the median across the
9 opaque real models, followed by the range:

| cue | median r | range |
|---|---|---|
| plate-mean openness (cavity) | **+0.36** | −0.41 (Dizana) .. +0.62 (Torva) |
| face openness | +0.35 | −0.38 .. +0.56 |
| client light term | +0.15 | −0.20 .. +0.40 |
| crease share | −0.14 | −0.25 .. 0.00 |
| up-facing | +0.11 | −0.21 .. +0.51 |
| height | +0.05 | −0.44 .. +0.39 |
| ridge, thinness, size, distance to the next material | ±0.1 | sign flips |

A ridge regression on all 13 cues, fitted leave-one-model-out, predicts the held-out model at r = −0.61 to +0.55
(median +0.14). **Jagex paint is a designed map, not a function of geometry.** The only stable lean is that open faces
are a little lighter inside one material, and Dizana's quiver reverses even that.

### 3.3 Where the darkest values go: graphic darks on Jagex, occlusion darks on ours

| | area at L ≤ 8 (near-black) | its mean openness / the rest | near-black (L < 15) share of EXPOSED area (openness ≥ 0.8) | hidden minus exposed median L (all materials) |
|---|---|---|---|---|
| Torva | 16% | 0.75 / 0.91 | 7% | −14 |
| Oathplate | 3% | **0.94 / 0.69** | **19%** | −10 |
| Justiciar | 0.6% | **0.99 / 0.82** | 1% | −4 |
| Twisted bow | 13% | **0.94 / 0.88** | **14%** | +9 |
| Araxxor | 1.3% | 0.58 / 0.69 | **19%** | −8 |
| Wardens pillar | 17% | **0.98 / 0.93** | **28%** | +13 |
| Dizana / Sol / Vorkath | 2% / 1% / 0% | 0.64 / 0.10 / – | 0% / 0% / 0% | +24 / −8 / −4 |
| OURS Warhelm | 2% | 0.60 / 0.86 | 1% | −25 |
| OURS Quiver v4 | 1% | **0.17** / 0.86 | 1% | −28 |
| OURS Kaelith v3 | 14% | **0.09** / 0.47 | 1% | −23 |
| OURS Vaelgor | 8% | 0.45 / 0.81 | 5% | −7 |
| OURS Obelisk / Caldera | 4% / 0% | 0.58 / – | 2% / 3% | −8 / −31 |

**Finding P1.** Jagex's near-black is a graphic element placed on visible surfaces. On four of six models that have
any, its openness is at least that of the rest. Examples are Torva's slit, Oathplate's mouth teeth, the Twisted bow's
black limbs and the pillar's bands. Five of nine real models have 7–28% of their exposed area under L 15. All of ours
have 5% or less. **Our darks go where the eye cannot see them** (Quiver v4 and Kaelith voids at openness 0.17 and
0.09), so the visible surface is a monotone mid-value.

**Finding P2.** Across materials, our hidden faces are 23–31 L darker than exposed ones on four of six builds. Real
models range from −14 to +24, median −4. That is osrs_paint v1's cavity term showing up as ambient-occlusion paint.
Inside one material, real paint does lean lighter where open (P2 refines, it does not contradict, §3.2).

### 3.4 Colour: tinted neutrals on Jagex, s0 grey on ours

| | area at saturation 0 | at 1–3 | at 4+ |
|---|---|---|---|
| Torva / Twisted bow (neutral metals) | 100% / 95% | 0 / 0 | 0 / 5% (accents) |
| Oathplate / Araxxor / Vorkath | 2% / 1% / 50% | **98% / 76% / 50%** | 0 / 23% / 0 |
| Justiciar / Dizana / Sol / pillar | 54% / 0 / 8% / 36% | 35% / 48% / 17% / 4% | 11% / 52% / 75% / 60% |
| OURS Warhelm / Kaelith / Obelisk / Vaelgor | **82% / 85% / 67% / 66%** | 0 / 2% / 19% / 32% | 18% / 13% / 13% / 2% |

Jagex's dark materials are mostly tinted (s1–s3: Oathplate s2 red, Araxxor s1, Vorkath s3), and pure s0 is kept for
true metals. Those metals then rely on a wide value range, black and a coloured glow: Torva L 0–72 with a purple slit.
Our builds use s0 for 66–85% of their area.

### 3.5 Hue and saturation along the ramp, inside ONE material

Area quintiles, darkest to lightest, as (L / hue / sat):

- **Torva steel** (h0 s0): 4 / 22 / 26 / 31 / 47. Neutral: no hue to shift. The range comes from value only (black
  slit, white frame).
- **Vorkath scales** (h34 s3): 47 / 48 / 55 / 59 / 60, at constant hue 34 and sat 3. A narrow, light ramp: Vorkath's
  "texture" is light and spikes, not paint.
- **Vorkath bone** (s0): 40 → 89, stored hue drifting 54 → 16 → 25, invisible at s0. It is an authoring label.
- **Sol gold** (h4–5 s6): 17/4/4.4 · 29/4/5.7 · 35/4/5.7 · 42/5/5.8 · 49/5/5.6. **The darkest fifth drops 1.3 sat and
  the lightest steps hue +1.**
- **Sol silver** (h39 s0): 62 → 102. Very light: polished metal is painted near-white, and light does the rest.
- **Dizana leather** (h2–3 s3): 20 / 20 / 20 / 24 / 51. One flat field, plus a lighter rim (hue +1, sat +0.2).
- **Dizana gold** (h6 s7→6): 32 → 69, **saturation drops 7 → 6.1 on the lightest**.
- **Wardens pillar gold** (h7 s5–7): 9/7/7.0 · 26/7/5.8 · 37/7/5.0 · 58/7/5.6 · 69/7/5.8. **The darkest gold is the
  most saturated** (s7 at L 9).

So hue barely moves: at most one step, toward red on warm metals. Saturation does the temperature work, in both
directions. Dark warm metals stay saturated (pillar, Dizana); dark armour gold loses saturation (Sol). Ours keep one
hue and one saturation per material (PAINT-STUDY 2.3). That rule was already in v1 and still stands.

## 4. Image space (`r2_image.py`; ~260 px tall renders, model pixels only)

| | lit: flat / soft / hard pixels | hard lit lines that are paint edges |
|---|---|---|
| real (10) | flat 0.27–0.73, soft 0.25–0.66, hard 0.00–0.12 | **0.69–1.00** |
| ours (6) | flat 0.25–0.63, soft 0.32–0.57, hard 0.01–0.18 | 0.60–0.97 |

These do not separate at this scale. Flat-shading steps on small triangles land in the "soft" band. Board-03 shows
the flat-shading difference to the eye better than any pixel statistic I tried.

## 5. Bitmap textures in the 2022–2025 cache (`r2_census.py`; `data/census.json`)

Every model with ID ≥ 43000 was decoded (Nex, January 2022, is 43209), plus Yama's re-used IDs: **18,606 models,
8.64 M faces.**

- **156 models (0.84%) have any textured face**, and those are **5,479 faces: 0.063% of all faces.** Inside a textured
  model the textured share is p10 2%, median 10%, p90 33%.
- **No textured face carries transparency** (0 of 5,479).
- Users: foliage and trees (textures 8, 60, 194, 202, 203, 209 and 210 dominate by face count), 68 models with no named
  owner, and these NPCs and items:
  - Lava dragon remodel: texture 31, 6% of faces
  - Lava dragon mask: texture 40, 23%
  - Volcanic and Frozen abyssal whip: textures 40 and 53, 53–58%
  - Magic shortbow (i): texture 34, 18%
  - ToA Wardens' Obelisk NPC: texture 116, **0.9%**
  - a dryad, a farmer and a gnome baller
- **No 2022–2025 boss body, armour piece or endgame weapon from our reference list uses a texture.** The Infernal cape
  (2017) puts animated lava (30 faces) inside painted HSL cells.

**When texture helps:** a substance that should look alive or emissive (lava, ice, magic glow), or foliage, used on
1–58% of a small model's faces and usually animated. **When bare sculpted HSL wins:** everything else. A texture
discards the face's painted ramp and hue (PAINT-STUDY 2.5), and at 1× a face covers a handful of pixels.

## 6. What this says about the owner's "texturing"

The paint statistics of our builds are within Jagex's ranges, and swapping v1 for any other formula barely changes the
render (board-02, |dL*| 2–6). The measurable differences are these:

1. **Flat shading on 6–100% of the area** in four of our six builds, against 0% on every Jagex model (N1, N3).
2. **Darks hidden in cavities instead of designed onto visible plates.** The exposed surface reads as one mid-grey,
   with no graphic value rhythm (P1, P2).
3. **Pure s0 grey as the main material** (§3.4) against Jagex's tinted neutrals.
4. **The role map is the design**, and geometry does not supply it (§3.2, board-02). Which plates are the black slit,
   the white frame, the dark band or the lighter rim is an authoring decision made per plate. Jagex makes it.
   osrs_paint v1 and v2 fill it in with formulas.

## 7. Limits

- Ten hand-picked real models: ranges, not population statistics.
- Materials come from colour families (strict: hue ±1, saturation ±1, greys split by stored hue). Openness has no body
  around worn items.
- Image metrics depend on the camera and the render size.
- Scenery was drawn with the NPC light direction.
- `r2lib.light()` is a port of `model_light.rs`. It matches the client's own `creature_light.exe` output **exactly,
  every corner of every drawn face**, on Vorkath (2,901 faces), Sol (3,860 faces, 4 welded parts), the Warhelm and
  Quiver v4 (flat faces included). Every board picture comes from the executable itself.
- No owner verdict exists on any of this.
