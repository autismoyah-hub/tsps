# REPORT: research track R6, scenery carving/weathering mastery and unseen held-out UI generalization

2026-11-28. Folder `{ROOT}/studies/research-r6-scenery-ui-mastery/`. Boards are in
`{ROOT}/render/research-r6-scenery-ui-mastery/`.

**Everything here is UNTESTED, and nothing is acceptance.** Every rule, tool and proof waits for the owner's judgment.

- **Tools.** Cache revision 239, the local client harness (asset_arena.exe via research-environments-craft/board_study)
  and iface.py, all read-only. Venv: Python 3.13.17, NumPy 2.5.5, Pillow 13.0.0. Blender was not needed.
- **Nothing left the machine.** No paid API, no image generation, no GPU.
- **Nothing outside the two R6 folders was written.** I checked file times after the run. The only other recent
  changes are the parallel R4 and R5 tracks' own folders.

## Deliverables

| file | what |
|---|---|
| `SCENERY-MASTERY-V2.md` | Part A findings and rules S1–S9 and O1–O6, with evidence, falsifiers and concrete v2 proposals for the Obelisk, Brazier and tree |
| `UI-GENERALIZATION-REPORT.md` | Part B: the held-out choice, pixel results, every primitive gap, builder rules that real panels break, uicheck false alarms |
| `r6lib.py` | subjects (16 real, 3 ours); numpy orthographic raster through the client palette (unlit albedo, face-id wireframe, silhouettes); client-lit capture wrapper |
| `r6_measure.py` → `data/measure.json`, `data/measure.md`, `data/measure.log` | env_study measures plus R6 measures: seen colours and tones, near-black/dark/S0 shares, value bands, base ΔL/ΔHue, ledges, taper, 8-yaw silhouette constancy, side/front ratio, pieces, ground contact |
| `r6_boards.py` → board-01, board-02 | boards; client captures cached in `work/cap/` |
| `data/tree-light-variants.json` (`work/light_strip_stats.py`) | our tree's lit luminance under 7 real ambient/contrast pairs |
| `ui/heldout.py`, `ui/osrs_ui_ext.py`, `ui/out/` | Part B: rebuilds (pass A osrs_ui only, pass B + ext), pixel diffs, uicheck, board-03 |
| `ui/scout_ui.py`, `ui/dump_state.py`, `work/scout*` | choosing the unseen panels (draw and dump rev-239 census states) |

```
P="{PYTHON} -I -B -W ignore"
$P r6_measure.py ; $P r6_boards.py 1 2 ; $P work/light_strip_stats.py ; $P ui/heldout.py
```

## Part A in brief (details in SCENERY-MASTERY-V2.md)

**Why the Strong Rift Obelisk can still improve.** The real figures are for 8 real 2022–2025 architecture pieces.

| measure | Obelisk | real median | real range |
|---|---|---|---|
| side/front width (upper 70%) | **0.22** (a slab edge-on) | 0.98 | 0.53–1.00 |
| 8-yaw silhouette constancy | 0.47 | — | 0.71–0.92 |
| colours (seen) | 18 (16) | 8 (7.5) | — |
| S0 grey | 63% | — | — |
| light r² | 0.31 | 0.60 | — |
| flat faces | 16% | 0% | — |
| lit L p50 | 17 | 28.5 | — |
| concave (carving) share | 0.071 | 0.108 | 0.06–0.18 |

This quantifies the owner's own note, [quoted words withheld].

**Brazier.** It has 58% flat faces, 41 colours (34 seen), 13 main-stone tones, light r² 0.21 and broad planes 0.12.
Its benchmark, Cam Torum, has 7 colours, 0% flat faces, 4 tones, r² 0.37 and broad planes 0.31.

**Things the brief assumed that the data did not support on scenery:**
- **R2's exposed near-black banding** has a median of 0% on real architecture. Only the Wardens pillar uses black,
  as a material.
- **"Tinted neutrals"** vary from 0% to 98% S0 grey. The Column of Kourend is 98% S0.
- **"Mossy, sand-dusted plinths"** appear on 0 of 8 as a gradient. Real bases are either the same stone, ledge-aligned
  painted plinth steps (Maximus), or a ground apron (Necropolis rings, the Wardens shadow plate, the DT2 rubble).
- **ENV-CRAFT's "0 of 20 scenery use a texture"** is contradicted. The 2024 Varlamore oak 51772 is **87% textured**.

**Organic.** On every numeric measure our proof tree sits inside the real ranges: colours, tones, lit value, light
share, ground contact. Its gap is shape, and board-02 shows it:
- one lumpy crown, where real trees have 29–38 overlapping tufts or tiers (silhouette ledges: ours 10, cypress 35,
  pine 23);
- a uniform trunk with a root blob.

**The ambient/contrast lever is small.** Seven real definition pairs move our tree's mean lit luminance only 51 → 75
of 255.

## Part B in brief (details in UI-GENERALIZATION-REPORT.md)

The three panels are unseen: they are outside R4's study set, its v2 held-out set, its calibration pool and its HUD
references.

| panel | osrs_ui only | + osrs_ui_ext (7 primitives) |
|---|---|---|
| 481 TOA_HUD (raid HUD) | **0 px** of 9,148 | 0 px |
| 775 TOA_SCOREBOARD (tabbed, scrolling modal) | **70.6%** differ (103,940 px) | **0 px** of 147,136 |
| 968 MYQ6_INTEGRITY_BAR (compact widget) | **7.2%** differ (742 px) | **0 px** of 10,318 |

