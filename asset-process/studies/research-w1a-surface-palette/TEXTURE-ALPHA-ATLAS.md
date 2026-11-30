# Texture, transparency and emissive atlas (D0.3, W1-A)

2026-11-28. **UNTESTED as recipes.** Board: `render/research-w1a-surface-palette/board-03-textures-alpha-craft.png`.

Data:
- `data/textures.json`: every model with cache id >= 35000, about 2018-2025, 26,606 decoded, 0 undecodable.
- `data/texture-defs.json`: all 210 revision-239 texture definitions; the tiles are in `work/tex/`.
- `data/alpha-sample.json`: the 123 W1-A real subjects and our builds, by alpha band.
- `data/texatlas.json`: the board content.

## 1. Bitmap textures: rare, inset, framed

| measure | value |
|---|---|
| models with any textured face (id >= 35000) | **186 of 26,606 (0.7%)** (R2 found 0.84% for id >= 43000) |
| textured share of a textured model's drawn area, p10 / p50 / p90 | 6% / **36%** / 76% |
| textured models more than 90% wrapped | **7%** (trees, fog and water cards) |
| textured models under 50% textured (inset patches) | **70%** |
| textured models that also use alpha on a textured face | **0** |
| animated textures in use (id >= 35000) | 24 (blue, water-like), 34 (sparkle), 40 (lava); 59 (Infernal cape lava) is in an older model |
| real bosses / armour / weapons in the W1-A sample that are textured | **0 / 1 (Infernal cape) / 0** |

The most-used textures, by models:

| tex | models | used for | animated |
|---|---|---|---|
| 8 | 38 | foliage (Camphor, Ironwood) | |
| 60 | 21 | bark and leaves (Ironwood, Tropical) | |
| 96, 97 | 19, 14 | hieroglyph glyph sheets, no named owner | |
| 6 | 12 | red brick or tile pattern, no named owner | |
| 2 | 17 | stone or stained glass (windows) | |
| 34 | 11 | sparkle (Magic shortbow (i), magic leaves) | yes |
| 209 / 210 | 11 each | Darkwood trees | |
| 15 | 8 | plinths and tables | |
| 116 | 8 | obelisks | |
| 194, 202, 203 | | Camphor and Rosewood foliage | |
| 40 | 4 | lava (Lava dragon mask, Volcanic whip) | yes |
| 98 | | fog | |
| 19 | | scale or rope pattern (Gnome baller, salvage) | |

How Jagex frames a texture (board 03, first exemplar rows):
- **Lava dragon mask** (tex 40): lava only on inset panels, 28% of the faces. Every panel edge borders bare-HSL
  near-black (median frame L 16). The horns and jaw stay HSL.
- **Volcanic / Frozen abyssal whip** (tex 40 / 53): the texture is on the lash segments only (46% / 52%),
  alternating with bare near-black HSL segments. The frame is L 16 on the volcanic whip and L 0 on the frozen one.
- **Infernal cape** (tex 59, animated): 41% of the area. The texture is the front field. The rim and back are
  near-black HSL.
- **Magic shortbow (i)** (tex 34, animated): the sparkle tile is 94% transparent texels, used as a starfield overlay
  on a few extra faces. It never replaces the bow's paint.
- **Varlamore oak** (tex 8 + 60, 88%): the counterexample. Organic foliage scenery is textured nearly all over,
  because the tile is a cut-out leaf card.

**Rules (UNTESTED):**
- **T1.** Never wrap a solid hard-surface mesh in one tile. That is what the Quiver v3 tile-95 attempt did.
- **T2.** Use a texture only for lava, ice, foliage, water or sparkle. Put it on inset panels or segments, 25-55% of
  the item, each patch bordered by L <= 16 bare HSL.
- **T3.** Animated textures 24, 34, 40 and 59 work in the classic renderer; tile 34 is an overlay.
- **T4.** Do not combine a texture with face alpha. Jagex never does.

## 2. Transparency: the creature depth layer

The raw transparency byte is 0 for opaque and higher for more transparent; 254 and 255 are special. In use, its
p10 / p25 / p50 / p75 / p90 values are 40 / 75 / 100 / 150 / 200. 21.3% of models from 2018 on have a translucent
face, mostly shadows, glass and effects.

| class (W1-A real sample) | soft 1-50 (any / median area) | glass 51-150 | faint 151-253 | hot translucent L >= 90 |
|---|---|---|---|---|
| boss (40) | **48%** / 9% | **55%** / 23% | 40% / 8% | 15% / 14% |
| armour (35) | 0% | 6% / 3% | 3% | 0% |
| weapon (26) | 0% | 27% / **38%** | 0% | 0% |
| scenery (22) | 9% / 1% | 41% / 8% | 55% / 10% (mostly ground-shadow decals) | 9% |

Exemplars:
- **Muspah:** the whole body at alpha 49-50, a soft ghost with zero opaque paint.
- **Araxxor:** 17% soft carapace sheen (L 22) and 17% glass venom sacs (L 92, hot).
- **Verzik P3:** 9% soft, 26% glass and 6% faint, layered over priorities 1-5.
- **Nightmare:** 9% soft (L 0 voids), 42% glass tendrils and 14% faint.
- **Duke Sucellus:** 22% soft.
- **Maiden:** 29% soft (L 0) at priority 5.
- **Great Olm:** 21% soft crystal at priorities 2-5.
- **Blue Moon:** 31% glass at L 92 (hot ice) with 8% faint.
- **Amoxliatl:** 75% glass and 14% faint, hot frost.
- **Akkha:** 37% faint shell at priority 10, which on the board reads as a dark outline hull around the opaque body
  (my reading of the render; not verified in the client source).
- **Weapons:** Elidinis' ward (f) 74% glass at alpha 100/130, priority 10; Venator bow 38% at alpha 150; Elysian 89%;
  Tumeken's shadow orb 8% at alpha 140, priorities 10-11.
- **Ours:** Kragox 3% glass and 3% faint venom shells at alpha 85/150/205, priority 4. Vaelgor v2 none. Kaelith v4 2%
  faint.

**Rules (UNTESTED):**
- **A1.** Bosses: consider a soft alpha 1-50 layer (5-20% of the area) on membranes, sheens or ghost parts, and glass
  51-150 shells over opaque cores. Keep the opaque core carrying the silhouette.
- **A2.** Armour stays opaque.
- **A3.** Weapons: glass only on the energy part (orb, limb, sigil), at priority 10-11 like every real held item.
- **A4.** Hot (L >= 90) translucent faces are cores and edges, not shells. That agrees with R4: opaque or near-opaque
  white-hot cores and faint outer shells.
- **A5.** Never count scenery ground-shadow decals as glow.

## 3. Priorities seen with layering

| class | priorities |
|---|---|
| bosses | opaque mostly 4; translucent shells 0-6 (Olm 0-6, Verzik 1-5, Nightmare 0-5, Nylocas 0/2/8) |
| held weapons | 10 on all 26 real weapons (one adds 11), opaque and translucent alike |
| worn armour | spread over 0-10 per piece; 15 of 35 pieces include priority-10 parts |
| scenery | 0-9; ToA sarcophagus layers 0-9 |

This confirms the earlier figure-priority fix: weapons at 10. Per-face depth offsets were not measured here
(Map D0.5).

## What was not checked

- Texture behaviour under every client light and in motion. Animated textures were drawn at one cycle only.
- Texture UV mapping quality and how Jagex chooses the mapping basis (`tools-textures-alpha/FORMAT.md` covers the
  format).
- Translucency sorting in crowded scenes. Alpha was looked at only on isolated models.
