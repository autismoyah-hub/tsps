# Brief: Beyond-Jagex HD Raid Room & Connected World (`v2-HD`)

> **Method Standard:** `{ROOT}/author-pack/STANDARD-v2.md` (read first alongside `RULES.md`, `ROOMS.md`, and `TSPS-BUDGET.md`).
> **Ironclad Acceptance Rule:** A gate score is not a verdict. Write `gate 4.0/4.0`, never `Strong`, until the owner has graded the renders.

You are building a **Beyond-Jagex HD raid room** (or connected multi-room raid space) that out-crafts modern OSRS raid arenas while fitting strictly inside the **TSPS browser-client model & loc-ID budget**. Your room brief, encounter layout, boss reference, palette, and map-square coordinates are in the task line.

---

## 1. Hard Architectural & TSPS Budgets (§2.4)

Numbers marked `†` are provisional pending `TSPS-BUDGET.md` from the TSPS spike; obey the measured values in `TSPS-BUDGET.md` once it lands.

| Parameter | v2.0 Standard | Hard Gate / Closes v1 Failure |
| --- | --- | --- |
| **Build order** | **Boss first** | Never lay out a room before its boss's full animation envelope (idle, walk, attacks, death sprawl) is known |
| **Room size** | **Combat floor `>= 15×15` clear; total room `>= 24×24` tiles** | Spacious raid readability from gameplay camera; room for encounter mechanics |
| **Floor craft** | **`>= 3` slab sizes, broken courses, `>= 8%` cracked/sunk/replaced as 3D geometry** | Plus `1` carved border band and recessed floor channels **`>= 12 u` deep** with beveled lips and darker beds (eliminates plain giant grid slabs!) |
| **Wall depth** | **`>= 4` depth layers per bay** (plinth, field, pilaster/niche, cornice) | No straight bare wall run `> 5` tiles without a break (`ROOMS.md` D4); give apses/portals genuine recessed depth |
| **Props** | **`>= 3` prop families at `3` scales** (hero, mid-height, clutter) | Nothing identical repeated `> 4` times in view; add mid-height architecture bridging floor to perimeter walls |
| **Outer skirt** | **Continuous organic outer skirt of tapered rock or lower architecture** | **ZERO cameras in the sitting may show floor meeting black void** (avoid repetitive orthogonal grey cubes that read like Lego blocks) |
| **Open-top camera law (Pilot Rule #2 + Step 3 Rule #2)** | **ZERO roof slabs, overhead beams, AND no wall taller than a player's shoulder (`<= 140 u`) on the south side of walkable floor (or cut away cleanly)** | Real OSRS / TSPS cameras MUST see players clearly in EVERY walkable room (including reward vaults) not only top-down, but ALSO at **low gameplay pitch `130` and `220`**! |
| **Exact Raid-Plan World Coords (Pilot Rule #1 + Step 3 Rule #1)** | **Build directly on raid-plan world tiles & terrain height (`world = canvas + (1479, 1536)`) and ship `manifest 2.1`** | Zero shift required (`shift = 0/0/0`); export `initialPlacementsWorld`, `placementsByRegion`, `terrain.byRegion`, and exact world landmark tiles so `install_senntisten.mjs` requires zero hand-copying. |
| **Floor contrast, shimmer & cracks (Step 3 Rule #4)** | **Quiet gameplay floor readability; ZERO thin ink-line cracks on flat slabs unless they survive close-up** | Avoid high-contrast dense mortar grids that shimmer at TSPS overview distance and avoid thin dark 2D-looking diagonal scratches across flat slabs that read like mesh faults up close; use sculpted 3D bevels/steps/sunk slabs instead. |
| **Baked lighting** | **One ray-cast bake per room — CORRIDORS INCLUDED** | Hemisphere AO + shadow-tested key lights baked into 4–5 step RS2 HSL stone/metal ramps (`ΔL >= 12`; keep dark stone bevel catchlights `L = 30–44` so rooms never read as flat charcoal). v1 corridors were unbaked flat colour — forbidden in v2 |
| **Boss & actor clearance** | **`0` boss-vs-prop triangle intersections** over every frame of every sequence | Boss placed in-arena; **stair actors within `<= 2 u` of treads** (v1 floated 4–5 u off treads!) |
| **Collision & Graph** | **Every solid prop blocks; walkable graph = 1 connected component** | Verified programmatically across the room and connecting corridors |
| **TSPS chunk merging `†`** | **Tile-aligned chunks `<= 8×8` tiles, each `<= 60,000 B` packet** | Target **`<= 40` models and `<= 40` loc IDs per room**, **`<= 250` total for the whole raid** (`†`). v1's 1,855 models cannot ship at login and rev-242 only has `~2,214` free custom loc IDs globally! |

---

## 2. How to Hit Both Beyond-Jagex Craft AND TSPS Chunk Budget

The key architectural change in v2.0 is **baked-light chunk merging**:
- In v1, baking per-tile lighting made every floor/wall placement a unique `.bin`, exploding one room to `700+` models and the whole raid to `1,855` models (which TSPS sends one packet per model to every player at login!).
- In v2:
  1. **Design & assemble the complete room in headless Blender 5.2** (floor courses, cracked/sunk slabs, beveled channels, 4-layer walls, mid-height props, hero focal wall/altar/portal, outer cliff/architecture skirt, and connecting corridor bays).
  2. **Bake ray-cast hemisphere AO + shadow-tested key lights** across the ENTIRE assembled room + corridor geometry (keeping dark marble/obsidian bevels readable at `L = 30–44`, never crushed black or chalky white beside real OSRS stonework).
  3. **Partition & merge baked static geometry into tile-aligned chunks of at most `8×8` tiles** (`<= 1,024 u` span, bounding diameter `< 4,500 u`, keeping each chunk `<= 60,000` bytes via `tools/tsps_budget.py`!).
  4. **Keep interactive/swappable elements separate** (boss arena doors, Nexus seals, Phase II collapsing floor ring tiles, clickable chests/pillars/conduit plates) as dedicated overlay `loc`s (`63,500+` on TSPS, one definitions source per room so the source fits one packet).
  5. **Keep furniture/furnishing discipline** from `ROOMS.md` (grouping, focal anchor facing entry, corners anchored, no aimless clutter).

---

## 3. Mandatory Verification & Native Renders

1. **Automated Checks (all must pass before visual review):**
   - Every chunk & prop `.bin`: `open=0` (undersides resting on ground may stay open where unseen per `RULES.md`), `non-manifold=0`, `degenerate=0`, byte-exact RS2 round-trip, and **`tools/tsps_budget.py <= 60,000 B`**.
   - Model count `<= 40` and loc ID count `<= 40` per room (`<= 250` whole raid `†`).
   - Boss-in-place BVH check: **`0` boss-vs-prop triangle intersections** across EVERY frame of EVERY sequence (`idle`, `walk`, `melee`, `special A/B`, `death`).
   - Stair height-map alignment: actor feet within `<= 2 u` of every stair tread.
   - Walkable collision audit: every solid prop blocks; single connected walkable component from entry portal to exit/reliquary.
   - Free map-square verification against the rev-242 cache (`osrs-242_2026-11-03`) for connected-world builds.
2. **Native Renders (`arena_view.exe` + TSPS `vision_screenshot`):**
   - True native `1280×840` renders (zero upscaling): Overview (showing zero void edges), Gameplay 1× with boss + Torva player for scale, Hero focal wall/portal close-up, Floor-slab & channel detail close-up, and Corridor/stair transition.
   - Visually inspect EVERY PNG with `read_file` before reporting; compare stone/ambient values directly beside real OSRS raid rooms (ToB / ToA / Fortis Colosseum).

---

## 4. Gate Protocol & Report

1. **Stage 2/3 Look:** Companion Teacher checks massing, slab/wall depth layers, outer skirt, and chunk count BEFORE final lighting & polish.
2. **Automated gates:** All checks in §1 & §3 green.
3. **Fresh blind gate:** Zero-context reviewer beside real OSRS raid rooms; below `gate 3.5/3.5` returns for rework.
4. **Two-Teacher rule:** If either Teacher would not show it, it is not shown. Two strikes triggers redesign.
5. **Report (`REPORT.md`):** Scripts, Blender/Python versions, chunk count, loc-ID count, max TSPS packet bytes (`tsps_budget.py`), floor/wall/prop counts, boss-clearance and stair-tread measurements, collision graph status, native board paths, what was NOT checked, and candid flaws worse than real Jagex rooms. NEVER claim `Strong` or accepted.
