# RESTRAINED-RAID-VFX-MASTERY: spectacular yet restrained, floor-proof telegraphs, beams, mortars, auras

Wave 2, track W2-A, map topics D5.1, D5.2 and D5.3. Private: revision-239 cache-derived. **Every rule here is UNTESTED.**
None becomes method until the owner judges an asset built to it.

Why this track exists (Sitting `2026-11-30-j`):
- **Eclipse Cleave v2: Close.** *[quoted words withheld]*
- **Solar Nova v2: Usable.** Its broad white core washed out the amber shell. Its residue was a plain, even circle.

Boards (private):
- `render/research-w2a-vfx-scenery-organic/board-01-restrained-raid-vfx.png`:
  - A: 58 effects at peak, one scale;
  - B: life strips;
  - C: charts;
  - D: residues;
  - E: the 4-floor test.
- `board-02-beams-mortars-auras.png`.

Data:
- `data/p1-vfx.json`: every cycle, per-effect measures, model ladders;
- `data/p2-floors.json`;
- `data/p2-archetypes.json`;
- `data/summary.json`: the aggregates quoted below.

## Method

- **Renderer.** Every picture and every pixel measure comes from the revision-239 client's own world-spot, projectile and
  actor-spot paths (`arena_view.exe`).
  - The cache is `val-v7b-raid-vfx-v2/cache-4`, opened read only: revision 239, plus Sitting i FX, plus Nova v2 and
    Cleave v2.
  - The stage is R4's, unchanged: Fortis tile (1826, 3102); yaw 16080, pitch 128, distance 1400; 1024 x 668, focal 512.
  - A stock player 3 tiles west (72 px tall) and Kaelith v2 to the north are the yardsticks.
- **Bare twin.** Every cycle has a bare twin. The effect is |frame − bare| > 36, summed over RGB, which is R4's
  `vfx.measure` / `vfx.summary`, imported read only.
- **The set: 58 effects.**
  - **4 ours:** Nova i, Nova v2, Cleave i, Cleave v2.
  - **54 real,** across 13 sources:
    - Fortis / Sol Heredit: 7
    - Yama: 7
    - ToA (Wardens, Zebak, Akkha, Kephri, Ba-Ba): 12
    - ToB Verzik: 6
    - CoX Olm: 4
    - DT2 (Leviathan, Vardorvis, Duke, Whisperer): 6
    - Nightmare: 1
    - Doom: 5
    - Moons: 1
    - Hueycoatl: 1
    - Muspah: 1
    - Branda: 1
    - Amoxliatl: 1
  - **52 were visible.**
    - Zebak roar dust 2184 drew nothing on a tile.
    - Olm burn-with-me 1351 drew too small on a tile.
- **New measures, added to R4's.**
  - **White-hot share:** effect pixels with L > 215, plus a stricter class with L > 215 and S < 0.35.
  - **Core width:** white-hot bbox width ÷ effect bbox width.
  - **Heat classes:** the rendered colour of each effect pixel: white-hot, gold, orange, crimson, ember, cool, neutral.
  - **Silhouette breakup** at the max-height frame:
    - solidity: area ÷ convex hull;
    - fragments: components ≥ 12 px;
    - spikes: convexity defects > 4 px.
  - **Residue outline** at 85% of the way from peak to the last frame:
    - radial cv: std ÷ mean of the outline radius;
    - jag: mean step between neighbouring 5° bins.
  - **Model-side HSL16 ladders,** area-weighted over the drawn faces of every spot model.

## 1. D5.1: what "Jagex restraint" measurably is

### 1.1 Size and flash are NOT where Cleave v2 overshoots

| | real 52 (p10 / p50 / p90) | Cleave v2 | Nova v2 |
|---|---|---|---|
| max height × player | 0.58 / **1.61** / 4.14 | 1.62 | 2.01 |
| max width × player | 0.58 / 0.86 / 2.59 | 1.58 | 1.78 |
| flash (peak ÷ 6 c before) | 1.03 / 1.15 / 2.16 | 3.51 | 2.02 |
| warning lead (c) | 6 / 27 / 102 | 48 | 56 |

