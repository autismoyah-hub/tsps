# Brief: Beyond-Jagex HD Boss (`v2-HD`, static mesh)

> **Method Standard:** `{ROOT}/author-pack/STANDARD-v2.md` (read first alongside `RULES.md` and `TSPS-BUDGET.md`).
> **Reference Recipe:** `{ROOT}/studies/research-hd-beyond-jagex/HD-BOSS-RECIPE.md`.
> **Ironclad Acceptance Rule:** A gate score is not a verdict. Write `gate 4.0/4.0`, never `Strong`, until the owner has graded the renders.

You are building a **Beyond-Jagex HD (`v2-HD`) static boss mesh** ready for Stage 4 Archive 22 rigging (`BRIEF-a22-animation.md`) and TSPS browser-client deployment. Your target boss, concept art, scale, palette, and real Jagex benchmarks (`Sol Heredit`, `Yama`, `Vardorvis`, `Akkha`) are in the task line.

---

## 1. Hard Budgets & Constraints

Numbers marked `†` are provisional pending `TSPS-BUDGET.md` from the TSPS spike; obey the updated values in `TSPS-BUDGET.md` as soon as it lands.

| Parameter | v2.0 Standard | Hard Gate / Notes |
| --- | --- | --- |
| **Target client** | TSPS browser client (`arena_view.exe` is the workbench) | Must look crisp under TSPS gamma (`0.75`) and steeper top-down camera |
| **Triangles per part** | **`9,000–10,500` tris `†`** | Down from 10k–14.5k after `vespera_v3hd.bin` exceeded TSPS's 65,535 B packet cap |
| **Parts** | **`1` part preferred `†`** | `2–3` parts only if `TSPS-BUDGET.md` confirms multi-part TSPS animation |
| **TSPS packet size** | **`<= 60,000` bytes per part** | Check with `tools/tsps_budget.py` (hard gate; reserve 3-bone weight headroom!) |
| **Flat faces (`render_type=1`)** | **`<= 2%` of faces** | Cut gems and crystal prisms ONLY; smooth Gouraud everywhere else |
| **Bevels** | **Real `1.5–3 u` 3D geometry** | On every plate edge, collar, rib, and weapon; NEVER rely on split-vertex creases (`Model::combine` welds them!) |
| **Occlusion** | **128-ray hemisphere Micro-AO** | Cast on the dense (`~60–80k`-tri) kit-welded mesh BEFORE QEM reduction |
| **Palette** | **`2–3` hue families; `4–5` value steps/material** | `ΔL >= 12` between consecutive steps so Gouraud reads forged contrast |
| **Rear read (`rear34`)** | **`<= 22%` of `rear34` area below `L = 14`** | Prevents dark armor/horns/backplates collapsing to near-black mud |
| **Topology & Paint** | `open=0`, `non-manifold=0`, `degenerate=0`, `cleancheck 7/7` | `offhue <= 0.02`, `speckle <= 0.01`, `slivers <= 0.20` (target `<= 0.12`), BVH weapon clip `0` outside grip, byte-exact round-trip, `0 px` packed-vs-loose parity |

---

## 2. Mandatory Source Split — PROVEN `TRELLIS.2-4B` Sculpted Body + CAD Rigid Weapons ONLY!

