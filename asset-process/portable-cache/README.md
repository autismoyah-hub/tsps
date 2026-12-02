# portable-cache: Custom OSRS Cache Asset Pack v3

This folder is the portable form of the assets the asset process has made so far: one zip of raw revision-239 cache payloads
(our own entries only) plus the standalone packer that adds them to a cache you supply.

| File | What it is |
|---|---|
| `custom-osrs-pack.zip` | the pack: 10,201 files, 8,351,819 bytes (7.96 MB). SHA-256 `7a5c36a0a6c1a0907791697c8e35ea329bb3ebadaa339e90e7a92f45d9d185f2` |
| `manifest.json` | the same `manifest.json` that is inside the zip: every module, asset and id, every renumbering, map squares, teleports |
| `pack_into_cache.py`, `_rs2cache.py` | the same standalone packer and cache library that are inside the zip (Python 3.8+, standard library only) |
| `README.md` | this page; everything below the next rule is the pack's own README, unchanged |

Quick start:

```sh
unzip custom-osrs-pack.zip                      # makes custom-osrs-pack/
python custom-osrs-pack/pack_into_cache.py --cache /path/to/rev239/cache --out /path/to/new-cache
python custom-osrs-pack/pack_into_cache.py --cache /path/to/rev239/cache --out /path/to/new-cache --modules 06
python custom-osrs-pack/pack_into_cache.py --cache /path/to/rev239/cache --dry-run
python custom-osrs-pack/pack_into_cache.py --list
```

The packer must run from the unzipped folder (it reads the `index_*` folders beside it). You supply the revision-239 cache;
none is included, and the source cache is never modified.

**What the pack holds (v3):** 2,585 models, 22 archive-22 skeletal animations, 115 classic frame groups, 61 frame bases,
21 NPCs, 12 items, 2,529 objects, 137 sequences, 15 spotanims, 14 map squares, 6 underlays.

**What was checked on 2026-12-01** (`verify_pack.py`, against a stock revision-239 cache, all six checks passed):

- **0 stock Jagex entries**: 7,457 files checked by id and by content; 0 stock ids, 0 files byte-identical to a stock entry.
- **0 id collisions** across the six modules and 0 map-square collisions; every reference resolves to the pack or to a stock id.
- **Every NPC id is 16383 or lower** (16302 to 16380) and **every item id is 63486 or lower** (highest 60026).
- **Round trip**: the packer, run from the pack folder against a fresh copy of the stock cache, added 5,517 entries and read all of them back byte for byte; stock groups unchanged; a second run changed nothing; each module also passes a dry run alone.
- Every module id shipped in v2 is the same id in v3.

**Owner verdict status, stated plainly.** Only the owner's grade of the render is acceptance. Modules 01 to 03 carry the owner's recorded grades
per item (Strong, Close, or void; see each module below). **Modules 04, 05 and 06, and the War-Scythe v5-HD in module 01, have not been graded by the owner**
(Sittings 2026-11-30-p and -q are staged and ungraded; Vespera v3-HD+ A22 has not been shown). Agent gate scores and Teacher predictions are not acceptance.
The owner's quoted words are withheld here, as elsewhere in this package; the grades are kept.

Not checked: the pack has not been loaded into a live TSPS server from this zip (TSPS takes custom assets as overlay files, not as a packed
cache; see `../author-pack/TSPS-BUDGET.md`), and no revision other than 239 was tried.

---

# Custom OSRS Cache Asset Pack v3 (revision 239)

Original custom Old School RuneScape-style assets in **game-cache format**, ready to pack into your own Jagex cache. The pack contains **only our own original entries: zero stock Jagex cache data** (every entry was diffed against a stock rev-239 cache and anything stock, or byte-identical to anything stock, was left out). References to stock ids (for example a stock animation an NPC uses, or a stock texture) are kept as references and are listed per asset in `manifest.json`.

All ids are **globally collision-free**: every module packs together into one cache, and none of them overwrites a stock rev-239 id.

> Status: these are work-in-progress art assets, **not** a release the owner has accepted as a whole. Each module states the owner's recorded grade per item (Sittings 2026-11-30-n and -o for modules 01 and 02; earlier sittings for module 03). **Modules 04, 05 and 06, and the War-Scythe v5-HD in module 01, have not been judged by the owner**: Sittings 2026-11-30-p and -q, where they are staged, are ungraded. Agent gate scores and Teacher predictions are not acceptance.

## What changed in v3

- **Added module 06, Raids IV v2** (Step 1 Pilot v2.1 + Step 2): Malakor Phase I v2.1-HD + A22 (NPC 16345), The Basilica of the Empty Crown & Open-Top Golden Reliquary v2.1-HD (38 chunk-merged models / loc ids, 2 map squares), Scepter of the Empty Lord v6-HD (item 42013) and Vespera, Weaver of Soulfire v3-HD+ A22 (NPC 16346). None is owner-judged.
- **Modules 01 to 05 are unchanged**: every id shipped in v2 is the same id in v3 (the exporter pins them and stops if one drifts). Where the related items are: **War-Scythe v5-HD is in module 01** (item 42012); **Sanguinor (archive-22) + The Sanguine Caldera v2 are module 04**.
- The v2.1 Basilica was authored on map squares 5912 + 5913. Module 01 already ships the v1 raid on those squares, so in this pack the block sits on other free squares (module 06 table below). Its terrain and placement files are square-local, so they can be packed over 5912 / 5913 unchanged if you want v2.1 in place of the v1 room.
- `manifest.json` no longer contains machine paths; source paths are relative to the asset system root.

## What changed in v2