- Cleave v2 is exactly median height.
- Its flash (×3.51) is high, but real strikes also reach that range:
  - Wardens ×3.16;
  - Olm shockwave ×3.69;
  - Muspah ×3.32.
- Spectacle by size and flash is therefore within Jagex range. The [quoted words withheld] verdict is about something else.

### 1.2 White: the single biggest gap

| | real 52 | real fire subset (14) | Cleave v2 | Nova v2 |
|---|---|---|---|---|
| white-hot share at peak (L > 215), p50 / p90 | **0% / 5%** | **0% / 0.3%** | **63%** | **92%** |
| hot region width ÷ effect width | (only 6 have any) | 0 | **1.00** | **0.93** |
| model: highest painted L on a saturated (s ≥ 5) face, p50 / p90 | 86 / 115* | **88 / 88** | 100 | 100 |

\* The p90 of 115 is lightning and ice, not fire. The values above L 100 are Wardens 2197/2198, h32 s0–1 L97–119, and
Vardorvis 2510, h40 s0 L109–119.

- **Only 2 of 52 real effects exceed 30% white-hot pixels:** the Fortis sunfire beam and Verzik P2 lightning. Both are
  lightning.
- **Only 6 exceed 5%:** sunfire, crystal beam, Akkha enrage orb, Verzik lightning, Duke melee tile and Hueycoatl slam.
  All are cool or neutral energy, never fire.
- **Fire never turns white in the client.**
  - The top fire step in every real fire model is HSL16 `x/7/88` (h 5–7, fully saturated, L 88). It renders as rich
    gold, not white.
  - Exactly one fire model goes above L 90: the Kephri scarab explosion 2148, a grey h63 s0 L109 smoke puff.
  - Our ladders top out at `9/7/100` (Nova column 38% of the area; Cleave wave 22%; impact 36%). At L 100 s7 the client
    renders near-white. That is the whole washed-out look.
- **Correction to R4 rule C2 (UNTESTED either way).** C2 said: [quoted words withheld].
  - The real s7 L86–88 faces it measured render as saturated gold, not white.
  - v2 translated "near-white" into broad L 100 surfaces and overshot.
  - The measured rule: **fire tops out at L 88. White (L ≥ 95) belongs only to a thin lightning/beam shaft.**

### 1.3 Heat ladder: what real fire is made of at peak (rendered pixels, mean of 14 fire effects)

| white-hot | gold | orange | crimson | ember | cool | neutral |
|---|---|---|---|---|---|---|
| **0%** | **19%** | **53%** | 4% | **23%** | 0% | 1% |
| Cleave v2: 39% | 26% | 31% | 0% | 0% | 0% | 0% |
| Nova v2: 91% | 3% | 6% | 0% | 0% | 0% | 0% |

The fire set: Yama ×2, Yama skull, voidflare, fire wall, flaming rock, Branda AoE, Akkha burn, Fortis javelin fire, Doom
explosion / slam / rock, Kephri scarab, Zebak jug.

**Model ladder, the shared Yama / Branda fire family.** It is the same for 3251, 3253, 3255, 3267 and 3214:

```
7/7/88  ~5-15%    brightest gold (never above L 88)
6/7/88  ~20-45%   gold-orange body
5/7/80  ~20-30%   orange
4/7/78  ~7-30%    deep orange
2/7/78  ~1-9%     red-orange licks
2/7/33  ~1-8%     dark crimson ember
1/6/24, 1/4/20    ~3-5% each   charred
0/0/0   ~11-14%   black soot specks (Yama impact / skull)
```

- Transparency is layered:
  - Yama impact 3255 and skull impact 3251 use six alpha steps: 50 / 75 / 100 / 125 / 150 / 175.
  - Fire wall and flaming rock use 50 / 100.
  - Opaque share is 74–82%.
