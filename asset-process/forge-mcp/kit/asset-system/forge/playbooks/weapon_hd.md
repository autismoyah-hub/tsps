# Original held fantasy art

## What has to survive a turn?

Run an in-hand blockout tournament using same-job references and different masses. Name two features that need to be seen together, such as an open frame and its suspended figure. Save the smallest useful view before testing the opposite yaw. Inspect the full form whenever the accent stays visible. A bright dot can remain after the object's identity has disappeared. A loose tassel may look long in one view and merge into its support in another.

## First call

Set `probe_tracking` to true on `find_held_references` to exercise both fits of the selected stance in the configured native renderer. A renderer that produces an image can still omit posed geometry. If tracking.status is unverified, keep the viewer and add a trusted tracking executable to OSRS_W1B_TRACK_LABS using an absolute path. Restart Forge and repeat in a fresh directory. Inspect tracking.attempts for failed samples. Both fits must match the original viewer before a switch. The executable hash identifies the tested build. A sampled frame does not establish motion quality.

Attach actual same-function renders to the original concept request. Keep the prompt, attachments and returned image. During construction use extra angles freely. Leave the final test view to an independent observer after the drawing and export are frozen.

When you have exact items for the job, pass up to seven IDs as `reference_ids` to `find_held_references`. The first card supplies pose and fit. Your chosen items follow in order, even when two looks share a ground mesh. Automatic suggestions use name matching. Confirm that a comparison serves the same job before using it. Do not count variants as independent families.

Try find_held_references with {"brief":"A flower festival charm","out_dir":"peers","stance":"shadow"}. Use a fresh local folder. The first icon supplies the requested fit. The remaining suggestions use name matches and deliberately different reference types. Select by sight and confirm scale in the actor renderer. Icons are shown at 1x and nearest 4x. Supply a separate original concept for reference_png. Fit bytes are placement evidence only. Keep the entire folder private. Supported poses are shadow, sangstaff and nmstaff on rev239. If interrupted, preserve partial output and use a fresh directory.

## Isolated MCP route for a rev239 held study

Keep the order, source image, requests and native captures in a fresh private directory. Owner feedback is optional. A successful tool response only describes its own check.

1. Configure the trusted local paths `OSRS_W1B_LAB_EXE`, `OSRS_CACHE_239`, `OSRS_RESEARCH_ITEMS_EXE` and `OSRS_FXPACK_PY` with `OSRS_FORGE_STRICT_ISOLATION=1`. Use `render_w1b_studio` with `held_study=true`, `detail=true`, a matching `stance` and `peer_item_id`, `model_bin=""` and a new `out_dir` for the relevant peer. Match the job, pose and both fits. Confirm silhouettes at actual size before committing to the concept.
2. For a new drawing, use `build_cad_asset` with `domain_id=weapon_hd`, `held_spec` pointing to the author's JSON and a fresh `out_bin` ending in `-master.bin`. The JSON takes a local `reference_png`, `male_fit` and `female_fit` paths relative to the JSON, a named HSL `palette`, and `parts` in artist coordinates. The grip is at zero, Z up. Use the surface grammar in the static boss guide. A sweep can paint an interval with one role or a list of roles matching its sides. Use this to turn a motif around a connected surface. Record the tier, creativity, `roll_deg` and `ground_scale`. The optional `ground_palette` changes only existing roles on the dropped and inventory model. `debug_sides` is diagnostic.
3. Inspect the report for lost triangles, open edges and nonmanifold edges **in each form**. Recheck smaller integer geometry after any change. Repeat the detailed study with `model_bin` and `female_bin` from that build and no peer ID. Compare both profiles and both cast views. Test one change at a time. An opening that disappears edge-on needs an alternate readable feature in that view. Use native frame tracking separately to locate hand and body contacts throughout motion.
4. Call `render_native_item_icon` with the ground file, `exact_model=true`, the intended angles and lighting. Use `auto_fit=false` to replay a fixed definition. Save the returned object as JSON. Verify the actual slot and the dropped item together. Raising item ambient can bleach the ground model. Test a local paint change on a new revision and confirm unchanged worn hashes.
5. For `package_for_tsps`, specify the three `model_bins` in male, female, ground order, a free `base_model_id` plus two consecutive free IDs, an unused `held_item_id`, the detailed `study.json` as `held_study`, the saved icon receipt as `held_icon`, and its `icon_png`. Use a fresh output directory. The fragment inherits the reviewed stance's base item. Check inherited gameplay properties separately. The manifest binds local media and model hashes. Its general mesh audits exclude the separate light, silhouette and motion diagnostics.
6. In an isolated test checkout, merge the single fragment row into a temporary copy of the custom item list and stage only its referenced model folder. Confirm the observed inventory and equipment counts after equip, drop and pickup. Save both the clearest and weakest camera, with revision and placement. Restore the registry and verify the original byte digest and checkout status.

