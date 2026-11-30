# NPC anatomy and structural defect autopsy (W3-A, Sub-Study 1)

2026-11-29. Board: `render/research-w3a-npc-anatomy-sculpt/board-01-anatomy-defect-autopsy.png`. Tool: `npc_form_audit.py`.
Data: `data/form-audit.json`, `data/form-norms.json`, `data/stratified.json`, `data/defects.json`, `data/tables.md`.

**Every rule and threshold here is UNTESTED. The correlations are post hoc, from small samples, and uncorrected for the
roughly 60 metrics tried. Nothing here is acceptance.**

## Question

In Sitting `2026-11-30-k` the owner graded Vaelgor v3 and Kaelith v5 **Clearly below**:

- Vaelgor v3: *[quoted words withheld]*.
- Kaelith v5: *[quoted words withheld]*.

Kragox stays **Strong**. What, in the structure of the meshes, separates them, and what separates all three from real
Jagex bosses?

## Method

- **Subjects.**
  - 24 real revision-239 bosses (23 measured; Eldric is excluded because its opaque mesh is nearly empty).
  - Our 14 owner-graded creature and boss builds, with verdicts taken from `docs/verdicts/sitting-*.json`:
    - Strong: Kragox, Star Hound 3, Stone Watcher 4.
    - Close: Kaelith v2.
    - Usable: Kaelith v1 (Arm B), Kaelith v3, Vaelgor v2.
    - Clearly below: Vaelgor v1, Vaelgor v3, Kaelith v4, Kaelith v5, Arm A, Unsetting B.
    - Rework: Stone Watcher 1.
  - Stone Watcher is **not** a uniform miss. Watcher 3 and 4 were graded Strong in Sitting a and Close in Sitting e. In
    Sitting k the owner called its palette and texturing bad.
- **Pose.** Every mesh is measured as the client shows it: stand sequence, first displayed pose.
  - Posing uses `research-boss-motion/bmlib` (read only): its integer port of `deform.rs` and float64 port of
    `skeletal.rs`.
  - Our classic-rig builds and their stand sequences were packed into a private cache (`pack_cache.py audit`, through
    `fxpack.py`) so the client draws them by its own NPC path.
  - Kaelith v3–v5 use their own proof caches.
  - Silhouettes of the posed geometry match the client's renders: identical pixel areas, IoU 1.0 where the centring agrees.
- **Form only.** Opaque faces only (alpha 0). Translucent haze, glass and VFX shells are excluded: Duke's gas, Verzik's
  alpha-100 planes, the alpha-254 helper boxes.
- **Pictures.**
  - Lit: `asset_npc draw`, the game's software painter, native pixels.
  - Wire and clay: Blender 5.2.2 Workbench of the same posed mesh.
- **Heads.**
  - 10 real bosses use the hand-written region rules in `research-boss-anatomy/regions.json`.
  - The rest use hand-placed spheres, set on gridded front and side silhouettes (`w3lib.HEAD_SPHERE`). These are
    approximate.

## What `npc_form_audit.py` measures

Full definitions are in the module docstring.

| family | metrics |
|---|---|
| construction | separate skins (weld by position, shells ≥ 0.2 % area), largest-skin share, **float share** (skins touching nothing), **air-slit share** (surface within 1.5 u..2.5 % H of *another* skin without touching it), sliver share, triangle size range |
| plane changes | edge-length share of soft / crisp / hard folds, crease-run coherence (runs chained only through straight continuations), fold reversal (zig-zag) |
| gesture | dorsal-line and spine-line turning energy and inflections on the posed side silhouette |
| profile | taper, tube uniformity, ripple × periodicity ("accordion") |
| silhouette | solidity, see-through holes, jaggedness, core and thin-appendage shares, aspect (front / side / 3/4) |
| head | head density, head silhouette share, **head occlusion** (z-buffered), **head clear of the outline**, head reach / lift |

CLI: `python -I -B npc_form_audit.py MODEL.bin --scale 128,128 --arch drake`. Library: `audit(V, F, drawn, arch, head)`.

## Results: the focus three against real bosses

Real ranges are p10 / p50 / p90 over 23 real bosses (`data/form-norms.json`).

