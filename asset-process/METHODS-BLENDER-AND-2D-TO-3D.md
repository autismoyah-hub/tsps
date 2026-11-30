# Authoring Methods: Pure-Blender vs. 2D-to-3D AI-Assisted OSRS Pipeline

This guide documents both end-to-end production methods used in this system, when to choose each one, the exact tools and gates at every stage, and what has been proven vs. falsified.

> **Core rule:** The owner's judgment of native classic-client renders (shown beside real game assets at matching scale) is the **only** acceptance. Automated checkers and blind visual judges are filters that catch broken or below-bar work before it costs a review sitting; they never declare an asset accepted.

---

## 1. Choosing the Right Track

| Asset Class | Recommended Method | Empirical Status |
|---|---|---|
| **Furniture, props, wall/floor decor, rooms** | **Pure-Blender** (4-stage craft workflow) | Proven (`Strong` in blind & open sittings) |
| **Scenery, raid architecture, interactive objects** | **Pure-Blender** (`studies/research-environments-craft/`, `research-w2a-vfx-scenery-organic/`) | Proven (`Strong` / `Close`) |
| **Weapons, bows, staves, shields** | **Pure-Blender** (`studies/research-weapons-craft/`, `research-r5-weapons-deep/`, `research-w3b-crisp-metallic-finish/`) | Proven (`Strong` on bows/melee; metallic bevel polish active) |
| **Player armour sets, helms, capes, soft gear** | **Pure-Blender** (`studies/research-armour-craft/`, `research-r3-armour-anatomy/`, `research-w1b-armour-sets/`) | Proven on single pieces (`Strong`); full sets at `Close` (metallic finish & helm fidelity active) |
| **Boss VFX, projectiles, floor telegraphs** | **Pure-Blender** (`studies/research-r4-boss-vfx-craft/`, `research-w2a-vfx-scenery-organic/`) | Proven (`Strong` / `Close`) |
| **Interfaces & HUDs** | **Pure-Blender / Scripted UI** (`studies/research-interfaces-craft/osrs_ui.py`, `uicheck.py`) | Proven (`Strong` + 0-diff-pixel blind rebuild proof) |
| **Boss Pets (1×1 scaled raid pets)** | **Full-mesh boss scale-down** (`studies/research-w2b-weapons-humanoids-npcs/`) | Proven (`Strong`) |
| **Original Bosses & Complex Sculpted Creatures** | **2D-to-3D AI-Assisted Hybrid** (`TRELLIS.2` sculpt → zero-voxel seam-locked OSRS retopo & paint) + **Stage 4 Blender skeletal animation** | **Geometry preferred 3–0 over pure-Blender**; seam-locked crisp OSRS paint (`studies/research-p1-crisp-ai3d-paint/`) under active polish & blind-gate verification |

---

## 2. Track A — Pure-Blender Authoring Method (4-Stage Staged Workflow)

Use Pure-Blender whenever clean architectural planes, exact equipment slot clearances, player-body skinning, UI sprites, or crisp mechanical/weapon silhouettes matter most. Every model is generated from a **reproducible headless Blender Python script** (`{BLENDER} -b -P build.py`) kept beside the asset.

### Stage 1: Reference & 2D Concept Gate
1. Pull real same-function game references in the classic renderer (`tools/lineup.py`, `tools/figure.py`, `tools/wire.py`). Never model from text alone.
2. Generate an OSRS-grounded 2D turnaround concept with real reference renders attached (`studies/tools-blender-craft/CONCEPT-RULES.md`, `studies/research-w1c-concept-sculpt/CONCEPT-ADHERENCE-PROTOCOL.md`):
   - Clear 3/4 hero view + orthographic side/rear views;
   - Flat neutral grey studio backdrop (no dramatic rim lighting or cast shadows that confuse paint sampling);
   - Disciplined colour hierarchy: 2–4 major value masses plus one restrained hot/focal accent.
