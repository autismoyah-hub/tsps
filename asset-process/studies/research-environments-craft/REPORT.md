# REPORT: research track #3, modern scenery architecture, set-pieces and organic craft + Blender environment tooling

Folder `{ROOT}/studies/research-environments-craft/`; boards `{ROOT}/render/research-environments-craft-proof/`.
Blender 5.2.2 LTS (headless, `--factory-startup`); venv Python 3.13.17, NumPy 2.5.5, Pillow 13.0.0.
`P` = `{PYTHON} -I -B`; `BL` = `"{BLENDER}" -b --factory-startup --python-exit-code 1 --python`.

**Every authoring rule, default and band here is UNTESTED. Nothing here is accepted: both proof pieces are for the
owner to judge.** Nothing was sent off this machine; no image was generated; no paid API or rented GPU was used.
Nothing in `tools/` or any other `builds/*` folder was written (checked by modification time after the run; the
other recently changed folders, e.g. boss-eclipse-archon-v3, are other agents' parallel work).

## Deliverables

| # | file | what |
|---|---|---|
| 1 | `env_study.py`, `ENV-CRAFT.md`, `data/study.json`, `data/tables.md`, `data/bands.json`, `scout.py` | 20 real 2019-2025 scenery models measured in four categories |
| 1 | `board_study.py` -> `board-01-arch-and-organic-study.png` | the 20 drawn by the client on the Fortis floor with their numbers |
| 2 | `osrs_arch.py`, `osrs_organic.py`, `envprims.py`, `test_prims.py` | composable builders (game units, closed, welded, outward, part tags) |
| 2 | `proof_env.py` (Blender), `proof_board.py` (venv) -> `env-primitives-proof.png`, `out/` | the two 2x2 proof pieces |
| 3 | `envcheck.py`, `data/envcheck-calibration.txt` | scenery preflight CLI calibrated on the 20 models |
| 3 | `env_recipes.py`, `data/env_recipes_test.*` | 9 osrs_paint recipes + per-kind loc light bytes, self-tested |
| 4 | `ENV-CRAFT-GUIDE.md`, this report | Stage 1-4 handbook; report |

```bash
P env_study.py measure ; P env_study.py table ; P board_study.py         # study (~5 s) and board 01 (~85 s)
P test_prims.py ; P env_recipes.py ; P envcheck.py --calibrate             # builders, recipes, checker
BL proof_env.py ; BL proof_env.py -- reopen                                # build (~5 s) and fresh-process re-export
P ../../tools/gate.py original-object out/monolith.bin --faces 300,1800 --size 201,256,368,762,201,256
P ../../tools/gate.py original-object out/tree.bin --faces 450,1600 --size 118,259,463,781,129,287
P envcheck.py out/monolith.bin --kind arch --tiles 2 --loc out/monolith.loc
P envcheck.py out/tree.bin --kind organic --tiles 2 --loc out/tree.loc
P proof_board.py                                                           # ~65 s
```

## 1. Study (detail and tables in ENV-CRAFT.md)

Twenty objects: 6 architecture (Fortis Colosseum and Civitas pillars, Ralos broken pillar, ToA Wardens pillar,
Necropolis obelisk, desert steps), 6 animated set-pieces (Cam Torum brazier 56976, moon brazier 56710, Akkha
teleport crystal, Civitas fountain, Ralos fountainhead, Yama's portal), 8 organic (Varlamore cypress, Prifddinas tree,
Auburnvale pine, Custodia roots, Stranglewood rock, desert outcrop, two Prifddinas crystals). The main results:

1. 0 of 20 use a texture; 0 duplicate vertex positions in 13 of 13 checked: scenery is welded Gouraud bare HSL.
   Flat shading only on crystals, obelisk/steps and portal shards.
2. The client's loc light does most of the shading (light explains a median 0.51 of lit-value variance on
   architecture, 0.78 on organic); painted ramps are narrow (architecture 15.5 L in 4 tones; organic 3 L) and paint
   changes inside flat areas on only 0.003-0.086 of edge length (gear: 0.10-0.25).
3. Architecture = coplanar planes + carving (broad planes median 0.66, concave 0.12); organic = big triangles at firm
   folds (firm 0.18, broad planes 0.09).
4. Clean ground cut: no skirts on any model; 17/20 at y = 0 (Prif tree -3, crystal -1, Yama portal -30).
5. Set-pieces: static base on 1-2 labels, 0.33-0.41 of faces move, rotate + scale + alpha, alpha bytes 40-245,
   random start on 5 of 6; brighter definitions (ambient median 32.5 vs 10 architecture, 12.5 organic).

Board 01 was looked at in full. First render had Yama's portal invisible (cycle 4 is inside its fade-in): animated
cells now render mid-loop and the portal's glow and shards show. Caveat seen on the board: 36370 is a wall-attached
crystal support and 44111/44109 are terrain-edge pieces, so they look odd standing alone; their numbers are kept.

