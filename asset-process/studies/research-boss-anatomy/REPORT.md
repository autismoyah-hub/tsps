# Boss anatomy study: report

For the Teacher (DECISIONS A-034, Track 1 and Track 2). Private to this machine (cache-derived, revision 239). Folder
`{ROOT}/studies/research-boss-anatomy/`; boards in `{ROOT}/render/research-boss-anatomy-boards/`.
Nothing was written outside these two folders. No shared tool, `author-pack/`, `client-build/` or other build folder was
changed. Python `{PYTHON} -I`; client harness `asset_bone.exe` / `asset_npc.exe`
(release build present on disk). No network, no paid API.

**Deliverables**
- [ANATOMY.md](ANATOMY.md): questions 1-3, measured tables, limits.
- [DESIGN-RULES.md](DESIGN-RULES.md): the Stage 1-4 playbook and ten Stage 2 anti-patterns, all UNTESTED.
- [TRACK2-TARGET.md](TRACK2-TARGET.md): Araxxor 13668 and the adapter.
- [data/tables.md](data/tables.md): every table, every row.
- Data: `data/regions.json`, `data/proportions.json`, `data/budget-fit.json`, `data/colour-plan.json`, `data/araxxor-*.json`.
- Boards:

| board | shows |
|---|---|
| `board-01-stand-lineup.png` | the eleven real bosses in their own stand pose |
| `board-02-region-maps.png` | the segmentation, for checking |
| `board-03-silhouette-grammar.png` | all sixteen meshes coded by region in the stand pose |
| `board-04-face-budget.png` | face shares and density |
| `board-05-folds-and-seams.png` | hard and firm folds, seams with and without a paint change |
| `board-06-every-yaw.png` | eight game-camera yaws |
| `board-07-araxxor-target.png` | the Track 2 target and its sheets |

## Findings, in one place

**Q1 · Where Jagex spends triangles**
1. One law fits the real bosses: a region's face share ≈ 0.56 × (surface share)^0.59 (R² 0.72, 48 regions). Small regions
   are cut finer. On top of the law, **heads get ×1.18** (family A ×1.30) and **props ×0.73**.
2. Medians of the opaque body, faces / surface:
   - family A: head 17 / 9, torso 23 / 22, arms 19 / 20, legs 27 / 29, **props 15 / 22 (big and coarse, density 0.65)**;
   - family B: head 16 / 5 (density 2.4), torso 25 / 20, wings and arms 34 / 55, legs 15 / 19.
3. In-model effects are a budget line that ranges from 0 to 62% of faces. The Nightmare's body is only 1,549 of her 4,041
   faces. Araxxor carries a 380-face alpha-254 refraction dome and a 204-face silk spiral.
4. **Our Warden-General/Watcher builds obey the same law.** Faces are not where they differ. They put 29-38% of faces on
   40-46% of the surface into plain legs, and cut their props small and fine (density 1.2-1.4).

**Q2 · Proportion and silhouette grammar** (stand pose, client-posed, region-coded)
5. Family A: **shoulder span 0.22-0.35 of height** [0.25], shoulder/hip 0.7-1.6, **head unit (crest, crown, hood, horns)
   0.29-0.34 of height** on five of six, front solidity 0.45-0.64 [0.48], 5-8 notches per view.
   - The torso owns only 1-9% of the outline; props, limbs and head draw it.
   - Every real humanoid stand is weighted and asymmetric.
