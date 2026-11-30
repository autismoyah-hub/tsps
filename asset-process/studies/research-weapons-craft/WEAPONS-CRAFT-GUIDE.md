# WEAPONS-CRAFT-GUIDE: Stage 1-4 handbook for bows, 2h weapons, 1h weapons and off-hands

**Every rule here is UNTESTED**: it is what 17 real endgame items measure (WEAPONS-CRAFT.md), not something the owner
has judged on one of our assets. A model that passes every check is READY TO SHOW beside the real reference, never
"accepted". The stages are the four checkpoints of `research-jagex-craft/STAGED-WORKFLOW.md`; nothing from a later
stage early (no paint in Stage 2, no server rows or motion before Stage 3 is GO).

```
P = {PYTHON} -I -B        (Git Bash)
B = "{BLENDER}" -b --python-exit-code 1
WC = {ROOT}/studies/research-weapons-craft       CRAFT = {ROOT}/studies/tools-blender-craft
```

## The class sheet (measured; copy the column for your class into your design-intent)

| | bow | 2h (staff, scythe, axe, maul) | 1h | off-hand (shield, ward, defender) |
|---|---|---|---|---|
| wear_positions | `[3, 5, -1]` | `[3, 5, -1]` | `[3, -1, -1]` | `[5, -1, -1]` |
| labels (every vertex / face) | 50 / 29, or 27 / 15 | 50 / 29 | 50 / 29 | 161 / 55 (plate), or 28 / 16 (defender) |
| export flag | `--weapon` (= 50,29, priority 10) | `--weapon` | `--weapon` | `--labels 161,55 --priority 10` |
| hand (bind centroid x, up, z) | 27: (-30.8, 96.3, 0.7) | 27 | 27 | 28: (30.8, 96.3, 0.7) |
| bind pose | level, limbs front-back, gripped at mid-length (0.49-0.50) | level along front-back, grip 0.17-0.50 from the butt | level, blade FORWARD (-z), grip 0.13-0.17 from the pommel | plate faces +x, centre 6-17 u outboard, inner face 5-11 u inside the hand x |
| span (worn) | 128-209 u | 151-301 u | 128-155 u | 54-137 u |
| faces | 272-420 | 262-788 | 94-262 | 116-432 |
| thinnest members (p10) | 2.0-11.9 u; string = flat ribbon >= 2 u wide | 4.6-5.9 u | 2.2-6.0 u | 1.7-9.5 u; plate depth 14-36 u |
| main paint | dark opaque (Twisted, Dark bow) or translucent crystal / energy (Bowfa, Venator) | dark/mid metal 4-10 tones + ONE accent family | blade metal 4-8 tones + small hilt accent | face material 59-92 % + one trim family |
| server rows | stand 808 / walk 819 / run 824 / attack 426 (or own) | OWN stand/walk/run + attack (generic ones hang the weapon) | 809 or 808 / 819 / 824, attack of the style | 808 / 819 / 824, block 1156 or 424 |
| ground | separate model, flat (<= 5 deg), unlabelled, 0.76-1.07 x worn | flat, 0.55-1.0 x worn (big heads shrink) | flat, 0.85-1.2 x worn | flat, 0.85-1.03 x worn |
| female | own model moved 1-6 u inward (+x), 3-7 u down; or reuse male with `wear_offset` 6 | same | same | own model moved 3-8 u inward (-x), 4-8 u down; or reuse with offset 6 |
| icon | corner to corner, 26-33 px box, 17-30 % filled, zoom2d 1382-2128 | same | same | 27-31 px box, 26-56 % filled, zoom2d 717-1789 |

## Stage 1: reference and concept pack (no Blender)

1. Pick the TWO real items of your class nearest your design (the study set above or any other real item) and put
   them on the board from the start: `P $WC/boards.py 1` / `2` draws the study set; for ours beside two refs use
   `research-jagex-craft/equip_board.py OUT.png --slot weapon --ours model:PATH@weapon --refs item:A item:B
   --ground-ours ground.bin --ground-refs A B` (its weapon band is untested by eye; look at the crop).
2. Write `design-intent.json`: class; span in units (inside the class band); grip station; label scheme; the material
   roles you will use (from `weapon_recipes.py`: e.g. `dark_metal` + `blood_trim`, or `crystal` + `grip_leather`);
   the ONE accent family and where its largest patch sits (real largest patch 4-77 px at 1x, median ~17); the attack
   sequence it will play (a real one of the class: 426, 8056, 10172, 9493, 7516, 9471, 8145, 390 ...).
