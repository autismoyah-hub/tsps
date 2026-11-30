# ENV-CRAFT-GUIDE: Stage 1-4 handbook for environment scenery (architecture, set-pieces, organic)

**Every rule, default and band in this guide is UNTESTED.** No environment asset built with it has been judged by the
owner. A PASS gate, a 0-FAIL preflight or an envcheck with no LOOK means the asset is READY TO SHOW, never that it is
good. The owner's judgment of the render is the only acceptance.
Measurements behind every number: `ENV-CRAFT.md`. The two proofs and their honest critique: `REPORT.md`.

Folder `{ROOT}/studies/research-environments-craft/`. It imports `tools-blender-craft/` (`osrs_mesh`,
`osrs_paint`, `blender_preflight`, `craftgeo`) and `tools/` read-only and never writes there.

```
P  = {PYTHON} -I -B
BL = "{BLENDER}" -b --factory-startup --python-exit-code 1 --python
```

| module | runs in | what for |
|---|---|---|
| `osrs_arch.py` | anywhere (+ `set_tag_alpha` in Blender) | stepped_masonry_plinth, pointed_arch_pillar (+ pillar_shaft, pointed_arch), animated_fire_core, floating_crystal_cluster, crystal_spire |
| `osrs_organic.py` | anywhere | faceted_rock_cluster, crystal_outcrop, gnarled_trunk, canopy_tier, faceted_canopy_cluster |
| `envprims.py` | anywhere | hull, welded subdivision, lofts, extrusions, `validate` (export faults on whole-unit positions), `make_consistent` |
| `env_recipes.py` | anywhere | osrs_paint recipes: stone, mortar, emblem, basalt, crystal, crystal_shell, bark, foliage, foliage_under; `LOC` light bytes per kind |
| `envcheck.py` | venv CLI | the exported `.bin` against the 20 real models of its kind; ambient/contrast advice |
| `test_prims.py` | venv | every builder through `validate` (run after editing a builder) |

## Stage 1: reference and targets (before any geometry)

1. Pick the kind: `arch` (stone/metal monument), `animated` (brazier, portal, fountain, floating crystal), `organic`
   (tree, roots, rock, crystal outcrop).
2. Put two or three real pieces of the same function and footprint beside your reference. Measure them:
   `P envcheck.py --real ID --kind KIND` prints every number the checker will hold you to; `P scout.py REGEX [minid]`
   finds candidates by gameval name (prints size, faces, animation, ambient/contrast and a map placement).
3. Write the targets down from `data/tables.md` for your footprint. For a 2x2 (real models, ENV-CRAFT.md 2.8):
   architecture 368-762 tall, trees 463-781 tall, 104-192 triangles per tile for architecture, 121-291 organic,
   footprint fill 0.60-0.94 (architecture) / 0.45-0.62 (organic).

## Stage 2: geometry from primitives (game units: x, y up, z; origin = footprint centre; floor y = 0)

```python
import sys; sys.path.insert(0, r'{ROOT}\studies\research-environments-craft')
import envprims as EP, osrs_arch as A, osrs_organic as O
from envprims import om

plinth = A.stepped_masonry_plinth(width=232, depth=232, courses=((26, 0), (22, 14), (18, 14)),
                                  chamfer=3, blocks=3, mortar=2, protrude=2, seed=7)        # one welded loft
top = max(v[1] for v in plinth.v)
rock = O.faceted_rock_cluster(footprint=(170, 170), height=165, rocks=4, style='shard', seed=4,
                              main_share=0.7).moved(0, top - 6, 0)                          # sunk 6 into the plinth
gems = O.crystal_outcrop(base=(0, top + 104, 0), count=6, height=200, radius=13, shell=True, sink=26)
pillar = A.pointed_arch_pillar(height=300, width=96, emblem=True)                           # or arch=dict(span=256)
trunk = O.gnarled_trunk(height=364, base_radius=22, roots=4, branches=3, seed=31)
crown = O.faceted_canopy_cluster(centre=(trunk.tips[-1][0], trunk.tips[-1][1] - 24, trunk.tips[-1][2]),
                                 radius=108, height=180, tiers=3, tufts=2, lobes=5)
fire, rig = A.animated_fire_core(radius=40, height=120, tongues=3, embers=3)                # rig: skeleton.json-style
print(EP.validate(plinth))       # collapsed / open edges / flips / inside-out / duplicates / base: all must be 0
```

