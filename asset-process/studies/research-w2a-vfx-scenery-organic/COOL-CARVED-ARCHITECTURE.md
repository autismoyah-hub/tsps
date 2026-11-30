# COOL-CARVED-ARCHITECTURE: keeping Obelisk v1's cool factor while adding 360° depth and carved relief

Wave 2, track W2-A, map topic D6.1. Private: revision-239 cache-derived. **Every rule here is UNTESTED.**

What the owner said:
- **Sitting j, v4:** Rift Obelisk v2 lost to v1 (*Prefer v1*). *"v2 is maybe more OSRS coded but in an uninteresting
  way. This is not a 'cool' asset that I would use over v1."*
- **Sitting i, on v1:** *[quoted words withheld]*

Board: `render/research-w2a-vfx-scenery-organic/board-03-cool-carved-architecture.png`.
- A: three charts.
- B: every piece, lit front ¾ (yaw 22), lit side (yaw 112) and an unlit wire, with measures.

Data: `data/p3-arch.json`; aggregates in `data/summary.json`.

## Method

- **Set: 44 real modern landmarks,** grouped as follows.
  - **CoX (4):** Xerician statue, Great Olmic statue, Olmic pillar, Olm crystal structure.
  - **ToB (4):** Verzik's throne, supporting pillar, statue, monumental chest.
  - **ToA (10):** Wardens pillar, Necropolis obelisk, shielded and caster statues, statue 45205, Ba-Ba's throne,
    grouping obelisk, Amascut and Tumeken statues, 6×6 pillar.
  - **DT2 (8):** broken pillar, monument, pillar, altar, fleshy pillar, strange shrine, two statues.
  - **Fortis / Varlamore 2024 (14):** Colosseum pillar, Column of Kourend, Maximus, Atlazora, the three shrine discs,
    monolith, Sun and Moon statues, Varlamore obelisk 55299, ancient gate, Cam Torum brazier.
  - **Yama (2):** throne, glowing portal.
  - **2025 (2):** overgrown pillar, monument 58446. **Sailing (1):** pillar 61117.
- **Ours:** Rift Obelisk v1 and v2. Both are read from `val-v4-obelisk-v2/obelisk.loc` and `v2.loc` (read only).
- **Free-standing subset (40).** The three wall-hung shrine discs and the ancient gate are flat by design (360 massing
  < 0.3). They are excluded from the medians.
- **Pictures.** The lit pictures are the revision-239 client's loc path on Fortis sand (research-effects2 harness via
  R6's `client_lit`, read only). The wire views are R6's orthographic raster.
- **Measures.**
  - **Silhouette,** 8 side views at pitch 0, one scale:
    - 360 massing = min ÷ max silhouette width over the upper 70%;
    - openings = holes inside the silhouette ÷ its area, the maximum over yaws, and the same at the 90° / 270° side;
    - crown peaks = peaks in the upper 40% of the front top edge with prominence ≥ 4% of height;
    - top taper = width 8% from the top ÷ mid width.
  - **Relief:** env_study dihedral folds:
    - concave = edge length with dihedral ≤ −30°, i.e. carving;
    - sharp = ≥ 50°;
    - broad planes.
  - **Paint:** colours covering ≥ 1% of the painted area, S0 grey share, gold share, value range.

## 1. Measured

| measure | real free-standing 40 (p10 / p50 / p90) | **Obelisk v1 (preferred)** | Obelisk v2 (lost) |
|---|---|---|---|
| see-through opening, any yaw | 0% / 1% / 12% | **68%** | 28% |
| opening seen from the side (90°) | 0% / 0.1% / 12% | **0%** | 0% |
| crown peaks (upper 40%) | 1 / 2 / 3 | **6** | 2 |
| top taper (1 = flat top as wide as the middle) | 0.16 / 0.61 / 1.03 | **0.25** (spiky crown) | 0.95 (a pillow block) |
| front solidity | 0.53 / 0.70 / 0.95 | 0.50 | 0.77 |
| 360 massing (min ÷ max width) | 0.56 / **0.73** / 0.90 | **0.51** (thin from the side) | 0.65 |
| concave folds (carving) | 0.07 / **0.11** / 0.18 | **0.071** (real p10) | 0.108 |
| sharp folds | 0.15 / 0.26 / 0.39 | 0.28 | 0.28 |
| colours ≥ 1% | 6 / 10 / 15 | 17 | 7 |
| S0 (untinted grey) share | 0% / **1%** / 44% | **64%** | 15% |
| gold share | 0 / 0 / 15% | 16% | 7% |
| faces per tile | 37 / 181 / 741 | 204 | 205 |

**What makes v1 "cool".** It is the extreme outlier on exactly the three silhouette-drama measures:
- the largest framed opening of any free-standing piece: 68%;
- the most crown points: 6;
- a sharply tapering spiked crown: 0.25.

The real pieces closest to it are framed-core or crowned sculptures:
- Tumeken statue: 34% opening, 4 peaks, taper 0.14;
- ToA statue 45205: 47% opening, seen from the side as well;
- caster statue: 16%;
- Yama's glowing portal: 32%, 3 peaks;
- the strange shrine and the Sun statue: 3 peaks each;
- the Varlamore obelisk 55299: a tapered body with carved glyph panels.

**What v2 did.** It moved every drama measure toward the real *median*:
- openings 68% → 28%;
- crown peaks 6 → 2;
- top taper 0.25 → 0.95, a flat pillow block.