**The shipped builder generalizes to 1 of 3 unseen panels.** The missing primitives:
- translucent rect;
- line or rule;
- raid-era three-slice tabs, whose active label is amber, not white;
- scroll container and scrollbar;
- a generic 191511-outline box;
- a free-text bar value;
- an overlay root.

**Real panels also break two builder rules:**
- no-overlap: text boxes overlap by 1–2 px;
- no-clip: a timer label overruns its box by 5 px.

**uicheck false alarms on real panels:**
- it FAILs real 775, because it treats scroll clipping as a defect;
- it WARNs real 481, because its frame rule does not fit a frameless HUD.

**Both passes were written with the real component dump open.** This is a test of what the builder can express, not of
blind authoring.

## Visual inspection of the three boards (done at full resolution)

### board-01-scenery-carving-and-banding.png

**What reads correctly:**
- In the SILHOUETTE ×8 column, the obelisk's 90°/270° views are thin needles. Every real piece stays a mass from all
  angles. The Brazier does too.
- The lit SIDE column shows the same thing in the client.
- **CAP strip, Wardens and Fortis:**
  - Wardens: one big gold block cap.
  - Fortis: an undercut stepped capital, with a painted star inlay on top, a teal band and a green acanthus ring.
  - The obelisk crown is about 12 thin spikes.
- **BASE strip:**
  - Maximus: stripes, each on one plinth step.
  - Necropolis: concentric ground-apron rings.
  - Wardens: a translucent shadow plate.
  - Our obelisk's base is a uniform dark grey stepped plinth with many thin step faces.
  - The Brazier's base is a fine-faceted blue-grey slab.

**Gaps on this board:**
- The unlit columns come from my orthographic raster, not the client. Their view angle roughly matches the client's
  yaw 22 but is not identical.
- The lit captures are at game-like focal, so the 3× detail is only in the strips, which come from the unlit raster.
- The animated pieces (Obelisk, Cam Torum) are drawn at client cycle 4, one moment of their motion.

### board-02-organic-and-lighting-mastery.png

**What reads correctly:**
- Cypress and pine are tiered and notched. The pine's trunk is thin, with flared root cards.
- Our tree is a single rounded crown on a straight trunk.
- The oak's magenta checker shows how much of it is textured. Its lit columns show the leaf texture.

**Gaps on this board:**
- In the lighting strip the seven variants look nearly identical at board size. The difference is only in the
  numbers (`data/tree-light-variants.json`).
- The BASE strips of low, wide pieces (rock, vine, roots) are thin slivers and carry little information.
- The real-crystal row (46701) is mostly a stone support. The purple crystal is a small part, so it is a weak crystal
  reference.
- There is no 2024–2025 glowing-foliage piece. Strange Vine 46416 is dark, not glowing, and I did not find a better
  one by name.

### board-03-ui-heldout-proof.png

**What reads correctly:**
- All pass-B diff columns are empty.
- The 775 pass-A diff is a magenta table body, tab strip and underlines.
- The 968 pass-A diff is the two outlines only.
- In pass A the wrong tabs are visible as grey pills.

**Gaps:** none at pixel level in pass B. The gaps are in process: the rebuilds were not blind, the ext primitives are
proven on one panel each, nothing went through TSPS, and nothing is scripted.

## What I checked, and what I did not

**Checked:**
- every number in the tables against `data/measure.json`;
- the client captures, which come from the real harness;
- the pixel diffs on two backgrounds;
- uicheck on 6 builds and 3 real panels;
- the boards, by eye;
- no writes outside the R6 folders.

**Not checked:**
- **Any owner judgment.**
- **Any rebuilt or improved scenery asset.** R6 proposes the Obelisk, Brazier and tree v2 changes but built none of
  them, so no rule here has been tested on an asset.
- **The organic metrics.** Canopy grammar is shown, not measured.
- **The 242/TSPS forms of the three panels.**
- **The light direction of the numeric "lit L".** It comes from env_study's port of the loc light, not from client
  pixels.

## Recommendation to the Teacher

1. **Obelisk v2 as the falsification test.** Change it in the order S1, S5 (cap and grooves), S2 + S3 + S4, then S6.
   - S1: deepen the side.
   - S5: the cap and the grooves.
   - S2, S3, S4: 8–10 colours, all smooth, lifted value.
   - S6: thick collars instead of lines.

   Put it to the owner beside the shipped one, from four sides.
2. **Brazier: a same-mesh repaint test.** Make it all-smooth and use 10 colours with 3–4 tones, against the shipped
   paint. It is cheap, and it tests S2 and S3 directly.
3. **Tree v2.** Build a tufted, tiered crown and a tapered trunk. Optionally make a textured leaf-card variant and test
   O5 against an untextured one.
4. **UI.** Merge the seven ext primitives into osrs_ui only after an author who has not seen the panels rebuilds a
   *fourth* unseen panel (for example 754 GIANTS_FOUNDRY_HUD or 437 TEMPOROSS_HUD) with them, blind. Fix uicheck's
   scroll-clip and frameless-HUD rules first.
