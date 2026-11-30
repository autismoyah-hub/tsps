# ENV-CRAFT: how modern Jagex scenery is built, measured (research track #3)

Status 2026-11-28. **Every rule here is UNTESTED: no environment asset built to it has been judged by the owner.**
Private to this machine (cache-derived numbers and renders). Folder `{ROOT}/studies/research-environments-craft/`,
boards `{ROOT}/render/research-environments-craft-proof/`.
`P` = `{PYTHON} -I -B` (Python 3.13.17, NumPy 2.5.5, Pillow 13.0.0).

```
P env_study.py measure ; P env_study.py table      -> data/study.json, data/tables.md, data/bands.json
P board_study.py                                  -> board-01-arch-and-organic-study.png (20 real models in the client)
P envcheck.py --calibrate                         -> data/envcheck-calibration.txt
```

## 1. What was measured

20 real revision-239 scenery objects, read as the client places them with shape 10: the definition's models for
that shape merged, recoloured, scaled by the scale opcodes; the client's own loc light applied for the lit numbers
(`location_merge.rs` / `world_mesh.rs`: `model.light(64 + ambient, 768 + contrast x 5, [-50, -10, -50])`,
`model_light.rs`). Picked with `scout.py` (gameval names + the map's placement index) from areas we had not studied:
Fortis Colosseum and Civitas illa Fortis, Cam Torum / Ruins of Ralos, Tombs of Amascut, Desert Treasure II,
Prifddinas, Auburnvale / Custodia, Yama. 18 of the 20 are 2019-2025 content; the two Prifddinas crystals are 2019.

| category | models (id: what) |
|---|---|
| A monumental architecture (6) | 52490 Fortis Colosseum arena pillar 3x3 · 52401 Civitas temple pillar 2x2 · 51404 Ruins of Ralos broken temple pillar 2x2 · 45582 ToA Wardens pillar 2x2 · 44296 Necropolis obelisk 4x3 · 44111 desert rock steps 2x2 |
| B animated set-pieces / translucent (6) | 56976 Cam Torum brazier 2x2 · 56710 moon-puzzle brazier 1x1 · 45866 Akkha teleport crystal 2x2 · 52447 Civitas fountain 3x3 · 51424 Ancient fountainhead 2x2 · 56249 Yama's glowing portal 3x3 |
| C organic (8) | 52449 Varlamore cypress 2x2 · 36672 Prifddinas tree 2x2 · 55122 Auburnvale pine 2x2 · 57221 Custodia large roots 3x1 · 48569 Stranglewood rock 2x2 · 44109 desert outcrop 2x2 · 36370 Prifddinas crystal support 3x3 · 36217 Prifddinas ore crystal 1x1 |
| D lighting / contact / scale grammar | measured on all 20 (sections 4-5) |

Looked at, all 20, in the client: `board-01-arch-and-organic-study.png` (Fortis floor, front 3/4, player for scale,
the numbers under each cell). Not every model is a clean free-standing prop: 36370 is a wall-attached crystal
support (it hangs off adjacent geometry), 44111 / 44109 are terrain-edge pieces whose hidden side is open; their
numbers are kept but read with that in mind.

## 2. Findings in one screen

1. **No textures, anywhere.** 0 of 20 models has a single textured face (verified per face). Scenery is bare HSL.
2. **Welded Gouraud is the norm.** 0 duplicate vertex positions in 13 of 13 models checked; flat-shaded face share
   median 0.12 on architecture, 0.01 on set-pieces, 0.02 on organic. Flat shading appears on crystals (36217: 100%),
   obelisks and cut steps (44296 0.64, 44111 0.42) and Yama's portal shards (0.41). Hard stone edges come from
   geometry (chamfer bands, planar regions), not from split normals.
3. **The engine light does much of the shading, so the painted ramps are narrow.** The lit-value variance explained
   by the client light: median 0.51 (architecture), 0.40 (set-pieces, whose glow is painted), 0.78 (organic; 0.88-0.98
   on the desert rocks, cypress and roots, which are painted almost one colour). Main-material painted span: median
   15.5 L in 4 tones on architecture, 3 L in 2-3 tones on organic pieces (worn gear: 21-62 L).
4. **Paint barely changes inside flat areas** on scenery: 0.003-0.086 of flat-area edge length on architecture
   (median 0.058), organic median 0.073. Worn gear: 0.10-0.25. A gear-style mottled facet paint is wrong here.
5. **Architecture is mostly coplanar planes**: planar edges 0.32-0.60 (median 0.53), broad coplanar regions
   0.21-0.78 of area (median 0.66), concave carving 0.06-0.18 (median 0.12), firm folds median 0.10.
6. **Organic pieces are big triangles at firm folds, not big planes**: firm 30-50 degree folds 0.08-0.25 (median
   0.18, twice architecture), planar edges 0.15-0.34, broad planes only 0.005-0.24 (median 0.09). A [quoted words withheld]
   in the modern game is a low-count triangulated hull, smooth-shaded, not slabs.
7. **Ground contact is a clean cut.** No model has a ground skirt (up-facing faces outside the footprint below
   y 12: 0.000 on all 20). 17 of 20 sit at exactly y = 0; the Prifddinas tree sinks 3, the ore crystal 1, Yama's
   portal 30 (its glow disc is below the floor). Overhang outside the footprint is at most 0.063.
8. **Scale for a 2x2**: real 2x2 trees are 463-781 units tall (h/tile 1.8-3.05), 2x2 architecture 368-762.
   Our first proof tree was 303 tall: squat for its footprint (section 6 of REPORT.md).
9. **Animated set-pieces**: one static base on 1-2 vertex labels, the moving part on many (braziers 35 labels);
   0.33-0.41 of faces move (fountainhead 0.11: only the water; portal 0.78); rotate + scale transforms dominate,
   all six use alpha transforms (type 5); alpha values 40-245; translucent area 0.18-0.28 (portal 0.95).
   Random start on 5 of 6 (the moon-puzzle brazier is synchronised).
10. **Definition light bytes differ by kind**: ambient median 10 (architecture), 32.5 (set-pieces), 12.5 (organic);
    contrast 20 / 22.5 / 15. Set-pieces are brighter and harder-lit; trees and rocks are soft.

## 3. Construction rules (UNTESTED; each cites its numbers)

### 3.1 Shading and welding (all kinds)
- Export welded and smooth (Gouraud). Make a crisp stone edge with a 2-6 unit chamfer band, not with `_flat`.
  Flat-shade only crystal, cut gem and shard faces. Real: 0 split vertices; flat share medians 0.12 / 0.01 / 0.02.
- No texture. A textured face ignores its HSL (PAINT-STUDY.md); 0 of 20 scenery models uses one.

### 3.2 Architecture (pillars, plinths, obelisks, steps)
- Fill 0.60-0.94 of the footprint (median 0.76); height 1.3-3.0 tile widths (2x2: 368-762 units); 104-192
  triangles per tile (median 174; the broken Ralos pillar 423).
- Big coplanar faces (broad-plane share 0.5-0.78) cut by carving: concave folds 0.10-0.15 of edge length. Steps
  and courses (Wardens pillar, Colosseum pillar) give both: planar treads plus concave reveals.
- Bands of a second material (gold capital band on 45582, green capitals on 52401) are 1-2 extra hue families;
  3-4 hue families at most (families >= 3% of area: 1-4).

### 3.3 Organic (trees, roots, rocks, crystals)
- Rocks: a few big triangles per boulder at firm folds (0.14-0.25), smooth-shaded, several boulders as separate
  shells (Stranglewood rock = 5 boulders, 124 tris/tile); flat contact at y = 0.
- Trees: tall (2x2 trees 463-781), canopy in separated tiers / tufts with dark undersides (Prifddinas tree), or one
  dense column (cypress); concave 0.21-0.24 (tufts overlapping), painted almost one green (cypress L 18-20; Prif
  L 10-28) and left to the light; dark share 0.57-0.74.
- Crystals: flat-shaded, light, often fully translucent (36217: one colour L 99 at alpha 75).

### 3.4 Animated set-pieces
- Keep the stone/metal base static on one reserved label (Solar Brazier skel/rig.json: label 0) and put every
  moving element (tongue, ember, crystal, water sheet) on its own joint with a pivot ring ('_foot').
- Plan 0.3-0.4 of faces moving, rotate + scale for flames, move for embers/crystals, alpha on every moving group,
  translucent area about a quarter of the model, alpha bytes 40-245 (never 254/255: the client hides those).
- Random start on (opcode 89 absent) unless the piece is part of a synchronised puzzle.

## 4. Light, contrast and paint (category D)

The client lights a loc per vertex (smooth faces) or per face (flat, 1.5x divisor):
`brightness = 64 + ambient + (n . L) / ((768 + 5 x contrast) x |L| / 256)` with `L = (-50, -10, -50)`, |n| = 256,
and draws `L_painted x brightness / 128` (clamped 2..126). With ambient 10 / contrast 20 a smooth face turned to the
light is drawn ~1.2x its paint, one turned away ~0.1x; contrast 60 narrows that, ambient 50 lifts everything.
Measured brightness p10..p90 (/128): architecture 2-133 (2 = the Wardens pillar, ambient -20; the others 29-133), set-pieces 46-149, organic 15-145.

| kind | ambient (stored) | contrast (stored) | painted L p50 | lit L p50 | lit span p10..p90 | light r2 | dark share (L<20) |
|---|---|---|---|---|---|---|---|
| architecture | -20..30 (median 10) | 20..30 (20) | 16-41 (31.5) | 7-31 (23) | 16-46 (28.5) | 0.40-0.98 (0.51) | 0-0.66 (0.04) |
| set-pieces | 15..50 (32.5) | 10..60 (22.5) | 22-88 (34) | 18-82 (26.5) | 20-46 (26.5) | 0.04-1.0 (0.40) | 0-0.36 (0) |
| organic | -10..25 (12.5) | 0..20 (15) | 12-99 (29.5) | 7-57 (12.5) | 15-80 (24) | 0.26-1.0 (0.78) | 0-0.74 (0.19) |

(exact per-model values: the tables below; `envcheck.py` recommends ambient/contrast by searching the kind's range
for the lit p50 and span closest to these medians.)

## 5. What this study does not establish

- Twenty hand-picked models, two to eight per kind: the bands are wide and are ranges of what exists, not targets.
  `envcheck.py` built from them prints OK/LOOK, never PASS; a model inside every band is only not unusual.
- No owner verdict on any environment asset has been recorded against these numbers.
- Skeletal (keyframe) loc animations were not measured; all six set-pieces here use classic frame sequences.
- Room / raid composition (placing several pieces, floor-to-wall lighting of a whole room) was not measured here
  beyond single objects; research-rooms and research-arenas cover placement.
- Terrain under the objects (heights, overlays) is the Fortis floor only.

## 6. Tables (generated by `env_study.py table`; units: game units, L = HSL lightness 0-127)

| id | model | size | tris | tris/tile | fill | overhang | contact | base | h/tile | flat | planar | firm | concave | broad planes | amb / con |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 52490 | pillar_civitas01_colosseum01 | 3x3 | 1756 | 195 | 0.82 | 0.00 | 0.00 | -0 | 2.55 | 0.00 | 0.42 | 0.08 | 0.183 | 0.65 | 25 / 25 |
| 52401 | pillar_civitas01_temple01 | 2x2 | 654 | 164 | 0.57 | 0.00 | 0.05 | -0 | 2.98 | 0.23 | 0.50 | 0.10 | 0.153 | 0.78 | 10 / 30 |
| 51404 | ror_temple_pillar01_broken02 | 2x2 | 1692 | 423 | 1.00 | 0.06 | 0.08 | -0 | 1.46 | 0.00 | 0.57 | 0.01 | 0.111 | 0.46 | 10 / 20 |
| 45582 | toa_wardens_pillar01 | 2x2 | 338 | 84 | 0.69 | 0.00 | 0.04 | -0 | 2.21 | 0.00 | 0.59 | 0.25 | 0.060 | 0.68 | -20 / 20 |
| 44296 | necropolis_obelisk | 4x3 | 300 | 25 | 0.46 | 0.00 | 0.02 | -0 | 1.28 | 0.64 | 0.56 | 0.10 | 0.101 | 0.78 | 30 / 20 |
| 44111 | stairs_desert_rock01 | 2x2 | 738 | 184 | 0.98 | 0.03 | 0.06 | -0 | 1.44 | 0.42 | 0.32 | 0.12 | 0.123 | 0.21 | 10 / 20 |
| 56976 | brazier_camtorum01_default01_2x2 | 2x2 | 1212 | 303 | 0.33 | 0.00 | 0.25 | -0 | 0.90 | 0.00 | 0.40 | 0.10 | 0.167 | 0.31 | 50 / 20 |
| 56710 | vmq4_moon_puzzle_brazier_lit | 1x1 | 1059 | 1059 | 0.80 | 0.00 | 0.04 | -0 | 2.57 | 0.00 | 0.38 | 0.11 | 0.112 | 0.40 | 20 / 20 |
| 45866 | akkha_teleport | 2x2 | 759 | 190 | 0.25 | 0.00 | 0.02 | -0 | 1.44 | 0.28 | 0.35 | 0.10 | 0.237 | 0.41 | 40 / 60 |
| 52447 | civitas_fountain01 | 3x3 | 1992 | 221 | 0.92 | 0.00 | 0.00 | -0 | 0.67 | 0.00 | 0.57 | 0.10 | 0.112 | 0.58 | 15 / 10 |
| 51424 | ror_temple_waterfall01 | 2x2 | 639 | 160 | 0.53 | 0.01 | 0.06 | -0 | 1.98 | 0.02 | 0.45 | 0.10 | 0.218 | 0.47 | 25 / 25 |
| 56249 | yama_exit | 3x3 | 808 | 90 | 0.10 | 0.00 | 0.38 | -30 | 0.92 | 0.41 | 0.31 | 0.03 | 0.425 | 0.68 | 50 / 50 |
| 52449 | tree_cypress01_medium01 | 2x2 | 1149 | 287 | 0.20 | 0.00 | 0.09 | -0 | 1.81 | 0.00 | 0.14 | 0.22 | 0.208 | 0.01 | 20 / 15 |
| 36672 | prif_tree_normal_1 | 2x2 | 1518 | 380 | 0.79 | 0.03 | 0.11 | -3 | 1.83 | 0.07 | 0.18 | 0.14 | 0.238 | 0.08 | 15 / 5 |
| 55122 | tree_pine_brackentop01 | 2x2 | 606 | 152 | 0.57 | 0.00 | 0.02 | -0 | 3.05 | 0.00 | 0.28 | 0.08 | 0.005 | 0.23 | 15 / 20 |
| 57221 | root_custodia01_large01 | 3x1 | 340 | 113 | 0.60 | 0.00 | 0.12 | -0 | 0.48 | 0.00 | 0.34 | 0.14 | 0.096 | 0.19 | -10 / 20 |
| 48569 | rock_strangler_big01 | 2x2 | 495 | 124 | 0.48 | 0.00 | 0.16 | -0 | 0.30 | 0.00 | 0.29 | 0.22 | 0.027 | 0.02 | 25 / 15 |
| 44109 | outcrop_desert_rock2x2 | 2x2 | 672 | 168 | 0.67 | 0.00 | 0.09 | -0 | 1.34 | 0.38 | 0.21 | 0.25 | 0.164 | 0.13 | 10 / 20 |
| 36370 | crystal_support_large_0_1 | 3x3 | 973 | 108 | 0.60 | 0.01 | 0.01 | -0 | 1.96 | 0.04 | 0.31 | 0.15 | 0.119 | 0.10 | 10 / 0 |
| 36217 | prif_mine_crystal_outcrop_1 | 1x1 | 304 | 304 | 0.35 | 0.00 | 0.51 | -1 | 1.31 | 1.00 | 0.20 | 0.23 | 0.061 | 0.01 | 10 / 5 |

| id | L p10/50/90 | main family (hue, sat) span / tones | colours | families | flat-area change | r(L,up) | r(L,h) | dark | textured (ids) | translucent (alpha) | priorities |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 52490 | 20.0/37.0/72.0 | h4 grey 17.0 / 4 | 11 | 4 | 0.054 | 0.233 | 0.124 | 0.035 | 0.00 [] | 0.00 [] | [4] |
| 52401 | 26.0/41.0/57.0 | h0 sat 14.0 / 4 | 11 | 4 | 0.061 | -0.215 | -0.353 | 0.051 | 0.00 [] | 0.05 [100, 150, 170, 200, 230] | [3, 4] |
| 51404 | 8.0/16.0/28.0 | h0 grey 20.0 / 7 | 10 | 2 | 0.035 | 0.301 | 0.322 | 0.66 | 0.00 [] | 0.00 [] | [0, 1, 2, 3, 4, 5, 6] |
| 45582 | 6.0/24.0/66.0 | h4 sat 64.0 / 10 | 16 | 3 | 0.086 | -0.392 | -0.187 | 0.271 | 0.00 [] | 0.12 [100, 160, 220] | [0, 1, 2, 3] |
| 44296 | 22.0/26.0/39.0 | h36 grey 13.0 / 4 | 6 | 2 | 0.003 | 0.629 | -0.179 | 0.012 | 0.00 [] | 0.16 [81, 168] | [4, 5] |
| 44111 | 41.0/41.0/45.0 | h4 grey 4.0 / 3 | 4 | 1 | 0.068 | -0.223 | -0.189 | 0.0 | 0.00 [] | 0.04 [50, 100, 150] | [0] |
| 56976 | 33.0/33.0/64.0 | h4 sat 31.0 / 5 | 7 | 1 | 0.0 | 0.353 | 0.484 | 0.0 | 0.00 [] | 0.28 [80, 245] | [0, 4] |
| 56710 | 20.0/35.0/47.0 | h36 grey 27.0 / 5 | 10 | 4 | 0.0 | 0.374 | 0.443 | 0.0 | 0.00 [] | 0.20 [80, 200, 220, 230, 245] | [0, 1, 2, 3] |
| 45866 | 14.0/22.0/47.0 | h0 sat 33.0 / 7 | 7 | 1 | 0.194 | 0.317 | -0.377 | 0.362 | 0.00 [] | 0.26 [40, 80, 120, 160, 200] | [0, 4, 5] |
| 52447 | 35.0/45.0/53.0 | h4 grey 18.0 / 11 | 15 | 3 | 0.076 | 0.2 | -0.24 | 0.0 | 0.00 [] | 0.17 [100, 150] | [0, 1, 2, 7, 8] |
| 51424 | 12.0/28.0/49.0 | h0 grey 16.0 / 8 | 15 | 3 | 0.007 | -0.086 | -0.053 | 0.203 | 0.00 [] | 0.00 [] | [1, 2, 6, 7, 8, 9] |
| 56249 | 88.0/88.0/88.0 | h8 sat 0.0 / 1 | 1 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.00 [] | 0.95 [30, 100, 125, 150, 200] | [0, 1, 10] |
| 52449 | 18.0/18.0/20.0 | h12 sat 2.0 / 3 | 6 | 1 | 0.364 | 0.048 | -0.293 | 0.573 | 0.00 [] | 0.00 [] | [4, 5] |
| 36672 | 10.0/12.0/28.0 | h12 sat 8.0 / 5 | 12 | 3 | 0.055 | 0.154 | -0.551 | 0.739 | 0.00 [] | 0.01 [50] | [4] |
| 55122 | 14.0/18.0/24.0 | h8 sat 2.0 / 2 | 13 | 7 | 0.0 | 0.646 | -0.096 | 0.565 | 0.00 [] | 0.00 [] | [0, 1, 3, 4, 5, 7, 8] |
| 57221 | 22.0/26.0/30.0 | h0 grey 4.0 / 2 | 5 | 2 | 0.087 | -0.034 | -0.454 | 0.0 | 0.00 [] | 0.05 [30] | [0, 1] |
| 48569 | 30.0/33.0/57.0 | h0 grey 27.0 / 4 | 4 | 1 | 0.162 | 0.614 | 0.758 | 0.0 | 0.00 [] | 0.00 [] | [0] |
| 44109 | 41.0/41.0/45.0 | h4 grey 4.0 / 3 | 4 | 1 | 0.058 | 0.051 | -0.082 | 0.0 | 0.00 [] | 0.06 [50, 100, 150] | [0] |
| 36370 | 10.0/35.0/35.0 | h4 grey 0.0 / 3 | 12 | 3 | 0.096 | 0.082 | -0.088 | 0.378 | 0.00 [] | 0.02 [75] | [4] |
| 36217 | 99.0/99.0/99.0 | h32 grey 0.0 / 1 | 1 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.00 [] | 1.00 [75] | [4] |

| id | painted L p10/50/90 | lit L p10/50/90 (client light, def ambient/contrast) | lit span | brightness p10..p90 (/128) | r2 light | r2 paint |
|---|---|---|---|---|---|---|
| 52490 | 20.0/37.0/72.0 | 10.0/31.0/56.0 | 46.0 | 46.2..133.2 | 0.396 | 0.567 |
| 52401 | 26.0/41.0/57.0 | 7.0/24.0/47.0 | 40.0 | 29.2..120.1 | 0.566 | 0.362 |
| 51404 | 8.0/16.0/28.0 | 3.0/7.0/19.0 | 16.0 | 36.2..114.4 | 0.45 | 0.537 |
| 45582 | 6.0/24.0/66.0 | 2.0/10.0/28.0 | 26.0 | 2.0..84.4 | 0.6 | 0.639 |
| 44296 | 22.0/26.0/39.0 | 10.0/22.0/35.0 | 25.0 | 58.4..129.6 | 0.412 | 0.587 |
| 44111 | 41.0/41.0/45.0 | 9.0/24.0/40.0 | 31.0 | 30.3..118.0 | 0.984 | 0.021 |
| 56976 | 33.0/33.0/64.0 | 22.0/36.0/68.0 | 46.0 | 78.1..148.6 | 0.37 | 0.67 |
| 56710 | 20.0/35.0/47.0 | 10.0/22.0/34.0 | 24.0 | 45.8..119.7 | 0.433 | 0.609 |
| 45866 | 14.0/22.0/47.0 | 9.0/18.0/40.0 | 31.0 | 79.2..132.9 | 0.235 | 0.759 |
| 52447 | 35.0/45.0/53.0 | 15.0/31.0/42.0 | 27.0 | 46.5..117.5 | 0.619 | 0.322 |
| 51424 | 12.0/28.0/49.0 | 8.0/22.0/34.0 | 26.0 | 72.9..117.1 | 0.042 | 0.895 |
| 56249 | 88.0/88.0/88.0 | 68.0/82.0/88.0 | 20.0 | 99.3..128.4 | 0.999 | 0.0 |
| 52449 | 18.0/18.0/20.0 | 4.0/12.0/20.0 | 16.0 | 32.6..135.8 | 0.902 | 0.077 |
| 36672 | 10.0/12.0/28.0 | 4.0/7.0/19.0 | 15.0 | 38.9..123.3 | 0.259 | 0.6 |
| 55122 | 14.0/18.0/24.0 | 5.0/13.0/21.0 | 16.0 | 40.1..127.4 | 0.665 | 0.356 |
| 57221 | 22.0/26.0/30.0 | 3.0/10.0/19.0 | 16.0 | 17.8..94.6 | 0.883 | 0.059 |
| 48569 | 30.0/33.0/57.0 | 9.0/28.0/55.0 | 46.0 | 35.1..144.8 | 0.681 | 0.326 |
| 44109 | 41.0/41.0/45.0 | 8.0/25.0/42.0 | 34.0 | 24.9..124.8 | 0.984 | 0.011 |
| 36370 | 10.0/35.0/35.0 | 3.0/10.0/35.0 | 32.0 | 15.0..134.5 | 0.594 | 0.166 |
| 36217 | 99.0/99.0/99.0 | 17.0/57.0/97.0 | 80.0 | 22.9..125.6 | 1.0 | 0.0 |

| id | anim | kind | frames / cycles | randomstart | labels moving / static | faces moving | transforms (1 move, 2 rot, 3 scale, 5 alpha) | max move |
|---|---|---|---|---|---|---|---|---|
| 56976 | 6853 | classic | 20 / 100 | True | 35 / 2 | 0.33 | {'1': 124, '2': 409, '3': 291, '5': 11} | 125.7 |
| 56710 | 6646 | classic | 26 / 130 | False | 35 / 2 | 0.37 | {'1': 162, '2': 528, '3': 376, '5': 17} | 111.0 |
| 45866 | 9501 | classic | 8 / 64 | True | 6 / 2 | 0.41 | {'1': 40, '2': 13, '3': 8, '5': 7} | 42.0 |
| 52447 | 6023 | classic | 32 / 64 | True | 59 / 1 | 0.36 | {'1': 1513, '2': 1184, '3': 285, '5': 183} | 216.4 |
| 51424 | 5605 | classic | 8 / 32 | True | 7 / 10 | 0.11 | {'1': 54, '3': 21, '5': 116} | 25.6 |
| 56249 | 12092 | classic | 13 / 60 | True | 8 / 1 | 0.78 | {'1': 47, '2': 27, '3': 36, '5': 82} | 269.2 |

Bands per category (min / p25 / median / p75 / max):

| measure | A  Monumental architecture | B  Animated set-pieces / translucent | C  Organic scenery |
|---|---|---|---|
| footprint fill | 0.46 / 0.604 / 0.755 / 0.937 / 1 | 0.099 / 0.27 / 0.425 / 0.729 / 0.915 | 0.2 / 0.448 / 0.583 / 0.622 / 0.789 |
| overhang | 0 / 0 / 0 / 0.0225 / 0.063 | 0 / 0 / 0 / 0 / 0.006 | 0 / 0 / 0 / 0.004 / 0.029 |
| ground contact | 0.004 / 0.0275 / 0.0465 / 0.0587 / 0.081 | 0.004 / 0.024 / 0.0505 / 0.205 / 0.38 | 0.013 / 0.0715 / 0.098 / 0.126 / 0.511 |
| height / tile | 1.28 / 1.44 / 1.83 / 2.46 / 2.98 | 0.669 / 0.903 / 1.18 / 1.85 / 2.57 | 0.297 / 1.1 / 1.58 / 1.86 / 3.05 |
| tris / tile | 25 / 104 / 174 / 192 / 423 | 89.8 / 167 / 206 / 283 / 1.06e+03 | 108 / 121 / 160 / 291 / 380 |
| flat share | 0 / 0.001 / 0.118 / 0.377 / 0.643 | 0 / 0 / 0.011 / 0.217 / 0.411 | 0 / 0 / 0.0175 / 0.143 / 1 |
| concave folds | 0.06 / 0.104 / 0.117 / 0.145 / 0.183 | 0.112 / 0.126 / 0.193 / 0.232 / 0.425 | 0.005 / 0.0525 / 0.107 / 0.175 / 0.238 |
| firm folds | 0.01 / 0.0815 / 0.099 / 0.119 / 0.254 | 0.03 / 0.0973 / 0.102 / 0.104 / 0.109 | 0.084 / 0.142 / 0.184 / 0.222 / 0.249 |
| planar edges | 0.318 / 0.443 / 0.529 / 0.57 / 0.595 | 0.312 / 0.359 / 0.389 / 0.438 / 0.567 | 0.145 / 0.193 / 0.242 / 0.296 / 0.337 |
| broad planes | 0.21 / 0.504 / 0.664 / 0.755 / 0.781 | 0.308 / 0.404 / 0.439 / 0.55 / 0.678 | 0.005 / 0.0178 / 0.089 / 0.144 / 0.235 |
| main ramp span | 4 / 13.2 / 15.5 / 19.2 / 64 | 0 / 16.5 / 22.5 / 30 / 33 | 0 / 1.5 / 3 / 5 / 27 |
| main tones | 3 / 4 / 4 / 6.25 / 10 | 1 / 5 / 6 / 7.75 / 11 | 1 / 2 / 3 / 3.25 / 5 |
| flat-area paint change | 0.003 / 0.0398 / 0.0575 / 0.0663 / 0.086 | 0 / 0 / 0.0035 / 0.0587 / 0.194 | 0 / 0.0413 / 0.0725 / 0.113 / 0.364 |
| textured share | 0 / 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| translucent share | 0 / 0.0095 / 0.0445 / 0.101 / 0.164 | 0 / 0.18 / 0.231 / 0.278 / 0.947 | 0 / 0 / 0.016 / 0.0498 / 1 |
| ambient (stored) | -20 / 10 / 10 / 21.2 / 30 | 15 / 21.2 / 32.5 / 47.5 / 50 | -10 / 10 / 12.5 / 16.2 / 25 |
| contrast (stored) | 20 / 20 / 20 / 23.8 / 30 | 10 / 20 / 22.5 / 43.8 / 60 | 0 / 5 / 15 / 20 / 20 |
| L p50 | 16 / 24.5 / 31.5 / 40 / 41 | 22 / 29.2 / 34 / 42.5 / 88 | 12 / 18 / 29.5 / 36.5 / 99 |
| dark share | 0 / 0.0178 / 0.043 / 0.216 / 0.66 | 0 / 0 / 0 / 0.152 / 0.362 | 0 / 0 / 0.189 / 0.567 / 0.739 |
| r(L, up) | -0.392 / -0.221 / 0.009 / 0.284 / 0.629 | -0.086 / 0.05 / 0.259 / 0.344 / 0.374 | -0.034 / 0.036 / 0.0665 / 0.269 / 0.646 |
| r(L, height) | -0.353 / -0.189 / -0.183 / 0.0483 / 0.322 | -0.377 / -0.193 / -0.0265 / 0.332 / 0.484 | -0.551 / -0.333 / -0.092 / -0.0615 / 0.758 |
| lit L p50 | 7 / 13 / 23 / 24 / 31 | 18 / 22 / 26.5 / 34.8 / 82 | 7 / 10 / 12.5 / 25.8 / 57 |
| lit L span p10..p90 | 16 / 25.2 / 28.5 / 37.8 / 46 | 20 / 24.5 / 26.5 / 30 / 46 | 15 / 16 / 24 / 37 / 80 |
| lit variance from light | 0.396 / 0.421 / 0.508 / 0.591 / 0.984 | 0.042 / 0.269 / 0.401 / 0.573 / 0.999 | 0.259 / 0.647 / 0.782 / 0.922 / 1 |
| lit variance from paint | 0.021 / 0.406 / 0.552 / 0.582 / 0.639 | 0 / 0.394 / 0.639 / 0.737 / 0.895 | 0 / 0.047 / 0.121 / 0.334 / 0.6 |
