# Track Q1: Jagex quality forensics and a blind-calibratable judge (A-035)

**Status: UNTESTED research.** The owner's judgment of the render is the only acceptance. Nothing here accepts or grades an asset. The spend was $0.00 and everything ran locally. No cache-derived file left this machine, and nothing was committed.

## The answer in one paragraph

On a uniform native-Fortis panel of 6 real Jagex bosses and 14 owner-graded bosses of ours, **no mesh-level or pixel-level measure ranks the owner's tiers.**
- Across 60 measures, the best Spearman |rho| on our 14 is 0.50 (p ≥ 0.066).
- Choosing the top metrics inside a leave-one-out loop gives **rho −0.05**.
- The two pre-registered composites fail: PAINT_DEFICIT −0.14, GEO_DEFICIT +0.23 (wrong sign).
- **The existing gates track nothing:** cleancheck pass count +0.11, splotch −0.11, sliver share +0.16.
- When the quantitative filter is run as a judge on the blind pack it reaches rho 0.21. That is far below the A-035 bar of 0.80.

The numbers do two narrower things that the brief asked for:
- they catch the **extreme paint failures**: N7 and Stone Watcher v1, with no false flag on any `Strong` or `Close` boss;
- they **separate geometry from paint on the Valkyrion pair** the way the owner did. N7 has the better geometry and the flagged paint; N9 has clean paint and the worse geometry.

So the grade still has to come from a visual judge. The blind pack and rubric are built for that, but **no independent judge has scored the pack yet**. That run is the real test of A-035's critic.

## What was built

All of it is in `{ROOT}/studies/research-q1-jagex-quality-judge/`:

| File | What it is |
|---|---|
| `q1lib.py` | The subject table with owner verdicts, one packed cache, and the native capture cameras |
| `pack.py`, `capture.py` | Builds the cache; captures hero 550, head 600, 1× and anchor 450 views |
| `jagex_crispness.py` | **The CLI:** `jagex_crispness.py <model.bin \| def.json \| .def \| npc:ID \| panel key> [--json] [--out F] [--scale x,y --ambient n --contrast n]`. About 2 s per model. |
| `panel_metrics.py`, `analysis.py`, `machine_judge.py` | Correlations, disqualifiers, the N7/N9 check, and the filter scored as a judge |
| `build_blind.py`, `score_blind.py`, `blind_pack/` | 16 cards, `SEALED_KEY.json`, `JUDGE-INSTRUCTIONS.md`, and the scorer (self-tested: an oracle sheet scores 1.0 and passes; an all-Strong sheet fails) |
| `JAGEX-QUALITY-RUBRIC.md` | The 4-axis blind protocol with hard caps |
| `boards.py`, `reproduce.ps1` | The boards; `reproduce.ps1` reruns everything and was run end to end, with identical results |
| `data/` | `panel-metrics.json`, `panel-table.md`, `correlations.{json,md}`, `analysis.json`, `machine-score.json`, `head-points.json` |

The boards are in `{ROOT}/render/research-q1-jagex-quality-judge/`:
- `board-01-jagex-vs-ours-crispness-autopsy.png` (5186 × 4442): the verdict ladder;
- `board-02-metric-correlation-and-sawtooth.png` (2570 × 3598): seam, speckle and crumple overlays plus the rho chart;
- `native/`: every native frame.

I inspected both boards and a blind card myself.

## The panel

### Subjects

Each of ours is the exact shipped model the owner judged:

| Boss | Shipped model |
|---|---|
| Vaelgor v2 / v3 | `*-final.bin`, byte-identical to the `-painted.bin` that `submission-final.json` packs |
| Kaelith v3 | `boss-eclipse-archon-v3/work/fig/export/part-0.bin`, sha `07ccd33d…` matching that build's `SHA256SUMS.txt` |
| Kaelith v5 | `w1-proof-kaelith-v5/work/fig/export/part-0.bin`, sha `f932c70b…` |

Every boss keeps its own scale, ambient, contrast and **stand sequence**:
- 12 are packed here into one cache with `fxpack.py`, from their build folders' submission files.
- Kaelith v3 and v5 are weighted rigs at scale 212. They are drawn from their own proof caches (read only), as `w3lib.CLIENT` does.

