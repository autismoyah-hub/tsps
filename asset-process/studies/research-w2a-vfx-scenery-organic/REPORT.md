# REPORT: research track W2-A: restrained raid VFX, multi-floor telegraphs, cool carved architecture, organic scenery

2026-11-28. Map topics D5.1, D5.2, D5.3, D6.1 and D6.2.

**Everything here is UNTESTED and nothing is acceptance.** No asset was built or changed. Every rule waits for the owner's
judgment of an asset built to it.

Where things are:
- Build folder: `{ROOT}/studies/research-w2a-vfx-scenery-organic/`.
- Boards: `{ROOT}/render/research-w2a-vfx-scenery-organic/`.

Tools and versions:
- Cache revision 239, via `val-v7b-raid-vfx-v2/cache-4`, read only.
- The client harness `arena_view.exe`: world spots, projectiles, actor spots, locs.
- The research-effects2 loc harness, via R6 `client_lit`.
- Imported read only: R4 `vfx.measure` / `vfx.summary`, R6 `r6lib` / `r6_measure`, `env_study`.
- Python 3.13.17, NumPy 2.5.5, Pillow 13.0.0, OpenCV 5.1.0, SciPy 1.18.1. Blender was not needed.

What I did not use or touch:
- No paid API, no image generation, no GPU, no external upload.
- Nothing written outside the two W2-A folders. I checked file times after the run: R4, R6, v7b, v4, research-effects /
  effects2, env-craft, W1-A, the obelisk build and `tools/` all have 0 files newer than this track's start. The only
  other recent changes are the parallel W1-C / W2-B / W1-proof folders.

## Deliverables

| file | what |
|---|---|
| `RESTRAINED-RAID-VFX-MASTERY.md` | Parts 1–2 (D5.1–D5.3): white / heat-ladder / breakup / residue grammar over 52 visible real effects; Cleave v3 and Nova v3 blueprints; 4-floor telegraph test; beams, mortars, auras |
| `COOL-CARVED-ARCHITECTURE.md` | Part 3 (D6.1): 44 real landmarks vs Obelisk v1 / v2; rules A1–A6; Obelisk v3 blueprint and a 4-way single-variable test plan |
| `ORGANIC-SCENERY-MASTERY.md` | Part 4 (D6.2): 53 organic pieces; two canopy builds, texture ids / UV span / brightness dial, trunks, ground contact, rocks, crystals, water; rules O1–O6 |
| `w2alib.py` | client scene rendering (cached), floors, heat classes, silhouette breakup, residue radial measures |
| `p1_vfx.py` | Part 1: 58 effects + bare twins → `data/p1-vfx.json` |
| `p2_floors_archetypes.py` | Part 2: 13 telegraphs × 4 floors; 9 beams, 12 mortars, 14 auras → `data/p2-floors.json`, `data/p2-archetypes.json` |
| `scen.py` | Parts 3–4: subjects, 8-yaw silhouettes, openings, crown, relief, paint, organic measures; client captures → `data/p3-arch.json`, `data/p4-organic.json` |
| `summarize.py` | aggregates quoted in the documents → `data/summary.json` |
| `boards.py`, `pilchart.py` | the four boards. Charts are drawn with Pillow because the project venv has no matplotlib; I did not modify the shared venv. |
| `reproduce.ps1` | regenerates everything; frames are cached in `work/` (1.1 GB, private) |
| `work/probe_floors.py`, `work/scout_locs.py`, `work/patch_charts.py` | floor choice, loc census, a one-off board edit (already applied) |

| board | size | content |
|---|---|---|
| `board-01-restrained-raid-vfx.png` | 2560 × 8902 | A: 58 effects at peak, one scale. B: 10 life strips (ours + 8 real). C: heat-ladder bars + 2 scatters. D: 26 residues. E: 13 telegraphs × 4 floors. |
| `board-02-beams-mortars-auras.png` | 2666 × 3705 | A: 8 beams (the crystal charge beam drew nothing). B: 12 mortar trail composites + landings. C: 13 on-player auras (Olm burn drew nothing). |
| `board-03-cool-carved-architecture.png` | 2560 × 4730 | A: 3 charts. B: 46 pieces × (lit 22°, lit 112°, unlit wire) + measures. |
| `board-04-organic-trees-rocks-water.png` | 2560 × 5611 | A: 7 texture tiles in use. B: 3 charts. C: 53 pieces × (lit, lit side, wire). |

## Headline findings (details and tables in the three documents)

**D5.1: [quoted words withheld] is white and slab, not size.**
- Cleave v2's height (1.62×), width and flash (×3.5) are inside the real range. Real median height 1.61×; flash up to
  ×3.7.
- **Its rendered white is the outlier.**
  - Real effects: 0% white-hot pixels at peak (median), 5% at p90.
  - Real fire: 0% (p90 0.3%).
  - Cleave v2: 63%, spanning 100% of its width. Nova v2: 92%.