3. Obtain concept approval **before** writing geometry.

### Stage 2: Construction & Grey-Mesh Gate
Build clean, welded, form-following OSRS topology in headless Blender (`studies/tools-blender-craft/osrs_mesh.py`, `craftgeo.py`, `studies/research-w1c-concept-sculpt/BLENDER-SCULPT-WORKFLOW-V3.md`):
- **Single welded manifold cages** for continuous forms (`0` open edges on closed parts, `0` non-manifold edges, `0` unintended split vertices).
- **Smooth shading by default** (`studies/research-npc-n4-surface-finish/`: 22 of 24 measured real endgame bosses use `0%` flat opaque faces and `0` surviving split vertices; reserve flat faces only for crystal/ice or small hot emissive accents).
- **Sharpness comes from geometry, not flat flags:** model crisp bevel chamfers, stepped plate collars, and recessed channels (`studies/research-w3b-crisp-metallic-finish/CRISP-METALLIC-FINISH-MASTERY.md`).
- **Domain geometry gates:**
  - General / scenery / worn: `tools/gate.py`
  - Grey silhouette & concept adherence: `studies/research-jagex-craft/grey_gate.py`, `studies/research-npc-n2-topology-blueprints/blueprint_check.py`
  - Weapons: `studies/research-weapons-craft/weaponcheck.py` (check rear-fire roll, grip alignment, zero body crossings)
  - Armour / helms: `studies/research-armour-craft/armourcheck.py`, `studies/research-fit/fit.py` (check worn pitch `0` vs `128/256`, male/female variants, ground & chathead forms)
  - Environments / architecture: `studies/research-environments-craft/envcheck.py`, `studies/research-rooms/roomcheck.py`
  - Interfaces: `studies/research-interfaces-craft/uicheck.py`

### Stage 3: Surface, Material & Multi-Step OSRS HSL Paint Gate
Paint directly in OSRS packed HSL (`studies/tools-blender-craft/osrs_paint.py`, `studies/research-r2-jagex-shading/osrs_paint_v2.py`, `studies/research-npc-n4-surface-finish/NPC-SURFACE-FINISH-MASTERY.md`, `studies/research-w1a-surface-palette/SURFACE-DETAIL-PALETTE-MASTERY.md`):
- **Avoid accidental colour casts:** OSRS `sat=1` already renders visibly saturated, and `sat=0` retains a faint tint of its hue. Use **neutral charcoal/steel (`hue 30, sat 0`)** for dark obsidian/gunmetal plate — never blue hues (`hue 38`) which render royal-navy in-client.
- **Multi-step tonal depth (not 4–8 flat buckets):** Real Jagex endgame assets typically use **20–65 deliberate HSL colours** arranged in smooth per-material value ramps (recess shadow → base midtone → raised bevel highlight) plus a restrained pale accent (bone/steel/ivory) and dark-framed hot emissive focal points.
- **Avoid dead-black crush:** Keep area at `L <= 12` restrained (real endgame boss median `~2.5%`); dark armour still needs readable tonal bevel breaks at both close-up and `1×` gameplay scale.
- **Texture rule:** Most rev-239 bosses (`0/24` measured) use pure per-face HSL without texture maps; where 242 textures are tested on props/equipment, compare textured vs. bare HSL directly in native renders (bare HSL frequently wins when textures muddy small forms).
- **Hygiene & cap checks:** `studies/research-clean/cleancheck.py` (hygiene only) and `studies/research-q1-jagex-quality-judge/jagex_crispness.py` (cap-only paint disqualifier).

