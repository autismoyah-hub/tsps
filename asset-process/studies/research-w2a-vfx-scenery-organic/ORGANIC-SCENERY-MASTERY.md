# ORGANIC-SCENERY-MASTERY: trees, textured canopies, trunks and roots, rocks and cliffs, crystals, water

Wave 2, track W2-A, map topic D6.2. Private: revision-239 cache-derived. **Every rule here is UNTESTED.** This is the
first wide organic study. R6 measured 8 pieces and drew canopy grammar but did not measure it.

Board: `render/research-w2a-vfx-scenery-organic/board-04-organic-trees-rocks-water.png`.
- A: the texture tiles in use.
- B: three charts.
- C: every piece, lit front ¾, lit side and unlit wire. Textured faces show as a magenta checker in the wire.

Data: `data/p4-organic.json`; aggregates in `data/summary.json`. Texture definitions come from W1-A
`data/texture-defs.json` and its tiles (read only).

## Method

**53 real pieces, 2018–2025.**

| group | count | pieces |
|---|---|---|
| Trees | 24 | Varlamore oak 51772, two cypresses, Auburnvale pine, pine 57161, two palms, tropical tree, acacia, stonepine, jatoba, camphor, ironwood, rosewood, cacao, redwood, Prifddinas tree, Stranglewood strangled tree and pine, long-branched tree, darkwood, yew, crab apple, orange |
| Trunks, roots, logs | 6 | |
| Rocks and a cliff wall | 10 | |
| Crystals | 6 | DT2 essence, Prifddinas support and outcrop, Crystal of Ithell, ToA teleport crystal, crystal spire |
| Water | 6 | three waterfalls, icy pool, scrying pool, and the Infernal rift. The rift turned out to be a magenta portal, not lava, so **no lava piece is in the set**. |
| Coral | 1 | |

- **Pictures:** the client's loc path on Fortis sand (R6 `client_lit`, read only).
- **Measures:**
  - `env_study` geometry and paint (via R6 `env_numbers`).
  - Texture share and ids.
  - **UV span:** the median of (|PM| + |PN|) ÷ 2 of each textured face's texture triangle, in model units. It is the
    distance one tile repeat covers.
  - The textured faces' colour L.
  - Loose pieces (vertex-connected components) and canopy clusters (pieces above 45% height).
  - Base sinking.
  - Trunk lean, flare and twist, from the lowest 40%:
    - lean = centroid drift ÷ height;
    - flare = width at 0–10% ÷ width at 20–40%;
    - twist = the summed rotation of each slice's principal axis.
  - Up-facing strata levels.

## 1. Canopies: two modern ways, both used in Varlamore

| | **textured leaf-card blobs** (10 trees) | **faceted clusters** (14 trees) |
|---|---|---|
| examples | oak 51772 (2024), jatoba, camphor, ironwood, rosewood, yew, crab apple, darkwood, acacia / stonepine canopies | cypress 52449 (2024), Auburnvale pine (2025), palms, tropical, cacao, redwood, Prifddinas, Stranglewood |
| textured share | 42–94% (oak 87%) | 0% |
| faces | **114–681** (oak: **114 faces on a 4×4**); darkwood 2,070 | 344–3,449 (cypress 1,149) |
| canopy | 3–8 large closed low-poly lumps, each wrapped in the leaf tile | 1–21+ small faceted clusters (cypress: 38 pieces, 21 above mid-height) |
| painted colours ≥ 1% | p50 **2** (1–4): only the trunk is painted | p50 **8** (5–10) |
| detail comes from | the texture: cut-out leaf tiles, 18–34% transparent texels | many small pieces and 6–10 colour value steps (cypress L 16–28) |

**The tiles in use** (board 04 A):

| tex | used on | transparent texels |
|---|---|---|
| **8** | oak, jatoba, camphor, ironwood, yew, crab apple | **19%** |
| **60** | bark-leaf mix: oak, ironwood, yew | 0% |
| **90** | acacia, stonepine | 19% |
| **202 / 203** | rosewood | 34% / 1% |
| **209 / 210** | darkwood (red foliage) | 25% / 3% |

None is animated.