- **The real fire models top out at HSL16 L 88, fully saturated:** 12 of 12. That renders as gold. Ours top out at
  L 100, which renders white.
- Real fire at peak renders as gold 19%, orange 53%, ember 23%.
- **Real fire is broken into tongues:** fragments p50 5.5, solidity 0.35. Cleave v2 is ONE smooth silhouette (solidity
  0.51); Nova v2's column is one cone (0.85).
- **Real floor residues are ragged at the edge:** jag p50 0.08. Nova v2's ring has jag 0.01.
- **R4's C2 [quoted words withheld] rule is corrected:** the L 86–88 s7 faces it cited render saturated gold, not white.

**D5.2: floor independence.** I tested 13 warnings on four real floors: Fortis sand, Verzik stone, Ba-Ba red
terracotta and the Inferno.
- **Only pale, off-hue markers or value-dual markers keep edge contrast ≥ 20 on all four:** Amoxliatl ice (min 64),
  Verzik safe zone, Vardorvis, the Doom mound.
- **One-sided marks fail.** The Yama dark-hole portal is not drawn at all on Verzik stone.
- **Floor-hued marks fail:** gold on sand, red on terracotta.
- **Nova v2 fails on terracotta:** edge 2.
- The [quoted words withheld] framing hypothesis is not what the reals do: the rim polarity just follows the floor.
- Rule R-F1: a dark body AND a pale rim.

**D5.3.**
- **Beams:** Doom's long beam is head / middle / end segment spots (6 c each), refired per tile. Sunfire is one
  1,783-face vertical spot with 9 priority levels and white confined to a narrow shaft.
- **Mortars:** compact spinning bodies, a separate landing spot 0.8–2.4× player, rendered hot ≤ 15%. Cleave v2's wave is
  28% hot in flight.
- **Lasting auras** cover ≤ 30% of the player: translucent, priority 9–11, rotate + scale motion. Opaque shells are
  ≤ 24 c flashes.

**D6.1: Obelisk v1 is cool because it is an outlier.**
- **Its drama measures are extreme:**
  - the largest framed opening (68%; real p90 12%);
  - the most crown points (6; real p90 3);
  - a sharp crown taper (0.25).
- **v2 moved all three to the median** (28% / 2 / 0.95) and lost the owner's vote.
- **v1's real weaknesses:**
  - thin from the side: 360 massing 0.51 < real p10 0.56, and 0% side opening;
  - shallow carving: concave 0.071 = real p10; carved reals reach 0.16–0.23;
  - untinted grey stone: 64% S0 vs a real median of 1%.
- Obelisk v3: keep v1's silhouette, frame the crystal on both axes, carve rune panels, and retint the grey to a
  violet-charcoal s1–2 family. Test it as 4 single-variable variants.

**D6.2: Varlamore uses two canopy builds.**
- **Broadleaf:** 3–8 low-poly lumps wrapped in a cut-out leaf tile (tex 8 / 90 / 203, 19–34% transparent texels, one
  repeat per 54–144 units). The oak 51772 is 114 faces with only 42 textured. The textured face's L is a brightness dial:
  127 sunlit, 18 shade.
- **Conifer / cypress:** 20–40 untextured faceted clusters in 6–10 value steps.
- **Trees are NOT sunk** (0 u). Logs, pools, waterfalls and outcrops are (10–50 u).
- Trunks flare (p50 1.5×; conifers 4.7–5×) and twist (p50 92°).
- Rocks: 2–4 ledge levels, untextured.
- Crystals: 1–2 pale colours at alpha 75–200.
- Waterfalls: nearly opaque animated sheets with foam. No scrolling texture was seen.
- No lava piece was measured.

## Departures from the brief, and why

1. **ToA Wardens red-tile floor → ToA Ba-Ba red terracotta.** The Wardens obelisk room is on plane 1, and `arena_view`'s
   `spot` command always places on plane 0. I did not modify the shared client. Ba-Ba's floor is warm/red, ToA, plane 0.
   I added the Inferno as a fourth (hot) floor.
2. **Verzik test tile moved 4 tiles west** of the room centre. The first run put the effect on the purple carpet, not on
   stone. Re-run.
3. **Mortar arcs are our staging:** height 90 → 0, slope 40, 60 c. The real server arcs are not in the cache.
4. **Beams:** the first wide camera (distance 2300) left small beams under the 200 px visibility floor. I re-ran them at
   the R4 camera and cropped each row to its own extent.
   - The Fortis crystal *charge* beam 2689 draws nothing on a tile; its real staging is from the arena pillars.
   - Zebak roar dust 2184 drew nothing on a tile.
   - Olm burn-with-me 1351 did not draw on the player.
