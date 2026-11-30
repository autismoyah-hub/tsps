# research-rig3: report

Private to this machine (cache-derived). 2026-11-28. Continues `research-rig2/RIG2.md` section 6.
`research-rig/`, `research-rig2/`, `tools/`, `author-pack/` and the cache were only read (checked: no file in them, nor
in the borrowed `research-bosses/`, `research-skeleton/`, `research-creatures/`, `research-jagex-craft/`,
`tools-render-quality/`, `research-arenas/`, is newer than this study's first file). Tools were copied from
research-rig2 and changed here. Blender 5.2.2 LTS; venv Python 3.13.17, numpy 2.5.5, Pillow 13.0.0. Nothing was
uploaded; no paid API, no image generation, no rented GPU. **Nothing here has an owner verdict; every authoring rule is UNTESTED.**

## Documents

- `HARD-BEND.md`: how the real elbows and knees of Sol 12821, Akkha 11789, Vardorvis 12223 and Yama 14176 are
  weighted and shaped, and the rig3 hinge rule.
- `PARTS-WORKFLOW.md`: regions by the author + joints by rule, tested on Yama and Sol against the gate; the
  end-to-end template boss.
- `WEIGHTED-BOSS-GUIDE.md`: classic or weighted (decision table), the hinge and region rules, the copy-paste pipeline.

## What passed, what failed

| deliverable | result |
|---|---|
| Real hinge weights measured (4 bosses, 32 joints: elbows, knees, shoulders, hips; sectors inner / lateral / outer) | done. Akkha is wholly one bone a vertex; Sol's left elbow and both knees carry no blend. Sol's right elbow (rig2's "0.94") has its blend moved 0.4 radii up the upper arm, with no inner / outer / lateral asymmetry. Over the whole joint it thins to 0.60 on the outer side. Yama's elbows collapse like ours (0.53). Elbow pivots sit 0.13-0.36 radii toward the outer side (3 creatures). No helper bones. |
| Collapse cured on the 120-degree benchmark | **width 0.69 -> 1.00, outer side 0.68 -> 1.00** (140 degrees: 0.63 -> 1.00). Cost: 14 faces turned in the crease against medium's 11 (rig2's own counter says 8 against 11). The cured elbow has a pointed outer corner and is hard to tell from one bone a vertex at game size. Pictures: `render/research-rig3-proof/bend-cure.png/.webp` (client renderer), `bend-view-elbow.png`. |
| Regions + rule PASS on the gate, no real weights copied | **PASS on Yama (lost 0.013-0.021) and Sol (0.008-0.015)** when the regions are given. The regions alone also pass, so the rules are not what decides it. |
| Rule + parts file written BLIND for an unseen boss | **FAIL.** Sol blind: 0.046 / 0.059 / 0.099 / 0.106 (stand PASS). Yama blind: 0.09-0.21, worse than no parts. Yama after two answer-informed fixes: BORDERLINE 0.068-0.096. |
| Humanoid weighted template (30 bones) + `rig_pose3.py` (planted feet by IK, held weapon and shield bones, layered breathing, walk stride, snappy attack, four-beat death) | built, exported, packed under free ids into a private cache copy. **By id against loose files: 0 of 5,080,956 figure pixels differ** (and 0 of 18,117,359 for the scale-280 copy). Drawn in the Fortis Colosseum beside the real Sol (`render/research-rig3-proof/inscene-big/board-template-vs-sol.png`). Walk feet slip 0.02-0.22 world units a cycle (Sol's own walk 1.0-1.5). |

## What I think is wrong or weak

- The template mesh is a test object (plain tubes, no face, 10 colours, a grid by the style check: OUT on two GAME
  limits and one RECENT band). Its stand is too still (3 of 30 bones turning over 5 degrees; Sol 23 of 108). Its
  attack is far snappier than Sol's (peak / mean 8.5 against 3.9). All its sequences are a third to a half of Sol's
  lengths. Its spear stays in the hand, upright, through the fall. The scale-280 copy's walk slides (stride authored for scale 128).
- The hinge rule was chosen on the benchmark it is scored on. Its visible result is close to plain one-bone weighting.
- Writing regions for a mesh one did not make is unsolved: geometry does not say which small bone carries a vertex.
- Two diagnostics read the real weights (`logs/yama-diagnosis.log`); `parts/yama3.parts.json` is therefore not blind.
- Death's export residual is 1.3e-4 (over RIG.md's 1e-4 line), cause not found; the by-id proof is still 0 differing.
- Sol and Akkha share a skeleton template; four creatures is a small sample.

## Not checked

The owner has seen nothing here. The template was not played in a session. No census of hinge weighting over all
weighted humanoids. The hinge rule was not tried on a real boss's own mesh (on Yama and Sol it was used inside the
gate trials, where regions decided the verdict). Geometry rules (padded kneecap, extra joint rings) were measured on
real knees but not tried.

## Files

`hb/` (measures: `hinge_measure.py`, `bendmetrics.py`, `bend_lab*.py`, `bend_client.py`, `author_view.py`,
`foot_slip.py`, `sol_frames.py`, `survey.py`, `cells.py`), `wlib3.py`, `rig_weights3.py`, `rig_pose3.py`,
`trial3.sh`, `bend/` (`step3b.sh`, `bend3.parts.json`), `parts/` (yama, yama2, yama3, sol, the two hinge-only files),
`template/` (`humanoid_weighted_template.py`, `anim_boss.py`, `template.parts.json`, `round.sh`, `pack*.json`,
`rounds/r1`, `rounds/r2` sources, `work/r2` scene, exports and packed copies), `logs/`, `data/`, `work/` (fetched
bosses and every gate trial). Renders: `{ROOT}/render/research-rig3-proof/`.
