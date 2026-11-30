# N4 report: boss and NPC surface crispness, split normals, face and eye light, material

Research only, 2026-11-29. Nothing here is accepted, and every rule is **UNTESTED** until the owner judges an asset built from it.

The guide is `NPC-SURFACE-FINISH-MASTERY.md`. The boards are in `{ROOT}/render/research-npc-n4-surface-finish/`.

## What I made

### Boards (all pictures drawn natively, never enlarged)
- **`board-01-real-boss-surface-autopsy.png`** (2760×5805)
  - The 15 study bosses plus Kragox, Vaelgor v3 and Kaelith v5, lit at 3/4 (400 px).
  - A finish map of each: crevices, strips, flat faces and dead black.
  - 16 measured dot strips against 24 real bosses.
  - A header table of 39 boss-class NPCs with the light each header produces.
  - Eight findings.
- **`board-02-npc-surface-ablation.png`** (2800×6373)
  - Ten treatments of the frozen Vaelgor v3 geometry beside real Vorkath, real Yama and Kragox.
  - 3/4 at 480 px, native head close-ups (520 px), profiles, a played ~1× strip and a six-point header sweep.
  - A measure table and six conclusions.
- **`board-03-boss-texture-and-emissive-atlas.png`** (2760×6541)
  - Material-role maps (hot, pale, translucent, alpha-254) for all 18.
  - Twelve native focal-head close-ups and a ~1× strip.
  - A 27-row table, seven findings, and recipes for Ignithrax, Charybdon and Valkyrion.

### Code
- `npc_surface_audit.py`: a CLI that audits any subject or `def:` file against the 24-real band, flagging LOW, HIGH or OUT.
- `n4lib.py`: client-mesh loading, a port of the client light code, the audit, per-face classes and tile drawing.
- `census.py` (Study 1), `raw_checks.py` (raw duplicate vertices, Kragox flat placement), `variants.py` and `ablate.py` (Study 2), `board01/02/03.py`, `n4board.py`, `table.py` (inspection) and `reproduce.ps1`.

### Data
`data/census.json`, `ablation.json`, `raw-checks.json`, `variants-build.json`, `variant-ids.json`, `audit-vaelgor-F15.json` and the copied `npc-*.npcdef.json` dumps.

### Variant models and private cache
- `work/variants/*.bin` are research variants, not assets.
- `work/cache-n4/` is a private packed cache copy: models 64300–64307, NPCs 17300–17315, Vaelgor v3's stand and walk sequences, and base 2796. Every id was checked free and every file read back byte for byte by fxpack.

## Answers, briefly

1. **Split normals: no real boss uses them.**
   - All 24 real bosses carry 0 surviving split vertices.
   - Their raw cache files hold 0–4 duplicate positions in 1,000–3,000 vertices, including the 14 single-model NPCs whose splits the client would keep.
   - The W3-B observation is true but describes a mechanism, not Jagex practice. Splits do reach the screen: variant B changed 56,600 px. They cost +104% vertices, and `Model::combine` welds them on any multi-model build.
2. **Flat faces.**
   - Real bosses have none on opaque surfaces (22 of 24 at 0%), except crystal: Eldric's ice is 40%.
   - The brief's premise that Kragox used flat chitin plates is **not what Kragox does**. Of its 236 opaque flat faces, 207 are molten glow paint (s 6–7) on the stinger, pincer teeth and mouth, and 108 more flat faces are the translucent stinger bulb.
   - Flat chitin facets (E) and Kragox's actual flat-glow use (E2) were nearly invisible at 480 px.
3. **Ambient and contrast headers.**
   - 21 of 39 boss-class NPCs keep 0/0. Fortis bosses use 25/20; soft or ghostly bosses use contrast 60–100.
   - Stored contrast **divides** the sun term (swing ±77 → ±69 at 20 → ±49 at 100), so it softens.
   - Ambient scales every value. Neither adds edges: glint and edge shares moved by under 0.03 across the sweep.
4. **What actually separates ours from real bosses.**
   - Dead black: 22–39% of area at L ≤ 12, against a real median of 2.5%.
   - Grey darks: saturation 0.9–1.1 against 2.0.
   - Missing top light on Kragox and Vaelgor.
   - **No pale accent material at all** (0% against a real median of 5.1%).
   - Our emissives are already in band.
