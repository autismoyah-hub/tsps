# Brief: Beyond-Jagex HD Weapon (Adopted Scythe Method)

> **Method Standard:** `{ROOT}/author-pack/STANDARD-v2.md` (read first alongside `RULES.md` and `TSPS-BUDGET.md`).
> **Proven Reference Implementation:** `{ROOT}/studies/research-hd-wearables/build_warscythe_v5hd.py` + rigid-body utilities in `hd_craft.py`.
> **Quality Gate:** `{ROOT}/studies/research-hd-wearables/WEARABLES-GATE.md` (with the v2.0 triangle ceiling correction below!).
> **Armour Quarantine:** Custom player armour is STOPPED and EXCLUDED from Raids IV v2. Do **NOT** copy or reference `build_shadowplate_v*.py`.
> **Ironclad Acceptance Rule:** A gate score is not a verdict. Write `gate 4.0/4.0`, never `Strong`, until the owner has graded the renders.

You are building an endgame **Beyond-Jagex HD weapon** using the owner-adopted **Scythe Method** (validated on `Senntisten War-Scythe v5-HD`, 2026-12-01). Your weapon concept, class, real benchmarks (`Scythe of Vitur`, `Tumeken's Shadow`, `Soulreaper Axe`), and TSPS item target are in the task line.

---

## 1. Hard Budgets & Method Standard (§2.3)

| Parameter | v2.0 Standard | Hard Gate / Why |
| --- | --- | --- |
| **Construction** | **Single-skin welded manifold relief** | Extrude relief/trim/collars/inlays OUT OF the skin (`add_loft_grid` + `extrude_relief` or continuous ring profiles). **NEVER floating shells or coplanar overlays** — makes painter-sort Z-fighting mathematically impossible |
| **Triangles** | **`<= 3,200` tris (CEILING, not a floor!)** | Do **NOT** pad triangle density to hit an artificial floor (`WEARABLES-GATE.md` density floor is superseded for v2 weapons). Spend tris on silhouette, double bevels, fullers, and crisp relief |
| **TSPS packet size** | **`<= 60,000` bytes** | Verify every `.bin` (`male`, `female`, `ground`) via `tools/tsps_budget.py` (`War-Scythe v5-HD` is `4,412 B`) |
| **Flat faces (`render_type=1`)** | **`<= 5%` of faces** | Cut crystal gems, star runes, or razor crest facets ONLY |
| **Micro-AO** | **Quad-coherent isotropic ray-cast AO** | `hd_craft.triangulate_and_bake` groups both triangles of each pre-triangulation quad (`qid`) so they share AO & perimeter curvature — **zero diagonal checkerboard shading** |
| **Metal palette** | **Cool slate `H = 42, S = 0` (`L_span >= 34`)** | Ladder: deep crevice (`L=12–15`) -> dark obsidian/gunmetal (`L=20–27`) -> lit steel (`L=39`) -> bevel glint (`L=51–64`). NEVER `H=0, S=0` (draws brown clay in RS2!). Near-black mud (`L <= 14`) `<= 22%` area |
| **Blade craft** | **Double-beveled edge + visible fuller/spine** | Sculpted 3D cutting taper and recessed fuller (`conc>=25° >= 11%`, `conc>=35° >= 6%`, `bevel_strip_3u >= 0.20`), never a flat cardboard cutout |
| **Haft & Proportions** | **2H length `220–280 u`; staff head `>= 45%` of Tumeken's Shadow** | Organic subtle taper/curve, integral ferrules, sculpted grip wrap, worthy pommel (never a straight broomstick!). `y_max <= -3 u` in stance (zero ground clip) |
| **Draw priority** | **`10` uniform** | Single priority across the entire weapon so depth-sort stays clean inside the player figure |
| **Motion & Clips** | **`0` coplanar overlaps; `0` non-grip BVH crossings** | Verify across Stand (`808`), Walk (`819`), Run (`824`), and Combat attack animations on BOTH Male and Female figures; `max_edge_strain <= 1.02×` (rigid weapon) |
| **36×32 Bank Icon** | **`0` semi-transparent px; `>= 82%` diagonal span** | Clean 1-px black outline + `#333333` shadow, `>= 1 px` margin, every key colour feature `>= 2` icon pixels wide (survives TSPS icon rasterization!) |