### Stage 4: Rigging, Animation & Native High-Res Verification
1. **Rigging & Combat Motion** (for NPCs/bosses):
   - Weighted or classic multi-part skeletons (`studies/research-rig3/WEIGHTED-BOSS-GUIDE.md`, `studies/tools-rig-motion/RIG-MOTION-GUIDE.md`).
   - Enforced motion rules (`studies/research-boss-motion/MOTION-RULES.md`, `studies/research-boss-motion-v2/WALK-DEATH-RULES.md`, `studies/research-r4-boss-vfx-craft/ATTACK-CHOREOGRAPHY-V2.md`): zero foot slip on planted walk keys, clear windup/impact hard-stop hold (`7–10` cycles), distinct attack silhouettes, grounded multi-beat collapse death (`>= 2.0×` rest footprint), zero self-intersection across frames.
   - Verify with `studies/research-boss-motion-v2/walkdeathcheck.py` and `inscene_compare.py`.
2. **True Native High-Res Classic-Client Renders (Mandatory):**
   - Render in the real classic client at native `365–600 px` zoomed cameras (front 3/4, rear 3/4, profile, focal head/cuirass close-up) **plus** unscaled native `1×` gameplay beside real Jagex neighbours (`studies/research-jagex-craft/inscene_boss.py`, `equip_board.py`).
   - **Never** nearest-neighbor upscale tiny `1×` crops to `3×/4×` for review.
   - Export all animated previews as **lossless `VP8L` WebP** with real client frame timing (`bad20ms = 0`).

---

## 3. Track B — 2D-to-3D AI-Assisted OSRS Method (For Sculpted Bosses & Complex Creatures)

Pure scripted Blender reliably hits a sculptural ceiling on complex organic/armoured raid bosses (blocky proportions, wooden stances, weak anatomical flow). In head-to-head review sittings across dragon, four-armed siege-beast, and armoured knight-monarch archetypes, **AI-3D sculpted geometry swept 3–0** over pure-Blender geometry. However, naive decimation and bucket paint destroy surface crispness.

The method below preserves **100% of the 3D sculpt's proportions** while producing **clean, continuous, seam-locked OSRS topology and paint**.

### Step 1: Rigging-Ready, Zero-Fusion 2D Concept Art
Do **not** feed dynamic action poses with crossed arms or held weapons directly into 2D-to-3D — image-to-3D models fuse touching limbs and weapons into solid blocks (causing hundreds of rigging intersections). Generate dedicated **zero-fusion 2D inputs** on a flat neutral grey studio backdrop with no cast shadows:
- **Armoured humanoids (3-part split):**
  1. Empty-handed **A-pose body** (arms abducted cleanly away from torso/cape, clear leg separation, open hands);
  2. **Standalone weapon** (orthographic/clean front view);
  3. **Standalone shield / off-hand** (clean front view).
- **Dragons / winged beasts:** Wide-open roaring jaw (`>= 80 u` gape), clearly separated wings (not edge-on or touching torso), four planted/separated legs.
- **Multi-limbed monsters:** Forward-cleared inner limbs with clear daylight between primary arms, inner talons, and torso.

### Step 2: 2D-to-3D Master Sculpt (`TRELLIS.2-4B`)
Run each zero-fusion 2D concept through **`TRELLIS.2-4B`** using `studies/research-p1-crisp-ai3d-paint/run_trellis2.py` (`python run_trellis2.py --image concept.png --out master.glb`, with `HF_TOKEN` set in your environment; runs in `~50–85 s` per asset on Hugging Face ZeroGPU) to obtain a `~93k–99k`-triangle `.glb` master with UV coordinates and embedded high-resolution PBR textures (`baseColor` + `metallicRoughness`).
- **Privacy rule:** Upload **only** original 2D concept art. Never upload game-cache renders, game meshes, or cache-derived textures to any external service.

