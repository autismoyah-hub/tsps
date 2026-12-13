# Creature performance

> Repeated performances on one body provide limited evidence of transfer. Count body plans, independent briefs and complete sets separately. Only the owner's saved judgment of moving native renders establishes acceptance.

Start with the action, size in tiles and the feature a player should see. With a read-only 239 cache and the local reference reader configured, try

```json
{"name":"find_motion_references","arguments":{"brief":"A wary long-legged wader looks both ways before it scoops.","size_tiles":3,"out_dir":"wader-peers"}}
```

Follow the returned render call with the revision 239 arena executable. Pass the study directory and a fresh output directory to `review_motion_playback`. Watch a full movement cycle. Pick a same-job peer, a high bar, an exception and a caution. Verify action IDs separately. Reserve a view and a transition. Mark a defining pose, its moment and what must stay still. Obtain an original concept from your permitted source with same-function references.

Build named surfaces with `build_cad_asset`. Assign surfaces to a parent-first joint plan. Use `fit_native_rig` and inspect its pivots. Author a sparse score, then call

```json
{"name":"score_native_motion","arguments":{"rig_file":"rig.json","score_file":"score.json","out_dir":"take1"}}
```

Send the returned poses and rig to `compile_native_motion`. Use `audit_native_motion` with the motion manifest, rig file and a new output file. Look for zero mismatched coordinates, the highest strain, the weakest floor interval and the largest jump between clips. A reach failure identifies the cycle. Shorten that step or give the knee more bend. Save the first take. If a gesture disappears, try a driven accent on a visible joint. Compare both views at real speed through the final pose. Use `package_for_tsps` and prove the sampled result in your disposable host.

Use `stage_native_motion` for a new private cache copy. Python, NumPy and Pillow support the offline authoring replay. Reference search and staging need the local cache. Arena rendering, concept generation and game hosting each need their own local or explicitly permitted facilities.

## Fit hinges and weights

Start from radii and centre lines measured on your own concept. For `build_cad_asset` give domain_id boss_hd_static, a square scale_tiles such as 3x3, a new out_bin ending in .bin and a path to the JSON boss_spec. The minimal section example below describes two connected lengths, solely to show the data format.

```json
{"reference_png":"concept.png","palette":{"ochre":[6,4,62],"rim":[5,3,29]},"parts":[{"name":"shell","axis":[1,0,0],"sides":8,"sweep":[[0,0,60,28,20],[0,0,100,30,26],[0,0,120,20,18]],"paint":["ochre","rim"]},{"name":"flap","axis":[1,0,0],"sides":6,"sweep":[[0,-18,110,16,6],[0,-44,100,20,5],[0,-71,88,0,0]],"paint":"ochre"}]}
```

Palette entries are packed-game hue, saturation and lightness components (0–63, 0–7 and 0–127). Each ring gives XYZ centre and two radii. Its first radius follows the axis projected perpendicular to the path. A sharp bend can tilt a section through its neighbour. Put the last two foot section centres directly above one another and test their lowest vertex before posing. A tip with zero radii must be an endpoint. Paint can be one palette name or a list per interval. View the clay binary before adding detail. The reference path is relative to the spec.

Example plan for a hub and one flap

```json
{"joints":{"body":{"parent":null,"parts":["shell"]},"flap":{"parent":"body","parts":["flap"],"seat":["flap"],"socket":["shell"]}}}
```

Give `fit_native_rig` the model_bin, plan_file and a new out_dir. The root uses the bounding box centre. The other joints use mutually nearest vertices across a join, optionally restricted to seat and socket lists. A plausible nearest surface can miss the intended axis of a long lever. Inspect even unflagged joints. For a precise hinge replace seat and socket with an explicit origin or a ring such as ["flap",0]. A ring needs the matching spec_file. It follows the centre of the indexed plain, unmirrored sweep section on rebuild. Pin any virtual joint. The optional plan flex field follows the rig format below. Use rig.json to score. Keep rest.bin as a preview and always compile the original unweighted model.

## Sparse score