## 2. Tooling

`test_prims.py` (export faults measured after whole-unit rounding: collapsed / open / non-manifold / winding flips /
inside-out / unwelded duplicates / base), final run, all clean:

```
ok    arch.stepped_masonry_plinth            tris   704 shells  1  base 0 ext [227, 66, 228]
ok    arch.stepped_masonry_plinth(cap)       tris  1320 shells  1  base 0
ok    arch._panel_box                        tris   152 shells  1
ok    arch.pillar_shaft                      tris   448 shells  1
ok    arch.pointed_arch_pillar               tris   600 shells  2  ext [96, 300, 96]
ok    arch.pointed_arch_pillar(arch)         tris  1332 shells  5  ext [352, 510, 96]
ok    arch.pointed_arch                      tris   132 shells  1
ok    arch.animated_fire_core                tris   152 shells  7   (floating embers by design)
ok    arch.floating_crystal_cluster          tris   288 shells  8   (hovering by design)
ok    organic.faceted_rock_cluster           tris   424 shells  4  base 0
ok    organic.faceted_rock_cluster(shard)    tris   280 shells  4  base 0
ok    organic.crystal_outcrop                tris   216 shells  6   (roots sink below its base by design)
ok    organic.gnarled_trunk                  tris   464 shells  8  base 0
ok    organic.faceted_canopy_cluster         tris   928 shells 11
```
(each line: collapsed 0, open 0, non-manifold 0, flips 0, inside-out 0, duplicates 0; full lines in `data/test_prims.txt`).

Problems found and fixed while building them: a hand-emitted panel die had T-junctions at its top/bottom edges
(rebuilt with shared edge points + a BFS winding pass, `envprims.make_consistent`); the running-bond courses first
had different vertex counts per course (now every course has blocks-1 joints, shifted half a stone); convex-hull
boulders produced slivers that collapse at whole units (each boulder is now redrawn deterministically until it
validates; small boulders are not subdivided and have a 14-unit minimum radius).

