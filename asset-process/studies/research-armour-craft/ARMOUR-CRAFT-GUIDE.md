# ARMOUR-CRAFT-GUIDE: building the Eclipse Warhelm (and later armour sets), Stage 1 to 4

For an Astra author. Every number here is a measured band of real revision-239 items (ARMOUR-CRAFT.md); every rule is
**UNTESTED**: nothing built to this guide has been judged by the owner. A clean checker run means READY TO SHOW.
The one acceptance is the owner's verdict on the render.

**Read first, and keep open:** the hero concept `{ROOT}/render/equip-eclipse-warhelm-stage1/hero-concept.png`,
board 01 (`render/research-armour-craft-proof/board-01-helms-anatomy.png`), PLAYER-GEAR.md section 1 (fit),
BLENDER-CRAFT-GUIDE.md (osrs_mesh / osrs_paint / preflight), STAGED-WORKFLOW.md (the four checkpoints),
ITEMS.md (definition, icon, chathead).

**What three studies found, in one line:** numbers catch the old mistakes (a helm floating off the head, soft folds,
no true black, flat one-tone planes) but did NOT catch why Umbral C failed. What separated C was seen by eye: no single
face figure that reads at game size, a lopsided unrooted crescent, a patchwork of small planes. So the numbers below
are a floor; the face and the silhouette are decided by LOOKING beside Torva and Justiciar at 1x.

```
P = {PYTHON} -I -B
B = "{BLENDER}" -b --python-exit-code 1
R = {ROOT}/studies/research-armour-craft
```

## Stage 1: name the construction before modelling (no Blender)

The concept: grey steel shell, two mirrored horns rising from the temples, a gold T-frame visor round a black face,
a gold diamond on the brow, orange eyes in the T's arms.

1. Write ONE phrase per view and keep it in `design.md`:
   - face: [quoted words withheld]
     (Torva's construction with Justiciar's materials: the two nearest references);
   - silhouette front: [quoted words withheld];
   - side: [quoted words withheld].
2. Put the concept beside the 1x game-size row of board 01 (Torva, Justiciar). Say in writing what will read at 1x
   (1.73 px per game unit): the T (about 15 x 18 units = 26 x 31 px), the horns, the gold frame (2 units = 3.5 px).
   The brow diamond (about 4 units = 7 px) and the eye glow (about 3 u2 = 9 px) are small accents, not the face.
3. Numbers to design to (accepted real helms):

| item | target | real band | why |
|---|---|---|---|
| shell on the head | stand-off median 0.5..2.0, brow / temple / cheek within 2 | 0.3..2.3 | PLAYER-GEAR H1: Bucket-helm fit was the 2026-11-25 failure |
| overall width with horns | 30..34 units (1.36..1.55 heads) | 1.27..1.55 | size comes from the signature |
| top of the horns | 204..212 (8..16 above the crown 196) | 201..212 | Umbral A's 16 on a narrow shell read too tall |
| lowest front edge | 163..165 | 161..165 | meets the collar |
| face plane | 0..3 in front of the face (z -20..-23) | -20..-26 | |
| T void: top / bottom | top 184..186, bottom 168..172 | top 184..186 on every accepted helm | C's top 188.8 was the highest of 20 |
| T void area | 60..90 u2 | Torva 81, Oathplate 82 | one big dark figure |
| eye glow | 2..6 u2 in total, inside the T arms | Torva 3, Masori 8 | an accent |
| horn width broadside | >= 2 units at the root, tip may taper to 1 | median 1..4 | under 1 unit broadside -> a broken line at 1x |

## Stage 2: grey mesh (Blender 5.2, `osrs_mesh.py`)

Build in worn space with the bare head imported beside you (`author-pack/labels/body-kits.json`, hair + jaw kits).

