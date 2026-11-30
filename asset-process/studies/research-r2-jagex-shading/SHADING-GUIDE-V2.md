# SHADING-GUIDE-V2: surface rules for OSRS-style models   (every rule UNTESTED)

These rules come from research track R2 (SHADING-ANATOMY.md) and board-02. None of them has been judged by the owner.
An asset that follows them is **ready to show**, not good. Each rule names its evidence and the observation that
would falsify it.

## The short version

1. **Smooth-shade every face.** Never flat.
2. **Design the value map per plate yourself:** void, dark, body, light and glow. A formula will not do it for you.
3. **Put the darks and lights on the surfaces the camera sees**, not in holes.
4. Prefer **tinted neutrals** (s1–s3) to pure s0 grey, except for true polished metal.
5. **Let the Gouraud light make the gradients.** Paint one tone per plate.
6. **No bitmap texture**, unless the substance is lava, ice, magic or foliage.

## Rules

**V1. All faces smooth (render type 0).** No `_flat` materials; `use_smooth` on every polygon.
- *Evidence:* 0 flat faces and 0 split normals on all 10 real models (2017–2025). On a worn item the client welds
  equal coordinates anyway (`Model::combine`), so hard normals are impossible there. Our builds run 6–100% flat.
  Board-03 shows the triangle-step "crumple" this causes.
- *Hard lines* come from paint steps between plates and from the silhouette.
- *Falsified if* the owner prefers a flat-shaded variant of the same mesh and paint on an A/B board.
- *Tool:* `osrs_paint_v2.paint_faces(..., smooth=True)`, `repaint_file(..., smooth=True)`,
  `paint_objects(..., smooth=True)`.

**V2. Paint one tone per plate.** A plate is one material's faces joined across folds of less than 30°. Change tone
only where the form folds, or where the role map says so. Do not add random per-plane offsets: osrs_paint v1's
`w_plane` is noise.
- *Evidence:* plates explain 0.46–0.97 of real within-material L.
- *Caution:* this rule does not separate Jagex from our builds (ours 0.57–0.94). It is necessary, not sufficient.

**V3. The role map is the texturing.** Before painting, decide per plate which of these it is:
- **void**: near-black L ≤ 6. Slits, mouths, eye recesses, the gaps between bands.
- **dark**: a band or panel, about 0.75 of the material's spread below the base.
- **body**.
- **light**: the frame, rim or bevel around a void or an opening, about 0.85 of the spread above the base.
- **glow**: a fixed accent colour.

Write the map in the brief and paint it with `roles=`.
- *Evidence, board-02 (held-out real meshes):* a 4-level role map painted flat recovers the real per-face pattern at
  r +0.61 to +0.75. Both procedural painters reach −0.12 to +0.71: v1 +0.30..+0.71, v2-auto −0.12..+0.46. The role map
  also gives the lowest render error.
- *Evidence, SHADING-ANATOMY §3.2:* geometry cues predict real paint only at median r ≤ 0.36, with flipping signs.
- *Falsified if* an asset with a hand-designed role map is judged no better on "texturing" than its v1-painted twin.

**V4. Darks and lights go on visible surfaces.** Aim for some near-black (L < 15) on the exposed surface (openness at
least 0.8), wherever the design has one: real models carry 7–28% (five of nine), ours 5% or less. Do not use the
darkest tone as ambient occlusion in cavities.
- *Evidence:* on Oathplate, Justiciar, Twisted bow and the pillar, the real void faces are at least as exposed as the
  rest. Our voids sit at openness 0.09–0.45.
- *Allowed:* a mild lean, open plates lighter inside one material (real median r +0.36). v2's field does this.
- *Falsified if* the owner reads cavity-blackened variants as more "textured" than graphic-dark variants of the same
  mesh.

**V5. Use tinted neutrals for dark masses.** Charcoal, shadow-steel and hide on s1–s3 with a hue: Oathplate s2,
Araxxor s1, Vorkath s3. Keep s0 for true polished or neutral metal, and then give it a wide value range (L 0–72 on
Torva) plus a coloured glow accent.
- *Evidence:* real main materials are at s1+ for 46–100% of the area on seven of nine models. Ours are 66–85% s0.

**V6. Within one material, step hue by at most 1 and let saturation carry temperature.** On dark armour gold, drop
saturation 1–1.5 in the darkest fifth (Sol). Dark warm metal may stay fully saturated (pillar gold s7 at L 9). Light
polished metal goes near-white (Sol silver L 62–102), and the light does the rest.
- `hue_shadow` and `sat_shadow` in the v2 presets.

**V7. No bitmap texture on gear, bosses or architecture.** 0.063% of 2022–2025 faces are textured, all lava, ice,
magic or foliage. If you use one, use it only on such a substance, on its own plates, and keep a bare-HSL control
beside it.

**V8. Look at the GREY render (board-03 column 2) before you paint.** On Jagex models most of the visible value
variation is the light: the paint share of shown-L variance has a median of 0.26. If the grey render of your mesh
reads as crumpled or blobby, **paint will not fix it**. That is a geometry problem.
- Board-02: repainting the Warhelm and Quiver v4 with any formula moves the render only 2–6 L*.

## Using osrs_paint_v2.py

```python
import sys; sys.path.insert(0, r'{ROOT}\studies\research-r2-jagex-shading')
import osrs_paint_v2 as p2
recipes = {'steel': p2.recipe('metal', base=(0, 0, 30)),        # presets: metal hued leather accent organic flat
           'hide':  p2.recipe('leather', base=(4, 2, 22)),
           'gold':  p2.recipe('accent', base=(7, 6, 48))}
# Blender:  tag(ob, poly) -> key ; role(ob, poly) -> 'void' | 'dark' | 'body' | 'light' | 'glow' | None
res = p2.paint_objects(objs, tag, recipes, role=role, smooth=True)
# binary (one-part model, keys/roles in file face order); only colour (+ render-type) bytes change:
p2.repaint_file('in.bin', 'out.bin', keys, recipes, roles=roles, smooth=True)
```

Without `roles=`, v2 paints its automatic plate field: plate-mean openness 0.8 plus up 0.3, quantised to the preset's
tones. **That mode tested worse than v1 on all three held-out real meshes. Use it only as a starting point and author
the role map.**

## What R2 did not establish

- That following these rules gives an asset the owner accepts. No asset has been built and judged under them.
- Role levels (dark −0.75, light +0.85 of the spread) and the presets' spreads come from one dev set of six real
  models. They are not tuned to taste.
- How to design a good role map. That is the open authoring question, and the next study should be per-asset
  role-map design against the concept, judged by the owner.
