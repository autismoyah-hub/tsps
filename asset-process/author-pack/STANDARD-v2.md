# Method Standard v2.0 (`STANDARD-v2.md`)

**Status:** Raids IV v2 canonical production standard (aligned by Neon Teacher & Companion Teacher Fable 5.2, 2026-12-01).
**Scope:** Beyond-Jagex HD static bosses (`v2-HD`), Archive 22 boss animation (`A22`), adopted-method HD weapons, HD raid rooms/connected world, TSPS browser-client integration, and Two-Teacher quality stops.
**Quarantine:** Custom player armour (`Shadowplate v5–v8`) was stopped by the owner on 2026-12-01 (*[quoted words withheld]*) and is **excluded** from Raids IV v2. Do NOT copy `build_shadowplate_v*.py` into `author-pack/`.

> [!IMPORTANT]
> **Ironclad Acceptance Rule:** **A gate score is not a verdict. Write `gate 4.0/4.0`, never `Strong`, until the owner has graded it.** Passing automated scripts or a blind gate means an asset is ready to show, not accepted.

> [!NOTE]
> **LOCKED (2026-12-01):** All TSPS numbers below are empirically verified from the Step 0 TSPS spike ([TSPS-BUDGET.md](TSPS-BUDGET.md), `tools/tsps_budget.py`).

---

## 2.1 Bosses (static, `v2-HD`) — Brief: `BRIEF-hd-boss.md`

```text
Target client      TSPS browser client; arena_view.exe is the workbench
Triangles          <= 10,100 per boss (safe line; hard refusal at 11,162 tris / 65,535 B)
Parts              EXACTLY 1 part for anything animated (multi-part NPCs stay frozen on TSPS!)
TSPS packet        <= 60,000 bytes by tools/tsps_budget.py   (hard gate)
Source split       PROVEN TRELLIS.2-4B AI-3D MASTER (ray-escape + membrane + seam-locked crispqem):
                   ENTIRE sculpted boss body, anatomy, armor silhouette, helm, pauldrons, cuirass,
                   cloth & drapery (the exact pipeline that earned 4 Strong bosses in Sitting o!).
                   Blender 5.2 CAD ONLY for rigid standalone weapons (halberd/scepter/spear/shield),
                   floating geometric halos, and cut crystal gems (NEVER procedural LEGO body armor!).
Articulation       cleanly cut from the sculpted TRELLIS.2 mesh along natural armor seams with
                   recessed dark under-armour goussets; NO exposed black ball spheres; zero gap at rest
Bevels             real 1.5-3 u geometry on every plate edge; no reliance on split verts
Flat faces         cut gems and crystals only, <= 2% of faces
Occlusion          128-ray hemisphere Micro-AO on dense kit-welded mesh before QEM reduction
Palette            2-3 hue families; 4-5 value steps per material; dL >= 12 between steps
Rear read          no material below L 14 on more than 22% of rear34 rendered area
Checks             open 0, non-manifold 0, degenerate 0, cleancheck 7/7,
                   offhue <= 0.02, speckle <= 0.01, slivers <= 0.20 (target <= 0.12),
                   BVH weapon clip 0 outside grip, byte-exact round trip, packed-vs-loose 0 px
```

---

## 2.2 Boss Animation (`A22`) — Brief: `BRIEF-a22-animation.md`

