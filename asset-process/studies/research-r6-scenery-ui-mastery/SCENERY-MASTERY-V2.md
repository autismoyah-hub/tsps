# SCENERY-MASTERY-V2: carved relief, banding, 360° silhouettes and organic grammar (research track R6)

2026-11-28. **Every rule here is UNTESTED.** No rule here has been judged by the owner on an asset built to it. The
numbers come from cache revision 239 and stay on this machine. Source data: `data/measure.json` / `data/measure.md`
(made by `r6_measure.py`). Boards: `render/research-r6-scenery-ui-mastery/board-01-...png` and `board-02-...png`.

## How the numbers were taken

**Real set A, architecture (8):**
- Wardens pillar 45582 (ToA 2022)
- Necropolis obelisk 44296 (ToA 2022)
- Colosseum arena pillar 52490 (Fortis 2024)
- Column of Kourend 52704 (Civitas 2024)
- Statue of King Maximus 52716 (Civitas 2024)
- Broken Pillar 49238 (DT2 2023)
- Overgrown pillar 57576 (Varlamore 2025)
- Cam Torum brazier 56976 (2024)

**Real set B, organic (8):**
- Cypress 52449
- Auburnvale pine 55122
- Varlamore oak 51772
- Custodia large roots 57221
- Tree root 56776
- Stranglewood rock 48569
- Ancient essence crystals 46701
- Strange Vine 46416

