# The hard bend: how real modern bosses keep an elbow's radius, measured; and the rig3 hinge rule

Private to this machine (cache-derived). research-rig3, 2026-11-28. Continues `research-rig2/RIG2.md` section 3 and
its open item "the bend's collapse was measured, not cured; the hypothesis about how the real elbow keeps its radius
was not tested". `P` = `{PYTHON} -I -B`; `BL` = Blender 5.2.2 LTS, `-b --python-exit-code 1`.
Every number below was run; logs are named beside each claim. Section 5 lists what was not done.

## 1. What the real elbows and knees do (`P hb/hinge_measure.py hb/joints.json`, `logs/hinge-measure.log`, `data/hinge-measure.json`)

Four NPCs fetched afresh into `work/` (`rig_fetch.py`): Sol Heredit **12821** (the fight form: body, spear, shield;
research-rig2 measured 12827), Akkha **11789**, Vardorvis **12223**, Yama **14176**. Every weighted model of an NPC is
merged and welded as the client welds them. Per joint (child bone c, parent p): the hinge axis is taken from the
creature's own sequences (the relative skin matrix inv(K_p)·K_c at its largest turn), the crease = the side the child
folds toward, the outer cap = the opposite side, lateral = on the hinge line. x = distance from the joint plane in limb
radii (negative = the parent's side); s = the child's share W_c / (W_p + W_c).

**Elbows and knees are pure hinges on all four** (share of the turning about one axis 0.95 to 1.00). Shoulders and
hips are ball joints (0.07 to 0.72), so the hinge rule below is for elbows and knees only.

| creature | one-bone vertices (whole NPC) | elbow | knee |
|---|---|---|---|
| Sol 12821 | 0.83 | LEFT: no blend at all (s is 0 or 1 on every vertex). RIGHT (the arm research-rig2 measured at 0.94): the blend lies wholly on the UPPER ARM side: s = 0.10-0.17 at x -1.6..-0.75, 0.38-0.41 at -0.75..-0.25, 0.86-1.00 on the joint plane, 1.00 after. Same profile in every sector (inner 0.17 / 0.41 / 0.86, lateral 0.14 / 0.40 / 0.86, outer 0.10 / 0.38 / 1.00). Bytes are free values (61, 85, 122, 147, 155..), not quarters. | no blend at all; the hand-over sits 0.9 radii DOWN the shin (the knee's ring rides the thigh) |
| Akkha 11789 | **1.00** (wholly rigid weights: a skeletal rig with one bone a vertex) | no blend; hand-over at x -0.3 (outer) .. +0.6 (crease) | no blend; hand-over at x -0.13 .. -0.37 |
| Vardorvis 12223 | 0.65 | (turns only 56 degrees) half and half on one plane vertex | blended in the CREASE only (0.44 at the plane), outer side rigid |
| Yama 14176 | 0.48 | a broad centred gradient: s 0.12 at x -1.2, 0.43-0.50 at 0, 0.85 at +0.5, 0.99 at +1.2: **it collapses like ours** | (turns only 50 degrees) broad blend, a third bone on the crease |

Asymmetry inner / outer / lateral, the question the brief asked: **no creature paints the lateral side differently
from the crease and the cap.** Where there is an asymmetry it is [quoted words withheld]
(Vardorvis' knee) or a slanted hand-over (Akkha's elbow: the cut is 0.9 radii farther down the forearm on the crease
side than on the outer side). Sol's right elbow has none: its gradient is the same all round, moved up the arm.

Rest geometry of the joint ring (`ring extent`, `pivot` lines): the elbow's bone pivot sits toward the OUTER side of
the ring (Sol 0.27 / 0.36 radii, Akkha 0.13, Yama 0.17; Vardorvis 0.03): the ring is 0.64-0.66 radii deep on the outer
side and 1.0-1.5 on the crease side. The knees of Sol and Akkha sit the other way, 0.37 and 0.54 radii toward the
crease, with a padded outer cap (outer radius 1.19-1.26 of the limb, and the most vertices of the ring there: Sol's
knee has 13 + 12 vertices in the two outermost 30-degree slices against 7 + 4 at the crease). Sol and Akkha share one
humanoid skeleton template (their joint positions agree to a few units), so they are not two independent samples.
No helper or corrective bone is used at any elbow or knee: the share of a third bone is 0 everywhere except Yama's
knee crease; the real-sequence measure and the synthetic two-bone measure agree on every elbow and knee.

### Why "Sol's arm keeps 0.94": answered

research-rig2's width = the smallest |posed - joint| / |rest - joint| over the vertices within 0.2 radii of the joint
plane. On Sol's right elbow those are 8 vertices, and they ride the forearm at 0.86-1.00 (the 50% line sits 0.4 radii
up the arm), so they barely move against the forearm: 0.94. **The radius is not kept by a clever painting of the joint
ring; the joint ring is simply not blended, and the blend is moved up the parent.** Measured over the whole joint
instead (`thick outer`: each vertex's distance from the bone line, posed / rest, over the outer half of the limb within
1.6 radii), Sol's arm thins to **0.60** at 119 degrees (0.57 at 123): about what research-rig2's `medium` does (0.68).
Its left elbow and both knees, which carry no blend at all, keep 1.00. Yama's elbow (centred blend) keeps 0.53 width,
0.61 outer: the same collapse as ours.

## 2. The rule (`wlib3.paint_hinges`, `rig_weights3.py` parts file `"hinges"`)

The joint plane must not be half and half, and the outer cap must ride one bone. Two parts, interpolated smoothly round
the limb by cos(phi) from the crease (no seam):
- **crease side**: Sol's measured profile (`HINGE_PROFILES['sol']`: s = 0 at x -1.6, 0.14 at -1.2, 0.40 at -0.5,
  0.86 at -0.15, 1.0 at +0.1);