`env_recipes.py` self-test (pure-array osrs_paint on each primitive, resolved per polygon as Blender does, lit with the
kind's definition light) after tuning, all inside the real bands of their kind:

```
masonry plinth   arch     faces  704 ramp  17.0/5 flat-change 0.034 lit p50 20.0 span 21.0 light r2 0.80
basalt rocks     organic  faces  138 ramp  14.0/4 flat-change 0.099 lit p50 11.0 span 15.0 light r2 0.75
crystal outcrop  organic  faces  216 ramp  23.0/4 flat-change 0.027 lit p50 45.0 span 49.0 light r2 0.95
gnarled trunk    organic  faces  464 ramp   0.0/3 flat-change 0.004 lit p50 16.0 span 23.0 light r2 0.97
canopy           organic  faces  928 ramp  14.0/4 flat-change 0.057 lit p50 11.0 span 16.0 light r2 0.72
```
Tuning record: the stone recipe first gave 0.18 flat-area paint change (gear-like). One weight pass brought it to
0.13; a second (toning by course height) made it worse and was reverted. The rest was the builder (each stone was two
non-coplanar halves; now one planar quad) and an osrs_paint quirk: `paint_faces` darkens single triangles at part
seams, so one quad's two triangles can disagree; `paint_objects` in Blender takes the first triangle per polygon, and
the self-test now does the same. Crystal spread 24 -> 20; foliage base L 22 -> 26.

`envcheck.py --calibrate` (each study model against its own kind): 18 of 20 clean; 51424 LOOK (no translucent faces,
all other set-pieces have some) and 56249 LOOK (base -30). An earlier rule failed every model below y = 0; three real
models sink (Prif tree -3, crystal -1, portal -30), so the rule now FAILs only a base ABOVE the floor and LOOKs below -4.
Because the bands are made from these 20 models, this calibration proves the code path, not the bands' worth.

## 3. Proof pieces (built ONLY from osrs_arch / osrs_organic + osrs_paint)

| | Obsidian Crystal Monolith 2x2 | Varlamore Gnarled Basalt Tree 2x2 |
|---|---|---|
| parts | stepped_masonry_plinth (3 courses) + faceted_rock_cluster (shard, obsidian) + crystal_outcrop (6 shards, 2 shells alpha 150) | gnarled_trunk (4 roots, 3 branches) + faceted_canopy_cluster (3 tiers) + faceted_rock_cluster (boulders) |
| export | 592 vertices, 1132 triangles, 276 flat (crystals), priority 4 | 633 vertices, 1186 triangles, all smooth, priority 4 |
| extent x / y / z | 236 / 375 / 236 | 238 / 467 / 191 |
| loc | shape 10, size 2,2, ambient 10, contrast 20 | shape 10, size 2,2, ambient 15, contrast 15 |
| gate.py original-object | **VERDICT PASS** (faces 300-1800, size from real 2x2 architecture) | **VERDICT PASS** (faces 450-1600, size from real 2x2 trees) |
| blender_preflight (Blender and .bin, mode scenery) | **0 FAIL**, 3 LOOK: largest shell 0.62, 11 sunk small shells, in-colour firm folds 0.035-0.041 | **0 FAIL**, 3 LOOK: largest shell 0.11, 15 sunk small shells, flat-area paint change 0.04 (gear band) |
| envcheck | 0 FAIL, **3 LOOK**: concave 0.049 (real arch 0.06-0.18), flat-area paint change 0.095 (real <= 0.086), light r2 0.383 (real >= 0.396). ADVICE ambient 20 / contrast 20 | 0 FAIL, **0 LOOK**. ADVICE ambient 25 / contrast 0 (current lit p50 12, span 19; kind median 12.5 / 24) |
| fresh-process reopen | byte-identical (`473e632e...0c66250`) | byte-identical (`ed24e12c...fc324922`) |

The monolith also reproduced byte for byte across two full rebuilds from the script (its hash is unchanged between
the second and third build runs, which differed only in the tree). The preflight LOOKs on shells are expected for
multi-shell scenery (that band is cleancheck's one-skin rule for creatures and gear); the envcheck LOOKs are real.

**Gate band history (said plainly).** I first ran the gate with size bands I had picked by hand (y 300-420): the
monolith passed and the tree failed on z. Instead of moving the band I took the bands from the real 2x2 models'
extents, which showed both pieces were too SHORT (monolith 337 < 368, tree 303 < 463). I made them taller (crystals
170 -> 200, rock 150 -> 165, trunk 232 -> 364, canopy 126 -> 180), and both now PASS the real-derived bands.

## 4. Visual critique (I looked at `env-primitives-proof.png` in full and at its 2x strip)

What reads:
- The monolith's plinth reads as three stepped stone courses with visible joints and chamfered edges at close range,
  in a warm grey close to the Colosseum's stone. The purple crystal cluster is the strongest read at 1x.
- The tree reads as a tree at 1x and sits at the right scale beside the Prifddinas tree and the player.
- Both stand cleanly on the floor (no skirt, no float) like the real pieces.

What is worse than the real pieces:
- **Monolith rock**: the obsidian rock is nearly black (painted L 7-21) and merges into one dark lump between plinth
  and crystals at 1x; its facets do not show. It needs a lighter value or a cooler highlight family.
- **Monolith carving**: less concave carving than any real architecture (envcheck LOOK), no emblem or relief on the
  plinth; next to the Wardens pillar's gold band it has no second material on the architecture.
- **Monolith design**: a crystal on a rock on a plinth is a generic idea; it reads small and squat beside the 565-tall
  Wardens pillar.
- **Tree canopy**: the three tiers merge into one lumpy, brighter and more saturated green mass. The Prifddinas tree
  shows separated drooping umbrellas with dark undersides and gaps between tiers, olive rather than bright green.
  The canopy needs more vertical gap between tiers, darker undersides that show from the game camera, and a duller hue.
- **Tree trunk**: the twist and lobes do not read at 1x; the trunk looks like a plain thin pole. The roots barely show.
- **Tree rocks**: the basalt boulders at the foot read as one small blue-black blob, far darker than the pale
  Stranglewood rocks beside them.
- I would show the tree before the monolith; neither is close to the real pieces' design quality.

## 5. Limits and what I did not check

- No owner verdict on anything here. Bands come from 20 hand-picked models (6-8 per kind).
- **The animated builders were not rigged, compiled or rendered.** `animated_fire_core` and
  `floating_crystal_cluster` pass the topology test and emit skeleton.json-style joints and alpha bytes, but I did not
  run them through `fxkit.finish`, so there is no evidence they animate correctly. `set_tag_alpha` ran only on the
  monolith's static shell faces.
- `pointed_arch_pillar` (column and arch bay) was only topology-tested; it was not rendered or gated.
- cleancheck / gapcheck were not run (they are calibrated on creatures and write into other research folders).
- envcheck's ambient/contrast advice was reported, not applied: both `.loc` files keep the kind medians.
- The study measured single objects, not room or raid composition, and only on the Fortis floor.
- Skeletal (keyframe) loc animations were not measured.

## Appendix: SHA-256 (out/sha256.txt)

```
473e632ea8ce194008ffbfed8f7d5313838455854a61b94c2b1207e470c66250  out/monolith.bin  (= out/reopen/monolith.bin)
ed24e12ce61f33fe777336d9676018e1f5fccad32d3f07f84f2b3499fc324922  out/tree.bin      (= out/reopen/tree.bin)
```