3. Silhouette first: real weapons are open, branching shapes (broad solidity 0.26-0.53) with ONE long diagonal that
   still reads at 1x (30-55 px long in game). Plan the silhouette at 1x before any detail.

## Stage 2: grey mesh in the real bind pose

Model in osrs_mesh coordinates (game units, x / y_up / z, front view from -z) along +y, at any convenient place; the
bind pose is then COPIED from your nearest real reference, so you never hand-place the weapon at the hand.

```python
import sys
sys.path[:0] = [r'{ROOT}\studies\tools-blender-craft', r'{ROOT}\studies\research-weapons-craft']
import osrs_mesh as om, weapon_pose as wp

# --- 1h example: blade along +y from the guard, handle below (grip point = where the fist closes)
s = om.faceted_blade(112, 15, 5, bevel=1.5, tag='blade')
s.merge(om.tapered_limb([(0, -30, 0), (0, -20, 0), (0, -8, 0), (0, 0, 0)], [4.0, 3.2, 3.0, 3.4], ring=8, tag='grip'))
grip = (0, -12, 0)                                  # 0.14 of a 142 u length from the pommel: inside 0.13-0.17
ref = 26219                                         # Osmumten's fang (1h). Bows: 20997 / 11235; 2h: 22325 / 21003 /
                                                    # 27275 / 28338; plates: 22002 / 12817; defender: 22322
V, F, T, P = s.arrays()
Vb, info = wp.bind_like(V, ref, grip)               # our (long, mid, thin) axes onto the ref's worn axes, grip on its grip
Vg, ginfo = wp.ground_like(V, ref)                  # lying as the ref's ground model lies
worn, ground = wp.apply(s, Vb), wp.apply(s, Vg)
ob_w = om.to_blender(worn, 'Worn');  ob_g = om.to_blender(ground, 'Ground')   # then move each into its collection
```

- **Bows**: two `tapered_limb` limbs (ring 8, radii tapering to >= 2.5 u at the tips: real p10 2.0-11.9), a wrapped grip
  at mid-length (`grip` = its centre: real 0.49-0.50), and the string as a FLAT RIBBON at least 2 u wide (the Venator's
  is 2 u wide, 0 thick); do not make it a round 1 u wire. Label scheme 50 (Twisted bow) needs nothing else; the hand
  scheme 27 (Bowfa, Dark bow) is the alternative, written with `--labels 27,15 --priority 10`.
- **2h**: shaft `tapered_limb` 4.6-6 u thick, head from `faceted_blade` / `beveled_plate`; grip 0.17 (maul) to 0.50
  (scythe) from the butt. Allow the head to pass through the ground on impact: the real ones do (-10 to -22 u).
- **1h**: blade forward, grip 0.13-0.17 from the pommel, cross-section p10 >= 2.2 u.
- **Off-hand plate**: `beveled_plate` with its display face toward -z, then `bind_like(V, 22002 or 12817, grip)` with
  `grip` = the centre of the arm strap on the back. It must face +x and wrap the forearm (inner face inside the hand x);
  plate depth 14-36 u, not paper thin. Defenders are 1h-shaped on hand 28 (`ref=22322`, `--labels 28,16`).
- If the automatic axis signs put the head on the wrong end or the plate backwards, pass `flip_long=True` /
  `flip_mid=True` and LOOK again. Nothing replaces the posed render beside the reference.
- **Shading**: 11 of 17 real items are 0 % flat-shaded (every opaque bow, every 2h, Fang, Voidwaker, Dragonfire ward,
  buckler, Elidinis' ward); flat shading is for crystal (Bowfa 0.88, Saeldor 0.84) and small hard parts (Rapier 0.39,
  Avernic 0.66). `om.to_blender` flat-shades every tag not in `smooth_tags`: for an opaque weapon pass all its tags,
  e.g. `smooth_tags=tuple(set(worn.tag))`, and keep `_flat` only on crystal faces.
- Fuse touching primitives (`om.fuse`), keep details >= 2 u (the whole-unit weld collapses smaller ones), export grey.

Export (Blender headless, same script that built it, kept beside the asset):

```bash
$B --python build_my_weapon.py                     # builds, poses, exports grey (your script)
# inside the script, for the worn model (1h/2h/bow):
#   sys.argv = ['blender', '--', OUT_WORN, '--collection', 'Worn', '--weapon']
#   runpy.run_path(r'{ROOT}\tools\blender_export.py', run_name='__main__')
# off-hand plate: '--labels', '161,55', '--priority', '10'      ground model: no labels flag, '--priority', '10'
$P $WC/weaponcheck.py worn.bin --class 1h --ground ground.bin --grey [--female female.bin] --json check.json   # Stage 3+: drop --grey
```