No substitution was needed. In addition to the 18 the brief listed, the panel holds **two real ringers, Branda 12596 and Araxxor 13668**, which makes 20 subjects.

| Tier | Bosses |
|---|---|
| Real (3) | Vorkath, Yama, Tekton, Sol Heredit (the anchors); Branda, Araxxor (blind ringers) |
| Strong (3) | Kragox, Branda rebuild, Warden-General III |
| Close (2) | Kaelith v2, Warden-General IV |
| Usable (1) | Ignithrax AI-N5v2, Charybdon AI-N5v2, Vaelgor v2, Kaelith v3 |
| Clearly below (0) | Valkyrion AI-N7, **Valkyrion N9 (tier inferred: never graded, lost the m5 A/B to N7)**, Vaelgor v3, Kaelith v5 |
| Rework (−1) | Stone Watcher v1 |

### Cameras

All frames are native `arena_view` pixels with nothing resampled. They follow the n5v2arena conventions.

| View | How it is framed |
|---|---|
| hero | Front 3/4 at NPC angle 1800 and pitch 128. The lens is fitted so the drawn box measures 550 px. |
| head | The same camera at 2× that lens on a 1900 px canvas. The 600 × 600 window is centred on a hand-picked head/chest point. Kaelith v2's point needed two tries. |
| 1× | The n5v2 Charybdon played view, with a player standing beside the boss. |

## What correlated, and what did not

The full table is `data/correlations.md`; board-02 has the chart.

| Measure | rho, our 14 | rho, all 20 | Reading |
|---|---|---|---|
| cleancheck pass count (old gate) | +0.11 | +0.01 | No signal. All six sitting-m bosses were 7/7. |
| splotch (old gate) | −0.11 | +0.12 | No signal. |
| sliver share (old gate) | +0.16 | −0.12 | No signal. |
| PAINT_DEFICIT (pre-registered) | −0.14 | −0.10 | No rank signal. Its **top tail** is Watcher v1 (+2.36) then N7 (+1.98), the two worst paint jobs. |
| GEO_DEFICIT (pre-registered) | +0.23 | +0.37 | Wrong sign. Sol Heredit is second worst. |
| seam zig-zag / inflation / tortuosity | +0.20 / +0.05 / +0.09 | | Real bosses' seams zig-zag as much as ours (Yama 0.37, Kragox 0.38, N7 0.38). The low-poly sawtooth is **not** what separates them. |
| crumpled-foil share | −0.02 | | Real plates "crumple" by this definition too (board-02, column 3). |
| best single measures (post hoc) | +0.50 (proxy fragment length), −0.50 (proxy Laplacian noise), −0.45 (hero Laplacian noise) | | Direction: busier, noisier renders grade lower. Not significant, and **it does not survive leave-one-out** (−0.05). |
| render-busyness family (post hoc) | −0.44 (p 0.12) | −0.45 (p 0.048) | A hypothesis for the next sitting, not a result. |
| band-violation count | −0.46 | | Same caveat. |

### What works as a disqualifier

Each paint metric has a real band: the minimum to maximum across the 6 real bosses.

- **Above the real maximum on BOTH off-hue share (> 0.056) and single-triangle speckle share (> 0.025):** only N7 (0.214 and 0.039).
- **Above it on either one:** N7, plus Vaelgor v2 on off-hue (0.064). Vaelgor v2 was graded `Usable`, so a cap at `Usable` is consistent.
- **PAINT_DEFICIT > 1.5:** N7 and Watcher v1 only.
- There were 0 false flags on `Strong` or `Close` bosses.
- **Missed:** N9, Vaelgor v3, Kaelith v5. These are below for design and form reasons, not paint hygiene.

**These thresholds were fitted in-sample on 14 points.** They have to be re-tested on the next bosses.

### N7 against N9 (the A-035 requirement)

| Measure | N7 | N9 | Real band |
|---|---|---|---|
| normal entropy (sculpted is higher) | 6.94 | 6.60 | 6.33–7.01 |
| flat share | 0.150 | 0.215 | |
| GEO_DEFICIT | −0.71 | +0.26 | |
| off-hue share | 0.214 | 0.000 | |
| speckle share | 0.039 | 0.002 | |
| PAINT_DEFICIT | +1.98 | −1.03 | |

