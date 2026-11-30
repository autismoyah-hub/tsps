# Jagex quality rubric: blind visual judging protocol (Track Q1, A-035)

**Status: UNTESTED.** No independent judge has scored the blind pack with this rubric yet. Every rule below is a hypothesis drawn from 14 owner verdicts and 6 real bosses.

The owner's judgment of the render is the only acceptance. This rubric is a filter. Its job is to stop `Clearly below` and `Usable` work before it costs an owner sitting. It cannot promote anything.

## What the evidence allows

These are the measured findings (`REPORT.md`, `data/correlations.md`) that shape the rubric:

1. **No mesh or pixel metric ranks the owner's tiers.**
   - Across 60 measures, the best |Spearman rho| on our 14 bosses is 0.50, with p ≥ 0.07.
   - Picking metrics by leave-one-out gives rho −0.05.
   - The existing gates do not track the grade at all: cleancheck pass count +0.11, splotch −0.11, sliver share +0.16.
   - **So the grade must come from looking, and numbers may only cap it.**
2. **Numbers do catch the extreme paint failures.**
   - Valkyrion N7's off-hue share is 0.214 and its single-triangle speckle share is 0.039. Both are the highest on the panel and above every real boss's maximum (0.056 and 0.025).
   - The pre-registered PAINT_DEFICIT puts the two worst paint jobs at the top: Stone Watcher v1 (+2.36, `Rework`) and N7 (+1.98).
   - The flags marked no `Strong` or `Close` boss.
3. **Geometry and paint have to be judged separately.**
   - The owner ranked N7's geometry above N9's ([quoted words withheld]).
   - The panel agrees on that pair: GEO_DEFICIT is −0.71 for N7 and +0.26 for N9, and PAINT_DEFICIT is +1.98 for N7 and −1.03 for N9.
   - Neither composite ranks the panel as a whole. Sol Heredit, a real boss, has the second-worst GEO_DEFICIT.
4. **Design appeal decides part of the grade, and no measure here sees it.**
   - [quoted words withheld] (Vaelgor v3).
   - [quoted words withheld] (Kaelith v5).
   - Both models are clean under every checker.

## The protocol

Follow these steps in order. Write each step down before you start the next.

0. **Blind setup.**
   - Use the candidate cards in random order (`blind_pack/`). The key stays sealed.
   - Keep the real anchor strip on every card: Vorkath, Yama, Tekton and Sol Heredit, as native hero and close-up views.
   - Judge only at native size: the 550 px hero, the 600 px close-up and the 1× gameplay view. Never use nearest-neighbour upscales.
1. **Axis 1: Geometry, silhouette and anatomy (score 1 to 5, against the anchors).**
   - Does the 1× silhouette read as one creature with a clear head, mass and weapon?
   - Are the forms sculpted (tapering limbs, readable musculature or armour plates with thickness), or are they primitives (slab boxes, straight-sided prisms, extruded plates)?
   - Do the proportions hold at 3/4 view?
   - Evidence:
     - **N7 = high, N9 = low.** N9's paint is clean, but it has slab forms and lost the owner's A/B.
     - Watcher v1 = 1: lumpy, with stuck-on features.
   - Score geometry **without** looking at colour. Squint, or judge from silhouette and value alone.