Stage 2 is GO only with: weaponcheck no FAIL with `--grey` (paint rows skipped), the posed render beside the two refs at
3x close and 1x (stand, the class attack's longest-held and greatest-reach frames: `boards.py` shows how), the ground
line-up, and the author's own list of what is worse than the reference.

## Stage 3: paint (frozen Stage 2 geometry)

```python
import osrs_paint as op, weapon_recipes as wr
recipes = wr.recipes(op, ['dark_metal', 'grip_leather', 'gold_trim'])      # opaque roles, measured bases and spreads
def tag(ob, poly):                                    # -> role | (role, part) | None (translucent faces: leave alone)
    part = om.part_tag(ob, poly)
    return {'blade': 'dark_metal', 'edge': 'dark_metal', 'grip': 'grip_leather', 'cap': 'gold_trim'}.get(part)
report = op.paint_objects(bpy.data.collections['Worn'].objects, tag, recipes)
print(op.format_report(report))
# translucent faces: material name from the measured roles, e.g. wr.alpha_material('crystal') -> 'hsl_32_1_105_flat_a75',
# wr.alpha_material('glow') -> 'hsl_5_7_70_p11_a140' (priority 11, drawn over the staff, as Tumeken's shadow)
```

Real targets (weaponcheck prints them): opaque main material 4-11 tones over a p10..p90 span >= 10 L (dark metals:
p50 12-39 with a few bright faces up to 61-101); within-material paint change >= 0.09 of same-material edges; ONE
saturated accent family (s 4-7: red h0-3, gold h6-7, ember h4-7, void h50); no textures (0 of 17 real); crystal =
alpha 75, flat-shaded, L 99-105, 1-3 tones; spirit / ward glass alpha 75-150 at s7. The armour band "flat-area change
0.10-0.25" does NOT apply to weapons (real 0.00-0.31): read it, do not chase it.

**Check the realised ramp.** In the self-test (`P $WC/weapon_recipes.py selftest`) `dark_metal` asked for a 40 L spread
and realised 14 L (p10..p90 19-33) on a small blade, which renders near black at game light. Read
`op.format_report`: if the realised p90 is far below the real p90 for that role (Twisted bow 94, Scythe 61), raise
`spread` or `base` and repaint. This is a known gap in the recipes, not a rule.

Stage 3 is GO with: weaponcheck no FAIL including paint rows, paint report inside the real bands, and the 3x / 1x
boards beside the refs (the accent must still read at 1x).

## Stage 4: motion, server rows, ground, icon, female

- **Server rows** (TSPS `item-gameplay.json`, `item-combat-styles.json`): a new 2h needs its own stand/walk/run (real
  2h items all have them: 8057, 10169/10170/11170, 9494/1703/1707, 7518/7520/7519) or it hangs as the bind pose holds
  it; the attack sequence must be named per item (the server's generic table plays 440 for the Scythe, 0 for the
  Shadow). A new animation is out of scope here; reuse a real one of the class.
- **Motion check**: render every frame of stand / walk / run / attack / block with craft_pose
  (`weapons_study.py anim` shows the calls); the weapon must stay in the fist in all of them (whole-model labels do this;
  `selftest-1h-held.png` is the proof for an exported .bin).
- **Ground and icon**: `research-items/make_inventory.py WORN.bin weapon OUT.bin --like REAL_ID` lays the worn model
  along the neighbour's inventory axes and fits the icon view (or use `wp.ground_like` for a separate ground model).
  The icon should run corner to corner in a 26-33 px box (weapons), 27-31 px (off-hands).
- **Female**: either reuse the male model and set the female wear offset 6 (the client moves it 6 u down,
  `item_model.rs:116`), or export a female copy moved 1-6 u inward and 3-7 u down (off-hands 3-8 inward toward -x).
- Final board: the 3x / 1x / combat / ground / icon rows of `boards.py` with ours in a column beside the two refs.

## What the checker does and does not know

weaponcheck tests labels, priority, the hand and grip, bind orientation, span, faces, member thickness, plate depth,
the main paint ramp, within-material paint change, alpha values, ground pose and size, female offset. It does not see
style, silhouette quality, whether the accent reads, or whether the design is any good: only the owner's verdict on the
render does.
