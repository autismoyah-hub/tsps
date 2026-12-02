# TSPS budget: measured limits for Raids IV v2

Written 2026-12-01 by the Companion Teacher from the Step 0 spike. Every number here was measured on this machine, on TSPS `main` at `1e2fdbff` with cache `osrs-242_2026-11-03`, in the worktree `{TSPS_CHECKOUT}-spike-raids-iv-tsps-budget` (local branch `spike/raids-iv-tsps-budget`, never pushed). The method and the evidence files are in `builds/raid-senntisten-v2/spike/SPIKE-REPORT.md`.

"Measured" means I ran it. "Source" means I read it in the TSPS code and did not exercise the limit. Nothing here is an owner verdict on any asset.

Check a model before you report it:

```
python {ROOT}/tools/tsps_budget.py <model.bin>
python {ROOT}/tools/tsps_budget.py boss.bin --sampled idle.json melee.json
python {ROOT}/tools/tsps_budget.py --room chunk_*.bin
```

## 1. Verdicts

| Decision | Verdict | Why |
| --- | --- | --- |
| Weighted HD boss as one TSPS model | **GO** | `sanguinor_a22.bin` passed the cache editor's own import check, decoded with its bone weights and drew in the browser client |
| Boss triangle budget | **ADJUST to <= 10,100 per boss** | One model is one packet. 10,169 tris is the 60,000 B safe line, 11,162 the 65,535 B refusal |
| Multi-part bosses | **NO GO** | A two-part NPC draws but does not animate: zero motion over 51 captured frames. The client applies a sampled animation only when the NPC has exactly one model |
| Route 1, sampled animation | **GO for the pilot boss only, with one server setting changed** | It plays correctly. It costs 3.26 MB per boss per login, and a default server refuses logins above 4 MiB |
| Route 2, skeletal channel | **GO: start building it now; it is what the full raid needs** | TSPS's own skeletal evaluator already reproduces our A22 files to within 0.86 units. Our five Sanguinor sequences are 0.59 MB as A22 files against 3.26 MB sampled |
| 8x8 merged room chunks | **GO** | The whole Caldera v2 drew from 32 chunk models on a free map square, with working tile collision |
| War-Scythe v5-HD as a `custom-items.json` row | **GO** | Icon, ground drop, worn stance and attack all worked end to end |

## 2. Replacements for every `†` in `STANDARD-v2.md`

| Line in the standard | Provisional | Measured replacement |
| --- | --- | --- |
| 2.1 Triangles | 9,000-10,500 per model part | **<= 10,100 triangles per boss** (safe line). Never above 11,100: refused |
| 2.1 Parts | 1 preferred; 2-3 if the spike allows | **Exactly 1 part for anything animated.** Multi-part does not animate under Route 1 |
| 2.4 TSPS chunking | <= 8x8 tiles, <= 60,000 B, <= 40 models per room, <= 250 per raid | **Confirmed.** Add: **<= 9,500 triangles per chunk** and **<= 750,000 packet bytes per room** |

## 3. One model

| Limit | Value | Grade |
| --- | --- | --- |
| Packet formula | `deflate(JSON({gamemodeId:"server",datasets:[{key:"customModels",rows:[{id,data:base64}]}]})) + 8` | Source, `Assets.CacheEditor.cjs:217-218` |
| Refused above | 65,535 bytes | Measured: `vespera_v3hd.bin` (73,893 B) refused with "Model exceeds the client transport budget" |
| Safe line | 60,000 bytes | Our rule: 8% headroom for an id or repaint change |
| Triangles at the refusal line | **11,162** (65,533 B, 5,533 verts) | Measured by cutting `vespera_v3hd.bin` |
| Triangles at the safe line | **10,169** (59,991 B, 5,032 verts) | Measured, same way |
| Cost per triangle | about 5.9 packet bytes | Measured on three kinds: weighted boss 5.95, unweighted boss 5.81, baked room chunk 5.96 |
| Bone weights | cost nothing extra worth planning for | Measured: weighted Sanguinor 10,193 tris = 60,603 B |
| File size cap | 1,048,576 bytes | Source; not reached |
| Model ids | 1,000,000 and up | Measured: 1003000-1003231 and 1004000-1004214 accepted |
| Drawing | depth-buffered (`depthCompare: "less-equal"`) | Source, `WebGPUActors.ts:362`. No sort artifacts seen on the 10,193-tri boss in my captures |

Measured packets of our files:

| File | Triangles | Raw | Packet | Result |
| --- | ---: | ---: | ---: | --- |
| `sanguinor_a22.bin` | 10,193 | 107,696 | **60,603** | accepted, 92.5% of cap, over the safe line |
| Sanguinor body part (split for the test) | 9,097 | 97,114 | 54,887 | accepted |
| Sanguinor halberd part | 1,096 | 10,608 | 6,255 | accepted |
| `vespera_v3hd.bin` | 12,728 | 127,050 | 73,893 | **refused** |
| `male-warscythe.bin` | 3,012 | 33,471 | 4,499 | accepted |
| `female-warscythe.bin` | 3,012 | 33,468 | 4,491 | accepted |
| `ground-warscythe.bin` | 3,012 | 29,043 | 4,421 | accepted |