- Priorities are layered too. Yama 3255 uses `[0, 1, 2, 4, 5, 10]`; ours are all 0.
- Real fire models carry 9–15 colours over 900–2,000 faces. Ours carry 3–4 colours over 284–828 faces.

### 1.4 Silhouette breakup: why Cleave v2 reads "sail-like"

| at the max-height frame | real 52 p10 / p50 / p90 | real fire 14 p50 (p10–p90) | Cleave v2 | Nova v2 |
|---|---|---|---|---|
| fragments (≥ 12 px) | 1 / 2 / 8.9 | **5.5** (1.3–14) | **1** | **1** |
| solidity (1 = one convex slab) | 0.09 / 0.38 / 0.74 | **0.35** (0.06–0.58) | 0.51 | **0.85** |

- **Cleave v2 is one connected silhouette.** A few broad, smooth, triangular blades fan from a single base. Board 01 B
  shows its PEAK and peak+ frames: a white-gold crown of big triangles.
- **Real fire is many separate tongues and shards with gaps:**
  - voidflare: 36 fragments, solidity 0.03;
  - flaming rock: 9 / 0.07;
  - skull impact: 4 / 0.05;
  - fire wall: 3 / 0.09.
- **Nova v2's release is one solid cone,** solidity 0.85, the most convex of every hot effect.
- **Real single-piece effects with solidity > 0.5 exist,** 11 of 52. They are all small (≤ 1.3× player) or floor
  marks: Sol melee, Duke tile, Akkha burn, Verzik acid, the Doom mound. None is a tall bright release.

### 1.5 Residue: ragged, not geometric

| floor residue (17 real) | p10 / p50 / p90 | Nova v2 scorch | Cleave v2 gouge |
|---|---|---|---|
| radial cv (0 = clean circle) | 0.08 / **0.18** / 0.33 | **0.08** | 0.62 (a sliver) |
| jag (edge raggedness) | 0.04 / **0.08** / 0.13 | **0.01** | 0.20 |
| spikes | 0 / 1 / 4 | 0 | 0 |
| dL vs sand | −78 / **−29** / +22 | −37 | −36 |

- **Real floor marks may be round overall.** Doom 0.08, Doom slam 0.07, blood pool 0.07.
- **But every real one has a broken edge** (jag ≥ 0.04). Nova v2's ring has jag 0.01: a compass-drawn outline.
- The Yama impact leaves a crimson starburst decal. Board 01 B shows its PEAK, peak+ and fade frames.

### 1.6 Rules (all UNTESTED)

| # | rule | Cleave v2 | Nova v2 | real |
|---|---|---|---|---|
| R1 | **White ≤ 10% of a fire effect's pixels at peak.** White-hot (L > 215) only on a thin shaft ≤ 0.35 of the effect width. | 63%, width 1.0 ✗ | 92%, width 0.93 ✗ | fire p90 0.3%; all 52 p90 5% |
| R2 | **Fire ladder tops out at HSL16 L 88, s7.** Never paint broad fire faces L ≥ 95. Use 7/7/88 → 6/7/88 → 5/7/80 → 4/7/78 → 2/7/78 → 2/7/33 → 1/6/24 → soot. | top 9/7/100 ✗ | top 9/7/100 ✗ | 12 of 12 real fire models top at 88 |
| R3 | **Rendered heat mix at peak ≈ gold 15–25%, orange 45–60%, ember / dark 15–25%.** | 26 / 31 / 0 ✗ | 3 / 6 / 0 ✗ | 19 / 53 / 23 |
| R4 | **Break the silhouette.** A tall fire release ≥ 1× player is ≥ 4 separate tongues or shards (fragments ≥ 4, solidity ≤ 0.45). No big smooth triangles. | 1 / 0.51 ✗ | 1 / 0.85 ✗ | fire p50 5.5 / 0.35 |
| R5 | **Layer the transparency.** 3–6 alpha steps (50–175) on the outer shell. Opaque share 70–85%. 3–6 priority levels so the bright core draws over the shell. | 2 steps, prio 0 ✗ | 1 step, prio 0 ✗ | Yama 6 steps, prios [0, 1, 2, 4, 5, 10] |
| R6 | **Ragged residue.** Floor scorch radial cv 0.12–0.35 and jag ≥ 0.06, with ≥ 3 spikes, dL −25…−60. | sliver | 0.08 / 0.01 ✗ | p50 0.18 / 0.08 |
| R7 | **Keep the spectacle levers.** Height 1.2–2.0×, flash ×2–3.5, lead 25–60 c are all within real range. Do NOT shrink these to [quoted words withheld]. | ✓ | ✓ | |