A score has exactly idle, walk, attack and death. Each supplies cycles and optional turn, move and feet. The first two map joint names to ordered [cycle,x,y,z] keys. Turns use degrees, local Z Y X composition. Moves add parent-local offsets in model units. The root is in builder space. Omitted channels stay at rest. Start at zero, end on cycles-1 for actions or cycles with the opening value repeated for loops. Between marks a monotone cubic pauses at reversals. Author a passing pose to carry velocity through a beat.

Example walk fragment with diagonally opposed feet and straight travel:

```json
{"cycles":32,"speed":4,"scale":1,"move":{"body":[[0,0,0,0],[8,0,0,-4],[16,0,0,0],[24,0,0,-4],[32,0,0,0]]},"feet":{"left":{"start":0,"stance":17,"lift":23,"splay":-5},"right":{"start":16,"stance":17,"lift":23,"splay":5}}}
```

A level foot under an unbranched two-link chain can also use "lock" for zero travel or a list of world offsets from rest for nonperiodic steps. Its rest sole must already be level and on the floor. Position the bent knee on the intended side. Preserve shoulder clearance through turns. Speed is game units per cycle and scale is definition scale divided by 128. Match those to the client. These controls predict straight steady travel only.

For an existing walk with automatic feet, supply `travel_speed` to `score_native_motion`. The new take retains the original score and reports distance lost to integer cycle rounding. A speed change rounds foot phases and passing keys. Inspect shortened swings before trying to smooth them. Separate walk edits, offsets and delayed waves need their own retiming.

### Delayed motion

Add an optional `waves` array to a clip. Example for a 36-cycle loop

```json
[{"chain":["base","middle","end"],"delay":3,"gain":0.9,"keys":[[0,0,0,0],[9,0,0,12],[27,0,0,-12],[36,0,0,0]],"join":6}]
```

Each child receives the same local angular curve a few cycles later, multiplied by gain at each link. Use a parent-first continuous chain. Loops wrap the delay. A nonzero join fades the wave to the separately keyed posture around the seam. Check for an unwanted pause. For finite actions omit join and leave the motif at its final angle long enough for the last child to settle. Inspect the inside turn for self-contact and the tip for excessive speed.

### Secondary movement from another joint

If the leading action disappears behind the body, try letting a visible attached part respond. Add this field to a clip with a keyed `turn` on `shoulder` and a free `fringe` joint.

```json
{"follow":[{"joint":"fringe","driver":"shoulder","axis":"x","gain":[-0.3,0,0.1],"period":18,"damping":0.55}]}
```

The change in shoulder X from the first key drives a damped spring. Each gain adds local XYZ degrees per driving degree. It reads the original authored turn only. Period is in 20 ms cycles, from 4 to 200. Higher damping reduces rebound, from 0.15 to 0.99. Loops use the periodic response and may open away from rest. Actions ease the residual away toward the final driven angle. Return the driver to its opening value to preserve the receiver's authored ending. The period stays fixed during stride retiming. Avoid applying this to a constrained limb. A receiving foot under lock is rejected.

Compare both takes from behind and across the attachment, including the last key. Reduce gain or move the hinge if parts separate or overlap. Clear the field to recover the original. A stronger secondary movement can distract from a small leading movement.

On a rigid clip, try a short ordered list of approved variations with this optional `score_native_motion` argument.

```json
{"clearance":{"role":"attack","model_bin":"source.bin","joint":"fringe","pairs":[["fringe_tip","eye"]],"alternatives":[[-0.2,0,0.12],[-0.1,0,0.08]]}}
```

The tool tests the authored response first. If an edge crosses a protected triangle interior it tries the alternatives in order. The first clear gain goes into a new take with the original score and a record of rejected gains. Only use pairs that should always be clear. If none work, change the geometry or hinge. Recheck the encoded motion because this step only examines whole source keys and cannot detect containment. Use the audit directly for flexible joints or a clip with later edits, touch, roll or landing.

## Optional rig controls