The isolated actor study retains the 250-pixel width and native subject scale but extends the canvas to 264 pixels tall for raised poses. Keep the same framing for all controls. Report any clipping. Treat numerical checks as diagnostics. Preserve and disclose a conflict with the concept for review.

## Isolate a focal accent at game size

Use this on an authored fantasy ornament before delivery. Choose a named part in the original drawing. If the accent shares a surface with a larger shape, the measurement covers that whole named surface, including its mirror. Keep a clean build and try a different arrangement before refining paint. The check is optional and uses the local native tools listed above. No new server registration is needed.

For a staff peer, call render_w1b_studio with this request in a fresh private working directory. Use absolute local paths when the server starts elsewhere.

```json
{"held_study":true,"detail":true,"stance":"shadow","peer_item_id":27275,"model_bin":"","out_dir":"peer01"}
```

In a copy of a valid held_spec add the following field. Replace lantern with a part present at the requested tier. Keep debug_sides off. Omit camera entirely for a worn-only study. For inventory evidence replace the example camera with the complete camera object returned by render_native_item_icon on the exact ground file.

```json
{"focus_study":{"part":"lantern","stance":"shadow","camera":{"zoom2d":2200,"xan2d":512,"yan2d":0,"zan2d":0,"offsetX2d":0,"offsetY2d":0,"ambient":40,"contrast":20}}}
```

Call build_cad_asset with a fresh output name.

```json
{"domain_id":"weapon_hd","held_spec":"study.json","out_bin":"trial02-master.bin","polygon_tier":"balanced","creativity":8}
```

Open trial02-focus.png and read focus_study.inspect in trial02-report.json. At each yaw the renderer draws the original and two temporary versions with only the selected part repainted. Their differing pixels locate that part, even beside another part of the same colour. The sheet shows untouched actor frames and the original slot beside its black and white mask. The optional study costs 48 native actor draws and three fixed-camera icon calls. Markers are discarded. Models and standard packaging requirements stay unchanged.

* Inspect the fewest visible pixels and the opposite yaw for each fit and pose. A fall below one quarter of the fullest view suggests a placement experiment. This is an uncalibrated prompt for inspection. A narrow sliver can remain unrecognizable. Zero can mean occlusion, quantization or identical shaded marker colours. Check lost triangles and clipping first.
* background_contact_px counts accent pixels with a four-neighbour touching the studio background. It includes internal openings. It cannot distinguish the outer contour from a hole. box_xyxy includes both end pixels. An edge warning applies to the whole actor.
* Compare median_rgb on the original with the slot. palette_comparison shows changed HSL roles and slot minus worn median channels for the most exposed unclipped standing view per fit. Different visible facets and light affect these values. An empty sample list means the comparison was unavailable. Inspect the ground in the client before changing its paint.
* Try a single offset at fixed roll, then a roll-only trial against the same baseline. Preserve the opening, gesture and face clearance. If both lose the motif, redraw the surrounding outline. Hold back another yaw for client review. The sampled action frame cannot establish motion safety. Use a separate exact icon receipt and detailed actor study for packaging.


## Draw a folded or twisted ornament