2. **Axis 2: Paint crispness and seam cleanliness (score 1 to 5).**
   - Look at the 600 px close-up. Real anchors confine accent colour inside **designed shapes**:
     - Tekton's visor slit, chest bars and hammer;
     - Yama's single hot eye;
     - Kragox's claws, eyes and stinger;
     - Warden-General III's continuous trim bands and emblem.
   - Fails to look for:
     - **camouflage:** accent paint scattered in patches over every surface (N7: navy and gold over the whole body);
     - **jagged blotches:** accent patches whose outline zig-zags across triangles instead of following a form edge (Charybdon's chest lava: [quoted words withheld]);
     - **flecks:** single triangles of a different colour (N7 has the panel's highest share);
     - **colour borders that cut across a plate** instead of running along its edge.
   - Score the paint without regard to how good the geometry is.
3. **Axis 3: Material and tonal cohesion, and palette (score 1 to 5).**
   - Real anchors read at 1× as **2 to 4 big value masses** with one restrained hot accent.
   - Each material is one colour family: hue moves at most one step as tone changes.
   - Fails to look for:
     - **murk:** everything the same dark brown or grey with no value hierarchy (Vaelgor v3, Kaelith v3 "grey");
     - **busy noise:** many small planes of slightly different dark tones that read as texture noise at 1× (Kaelith v5);
     - **an off-family hue** with no role (N7's cobalt blue against gold; Vaelgor v2's off-hue accent);
     - **one flat pale colour** over everything (Watcher v1).
4. **Axis 4: Publishability tier.**
   - Judge design appeal first: would a player want to fight it and look at it? Is it as distinctive as the anchors? Write one sentence.
   - Then the tier: `Strong` (could ship next to the anchors), `Close`, `Usable`, `Clearly below` or `Rework`.
   - The tier may not exceed the lowest of three ceilings: the ceiling from the Axis 1 score, the ceiling from the Axis 2 score, and the hard caps below.
   - Score to ceiling: 5 or 4 → Strong, 3 → Close, 2 → Usable, 1 → Clearly below.

## Hard caps (applied after the visual tier, and only ever lowering it)

| Cap | Trigger | Evidence on the panel (in-sample, n = 14) |
|---|---|---|
| **Clearly below** | `jagex_crispness.py`: `offhue_share` > 0.056 **and** `speckle_share` > 0.025 (both above every real boss) | N7 only. No false cap. |
| **Clearly below** | `PAINT_DEFICIT` > 1.5 (post hoc threshold) | N7 and Watcher v1 only. No false cap. |
| **Usable** | Either `offhue_share` > 0.056 or `speckle_share` > 0.025 | Vaelgor v2 (`Usable`) and N7. No false cap. |
| **Usable** | Visual: accent camouflage over the whole body (Axis 2 = 1) | N7 |
| **Usable** | Visual: primitive slab or box forms on the main masses (Axis 1 ≤ 2) | N9, Kaelith v5, Watcher v1 |
| **Clearly below** | Visual: lumpy forms with stuck-on features | Watcher v1 (`Rework`) |

The caps were fitted on the same 14 bosses they are checked on. Treat them as **disqualifiers to re-test on the next sitting**, not as proven rules.

## Never do these

- Never call a boss `Strong` or `Close` because it passed `cleancheck 7/7`, splotch, sliver, `walkdeathcheck` or `inscene_compare`.
  - All six bosses in sitting m passed all of them and were graded `Usable`, `Usable` and `Clearly below`.
  - On the panel the pass count correlates +0.11 with the grade.
- Never raise a grade because of a metric. No metric here predicts a higher grade.
- Never throw away better geometry for cleaner but blockier geometry because a mesh metric objects (A-035 §2). Fix the paint on the better geometry.
- Never put the Teacher's or the critic's view on an owner page (COUNT.md: an answer that agrees with a stated view is not independent).

## Calibration loop

Every judge (Astra, Neon, a fresh agent) follows the same sequence:

1. Score `blind_pack/candidate-01..16.png` with this rubric into a sheet (`blind_pack/JUDGE-INSTRUCTIONS.md`), before opening the key.
2. Run `score_blind.py`.
3. Record the result as a calibration point.

The A-035 trust bar has three parts:
- rho ≥ 0.80 on our 14;
- zero false `Strong`;
- N7's geometry ranked above N9's, with N7's paint scored 2 or less.

A judge that misses the bar is not used for gating. If no judge reaches it, escalate as A-035 says: score pairwise in a blind tournament against the real anchors.
