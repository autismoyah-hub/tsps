# Weighted boss guide (for Stage 4 authors)

research-rig3, 2026-11-28. Every authoring rule below is **UNTESTED**: none has had an owner verdict. Measured facts
are marked as such, with where they were measured. Read with `HARD-BEND.md`, `PARTS-WORKFLOW.md`,
`research-rig2/RIG2.md` and `research-rig/RIG.md`.

## 1. Classic (`skelc`) or weighted (`rig3`)?

Facts first (measured here and in research-rig2): the modern bosses are skeletal rigs, but "weighted" does not mean
"blended": Akkha 11789 has one bone on 100% of its vertices; Sol Heredit 12821 on 83%, Vardorvis 65%, Yama 48%. Sol's
left elbow, both knees and both hips carry no blend at all. The gate on Yama and Sol passes with regions alone
(PARTS-WORKFLOW.md section 2).

| the boss | route | why (UNTESTED rule) |
|---|---|---|
| Rigid armoured parts that swing whole: golems, constructs, plated beetles, a statue boss; the look of Branda or Araxxor | **Classic `skelc`** (vertex labels, rigid groups) | Nothing on it bends a skin. (Branda and Araxxor are named in the brief as the classic examples; this study did not re-examine the classic route.) |
| A humanoid or beast whose limbs must keep one continuous skin through a bend: flesh, cloth over joints, a cape, a tail, membranes, tentacles | **Weighted `rig3`** | One welded skin needs shared weights at least at the chains, membranes and creases. |
| A humanoid in plate (Sol, Akkha) with mostly separate armour shells | **Weighted `rig3` with regions only** (`--rings hard` or `medium`), hinges at elbows and knees | Akkha is skeletal and wholly rigid; Sol is 83% one bone. The skeleton buys smooth keyframed motion and IK-able feet, not blends. |
| Wings, membranes, a ray, a worm | **Weighted, `--rings soft --webs distance`** (research-rig2: the Zodiac ray) | Membranes between two chains decide the gate (RIG2.md 1.4). |
| More than 256 bones, or a rig that needs non-uniform scale on rotated bones | rethink the skeleton | One byte per bone; shear is refused (RIG.md 7). |

Rule of thumb (UNTESTED): if you would build it in Blender as separate rigid pieces anyway, go classic; if you would
model one skin, go weighted, and then still keep most vertices on ONE bone.

## 2. Hard bends (elbows, knees): the rule

- Draw the elbow bent 5-10 degrees toward its crease and the knee 5-10 degrees toward its crease in the bind pose
  (Sol: 3 and 7). The tool reads the crease from that; or declare `"bend": "front"`.
- Declare elbows and knees as `"hinges"` in the parts file. The tool keeps the joint ring and the outer cap on one
  bone and blends only the crease side, with Sol's measured profile. Measured on the benchmark at 120 degrees: width
  1.00 and outer side 1.00 (research-rig2 medium: 0.69 and 0.68); 14 of 160 faces turned in the crease (medium 11, real
  Sol arm 9 of 121). The elbow then has a pointed outer corner like a one-bone elbow.
- Do not expect a ROUNDED elbow that keeps its radius from weights: every rounded variant measured thinned to 0.51-0.72.
- Shoulders and hips are ball joints (measured 0.07 to 0.72 of their turning about one axis): leave them to the ring rule.

## 3. Regions are the work

The gate is decided by which bone owns each vertex. Assign every vertex to ONE bone in Blender as you model (vertex
groups named exactly as the bones). Held items are their own model file or shell, on their own bone. Small bones
(fingers, jaw, horns, face) must be assigned by you: on Yama the nearest-bone rule put 132 of 245 head vertices and 78
of 183 wing vertices on the wrong small bone even inside correct parts.

## 4. The pipeline (copy, paste, replace NAME)

`P` = `{PYTHON} -I -B`, `BL` = `"{BLENDER}" -b --python-exit-code 1`,
run in `studies/research-rig3/`. The template is the worked example: `sh template/round.sh N` does steps 1-5.