> [!CAUTION]
> **NEVER build a humanoid boss's armor plates, helm, pauldrons, cuirass, tassets, or greaves out of procedural Blender CAD primitives!** Procedural CAD humanoid armor failed 100% of the time (Sitting `m` 0–3 sweep loss, `Shadowplate v5–v8`, and the aborted Tin-Man LEGO `Malakor` regression). Our **4 owner-graded `Strong` bosses (`Aurelius`, `Khar'zul`, `Malakor P1`, `Malakor P2`) and `Sanguinor v2-HD`** ALL came from **`TRELLIS.2-4B` AI-3D sculpted masters**!

- **`TRELLIS.2-4B` AI-3D Master supplies the ENTIRE sculpted boss body & armor:**
  - Full sculpted humanoid/monster silhouette, helm/horns, pauldrons, cuirass/ribcage, gauntlets, tassets, greaves/boots, wings, cape, and drapery (`ray-escape` inner-wall strip → `membrane.py` → feature-weighted seam-locked `crispqem.py` → targeted gentle Taubin/crease-locked smoothing ONLY on noisy areas, preserving sculpted bevels and silhouette!).
  - Push higher definition by preserving **`~8,000–9,200` crisp sculpted tris** from the raw `TRELLIS.2-4B` master (up from `~5,000` in v1 — staying cleanly inside the `<= 10,100` tri / `<= 60,000 B` TSPS single-part cap!), baking **128-ray hemisphere Micro-AO**, and refining multi-material RS2 HSL value steps!
- **Headless Blender 5.2 CAD supplies ONLY rigid standalone accessories (optional kit-upgrades):**
  - Standalone rigid **weapons** (`halberd`, `scepter`, `spear`, `sword`, `shield` — built via the adopted `War-Scythe v5-HD` welded-relief method!), **cut geometric gems/crystals** (`render_type=1`, `<= 2%`), and **floating geometric halos** (e.g. Malakor Phase II's 4-point Zarosian Cross-Halo).
  - **NEVER** replace the boss's sculpted `TRELLIS.2` torso, helmet, pauldrons, arms, or legs with procedural CAD cylinders or boxes!

---

## 3. Articulation Designed In at Stage 3 (NO Black Ball Spheres!)

Do **not** ship a boolean-fused statue and expect Stage 4 to chop joints apart with crude spheres.

1. **Design clean armor-plate boundaries at Stage 3** across shoulders, elbows, wrists, waist lames, hips/tassets, knees, ankles, and neck so rigid plates can cleanly belong to single bones in Stage 4 without bridging two joints.
2. **Model recessed under-armour gousset fillers** (shaped and toned as dark chainmail, ribbed leather, or overlapped Gothic under-lames matching the boss's palette) tucked neatly behind overlapping plates.
3. **FORBIDDEN:** Exposed black ball spheres at elbows/shoulders, or floating disconnected plate fragments at rest.
4. **Rest-pose visual check:** Zero visible gaps, slits, or floating pieces from `front34`, `rear34`, and `profile` renders before handing off to Stage 4.

---

## 4. Eight-Stage Headless Pipeline (Deterministic `reproduce.py`)

Run Blender 5.2.2 LTS (`"{BLENDER}" --background --python ...`) and Python (`{PYTHON} -I -B`). Record exact versions.

1. **Stage 1 — Watertight Dense Extraction:** Extract closed organic shell from `TRELLIS.2-4B` `.glb`, strip stray dust (`shells=1, open=0, nonmanifold=0`).
2. **Stage 2 — Blender 5.2 CAD Hard-Surface & Weapon Kit:** Parametric beveled plates, pauldrons, crown, collar, weapon(s), and cut gems (`0` open, `0` non-manifold).
3. **Stage 3 — Organic Polish & Articulation Prep:** Mirror-symmetrize face/skull, Taubin-smooth organic zones, sculpt broad pleats, build gousset fillers & plate seam clearances, untwist hero stance.
   - **STOP — Two-Teacher Stage 2/3 Look:** Render Blender clay + first-paint previews (`front34`, `rear34`, `profile`) for Companion Teacher review of the hard-surface CAD list and rear values BEFORE proceeding.
4. **Stage 4 — Exact Manifold Boolean Kit-Weld:** Excavate cavities (`DIFFERENCE`), weld CAD hero geometry (`UNION`), preserve `cad_mat`/`cad_flat` tags, verify `open=0, nonmanifold=0`.
5. **Stage 5 — 128-Ray Micro-AO & Forged RS2 HSL Ramps:** Bake 128-ray Fibonacci-hemisphere AO + convexity + directional OSRS light `[-30, -50, -30]` on the dense mesh; map into `2–3` hue families with `4–5` steps (`ΔL >= 12`); lift dark rear/dorsal bevels so `rear34` stays `<= 22%` below `L = 14`; MRF smooth (`speckle <= 0.005`).
6. **Stage 6 — Feature-Weighted Seam-Locked QEM + Anti-Sliver Flips:** Reduce to `9,000–10,500` tris `†` with composite label `L_QEM = mat * 16 + tone * 2 + flat` (high weight `2.5–4.5×` on face, crown, chest, filigree, hands); assert `stalled == False`; run interior same-label Delaunay edge flips to push `slivers <= 0.20` (target `<= 0.12`).
7. **Stage 7 — High-Poly Cleanup, BVH Clip Gate, Snap & TSPS Budget Check:**
   - Remove isolated tone islands (`<= 8` faces, never touching eyes/glow/gems).
   - Run 8–10 gentle crease-locked (`> 45°`) interior tangential Laplacian passes (`α = 0.35`) to flatten quantization ripples.
   - Mount CAD weapon(s), assert `0` BVH tri-tri clips outside grip, integer-snap + `fix_degenerate` (`degenerate=0`), spatially sort verts/faces (`ilen < 65,535 B`), verify byte-exact round-trip, `cleancheck 7/7`, and **`tools/tsps_budget.py <= 60,000 B`**.
8. **Stage 8 — Native `1280×840` `arena_view.exe` Verification & `0 px` Parity:**
   - Pack into a private rev-239 cache copy; verify `0 px` packed-vs-loose parity (`loc` vs `floc`, never sequence-less `fspot`).
   - Render native `1280×840` head-to-head board beside real Jagex benchmarks + standard 5-tile blind-gate `views/` (`front34`, `rear34`, `profile`, `head600`, `gameplay1x`, `info.json`). Visually inspect EVERY PNG before reporting.

---

## 5. Gate Protocol & Report

1. **Automated gates:** All rows in §1 MUST be green (including `tools/tsps_budget.py` and `rear34` value floor).
2. **Fresh blind gate:** Zero-context reviewer beside real Jagex bosses; below `gate 3.5/3.5` returns for rework.
3. **Two-Teacher rule:** If either Teacher would not show it, it is not shown. Two strikes on the same method triggers redesign.
4. **Report (`REPORT.md`):** State exact scripts, Blender/Python versions, triangle/vertex/packet counts, every check result (including `tsps_budget.py` and `rear34` dark-area %), what was NOT checked, and candid remaining flaws worse than the real references. NEVER claim `Strong` or accepted.
