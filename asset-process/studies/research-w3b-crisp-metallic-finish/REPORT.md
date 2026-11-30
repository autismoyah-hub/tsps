# W3-B report: crisp metallic finish and anti-matte forensics

Research only. Nothing here is accepted, and every rule is **UNTESTED** until the owner judges an asset built from it. The guide is `CRISP-METALLIC-FINISH-MASTERY.md`. The boards are in `{ROOT}/render/research-w3b-crisp-metallic-finish/`.

## What I made

- `board-01-matte-vs-metallic-autopsy.png` (3080×4110). Ours and nine real sets are drawn in lit, clay (every face HSL 0/0/70) and albedo (ambient 128, no light) passes, plus a thin-line map. Every figure is a 420 px native capture from the Sitting-l camera. There are helm-and-cuirass close-ups at focal 4800, eight measured charts, a luma-percentile and colour-temperature table, and the findings for Hypotheses A–D.
- `board-02-controlled-antimatte-ablation.png` (3020×3274). Variants A, B, B2, C and D, with Torva, Oathplate and Justiciar, are shown front, rear, clay and in close-up. The board also proves B on a player against the NPC path, adds B3, and tables every measure.
- `board-03-weapon-shield-defect-and-finish.png` (3040×2258). The Claymore junction is shown at 496 px native from two cameras: lit, clay, intersecting faces in magenta, wireframe, fixed lit and fixed clay. The Aegis is compared with Elidinis' ward (f) and Dragonfire ward, with a table and a diagnosis.
- `crisp_finish_audit.py` (CLI) is backed by `w3blib.py`, a numpy port of the client's combine weld and `model_light.rs`, plus capture wrappers. `defects.py` (interpenetration autopsy) and `--intersections` are part of the tool.
- Scripts: `census.py`, `ablate.py` with `bl_bevel.py`, `variants_audit.py`, `weapon_fix.py` with `bl_union.py`, `board01/02/03.py` and `boardlib.py`. `table.py` and `peek.py` are inspection helpers. `reproduce.ps1` runs them in order.
- Data in `data/`: `census.json`, `variants-audit.json`, `ablation-build.json`, `defects.json`, `weapon-fix.json`, `board03-aegis.json` and `audit-claymore-ground.json`.
- Variant models (not assets) are in `work/variants/{A,B,B2,B3,C,D}/male-*.bin` and `work/weapon/*-fixed.bin`. The shipped sources in `w1-proof-obsidian-set/item-pack` and `w2-proof-eclipse-arsenal/item-pack` were only read.

## Answers, briefly

1. **Matte vs metallic.**
   - Hypothesis A (split normals) is **false for worn gear**. The client welds equal coordinates when it builds the player, so splitting changes 0 pixels, and the real sets carry 0 splits anyway.
   - What the real sets have is 2.2–4.5× our narrow bevel-strip area and more crevice breaks, so their plate breaks draw as thin lines.
   - Hypothesis B: our overall luma range is inside the real band. We are short of thin bright lines, and our shadows desaturate where theirs saturate.
   - Hypothesis C: worn gear has no header lighting. Our plate angles are comparable; we lack crevices.
   - Hypothesis D: [quoted words withheld] is **baked light in the paint**: painted-light correlation 0.35 against 0.06–0.13 for Torva, Oathplate and Justiciar. Add 43–47% of the area painted too dark to light. It is not face-to-face speckle, which sits inside the real band.
2. **Ablation.**
   - B does nothing.
   - B2 (strips) restores the geometric lines.
   - C (role paint) removes the patchiness but alone reads flatter.
   - Only D (B2 + C + painted strips) reaches the real sets' look, and it overshoots their line density at 2.3× the faces.
   - B3 (flat crease faces) gives concept-like facets with no new faces but is outside Jagex armour practice.