```python
import sys
sys.path.insert(0, r'{ROOT}\studies\tools-blender-craft')
import osrs_mesh as om
# 1. SHELL = the bare head pushed out 0.5..2 units (do NOT lathe a round shell: Umbral A was a 16-sided lathe).
#    Start from the hair+jaw kit vertices, offset along normals by 1.0 (crown 2.0, nape flare 3..6), keep its planes.
# 2. FACE PLATE: one beveled plate across the front, the T cut THROUGH it (a hole, then a black back plate 0.5..1 behind:
#    real voids are painted black at almost the frame's depth, recess -0.3..2.8).
plate = om.beveled_plate(20, 24, 2.5, curve=6, keel=1.5, taper=0.12, bevel=1.0, corner=2.0)
# 3. GOLD FRAME: a raised strip 1.5..2 units wide around the T edge, standing 0.5..1 proud of the plate.
# 4. HORNS: one blade, mirrored (x -> -x), rooted in a temple boss (a recessed_socket without gem, or a short limb).
horn = om.faceted_blade(18, 5, 3, bevel=0.8).moved(12, 196, -4, rot_z_deg=-35)
boss = om.recessed_socket(radius=3.5, depth=1.0, collar=1.5, gem=False)
# 5. BROW DIAMOND: 4 x 4, 1.5 proud, on the centre line.
# fuse everything that touches into ONE skin, snap to whole units:
piece = om.fuse([om.to_blender(s, f'part{k}') for k, s in enumerate((plate, horn, boss))], 'Warhelm')
```
(The primitive calls show the API; the sizes are starting points. Position each piece against the bare head and the
concept, not from these lines.)

Grey-mesh checks before any paint:
- Look at it as a black silhouette, front and side, at 1x beside Torva and Justiciar: one decided curve per side,
  the two horns a mirror pair, nothing poking out unexplained.
- Count the plates you can see at 1x on the temple and cheek: two or three large planes, not a patchwork.
- Form numbers the real helms share (the checker prints them): 214..377 faces; no flat-shaded faces; edge length folded
  over 45 degrees 0.27..0.44; concave creases (<= -30 deg) 0.06..0.17.
- Draw priorities in the material names (`_pN`): shell 6, frame and brow diamond 7 (strips lying on the shell must be
  drawn later), void back plate 5. Real helms: shell 6 (Torva 192 of 214 faces), inner 5, Justiciar trim 7.
- Labels: export with the head label, then run `tools/label_armour.py OURS.bin head OUT.bin --template 26382`
  (real helm labels are 1 head, 2 neck ring at 164, 3 jaw; the checker FAILs anything else).

## Stage 3: paint (`osrs_paint.py` + `ARMOUR_RECIPES`)

```python
sys.path.insert(0, r'{ROOT}\studies\research-armour-craft')
import osrs_paint as op
from armour_recipes import ARMOUR_RECIPES as AR
recipes = {
    'steel':  op.recipe('metal', base=(0, 0, 44), spread=30, tones=8,            # the concept's mid-grey steel;
                        w_up=0.25, w_height=0.10, w_open=0.40, w_crease=0.35,      # weights of helm_dark_steel
                        w_ridge=0.0, w_plane=0.30),
    'gold':   op.recipe('accent', base=(7, 5, 62), spread=24, tones=4),           # Justiciar 6/3-4 L53-80, Masori 6/5
    'frame':  AR['visor_frame'],          # tag the steel faces that touch the T as their own part (board 03)
    'void':   AR['void'],                 # colour 0, ONE flat tone: every real helm reaches L 0
    'glow':   op.recipe('flat', base=(5, 7, 66)),                                 # orange eyes, one tone, 2..6 u2
}
def tag(ob, poly):
    part = om.part_tag(ob, poly)          # the tags you gave in Stage 2
    return {'shell': 'steel', 'horn': 'steel', 'boss': 'steel', 'frame': 'gold', 'diamond': 'gold',
            'void': 'void', 'eye': 'glow', 'rim': 'frame'}.get(part, 'steel')
print(op.format_report(op.paint_objects(bpy.data.collections['Worn'].objects, tag, recipes)))
```