The filter prefers N7's geometry and flags N7's paint, which is what the owner said. It reached that on a pair the owner had already judged, so it confirms the separation; it does not predict it.

### The filter as a blind judge

The rule is: flagged → `Clearly below`, everything else → `Usable`. Geometry and paint come from composite quintiles. Scored against the key, this in-sample result gives:
- rho 0.21 on our 14, and 0.25 on all 16;
- exact tier on 4 of 16;
- 0 false `Strong`;
- the Valkyrion check passed;
- **the A-035 bar not met.**

## What I saw (visual forensic reading, board-01)

This is my eye, not a measurement and not the owner's.

**Real bosses and our Strong ones** hold colour in **2–4 big masses** and keep accent colour inside **designed shapes**:
- Tekton's visor slit and chest bars;
- Yama's single hot eye;
- Kragox's claws, eyes and stinger;
- Warden-General III's continuous gold bands and emblem.

**N7** spreads navy and gold as camouflage over every surface, with jagged borders and no hierarchy. Its proportions, horns and pauldrons are the best of the Valkyrion builds.

**The other below-tier bosses** have their own visible faults:

| Boss | What shows |
|---|---|
| Charybdon AI | Yellow lava in jagged blotches across the chest |
| Vaelgor v3 | Murky, low contrast |
| Kaelith v5 | Busy dark noise made of small planes |
| N9 | Clean trim on slab forms |
| Watcher v1 | One pale hue on lumpy forms |

These readings became the rubric's visual caps.

## Where I departed from the brief, and why

1. **20 subjects, not 18.** Branda 12596 and Araxxor 13668 are the blind ringers. A ringer taken from the anchor strip would be identified by its identical image.
2. **The head close-up** is a 600 px window of a native render at 2× the hero lens. Every subject is aimed by a hand-picked point (`data/head-points.json`), which is a manual step.
3. **Each boss is shown in its own stand pose at cycle 2, from one uniform camera.** The model, pose source, scale and light are what the owner judged. The cameras are **not** the cameras of each original sitting board; the panel's uniform cameras replace them.
4. **Mesh metrics use the rest mesh,** lit as the client lights it, through `research-clean/cleanlib.py` (read only). The CLI's render metrics use cleanlib's own z-buffer view, not arena frames. The panel measures both.
5. **cleancheck crashed on Kaelith v5:** `IndexError` in `research-clean/features.py`. It is recorded as n/a, never as a pass.

## What is unknown

- **Whether any visual judge, human or model, reaches rho ≥ 0.80 on the blind pack.** This is the open question. The pack is ready (`blind_pack/JUDGE-INSTRUCTIONS.md`, `score_blind.py`). Astra and Neon should score it before anyone opens `SEALED_KEY.json`. I built the pack and know the key, so I cannot be a blind judge.
- Whether the disqualifier thresholds and the busyness direction hold on new bosses. They are fitted to n = 14.
- N9's true tier. It is inferred, never graded.
- The owner's grading scale drifted across sittings. Warden-General IV's `Close` came from a [quoted words withheld] page (30-e). Ties and drift limit any rho on 14 points; with 5 tiers and many ties, 0.80 is a hard bar even for a perfect-taste judge who errs by one tier now and then.
- Design appeal, which the owner named on Vaelgor v3 and Kaelith v5, is not measured by anything here.

## Recommendation to the Teacher

1. **Stop using cleancheck, splotch and sliver as quality evidence.** Keep them as hygiene only.
2. Add `jagex_crispness.py` to Track P1 as a **cap-only disqualifier**:
   - both off-hue and speckle above the real band → `Clearly below`;
   - PAINT_DEFICIT > 1.5 → `Clearly below`;
   - either one above the band → `Usable`.

   P1's Valkyrion N7 repaint should at minimum bring off-hue and speckle inside the real band.
3. Run the blind pack with Astra and Neon on the rubric now. If neither reaches the bar, go to A-035's pairwise blind tournament against the anchors. Do not add more mesh metrics: this track tested ~60 of them, and the leave-one-out result shows they do not carry the owner's grade.