3. **Weapons.**
   - The Claymore defect is **interpenetrating shells at one priority**. Six shells (grip, blade, two crescent halves, two quillons) pass through each other at the hilt: 297 triangle pairs, all priority 10. The priority-10 painter has no depth buffer and sorts by face centre, so the hidden faces tear through the gold. All five real weapons measured have 0 such pairs.
   - An exact-boolean union cuts this to 4 rounding pairs and the tearing disappears at both cameras.
   - The Aegis is flat (normal bend 18° against 29–31°, relief 0.25 against Dragonfire's 0.43), dark and baked (corr 0.55, top value L 56), opaque (2% translucent against Elidinis' 72%), and has the same interpenetration fault in its prong bar (45 pairs).

## What I checked

- I inspected every board at full resolution, and the text panels in crops.
- Claimed numbers come from the JSON the boards are drawn from.
- The B worn pixel difference (0) was computed from two client captures.
- Union results were re-measured with a self-intersection test across and within shells.
- I confirmed the claim about the bone-label repair: B2 and D first showed spikes on the tassets and greaves in the idle pose, from Blender's new vertices. Labels from the nearest original vertex removed them in the re-render.
- The B3 file was checked to carry render type 1 on 195 of 262 helm faces.
- Versions: Python 3.13.17, NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0.0, Blender 5.2.2 LTS. Captures are from `w1b_lab.exe` (research-w1b) and `asset_npc.exe`, both on the revision-239 cache.

## What I did not check

- No animation films were made of any variant. Strips and unions were only drawn in the stand pose (seq 808) and as ground models, so deformation under walk, run or slash is **unknown**.
- Female and ground variants of the armour ablation were not built.
- The female Claymore and the worn Aegis were not rendered after the fix.
- Nothing was shown to the owner. Whether any column reads [quoted words withheld] to them is unknown.
- The helm's concept fidelity (brow and cheek shapes) was **not** re-sculpted. D only adds gold edging on the helm's blades and crest.
- The wireframe tiles on board 03 are my own orthographic projection at the camera's yaw and pitch, framed on the same region, not pixel-registered to the client.

## What I think is wrong or weak

- **D overshoots.** Lit glint is 0.222 against a real maximum of 0.174, and edge share 0.143 against 0.108. At game scale it looks busier than Torva, and face counts rise 2.3× (1,978 → 4,542). A real rebuild should strip fewer edges, plate outlines first.
- **B2 and D depart from the written method.** Rule 2 in `OSRS-ASSETS-METHOD.md` says [quoted words withheld], and W1-C prefers authored ridge loops ≥ 2.5 u to automated Blender bevels. I used an automated 1.5 u single-segment bevel because it is the cleanest single-variable test of [quoted words withheld]. The measurement supports the method's [quoted words withheld]; the automation is not a recommendation. Rounding to whole units dropped 0–49 degenerate faces per piece, and strip widths vary by about ±0.5 u.
- **B3 also departs from method.** 74% flat faces against the standing all-smooth rule (HEAVY-RESEARCH, UNTESTED) and real armour's 0–1.6%. It is shown because it is the only mechanism besides strips that survives the weld.
- **C's palette is mine, not the concept's.** Plate L 30, minor 23, under-layer 14, crevice 5, steel rim (40, 1, 52), gold (7, 4, 46). The obsidian hue 40 still reads blue-black. The concept's plates are a cooler neutral grey.
- **The Aegis treatment measured worse** (lit glint 0.018 → 0.011, range 113 → 93). It is a negative result. Its real problems are relief and silhouette, which paint cannot fix.
- **The Claymore union leaves a small blocky collar** where grip meets guard. A hand-modelled seat would be cleaner.
- **Some metrics only describe.** [quoted words withheld] did not separate us from the real sets and is shown for completeness. The thin-line measure uses a 7 px top-hat with a 12-luma threshold, chosen by me and not calibrated against owner verdicts.
- **The census mixes two scopes.** Geometry uses each set's own helm, body and legs. The captures wear five slots, with the real sets in the same paired gloves and boots the Sitting-l board used. Our variants' audit uses all five of our pieces.

## Privacy

Every capture and measurement is cache-derived. It stays in `{ROOT}/` and was not committed or uploaded. No paid API or rented GPU was used.