---

## 2. Adopted Scythe Workflow (Headless Blender 5.2)

Follow `build_warscythe_v5hd.py` and the rigid-body helpers of `hd_craft.py` (`make_bm`, `add_loft`, `add_loft_grid`, `extrude_relief`, `add_faceted_gem`, `triangulate_and_bake`, `quantize_safe`, `save_blend`):

1. **Study Concept + Benchmarks First (`design.md`):**
   - Measure real weapons of the exact same class (`Scythe of Vitur` `22325`, `Tumeken's Shadow` `27275`, `Soulreaper Axe`, etc.) in worn and inventory space (`tools/real_dump.py`, `tools/figure.py`).
   - Record target bbox, head-to-haft ratio (for staves/scepters: head width MUST be `>= 45%` of Tumeken's Shadow's `54×156×263`!), grip center, held angle, and every iconic concept motif that MUST be real 3D geometry.
2. **Build One Welded Master Shell (`build_<weapon>_v5hd.py`):**
   - Author the haft, ferrules, leather grip wrap, collar hub, emblem/cross, blades/head, and pommel as continuous welded loft rings or single-skin extruded reliefs (`0` open edges, `0` non-manifold edges, `0` overlapping base faces underneath raised trim).
   - Assign explicit material roles (`steel`, `dark_steel`, `silver_edge`, `gold`, `plum`, `leather`, `energy_*`) and bevel/crevice boost tags (`-2..+3`).
   - Bake quad-coherent isotropic ray-cast micro-AO (`ao_samples >= 28`), quantize cleanly (`quantize_safe`, `0` degenerate faces), and export:
     - `<weapon>-master.bin`
     - `male-<weapon>.bin` and `female-<weapon>.bin` (verify `y_max <= -3 u`, right-hand grip skin label, M/F offset alignment)
     - `ground-<weapon>.bin` (laid flat at 45° matched to real ground drop footprint)
     - `<weapon>.blend` + `build-report.json`.
3. **Run Automated Hard Gates + TSPS Check:**
   - Byte-exact RS2 round-trip (`open=0, non-manifold=0, zero_area=0, winding=0`).
   - `WEARABLES-GATE.md` §1 technical metrics (treating triangle count as a `<= 3,200` **ceiling**, NOT a floor; gating strictly on relief `bevel_strip_3u`, `conc>=25°/35°`, contrast `L_span >= 34`, rendered `L*` span `>= 38`, near-black mud `<= 22%`, BVH `0` non-grip crossings across M/F Stand/Walk/Run/Attack, and `36×32` icon metrics).
   - `tools/tsps_budget.py <= 60,000 B` on every exported `.bin`.
4. **Render Native Proof Boards & Visually Inspect:**
   - Close-up `>= 400 px` (Front, Rear, Side, Head Detail), `1×` gameplay worn on M & F beside Torva/Oathplate + real benchmark weapons (`Vitur` / `Shadow` / `Soulreaper`), combat animation frames, ground drop, and `36×32` bank-grid icon sheet.
   - Verify all 8 Kill-Switches in `WEARABLES-GATE.md` §2 (anti-HD nostalgia is forbidden!).

---

## 3. Gate Protocol & Report

1. **Automated gates:** All technical floors in §1 + `tools/tsps_budget.py` green.
2. **Fresh blind gate (`WEARABLES-GATE.md`):** Minimum **`gate 4.0/4.0` AND `Fashionscape: Yes`**.
3. **Two-Teacher rule + Owner Verdict:** Remember `WEARABLES-GATE.md` has limited out-of-sample owner calibration. Both Teachers must approve showing it, and **an explicit owner verdict** (including a TSPS in-client worn + attack + icon check once integrated via `custom-items.json`) is required before the weapon enters the raid loot table or Reliquary chest UI.
4. **Report (`REPORT.md`):** Paths to scripts, `.blend`, `.bin`s, native boards, icon PNG, every measured metric (`tris`, `flat%`, `bevel_strip_3u`, `conc>=25°/35°`, `L_span`, `L*` span, `tsps_budget` bytes, BVH clips, icon span), what was NOT checked, and candid flaws worse than `Vitur`/`Shadow`. NEVER claim `Strong` or accepted.