* flex maps a surface to {"child":"tip","axis":[1,0,0],"radius":20}. Bind the surface to the parent. A smooth band through the child origin paints from parent to child along the specified direction. Keep a ring in the band. Inspect integer strain, shoulder attachment and far-tip overshoot. Keep feet and contact surfaces rigid.
* touch uses {"surface":"beak","hinge":"neck","window":[12,20,22,32],"degrees":35}. During attack pitch a forward branch around world X to contact the floor on cycles 20 through 22. Inspect the approach and release. Requires a reachable crossing within that bound. Re-enter the window on the revised output clock after retiming.
* landing uses {"begin":40,"contact":65,"support":["belly"]}. Ease airborne death onto the floor then follow the lowest point. A dangling part taking the load raises an error. Keep planted death poses separate.
* roll uses {"keys":[[22,0],[65,85],[79,80]],"support":["flank"]}. Tip a grounded death sideways in signed degrees about the forward axis. The solver transfers weight along the lowest surface. It releases the planted feet at the first mark, so end your stance checks there. Use a long enough interval to avoid floor dips. Check lateral travel, the final bearing, penetrations and the declared footprint. A roll cannot be combined with landing or an edited death plant.
* guard_floor set to true probes seven subdivisions between each adjacent pair of dense Archive 22 keys. A small root tangent correction raises all parts between keys. It can float another support. Inspect drift and rework large errors. Sampled XYZ is unchanged. No continuous guarantee.

* seat_feet lists one to twelve rigid terminal joint names and requires guard_floor. During walk, adjacent level grounded keys specify a straight path. The compiler fits their translation tangents at seven substeps. It refuses a large correction. Inspect the ankles, measure remaining slide and compare takeoff and landing. Omit it for a rolling toe or curved travel.

## Test a promise

Give `audit_native_motion` a probes object such as {"toe":42}, mapping landmarks to vertex indices in the weighted model. Give `check_motion_promises` the audit as track_file, a new out_file, role, stream (native or sampled) and a promise_file containing an array like this

```json
[{"kind":"plant","probe":"toe","window":[0,22],"velocity":[0,2,0],"tolerance":0.35}]
```

Audit coordinates are builder XYZ every 10 ms. Split a wrap at the closing key. This example predicts a level stance at four units per client cycle and scale one. Measure actual speed and choose the allowed error before comparing. Windows include both endpoints. A hold compares to the first sample, seam compares endpoints and step limits adjacent motion. Pose compares to a target XYZ and seat to an offset from a named parent probe. Cue needs an axis index, signed direction (1 or -1), target sample and tolerance in samples. Inspect ties and uncertain reads. A clean result only covers the supplied promises.

### Time a sustained entrance

Use a peak cue for the instant of greatest reach. When the player needs time to see a change, add a separate entrance promise. For example, a panel must rise past a marked height around sample 30 and remain there for at least six samples.

```json
[{"kind":"entrance","probe":"panel","window":[0,80],"axis":2,"direction":1,"level":40,"target":30,"tolerance":2,"dwell":6}]
```

Choose the level in the probe's own coordinates before the edit. Positive direction includes coordinates at or above it. Negative direction includes coordinates at or below it. The clock counts samples, including the first qualifying one. Keep the threshold away from quantisation noise and verify both decoded streams. Include a sample before the expected crossing and enough room afterwards for the full hold.

Each entry in `entrances` gives the absolute start sample and consecutive length. A sustained hit reports its distance to target. When the nearest crossing falls short, inspect `short_excursion`. For a missing entrance, `sample` refers to the promised instant, `value` is null and the priority ratio of one places the finding after measured breaches. A truncated window can produce uncertainty. Choose `"loop":true` only on one complete period with no repeated endpoint. It joins the last and first runs and measures the shorter circular distance. A continuously high signal has no entrance. Two beats in a window can hide each other. Isolate one event and inspect the intended landmark in the rendered view.

## Check the clearance between two parts

In `audit_native_motion`, optionally add the following argument to inspect a particular action.

```json
{"crossings":{"model_bin":"source.bin","role":"attack","pairs":[["cover","eye"],["cover","body"]]}}
```

Use the original unweighted model beside its surface manifest. Inspect the returned file for the number of triangle pairs with an edge passing through a triangle interior at each half cycle, both native and interpolated. Check the example face indices at peak against the rest count. A cover may normally intersect the body. If it starts cutting into the eye only while opening, move the hinge, reduce the rotation or change the clearance. Repeat on a different action and inspect the actual render. Counts depend on triangulation. Zero can mean full containment, edge contact, coplanarity or a missed instant. The check is advisory and does not change the audit decision.