### Step 3: Ray-Escape Inner-Wall Stripping (Zero Voxel Bloat)
**Key discovery (`studies/research-p1-crisp-ai3d-paint/`):** `TRELLIS.2` outputs double-walled hollow skins — roughly **50% of the ~95k triangles are an enclosed inner wall** `1–2` game units behind the exterior.
- **Do NOT voxel-fill and dilate the whole body:** dilation (`~2.1` voxels) bloats blade-thin helm wings into thick lobes (`4.4 u → 20.2 u`) and softens crisp armour bevels.
- **Use hemisphere ray-escape inner-wall stripping (`ai3d_crisp_osrs.py`, stage `dense`, mode `closed`):** weld the raw `.glb`, test outward ray escape per face, delete enclosed inner-wall connected components, and cap tiny openings cleanly. This preserves raised trim ridges, feathered wings, and sharp silhouettes with zero dilation.
- **Exception (`mode = voxel`):** For thick props whose inner and outer walls merge into large open rims (such as a deep hollow buckler), voxel-close for topology only while sampling colour strictly from the stripped true exterior.

### Step 4: Dense-Mesh Semantic + Tonal Segmentation & Seam Polyline Fairing (~50k Faces BEFORE Decimation)
Never decimate first and paint second — colour-blind decimation cuts diagonal triangles across every trim line, producing jagged sawtooth blotches.
1. Compute per-face features on the `~50k`-face stripped dense mesh (`stage_feat`):
   - Multi-tap barycentric UV `baseColor` sampling (Lab colour space),
   - Blender ambient occlusion (`48` cosine rays per vertex),
   - Multi-scale surface convexity (detecting raised trim ridges vs. recessed grooves).
2. Run **crease-aware Potts MRF + ICM segmentation** (`stage_segment`) combining Lab colour, ridge convexity, and spatial part priors, dropping smoothness weight (`×0.3`) across geometric creases (`>= 30°`) so material boundaries snap directly onto real sculpted ridges.
3. Sub-segment each material into **2–3 tonal bands** (raised bevel / base / recess crease) using smoothed AO + convexity (`stage_tone`) so tonal seams are also real locked labels.
4. **Fair every colour seam polyline on the dense mesh** (`stage_fair`, 10 tangential smoothing iterations re-projected onto the dense surface), cutting dense seam zig-zag from `~22–42%` down to `~3–6%` before a single triangle is collapsed.

### Step 5: Hard Seam-Locked, Normal-Coherent QEM Reduction (`crispqem.py`)
Reduce the ~50k dense mesh to the OSRS boss budget (`~3,900–5,800` tris total; for dragons/beasts, reserve an explicit **`950`-tri head floor** per `studies/research-npc-n5v2-ai3d-bosses/` so facial detail never collapses):
- Simplify each faired seam chain with **Douglas–Peucker** on the dense mesh and **freeze** all DP vertices and multi-material junctions.
- Constrain remaining seam vertices to slide/collapse **strictly along their own seam** onto existing seam positions — **never** across a colour border.
- Penalize interior collapses by **normal deviation** against the dense master and triangle **sliver aspect ratio**, followed by surface-projected tangential relaxation of interior vertices.
- Verify `0` open edges, `0` non-manifold edges, clean shell count (`1` for welded monsters, `3` for 3-part body/weapon/shield bosses).
- **Budget guidance:** On detailed humanoid armour, `~5,800` tris preserved sculpted feathered helm wings and fine gold blade edges significantly better than `~4,100` tris under blind visual evaluation (while `~3,900–4,200` tris is sufficient for smoother organic bodies with a locked `950`-tri head budget).

### Step 6: Calibrated OSRS HSL Paint & Assembly
Two paint modes are supported on the locked `(material, tone)` mesh:
- **Mode B (Locked Semantic Multi-Step HSL):** Assign calibrated OSRS HSL ramps per `(material, tone)` (neutral charcoal `hue 30, sat 0`, antique gold `hue 7, sat 5`, deep crimson `hue 0, sat 6`, bright amber glow `hue 6, sat 7` framed by pure-black `L=3` slit).
- **Mode C (Colour-Corrected UV Luminance Projection, `30–45` colours):** Project area-weighted `TRELLIS.2` `baseColor` luminance per locked label, percentile-remapped strictly inside each material's calibrated Pitch hue/sat/lightness gamut so zero off-hue drift survives while preserving sculpted shading richness.
- **Hard ban:** Never run a loop that selects paint thresholds to minimize `cleancheck['splotch']`.
- **Stage 3 before Stage 4:** Validate **static Stage 3 mesh + paint** through the calibrated blind visual gate FIRST. Do **not** spend time rigging and animating 5 Stage 4 combat sequences until the static model clears the gate.