**UV scale.** One tile repeat spans **54–144 model units** (p50 70 ≈ half a game tile):
- oak tex 8: 136, tex 60: 144;
- jatoba / ironwood / crab apple: 54–59;
- acacia: 128;
- rosewood: 41–55.

The tile is NOT stretched over the whole canopy. It repeats 3–8 times across a lump.

**The textured face's colour word is a brightness dial.** The face carries texture + colour; L sets the value:
- **L 127 (full)** on oak, jatoba, camphor, ironwood, yew and crab apple;
- **L 18** on acacia and stonepine, which darkens the same tile 90 into deep shade-green canopy tops;
- **L 39** on rosewood;
- **L 109** on darkwood.

This is how one leaf tile gives light and dark trees. It agrees with W1-A T4: textured faces carry no face alpha (0 of
the 10).

## 2. Trunks and roots

| measure | trees (19 with a trunk) p10 / p50 / p90 | notes |
|---|---|---|
| flare (base ÷ 20–40% width) | 0.50 / **1.5** / 4.7 | pines 4.7–5.1 (root cards), jatoba 4.9, crab apple 4.4; the textured oak 0.47 has the canopy wider than the base |
| twist (summed slice rotation) | 54° / **92°** / 159° | Stranglewood 137–158°, Auburnvale pine 163°, yew 209° |
| lean (drift ÷ 0.4 height) | 0.006 / **0.09** / 0.29 | strangled 0.25, crab apple 0.24 |
| trunk paint | bark `0/1/30–45` grey-brown, `3/2/18`, `6/3–4/18–26`, `10/1–2/12–41`, `16/2/12–16` | 3–6 value steps |

- **Roots** (Custodia roots 57221, tree roots 56776 / 56781, warped roots 49903):
  - 3–15 separate snaking pieces;
  - lean 0.25–0.8 (they sprawl);
  - concave 0.10–0.21, except the smooth warped roots at 0.007;
  - 4–9 colours.
- **The oak 51772 canopy is only 42 textured faces.** On all 10 textured trees no textured face also carries face alpha.
  The darkwood's 92 alpha faces are untextured.

## 3. Ground contact: trees are NOT sunk; rocks, logs and water are

| group | sunk below 0 (model units) p50 (range) |
|---|---|
| trees (24) | **0** (0–3) |
| trunks / logs | 1 (0–20); fallen tree 20 |
| water | 5 (0–20); waterfalls 10, icy pool 20 |
| rocks | 0 (0–470); outcrop 59125 sunk 47; treacherous sea rock 470 (sits in water) |

The brief's [quoted words withheld] holds for **logs, pools, waterfalls and some outcrops, not for trees**.
Trees meet the ground with flare and root cards instead.

## 4. Rocks and cliffs

| measure | 10 rocks / cliff p10 / p50 / p90 | standouts |
|---|---|---|
| concave folds | 0.03 / **0.08** / 0.22 | beautiful rock 0.29, gem rock 0.21, outcrop 44109 0.16 |
| up-facing strata levels (≥ 1% area each) | 1 / **2.5** / 4 | |
| colours ≥ 1% | 3 / **8** / 12.5 | gem rock 17 |

- The **layered look comes from 2–4 up-facing ledge levels, not texture.** 0 of 10 rocks are textured.
- Paint: one stone family in 4–8 value steps, plus a moss or mineral accent where wanted.
- Big boulders are a few large planes (Stranglewood rock: concave 0.03). Hero rocks are deeply folded (0.2–0.3).

## 5. Crystals

| crystal | build | alpha (0 = opaque, 255 = invisible) | paint | amb / con |
|---|---|---|---|---|
| Prifddinas outcrop 36217 | 6 separate tall shards | **100% faces, alpha 75** | ONE colour `32/1/99` (pale blue-white) | 10 / 5 |
| Crystal of Ithell 58935 | 18 shards, a star cluster | 100% faces, alpha 100 / 200 | one colour `0/0/61` | 0 / 0 |
| ToA teleport crystal 45137 | a floating rhombus + falling shards, animated | 88%, alpha 100–230 | `60/6/84`, `60/7/61` magenta | 60 / 60 |
| Crystal spire 36493 | spire on a base, animated | 36%, alpha 75 / 254 | `42/0/103`, `32/1/99` (glow 51%) | 10 / 0 |
| DT2 essence crystals 46701 | purple crystal set into pale stone | opaque | `32/0/97–117` stone + violet `52/3/37` | 0 / 35 |
| Prifddinas support 36370 | twisting branch, crystal tips | 2% | 12 colours, L 10–99 | 10 / 0 |