Read the report against the real helms: darkest paint 0; main steel span 25..50; creases darker than the rest
(-36..-3 on every accepted helm); paint change inside flat areas 0.10..0.28 (C 0.07 was flat-planed); mean |dL|
across materials 15..44 (gold against steel: keep it in that range, a 60-step jump reads as a sticker).
Then LOOK: at 1x the T must read as one black figure inside a lit frame (Torva on board 01). Board 03 showed that a
ramp alone paints Torva's frame mid-dark; if the frame does not read, light the frame plate by hand (Torva's rim faces
are L 49..72).

## Stage 4: the complete item and the checks

1. **Export** (unchanged): `tools/blender_export.py OUT.bin --collection Worn --priority 6`, then labels (Stage 2).
2. **Female**: a separate model. Real helms: x and z x0.88..0.94, height x0.95, centre 4 units lower (band -6.5..-2).
   Scale about the head centre (0, 182, -8) on x and z only and move it down 4; then look at it on the female figure:
   `research_pose.exe CACHE out.bmp gender=1 zoom=300 aim=head cell=170x170 model:FEMALE.bin@head+hair+jaw`.
3. **Ground / inventory model**: the worn mesh (same faces, as on every modern plate helm: 0.87..0.98 of the worn
   count) moved so its lowest point is at height 0 (real -4..+1), standing upright. Look at it on the tile:
   `research-items/item_view.py ground out.png --model GROUND.bin --view view.json`.
4. **Icon**: start from Torva's fields: zoom 740, angles (34, 2047, 0), offset (0, -2); plate helms use zoom 540..984,
   xan 22..215. Render with `research-items/item_view.py icon`, compare beside Torva's and Justiciar's icons (board 02).
5. **Chathead**: a separate dialogue model about 4x the worn size (real 3.0..5.0x) with 1.0..1.8x the faces;
   male and female may share it (6 of 10 real helms do). Follow ITEMS.md "Making a dialogue helm".
6. **Checker** (every line is printed with its real band):
   ```
   P R/armourcheck.py OUT-labelled.bin --slot helm --ground GROUND.bin --female FEMALE.bin
   ```
   FAIL = fix. LOOK = render it beside Torva and Justiciar and decide; say in the report what you decided.
   Then the existing gates: `research-fit/fit.py`, `tools/gate.py` (worn), `blender_preflight.py --mode equipment`.
7. **Board for the owner**: board 01's layout with the warhelm in a column: close front and 3/4, the 1x row, and the
   1x row blown up x3; beside Torva, Justiciar and Meridian v5 on their sets; plus female, ground, icon, chathead.
   Write under it what is worse than the references, plainly.

## For a full set later (body and legs)

Measured bands (ARMOUR-CRAFT section 3): shoulder width 1.14..1.43x the bare figure, pauldrons 2..8 past the bare arm,
waist hugging the body (clearance -1.5..0.7), central motif 30..320 u2 (Torva 238), legs 1.00..1.24x at the hip with
2..4 layers at the tassets; body priorities 3 (under-layer) and 10 (outer plates), legs 1 (0..2); body and legs must
not share coplanar faces on one priority; female bodies are separate models about 0.73..0.95 as wide. Recipes:
`plate_dark_steel` (calibrated on Torva's platebody), `bright_steel`, `gold_trim`, `blue_cloth`, `lining`. Ground:
bodies lie on their back (height 23..33 of a 47..65 long side; `om.slumped_ground_drop(..., rolls=(3, 6, 9, 12),
up_max=0.22)`), legs lie flat. Check with `armourcheck.py BODY.bin --slot body --pair LEGS.bin --ground ... --female ...`.
Our Strong Meridian v5 set stands off more than any real set (5 LOOK lines): those lines describe the game, not the
owner's limit.
