# NPC surface finish: how a boss avoids the matte look (research track N4)

**Status: every rule below is UNTESTED.** It stays untested until the owner judges an asset built from it. Nothing here is acceptance.

Evidence:
- Boards: `{ROOT}/render/research-npc-n4-surface-finish/board-01..03`.
- Data: `data/census.json`, `data/ablation.json` and `data/raw-checks.json` in this folder. They are private and cache-derived.

The owner's complaints this answers, on bosses and on gear:
- *[quoted words withheld]*
- *[quoted words withheld]*

## What the client actually does with an NPC (verified in the source this time)

1. **Model assembly** (`npc_model::mesh`).
   - A single-model NPC is kept exactly as stored, so split vertices would survive.
   - A multi-model NPC goes through `Model::combine`, which welds every equal integer coordinate, so splits die.
2. **Lighting** (`model.light(64 + ambient, 850 + contrast, (-30,-50,-30))`), done once, in the rest pose.
   - The definition's stored contrast is multiplied by 5 when it is decoded.
   - Brightness at a corner = (64 + ambient) + n·sun / (((850 + 5c)·65 >> 8) · count).
   - The shown L is L_paint × brightness >> 7, clamped to 2..126.
3. **What the two header knobs do.**
   - **Ambient** multiplies every value by (64 + a)/64.
   - **Contrast** is a *divisor*. The sun swing falls from ±77 (c = 0) to ±69 (c = 20) and to ±49 (c = 100). Raising it softens; it never sharpens.
4. **Flat faces** (render type 1) use the face normal with 1.5× the divisor, so they get two-thirds of the light swing.
5. **Alpha 254** is not a transparency. The painter draws such a face by copying the neighbouring pixel (a one-pixel smear).

## What 24 real modern bosses do (board 01, board 03)

| Measure | Real (median, IQR or range) | Kragox [Strong] | Vaelgor v3 | Kaelith v5 |
|---|---|---|---|---|
| Split vertices that survive | **0 on all 24** (raw files: 0–4 duplicates in 1,000–3,000 vertices) | 0 | 0 | 55 |
| Flat-shaded share of opaque area | **0% on 22 of 24**; Branda 0.2%, Eldric (ice) 40% | 5.0% (207 of 236 opaque flat faces are glow paint) | 0 | 0 |
| Header ambient / contrast (stored) | 21 of 39 boss-class NPCs at 0/0; the Fortis family at 25/20; soft or ghostly bosses at contrast 60–100 | 0/0 | 0/0 | 0/0 |
| Narrow ≤ 3 u bevel strips (area) | 0.003; only the armoured humanoids are high (Sol 0.079, Nex 0.058, Vardorvis 0.058) | 0.004 | 0.001 | 0.037 |
| Concave ≥ 35° crevices (edge length) | 0.081 (0.068–0.091, max 0.116) | 0.074 | **0.132** | 0.035 |
| Painted L ≤ 12, [quoted words withheld] (area) | **2.5%** (0.3–9.4%; Yama 57%) | **39%** | **38%** | **22%** |
| Saturation of dark paint (L ≤ 25, scale 0..7) | **2.0** (0.8–3.1) | 1.1 | 1.0 | 0.9 |
| Painted L vs up-facing, within material | **+0.14** (+0.06 to +0.26) | −0.03 | +0.06 | +0.18 |
| Painted L vs the side sun, within material | +0.01 (≈ 0) | +0.01 | −0.04 | +0.07 |
| PALE accent: L ≥ 70, s ≤ 2 (bone, teeth, horn, metal) | **5.1%** (2.0–15%) | **0%** | **0%** | **0%** |
| HOT emissive: L ≥ 60, s ≥ 4 | 1.6% of area, mean L 67, peak 76, s 7.0 | 3.7%, L 71 | 4.1%, L 72 | 6.9%, L 79 |
| HOT frame (L above its neighbours) | **+33** (+18 to +46) | +22 | +46 | +63 |
| Textured faces | **0 on all 24** | 0 | 0 | 0 |
| Picture: p99 luma / pixels at luma ≥ 160 | 170 / 2.6% | 143 / 0.3% | 142 / 0.3% | 157 / 0.8% |

## The rules (all UNTESTED)

**R1. Do not split normals on a boss.**
- No real boss does; the raw files are welded.
- Splits do reach the screen on a single-model NPC: variant B changed 56,600 px with visible facets.
- They cost +104% vertices, and any multi-model build welds them away.
- Get hard edges from geometry: crevices, folds and separate parts.