It also stripped the paint ladder from 17 colours to 7. It did improve the two measures where v1 really is below the
real range: 360 massing (0.51 → 0.65) and concave carving (0.071 → 0.108). The owner judged the trade a loss. On this
evidence: **median-massing an outlier deletes what made it cool** (UNTESTED; one verdict).

**Where v1 really is weak** (Sitting i: *[quoted words withheld]*):
1. **It is thin from the side.** 360 massing is 0.51, below the real p10 of 0.56. The opening is seen only from the
   front: 0% from the side. It is a slab with a hole.
2. **Its carving is shallow.**
   - Concave 0.071 sits at the real p10.
   - The carved reals sit at 0.16–0.23: Varlamore obelisk 0.188, Sun statue 0.207, strange shrine 0.228, Fortis pillar
     0.183, Olm crystal 0.162.
3. **Its stone is untinted grey.**
   - 64% S0, against a real median of 1%.
   - Real stone is tinted at s1–2 in ONE hue family:
     - ToA `39/1–2/22–39`;
     - Varlamore obelisk `46/2/30`, `0/1/28`, `3/2/18`, `2/1/43`, `4/2/45`;
     - strange shrine `0/1/26–39`.
   - Light accents are a separate family: the gold `7/5–7/64–88` that v1 already has.

## 2. Rules (all UNTESTED)

| # | rule | v1 | v2 | real |
|---|---|---|---|---|
| A1 | **Keep the outlier drama.** A hero landmark keeps a framed opening ≥ 30% of its silhouette, ≥ 3 crown points and a top taper ≤ 0.5. Do not regress to the median. | ✓ | ✗ | 4 framed-core and 12 crowned pieces among the 40 |
| A2 | **Open on both axes.** The framed core is visible from the side too (side opening ≥ 15%). That also lifts 360 massing to ≥ 0.65. | 0% / 0.51 ✗ | 0% / 0.65 | ToA statue 47% side, Tumeken 34%, caster 16% |
| A3 | **Carve.** Concave fold share 0.12–0.20: recessed rune panels (inset 6–12 units), bevelled block courses, chipped arrises. | 0.071 ✗ | 0.108 | p50 0.11, carved heroes 0.16–0.23 |
| A4 | **Tint the stone.** ≤ 30% S0. Body stone in one hue family at s1–2 with 5–8 value steps (L 12–45), plus a separate metal / glow accent family. | 64% ✗ | 15% ✓ | p50 1% |
| A5 | **Keep the ladder long.** 10–17 colours ≥ 1%. Do not strip to 7. (Agrees with Sitting j's Caldera verdict: V2-Roll 31 colours beat V2-Clean 9.) | 17 ✓ | 7 ✗ | p50 10, p90 15 |
| A6 | **Spend faces on carving, not smoothing.** About 1,200–2,000 faces in total for a 2×2 hero piece (v1 has 816), spent on panel insets and bevels. | 816 total (204 / tile) | 820 total | carved pieces (concave ≥ 0.15): 1,212–3,583 total, 100–330 / tile |

## 3. Rift Obelisk v3 blueprint (start from v1, not v2)

1. **Freeze v1's silhouette:** the crown spikes, the arch frame, the floating crystal, the animation and the footprint.
   - Gate: crown peaks ≥ 5, front opening ≥ 55%, top taper ≤ 0.35, measured with `scen.py`.
2. **Make the frame four-sided (A2).**
   - Turn the flat arch into two crossed arches, or four corner piers carrying the crown. The crystal is then framed at
     0° AND 90°.
   - Target: side opening ≥ 20%, 360 massing ≥ 0.65.
   - The crown spikes rise from all four corners, so the crown reads from the side too.
3. **Carve the piers (A3).**
   - Recessed rune panels on each pier face: 6–12 unit inset, bevelled frame. A glow-rune line at `7/7/76` or violet
     `43/3/60` could sit in the recess.
   - Stepped base courses with bevelled block edges.
   - 2–3 chipped corners per pier.
   - Target concave 0.13–0.18. The Varlamore obelisk 55299 (board 03) is the nearest real model of a carved obelisk.
4. **Retint the stone (A4) without stripping it (A5).**
   - Map the S0 greys `0/0/8–30` onto a violet-charcoal family `40/1/8–30` (h 38–43, s 1–2). That family is already in
     v1 as `38/1/31–39`.
   - Keep the gold accents `7/5–7/52–76` and the 17-colour ladder.
   - Target S0 ≤ 30%, colours 14–18.
5. **Test plan, one variable at a time.** Show v1 beside:
   - (a) v1 + retint only (A4): no geometry change;
   - (b) v1 + four-sided frame (A2);
   - (c) v1 + carving (A3);
   - (d) all three.

   Show each from four sides, lit, on Fortis sand. If (a) wins alone, "texturing" was paint, not geometry.

## 4. What I did not check, and what is wrong with this

- **No owner judgment.** No v3 was built.
- **"Cool" is measured only as silhouette outliers.** The association rests on one verdict (v1 over v2), so it is a
  hypothesis.
- **The crown-peak and opening measures** come from an orthographic raster at pitch 0.
  - Translucent faces are blended, not counted as holes.
  - The Yama portal's model is mostly translucent fire, which inflates its concave share (0.425).
- **Shrine discs** (Ralos, Ranul, Twilight) are wall-mounted. Their side captures show only an edge. They are excluded
  from the medians.
- **Animated pieces are drawn at cycle 4,** one moment of their loop.