If two parts seem to separate, add `"inside":true` within `crossings`. Put the pin first and the closed socket second. At zero crossings the tool looks for a pin vertex enclosed by the socket and records its index. A null result is inconclusive. An open shell, a point on a facet plane or a degenerate triangle may prevent a reading. Inspect the actual joint. The gain search uses only transverse crossings.

## Check whether the action was captured

Name the landmark that tells the story. An evenly spaced strip can skip its entire contact. For a dense native audit, read the measured cue or sustained entrance in the promise report. Sample 82 is 820 ms into the motion, key 41. The arena advances before drawing, so request draw 40. A half-cycle falls between two draws. Inspect both. An unavailable moment has no complete coverage. A missing or ambiguous event supplies no automatic recommendation.

Use matching studies at yaws 1024 apart. Keep the same cache, actor, clip order, lighting and companion. Start with nine samples. Add the returned `beats` to `render_native_motion` on both sides. For `check_motion_visibility` include only the selected role.

```json
{"name":"review_motion_beats","arguments":{"study":"left","opposite":"right","role":"attack","keep":[40],"out_dir":"contact"}}
```

A lowest point can hide the forward reach. To retain both, put both draw offsets in `keep`, including the original pose if needed. Record what the new selection leaves out.

For a nine-panel view of one action, add `plan_beats` true to `check_motion_promises`. Include distinct probes for the moving tip, support and a second landmark. Forge compares even sampling, minimal substitution and a fitted selection that retains the measured moments while minimizing linear path error across the probes. Render nine regular samples plus the returned `beats` on each side. Pass `plan.keep` to `review_motion_beats`. Check the longest gap and the omitted action yourself. Set `max_gap_ms` to a multiple of 20 to limit the time between fitted draws. If nine panels cannot cover the request, use full playback. An untracked part can still disappear. Keep the minimal substitution for a one-panel experiment.

If a draw is missing, render fresh studies with the returned beats and retry. The default nine panels span the action. To repeat an existing strip, supply nine `panels` pairs such as `["idle",2]` or `["attack",43]` in display order. Keep at least three adjacent action panels. The first and last action panels stay fixed. The review changes the fewest panels, then minimizes their total shift. It checks decoded pixels against their sources. Check both sheets at 1×. If the moment is present yet the action still reads poorly, inspect overlap, weight transfer and timing in the moving clip before reshaping the model.

## Compare performances at real speed

Render the same action and yaw on both actors. Set `include_last` true and use stride 1 or 2. Keep the standing player for scale. Inspect play distance first. A second capture with `companion` false removes the moving bystander from both views.

```json
{"name":"review_motion_playback","arguments":{"study":"first-view","compare_to":"second-view","out_dir":"pair-1","roles":["walk"]}}
```

Omit `compare_to` for a solo take. Omit `roles` for all shared clips. Repeat in a fresh folder with `reverse` true to exchange sides. Look for `play.webp` and a private `review.json` with source digests and frame offsets. The tool verifies full RGB frames and timing after decoding. Shorter loops repeat. A shorter action holds its final image. Each capture represents the interval up to its next sample. This cannot show motion between captures. Request closer spacing if the event might fall between frames.

The receipt flags differences in camera, sampling or companion clock. Verify identity, size in tiles, lighting, crop, exposure and role yourself. For an independent read supply only the unlabelled movie in an isolated context and ask what the creature did first. Keep receipts and ordering keys private. A reversed pair from the same observer is a consistency check. A movie cannot replace input, interruption or release testing on the actual host.

## Measure a moving detail

Compare the area in `pixels` with `square_width`, the side of the largest filled axis-aligned square in the same mask. The short result gives both as pairs of capture cycle and measurement. A slit and a solid patch can cover the same number of pixels. A thin outline can be legible at width one, so inspect the unmodified colours. For an opening, compare the first sustained patch with the mechanical entrance. The arena advances once before capture, so capture cycle zero draws after the first 20 ms advance. State the previous and current sample when estimating onset.