**R2. Flat shading is a crystal or glow effect, not an armour finish.**
- Use render type 1 only on gem, ice or molten-crystal faces, as Eldric does and as Kragox's glow faces do.
- Flat chitin (variant E, 10% of area) changed only 23,778 px and reads as nothing at 480 px: flat faces get two-thirds of the light swing, so dark flat plates stay dark.

**R3. No dead black outside true crevices.**
- Keep painted L ≤ 12 at ≤ 10% of opaque area (real median 2.5%).
- Ramp the darks into L 13–24 rather than crushing them.
- Concave ≥ 35° crevice faces may go 4 L darker.

**R4. Darks carry chroma.**
- Give paint at L ≤ 24 one or two saturation steps (s 2–3) in the body's own hue.
- Real median dark saturation is 2.0; ours is about 1.0.
- s 3 on a charcoal hue turned Vaelgor brown. Use s 2 on charcoal designs.

**R5. Bake top light within each material, never the sun's side direction.**
- Use ±5 L by up-facing within each colour family.
- The side-sun correlation should stay inside ±0.1.

**R6. Every boss needs a pale accent.**
- 5–15% of area in a light neutral material (L 78–92, s 0–1): teeth, horns, claws, spikes, bone masks, steel trim.
- It is the largest single crispness lever measured. On Vaelgor, variant P lifted p99 from 135 to 175, pixels ≥ 160 from 0.2% to 3.5% and glint lines from 0.068 to 0.099, against Vorkath's 0.096.
- It changed 10,899 px and added no faces.

**R7. Emissives are saturated mid-highs, framed in dark.**
- Hot paint at s 6–7 and L 61–89, with the surrounding paint ≥ 30 L darker. The strongest real examples sit at +47 to +63 on near-black: Doom +47, Yama +55, Branda +63.
- Do not whiten glow cores. Tried on Vaelgor (L +18, s 3), they read as bone, not fire.
- Beasts and drakes put the glow in the head (Yama, Doom and Vorkath have 100% of their hot faces there). Elementals and armoured bosses put it in the body core (Branda, Tekton, Akkha 0–3% on the head).

**R8. The NPC header is a global value knob.**
- 15/20 or 25/20 lifts the whole boss without new structure.
- Ambient 25 on top of R3 and R6 overshoots: 10.3% of pixels ≥ 160 against Vorkath's 5.9%.
- Variant F15 (15/20) landed at 6.9%.
- Use contrast 60–100 only for soft, ghostly or furred bosses.

**R9. Narrow bevel strips are an armour rule.**
- Apply W3-B's 1.5–3 u plate-break strips to armoured humanoids (Sol, Nex, Vardorvis carry 0.06–0.08).
- Creatures carry almost none: real median 0.003.

**R10. Use translucency for soft glows. Leave alpha-254 hulls alone.**
- Bright translucent faces (L ≥ 70) over a dark body give an edge-less glow. Branda's blue fire core, Araxxor and Akkha each carry over 5% of opaque area in them.
- Many translucent faces on real bosses are ground shadow discs, not glows.
- Alpha-254 faces on 10 of 24 bosses are large simple hulls (box, capsule, dome, disc). Their purpose was not established; do not copy them as a glow.

**R11. Textures are not needed for the modern boss look.**
- No real modern boss here has a textured body face.

## Recipe for a new boss (UNTESTED; check at 480 px and at about 1× beside the named real boss)

1. Build the geometry with one welded skin (W3-A P4) and concave ≥ 35° crevices at plate breaks (target around 0.08). Add strips only on armoured humanoids.
2. Paint by role:
   - body darks L 13–30 at s 2;
   - top light ±5 within each material;
   - crevices −4;
   - pale accent 5–15% (L 78–92, s 0–1);
   - hot emissive s 6–7, L 64–84, framed ≥ +40 by L ≤ 25.
3. Set the header to 15/20 (25/20 if the paint is already in the upper band).
4. Use no split vertices, no flat faces (unless it is crystal), no textures and no alpha 254.
5. Run `npc_surface_audit.py def:YOUR.def`. Every LOW, HIGH or OUT is a prompt to look at the picture, not a verdict.

Per-concept notes for Ignithrax, Charybdon and Valkyrion are on board 03, section F.

## Departures from the written method

- Variants **B** (split vertices) and **E/E2** (flat faces) depart from the standing all-smooth, no-split practice in `OSRS-ASSETS-METHOD.md` and `HEAVY-RESEARCH-SYNTHESIS.md`. They are single-variable tests requested by the brief, not recommendations; the data confirms the method.
- Variant **C** and the pale lift in **P** were applied by a script to the shipped colours, not hand-painted. A real build should paint these roles by hand on the concept.