5. **Study 2.**
   - P (pale horns, spikes and claws) is the largest single lever. p99 went from 135 to 175 and glint lines from 0.068 to 0.099 (Vorkath 0.096), with no new faces.
   - C (role paint) removes the crush: dead area 38% → 8%, pixels at luma ≤ 20 11% → 2%, shadow saturation 0.28 → 0.41.
   - D brightens without structure. F (C + P + 25/20) overshoots the bright share; F15 (C + P + 15/20) lands inside the real band.
   - **Recommended to show the owner: F15.** FB (F + splits) is the sharpest-looking column; it is shown only to price splits.
6. **Study 3.**
   - 0 of 24 bosses use textures.
   - Hot paint averages L 67 (peak 76) at s 7. The pop comes from the dark frame (median +33; Yama +55, Branda +63), not from white cores.
   - Beasts put the glow in the head; elementals and armoured bosses put it in the body core.

## What I checked

- **Control.** The re-encoded A draws pixel-identical to the shipped Vaelgor v3 from W3-A's cache (0 px differ).
- **Raw files.** Split-vertex and texture counts were checked against the raw cache model files as well as the client's merged mesh.
- **Corrections made after looking.** Each was found by viewing the pictures or re-measuring:
  - Alpha-254 faces were inflating area totals (Sol's are 1.7× its opaque area). All shares were re-based on opaque area.
  - My first glow metric mixed bone, teeth and skin with emissives. It was split into HOT and PALE.
  - My first C variant (dark s 3) turned charcoal brown. It was reduced to s 2.
  - A white-hot glow-core variant read as bone. It was dropped from F.
  - "233 of 236 Kragox flat faces are the stinger" counted translucent faces. Corrected to 207 of 236 opaque faces being glow paint, 125 of them on the stinger.
  - "Vaelgor crevices above most real bosses" corrected to above all of them.
  - The alpha-254 shells are not body auras. They are large simple hulls, now described as such.
- **Boards.** Every board was inspected section by section at full resolution. Head crops are registered by silhouette cross-correlation between the static mask path and the client render.
- **Versions.**
  - Python 3.13.17, NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0.0.
  - `asset_npc.exe` and `asset_bone.exe` from `client-build` (revision-239 cache), with `fxpack.py` from research-effects2 (read only).
  - Blender was not used.

## What I did not check

- **No animation.** Everything is stand frame 0. Whether B's splits or C's paint hold up in walk or attack is unknown.
- **Nothing was shown to the owner.** Whether F15 reads [quoted words withheld] to them is unknown, and every band is unvalidated against verdicts.
- **No Fortis arena renders** of the variants (W3-A's Fortis staging was not reused). The ~1× strip uses W3-A's per-boss zoom, not the arena camera.
- **Alpha-254 hulls.** Their purpose is not established, and their in-motion look was not seen.
- **Head contrast for Verzik P3 and Duke** (and five of the extra nine) is missing: there is no head mask.
- **Kragox and Kaelith were not ablated.** Only Vaelgor v3 was. Whether R6 (pale accent) transfers to a humanoid like Kaelith is untested.

## What I think is wrong or weak

- **Vaelgor v3's main fault is design** (W3-A: squat, head walled in by wings). F15 makes the surface measurably closer to real bosses but cannot fix the silhouette. A better finish on a weak design may still be judged Clearly below.
- **F15 is still dark overall.** Dark L ≤ 25 is 66% of area (real p75 55%; Kragox 73% and Strong). This is a design choice the concept should make, not the script.
- **The recipes are scripted transforms of shipped colours.** The pale family was picked by hue and edge angle (hue 6, s ≤ 1, dihedral ≥ 60°) and includes some wing-spar edges, not only horns and claws. A hand paint pass would choose better.
- **Picture measures are a sample.** They come from one 3/4 hero camera; the glint and seam thresholds are W3-B's and are uncalibrated.
- **The real band mixes archetypes.** It includes ghosts, ice, water creatures and humanoids. Bands like translucent share or pale share vary by design, which is why the audit says "look", not "fail".
- **The brief's emissive target ("L 70–100, s 7") is not supported.** Real hot paint peaks at a median L 76 and never exceeds 89.

## Privacy

- Every capture and measurement is cache-derived and stays in `{ROOT}/`.
- Nothing was committed or uploaded. No paid API, image service or rented GPU was used.
- Nothing outside this track's two folders was written. Other tracks' modules were imported read-only with their work and data paths redirected here.