## 2. Upgrade blueprints

### Eclipse Cleave v3 (from v2; keep the motion, timing, height and arrival burst)

1. **Repaint first, as a single-variable test.** Change the ladder only, on the same mesh:
   - `9/7/100` faces → `7/7/88`;
   - `6/7/75` → `6/7/88` and `5/7/80`;
   - `5/7/53` → `4/7/78`, with the trailing third `2/7/33` → `1/6/24`.
   - Keep at most 5% of the faces, the leading-edge strip only, at `9/7/96`.
   - Target at peak: white-hot ≤ 10%, gold 15–25%, orange 45–60%, ember ≥ 15%.
   - This alone tests R1–R3.
2. **Shatter the slash sheet.** Cut the upright amber slash into 5–8 tapered tongues with 10–30 unit gaps and notched
   trailing edges.
   - Vary the heights: tallest 1.5×, shortest 0.6× player.
   - Target at the max-height frame: fragments ≥ 4, solidity ≤ 0.45.
   - Keep the crescent's clean leading arc. The owner liked the clean crescent in Sitting i.
3. **Layer it.**
   - Add an outer shell copy of each tongue, scaled ×1.15 at alpha 125–175.
   - Set the bright core strip to priority 10 and the shell to 0–5.
   - Raise the colours from 4 to 8–12.
4. **Impact (spot 4254).**
   - Keep the 7 rays, but make them saturated orange tongues (tip 2/7/33). Today they are 100% opaque and 36% at L 100.
   - Add a crimson starburst floor decal under them, Yama 3255 style, with jag ≥ 0.06.
   - The chips: 5/7/80 → 1/6/24 rock colours plus 0/0/0 soot specks.
5. **Gouge.** Replace the dark sliver with a ragged scorch star (R6) that fades over 30–40 c.

### Solar Nova v3 (from v2; keep the dark disc, the pale contracting iris, the 56 c lead and the ×2 flash)

1. **The release column is too fat and too white.**
   - Shrink the white-hot shaft to ≤ 0.5× player wide. Sunfire's whole beam is 0.9× player wide.
   - Wrap it in 6–10 separate saturated gold/orange flame tongues rising 0.8–1.6× player.
   - Target at peak: white-hot ≤ 25% (it is lightning-like only in the shaft), gold + orange ≥ 50%, fragments ≥ 4.
2. **Ladder:**
   - shaft `9/7/100` on ≤ 15% of the area;
   - shell `7/7/88` → `6/7/88` → `5/7/80` → `4/7/78`;
   - tongue tips `2/7/33`.
   - Alpha shell steps 75 / 125 / 175. Priorities: shaft 10, tongues 4–5, shell 0.
3. **Residue.**
   - Replace the clean ring (cv 0.08, jag 0.01) with a cracked starburst scorch: 8–12 irregular rays, cv ≥ 0.15,
     jag ≥ 0.06, spikes ≥ 3, on the charcoal-violet base `43/1/10–16`.
   - Add 6–12 ember specks `2/7/33`, `1/6/24` that dim over 30–40 c. Akkha orb 2260 has 11 spikes; Yama 3255 has a
     starburst.
4. **Floor-proof the warning** (section 3): add a thin pale outer rim, as R-F1 says.

**Test plan.** Show v2 beside the three variants below, each changing one thing, on Fortis sand with the R4 camera:

| variant | changes only |
|---|---|
| v3-paint | ladder: R1–R3 |
| v3-shape | silhouette: R4 |
| v3-full | everything |

Do this for both the Cleave and the Nova. The owner's choice tells which of white or slab carried [quoted words withheld].

## 3. D5.2: floor-independent telegraph legibility (4 real floors)

Floors, all real map squares on plane 0:
- **Fortis Colosseum sand:** bright, L ≈ 150.
- **ToB Verzik Vitur stone:** dark, L ≈ 25. The test tile was moved 4 west of the room centre so it is off the purple
  carpet.
- **ToA Ba-Ba red terracotta tile:** warm / red.
- **Inferno floor:** hot orange-black, L ≈ 139.

The Wardens obelisk room (red tile) is on plane 1. `arena_view`'s `spot` command always places on plane 0, so real
spots could not be drawn there. Ba-Ba's floor replaced it.

**Edge contrast** = |L(effect border band, 3 px inside the edge) − L(floor ring just outside)|. Median over 5–7
warning-phase frames.

| telegraph | Fortis | Verzik | Ba-Ba | Inferno | min | holds on all 4 (edge ≥ 20)? |
|---|---|---|---|---|---|---|
| **ours Nova i** | 2 | 118 | 17 | 17 | 2 | ✗ |
| **ours Nova v2** | 29 | 110 | **2** | 66 | 2 | ✗ (camouflaged on terracotta) |
| Wardens tile + warn | 20 | 72 | 31 | 27 | 20 | borderline |
| **Vardorvis pale marker** | 35 | 132 | 66 | 23 | 23 | ✓ |
| **Doom burrow mound** | 55 | 25 | 33 | 73 | 25 | ✓ |
| Yama floor portal (dark hole) | 51 | **not drawn** (vanishes on dark stone) | 34 | 76 | 0 | ✗ |
| Leviathan 360 (cyan) | 2 | 76 | 33 | 8 | 2 | ✗ by value, ✓ by hue (Δhue 131–174°) |
| Duke melee tile | 27 | 39 | 4 | 37 | 4 | ✗ |
| Moons floor symbol (gold) | 5 | 72 | 28 | 4 | 4 | ✗ (gold on gold) |
| **Amoxliatl ice floor** (pale cyan-white) | 76 | 172 | 109 | 64 | **64** | ✓ best |
| Apmeken sight floor | 19 | 30 | 24 | 22 | 19 | borderline |
| **Verzik safe zone** (pale gold dome) | 42 | 106 | 61 | 27 | 27 | ✓ |
| Blood Moon pool | 50 | 49 | 18 | 62 | 18 | ✗ (red on red) |

- **What holds everywhere:**
  - **Pale, near-white or pale-cyan markers:** Amoxliatl, Vardorvis, the Verzik safe zone.
  - **Value-dual markers.** The Doom mound has a dark body plus an orange-lit top. It reads dark on bright floors and
    bright on dark floors.
- **What fails:**
  - **One-sided value marks.** A dark hole vanishes on dark stone (the Yama portal: not drawn at all on Verzik).
  - **Floor-hued marks.** Gold Moons on sand and Inferno; red blood on terracotta; Nova v2's gold lip on terracotta.
- **The 'dark border + bright inner' hypothesis is not what the real set does.**
  - Rim polarity simply follows the floor: dark rim on bright floors, bright rim on dark floors.
  - The robust real pattern is the **pale marker**, high value AND off-hue, or a dark mass with a self-lit accent.

**Rules (UNTESTED):**
- **R-F1.** A telegraph carries both extremes: a dark body (L ≤ 20) AND a pale rim or iris (s ≤ 2, L ≥ 100, or pale
  cyan h 30–36). Then either the dark body or the pale rim contrasts on every floor.
  - Test on Fortis, Verzik stone, Ba-Ba terracotta and the Inferno.
  - Target edge ≥ 20 on all four.
  - Nova v2 already has the pale iris inside, so add a 4–8 unit pale outer rim ring.