---

## 4. Quality Identification & Gating (Critical Lesson from Track Q1)

Empirical forensics across 6 real Jagex endgame bosses and 14 owner-graded historical bosses (`studies/research-q1-jagex-quality-judge/`) established three hard facts:

1. **Automated mesh/pixel metrics do NOT predict Jagex art quality:**
   - Existing gates showed zero correlation with owner verdicts: `cleancheck` pass count `ρ = +0.11`, `splotch` `ρ = -0.11`, `sliver_share` `ρ = +0.16`.
   - Across ~60 newly engineered mesh and pixel metrics (including seam zig-zag and crumpled-foil indices), leave-one-out Spearman correlation was `ρ = -0.05`.
   - **Rule:** Keep `cleancheck`, `walkdeathcheck`, and `inscene_compare` strictly as **technical hygiene checks**, never as quality evidence.
2. **Use `jagex_crispness.py` strictly as a cap-only paint disqualifier:**
   - `offhue_share > 0.056` **and** `speckle_share > 0.025` (both above every measured real boss) → automatic cap at `Clearly below`.
   - `PAINT_DEFICIT > 1.5` → automatic cap at `Clearly below`.
   - Never raise a grade because a metric is green.
3. **Gate visual art ONLY with a Fresh, Zero-Context Calibrated Blind Judge:**
   - In-thread reviewers suffer severe sunk-cost bias after reading build logs and passing checkers.
   - In a strictly blind 16-boss calibration benchmark (`studies/research-q1-jagex-quality-judge/BLIND-BENCHMARK-RESULTS.md`), a **fresh zero-context visual judge (`Gemini 4 Neon`)** achieved **`ρ = +0.858` (tier)** and **`ρ = +0.887` (`min(geometry, paint)`)** across modern endgame bosses with **`0` false `Strong` calls**, while separating sculpted geometry quality from paint quality.
   - **Standard Gate Protocol:** Before staging any owner sitting, generate an **unlabelled blind card** (`550 px` front, `600 px` close-up, `550 px` rear, `1×` gameplay) above an **8-boss owner-calibrated anchor strip** (4 Real Jagex anchors + 4 known owner-graded tier anchors: `Strong`, `Usable`, `Clearly below`) using `studies/research-q1-jagex-quality-judge/make_blind_gate_card.py`, and score it in a **brand-new child session with zero build history**.
   - **Two-Strike Rule:** If two consecutive attempts on the same approach fail to advance, stop batch production, diagnose the structural cause, and redesign the method before trying a third time.

---

## 5. Falsified Dead Ends (Do Not Repeat)

| Dead End | Evidence | Replacement |
|---|---|---|
| **Pure-scripted Blender geometry for complex bosses** | Lost 0–3 to `TRELLIS.2` AI-3D in head-to-head owner judging (including clean zero-voxel scripted knight losing to `TRELLIS.2` voxel knight on geometry) | `TRELLIS.2` zero-fusion 3-part / open-jaw masters + `ai3d_crisp_osrs.py` |
| **`FastMesh-V4K` neural retopology** | Produced `56k–91k` overlapping non-manifold triangles with collapsed limbs on boss masters | Dense-mesh MRF segmentation + faired seam-locked `crispqem.py` |
| **`QuadriFlow` remeshing** | Passed `cleancheck 7/7` falsely on visibly shredded blades (`227` open edges) and crashed on multi-limb bosses | Hard seam-locked `crispqem.py` |
| **Exterior voxel-dilation fill on thin armour/wings** | Bloated `4.4 u` helm wings into `20.2 u` lobes and blurred plate bevels | Hemisphere ray-escape inner-wall stripping (`mode = closed`) |
| **Colour-blind QEM (`beta = 0.002`) + `splotch`-gamed flat bucket paint** | Produced jagged sawtooth trim borders, off-palette blue casts, and unusable camouflage paint | Dense-mesh seam fairing + frozen DP seam vertices + calibrated multi-step HSL |
| **Nearest-neighbor `3×/4×` upscaling of `1×` renders** | Too pixelated for human art review; caused voided sitting verdicts | Native `365–600 px` classic-client zoom cameras + unscaled `1×` gameplay strip |
| **In-thread or uncalibrated model reviews as art gates** | 5 consecutive sittings of grade over-prediction; non-visual coding models scored `ρ = -0.14` to `-0.09` blind | Fresh zero-context calibrated blind judge + `jagex_crispness.py` cap-only disqualifier |