```text
Rig                45-60 bones: spine 4, neck, head, jaw, clavicles, arms, 2-bone mitt hands,
                   legs, toes, weapon, off-hand IK target, cloth chains 4+, plus one bone
                   per secondary plate (tassets, pauldrons, crest)
Weights            sum exact 255 (tools/a22lib.py); rigid plates single-bone; cloth 2-4 bone ramps
Sequences          idle, walk, melee, special A, special B (mechanic telegraph), death
                   -- one per attack called by the encounter script, not a fixed five
stretchcheck       tools/stretchcheck.py (hard gate):
                   rigid edges 1.0000x (0 above 1.02x); soft edges 0 above 1.20x;
                   inverted/collapsed faces 0; foot slip 0.000 u; min_y >= 0;
                   BVH weapon-vs-body crossings 0 outside the grip
Motion gate        tools/motiondelta.py (empirically calibrated 2026-12-01 on Sol Heredit,
                   Yama, Vardorvis vs Old Stage 4 & first-gen A22; authoritative --cache mode):
                   - idle_vs_apex_iou       <= 0.48 (target <= 0.40)
                   - idle_vs_windup_iou     <= 0.48 specials / <= 0.52 autos, within <= 60 ticks (1.2 s)
                   - attack_pair_iou        <= 0.47 between every pair of distinct attacks (target <= 0.40)
                   - weapon_tip_travel      >= 2.80x boss standing height H (target >= 3.20 H)
                   - body_disp_ratio        >= 0.15x H whole-body centroid commitment (no arms-only wiggles!)
                   - anticipation_frames    >= 6 client ticks (20 ms) active coil/lift & coil_depth >= 0.08 H
                   - hit_stop_frames        >= 2 client ticks (<= 5% peak vel near impact before recovery)
                   - death_sprawl_ratio     >= 1.95x (target >= 2.50x), end_H <= 40%, loop_frames == 1
                                            (alpha-dissolve deaths detected separately; still require loop == 1)
Two hands          any polearm or great weapon: left hand IK-locked to the haft through
                   windup, strike and follow-through; diagonal or overhead arc, NEVER level at waist
Telegraph rule     every special's windup must break silhouette cleanly within 2 game ticks (1.2 s =
                   60 client ticks) from the gameplay judging camera
Showcase           native 1280x840 H.264 (.mp4) + lossless VP8L (.webp) from arena_view.exe at 1.0x
                   real speed beside one real A22 boss; plus one TSPS vision_clip once integrated
```

*Calibration record:* `{ROOT}/builds/raid-senntisten-v2/motiondelta-calibration/CALIBRATION.md`.

---

## 2.3 Weapons (Adopted Scythe Method) — Brief: `BRIEF-hd-weapon.md`

```text
Source method      build_warscythe_v5hd.py + rigid-body helpers in hd_craft.py ONLY
                   (NEVER build_shadowplate_v*.py)
Construction       one welded skin; relief extruded from the surface, never a floating shell
Flat faces         <= 5% (cut crystal gems / star inlays only)
Occlusion          quad-coherent ray-cast Micro-AO so both triangles of each quad share tone
Metal              cool slate H=42, S=0; dark crevice -> gunmetal -> bevel glint, L span >= 34
Blade              double bevel, visible fuller or spine
Proportions        2H length 220-280 u; staff head width >= 45% of Tumeken's Shadow's;
                   y_max <= -3 u (nothing below ground plane in stance)
Priority           10 uniform
Triangles          <= 3,200 (CEILING, not a density floor -- gate on relief & contrast!)
TSPS packet        <= 60,000 bytes by tools/tsps_budget.py
Checks             0 coplanar overlaps, 0 non-grip BVH crossings in stand/walk/run/attack (M & F),
                   36x32 icon: 0 semi-transparent px, >= 82% diagonal span, features >= 2 icon px wide
Gate               WEARABLES-GATE.md >= gate 4.0/4.0 + Fashionscape Yes, AND an owner verdict
                   before entering the loot table or Reliquary chest UI
```

---

## 2.4 Rooms and the Connected World — Brief: `BRIEF-hd-room.md`

```text
Order              boss first; room built around that boss's full animation envelope
Size               combat floor >= 15x15 clear; room >= 24x24 tiles
Floor              >= 3 slab sizes, broken courses, >= 8% cracked/sunk/replaced as 3D geometry;
                   1 carved border band; recessed channels >= 12 u deep with beveled lip & dark bed
Walls              >= 4 depth layers per bay (plinth, field, pilaster/niche, cornice);
                   no straight bare wall run > 5 tiles (ROOMS.md D4)
Props              >= 3 prop families at 3 scales; nothing identical > 4 times in view
Edge               continuous outer skirt of rock/lower architecture; zero cameras show void edge
Light              one ray-cast bake per room, CORRIDORS INCLUDED (AO + shadow-tested key lights)
Clearance          0 boss-vs-prop triangle intersections over every frame of every sequence,
                   boss in place; stair actors within <= 2 u of stair treads
Collision          every solid prop blocks; walkable graph is 1 connected component
TSPS chunking      merged into tile-aligned chunk models <= 8x8 tiles, <= 9,500 tris/chunk,
                   each <= 60,000 B packet (tools/tsps_budget.py --room); target <= 40 models
                   and <= 40 loc IDs per room, <= 750,000 packet bytes/room, <= 250 total for
                   the whole raid on verified-free osrs-242 squares x 22-24, y 24-25 (5656-6169)
```

---

## 2.5 TSPS Platform Facts (Measured in TSPS Source)

Consult **`TSPS-BUDGET.md`** for spike-measured limits. Current verified platform rules:

| Resource / Channel | TSPS Rule | Source |
| --- | --- | --- |
| Custom model IDs | `1,000,000+` | `Assets.CacheEditor.cjs:26` |
| Model size & packet cap | raw `<= 1 MiB`, deflated base64 JSON packet `<= 65,535 B` (author gate `<= 60,000 B`) | `Assets.CacheEditor.cjs:208,218` |
| Overlay NPC / loc / item IDs | `max(50,000, cache_count) .. 65,534` (Rust `< 16384` does NOT apply to TSPS!) | `Document.CacheEditor.cjs:91` |
| Custom loc ID headroom | Only `~2,214` free globally on rev-242 (`63,320` stock locs) | `notes/demo/DEMO.md:46` |
| Custom seq / spotanim IDs | `50,000 .. 65,534` | `Assets.CacheEditor.cjs:30-31` |
| Skeletal (A22) custom anims | **Route 2 Live on `content/raids-iv-senntisten`** (`10.2x` smaller on the wire vs sampled: `319 KB` vs `3.26 MB` for 5 seqs!). **Pilot Rule #3:** EVERY skeletal role MUST be proven against idle on a real TSPS client screencast (frame-to-frame delta alone is fooled by busy idle!). Route 1 sampled fallback stays available (`<= 24,000` verts, `<= 48` chunks). | `CustomAnimationFiles.cjs`; `STEP1-PILOT-TWO-TEACHER-REVIEW.md` |
| Room coordinates & camera | **Pilot Rules #1 & #2:** Rooms MUST build on exact raid-plan world tiles (`world = canvas + (1479, 1536)`) and plan terrain height, export landmark world tiles, and keep **ZERO roofs/beams/tall south occluders over walkable player tiles** (verified in TSPS top-down & low-pitch camera). | `STEP1-PILOT-TWO-TEACHER-REVIEW.md` |
| Delivery | All custom models & sampled anims sent to every player at login | `ItemDefinitionLoader.plugin.js:507-515` |
| Map regions | `api.replaceMapRegionData(region, terrain, locs)`, `<= 65,533 B`/region | `Scene.BirthdayAnniversary.js:109` |
| Visual parity | TSPS gamma `0.75` vs `arena_view` `0.80` (~2 L* lighter), steeper downward camera -> capture TSPS `vision_screenshot` / `vision_clip` for sittings | `RULES.md` |

---

## 2.6 Two-Teacher Gate Protocol (Mandatory Stops on Every Asset)

Every Raids IV v2 asset passes these six stops in order:

1. **Brief Check (Companion Teacher):** Reference attached, v2.0 budget table present (`TSPS-BUDGET.md` values), any method departures explicitly named.
2. **Stage 2/3 Look (Companion Teacher, on clay + first paint):** Hard-surface CAD split honoured? `rear34` value floor and silhouette read? Articulation/skirt clean? One round of written notes; a second repeat failure escalates to both Teachers.
3. **Automated Hard Gates (Author):** Every applicable tool (`cleancheck`, `tsps_budget.py`, `stretchcheck.py`, `motiondelta.py`, BVH clip, `WEARABLES-GATE` §1, collision/chunk check). **Any red stops the asset.**
4. **Fresh Blind Gate (zero-context reviewer beside real Jagex assets):** Below `gate 3.5/3.5` (`gate 4.0/4.0` + Fashionscape Yes for weapons) returns for rework. Always report as `gate X/4.0`, never `Strong`.
5. **Teacher Disagreement Rule:** Both Teachers review independently; **if either Teacher would not show it, it is not shown.** No averaging. Two strikes on one asset with the same method stops it for redesign.
6. **Owner Sitting:** Both Teachers lock predictions separately before showing the owner. Include at least one real TSPS browser capture (`vision_screenshot` / `vision_clip`) beside `arena_view.exe` renders. **Only the owner's recorded verdict is acceptance.**

---

## 2.7 Shared Tooling (`{ROOT}/tools/`)

- `tools/a22lib.py` — Rev-239 Archive 22 Maya weighted skeletal codec, exact Euler math, Hermite curve encoder, and cache packer.
- `tools/stretchcheck.py` — Edge-strain & face-integrity hard gate (classic + Archive 22).
- `tools/motiondelta.py` — Empirically calibrated Motion Readability Gate (native `arena_view.exe` authoritative mode + fast 3D-projection iteration mode).
- `tools/tsps_budget.py` — Exact TSPS packet-byte calculator (landing with `TSPS-BUDGET.md` from the TSPS spike).