Rules (ENV-CRAFT.md section 3):
- Welded and smooth everywhere except crystals: `om.to_blender(shape, name, coll, smooth_tags=<every tag but the
  crystal ones>, tag_list=sorted(set(shape.tag)))`. A crisp stone edge is a chamfer band (>= 2 units), not `_flat`.
- Pieces are separate CLOSED shells that intersect (rock sunk into plinth, roots into trunk); never a floating panel.
  `om.fuse` only if you want one skin; real organic scenery is several shells.
- Every detail >= 2 game units (the exporter rounds to whole units). `faceted_rock_cluster` redraws a boulder until it
  validates; `.attempts` tells you how many draws each needed.
- Animated pieces: one static base; every moving element its own tag with a `_foot` pivot ring (`animated_fire_core`,
  `floating_crystal_cluster` do this and return `rig['skeleton']` in the Solar Brazier's skeleton.json form and
  `rig['alpha']`). Embers and hovering crystals are floating shells BY DESIGN: preflight will report them.
- Size to the real band from Stage 1 before painting (our first tree was 303 tall against real 2x2 trees 463-781).

## Stage 3: paint and the definition's light bytes

```python
import env_recipes as ER, osrs_paint as op
ob = om.to_blender(gems, 'monolith crystals', coll, smooth_tags=(), tag_list=sorted(set(gems.tag)))
A.set_tag_alpha(ob, {'crystal_shell': 150})                  # BEFORE painting: paint keeps the _aN suffix
recipes = ER.recipes('stone', 'mortar', 'basalt', 'crystal', 'crystal_shell', 'bark', 'foliage', 'foliage_under')
def tag(ob, pi):                                             # -> (recipe key, part); part = where seams break
    t = om.part_tag(ob, pi)
    return ('crystal_shell' if t == 'crystal_shell' else 'crystal', 'crystals:' + t)
print(op.format_report(op.paint_objects(objs, tag, recipes)))
```

- Narrow ramps on purpose: the client light makes most of the shading (light r2 median 0.51 architecture, 0.78
  organic). Stone spans ~15 L in 4 tones, bark/foliage 6-8 L in 3 tones. Do not add a gear-style plane mottle:
  scenery changes paint on only 0.003-0.086 of its flat-area edges.
- Stones should be single planar quads (the plinth builder does this): a stone split into two non-coplanar halves
  gets two tones and reads mottled (found and fixed during this track).
- No texture (0 of 20 real scenery models).
- Definition bytes: start from `ER.LOC[kind]` (architecture 10/20, organic 15/15, set-pieces 30/20 ambient/contrast),
  then take `envcheck.py`'s ADVICE line if it differs and LOOK at both.

## Stage 4: checks and the render (in this order)

```bash
BL proof_env.py                       # your build script: build, paint, preflight(mode='scenery'), save .blend, export
BL proof_env.py -- reopen             # fresh process: open the .blend, export again -> must be byte-identical
P ../../tools/gate.py original-object out/X.bin --faces LO,HI --size X0,X1,Y0,Y1,Z0,Z1   # bands from REAL pieces
P ../tools-blender-craft/blender_preflight.py out/X.bin --mode scenery
P envcheck.py out/X.bin --kind arch --tiles 2 --loc out/X.loc
P proof_board.py                      # client loc path on the Fortis floor beside real counterparts, one lens per row
```

- Take the gate's `--size` and `--faces` bands from the real pieces of the same footprint and kind (Stage 1), never
  from your own model. If you fail them, fix the model, not the band.
- blender_preflight's LOOK rows [quoted words withheld] and [quoted words withheld] are calibrated on creatures and
  gear (one skin); multi-shell scenery trips them by design. Its [quoted words withheld] band (0.10-0.25) is
  gear's; envcheck's scenery band is 0.003-0.086 (architecture).
- envcheck: FAIL = base above the floor, duplicate positions, alpha 254/255 faces, an unexplained texture. LOOK = outside
  the real range of the kind: look at the render.
- Render: `board_study.capture('locf:out/X.loc', [2, 2], extent)` gives one client cell; put the reals at the SAME
  lens; look at 1x (focal 450) and 2x nearest as well as close. Say plainly what is worse than the real pieces.
- Keep the build script, the `.blend`, the `.loc`, the logs and the SHA-256 of each export with the asset.
