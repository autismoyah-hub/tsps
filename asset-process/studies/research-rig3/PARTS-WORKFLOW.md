# Authorable weights for a weighted humanoid boss: regions by the author, joints by rule

Private to this machine (cache-derived). research-rig3, 2026-11-28. Continues `research-rig2/RIG2.md` section 1.4 and
section 6 ([quoted words withheld]). Tools: `rig_weights3.py` (research-rig2's
`rig_weights.py` copied, plus `--method groups`, per-model parts and `"hinges"`), `wlib3.py`, `trial3.sh` (weights ->
export -> mean vertex error against the real weights (the Teacher's number) -> the gate `rig_gate.py`, unchanged).
"Lost" = the gate's "overlap lost against standing" for stand / walk / attack / death; PASS is at most 0.05.

## 1. The workflow

1. **The author assigns regions in Blender.** Each vertex belongs WHOLLY to one bone: select the faces of a part,
   Object Data > Vertex Groups > the group named exactly as the bone > Assign (Weight 1). Plates, weapons, shields and
   spikes go to the one bone that carries them; a part that is its own shell can never be blended.
2. **A small parts file declares the joints** (`template/template.parts.json` is the example): `"no_deform"` (the root,
   helpers), `"hinges": {BONE: {}}` for elbows and knees (crease side read from the drawn bend, or `"bend": "front"`),
   `"joints": {"chain": [..]}` for capes, tails, tabards. A model file that is a held item can be given to its bone
   whole: `{"model": 1, "select": {}, "bones": {"list": ["weapon"]}, "rigid": true}`.
3. `BL SCENE.blend -P rig_weights3.py -- OUT.blend --method groups --rings medium --blend 0 --snap 0 --floor 0.06 --parts PARTS.json`:
   the author's regions become one bone a vertex; research-rig2's rings paint the ball and chain joints, webs paint
   membranes, the rig3 hinge rule paints elbows and knees (HARD-BEND.md); the output is cleaned to two influences in
   quarters, bytes summing to 255. Vertices in no group fall back to the nearest bone their part allows (reported).

## 2. The test on real bosses: the real weights thrown away

What can honestly be tested on a REAL boss: the author's regions there are Jagex's, so they are taken as the one bone
that carries most of each vertex (the "regions"). Everything else, every shared weight on every joint, is thrown
away and painted by rule. This is what an author has for their own mesh (they made the regions); it is NOT what an
author has for somebody else's mesh. That second case was tested separately: parts files written BLIND from an
author's view (`hb/author_view.py`: bones over the bind mesh coloured by paint; `render/research-rig3-proof/author/`).

| trial (`work/NAME/TRIAL/gate.txt`) | mean vertex error, units | lost: stand / walk / attack / death | gate verdict |
|---|---|---|---|
| **Yama 14176**: research-rig2's rule, no parts file (`t0-nearest`, nearest + soft rings) | 26.83 | 0.082 / 0.098 / 0.128 / 0.176 | FAIL (reproduces RIG2.md) |
| Yama, BLIND parts file (`parts/yama.parts.json`, 8 parts, hinges; `t1-parts`) | 31.52 | 0.090 / 0.104 / 0.142 / 0.205 | FAIL |
| Yama, blind + [quoted words withheld] (`parts/yama2.parts.json`, `t2-medium`) | 33.82 | 0.124 / 0.134 / 0.189 / 0.208 | FAIL |
| Yama, + held staff on bone 101 (`parts/yama3.parts.json`, `t3b-medium`): **answer-informed, not blind** | 10.52 | 0.071 / 0.068 / 0.096 / 0.086 | BORDERLINE (centroid gap 20.0 BORDERLINE) |
| **Yama, regions + rig3 rules, hard / medium / soft** (`g-hard`, `g-medium`, `g-soft`) | 3.14 / **2.68** / 2.64 | hard 0.019 / 0.020 / 0.028 / 0.021; **medium 0.014 / 0.017 / 0.021 / 0.013**; soft 0.015 / 0.016 / 0.021 / 0.014 | **PASS** (all three) |
| **Sol Heredit 12821**: research-rig2's rule, no parts file (`b0-nearest`) | 8.12 | 0.304 / 0.304 / 0.326 / 0.410 | FAIL |
| Sol, BLIND parts file (`parts/sol.parts.json`: 10 parts, spear and shield models on their bones, hinges; `b1-medium`, `b1-soft`) | 3.09 / 3.08 | 0.046 / 0.059 / 0.099 / 0.106 (soft 0.047 / 0.060 / 0.100 / 0.106) | FAIL (stand PASS, walk and attack BORDERLINE) |
| Sol, blind + shift 0.25, + leaf reach 1.5 (`b2-shift25`, `b3-leaf`) | 3.33 | 0.049 / 0.062 / 0.099 / 0.112 | FAIL |
| **Sol, regions + rig3 rules, hard / medium / soft** (`g-*`) | 0.46 / **0.47** / 0.51 | medium **0.010 / 0.008 / 0.011 / 0.015** (hard and soft within 0.001) | **PASS** (all three) |

What this says:
1. **Given clean bone regions, `rig_weights3.py` passes the gate on both bosses with no real weight copied** (Yama's
   main model shares 54% of its 1,503 vertices between bones (one-bone share 0.46): all thrown away and repainted). On these two bosses the regions
   alone already pass (the `hard` rows): the rules improve the numbers (Yama's attack 0.028 to 0.021) but do not decide
   the verdict. That agrees with research-rig2's finding that WHICH bone owns a vertex decides the gate.
2. **Writing the regions blind for a mesh one did not make is the hard part, and it was not solved.** Sol's blind
   parts file took it from 0.30-0.41 lost (no parts) to 0.046-0.106 (stand PASS); Yama's blind files made it WORSE.
   The answer-informed diagnosis (`logs/yama-diagnosis.log`) found why: every Yama part was boxed correctly (the
   vertices really are where the boxes put them) but (a) a long staff of 150 vertices rides one leaf bone (101) whose
   joint is in its middle, which I misread in the author view; and (b) inside correct parts the nearest-bone rule picks
   the wrong bone for 132 of 245 head vertices (face, jaw, horns) and 78 of 183 per wing (fingers). Geometry does not
   say which of several small bones carries a vertex; an author who made the mesh knows, a reader of someone else's does not.
3. The blind parts files are the honest measure of [quoted words withheld]: Sol FAIL (closest 0.046 to
   0.106), Yama FAIL. After two answer-informed fixes Yama is BORDERLINE. No blind file reached PASS.

## 3. The end-to-end template (`template/`; `sh template/round.sh 2`)

`template/humanoid_weighted_template.py` builds a 30-bone armature (29 deforming: pelvis, spine1, spine2, chest, neck,
head; clavicle, upper arm, forearm, hand each side; thigh, shin, foot, toe each side; weapon in the right hand, shield
in the left; cape1-3; tabard1-2) and a 1,271-vertex, 2,470-face, 10-colour test mesh whose every vertex is put in its
bone's vertex group BY CONSTRUCTION (`groups: 1271 vertices from the author bone groups (29 groups), 0 by nearest`).
No game data read. Weights: `rings (medium): 14 joints painted {'chain': 9, 'ball': 5}, 157 ring vertices`; hinges at
both elbows and knees (crease read from the drawn bend: elbows toward the front, knees toward the back); 1,095 vertices
one bone, 176 two; every sum 255. Sequences by `rig_pose3.py` (`template/anim_boss.py`): stand 60, walk 40, attack 48,
death 75 cycles; decompose residuals 9e-6 to 1.6e-5 (death 1.3e-4: over the 1e-4 line RIG.md uses for lost shear;
no scale is used, cause not found).

Proofs (`logs/template-*.log`):
- **Packed and drawn by id** (`rigpack.py`, `template/pack.json`: NPC 16400, model 62620, base 12730, keyframe groups
  3120-3123, sequences 21220-21223, in the private copy `template/work/r2/cache-packed`): 446 cells, 40,140,000 pixels,
  5,080,956 figure pixels, **0 differing** loose against packed (`logs/template-byid.log`). The scale-280, size-5 copy
  for the arena comparison (`template/pack-big.json`, `cache-packed-big`): 18,117,359 figure pixels, **0 differing**.
- **In the Fortis Colosseum** beside the real Sol Heredit (`research-jagex-craft/inscene_boss.py` with `packed:`; the
  client's map loader, actor path and software painter): `render/research-rig3-proof/inscene-big/board-template-vs-sol.png`
  (scale 280) and `inscene/` (scale 128: the template is a third of Sol's height there).
- **Planted feet** (`hb/foot_slip.py`): the walk's feet slide back at 4.25 and 4.05 model units a cycle against the
  4.27 at which the client moves a walking NPC at scale 128: slip 0.02 and 0.22 world units a cycle (real Sol's walk
  10878: 1.00 and 1.46). Packed at scale 280 without re-authoring the stride the same file slips 4.6-5.0: **a stride
  must be authored for the scale it is packed at** (step = 4.27 x 128 / scale x duty x length). IK gap at most 1.0
  unit (walk), 0.0 (stand, attack, death).
- **Timing beside Sol's real stand 10874, walk 10878, attack 10883, death 10888** (`rig_timing.py`; model units, Sol 360
  tall, ours 343): stand 60 against 90 cycles, bones turning over 5 degrees 3 of 30 against 23 of 108, median vertex
  travel 3 against 6 (ours is too still); walk 40 against 90, mean speed 2.12 against 1.30; attack 48 against 180,
  peak / mean 8.5 against 3.9, fastest vertex 146 against 46 units a cycle (ours is far snappier: a 3-cycle thrust; Sol
  holds 48 cycles before striking); death 75 against 250, peak / mean 2.9 against 6.9.
- Style (`style_rig.py`, `logs/template-style.txt`): OUT on [quoted words withheld] (valence-6 share 0.76, limit
  0.45; spread 0.58, limit 1.3: lofted tubes are a grid) and colours (10, recent bosses 11 or more). Light
  (`rig_light.py`): a re-light would change the stand by 16 or more on 6% of the surface, the attack on 16%.

What I see (sheets `render/research-rig3-proof/template/r2/*-y192|y512.png/.gif`, board above): the guard reads
(spear levelled forward, shield up, knees soft); the walk plants each foot and swings the other; the attack coils,
thrusts over the planted front foot and recovers; the death is struck back, staggers, buckles to its knees with the
feet planted, topples onto its face and settles. Worse than the real boss: the template is a test object of plain
tubes: no face, flat colour fields, lumpy pauldrons, far below Sol's craft; the stand is too still; the spear stays
in the hand and stands upright through the fall; all four sequences are much shorter than Sol's.