| metric | Kragox (Strong) | Vaelgor v3 (CB) | Kaelith v5 (CB) | Kaelith v2 (Close) | Vorkath | Sol | real p10/p50/p90 |
|---|---:|---:|---:|---:|---:|---:|---|
| separate skins | 2 | 1 | **74** | 7 | 1 | 9 | 1 / 2 / 8 |
| largest skin / surface | 99 % | 100 % | **8 %** | 71 % | 100 % | 72 % | 46 / 99 / 100 % |
| air-slit share | 2.7 % | 0 % | **36 %** | 6.0 % | 0 % | 14.9 % | 0 / 0.1 / 11.3 % |
| sliver share (area) | 2.0 % | 1.5 % | 8.8 % | 7.4 % | 8.5 % | 7.6 % | 2.0 / 4.6 / 8.3 % |
| crisp folds 25–75° | 27 % | 33 % | 35 % | 31 % | 37 % | 29 % | 25 / 30 / 35 % |
| head density (× body) | 4.5 | 3.6 | 1.8 | 0.9 | 3.6 | 1.5 | 1.0 / 2.2 / 3.5 |
| head clear of outline, side | 1 % | 69 % | **21 %** | 53 % | 88 % | 81 % | 7 / 58 / 94 % |
| head hidden at 3/4 | 4 % | 22 % | **59 %** | 28 % | 0 % | 9 % | 0.1 / 7.5 / 49 % |
| length / height | 1.39 | **1.48** | 0.79 | 0.73 | 2.22 | 0.96 | 0.55 / 0.97 / 2.06 |
| head reach (/ length) | 0.26 | **0.30** | 0.04 | 0.05 | 0.39 | 0.06 | 0.06 / 0.19 / 0.35 |

## Findings (UNTESTED)

1. **There are two different failures, not one.**
   - **Kaelith v5 fails structurally.** Its armour is 74 loose skins laid on a body: the largest skin is 8 % of the
     surface, and 36 % of the surface hovers in an air slit. Both values lie outside every real humanoid measured; the
     real humanoid maximum slit is Akkha's 21 %. These are the [quoted words withheld] (gaps at the back, the gauntlet and the
     shoulders) the owner saw.
   - **Vaelgor v3 fails in design.** Its construction matches or beats Vorkath on every construction metric: one skin,
     no slit, head density 3.6× (Vorkath 3.6×), 1.5 % slivers. The mass itself is the problem: a squat hunched block
     (L/H 1.48 against Vorkath's 2.22), a head with little neck reach (0.30 against 0.39), and folded wings standing as
     two upright slabs that wall the head in. In the front view only 2 % of the head breaks the outline. Shard spikes
     cover everything (thin-appendage share 38 %, real creature median 32 %).
   - The owner's summary fits both: higher surface detail cannot rescue bad underlying design and form.
2. **Within our six humanoid builds the grade tracks the head** (n = 6, uncorrected):
   - Head hidden by other geometry in the front and side views: ρ −0.93 (at 3/4 only −0.46).
   - Head breaking the profile outline: ρ +0.93.
   - See-through negative space: ρ +0.83.
   - Skin count: ρ −0.74.
   - Detail concentration (Board 03): ρ +0.68.
   - Counter-example: Kaelith v3 (Usable) also buries its head. Real Yama and Tekton keep their heads low in the mass.
     This is a tendency, not a law.
3. **Archetype confounds the pooled numbers.** Every Strong build is a beast. Pooled over all 14 builds, profile
   periodicity correlates ρ +0.75 with grade, but that says [quoted words withheld], not [quoted words withheld].
   No rule is drawn from pooled correlations.
4. **Joint continuity is measurable.**
   - Real bosses are one welded skin: median 2 skins, main skin median 99 % (humanoids 94 %).
   - Where real bosses do stack armour (Sol, Akkha, Phosani), the slit share stays at or below 21 %.
   - Only Kaelith v2 (Close) and v3 (Usable) sit inside the real band. Kaelith v1 has 26 skins, v4 18, v5 74, Arm A 39.
5. **The audit cannot see bad design by itself.**
   - Kragox (Strong) is outside the real creature range on taper (1.87), periodicity (0.23) and head-clear (1 %). Its
     repeated segments and low buried head are the scorpion design.
   - Vaelgor v3 passes nearly every construction metric.
   - Concept judgment has to come before polygons: Board 03 and the Owner Concept Gate.

## What is uncertain or not measured

- **Head spheres are hand placed.** The Watcher 4 and Verzik P2 spheres are the least certain. Araxxor and Phosani head
  masks did not register to their lit renders (IoU < 0.6), so their head-contrast values are excluded.
- **Pose.** The pose is stand frame 0 only; no motion was measured. Kaelith v5 lit images come from its own cache.
- **Lighting.** The client lights an NPC once in its rest pose. My static posed exports, used only for false-colour masks
  and the Kaelith v5 static stand in Fortis, are lit on posed normals (mean ΔRGB 7–20 on the overlap).
- **Correlations** come from n = 6 (humanoids) or n = 14 (all) with roughly 60 metrics tried. Expect some to be chance.
