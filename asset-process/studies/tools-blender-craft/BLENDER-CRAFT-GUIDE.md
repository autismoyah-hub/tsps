# BLENDER-CRAFT-GUIDE: copy-paste usage for Stage 2 and Stage 3 authors

Every authoring rule and default in this toolkit is **UNTESTED**: nothing built with it has been judged by the owner
yet. A clean preflight, a PASS gate or a pretty number means the asset is ready to be SHOWN, never that it is good.
Measurements behind the defaults: `PAINT-STUDY.md`. Proofs and their honest critique: `REPORT.md`.

Toolkit folder `{ROOT}/studies/tools-blender-craft/`. Blender 5.2.2 LTS, headless. Nothing here edits
`tools/`; it imports `blender_kit` and runs `blender_export.py` as they are.

| module | runs in | what for |
|---|---|---|
| `osrs_mesh.py` | anywhere (Blender layer: `to_blender`, `fuse`, `snap_integer`) | Stage 2 primitives in game units |
| `osrs_paint.py` | Blender (`paint_objects`) or anywhere (`paint_faces`, `diagnose`) | Stage 3 facet paint |
| `blender_preflight.py` | Blender (`preflight`) or venv CLI on a `.bin` | before every save/export |
| `craftgeo.py` | shared | cavity/AO, dihedrals, shells (used by all three) |

```python
import sys
sys.path.insert(0, r'{ROOT}\studies\tools-blender-craft')
import osrs_mesh as om, osrs_paint as op
from blender_preflight import preflight
```

## Stage 2: build with primitives (game units, x / y_up / z, front view looks from -z)

```python
plate = om.beveled_plate(46, 40, 5, curve=9, keel=2.5, taper=0.22, bevel=2.0, corner=3.2,
                         socket=dict(radius=5.5, depth=2.5, collar=2.5, collar_height=1.6, gem=True, brow=1.2))
lames = om.carved_chitin_segment(42, 15, 7, plates=3, crest=1.8, seam_depth=0.18).moved(-21, 15, 1.5, rot_y_deg=90)
fin   = om.faceted_blade(24, 10, 4, bevel=1.1).moved(0, 19, 3.5, rot_x_deg=-14)
arm   = om.tapered_limb([(0,0,0),(0,20,2),(0,38,0),(0,60,-3)], [7,9,6,8], ring=10,
                        swell=[(1, 0.25, 0)], folds=[(2, 0.2, 90, 30)])     # joints narrowed by YOUR radii
tags = sorted({t for s in (plate, lames, fin) for t in s.tag})
obs = [om.to_blender(s, f'Piece {k}', tag_list=tags, origin=k, smooth_tags=('gem', 'limb'))
       for k, s in enumerate((plate, lames, fin))]
piece = om.fuse(obs, 'Piece')      # ONE welded skin (exact boolean), then snapped to whole units and repaired
```

- Every builder returns a closed, consistently wound, outward `Shape` with a part tag per face; `to_blender` stores
  the tag as face attribute `part` (and `origin` if given), one vertex group per tag, flat-shaded grey materials
  (`smooth_tags` stay Gouraud). `om.part_tag(ob, poly)` reads it back.
- Sockets and collars are cut INTO the plate's rings (no plug, no sticker). Separate primitives that touch must be
  `fuse`d: cleancheck's [quoted words withheld] line fell from 0.48 to 1.00 on the proof asset when they were.
- `fuse` can still leave non-manifold edges at whole-unit scale (4 same-direction edges remained on the proof's upright
  copy): read the preflight.
- Ground items: `V2, info = om.slumped_ground_drop(V, F, show=(0, 0, -1))` lays the object level on the side you
  name face-up, searches a small roll/yaw for low axis/up shares, slumps it, floor at y = 0. For chest-like plates pass
  `rolls=(3, 6, 9, 12), up_max=0.22` (real chest armour ground: flat-top 0.15-0.22, tilt 0); for packs/sacks keep
  the default limits (0.12 / 0.15). Check `info['ok']`, then LOOK at it on the tile.
- Details under ~2 game units do not survive the export's whole-unit weld: preflight reports collapsed triangles.

## Stage 3: paint (on the frozen Stage 2 geometry)

```python
recipes = {
    'leather':    op.recipe('leather', base=(4, 2, 24), spread=20),
    'steel':      op.recipe('metal',   base=(40, 0, 42), spread=26),        # metals neutral: s 0
    'steel_lip':  op.recipe('metal',   base=(40, 0, 58), spread=20, tones=6),
    'gold':       op.recipe('accent',  base=(6, 6, 52), spread=30),
    # optional: op.recipe('leather', base=(4,2,24), texture=32) -> texture only on large exposed flat faces
}
def tag(ob, poly):                     # -> key | (key, part) | None (leave alone). Part = where seams break.
    return ('gold', 'clasp') if 'lozenge' in ob.name else 'leather'
report = op.paint_objects(bpy.data.collections['Worn'].objects, tag, recipes)
print(op.format_report(report))        # tones, L p10/50/90, r(L, up), within/flat/across paint-change numbers
```

- `base` is the material's MID tone in the game's 6-3-7 HSL; the module builds an uneven ramp of `tones` levels
  spanning about `spread` (p10..p90), drives each polygon by: up-facing (`w_up`), height (`w_height`), openness/AO
  (`w_open`, BVHTree hemisphere rays inside Blender, deterministic), creases (`w_crease`), ridges (`w_ridge`, <= 0 by
  default: no bevel lift), and one stable tone per smooth plane (`w_plane`); smooths along folds under 30 degrees, then
  quantises. Darker tones step hue -1 / sat -1 (`hue_shadow`, `sat_shadow`). Two parts of one material meeting on the
  same tone get a one-step break. Presets: `metal`, `leather`, `cloth`, `accent`, `chitin`, `flat`. Override any key.
- Paint the whole worn or ground collection in ONE call (joint occlusion). Existing `_flat/_pN/_dN/_aN` suffixes are
  kept, so priorities and flat shading from Stage 2 survive.
- Read the report against the real bands it prints: paint change inside flat areas 0.10-0.25, across-material |dL|
  12.6-25.3 (real up to 32), main material span 20-30+.
- Textures: default none (0 of 13 top real models use one; a textured face discards its HSL). If you try one, export
  a bare control and show both.

## Before every save / export

```python
preflight(bpy.data.collections['Dropped'].objects, mode='ground')      # boss | equipment | ground | scenery
```
```bash
P blender_preflight.py out.bin --mode ground --json pre.json     # same checks on the exported binary; exit 1 on FAIL
```
FAIL = inside-out or flipped winding, unwelded duplicates, triangles that collapse at whole units, floating detached
shell, base off the floor. LOOK = outside a measured real band: look at the render. Then the real gates:
`tools/gate.py original-object ...`, `research-clean/cleancheck.py def:YOUR.json`, `research-gap/gapcheck.py YOUR.json`
(give gapcheck a def JSON, not a `.bin`: with a `.bin` it writes into research-gap/data).

## Export (unchanged)

```python
import runpy; sys.argv = ['blender', '--', OUT, '--collection', 'Worn', '--priority', '3', '--labels', '8,4']
runpy.run_path(r'{ROOT}\tools\blender_export.py', run_name='__main__')
```
Keep the script that made the asset with the asset; re-run it in a fresh Blender and compare hashes (both proofs here
reproduce byte for byte).