Start with a local concept grounded in genuine same-purpose examples. Choose a dominant mass and reserve a negative space or contrasting tip that must remain visible at player scale. Sketch at least three gestures before refining a rare piece. Test a solid, restrained solution too. Keep a profile and a motion extreme out of the first comparison.

In the source JSON replace an ordinary sweep part with a rail. Each station contains x, depth, height, two positive radii in native units and absolute twist in degrees. The first axis is projected across the first segment. Supply an alternate axis if parallel. Each section travels with the bend. Width and twist can vary without changing the centerline. Use an integer profile for a regular section or draw an ordered perimeter with triples giving normalized width, normalized depth and axial displacement in units. Two optional xyz tips close the ends. Use simple, noncrossing loops. Extremely tight bends can self-intersect.

~~~json
{"name":"fold","rail":[[0,0,40,5,4,0],[9,2,53,11,4,25],[16,3,67,4,3,55]],"profile":5,"paint":["cloth","rim"]}
~~~

Call sculpt_held_art with source and a fresh destination in the same folder, both JSON paths. Existing sweep, rim and loft parts can stay beside rails. Use the same tier and creativity for both tools. The destination is a normal held_spec with editable rings and a source digest. Preserve the source. To move a motif as a group add this optional argument to sculpt_held_art.

~~~json
{"edit":{"names":["fold"],"axis":[0,0,1],"pivot":[0,0,40],"degrees":25}}
~~~

The pivot affects rails, simple lofts and folded rims. Mirroring happens after that operation. For preserve=true supply real fit paths. Forge checks triangle area after the ground and both fit transforms. It tries small increases in section depth then changes of twist on affected rails. Only a strict subset of the previous lost faces can survive an edit. Inspect preservation.initial, changes and remaining. Column 4 is depth radius and 5 is twist, zero based. A bend can crowd a neighbour. Verify the opening in back view and the icon. Restore the input and redraw if contact, seams or the silhouette suffer. This operation cannot judge resemblance or motion. After two unsuccessful local attempts, reopen the shape.

For new designs, compare an offset, a turned opening and a solid focal volume with the same player and exposure. A glowing dot alone can read as loose debris. Check the line connecting it, especially when the actor turns. Unavailable native tools leave those checks unknown.

For matched before and after native reports, call compare_held_focus with {"before":"first-report.json","after":"revision-report.json"}. Use the same focal part, concept, fit references, stance and cameras. Look for an exposed accent on one yaw and a loss on another. Check the listed pixel boxes against the original frame. Clipped comparisons must be repeated. An unmatched slot cannot verify a repair. This reads reports and does not authenticate the underlying render.

Use trace_held_motion with {"held_spec":"lofts.json","report":"trial-report.json","stance":"shadow","contact_parts":["stem"]} and a lab with ECLIPSE_TRACK. Name only parts intended to contact the actor. The scan independently rebuilds both files, maps triangles at rest and tests surface crossings at every native keyframe. It reports contacts even for exempt parts. Inspect the peak, lowest and surrounding frames. A high count can come from intended hand placement. A low count can miss containment, tangency or clipping between keyframes. Relocate offending details outside the reach of the hands and repeat with the same pose and camera.

In sculpt_held_art check isolated_boxes for an unintended floating part. A positive distance is a lower bound between master-space boxes. Verify xyz order and redraw the contact. Intentional levitation is allowed. Empty results cannot establish attachment. A mirror shares a box and two detached parts can hide one another. Inspect the reverse profile and smaller ground form too.

Call inspect_held_slot with model_bin pointing at the exact ground file and cameras containing the full camera object from an icon receipt followed by proposed revisions. The tool compares an unoutlined 36 by 32 native render with a larger viewport at identical projection. A mismatched crop or empty view is unknown. Compare the listed missing edges, change one offset, then verify the final outlined icon separately. In this renderer increasing offsetY2d can move a subject up. Do not infer a lost pixel from an edge touch alone.

## Make an actual opening