For timing near a rounding boundary, repeat the same entrance promise at levels half a model unit above and below the declared level. If the result changes, inspect both streams and the actual rendered sequence before retiming. Quiet motion can disagree across streams even when integer keys match. Agreement at these levels cannot guarantee agreement between them.

Use `check_motion_visibility` with the motion manifest, original unweighted model_bin, a list of named surfaces, role, yaw, ambient and contrast. Supply the same staging arguments as below with three consecutive free NPC and model IDs. A private temporary copy holds the original and two diagnostic versions. Only selected face colours change. Count the pixels where the two diagnostic renders differ at each offset. Shadows, the player's idle motion and other unchanged pixels cancel. Inspect the original frames alongside their masks.

To isolate a colour within a surface, provide the original spec_file and a paint array of palette names. Equal packed colours match together. An opening can be measurable yet too brief to notice. A hidden detail can be intentional. Compare the lead and release, check the opposite angle and watch for a second cue obscured by your edit. Set samples from 2 through 64. The sequence clock advances once before drawing.

## Inspect a lost motion marker

For your own captured motion, `recover_motion_marker` takes an input_file with track, marker and window. Track contains 7 to 400 frames of the same 4 to 128 XYZ points. A window [5,9] means frames 5 through 8 have null instead of the selected point. Supply at least three good frames before and after. The new out_file compares a rigid neighbourhood fit to linear interpolation using nearby intact intervals. Choice zero keeps the straight line. A nearby joint can move independently even after an excellent fit elsewhere. Compare the alternative and inspect both neighbours before keying. Keep every inferred value separate from measured evidence.

## Compilation and host proof

1. Build named surfaces with `build_cad_asset` for `boss_hd_static`. Keep the resulting binary beside its surface manifest. Look for cracks at overlapping joints and torso penetration when hinged panels open. Verify both before polishing.
2. In `rig_file` give a JSON object with `joints` keyed by unique name in parent-first order. Each has `parent` (null for the single root) and `origin` (three rest coordinates). In the same file map every surface name in `assignments` to one joint. A welded vertex cannot follow two rigid bones. Keep the graph within 48 joints.
3. In `poses_file` supply JSON arrays for `idle`, `walk`, `attack` and `death`. Each is indexed by whole 20 ms cycle, then joint in declaration order. Each entry has three rows containing the world rotation followed by that joint's absolute world position in the last column. Use builder axes with Z up and negative Y forward. Author 2 to 400 frames per clip. Omit a duplicated terminal key for idle and walk. Measure the approach rate in the destination client before setting the planted contact velocity. Allow for model scale. Check for resets when the client switches movement sequences.
4. Call `compile_native_motion` with those two paths, `model_bin`, a fresh `out_dir`, free `base_id`, four groups from `first_group`, custom `model_id` and four custom sequences from `first_sequence`. Keep the exact model vertex order. Check the sampled key list, maximum hold error and floor gap. Adaptive sampling may hold poses. Test all four encoded files with an independent reader. A flipped or collapsed integer triangle identifies a face and cycle for rework.
5. For `stage_native_motion` supply motion, out_dir, revision 239 and free cache IDs npc_id, model_id and first_sequence. Use the intended ambient and stored contrast. Point OSRS_CACHE_239 at a verified cache. Set OSRS_CACHE_239_INDEX_SHA256 to its trusted raw archive 255 group 2 digest for a pinned check. Without it, cache identity relies on your configuration. Reserve room for a full private copy. Base and animation groups must also be unused. The bundled writer reads back the added bytes. Follow the returned `render_native_motion` call. Use samples for quick checks, stride 2 for 25 fps and include_last true for the final drawable offset. The renderer advances before drawing. Check the last pose in the actual client too.
6. For `package_for_tsps` use `boss_animation_a22`, one `weighted.bin`, its custom `base_model_id`, the original size, creativity and palette, with `motion_kit` containing the path to `motion.json` as `motion` and a free `npc_id`. Install only the generated plugin in a disposable compatible host. It embeds the model and sampled clips. The Archive 22 files serve the native cache route. The editor may reject references to sequences that register later.
7. To let the plugin remove an actor, use `api.emitCustomEvent(eventName, {npc})` with the exact `motion.collapse_event` in the manifest. Use only for a registered actor that should disappear. The host must leave its action uninterrupted until removal. Calling the sequence alone eventually returns the actor to idle. The plugin holds the last sample in `anims/host-sampled.json` for up to 60 extra cycles. It schedules removal at a 600 ms tick boundary after the authored motion and before the hold expires. Budget space for the hold within 400 cycles. Verify startup, login, recovery, last frame and disappearance by polling the actual client. Record clip timestamps separately from screenshots. Delays and dropped updates can shorten what the viewer sees.
8. Compare the manifest's standalone packet estimate against the target server's encoded model and sampled packets. Other content, registry entries, definition packets and transport overhead affect actual login cost. Save the unzoomed camera, missed captures and every failed attempt. Restore scratch.