5. **Sol Heredit:** measured through the Fortis set: sunfire, crystal beam, melee spot 2669, javelin, clap, totem,
   explosion. Sol's own triple-attack telegraph 2667 was left out, as in R4: it draws as sparks on a tile.
6. **Counts:** the brief asked for ≥ 30 per part. Measured:
   - Part 1: 54 real effects (52 visible);
   - Part 2: 13 telegraphs × 4 floors, 9 beams, 12 mortars, 14 auras;
   - Part 3: 44 real landmarks;
   - Part 4: 53 organic pieces.

## Visual inspection (each board read at full resolution, in slices)

**Board 01.** Section A shows the gap plainly:
- Our Cleave v2 is a white-gold crown of a few large smooth triangles. Nova v2's release is a solid white cone filling
  the disc.
- The Yama, Branda and Akkha fire beside them is small saturated orange tongues with dark specks. Most real effects
  are smaller and more fragmented.
- Section B: Nova v2's residue is a clean thin ring. Yama leaves a crimson starburst.
- Section E: the Yama portal on Verzik stone is labelled NOT DETECTED, and the crop shows nothing there. On Ba-Ba
  terracotta Nova v2's gold lip is hard to find.

Gaps on board 01:
- The Colosseum final-boss explosion 2724 peaks as a huge brown dust cloud (its scale is 300). It is a death effect,
  shown as measured.
- The 7-column life strips crop by the effect's union box, so tall beams lose their top.

**Board 02.**
- Sunfire's white shaft is narrow, with a floor spark.
- Doom's beam segments are red rib arcs.
- Mortar trails show the real bodies saturated in flight. Ours is the only white upright sail in the row.
- Auras: Yama immunity spirals, the Olm heal ring and the Leviathan buff are thin translucent rings. The Verzik and
  smoke-devil shields are solid blobs for 14–24 c.

Gap on board 02: the Yama meteor projectile is huge in our arc (it is a falling boulder). The arcs are not the game's.

**Board 03.**
- v1 vs v2 lit and wired: v1's spiked crown and open arch against v2's blocky twin-pillow top.
- Varlamore obelisk 55299: tapered, deep glyph relief, purple glow lines. It is the nearest carved-obelisk reference.

Gaps on board 03:
- The three wall shrines show an edge in their side views.
- The Yama glowing portal and the icy elements are sparse sparkles at cycle 4.

**Board 04.** The magenta-checker wires make the two canopy builds obvious:
- oak, jatoba, camphor, ironwood: big textured lumps;
- cypress: dense untextured facets.

Gaps on board 04:
- Acacia and stonepine are flat canopy disks.
- "Pine 57161" is a stump.
- Waterfall 45398 is a dry ravine.
- The Infernal rift is a portal, so it is labelled NOT lava.

## What I checked, and what I did not

**Checked:**
- Every number quoted in the documents, against `data/*.json` and `summary.json`. Two architecture figures were
  corrected during the check: A6's face density and the side-opening quantiles.
- Textured-face alpha, directly on 5 textured trees: 0 overlap.
- That the "ours" frames on board 03 mark only Obelisk v1 / v2 (a bug flagged the real obelisk 55299; fixed).
- No writes outside the W2-A folders.

**Not checked:**
- **Any owner judgment.**
- **Any built v3** (Cleave, Nova, Obelisk) or rebuilt tree / rock. Every blueprint is a proposal.
- Other cameras, pitches and yaws for the VFX.
- The game's real projectile arcs.
- Sequence-driven alpha on the opaque shield spots in-game.
- Lava.
- Animated water or texture motion over time.
- The UV span convention against the client's `texture_uv`.

## Recommendation to the Teacher

1. **VFX first, as single-variable proofs.** These are the cheapest and most decisive. Show each against v2 on Fortis
   sand:
   - (a) a **Cleave v3-paint**: v2's mesh, fire ladder R2, no L 100 faces except ≤ 5% leading edge;
   - (b) a **Cleave v3-shape**: v2's paint, the slash shattered into 5–8 tongues;
   - (c) the same two for the Nova: a narrow shaft + tongues; a cracked starburst residue.

   The owner's pick tells whether white or slab carried [quoted words withheld].
2. **Nova warning:** add the pale outer rim (R-F1). Re-run `p2_floors_archetypes.py floors` with the new loc and check
   the edge is ≥ 20 on all 4 floors before showing it.
3. **Obelisk v3 as 4 variants from v1:** retint only; four-sided frame; carving; all three. The retint-only variant
   costs no geometry and tests whether "texturing" meant paint.
4. **Organic:** a blind rebuild of oak 51772 (≤ 150 faces, tex 8 + 60) and one Stranglewood rock before any original
   tree.
5. **Open gap:** a lava study. Find a real lava pool or loc by texture 40 (W1-A list) and measure it with `scen.py`.