For a through hole, use a named window part. Draw successive closed contours with the same vertex count and consistent order. The final band joins the last contour to the first. A simple frame runs from the outer front through the inner front and inner back to the outer back. Add an intermediate band for a recessed trim. For a flared opening, vary the spacing of the inner and outer contours along the axis. Omit the repeated endpoint. Use three to sixteen contours of three to sixty-four points. Inspect for self-intersection, winding through bends and lost faces. Offsetting a single side too far can invert the opening.

~~~json
{"name":"frame","window":[[[-9,-3,-9],[9,-3,-9],[9,-3,9],[-9,-3,9]],[[-4,-3,-4],[4,-3,-4],[4,-3,4],[-4,-3,4]],[[-4,3,-4],[4,3,-4],[4,3,4],[-4,3,4]],[[-9,3,-9],[9,3,-9],[9,3,9],[-9,3,9]]],"paint":["cloth","rim","cloth","rim"]}
~~~

A window supports the grouped pivot edit. Automatic preservation can diagnose its lost triangles but only rails receive automatic changes. Widen or reshape the affected contour manually in the source.

A trial_camera in a view is an untested estimate. Different projections can move vertically in opposite directions. With a single camera and repair true, inspect_held_slot compares native offset alternatives including zero when there is actual clipping. The returned repair candidate prioritizes edge clearance then visible area. No change is applied to the input. An empty or mismatched view remains unknown. Check the proposed result with the outline and original concept. Redraw framing if the closeup loses its intent.

A four-angle focus study can miss a narrow occlusion. In the source focus_study set pitch to the client pitch and start_yaw to the first camera angle. Defaults are 105 and 300. Try a second pass halfway between the previous angles by adding 256 to start_yaw modulo 2048. The other three views are quarter turns. Keep both settings matched between revisions. Player facing, pose timing and environment in a live session can differ, so verify in the client too.

## Compatibility notes for earlier projects

The original placement library uses `CANONICAL_WEAPON_STANCE_DONORS` for stance selection. Check which side faces the camera with diagnostic `debug_sides` or the legacy `render_debug_sides_check` helper. Restore the intended colours before building production forms. For burnished gold on a dark design, test the historical palette `H=7..9, S=5..6, L=38..58` beside a real reference under both lighting conditions. Preserve the actual material intent. Never add gold to meet a metric.

If an earlier project includes a local volume study in `raw-master.npz`, use `render_six_view_overlay(raw_npz, ours_npz, out_png)` to compare the traced surfaces with that study. Inspect the narrowest silhouette first. Check the original drawing beside the fitted native view too. A volume guess can already have lost the defining opening.

**Pitfall P14.** Bright paint and height can hide a weak silhouette. Compare at play scale with the same pose, lens and lighting. If a layered ornament reads as a plain smooth hook from the side, move one contour into depth and check the opposite view for a closed gap. Keep simple forms when the brief calls for them.

## Reshape a relationship

Name what must stay separate, what must touch and what should stay quiet. Start from a fresh original source with named rails, sweeps or folded rims. First render it unchanged. Try one competing roll. Check whether the empty space between regions survives the opposite profile. If several parts vanish together, bend their parent in depth before adding thickness. Keep a solid motif unchanged as a control.

For sculpt_held_art supply source, a new sibling destination and an edit object like this. Replace the names and coordinates with your own. Use preserve true and inspect the remaining losses.

~~~json
{"shape":[
  {"names":["arch"],"axis":[1,0,0],"knots":[[-20,0,0,0],[0,0,12,0],[24,0,0,0]]},
  {"name":"thread","links":[["arch",0.5],null,["arch",3]]}
]}
~~~

Each knot gives distance along the normalized axis from the origin followed by xyz displacement. Offsets interpolate linearly and stay constant beyond the last knot. Include zero anchors to protect the base. Each link sets one path centre to a fractional zero-based station on an earlier shaped path. Null leaves it alone. Link last, rerun the whole recipe after changing a parent. A link is sampled once. Widths and twists are retained. Check tips, folded peaks, inferred seams and actual attachment by eye after snapping. To undo, replay the untouched input without the edit.