### Check the actual build

```json
{"name":"audit_native_motion","arguments":{"motion":"take02/motion.json","rig_file":"rig-revised.json","out_file":"review02.json"}}
```

The report checks the bytes against the rig, compares key and half-cycle skinning with sampled playback, and lists hard switches between held samples. Inspect both the best and largest change. A clean recovery can coexist with an abrupt interruption. Measure the host timing before choosing a switch phase. A high step can be a deliberate accent. Floor checks sample time discretely and do not prove continuous clearance. This experimental native route supports 1 to 48 joints. The legacy showcase has additional requirements including 45 to 60 joints and separate review gates. Do not treat either route as certification of the other.

### Test weight on the finished body

A baby-blue stick-figure helps locate a broken joint. Replace the markers with the actual sculpt before judging weight. At each support change, find the bearing surface from the side and the opposite three-quarter view. Aim for 0.00 u of penetration after quantization. Inspect half cycles too. A claw touching first can suspend the torso even when the floor check is clean.

**Pitfall P14.** A brighter colour, larger silhouette or faster move can draw attention away from a rigid torso. Match camera, size and lighting with the peer. Hide names and replay in clay at normal speed. Look for a change in support, a readable transfer of weight and recovery. Check whether those beats survive in colour and in the player's camera.

### Edit named beats on your rig

Use this after step 4. Preserve the original render and pose file. Make a copy of the rig JSON and merge this optional top-level field. This example assumes a 61-key action with a sliding `crest` above a `socket`, two bent chains ending in `leftPad` and `rightPad`, and a 32-key loop. Replace names and timings from the reference study and the actual authored motion. Omit untouched clips.

```json
{
  "motion_edit": {
    "attack": {
      "feature": "crest", "seat": "socket",
      "plants": {"leftPad":[0,60], "rightPad":[0,60]},
      "beats": [
        ["ready",0,0,0,0], ["gather",17,21,4,0],
        ["open",32,30,-6,12], ["rebound",39,38,2,1],
        ["echo",45,43,-3,6], ["settle",60,60,0,0]
      ]
    },
    "walk": {
      "feature":"body", "scale":1, "speed":4,
      "plants":{"leftPad":[0,16], "rightPad":[16,32]},
      "beats":[["entry",0,0,0,0], ["last",31,31,0,0]]
    }
  }
}
```

Call `compile_native_motion` again with locally reserved IDs and a fresh directory. Example arguments for a private working directory with those files and free IDs follow.

```json
{"model_bin":"shell.bin","rig_file":"rig-revised.json","poses_file":"poses.json","out_dir":"take02","base_id":100,"first_group":100,"model_id":1000100,"first_sequence":51000}
```