- **outer cap**: ONE bone, the hand-over 0.4 radii up the parent (`step`, shift -0.4).

The crease side is the side the limb is DRAWN bent toward in the bind pose (draw elbows and knees bent 5 to 10 degrees,
as Sol's are drawn 3 and 7), or declared (`"bend": "front"`). The ring rule is switched off at a declared hinge. The
other joints keep research-rig2's rings and webs. Style `"crease"` (a broad centred blend on the crease, the outer cap
one bone from 0.6 radii up) is the alternative with fewer turned faces at 60 to 90 degrees and a width of 0.69 to 0.91.

Chosen from 62 weightings scored in numpy on the benchmark mesh (`hb/bend_lab.py`, `hb/bend_lab2.py`; `logs/bend-lab*.log`;
quarters and free bytes; 60, 90, 120, 140 degrees). Rejected, measured: **moving the bone pivot toward the outer side**
(0.15 to 0.45 radii, as the real elbows are drawn) does not help on its own: outer thickness 0.68 to 0.72 with the
medium ring, and 2 to 10 more turned faces; Sol's profile alone (blend moved up the arm, outer cap still blended) gives
width 1.00 but outer thickness 0.67 to 0.68; any centred blend (`soft`, Yama's) collapses (0.51 to 0.56).

## 3. The benchmark (`sh bend/step3b.sh`; measured from the EXPORTED files with the client's skin maths)

research-rig2's mesh, skeleton and 140/130-degree bend unchanged (`bend/build_bend.py`, `bend/animate_bend.py` copied);
weights by `rig_weights.py` (rig2) and `rig_weights3.py --rings medium --parts bend/bend3.parts.json` (rig3). The
benchmark's animation folds the elbow toward +z and the knee toward -z (measured from `anim_bend.dat`), so the parts
file declares those creases. `P hb/hinge_measure.py hb/bend_joints.json --angle A` (`logs/bend-measure-{90,120,140}.log`):

| at 120 degrees (90 / 140 in brackets), elbow | width (rig2's measure) | outer side keeps, min / 10th centile | outer reach, radii | faces turned over (of 160) | under a fifth of area |
|---|---|---|---|---|---|
| rig2 hard (one bone a vertex) | 1.00 | 1.00 / 1.00 | 0.48 (0.66 / 0.33) | 9 | 0 |
| **rig2 medium (before)** | **0.69** (0.80 / 0.63) | 0.68 / 0.84 (0.80 / 0.60) | 0.48 | 11 | 0 |
| rig2 soft | 0.56 (0.72 / 0.44) | 0.51 / 0.72 | 0.50 | 5 | 0 |
| **rig3 hinge (after)** | **1.00** (1.00 / 1.00) | **1.00 / 1.00** (1.00 / 1.00) | **0.71** (0.87 / 0.57) | **14** (12 / 13) | 0 |
| real Sol 12821 right arm, 119 degrees | 0.94 (0.96 / 0.94) | 0.60 / 0.83 | 0.41 | 9 of 121 | 4 |
| real Sol left arm (no blend), 122 | 1.00 | 1.00 / 1.00 | 0.43 | 7 of 93 | 0 |
| real Yama elbow, 117 | 0.53 | 0.61 / 0.85 | 0.48 | 1 of 67 | 0 |

The knee gives the same numbers (the benchmark's leg is the arm's twin). research-rig2's own `bend_view.py`
(`logs/bend-view-elbow.log`) agrees on the width (medium 0.80 / 0.69 / 0.63 at 93 / 120 / 140; rig3 1.00 at all three;
Sol 0.96 / 0.94 / 0.94) and counts turned faces over its larger drawn region differently: rig3 10 / 8 / 5 against
medium 11 / 11 / 8. **The two counts disagree on whether rig3 turns more faces than medium; both say about as many as
the real Sol arm.**

Pictures: `render/research-rig3-proof/bend-cure.png` and `.webp` (the client's own skin, light and painter through
`asset_bone grid`: rows rig2 medium, rig3, rig2 hard, real Sol whole figure at the frames where its right elbow is at
1, 60, 90, 120, 123 degrees), `bend-view-elbow.png` (the exact posed vertices, side and inside view).

What I see in them, plainly: at 120 and 140 degrees the medium elbow is visibly thinner and rounded off; the rig3
elbow keeps the arm's thickness and has a **pointed outer corner, very like the one-bone (hard) elbow**. At the size
the client draws it the rig3 and hard rows are hard to tell apart; rig3's crease is a little softer at 60 degrees. So
the "cure" amounts to: do not blend the outer half of a hard hinge. It is what Sol's left elbow, Sol's and Akkha's
knees and all of Akkha already do. The Sol row is whole-figure at game framing: its shield and spear cover the elbow,
so the picture shows Sol's pose and scale, not its elbow close up; the close comparison is `bend-view-elbow.png`.

## 4. In use

`rig_weights3.py` reports each hinge (`hinges (rig3): forearm_L on upperarm_L: 20 of 61 vertices shared, radius 11.0,
crease [0.09, 0.005, -0.996]`). On the template boss (`template/`, its own sequences, `logs/template-hinge.log`): the
knees at 120 degrees (the death's kneel) keep width 1.00 and outer 1.00, with 19 of 156 faces turned over; the elbows
(69-73 degrees) keep 1.00 width and 0.89-0.99 outer.

## 5. Not done, not known

- Four creatures, and two of them share one skeleton template; the elbow-pivot and kneecap observations are from 3
  and 2 creatures. No census of elbows over all weighted humanoids was run.
- "Turned faces" is measured two ways that disagree (section 3). The crease of rig3 interpenetrates as a one-bone
  crease does; no rule here cures interpenetration in the crease.
- The rule was chosen on the same benchmark it is scored on (62 weightings). It was then used on the template boss
  (not chosen there). It has not been judged by the owner: **UNTESTED**.
- The pointed outer corner may or may not read as right for a given creature; a rounded elbow costs radius with
  linear blend skinning (measured: every rounded variant thinned to 0.51-0.72).
- Geometry rules (a padded outer cap, extra ring at the knee) were measured on real knees and NOT tried on the benchmark.