- **Removed** (owner-graded below Close): Imperator's Shadowplate v5, Senntisten War-Scythe v3 (+ its slash sequence) and Scepter of the Empty Lord v4 (Sitting o, `o13` / `o14` Clearly below); Lil' Malakor, which was shown inside the `o14` bundle; Glacior (`n2` Usable, [quoted words withheld]); Obsidian Eclipse Plate v4, Eclipse Claymore v4 (+ slash) and Eclipse Aegis v3 (`n10` Usable, [quoted words withheld]). Their ids are not reused.
- **Added**: Senntisten War-Scythe v5-HD (module 01, item 42012); module 04 (Sanguinor and The Sanguine Caldera v2); module 05 (Malakor Phase I on an archive-22 rig, Vespera v3-HD).
- **Archive 22** (skeletal / Maya-weighted animations) is now carried: `index_22_a22/`, packed by `pack_into_cache.py` like every other index.
- **Every NPC id is now ≤ 16383**: Malakor Phase I and Phase II moved from 16390 / 16391 to **16341 / 16342** (references patched), so every NPC in the pack can be spawned over the rev-239 NPC_INFO packet with no remapping.

## Quick start (1 command)

```sh
python pack_into_cache.py --cache /path/to/rev239/cache --out /path/to/new-cache          # all modules
python pack_into_cache.py --cache /path/to/rev239/cache --out /path/to/new-cache --modules 01 # one module
python pack_into_cache.py --cache /path/to/rev239/cache --dry-run                             # checks only
python pack_into_cache.py --list                                                              # contents
```

Needs only Python 3.8+ (standard library) and `_rs2cache.py`, which sits next to the script. The source cache is never modified: it is copied to `--out` and the pack is added to the copy. Before writing, the packer stops if any id it adds already holds *different* content in your cache, or if any internal reference would not resolve; after writing it reads every added file back byte for byte. Re-running on an already-packed cache is harmless (identical entries are skipped). `--sprites` also packs the raw sprites into archive 8 as new named groups.

### Other tools (OpenRS2 / Displee / RuneLite cache tool / RSAM / your own packer)

Every file is a raw rev-239 payload: drop it into the archive / group / file below. Config payloads are the exact bytes the client decodes (opcode streams ending in 0); the JSON next to each one decodes every opcode, so a rev-242+ or custom editor can rebuild it.

| Folder | Archive (index) | Group / file | Contents |
|---|---|---|---|
| `index_0_frames/<group>_<frame>.dat` | 0 | group = frame group, file = frame | classic animation frames (the first 2 bytes name the frame base) |
| `index_1_bases/<id>.dat` | 1 | group = id, file 0 | frame bases (skeletons) |
| `index_2_configs/binary/underlays/<id>.dat` | 2 | group 1, file = id | floor underlays |
| `index_2_configs/binary/overlays/<id>.dat` | 2 | group 4, file = id | floor overlays |
| `index_2_configs/binary/objects/<id>.dat` | 2 | group 6, file = id | objects (locs / scenery) |
| `index_2_configs/binary/npcs/<id>.dat` | 2 | group 9, file = id | NPCs |
| `index_2_configs/binary/items/<id>.dat` | 2 | group 10, file = id | items |
| `index_2_configs/binary/sequences/<id>.dat` | 2 | group 12, file = id | sequences (animations) |
| `index_2_configs/binary/spotanims/<id>.dat` | 2 | group 13, file = id | spot animations (graphics) |
| `index_2_configs/json/<kind>/<id>.json` | – | – | decoded form of every binary config (`fields` summary + every `opcodes` entry, exact) |
| `index_5_maps/m<rx>_<ry>.dat`, `l<rx>_<ry>.dat` | 5 | rev-239: group = (rx << 8) \| ry, file 0 = terrain (m), file 1 = locations (l) | map squares, **unencrypted** (XTEA keys 0,0,0,0) |
| `index_7_models/<id>.dat` | 7 | group = id, file 0 | models |
| `index_22_a22/<group>.dat` | 22 | group = id, file 0 | skeletal (Maya-weighted) animations: byte 0 version, bytes 1–2 = the archive-1 base (skeleton); a sequence names one with opcode 13 = `group << 16 \| file` |
| `index_8_sprites/<module>/...` | 8 | new named groups (your choice of id) | `.png` + raw RS2 `.sprite` (single frame, indexed) |

Notes for other revisions: the folder numbers are the real OSRS archive numbers (archive 0 holds **frames**, archive 1 holds **frame bases**). Maps use the rev-239 layout (unnamed group = region id, terrain with 16-bit opcodes); caches that still use named `m`/`l` groups need `--legacy-named-maps` and a client that reads the rev-239 terrain format. Underlay/overlay ids in terrain are stored +1, as the client expects.

**RSPS id limits worth knowing:** the rev-239 NPC_INFO packet sends 14-bit NPC ids (≤ 16383) and worn items must be ≤ 63486. **Every NPC in this pack is ≤ 16383** (16302, 16303, 16305, 16306, 16307, 16308, 16309, 16340, 16341, 16342, 16343, 16344, 16345, 16346, 16352, 16353, 16354, 16360, 16370, 16372, 16380) and every item is ≤ 63486. Archive-22 NPCs (Sanguinor, Malakor Track A22, Malakor v2.1-HD, Vespera v3-HD+) need a client that reads archive 22 and sequence opcode 13, as rev-239 clients do.

## Totals

| Kind | Count | Id range |
|---|---|---|
| frame bases (archive 1) | 61 | 2700–4094 |
| frame groups (archive 0) | 115 | 20000–32708 |
| skeletal animations (archive 22) | 22 | 3000–3225 |
| models (archive 7) | 2585 | 61606–73903 |
| underlays (2 / 1) | 6 | 300–310 |
| sequences (archive 2 / group 12) | 137 | 20000–32708 |
| spotanims (2 / 13) | 15 | 4008–4762 |
| objects / locs (2 / 6) | 2529 | 63000–67647 |
| NPCs (2 / 9) | 21 | 16302–16380 |
| items (2 / 10) | 12 | 42012–60026 |
| map squares (archive 5) | 14 | 3606–6937 |