For aligned front and side drawings use an operation such as {"names":["arch"],"guides":[[40,0,0,0,0],[60,4,1,7,9]]}. Rows are height, current x and y, then desired x and y in author units. Mark corresponding centres manually. Never infer model units from perspective screenshots. This corrects a displaced path. A flattened section with unchanged centre needs new widths or a redrawn rim. A folded panel that turns inside out needs a new drawing. Save the original alongside failures. Compare the same native cameras, alternate backgrounds, motion, contacts and true icon. A visible accent alone cannot establish identity.

For separate regions that should leave air between them, add inspect_pairs to trace_held_motion, for example [["left","right"]]. Inspect the tightest reported frame in the native client. An overlapping projected extent may still have a clear opening. Touching parts are poor candidates. The eight bearings are relative to the pose coordinate system. They do not map directly to the live camera. Compare only matched jobs. If separation improves at the expense of the front contour, undo and rework the joint.

### Check a turn before keeping a repair

Inside `focus_study`, add `"motion_checks":[{"pose":"run","frame":3,"yaw":1679}]` to both studies. Choose the weakest frame from the trace first. Each entry adds the opposite yaw and both fits. Use one to eight distinct stand, walk, run or cast samples with zero-based native frame indices. Compare the old and new reports with `compare_held_focus`.

Read each motion sheet from left to right. Inspect the native image, the detail pixels isolated by repainting only the named faces, then the solo wearer in grey with visible item coverage in orange. Orange includes the hand. Check the face separately by eye. Neither a larger mask nor a wider gap between projected parts proves recognition. If a defining cue vanishes, keep the original and move one support or facet at a time. Check a second pose, inventory, unseen angles and actual play before adopting the change. A clipped frame needs another capture.

### Redraw the surround

If a frame hides its subject, keep the subject fixed. Try an interrupted arc, a lower return or one deeper fold. Preserve the contact at the base. Open a window on the reverse too. A simple unframed motif may need no change.

In sculpt_held_art, send edit.shape with an operation like this for a rail.

```json
{"name":"border","span":[1,2],"replace":[[8,0,30,4,4,0],[14,9,38,5,3,15],[12,6,45,4,3,25]],"bands":["cloth","trim"],"carry":[["bead",1.5,2]]}
```

Replace the inclusive run of stations. Use complete rail rows or five numbers per sweep row. Index the whole path from zero. Each band paints one new interval. Omit bands for solid paint or unchanged interval count. Optional carry translates a named attachment by the displacement from an old station to a new one. Fractions interpolate centres. Use links afterwards for flexible ends. Later indices refer to the revised path. Redraw custom tips by hand.

The source is your undo. Preserve cannot thicken a station overridden by replace. Check face loss and joints after export. Compare unchanged, turned and revised forms against the concept with the same camera and fits. Inspect the head, opening, wearer, reverse and icon before revealing the reserved motion view.

Set `"inspect_folds":true` on the source before sculpting to check each exported form. Open `folds.forms` in the build report. A region entry gives a pair of offending triangle indices, including indices local to the part. Widen a tight bend or remove a station, then rebuild. Lost faces invalidate location. This does not test joins between parts.
For a plain loft, stations lists the zero-based endpoints of each affected interval after the edit. A single index denotes a cap. Check those stations in the original edit recipe.

To see whether one detail hides another, add `"companions":["near","far"]` alongside motion_checks and a different primary part. Use one or two names present at this tier. The middle motion panel shows the primary in cyan, then pink and yellow in list order. Compare identical names and order. Read the real scene first. This view measures visible paint only, ignores the icon and cannot tell whether two touching features look separate.

Use inspect_held_slot with an optional sheet_png path to compare up to twelve input cameras on the same ground model. Begin with the exact camera receipt. Try changing one angle at a time before altering the geometry. Preserve a comparison where a clear focal contour costs a gap. The sheet pairs bare and finished pixels at 1x and 4x in camera order. A bare model can fit while its outline or shadow touches an edge. Inspect sheet.outlined for zero margins and islands. If bare_4 splits but bare_8 stays connected, check the diagonal join before thickening it. A deliberate gap can be part of the design. Check the chosen camera with render_native_item_icon on the exact ground file before packaging.