- **R-F2.** Never use the arena floor's own hue family for the warning. Gold on sand and red on terracotta fail.
- **R-F3.** The C1 test (R4) must be run per floor. A warning can pass C1 on average and still be invisible on one floor
  (Nova v2: C1 passes on all 4 by dL/hue, but its edge is 2 on terracotta).

## 4. D5.3: archetypes (board 02; `data/p2-archetypes.json`)

### 4.1 Beams

| beam | how it is built | faces | opaque | alpha | priorities | sequence |
|---|---|---|---|---|---|---|
| Fortis sunfire 2698 | ONE classic spot: a vertical white-gold shaft 4.9× player × 0.9× wide; spark at the floor | 1,783 | 86% | 25 / 50 / 100 | **9 levels, 0–9** | 150 c, no loop; transforms scale 779, alpha 559, translate 360, rotate 152 |
| Doom beam | **segments:** head 3409 + middle 3410 per tile + end 3411. Each is a **6-cycle** spot re-fired by the server every tick | 1,777 each | 90% | 100 / 255 | 5–8 | 6 c |
| Doom charge-up 3412 | gold spark swarm, 1.3× player | 579 | 69% | 100 / 255 | 5–7 | 60 c |
| Fortis crystal attack 2693 | gold spark burst on the target tile (the arena-spanning beam draws from the pillar side; not reproduced on a tile) | 1,285 | 86% | 100 / 255 | 4–9 | 123 c |
| Verzik P1 pillar 1582 | cyan translucent column, 4.3× player | 390 | **6%** | 30 / 140 | 0, 9 | 30 c |
| Akkha lightning 2256 | pale forked bolt, 1.2× player | 308 | 86% | 40 / 100 / 150 | 0, 1, 3, 11 | 30 c |
| Hueycoatl loot beam 3002 | translucent cyan shaft (reference) | 896 | 7% | 100–180 | 0–7 | 184 c |

- **A long beam is NOT one stretched mesh.** Doom lays head, middle and end segments along the tiles and refires them per
  tick.
- A single-model beam (sunfire) is vertical: a strike from above. Its white is confined to a narrow shaft, with core
  width 0.61 of the beam's own 0.9× player width.
- Sweeping beams sweep by re-firing segments along a path. The camera saw no spot whose box centre travels more than
  19 px.
- **UNTESTED rule B1.** Build a sweeping beam as 3 spot kinds (head, segment, end) of 4–8 cycles each, fired per tile
  per tick by the encounter. Each segment ≤ 1 tile long. The white shaft ≤ 0.35 of the segment width.

### 4.2 Mortars

**Staging is ours.** The arc is 5 tiles, start height 90 → 0, slope 40, 60 c. The server's real slopes and heights are
not in the cache.

| projectile → landing | proj faces / opaque / sequence | landing faces / opaque | landing H × player |
|---|---|---|---|
| Yama flaming rock 3254 → 3255 | 811 / 88% / 69 c, scale + rotate heavy | 1,982 / 80% | 1.4 |
| Yama skull 3250 → 3251 | 1,181 / 92% / 92 c | 1,531 / 74% | 2.4 |
| Verzik acid bomb 1598 → 1600 | 792 / 40% / 64 c | 288 / 15% | 1.0 |
| Olm crystal bomb 1352 → 40 | 20 / 0% / static | 932 / 3% | 2.1 |
| Zebak jug 2173 → 2192 | 828 / 100% / 90 c loop | 1,282 / 99% | 0.8 |
| Leviathan bomb 2506 → 2494 | 400 / 30% / 36 c loop 12 | 1,200 / 100% (smoke) | 1.1 |
| Doom rock 3388 → 3404 | 82 / 100% / rotate only | 1,291 / 99% | 1.1 |
| Wardens bomb 2224 | 790 / 58%, **priority 11** | — | — |
| **ours Cleave v2 wave 4253 → 4254** | 828 / 67% / — | 398 / 100% | 1.6, **hot 63%** |

- **In-flight bodies are compact:** 200–2,400 px. Yama's meteor is the deliberate exception at 20,000 px: a falling
  boulder, not a lob.
