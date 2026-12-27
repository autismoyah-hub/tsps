# From a finished design to a standing body

[Setup and runnable example](README.md) · [Other starting points](methods.md) · [Review record](review.md)

Use this route when the subject already has a resolved shape, pose and painted surface. Its first step is **selection**. The original three preferred studies started from finished designs. They did not start from a prompt to sketch three rough bodies. A good drawing tool can faithfully reproduce a poor choice.

A selector works with the designs. A maker works from six views of one design. A reviewer sees the result at real size before anybody rigs it. One person can practise the steps, but cannot then claim an independent reading.

## Choose the design

1. Write the job in one sentence. Include the action the player must see, footprint, height, contact surface and usual camera. Keep that sentence with the selector.
2. Search a library of **original designs you may use**. Try a broad visual search and a second one by subject. Include small bodies and unconventional names. Deduplicate the same model in different colours before comparing shapes. Where a complete original is missing, [develop one separately](methods.md#when-there-is-no-finished-design) and put it back into consideration.
3. Make a numbered contact sheet. The order of source arguments is the key. The two views per entry are 35° and 90°, fitted separately to 228 × 228. This makes a small body look as large as a giant. Use the same order to record the deciding observation and the strongest alternative privately.

The commands below use the [quickstart variables](README.md#try-it-without-a-game-cache) and its two sample sources. Substitute your own paths, assigned height and footprint. Run from your private work folder.

```powershell
& $P $X sheet candidates choices.png first/selector/01.glb first/selector/02.glb
```

Look at the weight-bearing foot, angle of the brow, line from head to trunk, paint wrapping onto the far side, and spaces between moving parts. A bird that will throw something from its bill needs an open path under the beak. A tucked foot in a flying pose gives the maker no evidence about standing. Reject a beautiful profile if it hides the required action from the play camera. Inspect both sides, rear, underside and high views of the finalist. Fix the pose or finish upstream if the unseen side is unresolved.

A single original can exercise the drawing and construction steps. Record the missing selection step. For a fidelity comparison, freeze the winner and keep any further design revisions separate.

## Keep comparison references separate

A private board of actual local NPCs helps the **reviewer** study materials, poses and same-function peers. It is a second board with a different job. These commands need a configured revision 239 cache.

```powershell
& $P $K find bird npc
& $P $X sheet refs peers.png 281 282 283
& $P $K sheet make 283 peer-turn.png --as 0,90,180,35
& $P $K sheet make 283 peer-high.png --tilt 40
```

Replace the example IDs after checking what each actor actually does. Supply up to 72 IDs in display order. For each record a testable observation, including one that challenges the current choice. A fitted modelling pose obscures size and movement. Verify both later in the client. Keep these references, IDs and observations away from a blind maker. Keep all game-derived material private.

## Prepare the source

| Source | Preparation |
| --- | --- |
| Single painted GLB | Bake the pose and transforms into a static scene, Y up and facing +Z. Embed the buffers and paint. Give `--high` in game units. |
| An original kit `model.bin` | Use a saved HSL body facing negative back. With no height override the raw vertical extent sets the height. |
| Folder or `asset.json` | List original relative `.bin` paths inside the folder. Definition scale and recolours apply. Numeric game models and external parts are refused. A failed-build marker must be resolved before use. |

The GLB drawing path uses vertex paint, base-colour tint and interpolated UV set 0. It supports multiple scene nodes, mirrored transforms and embedded WebP with a suitable Pillow build. Use uncompressed triangle geometry, ordinary repeat wrapping, and bake UV transforms, animation, skinning and shape keys before export. Keep important marks in the base colour. Surface paint is sampled at up to 256 × 256. Alpha masks cut holes, blended surfaces use a cutoff, and reflections and material lighting are omitted. Compare fine stripes, transparent tips and dark areas against the designer's original. A geometry or texture conversion that loses them needs fixing before handoff.

Verify the facing with a distinctive feature. If the entire source faces the wrong way, set the same `--turn` value in degrees on both `candidates` and `brief`. A half-turn corrects a GLB facing −Z. Turning cannot repair a reflection.

## Freeze the maker packet

```powershell
& $P $X sheet brief first/selector/02.glb study-a --high 230 --size 2 --sheet-only
```

The default and `--sheet-only` give exactly these files in **a new folder**.

| File | Contents |
| --- | --- |
| `sheet.png` | Front, profile, back, three-quarter at yaw 0°, 90°, 180°, 35°. All level, one orthographic scale, aligned feet, 760 pixels high. |
| `above.png` | Yaw 35° looking down 40°, then yaw 145° looking down 30°. Each fits separately on a 1,500 × 700 canvas. |
| `BRIEF.md` | The maker's assignment, height, footprint, construction constraints, kit commands and deliverables. |

The lowest included point sets zero. The program scales uniformly, centres each panel horizontally and draws at twice final resolution on RGB (96, 100, 108) before Lanczos downsampling. It estimates exposure once per GLB. Gain is capped at 2.2 on the selection board and 1.8 on the drawings. An elevated panel is useful for depth ordering. Never use its pixel scale for a level view.

Open both images. Count the limbs, locate the supports and confirm a marking crosses the expected seam. Check that the eye, left/right orientation and gesture agree between panels. If they fail, repair the source and write a **new** packet. For a separate teaching exercise use `--full` in place of `--sheet-only`. It adds a blank `landmarks.csv`, `views.json` and longer instructions. The drawings are identical.

Give a maker only the three files, in a neutrally named private folder, with access to the read-only kit and a working Python. Keep the name, source, alternatives, other builders, example answer, earlier verdicts, peer board and comparison key apart. The command creates the files. The director controls who can open other folders. For two readings, copy the pristine packet **before work starts** into two isolated locations. Use matching time limits and neither maker sees the other. The original timed exercise allowed up to 45 minutes and one drawing command at a time.

## Measure and build

The maker works in the new folder. Set the same absolute paths for `$P` and `$K` as in the quickstart. Before drawing, read [sheet reading](../craft/sheet.md#read-first-build-second) and then [creature construction](../craft/creature.md). The design and viewing angles are already fixed.

```powershell
Set-Location (Join-Path $Work 'study-a')
& $P $K sheet read sheet.png read --as 0,90,180,35 --high 230
& $P $K calls skin
```

Make a table with columns `landmark, x, up, back, source or decision`. Locate supporting feet, hip and shoulder axes, eye centres, joints, fingertips, crest or tail tips and major paint changes. Add the landmarks the subject needs. Pair front and side by **height**. Use x toward the creature's own left, up from the sole and back away from the face. Positive x appears on the viewer's right from the front. The rear reverses it. The face points toward negative back.

Use one origin. The profile grid estimates depth zero from the feet. For staggered feet that may differ from the desired pivot. With origins aligned, a point at `x = 20, back = −40` projects to about −6.6 across in the 35° view using `x cos(35°) + back sin(35°)`. Confirm a known point before inferring a hidden one. Use the high views to decide what passes in front. Record every inferred join.

Start an empty `osrskit.sculpt.Skin` or `osrskit.pull.Skin`. Shape the trunk, then the bearing limbs, head, hands and identifying details. Use explicit coordinates. Paint the bands, asymmetry, expression and markings on the planes where they belong. Avoid a fixed list of features to remove. Rebuild at each major addition. Use separate filenames to protect both supplied images.

```powershell
& $P $K run build.py
& $P $K sheet make model.bin turn.png --px 760
& $P $K sheet make model.bin high.png --tilt 40
& $P $K sheet make model.bin low.png --tilt -40
& $P $K sheet beside model.bin sheet.png fit.png --high 230 --as 0,90,180,35
& $P $K sheet make model.bin unseen.png --as 215,270,325 --tilt 25
```

In `fit.png` the first two rows are the drawing and the body. In the third, blue marks a missing part and red marks extra material. In the last row, bright patches mark interior colour differences after brightness adjustment. Check the actual two pictures before changing the paint. Lighting, alignment and the way the outline was extracted can also create a bright patch.

Look at the negative space between toes, the eye and brow, silhouette of the far limb, joins under the belly, paint on both flanks, and an angle held out of fitting. High outline overlap can coexist with reversed markings or a vacant expression. Return to the drawing at the first point of disagreement. Preserve the authored static result and ten lines of decisions, weak views and uncertainty.

## Verify the saved files

`build.py` must reproduce `model.bin` and `asset.json` from scratch. The example below uses the demonstration dimensions. Change size and name as appropriate. Add suitable peer IDs for native review after the blind build.

```json
{
  "name": "Standing study",
  "kind": "creature",
  "size": 2,
  "scale": [128, 128],
  "ambient": 20,
  "contrast": 20,
  "build": "build.py",
  "models": ["model.bin"],
  "clips": {}
}
```

```powershell
Set-Location $Work
& $P $X sheet inspect study-a --high 230 --size 2
```

The check counts 1,300–2,000 solid triangles using the kit's `solid()` definition. This excludes hidden faces and high-alpha effects. It cannot tell which solid faces are buried. It checks smooth shading, game paint without textures, lighting, explicit creature kind, footprint, empty clips, absence of bone weights and ground contact. Plain vertex groups may remain. Pass both expected dimensions for a real handoff. The scaled height and ground checks allow one unit of integer rounding. For irregular geometry, tiny parts and gaps use the separate kit checks and visual review.

## Compare and extend

After the [native setup](README.md#optional-native-review-on-windows), use a fresh output for each review. For a second reading, `study-b` must be another built answer to the same assignment.

```powershell
& $P $X native check study-a --all
& $P $X native board study-a --out study-a/board.png
& $P $X sheet compare review-ab study-a study-b
```

Check both studies against the intended height and footprint first. The comparison requires matching footprint and definition scale. The upper row comes from the first argument. `play.png` and `high.png` show assigned scale. `reverse.png` swaps the play rows without changing their pixels. `native.png` normalises both bodies for close inspection in the same arena at a one-tile origin. Its factor is `230 / max(height, 0.62 × width, 0.62 × depth)`, using zoom 3.2 on a 620 × 460 canvas. Never use it to judge actual size.

Give reviewers one order at a time. Keep `comparison.json` with the selector until choices are recorded. Include a known defect when checking whether a reviewer notices a particular failure. Separate a preference for the design from a judgement of faithfulness and from a judgement in play. The [review record](review.md) captures all three.

Once the body is chosen, rig a separate copy. Compare neutral pose, colour and silhouette against the saved static build before studying [motion and encounter timing](methods.md#motion-effects-and-encounters). Test again in the running game. A technically clean packet leaves the owner's judgement open.