The audit's 60,864 B for Sanguinor came from Python's zlib. TSPS deflates with Node's, which gives 60,603. `tsps_budget.py` uses Node when it is installed.

## 4. Sampled animation (Route 1)

| Limit | Value | Grade |
| --- | --- | --- |
| Format | i16 x, y, z per vertex per frame, little endian, model vertex order; zlib; base64; rows of <= 32,000 characters | Source and measured |
| Rows per animation | <= 48 (about 1,152,000 deflated bytes) | Source |
| Vertices | <= 24,000, and equal to the model's vertex count | Source |
| Frames | <= 240; frame lengths sum <= 400 client ticks (8 s) | Source |
| Rows per registration call | <= 288 | Source. Measured: 1,095 rows load when split across 30 sources |
| NPC parts | exactly 1 | Measured |
| Compression | deflated is 60-71% of raw | Measured |
| Longest clip at 5,496 vertices | about 49 frames (1.96 s at 25 fps) | Computed from the row cap and the 0.71 ratio |
| Frame stepping | each sampled frame is held for its length; no blending by default | Source: blending needs the client's Animation Smoothing plugin, which is off by default, and the NPC within 16 tiles |
| Data-only route | **does not work** | Measured: an NPC row in `custom-definitions.json` naming a sampled id is skipped at startup: "idleSeqId points at missing seq 50200". Register the rows from a plugin instead |

Sanguinor (5,496 vertices), baked with `a22lib`'s evaluator:

| Sequence | A22 ticks | 25 fps: frames / deflated / rows | 12.5 fps: frames / deflated / rows | A22 file |
| --- | ---: | --- | --- | ---: |
| idle | 76 | 38 / 885,925 / 37 | 19 / 443,014 / 19 | 149,874 |
| melee | 44 | 22 / 512,630 / 22 | 11 / 256,291 / 11 | 90,871 |
| walk | 40 | 20 / 465,855 / 20 | 10 / 232,977 / 10 | 84,733 |
| special | 58 | 29 / 676,342 / 29 | 15 / 349,810 / 15 | 115,660 |
| death | 62 | 31 / 722,789 / 31 | 16 / 373,010 / 16 | 152,413 |
| **all five** | 280 | **3,263,541 B, 139 rows** | 1,655,102 B, 71 rows | **593,551** |

Only idle and melee at 25 fps were played in the client. The other rows are bake sizes.

## 5. Login: the ceiling that decides the raid

All custom models and all sampled rows of the whole server are sent to every player at every login, in one burst.

| Fact | Value | Grade |
| --- | --- | --- |
| Default server disconnects a login when the queued bytes reach | **4,194,304** (`OUTBOUND_WS_BUFFER_CRITICAL_BYTES`) | Measured: 12 consecutive logins closed at `bufferedAmount` 4,212,861 |
| Raising it | environment variable on the server; no code change | Measured at 268,435,456 |
| Bytes on the wire | about equal to the sum of model packets plus sampled deflated bytes | Measured |

Fresh headless Edge profile, local machine, two runs each:

| Server content | Socket bytes at login | Time to in-game | Default server |
| --- | ---: | ---: | --- |
| None (baseline) | 39,953 / 40,376 | 11.8 s / 11.3 s | logs in |
| 38 models + 4 sampled sequences (93 rows) | 3,126,194 / 3,126,212 | 11.9 s / 11.7 s | logs in |
| 46 models (40 chunks) + 6 sampled sequences (207 rows) | 6,053,342 / 6,053,867 | 11.9 s / 12.4 s | **cannot log in** |
| 253 models (247 chunks) + 30 sampled sequences (1,095 rows) | 32,171,204 / 32,171,894 | 19.2 s / 16.5 s | **cannot log in** |

The 11 to 12 seconds is the client itself starting from an empty browser profile, which also downloads 143 MB over HTTP from the dev server. Custom content added about 0.5 s at 6 MB and 5 to 8 s at 32 MB. This is loopback: a real connection adds the transfer time on top (32 MB at 20 Mbit/s is about 13 s). Not measured: a remote connection, a production client build, or many players logging in at once.

### What that means for the raid

| Item | Login bytes |
| --- | ---: |
| One room the size of the Caldera (144,152 tris, 32 chunks) | 708,405 |
| Five rooms | about 3.5 MB |
| One boss model | about 60,000 |
| One boss, five sequences, sampled 25 fps | 3,263,541 |
| One boss, five sequences, as A22 files (Route 2, not available yet) | 593,551 |
| Five bosses, six sequences each, sampled 25 fps | about 19.6 MB |

Five rooms alone nearly fill a default server's 4 MiB. So:

1. **The owner's server needs `OUTBOUND_WS_BUFFER_CRITICAL_BYTES` raised before even the pilot.** I suggest 67,108,864 (64 MiB). This is the owner's decision; it is a server setting, not an asset change.
2. **Raid-wide budget I recommend: <= 12 MB at login.** Rooms 3.5 MB, bosses 0.3 MB, animation 8 MB.
3. **Sampled animation does not fit that for five bosses** (19.6 MB at 25 fps, 9.8 MB at 12.5 fps). Route 2 does (about 3.5 MB for 30 sequences). The pilot boss can ship sampled; the raid should not.

## 6. Rooms and the map

| Fact | Value | Grade |
| --- | --- | --- |
| Free map squares | **x 22-24, y 24-25 are free**: regions 5656, 5657, 5912, 5913, 6168, 6169 are absent from the 242 map index | Measured |
| Free margin | the whole block x 14-34, y 21-31 is empty, so no neighbour bleeds in | Measured |
| TSPS plugins using those regions | none | Measured: 13 matches for those numbers in `server/plugins`, all coordinates, varbits or sound ids |
| Map index in rev 242 | groups are unnamed; group id is `x << 8 | y`, file 0 terrain, file 1 locs | Measured. Our rev-239 name-hash lookup finds nothing in 242 |
| Chunk test | Caldera v2, 117 placements, merged by triangle centroid into 8x8-tile cells: **32 chunks**, 144,152 tris | Measured |
| Largest chunk | 7,598 tris, 75,190 B raw, **45,257 B packet** | Measured |
| Chunk loc | `kind: "loc"`, `baseId: null`, `models: [[id]]`, `types: [10]`, `sizeX: 8`, `sizeY: 8`, `clipType: 0` | Measured: draws in place |
| Loc ids | 63,500-63,531 accepted. The cache has 63,320 locs, so 2,214 ids remain for everything | Measured |
| Region packet | terrain 42,310 B + locs 164 B, far under the 65,533 B cap | Measured |
| Depth and seams | no chunk seam visible in my captures; the far north wall fades into the client's distance fog from the south end | Seen. Not compared pixel for pixel with `arena_view` |
| Collision | terrain blocked flags work: a walk to a blocked tile stops at the edge ("stuck" at 1523,1561) | Measured |
| Collision trap | on a square the cache does not have, `api.replaceMapRegionData` alone gives **no collision**. Also call `RegionManager.registerReplacementRegion(id)` and `reloadRegion(id)` | Measured: before the fix a player walked through blocked tiles |
| Ground | tiles with no underlay draw nothing; the chunk floor is the ground. Minimap is black | Seen |

Not carried into the chunk test: the brazier flame animation (the merged chunks are static) and per-prop collision. Chunk bounds overhang their cell by up to 11 tiles, because whole triangles go to the cell holding their centroid and the gallery pieces have long triangles.

## 7. Weapon

`Senntisten War-Scythe`, item 50200, base item 22325 (Scythe of Vitur), models 1003100-1003102, icon fields copied from `war-scythe.def` (zoom 1740, angles 150 / 122 / 1956, offset 8, -12).

| Check | Result |
| --- | --- |
| Row accepted at startup | yes |
| Inventory icon | draws; reads as a scythe at 1x |
| Ground drop | draws; small at default zoom |
| Worn, four yaws | draws in the right hand, no missing faces |
| Attack | Scythe of Vitur swing plays; the model follows the hand |
| Not checked | female body, run and walk, special attack, icon against the 82% span rule |

Seen and worth a look by the author: from the side the lower blade tip sits at or just below the floor line in the stance.

## 8. Skeletal comparison (Route 2 risk)

TSPS's `Model.animateSkeletal` run under Node on loose files, against `a22lib` (which mirrors the Rust client):

| Model and sequence | Bones | Largest vertex difference | Largest movement in the clip |
| --- | ---: | ---: | ---: |
| `sanguinor_a22.bin`, our melee | 33 | 0.851 u | 725 u |
| Stock Sol Heredit 52580, attack 10884 | 108 | 0.857 u | 208 u |
| Stock Sol Heredit 52580, idle 10874 | 108 | 0.840 u | 82 u |

Zero vertices differ by more than 1 unit at any of the six ticks tested per clip. The mean difference is 0.48 u, which is TSPS writing whole-number vertices. The Euler-order finding holds in the TypeScript client, and TSPS's own decoders read our `base_4090.dat` and A22 files unchanged. What Route 2 still lacks is delivery: the custom keyframe registry and the server check (`CustomAnimationFiles.cjs:40` still refuses them).

Camera and brightness: TSPS's default brightness is gamma 0.75 against our tools' 0.8 (measured in the November demo as about +2 L*), and the game camera looks down from pitch 128-383 where our boards are near level. In the Sol capture the pose matches the `arena_view` frame and the TSPS picture is lighter. I did not re-measure the gamma delta today.

## 9. Still unknown

- Whether two single-part NPCs on one tile stay in step. They both animated; I did not spawn them on the same tick or look at the join from behind.
- Login cost over a real network, on a production build, and with many players.
- Server start time and memory with 250 models and 30 sequences.
- How the reward and HUD interfaces take custom item ids.
- Chunk rendering compared pixel for pixel with `arena_view`.