**Ours:**
- Rift Obelisk (`obelisk-final.bin`, owner verdict: Strong, [quoted words withheld], and *"even here we can
  improve geometry and texturing substantially"*)
- Solar Brazier (`brazier.bin`, owner verdict: Strong)
- The env-craft proof tree (`out/tree.bin`, never judged)

**How each measure was taken:**
- **Seen colours, tones, dark shares:** taken over the visible pixels of 8 views at game pitch. The views are an
  orthographic numpy raster through the client palette at brightness 128. This raster is not the client renderer.
- **Bands and profile:** from the front view at pitch 0.
- **Lit numbers:** env_study's port of the client's loc light.
- **Boards:** every LIT picture on the boards is the client itself (asset_arena on the Fortis sand).

## The two headline answers

**Why can the Strong Rift Obelisk still improve "substantially"?**
- **The side collapses.** Over the upper 70% of its height, the obelisk is **0.22** as wide from the side as from the
  front. Real architecture measures **0.53–1.00 (median 0.98)**.
- **Its 8-angle silhouette constancy is 0.47.** Real architecture measures **0.71–0.92**.
- No real monument in the set is a slab. Each one is a column, block or statue that reads from all four sides. The
  owner's [quoted words withheld] is the largest measured gap.
- **It uses about twice the colours.** It has 18 colours (16 seen); the real median is 8 (7.5 seen).
- **Its stone is dead grey.** 63% of seen pixels are S0 grey.
- **The paint does the light's job.** Light r² is **0.31**, against a real median of **0.60**. 16% of its faces are
  flat; the real median is 0%.
- **It sits dark.** Lit L p50 is 17; the real median is 28.5.
- **It is under-carved.** Concave fold share is 0.071, at the bottom of the real range (0.06–0.18, median 0.108).

**Why the Brazier can improve:**
- It has the noisiest surface measured: **58% flat faces**, **41 colours (34 seen)**, **13 tones** in its main
  stone.
- Its light r² is **0.21**. Its broad planes are 0.12 (real median 0.39). Its concave share is 0.038.
- Its benchmark, Cam Torum 56976, has 7 colours, 0% flat faces, 4 tones, concave 0.167 and r² 0.37.
- The Brazier is Strong on palette and design. Its *surface* is still a faceted gradient where Jagex uses a few big
  smooth-lit plates.

## Rules (all UNTESTED)

### S1. Read from all four sides

**Rule:**
- Over the upper 70% of the height, the side-to-front width ratio should be **≥ 0.5**.
- The 8-yaw silhouette min/max should be **≥ 0.7**.
- A gate- or portal-shaped monument gets jambs at least half as deep as the opening is wide, or a four-way crown,
  so the side shows a mass and not an edge.

**Evidence:**
- Real set A: ratio 0.53–1.00, constancy 0.71–0.92.
- Obelisk: 0.22 and 0.47. Board-01, SILHOUETTE column: the obelisk's 90° view is a needle.
- Brazier: 0.98 and 0.90. It passes.

**Falsified if:** the owner judges a deepened obelisk no better from the side or 3/4 than the shipped one.

### S2. Palette economy

**Rule:**
- 5–15 colours seen on architecture.
- 2–7 lightness tones in the main material.
- Fewer is normal. The set's median is 7.5 colours and 3.5 tones.

**Evidence:**
- Real set A: 5–15 seen, tones 2–7.
- Obelisk: 16 seen, 5 tones. Borderline.
- Brazier: 34 seen, 13 tones. That is twice the real maximum.

**Falsified if:** a 10-colour repaint of the brazier on the same mesh is judged worse.

### S3. Smooth stone; flat only for crystal

**Rule:**
- All stone, metal and wood faces smooth (render type 0).
- Flat faces only where the object is meant to read as cut crystal.

**Evidence:**
- Real architecture: median 0% flat. Only the crystalline Necropolis obelisk is 64% flat; the DT2 pillar is 3%.
- The essence crystals are 63% flat. That is the crystal exception again.
- This agrees with R2's finding of "0 flat on 10 real models".
- Brazier: 58% flat. Obelisk: 16% flat.

**Falsified if:** the all-smooth brazier is judged worse on the same paint.

### S4. Let the loc light shade

**Rule:**
- Main stone painted so that lit L p50 lands at about **25–35**, with a span of about **30–45**, and light r²
  **≥ 0.4**.
- Do this by raising the body L and removing paint steps inside plates, not by raising the definition's ambient.

**Evidence:**
- Real set A: p50 10–39 (median 28.5), span 23–56 (median 36), r² 0.37–0.85.
- Obelisk: 17 / 33 / 0.31. Brazier: 15 / 18 / 0.21.
- The ambient lever is small (see O4).

**Falsified if:** the owner prefers the darker obelisk beside the Wardens pillar.

### S5. Carve, don't paint, the relief

**Rule:**
- Concave fold share **≥ 0.10**.
- Recessed grooves (inset bands one step deep), stepped cornices and stepped plinths.
- The silhouette should show ledges: **6–23** in the front profile (median 12.5).

**Evidence:**
- Real set A: concave 0.06–0.18 (Fortis capital 0.183, Overgrown 0.171, Cam Torum 0.167).
- Obelisk: 0.071. Brazier: 0.038.
- Board-01 CAP strip: the Fortis capital is a stepped, undercut block. It carries a painted star inlay on its top
  plane and a green acanthus band. The Wardens cap is one big gold block. Our obelisk crown is about 12 thin spikes:
  high-frequency silhouette where Jagex puts one or two large shapes.

**Falsified if:** a carved-groove obelisk is judged no better on "geometry".

### S6. One band, one ledge

**Rule:**
- Value bands sit on geometric steps.
- About 6 bands on a tall monument (real 2–9), and at most about 2 of them dark.
- Do not paint stripes across a flat plane.

**Evidence:**
- Real set A: median 6 bands, 1 dark band.
- Board-01 BASE strip:
  - Maximus's orange, blue and cream stripes are each one plinth step.
  - The Fortis teal band is the column foot.
  - The Wardens gold collars are whole ledges (thick plates).
- Obelisk: 11 bands, 4 dark. Its twin thin gold moulding lines read as wire, not collars.
- Brazier: 12 bands, 6 dark.

**Falsified if:** the owner prefers the thin-line moulding.

### S7. Bases: the same stone, or a real ground apron, but not a gradient

**Rule:**
- Most modern bases are **the same material** as the shaft. Real base ΔL has a median of 0 and ΔHue of 0–6.
- When a base differs, it is one of two things:
  - a **ground apron** decal: Necropolis concentric sand/stone rings, the Wardens translucent shadow plate, or the DT2
    rubble pile;
  - **painted plinth steps** (Maximus).
- Moss covers the whole Overgrown pillar, not only its foot.

**Evidence:**
- 3 of 8 real pieces have an apron.
- 0 of 8 have a sand-dust or moss gradient at the foot. The brief's [quoted words withheld] was **not**
  found as a pattern.
- Our obelisk's base is −17 L under its median, with a hue shift of 7. It is a dark plinth, which is acceptable.

**Falsified if:** an apron on the obelisk is judged worse than none.

### S8. Tinted neutrals are a tendency, not a law on scenery

**Rule:**
- No rule. This reports R2's claim checked against scenery.

**Evidence:**
- R2's "tinted neutrals, not S=0 grey" does not transfer cleanly. The share of S0 grey varies widely:
  - Column of Kourend: 98% S0
  - Fortis: 51%
  - Wardens: 38%
  - Maximus, Necropolis, Cam Torum: 0%
- Obelisk: 63% S0.
- What separates our grey from Kourend's grey is S4 (lit value) and S5 (carving), not saturation.

### S9. Near-black banding (R2 V-rule) does not transfer to architecture

**Rule:**
- No rule. This reports R2's claim checked against scenery.

**Evidence:**
- On scenery, near-black (L < 16) has a median of **0%**. Only the Wardens pillar uses it, at 34%, as a material
  (black stone), not as bands.
- R2's "7–28% exposed dark" was measured on gear and bosses.
- Do **not** add dark banding to stone monuments on R2's evidence.

## Organic rules (all UNTESTED)

### O1. Notched, layered canopies

**Rule:**
- A tree crown is many overlapping tufts or tiers. Its silhouette is notched: front-profile ledges about 20–35 on a
  2x2 tree.
- It is not one faceted mass.

**Evidence:**
- Cypress: 38 pieces, concave 0.208, 35 ledges.
- Pine: 29 pieces in stacked tiers of cards, 23 ledges.
- Our tree: 10 ledges, concave 0.073. Board-02 CANOPY strip: one rounded lump with 3 tones.

### O2. Our organic paint and light are already in band; the gap is shape

**Evidence:**

| | colours | tones | lit L p50 / span | light r² |
|---|---|---|---|---|
| Real set B | 2–13 (median 4.5) | 1–4 | 12.5 / 16 | 0.75 |
| Our tree | 11 | 3 | 12 / 19 | 0.79 |

On these numbers our tree is inside the real ranges. What the metrics do **not** capture is what board-02 shows:
- canopy grammar (O1);
- a uniform, untapered trunk where the pine's trunk is thin and fast-tapering with flared root cards;
- the root blob at the tree's base.

### O3. Bark and roots are blocked in 1–2 values

**Evidence:**
- Tree root 56776 has 4 colours, 1 main tone and 100% dark (L < 28).
- The Custodia roots have 5 colours.
- The real "fissure" read comes from Gouraud light over twisted geometry (light r² 0.83–0.88), not painted cracks.

### O4. The ambient/contrast lever is small

**Evidence:**
- Board-02, bottom strip: our tree drawn by the client at seven real definition pairs, from (−10, 20) to (30, 10).
- The mean luminance of its pixels moves only **51 → 75 of 255**. Its p10–p90 spread stays about 47–50
  (`data/tree-light-variants.json`).
- Lighting does not fix organic pieces. Ship the median pair (ambient 20, contrast 20) and fix the shape.

### O5. Modern leafy trees can be textured

**Evidence:**
- The Varlamore oak 51772 (2024) is **87% textured** (textures 8 and 60) and has 114 triangles.
- This contradicts ENV-CRAFT's "0 of 20 scenery models use a texture".
- A Varlamore-standard deciduous tree may need textured leaf cards. This is untested in our pipeline for scenery
  (tools-textures-alpha exists).

### O6. Ground contact

**Rule:**
- Roots, rocks and vines spread onto the ground: real low-face share median 0.27, rock 34%, roots 29–32%.
- Trees mostly do not: cypress 4%, pine 8%.

**Evidence:**
- Our tree (19%) is fine.
- Only the tree root 56776 (and, in set A, the DT2 broken pillar) sinks below the ground, by 1 unit. Nothing else
  needs a ground cut.
- The oak's 37% low-face share is its textured ground card, not roots.

## What to change, concretely (proposals for the Teacher; nothing here was built)

**Rift Obelisk v2:**
- Deepen the arch jambs to at least 50% of the opening width, or make the crown four-way (S1).
- Replace the ~12 crown spikes with 2–4 large obsidian blades (S5 cap grammar).
- Turn the twin gold lines into one thick gold collar ledge (S6).
- Collapse to about 8–10 colours (S2).
- Raise the stone body L so lit p50 is about 28 (S4).
- Make every non-crystal face smooth (S3).
- Cut 2–3 recessed glyph grooves into the jamb faces (S5).
- Consider a Necropolis-style ground apron (S7).

**Solar Brazier v2 (same design):**
- Make the stone all-smooth (S3).
- Repaint the 13 stone tones as 3–4 per-plate tones (S2), and the flame in 4–6 large planes as Cam Torum does.
- Increase broad planes by merging facets (S5).

**Proof tree v2:**
- Build the crown from 15–30 overlapping tufts or tiers (O1).
- Give the trunk a tapered profile with 3–4 flared root cards.
- Try a textured leaf-card variant (O5).
- Do not touch the lighting (O4).

## Limits

- The unlit views are my own orthographic raster through the client palette, not the client renderer. The lit
  columns are the client.
- The scenery light direction used in the lit columns is the client's own loc light. The numbers' "lit L" comes from
  env_study's port of that light.
- Eight models per class is a small sample. One of them (Kourend, 195 pieces and 98% S0) is an outlier on two measures.
- Band and ledge counts depend on my thresholds (8 L; 4% of the width): they are comparable across subjects, not
  absolute.
- "Organic" metrics do not separate our tree from real trees. The board does. No numeric canopy-grammar measure was
  validated.
- The animated subjects (Obelisk, Cam Torum) were measured at rest. They were drawn at client cycle 4.