6. Family B is wide and low (H/W 0.39-0.86), or a single mass (Doom's mask), or tall with wings (the Maggot King). The
   appendages draw 58-79% of the outline.
7. **Warden-General III/IV ("Close")**:
   - shoulder span 0.46-0.53, about twice real;
   - shoulder/hip 2.0-2.4;
   - head 0.13 of height, against a real median of 0.31;
   - solidity 0.65 front / 0.73-0.75 side, against 0.48 / 0.45;
   - legs draw 61% of the profile; the weapon vanishes in profile (0-1%);
   - a straight stance borrowed from Tekton.
   This reads as a broad man in plate, not a boss figure.

   **Watcher IV ("Close")** is nearer: head 0.26 with horns, shoulder/hip 0.97. **The Unsetting ("Clearly below")** has
   no head unit, no limbs and a torso owning 62-77% of the outline. No real boss in the sample is built like it.

**Q3 · How surfaces, joints and plates are built**
8. Triangles are near-regular: median aspect 2.0-2.1 on real heads; **ours 2.73-3.04 (slivers)**.
9. Real props are committed: 2-6% of their edge length in uncommitted 30-50° folds, 29-47% hard. **Ours 9-16% firm.**
10. Real limbs carry ~8-13 edges around a segment and 4-10 vertices at the joint, the joint narrower than the segment.
    **Our arms carry 19-20**, as evenly stacked rings (board 5).
11. **Real region seams change paint along ~20-45% of their length** (neck 31%, shoulder 32%, hip 27% medians).
    **Warden-General III/IV: 0% on all three seams.**
12. Plates: Sol's chest plate sits 0.4 units from the chest, with 82% of its vertices on the same bone as the skin under
    it. Our Warden-General plates sit 2 units off with 0-36% on the same part: they slide in motion, a mechanical
    [quoted words withheld].
13. Three real build modes: one welded skin (Nex, Vardorvis, Vorkath); one skin plus cards (Araxxor's 162 bristle cards
    at alpha 10); body plus rigid pieces (Branda's largest shell is 44%; Akkha's props 1,232 faces).
14. Sub-2-px mark noise is not a measured problem on any real boss or ours (under 5% of marks everywhere).
15. **Colour: six of eleven real bosses put 34-57% of their surface in near-black darks** (real median 0.34). Our five
    judged builds have 3-12%. This is the measured form of the [quoted words withheld] remark: no dark anchor.

**Q4 · Design-choice playbook**: [DESIGN-RULES.md](DESIGN-RULES.md).
- Eight Stage 1 decisions: archetype with a named reference, a three-read focal hierarchy, proportion targets, a
  committed stance, the colour triad, mechanics to body, a face budget by the law, translucent bands.
- Ten Stage 2 anti-patterns with their numbers.
- A checker: `greycheck.py NAME DEF.json RULES.json A|B` prints each line against the real family's band.
  - On Warden-General IV it marks OUTSIDE: head triangle aspect, prop share, density and aspect, arm rings, shoulder span,
    shoulder/hip, front and side solidity.
  - That is the same list the owner's "Close" and the boards point at. It was found after the fact, so it is not a
    validation.

**Q5 · Track 2 Phase 2 target**: [TRACK2-TARGET.md](TRACK2-TARGET.md).
- **Araxxor 13668, now**:
  - models 54289 (3,350 faces) and 54290 (380-face alpha-254 dome);
  - classic base 2351 (222 groups), 170 labels, 18 sequences;
  - bands 10 / 25 / 50 / 75 / 100 / 150 / 200 / 254.
- The Royal Titans chain refuses it ([quoted words withheld]).
- A two-part adapter is built and proven:
  1. **One model**: 0 differing pixels in 1,136 cells covering every frame of all 18 sequences. The stock gate passes
     the ceiling on all 8 attacks (overlap 1.0, tone 0.0). Damaged controls read BORDERLINE / FAIL / FAIL (motion only
     for the unlabelled leg).
  2. **A body-framed sheet**: the stock sheet_npc paints the dome opaque over the spider, so the effect parts are hidden
     for the sheet.
- Next targets: Vorkath (classic, no adapter); then the Maggot King once weights can be assigned; Doom last.

## Recommended next steps (for the Teacher to decide)

1. **Track 2:** make `studies/tools-araxxor-sheets/`:
   - a wrapper over `titan.py` with ROOT, ATTACKS, DEATH, `tl.real_mesh` → `araxxor_check.merged_mesh`, and the body-only
     sheet filter;
   - run its pose, detail, tone and phases actions, which are unproven on Araxxor;
   - commission the blind Araxxor rebuild (Branda's brief and construction, one model file with the dome last).
2. **Track 1:** write the concept stage from DESIGN-RULES D1-D8 before modelling, and run `greycheck.py` at the
   Stage 2 Grey-Mesh Gate beside the board-3 picture of the named reference.
   - Decide explicitly: head unit 0.3 of the height, a slim core, a full-height prop that cuts the profile, a weighted
     stance, paint on the seams, a dark anchor.
3. **Test the rules, do not trust them.** In the next sitting, show the owner a pair that differs on ONE of these lines,
   for example the same Warden-General with a crest and a slimmer shoulder span. Record whether the line moves the
   verdict before writing any rule into a brief as a requirement.
4. If the owner wants it, add to `research-gap`'s pre-registration the three lines measured here that separate ours from
   real without having been tuned on our failures first: seam paint change, prop firm-fold share, and dark-anchor share.
   They were found by looking at five of ours, so they must be tested on new builds.

## What was not done, and what went wrong on the way

- **Region rules are mine** (`regions.json`), checked by eye (board 2). Contestable choices are listed in ANATOMY.md
  section 6: Doom's mask as head, the Maggot King's grub as torso, Vardorvis' blade-arm as a prop.
- Proportions are stand frame 0 only, in the client's perspective camera. The Unsetting is drawn at rest. Our
  Warden-Generals and Watcher are drawn in the borrowed real stands 7476 / 10840.
- Not measured: animation and joint behaviour in motion, external effects, arenas.
- Not done: comparison with the official client; any owner verdict tied to any line; the titan wrapper's other actions
  on Araxxor.
- Corrections made during the work, all before any number was reported:
  - The first proportion renders used a camera distance in the wrong direction. They were redrawn, and every edge
    contact is checked.
  - Alpha-254 refraction volumes and floor shadows were at first drawn as body. They were excluded and redrawn.
  - Alpha 1-29 was at first counted as effects. It is near-opaque body, so it was reclassified and everything re-run.
  - Contact between pieces was at first measured vertex to vertex against the main shell only. It is now surface
    sampling against any other shell, by closest approach.
  - The taper measure was redefined twice: stray pixels, then the waist band at 30-70% of the torso. Shoulder/hip was
    added because the waist alone was not robust.
- I first wrote that Araxxor's spiral [quoted words withheld]. I checked one frame per sequence and corrected it: it shows
  only as a thin line in the spawn.
- The game-size scale for the yaw pictures is approximate: 0.445 px per unit, applied to a pitch-192 picture.
- Working images (part maps, coded pictures, stand renders) are in `render/research-boss-anatomy-boards/work/`. The
  re-encoded coded models and the Araxxor fixtures are in this folder's `data/coded/` and `work-araxxor/`: private,
  cache-derived, not for commit.