## Modules

### `01_raids_iv_senntisten`: Raids IV: The Sunken Citadel of Senntisten (connected raid, Stage 4 bosses, Shadow Rift v3, raid badges, War-Scythe v5-HD)

*Owner, Sitting 2026-11-30-o: connected raid o1 STRONG; rooms Observatory o4, Basilica o5, Concourse o6 STRONG, Kennel o3 Close, Ossuary o2 void ([quoted words withheld]); Aurelius o8, Khar'zul o9, Malakor P1 o11, Malakor P2 o12 STRONG, Vespera o10 Close ([quoted words withheld]); Shadow Barrage Rift v3 o7 STRONG; raid UI o15 STRONG. War-Scythe v5-HD has NOT been judged by the owner (agent wearables-gate score only).*

All 5 connected rooms + 4 corridors on 6 map squares (22..24 x 24..25), the 5 animated Stage 4 bosses (Aurelius, Khar'zul, Vespera, Malakor P1, Malakor P2 Unbound), Shadow Barrage Rift v3, animated lights and doors, the 8 original raid badge sprites, and the Senntisten War-Scythe v5-HD (replaces the owner-rejected v3). Malakor P1 / P2 were moved from NPC 16390 / 16391 to 16341 / 16342 so every NPC is spawnable over NPC_INFO (<= 16383); every other id of the connected raid is unchanged.

| Kind | Count | Id range |
|---|---|---|
| frame bases (archive 1) | 35 | 3350–3963 |
| frame groups (archive 0) | 55 | 21550–32708 |
| models (archive 7) | 1858 | 63000–73903 |
| underlays (2 / 1) | 2 | 300–310 |
| sequences (archive 2 / group 12) | 55 | 21550–32708 |
| spotanims (2 / 13) | 3 | 4760–4762 |
| objects / locs (2 / 6) | 1842 | 63700–67647 |
| NPCs (2 / 9) | 5 | 16341–16380 |
| items (2 / 10) | 1 | 42012 |
| map squares (archive 5) | 6 | 5656–6169 |

**Assets**

- **npc 16370: Aurelius** (npc 16370)
- **npc 16372: Vespera, the Soulfire Archivist** (npc 16372)
- **npc 16380: Kharzul** (npc 16380)
- **npc 16341: Malakor, the Sealed Imperator** (npc 16341)
- **npc 16342: Malakor, Unbound of the Empty Realm** (npc 16342)
- **spotanim 4760** (spotanim 4760)
- **spotanim 4761** (spotanim 4761)
- **spotanim 4762** (spotanim 4762)
- **map squares (terrain + every placed object)** (map 5656, 5657, 5912, 5913, 6168, 6169)
- **objects / sequences not reached from the map files or NPCs (state-swap objects such as opened doors, lit seals, eclipse / victory variants, spare sequences)** (object 63700, 63701, 63702, 63703, 63704, 63705, 63706, 63707, 63708, 63709, 63710, 63711 … +282 more, sequence 21601, 32002, 32003, 32004, 32130, 32131, 32132, 32402, 32403, 32404, 32466, 32467 … +4 more)
- **Senntisten War-Scythe v5-HD (item: ground, male and female worn models, inventory icon)** (item 42012) — NOT owner-judged. Agent wearables gate (WEARABLES-GATE.md) scored it 4.0 / 4.0 Strong; the owner graded its predecessor v3 Clearly below (o14). No attack sequence ships with it: the server binds stock weapon animations.

**Map squares** (world tile = region × 64; plane 0)

| Region id | Square (rx, ry) | World tiles x / y | Centre tile |
|---|---|---|---|
| 5656 | (22, 24) | 1408–1471 / 1536–1599 | 1440, 1568 |
| 5657 | (22, 25) | 1408–1471 / 1600–1663 | 1440, 1632 |
| 5912 | (23, 24) | 1472–1535 / 1536–1599 | 1504, 1568 |
| 5913 | (23, 25) | 1472–1535 / 1600–1663 | 1504, 1632 |
| 6168 | (24, 24) | 1536–1599 / 1536–1599 | 1568, 1568 |
| 6169 | (24, 25) | 1536–1599 / 1600–1663 | 1568, 1632 |

**Teleport coordinates** (x, y, plane)

- Raid south entry (plan.json key tile): `1511, 1550, 0`
- Concourse hub centre: `1511, 1568, 0`
- Ossuary, Aurelius (boss SW tile): `1475, 1563, 0`
- Kennel, Khar'zul (boss SW tile): `1549, 1563, 0`
- Observatory, Vespera (boss SW tile): `1477, 1609, 0`
- Basilica, Malakor (boss SW tile): `1509, 1604, 0`
- Reliquary front (treasury): `1511, 1621, 0`

**Renumbered on export** (original id → packed id; every internal reference was patched)

- `connected-raid`: npc: 16390→16341, 16391→16342

**Sprites**: 9 in `index_8_sprites/` (raids_iv_ui/badges, raids_iv_ui/item_icons)

### `02_sitting_n_bosses_sanctum_vfx`: Sitting n assets graded Close / Strong (or left void): Solar Sanctum + Valkyrion P1/P2, Malgorath, Charybdon, Obelisk v6, Cleave v5, Raid UI v5

*Owner, Sitting 2026-11-30-n: Valkyrion P1 n1 Close; Solar Sanctum n6 Close; Obelisk v6 n7 Close; Cleave v5 n8 STRONG; Raid UI v5 n9 STRONG. Malgorath n3, Charybdon n4 and Valkyrion P2 n5 were left VOID (no grade; written notes ask for higher definition and better animation, n4 notes stretching). Glacior (n2 Usable, [quoted words withheld]) and Equipment v4 (n10 Usable, [quoted words withheld]) were removed in pack v2.*

Final Stage 4 revisions only (folder names from builds/sitting-2026-11-30-n/build_sitting_n.py).

| Kind | Count | Id range |
|---|---|---|
| frame bases (archive 1) | 10 | 2984–3500 |
| frame groups (archive 0) | 26 | 20000–30414 |
| models (archive 7) | 379 | 61606–65202 |
| underlays (2 / 1) | 3 | 301–303 |
| sequences (archive 2 / group 12) | 26 | 20000–30414 |
| spotanims (2 / 13) | 6 | 4008–4724 |
| objects / locs (2 / 6) | 391 | 63047–63512 |
| NPCs (2 / 9) | 4 | 16302–16306 |
| map squares (archive 5) | 4 | 3606–4378 |

**Assets**

- **Valkyrion, Phase I (P1-v2 Stage 4)** (npc 16302, sequence 30240, 30241, 30242, 30243, 30244) — Owner n1: Close.
- **Valkyrion, Phase II Ascended Eclipse (Stage 4)** (npc 16303, sequence 20000, 20004, 20005, 20006, 20007) — Owner n5: void (no grade).
- **Malgorath (Stage 4)** (npc 16305, sequence 30410, 30411, 30412, 30413, 30414) — Owner n3: void (no grade).
- **Charybdon P2-B (Stage 4)** (npc 16306, sequence 29840, 29841, 29842, 29843, 29844) — Owner n4: void (no grade); [quoted words withheld]
- **npc 16302: Valkyrion P1-v2** (npc 16302)
- **spotanim 4720** (spotanim 4720)
- **spotanim 4721** (spotanim 4721)
- **map squares (terrain + every placed object)** (map 4374, 4378)
- **objects / sequences not reached from the map files or NPCs (state-swap objects such as opened doors, lit seals, eclipse / victory variants, spare sequences)** (object 63320, 63321, 63323, 63325, 63332, 63334, 63336, sequence 30242, 30243, 30244)
- **npc 16303: Valkyrion Ascended Eclipse** (npc 16303)
- **spotanim 4720** (spotanim 4720)
- **spotanim 4721** (spotanim 4721)
- **map squares (terrain + every placed object)** (map 3606, 3610)
- **objects / sequences not reached from the map files or NPCs (state-swap objects such as opened doors, lit seals, eclipse / victory variants, spare sequences)** (object 63047, 63048, 63050, 63052, 63059, 63061, 63063, 63245, 63246, 63247, sequence 20005, 20006, 20007)
- **Solar Obelisk v6 (animated object)** (object 63248) — Owner n7: Close.
- **Solar Nova v6 (column / scorch / warning spotanims)** (spotanim 4722, 4723, 4724) — Built in the same final v6 folder as Obelisk v6; Nova v6 itself was not a separate sitting item (not owner-judged).
- **Eclipse Cleave v5 (wave + impact spotanims)** (spotanim 4008, 4721) — Owner n8: STRONG.

**Map squares** (world tile = region × 64; plane 0)

| Region id | Square (rx, ry) | World tiles x / y | Centre tile |
|---|---|---|---|
| 3606 | (14, 22) | 896–959 / 1408–1471 | 928, 1440 |
| 3610 | (14, 26) | 896–959 / 1664–1727 | 928, 1696 |
| 4374 | (17, 22) | 1088–1151 / 1408–1471 | 1120, 1440 |
| 4378 | (17, 26) | 1088–1151 / 1664–1727 | 1120, 1696 |

**Teleport coordinates** (x, y, plane)

- Solar Sanctum, Phase I (Valkyrion stands at 1119, 1439): `1120, 1432, 0`
- Solar Sanctum, Phase II enraged-state copy (same layout, own map squares): `928, 1432, 0`

**Renumbered on export** (original id → packed id; every internal reference was patched)

- `valkyrion-p1v2-stage4`: npc: 17882→16302
- `valkyrion-phase2-stage4`: base: 3082→3500; framegroup: 30240→20000, 30241→20004, 30242→20005, 30243→20006, 30244→20007; model: 64882→61606; sequence: 30240→20000, 30241→20004, 30242→20005, 30243→20006, 30244→20007; npc: 17882→16303
- `malgorath-stage4`: npc: 17910→16305
- `charybdon-p2b-stage4`: npc: 17840→16306
- `solar-sanctum-phase1`: model: 64920→61607, 64990→61608, 64991→61609, 65000→61610, 65001→61611, 65002→61612, 65003→61613, 65004→61614, 65005→61615, 65006→61616, 65007→61617, 65008→61618, 65009→61619, 65010→61620, 65011→61621, 65012→61622, 65013→61623, 65014→61624, 65015→61625, 65016→61626, 65017→61627, 65018→61628, 65019→61629, 65020→61630 … (+55 more, all in manifest.json); underlay: 300→302; npc: 16379→16302
- `solar-sanctum-phase2`: base: 3082→3500; framegroup: 30240→20000, 30241→20004, 30242→20005, 30243→20006, 30244→20007; model: 64882→61606, 64920→61686, 64924→61687, 64925→61688, 64926→61689, 64927→61690, 64928→61691, 64929→61692, 64930→61693, 64931→61694, 64932→61695, 64933→61696, 64935→61697, 64938→61698, 64939→61699, 64940→61700, 64941→61701, 64942→61702, 64943→61703, 64944→61704, 64945→61705, 64946→61706, 64947→61707, 64948→61708 … (+163 more, all in manifest.json); underlay: 300→303; sequence: 30240→20000, 30241→20004, 30242→20005, 30243→20006, 30244→20007; object: 63320→63047, 63321→63048, 63322→63049, 63323→63050, 63324→63051, 63325→63052, 63326→63053, 63327→63054, 63328→63055, 63329→63056, 63330→63057, 63331→63058, 63332→63059, 63333→63060, 63334→63061, 63335→63062, 63336→63063, 63337→63064, 63338→63065, 63339→63066, 63340→63067, 63341→63068, 63342→63069, 63343→63070 … (+172 more, all in manifest.json); npc: 16379→16303; map: 4374→3606, 4378→3610; map block moved by -192, 0 world tiles
- `obelisk-v6-nova-v6`: model: 64235→61859; object: 63212→63248
- `cleave-v5`: spotanim: 4720→4008

**Sprites**: 3 in `index_8_sprites/` (sitting_n_ui/raid_ui_v5)

Shares some byte-identical entries first packed by: 01_raids_iv_senntisten (the packer includes them automatically).

### `03_owner_accepted_originals`: Earlier owner-graded originals (Strong / Close): Kragox, Kaelith v2, Sentinel, effects, Meridian set and weapons, Star hound, Stone watcher, Warden-General, Eclipse brazier / obelisk / FX kit, furnished Observatory room

*Owner grades as recorded in docs/verdicts/COUNT.md (quoted per asset).*

| Kind | Count | Id range |
|---|---|---|
| frame bases (archive 1) | 13 | 2700–3289 |
| frame groups (archive 0) | 33 | 20001–28274 |
| models (archive 7) | 95 | 61883–62900 |
| underlays (2 / 1) | 1 | 304 |
| sequences (archive 2 / group 12) | 33 | 20001–28274 |
| spotanims (2 / 13) | 6 | 4100–4170 |
| objects / locs (2 / 6) | 51 | 63000–63182 |
| NPCs (2 / 9) | 7 | 16307–16360 |
| items (2 / 10) | 10 | 60000–60026 |
| map squares (archive 5) | 1 | 4381 |

**Assets**

- **Kragox (Stage 4)** (npc 16307, sequence 28270, 28271, 28272, 28273, 28274) — Owner 2026-11-30-h: model STRONG; motion [quoted words withheld].
- **Lil' Kragox (pet)** (npc 16308) — Owner 2026-11-30-l: Strong, [quoted words withheld].
- **Kaelith / Eclipse Archon v2** (npc 16309, sequence 28260, 28261, 28262, 28263, 28264) — Owner 2026-11-30-h: model Close; motion [quoted words withheld].
- **Eclipse Solar Brazier (animated)** (object 63160) — Owner 2026-11-30-h: STRONG; motion [quoted words withheld]. Model byte-identical to scenery-eclipse-brazier/brazier.bin.
- **Eclipse Cleave wave (spotanim)** (spotanim 4170) — FX kit, owner 2026-11-30-h: STRONG.
- **Solar Nova telegraph (animated object)** (object 63171)
- **Eclipse Rift pool (animated object)** (object 63172)
- **Eclipse Sanctum Rift Obelisk v3 (animated object)** (object 63182) — Owner 2026-11-30-k: [quoted words withheld] (Close). Object id was not assigned by the build; given here.
- **Armillary sentinel** (npc 16360, sequence 20100, 20101, 20102, 20103, 20104) — Owner 2026-11-27-b: Strong, [quoted words withheld].
- **Sentinel fight effects (5 spotanims)** (spotanim 4100, 4101, 4102, 4103, 4104) — Owner 2026-11-28-a: effects as a set STRONG, [quoted words withheld]. First pass (the owner preferred an unpacked second pass, research-effects2/set2, not included).
- **Meridian longsword / glaive / staff (items)** (item 60000, 60001, 60002) — Owner 2026-11-26-b: all three Strong.
- **Meridian weapon attack sequences (player skeleton)** (sequence 20001, 20002, 20003)
- **Furnished Observatory room (1 map square: room kit, orrery, telescopes, cabinets, table, candles, globe, stool, rug, Scribe desk)** (map 4381) — Owner 2026-11-27-a: room Strong, furniture Strong. The first room packed into the live client cache (research-live). Its neighbouring demo square 4374 (grass with stock trees/objects) is not included.
- **Meridian armour v5 (helm, cuirass, gauntlets, legs, boots)** (item 60020, 60021, 60022, 60023, 60024) — Owner 2026-11-28-a: v5 set chosen, fashionscape test Yes.
- **Meridian cape** (item 60025) — Owner 2026-11-27-a: Cape Strong.
- **Meridian warhammer + its attack sequence** (item 60026, sequence 20126) — Owner 2026-11-27-a: crush weapon column 2, Strong.
- **Star hound III (+ own idle / walk / death / horn toss)** (npc 16352, sequence 20157, 20160) — Owner 2026-11-28-a: Strong ([quoted words withheld]); own animations Yes. NPC/model ids were not assigned by the build; given here.
- **Stone watcher IV (stock Minotaur sequences)** (npc 16353) — Owner 2026-11-30-e: picked IV, CLOSE.
- **Warden-General IV (stock Tekton sequences)** (npc 16354) — Owner 2026-11-30-e: picked IV, CLOSE.

**Map squares** (world tile = region × 64; plane 0)

| Region id | Square (rx, ry) | World tiles x / y | Centre tile |
|---|---|---|---|
| 4381 | (17, 29) | 1088–1151 / 1856–1919 | 1120, 1888 |

**Teleport coordinates** (x, y, plane)

- Furnished Observatory room (map square centre): `1120, 1888, 0`

**Renumbered on export** (original id → packed id; every internal reference was patched)

- `kragox-stage4`: npc: 16420→16307
- `lil-kragox-pet`: npc: 16421→16308
- `kaelith-v2-and-eclipse-brazier`: model: 62900→61883; npc: 16420→16309
- `eclipse-obelisk-v3`: base: 2782→3289; framegroup: 20282→21389; sequence: 20282→21389
- `meridian-weapons-first-room`: underlay: 300→304; map: 4378→4381; map block moved by 0, 192 world tiles
- `meridian-armour-v5-cape-warhammer`: model: 1000400→61884, 1000401→61885, 1000402→61886, 1000403→61887, 1000404→61888, 1000410→61889, 1000411→61890, 1000412→61891, 1000420→61892, 1000421→61893, 1000422→61894, 1000430→61895, 1000431→61896, 1000432→61897, 1000440→61898, 1000441→61899, 1000442→61900, 1000450→61901, 1000451→61902, 1000452→61903, 1000460→61904, 1000461→61905, 1000462→61906

**Sprites**: 7 in `index_8_sprites/` (originals/item_icons)

Shares some byte-identical entries first packed by: 02_sitting_n_bosses_sanctum_vfx (the packer includes them automatically).

### `04_blood_world_boss_sanguinor`: Blood World Boss Event: Sanguinor, the Blood-Sworn Sovereign (archive-22 skeletal rig) in The Sanguine Caldera v2

*Not yet judged by the owner. Built and smoke-tested by agents (event-sanguinor-in-caldera/packed_receipt.json); not owner-accepted.*

The Sanguine Caldera v2 (1 unencrypted map square, its objects and models, and the flickering skull-braziers) with Sanguinor (NPC 16340) on an archive-22 Maya-weighted skeleton: model, archive-1 base, 5 archive-22 animations and 5 sequences (idle, walk, melee, special, death).

| Kind | Count | Id range |
|---|---|---|
| frame bases (archive 1) | 2 | 3450–4090 |
| frame groups (archive 0) | 1 | 21700 |
| skeletal animations (archive 22) | 5 | 3200–3204 |
| models (archive 7) | 208 | 61907–62170 |
| sequences (archive 2 / group 12) | 6 | 21700–31344 |
| objects / locs (2 / 6) | 207 | 63249–63837 |
| NPCs (2 / 9) | 1 | 16340 |
| map squares (archive 5) | 1 | 4888 |

**Assets**

- **Sanguinor, the Blood-Sworn Sovereign (archive-22 rig; idle, walk, melee, special, death)** (npc 16340, sequence 31340, 31341, 31342, 31343, 31344) — Not owner-judged.
- **The Sanguine Caldera v2 (map square, every placed object, flickering skull-braziers)** (map 4888) — Not owner-judged.
- **Caldera kit: the remaining lair objects not placed on the square (authored pieces and baked variants from the lair catalogue)** (object 63249, 63250, 63251, 63252, 63253, 63254, 63255, 63256, 63257, 63258, 63259, 63260 … +195 more) — Not owner-judged. Shown on the lair build's showcase squares, which are not shipped.

**Map squares** (world tile = region × 64; plane 0)

| Region id | Square (rx, ry) | World tiles x / y | Centre tile |
|---|---|---|---|
| 4888 | (19, 24) | 1216–1279 / 1536–1599 | 1248, 1568 |

**Teleport coordinates** (x, y, plane)

- Sanguine Caldera v2, pit centre (Sanguinor stands with SW tile 29, 29 of the square): `1247, 1562, 0`

**Renumbered on export** (original id → packed id; every internal reference was patched)

- `sanguinor-event`: model: 64990→61907, 65800→61908, 65801→61909, 65802→61910, 65803→61911, 65804→61912, 65805→61913, 65806→61914, 65807→61915, 65808→61916, 65809→61917, 65810→61918, 65811→61919, 65812→61920, 65813→61921, 65814→61922, 65815→61923, 65816→61924, 65817→61925, 65818→61926, 65819→61927, 65820→61928, 65821→61929, 65822→61930 … (+184 more, all in manifest.json); object: 64200→63249, 64201→63250, 64202→63251, 64203→63252, 64204→63253, 64205→63254, 64206→63255, 64207→63256, 64208→63257, 64209→63258, 64210→63259, 64211→63260, 64212→63261, 64213→63262, 64214→63263, 64215→63264, 64216→63265, 64217→63266, 64218→63267, 64219→63268, 64220→63269, 64221→63270, 64222→63271, 64223→63272 … (+145 more, all in manifest.json)

### `05_hd_a22_upgrades`: HD and archive-22 upgrades: Malakor Phase I on an archive-22 rig (Track A22) and Vespera v3-HD

*Not yet judged by the owner (research tracks answering the A-036 directives). Not owner-accepted.*

Malakor Phase I re-rigged on a 27-bone archive-22 Maya-weighted skeleton (zero-stretch gate passed by agents), as its own NPC; Vespera v3-HD, a 12,728-triangle static Stage 3 model (no rig: it stands in its bind pose and has no stand or walk sequence).

| Kind | Count | Id range |
|---|---|---|
| frame bases (archive 1) | 1 | 4082 |
| skeletal animations (archive 22) | 5 | 3100–3104 |
| models (archive 7) | 2 | 62171–64810 |
| sequences (archive 2 / group 12) | 5 | 31240–31244 |
| NPCs (2 / 9) | 2 | 16343–16344 |

**Assets**

- **Malakor Phase I, Track A22 (archive-22 rig; idle, walk, melee, special, death)** (npc 16343, sequence 31240, 31241, 31242, 31243, 31244) — Not owner-judged. The owner graded the classic-rig Malakor P1 (module 01) STRONG in o11 with [quoted words withheld].
- **Vespera, the Soulfire Archivist v3-HD (static, 12,728 triangles)** (npc 16344) — Not owner-judged. Answers the owner's o10 note on Vespera v2: [quoted words withheld]

**Renumbered on export** (original id → packed id; every internal reference was patched)

- `malakor-p1-track-a22`: npc: 17982→16343; model: 64982→62171

### `06_raids_iv_v2`: Raids IV v2 (Step 1 Pilot v2.1 + Step 2): Malakor Phase I v2.1-HD + A22, The Basilica of the Empty Crown & Open-Top Golden Reliquary v2.1-HD, Scepter of the Empty Lord v6-HD, Vespera v3-HD+ A22

*NOT judged by the owner. Malakor P1 v2.1-HD, the Basilica v2.1-HD and the Scepter v6-HD are staged for Sitting 2026-11-30-q, which has not been graded; Vespera v3-HD+ A22 has not been shown to the owner at all. Agent gates and Teacher predictions only; not owner-accepted.*

The v2.0-standard rebuilds of the Raids IV finale. Each boss is ONE model (a single TSPS model part) on an archive-22 Maya-weighted skeleton with 6 skeletal sequences. The Basilica is 38 chunk-merged models / 38 loc ids on two map squares, with classic-frame brazier / torch flicker. The Basilica was authored on squares 5912 + 5913, which module 01 (the v1 connected raid) already occupies in this pack, so the exporter moved its two squares as one block (see Renumbered on export, below); to use it in place of the v1 room, pack its two map files over 5912 / 5913 instead. The squares ship in the terrain state stored in the room's own native-cache; state-swap locs (lifted portcullis, unique sarcophagus) ship as objects.

| Kind | Count | Id range |
|---|---|---|
| frame bases (archive 1) | 3 | 3450–4094 |
| frame groups (archive 0) | 2 | 21700–21801 |
| skeletal animations (archive 22) | 12 | 3000–3225 |
| models (archive 7) | 43 | 62172–64402 |
| sequences (archive 2 / group 12) | 14 | 21700–32265 |
| objects / locs (2 / 6) | 38 | 63611–63648 |
| NPCs (2 / 9) | 2 | 16345–16346 |
| items (2 / 10) | 1 | 42013 |
| map squares (archive 5) | 2 | 6936–6937 |

**Assets**

- **Malakor, the Sealed Imperator, Phase I v2.1-HD + A22 (one 48.9 KB model; archive-22 rig; idle, walk, melee, cleave, conduit, death)** (npc 16345, sequence 32240, 32241, 32242, 32243, 32244, 32245) — NOT owner-judged (staged for Sitting q, ungraded). The owner graded the v1 classic-rig Malakor P1 (module 01) STRONG in o11 with [quoted words withheld].
- **The Basilica of the Empty Crown & Open-Top Golden Reliquary v2.1-HD (2 map squares, 38 chunk-merged models / loc ids, brazier + torch flicker, portcullis)** (map 6936, 6937, object 63611, 63612, 63613, 63614, 63615, 63616, 63617, 63618, 63619, 63620, 63621, 63622 … +26 more) — NOT owner-judged (staged for Sitting q, ungraded). The owner graded the v1 Basilica (module 01) STRONG in o5.
- **Scepter of the Empty Lord v6-HD (item: ground, male and female worn models, 36x32 inventory icon)** (item 42013) — NOT owner-judged (staged for Sitting q, ungraded). The owner graded its predecessor v4 Clearly below (o14). No attack sequence ships with it: the server binds stock weapon animations.
- **Vespera, Weaver of Soulfire v3-HD+ A22 (one 49.7 KB model; 50-bone archive-22 rig; idle, walk, magic bolt, soulfire sweep, rift recall, death)** (npc 16346, sequence 32260, 32261, 32262, 32263, 32264, 32265) — NOT owner-judged and not yet shown to the owner. The owner graded Vespera v2 (module 01) Close in o10: [quoted words withheld].

**Map squares** (world tile = region × 64; plane 0)

| Region id | Square (rx, ry) | World tiles x / y | Centre tile |
|---|---|---|---|
| 6936 | (27, 24) | 1728–1791 / 1536–1599 | 1760, 1568 |
| 6937 | (27, 25) | 1728–1791 / 1600–1663 | 1760, 1632 |

**Teleport coordinates** (x, y, plane)

- Basilica v2.1-HD, entry bridge: `1767, 1592, 0`
- Basilica v2.1-HD, Malakor spawn (5x5, SW tile): `1765, 1604, 0`
- Open-Top Golden Reliquary, hero sarcophagus: `1767, 1624, 0`

**Renumbered on export** (original id → packed id; every internal reference was patched)

- `malakor-p1-v21hd-a22`: npc: 17992→16345; a22: 3200→3000, 3201→3001, 3202→3002, 3203→3003, 3204→3004; model: 64992→62172
- `basilica-v21hd`: base: 3480→3450, 3481→3450; framegroup: 21800→21700; model: 66100→62173, 66101→62174, 66102→62175, 66103→62176, 66104→62177, 66105→62178, 66106→62179, 66107→62180, 66108→62181, 66109→62182, 66110→62183, 66111→62184, 66112→62185, 66113→62186, 66114→62187, 66115→62188, 66116→62189, 66117→62190, 66118→62191, 66119→62192, 66120→62193, 66121→62194, 66122→62195, 66123→62196 … (+14 more, all in manifest.json); sequence: 21800→21700; object: 63550→63611, 63551→63612, 63552→63613, 63553→63614, 63554→63615, 63555→63616, 63556→63617, 63557→63618, 63558→63619, 63559→63620, 63560→63621, 63561→63622, 63562→63623, 63563→63624, 63564→63625, 63565→63626, 63566→63627, 63567→63628, 63568→63629, 63569→63630, 63570→63631, 63571→63632, 63572→63633, 63573→63634 … (+14 more, all in manifest.json); map: 5912→6936, 5913→6937; map block moved by 256, 0 world tiles
- `vespera-v3hd-a22`: npc: 17994→16346; model: 64994→62211

**Sprites**: 1 in `index_8_sprites/` (raids_iv_v2/item_icons)

Shares some byte-identical entries first packed by: 04_blood_world_boss_sanguinor (the packer includes them automatically).

## What was left out, and why

- **Raids IV v2 comparison / inspection NPCs (17892, 17993, 17894, 17995), the Basilica eclipse squares 5914 / 5915 and its 8 showcase squares, and the read-only Malakor / Rift copies inside room4-basilica-v21/native-cache**: NOT in pack v3: side-by-side baselines, bind-pose inspection copies and board scaffolding. Only the animated v2.1-HD / v3-HD+ bosses, the two playable Basilica squares and the 38 loc ids are taken.
- **Malakor Phase II, Aurelius and Khar'zul v2 rebuilds (raid-senntisten-v2/boss-malakor-p2, boss-aurelius, boss-kharzul) and the Scepter v5-HD**: NOT in pack v3: still in progress or superseded (Scepter v5-HD by v6-HD); not part of the Step 1 Pilot v2.1 sign-off.
- **Imperator's Shadowplate v5 (v1 items 42000-42002), Senntisten War-Scythe v3 + slash (42010, sequence 39018) and Scepter of the Empty Lord v4 (42011)**: REMOVED in pack v2: owner graded o13 (Shadowplate v5) and o14 (War-Scythe v3 / Scepter v4 / Lil' Malakor) CLEARLY BELOW on Sitting 2026-11-30-o; A-036 excludes o13 / o14 from exports. The War-Scythe is replaced by v5-HD (item 42012).
- **Lil' Malakor pet (v1 NPC 16301)**: REMOVED in pack v2: it was shown to the owner inside the o14 bundle (War-Scythe v3, Scepter v4, Lil' Malakor), which the owner graded CLEARLY BELOW; A-036 directive 4 excludes o13 / o14. The pet was never graded on its own. Re-add it to module 01 only if the owner grades it separately.
- **Glacior Stage 4 (v1 NPC 16304)**: REMOVED in pack v2: owner n2 USABLE, [quoted words withheld]
- **Equipment v4: Obsidian Eclipse Plate v4 (42003-42007), Eclipse Claymore v4 + slash 39003 (42008), Eclipse Aegis v3 (42009)**: REMOVED in pack v2: owner n10 USABLE, [quoted words withheld]
- **Shadowplate v6-HD / v7-HD / v8-HD and War-Scythe v4-HD (research-hd-wearables)**: superseded or not chosen; only War-Scythe v5-HD (the brief's choice) ships, and it is not owner-judged.
- **Old Malakor P1 classic test copy (NPC 17882) inside research-a22-skeletal-anim/a22-test-cache**: an A/B baseline copy; the classic Malakor P1 ships in module 01 from the connected raid. Only the Track A22 NPC (17982 -> 16343) is taken.
- **Raids IV full HUD / Reliquary interface PNGs (raid-ui/hud-*.png, reliquary-*.png, wing-tracker.png)**: drawn with the stock cache bitmap fonts, stock interface sprites (rev-242) and stock item icons: stock-derived pixels. Only the 8 original badge sprites ship.
- **raid-ui/supplies/item-*.png**: renders of stock Jagex items (runes, coins, arrows).
- **Interface widget layouts (*-widgets.json)**: TSPS widget lists that mirror real interfaces (CoX 539 / boss HP 303) and name stock sprites and fonts; not a cache binary we authored outright.
- **w4-raid-ui-v5/ui-cache-242**: a stock rev-242 Jagex cache used as the interface harness; 0 entries taken.
- **Valkyrion standalone caches other than the STAGE-4.md one**: superseded scratch packs (same content).
- **Caldera bow (val-v2-caldera-bow-fix, owner Strong)**: no item definition or ids were ever authored (models only); packing it would mean inventing its inventory camera and definition.
- **Scribe's Hall room (room-scribes-hall/kit2) and the Scribe bookcase / cabinet / chair**: never given object definitions or ids (loose .bin files only). The Scribe desk ships inside the furnished Observatory room.
- **Armoury room + furniture, and the later dark-wood / stone Observatory variants**: composed offline from loose .bin files; no object definitions, ids or packed cache exist. (The furnished Observatory room IS included, from the live cache.)
- **Obsidian set v1 (w1-proof-obsidian-set) and Eclipse arsenal v2 (w2-proof-eclipse-arsenal)**: superseded by Obsidian Eclipse Plate v4 / Claymore v4 / Aegis v3 in module 02.
- **Vaelgor (all versions), Kaelith v3-v5, Eclipse warhelm v1/v2, Umbral helms, Meridian quiver, Astrolabe pack, Meridian mace**: owner grade Usable or below (or Rework), or superseded.
- **Meridian warden NPC 16350 and sequences 20004/20005 in research-live/cache-packed**: not verifiable as the owner-graded warden (the Strong warden of 11-27-a was a later build); left out rather than guessed.
- **Zodiac ray (Strong)**: its archive-22 animation was never packed with ids into a cache this exporter can harvest (pack v2 carries archive 22, but no packed Zodiac source exists).
- **Eclipse obelisk v1 (Strong 11-30-i)**: the owner later preferred v3 (11-30-k); v3 is included.
- **Sentinel fight effects second pass (research-effects2/set2)**: never packed into a cache with ids; the packed first pass is included.
- **Older FX copies inside boss-eclipse-sanctum-scene/cache (spot 4170, objects 63171/63172)**: stale files; the graded final/ versions are packed from loose files instead.

## Files

- `manifest.json`: machine-readable catalogue: modules → assets → exact ids per kind, stock references, model bounding boxes, map squares, teleports, every renumbering.
- `pack_into_cache.py` + `_rs2cache.py`: the standalone packer and its tiny cache library (container, reference-table, sector writer, exact config codecs).
- Generated 2026-12-01 from the asset system's final builds; nothing in this folder was copied from a Jagex cache.