* Each beat is `[unique label, output cycle, source cycle, root Z change, extra feature Z change]`. Count from zero at 20 ms per cycle. Increase both clocks strictly from 0 through their last keys. The final output index plus one sets duration. End offsets must match on loops. Mark the consequence and return explicitly. The sampler keeps every beat and stance boundary within existing limits. Thin excessive markers if they do not fit.
* Source time changes linearly between beats. Intermediate orientations use the nearest rotation to the blend and follow parent-local positions. Split ambiguous half turns. Vertical changes ease between marks in unscaled model units. Root change drives the whole body. Extra lift translates just the named feature and descendants along world Z. Reserve this for real sliding joints. Use zero for a hinge or the root. Inspect the hinge arc separately.
* Optional `plants` maps each terminal foot to one inclusive output interval. End may cross zero once on a loop. The parent and grandparent form an unbranched two-link leg below the body. Keep each foot orientation authored. The solver locks the lowest touchdown vertex to floor, compensates straight travel and preserves bone lengths with the original bend direction. Wrapped plants preserve horizontal entry at cycle zero. Other plants preserve touchdown. Swing blends the correction away. Avoid straight legs and add an authored knee bend if reach fails. Declare every support that should stay down. Unlisted joints follow the body.
* Optional `speed` is signed forward travel in game units per cycle along negative builder Y, default 0. Optional `scale` is uniform NPC scale divided by 128, default 1. Use the observed value. Turns, moving platforms, resets and changing speeds require separate tests. Do not infer live contact from this prediction.
* Read `motion.json → clips → role → edit`. The feature's vertical bounding midpoint rise uses unscaled model units relative to frame zero. Compare source, encoded float and sampled integer beats with root rise. A positive `seat.max_vertical_gap` shows vertical separation from an optional support joint. Overlapping ranges cannot prove attachment. Rebuild the seat if two lift adjustments fail. Inspect the largest vertex step at its named joint and the prior cycle, including loop closure. Check `end_to_start_max` against intended recovery or collapse. These are observations without aesthetic thresholds.
* Plant errors use scaled units. Slip is horizontal distance from touchdown after travel, floor Z is signed at the largest absolute error. Source uses unchanged intervals only on an equal-length clock. Compare float skin keys and linear playback of the rounded samples. Verify the actual delivered bytes and half-cycle motion independently. Exact contact at integer keys leaves possible dips between them. These measurements cannot certify a host, collisions or owner acceptance.

The historical recipe below records one body plan and its comparisons. Follow current gates, keep misses visible and derive new choreography from observed movement. Recheck the actual rig, its packet budget and its sampled playback on every order.


### Check the moving silhouette

Seat hinges on the rest surface. Swing each through the full arc before adding paint. Inspect both sides of each newly exposed panel. Use a separate `back` colour grid when the interior becomes the focal surface. Compare the highest point and centre of that feature against the floor at rest and at contact. Root travel can cancel a convincing local rise.

Review straight movement, the first and last planted steps, an interrupted step and the return after turning. Check several client speeds. Report the transition jumps separately from within-step drift. For a turning actor rotate local foot coordinates into the travel frame first. Compare sampled interpolation with native motion between integer keys and retain both position and floor errors.

---

## Compare a client recording

After restoration, call inspect_motion_trace with package (the exported directory), package_sha256 (the SHA-256 of SHA256SUMS.txt recorded at mount), trace_file, a new out_file and an order such as ["idle","attack","idle"]. Keep video, camera, inputs, restoration and plugin hashes alongside the report. A trace has this shape

```json
{"log":[{"ms":1100,"alive":[{"id":50001,"seq":-1,"movement":51000,"step":2}]},{"ms":1140,"alive":[{"id":50001,"seq":51002,"frame":0}]}]}
```

Use monotone client milliseconds and the actual IDs. Record every matching subject including an empty list during absence. A nonnegative active sequence takes priority over movement. Each observed key constrains when its clip could have started. Intersect these intervals within each increasing or held run. An empty interval means one uniform clock cannot explain the observations. Check pauses, capture gaps and client frame handling before editing animation. A nonempty interval with few observations is weak evidence.

The requested roles form an ordered subsequence across spans. Extra actions and gaps are allowed. Inspect every boundary and the original video. A last key sighting cannot prove its dwell, pixel visibility or removal. Check position, floor, collisions and server events independently. Preserve unknowns on missing telemetry.

For death, finish the action with a readable grounded pose without alpha fade. Record the lead-in and continue through disappearance. In the terminal report compare final_key_hold with identical_pose_hold. The latter starts at the first of the consecutive samples with exactly the same encoded vertices as the last pose. Its planned duration ends at the scheduled removal tick. Extra playback padding can outlast that tick. Read bounds_ms against the video and client sampling gaps. A small difference can reflect clock jitter. Check the other camera for continuing motion before changing the score. Keep a partial recording inconclusive.