- Real mortars spin (rotate) or pulse (scale).
- The landing is a separate spot, 0.8–2.4× player, and never white.
- Real mortars render saturated, with hot ≤ 15%. The Leviathan bomb (14%) and hot sand (15%) are the brightest.

### 4.3 On-player status auras / shields

| aura | occlusion of the player (median / max) | H × player | life (c) | faces / opaque | alpha | priorities | how it moves |
|---|---|---|---|---|---|---|---|
| Yama fire / shadow immunity 3280 / 3281 | 11% / 14% | 2.5 | 30 | 1,550 / 25–31% | 10–75 | 0, 3, 4, 7, 9, 10 | rotate + scale + alpha |
| Leviathan buff 2298 | 7% / 8% | 0.5 | 32 | 768 / **0%** | 112 | 11 | translate + scale + rotate |
| Olm heal-me 1363 | 8% / 10% | 1.1 | 88 | 180 / 0% | 100 | 0 | alpha-heavy (500) |
| Apmeken sight 2134 | 28% / 29% | 0.6 | 100+ | 696 / 22% | 64–196 | 0, 4 | alpha + translate |
| Volatile staff hit 1759 | 4% / 31% | 0.6 | 76 | 242 / 1% | 90–150 | 0, 4, 9 | scale |
| Nightmare infection 2542 | 7% / 34% | 2.3 | 60 | 688 / 78% | 25–100 | 0–5 | |
| Kephri shield 2141 | 42% / 48% | 2.2 | 100+ | 1,542 / 59% | 127–134 | 4 | (boss scale) |
| Verzik poison aura 1590 / protection 1597 | **84–85%** | 1.0–1.7 | **14** | 376 / 100% | (sequence-driven alpha) | 10 | alpha only (18) |
| Smoke-devil pool shield 3139 | 95% | 1.1 | 24 | 449 / 100% | 255 | 0, 4, 10 | alpha only |
| Vardorvis spores 2524 | 79% | 1.1 | 60 | 3,053 / 100% | — | 2–10 | |

- **Persistent auras (≥ 30 c) cover ≤ 30% of the player.** They are mostly translucent rings, spirals or shells:
  opaque 0–31%, several alpha steps, high priorities (9–11) so they draw over the body.
- **The opaque bubbles are short flashes** (14–24 c) or hazards on the player (spores). In this harness they render
  near-opaque at peak. In-game sequence alpha may make them softer; that was not verified.
- **UNTESTED rule A1.** A lasting aura is ≥ 70% translucent faces, with 3+ alpha steps 10–150 and priority 9–11. It
  covers ≤ 30% of the player for its whole life, and moves by rotate + scale (a 30 c loop), not by size.
- **UNTESTED rule A2.** Reserve an opaque body-covering shell for a ≤ 24 c flash.

## 5. What I did not check, and what is wrong with this

- **No owner judgment. Nothing here is acceptance.** No v3 was built; the blueprints are untested.
- **One camera, one tile, one stage** (R4's). Other pitches and yaws were not checked.
- **Heat classes are thresholds on rendered RGB** (white-hot: L > 215 and S < 0.35). The boss or player occluded by an
  effect is counted in its pixels, as in R4.
- **Some real effects are staged unlike the game:**
  - The crystal and charge beams anchor to arena pieces; spawned on a tile they draw as sparks only.
  - Doom beam segments were laid on 4 tiles by hand.
  - Mortar arcs are our staging.
  - Olm burn-with-me (1351) did not draw on the player.
- **Rim polarity** uses the border-band dL sign (±15). It is a coarse descriptor.
- **The residue frame** is taken at 85% of the way from peak to last. For tall effects (sunfire, Zebak rock) it is not a
  floor mark. The floor-residue statistics use only the 17 floor-marking effects listed in `summarize.py`.
- **Flash values** for effects with nothing visible before the peak (clap, drone) divide by ~0. They are excluded from
  the flash statistics.