```sh
# 1. armature + mesh, every vertex in its bone's vertex group (start from the template, edit it, or model by hand)
$BL -P template/humanoid_weighted_template.py -- work/NAME/mesh.blend
# 2. weights: author's regions + rings + webs + hinges, cleaned to the game's form
$BL work/NAME/mesh.blend -P rig_weights3.py -- work/NAME/weighted.blend --method groups --rings medium --blend 0 --snap 0 --floor 0.06 --parts NAME.parts.json
#    check the printed lines: "0 by nearest", each hinge's crease vector points where the limb folds, [quoted words withheld]
# 3. sequences with rig_pose3 (planted feet by IK, layers, named whole-body poses): see template/anim_boss.py
$BL -P NAME/anim_NAME.py -- work/NAME/weighted.blend work/NAME/boss.blend
# 4. game files (choose a free frame base id; residuals must stay under 0.0001)
$BL work/NAME/boss.blend -P rig_export.py -- work/NAME/export --base-id 12740
# 5. look at it: sheets and moving pictures by the client's code (a .npcdef pointing at export/part-0.bin)
$P rig_show.py work/sol OUT/stand-y192 ours:work/NAME/export/anim_stand.dat:stand --model work/NAME/boss.npcdef --base work/NAME/export/base_12740.dat --yaw 192 --zoomk 1.9
$P rig_timing.py work/sol 10874,10878,10883,10888 ; $P rig_timing.py work/sol --file work/NAME/export/anim_attack.dat --model work/NAME/export/part-0.bin --base work/NAME/export/base_12740.dat
$P hb/foot_slip.py work/NAME/export/base_12740.dat work/NAME/export/anim_walk.dat FOOT_L,FOOT_R SCALE
$P style_rig.py work/NAME/export/NAME.json ; $P rig_light.py work/NAME --anim work/NAME/export/anim_stand.dat
# 6. pack into a PRIVATE cache copy (every id checked free, everything read back) and prove by id: 0 differing
$P rigpack.py work/NAME/export work/NAME/cache-packed NAME/pack.json
$P rig_byid.py work/NAME/cache-packed work/NAME/export work/NAME/boss.npcdef
# 7. in a real arena beside a real boss (client map loader and painter); ours is drawn by id from the packed copy
$P ../research-jagex-craft/inscene_boss.py OUTDIR "npc:12821=Sol Heredit (real)" "packed:drive:/.../work/NAME/cache-packed:NPC=NAME (ours)" --arena colosseum --board OUTDIR/board.png
```

`rig_pose3` essentials (UNTESTED as craft; proven as mechanics: IK gap at most 1 unit, feet slip 0.02-0.22 world units
a cycle):
```python
import rig_pose3 as P3
rig = P3.load(BLEND); H = P3.Humanoid(rig)                  # template names; Humanoid(rig, names={...}) for your own
st = P3.Anim3(rig, 'stand', 60, None, step=3); st.plant(H.foot_L); st.plant(H.foot_R)
st.define('guard', [...]); st.layer(P3.breathing(H, 1.4, 60)); st.pose(0, 'guard'); st.pose(60, 'guard'); st.build()
wk = P3.Anim3(rig, 'walk', 40, ('stand', 0), step=2)
STEP = 4.27 * 128 / SCALE * 0.55 * 40                         # no foot slip at the NPC's packed scale
wk.plant(H.foot_L, P3.stride(40, STEP, 14, 0.55, 0.0)); wk.plant(H.foot_R, P3.stride(40, STEP, 14, 0.55, 0.5))
dt.plant(H.foot_L, when=lambda t: t <= 33)                    # feet let go when the body falls
```
Axes: +X leans an upright part's top forward (a hanging arm's end swings BACK); +Z turns a part's front to the boss's
right; +Y leans the top toward +x. A level spear pointing at a raised camera looks tilted down in a three-quarter view:
judge direction in the side view (yaw 512).

## 5. Timing (measured on Sol 12821's real sequences, model units)

stand 90 cycles, 23 of 108 bones turning over 5 degrees, never still; walk 90 cycles, feet slipping 1.0-1.5 world
units a cycle; attack 180 cycles with a 48-cycle hold before the strike, peak / mean 3.9, fastest vertex 46 units a
cycle; death 250 cycles, peak / mean 6.9, a 102-cycle stillness in the middle. The template's first sequences are
far shorter and snappier (attack peak / mean 8.5): the next author should measure two real neighbours with
`rig_timing.py` before posing, as RIG.md section 8 says.