---

## 6. Verified Production Extensions (Membrane Capping, Boss Scale, Multi-Phase Forms, Lairs & Native UI)

Following Track Q1 and Track P1, the seam-locked AI-3D pipeline and calibrated blind-gate workflow were validated end-to-end across five Stage 4 bosses (including two brand-new 2D-to-3D archetypes and an awakened Phase II boss form), a custom raid lair, and all non-NPC domains:

1. **Smooth Membrane Capping (`studies/research-p2-charybdon-crisp-paint/membrane.py`):**
   - After hemisphere ray-escape inner-wall stripping (`ai3d_crisp_osrs.py`), occasional small holes or split cuffs on complex limbs/horns are capped cleanly with smooth manifold membrane patches instead of voxel remeshing.
   - Proven across multi-part armored humanoids, four-armed siege-beasts, winged horned demons, and awakened Phase II boss forms (`0` open edges, `0` non-manifold edges, zero voxel wing/spike bloat).
2. **True Endgame Raid Boss Stature (`600–800 u`):**
   - Real modern humanoid/bipedal raid bosses span roughly `607–844 u` in game units (compared to ~`480 u`, which reads closer to a player avatar at native `1×` gameplay). Always normalize standalone raid bosses into the `600–800 u` band during dense-mesh framing before decimation and rigging.
3. **Palette Calibration Against Era-Matched Archetypes:**
   - Calibrating primary hue/saturation/lightness ramps directly against local-cache measurements of era-matched real bosses (e.g., deep oxblood crimson for demons, dusty glacial frost-blues for ice bosses, dark obsidian + antique gold for solar knights) eliminates cartoon oversaturation while keeping `offhue_share` near `0.000`.
   - Keep palette measurement JSON files strictly local — never commit cache-derived measurements or renders.
4. **Multi-Phase Boss Transformations & Custom Raid Lairs:**
   - **Phase II Transformation Recipe:** Keep Phase I's locked coordinate frame and Stage 4 bone rig intact while adding distinct silhouette-reading Phase II closed shells (e.g., head-bound eclipse halo, weapon-bound crescent ring, upgraded shield, recessed molten breastplate channels) with `>= 65%` dark-base restraint so the transformation is unmistakable at native `1×` without losing boss identity.
   - **Custom Raid Lair Staging:** Author modular zero-open-edge architectural kits in Blender (central dais, lit brazier colonnade pillars, boss gate + vestibule, corner bastions, reward vault chest) and stage live native client scenes with warm vertex-light pools beneath light sources, unobstructed boss gates during active combat, and post-victory chest reveals.
5. **Native Classic-Client Raid UI & Item Sprites:**
   - Never hand-draw 2D anti-aliased icons inside OSRS reward chests — render every loot icon directly through the native 3D item-sprite renderer (hard-pixel `1 px` outline + `1 px` drop shadow, `0` semi-transparent edge pixels), anchor yellow stack counts strictly top-left inside each `36×32` slot, and match native boss HP bar fills and flat translucent panel values exactly.