## Change a beat without changing the rest of the loop

For score_native_motion add a blend argument like this on an existing 32-cycle walk with a keyed flap

```json
{"role":"walk","window":[3,9,15,25],"turn":{"flap":[[0,0,0,0],[10,0,25,0],[22,0,-12,0],[32,0,0,0]]}}
```

Give full local XYZ degree tracks. Keep their Euler branches consistent. The first and last marks still use the source. The middle marks enclose the replacement. Smoothstep weights join the two. Other integer score poses outside the window must match exactly, including both marks. Compare peak world joint rotation per cycle in the receipt. A short fade can cause a much faster return even when both endpoints match. Check long tips separately.

Keep source-score.json and blend.json. The editable result has dense keys on changed channels. Use one edit per call. Follow drivers, subsequent beat remapping on this clip and ambiguous half turns need manual source edits. Compile the saved poses, recheck sampled positions, subcycle contacts and seams, then inspect both angles at full speed. A tiny part can move with almost no visible effect.

## Rock about a support

When a heavy part slides at its joint, try one action with a fixed bearing. Choose a point on the supporting surface at a reversal. Add this argument to score_native_motion.

```json
{"bearing":{"role":"death","joint":"crest","start":12,"offset":[3,0,-6]}}
```

Give the point relative to the child origin in unrotated builder axes. From that cycle to the end of attack or death, the point follows the parent. Use a keyed child without a move, wave or received follow. Keep the original score. The tool bakes translation into the revised score and records local drift. Rebuild from the source after changing turns. Check half-cycle support, crossings, the moving silhouette and both held profiles after encoding. Reject a loose joint or a lost opening. Let sliding and swinging parts travel freely.

## Make a hidden action visible from behind

Track the lift, reach and descent separately in both full-rate views. If a leading joint disappears, select a visible free part such as an ear. In score_native_motion, add this accent to an attack with an authored neck turn through -12 then +16 degrees on X and at least 61 cycles. Replace the names, limits and windows for your rig.

~~~json
{"role":"attack","keep":[0,60],"beats":[
  {"window":[2,12,44,58],"turn":{"ear":[8,0,20]},
   "drive":{"joint":"neck","axis":"x","rest":0,"full":-12,"lag":1,"smooth":5}},
  {"window":[2,12,44,58],"turn":{"ear":[-3,0,-16]},
   "drive":{"joint":"neck","axis":"x","rest":0,"full":16,"lag":0,"smooth":6}}
]}
~~~

Window cycles mean start, full, release and end. Each turn adds local XYZ degrees. Omit drive for an independent accent. A drive eases from zero at rest to one at full, clamped beyond both. It reads the original local curve, delays by lag cycles, then averages the most recent smooth samples (default one). The window eases that result in and out. Use separate beats for opposite directions. The driver and its parents cannot be edited. Optional pivots map receiving joints to XYZ offsets from the joint origin. They preserve that point's path relative to its parent.

Use the default trailing average for follow-through. To soften a response while keeping it close to the driving turn, set "alignment":"centered" inside drive. Centered samples both sides of the turn, so motion can begin early. Even widths use half weight at the ends. The clip holds its endpoint values outside the range. Lag shifts the filtered signal before the window is applied.

Compare responses in the receipt. Each beat has a source peak (windowed before lag and smoothing) and a response peak, with the first maximum, zero-based native draw and shift in cycles. A missing source means the filtered or delayed signal entered from outside the window. Do not infer the timing of a visible tip from one weight. Other beats, parents and overlapping surfaces change the result.

Start from source-score.json and accent.json for each revision. Reusing the baked score would add the turn again. Compile poses.json. Keep protects whole score poses. Leave a spare unchanged key on each side of a contact, then verify decoded half steps, feet, crossings, clip ends and peak travel. If the response whips, smooth it and check for a late accent. Compare against the original and a still at play size. Pin both reach and lift for review_motion_beats and inspect omitted phases. Reject a response that resembles a second action or hides the original one.