- **Translucent crystals are one or two pale colours at alpha 75–200.** They read by translucency against what is
  behind them, not by a painted ladder.
- **"Glow" is high L (97–117) on low saturation,** not ambient. Ambient stays 0–10, except the animated ToA crystal at
  60.

## 6. Water

| water | build | alpha | animated |
|---|---|---|---|
| Waterfalls 44602 / 51484 | a curved sheet + foam puff spheres at the foot; 28–38 pieces | **58–63% of faces, alpha 16–64** (only 6–25% see-through: nearly opaque) | yes (vertex sequence) |
| Waterfall 45398 (7×5) | a dry ravine scene | opaque | no |
| Icy pool 54279 | particles + pale `40/0/119` surface | 4% | yes |
| Scrying pool 55907 | a purple basin, 13 colours | 1% | yes |

- **No piece in the sample uses an animated (scrolling) texture.** W1-A lists animated tiles 24 (water), 34 (sparkle)
  and 40 (lava) in 24 models with id ≥ 35000. None of those was in this organic sample.
- Modern waterfalls move by vertex animation of nearly opaque sheets.
- **Gap: no lava pool was measured.** The Infernal rift 56397 is a magenta portal (alpha 100–170, `51/6/76`), not lava.

## 7. Rules (all UNTESTED)

- **O1.** Two canopy builds, chosen by tree type:
  - (a) **Broadleaf:** 3–8 closed low-poly lumps (≈ 100–700 faces in total) wrapped in a cut-out leaf tile (tex 8 / 90 /
    203). One repeat per 54–140 units. The textured face's L sets the value: 127 sunlit, 18–40 shade.
  - (b) **Conifer and stylised:** 20–40 small untextured faceted clusters in 6–10 value steps.
- **O2.** Trunks flare at the base (≥ 1.5×; conifers 4–5× with root cards), twist 50–160° over the lower 40%, and lean
  0.05–0.3. Bark is untextured 3–6 grey-brown steps, or tex 60.
- **O3.** Trees sit at 0. Sink logs, pools, waterfalls and rocks 10–50 units.
- **O4.** Rocks: 2–4 up-facing ledge levels, concave 0.08–0.3, 4–8 stone steps. No texture.
- **O5.** Crystals: 1–2 pale colours (s 0–1, L 60–120) on all faces at alpha 75–200. Or opaque violet set into pale
  stone. Never a rainbow ladder.
- **O6.** Water: nearly opaque sheets (alpha 16–64) moved by a vertex sequence, plus foam puffs at the foot. Use an
  animated tile only where W1-A's 24 / 40 apply.

**Proof proposal (Map D6.2 test).**
1. Rebuild the oak 51772 blind with O1a (≤ 150 faces, tex 8 + 60). Rebuild one Stranglewood rock with O4.
2. Compare each beside the real piece, lit on Fortis sand.
3. Then, for the Eclipse Sanctum, build one broadleaf shrine tree (O1a + O2) and one translucent crystal cluster (O5).

## 8. What I did not check, and what is wrong with this

- **No owner judgment. Nothing was built.**
- **Twist uses the principal axis of each slice.** On round trunks that axis is noisy. The palm and ironwood report 0
  because their lower slices were degenerate.
- **The [quoted words withheld] count is per loose piece.** A single welded canopy counts as 1 even if it has many lobes.
- **Acacia and stonepine (7×7)** look like canopy-only pieces, probably the tops of larger trees. They are reported as
  measured.
- **"Pine tree" 57161** is a chopped stump with ferns.
- **Animated pieces are drawn at cycle 4.** Water motion and texture scrolling were not filmed.
- The UV span assumes the texture-triangle P / M / N layout of `osrscache.decode_model`. It was not checked against the
  client's `texture_uv`.
