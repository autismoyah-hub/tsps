# Native interfaces and pixel sprites

Use plan_native_interface for an annotated local library. Start with the player's decision. Study filled peers at 1x. Keep a same-job reference and an original concept beside the work. Reserve unused group, command and sprite IDs in an isolated TSPS 242 host. Use Python with Pillow for compilation and Node for the host.

A retitled panel with the original arrangement is a carbon copy. Sketch an original hierarchy around the most consequential choice, then test the most confusing state first.

Save this editable example as `spec.json` beside your local `concept.png`.

```json
{
  "name":"beacon","group":30891,"revision":242,"width":160,"height":96,
  "reference_png":"concept.png","sprite_start":31001,
  "art":{"lamp":{"size":[24,24],"layers":{
    "case":[["rectangle","#25170e",2,3,21,21]],
    "light":[["polygon","#ffd578",6,16,11,5,17,16]]}}},
  "story":{
    "dark":{"on":{"toggle":"lit","close":"@close"},"save":true},
    "lit":{"on":{"toggle":"dark","close":"@close"},"save":true}
  },
  "nodes":[
    {"key":"light","kind":"control","box":[12,10,24,24],
      "faces":{"dark":null,"lit":{"art":"lamp"}}},
    {"key":"close","kind":"control","box":[124,6,30,30],
      "faces":{"*":{"text":"X","op":"Close"}}},
    {"key":"toggle","kind":"control","box":[14,44,132,36],
      "faces":{"dark":{"plate":"quiet","sprite":31002,"text":"Light","op":"Light"},
               "lit":{"plate":"primary","sprite":31003,"text":"Extinguish","op":"Extinguish"}}}
  ]
}
```

Call `compile_native_interface` with `{"spec_file":"spec.json","out_dir":"trial01"}`. For a local 242 cache, use preview_native_interface with pack_dir trial01, cache_file cache.json, out_dir dark01, mode dark and hover set to an empty string. The local cache.json contains revision 242 and root pointing to your read-only cache directory. Inspect `interface.json`, the lamp PNG, native widget JSON and generated plugin. Change a layer or transition, rebuild to a fresh directory and compare. Keep both sources for undo. If a hover label wraps, shorten it or widen the target and check every state.

## Authoring details

The first story key opens first. Every state needs a close target. Each op must have exactly one edge. A state with `"after":[800,"next"]` advances after 800 milliseconds if still open and unchanged. Timer actions on an abandoned session expire. A saved destination becomes the next opening state. Set save on the initial state to make reset durable. Close cancels unsaved edits. Keep save namespaces stable across compatible builds. Changing the graph invalidates existing saves.

Control faces can have text, colour as an integer, hover_text, hover_colour, op, align (0 left, 1 centre, 2 right), shadow (boolean), and art. Use a dark unshadowed label on light paper. Pair colour with a mark and a verb. A null face vanishes. An inset or a plain text label without op is passive. * supplies a default face. A control owns one rectangle across states. Use separate controls for the illustration and target if needed. Keep actions clear of one another. Use `font_metrics` keyed by font ID with local 257-byte advance tables to check horizontal fit. Missing metrics mean unknown width. Check actual ink, wrapping and shadow at game size.

Art layers paint in declaration order. Use point, line, polygon, rectangle or ellipse followed by a palette key or #rrggbb and integer x,y pairs. Rectangles and ellipses take inclusive opposite corners. Transparent background. Sprite IDs follow art order from sprite_start. Use static nodes of kind sprite with art, or supply external PNGs via sprites entries with id and path and reference by sprite. Keep custom art at its exact pixel size. Use layer parents before children. The implicit centred root fits a 512 by 334 pane. Paths resolve from the spec.

## Host and test

Inspect the generated files before installing into a disposable scratch server. Copy data/sprites and plugins/interface into the corresponding server folders only after checking IDs and filenames. Requires the existing widgetGroup.js helper, custom sprite endpoint, main modal and owner command API. Provide FORGE_UI_SAVES as an existing absolute isolated directory. Run the matching local client and use ::beacon. Exercise both viewport sizes, hover, disabled actions, immediate replay, cancellation, reconnect, stale actions and the saved state. Record hashes and restore the test mount. Source and renders remain private.

The generated plugin saves UI state only. It assumes one active session per account and a trusted server. It cannot distinguish a delayed click after returning to the identical mode. Never attach economic effects without an authoritative transaction protocol. Large graphs can generate many visibility packets. Test load and inspect live timing. For existing hosts omit story and use modes, presentMode and controlAction, or use ordinary nodes with your own host. Existing static and modes packs still need manual binding and validation.

## Inventory and HUD work

Use build_ui_pack for native item studies with the local item renderer. Inspect 36 by 32 icons at actual size with a one-pixel outline and 0x302020 shadow. Test stack variants, transparent edges and the weakest silhouette in inventory. Compare matched functional peers. Repose a collapsed inventory silhouette separately from the worn mesh. Inspect HUD text, clipping, fill contrast, secondary information and occlusion over changing gameplay. The bundled asset_forge.fable_craft.ui_kit provides build_osrs_boss_hud, audit_hud_overflow, audit_hud_wcag_contrast and verify_custom_model_icon_36x32. Keep native screenshots and the original source. Mechanical checks cannot award a verdict.

## Revision and matched label checks

Call revise_native_interface with spec_file, edit_file and a new out_dir. An empty edits list validates a copy without touching the old order. A working edit file for the example is
```json
{"edits":[{"kind":"layer","art":"lamp","layer":"light","value":[["polygon","#ffc167",4,18,12,4,20,18]]}]}
```
Use kind box or label with control and value for a static node, face with control and mode, state with mode, or ink with ink for a palette entry. A face replacement includes its verb when active. Specify before to reject a stale value. Optional compare_report points to the previous interface.json relative to spec_file. List unchanged file keys in protect to block collateral edits. The result includes a local rebased spec, changes.json, undo.json and pack. Use that new spec and undo file in a fresh folder to reverse. Keep absolute source paths and concept images private.

For inspect_interface_ink supply four aligned PNG paths. Use reference for the expected foreground, underpaint for the same view without the labels, capture for the test, mask for a single-channel 8-bit image with zero background and a separate 1..255 ID on each label's glyphs. Exclude shadows. Keep text and background fixed. Review marked regions at 1x. Different copy, moving scenery, restyles or inadequate contrast require new evidence. This tool tests a specific loss of known ink, not readability or intent.

## Layout tracks and reference retrieval

Use plan_native_interface with brief and library_file. The latter is a local JSON list of objects with family, png relative to the list, job, verbs (array), roles (any of functional, craft, contrast and caution), lesson and limit. Only exact matching words count. Record findings you have actually seen. The tool reports missing roles. Keep the library outside the distributed kit.

For generated layouts omit box on participating root children. Set layout on the spec to a tree. Each slot is a node key or a subtree. For example the following assigns an upper illustration and two weighted bottom actions.
```json
{"axis":"y","inset":8,"gap":4,"parts":[{"slot":"picture"},{"px":32,"slot":{"axis":"x","gap":6,"parts":[{"slot":"cancel"},{"weight":2,"slot":"confirm"}]}}]}
```
Track sizes are integer pixels. A part with no slot reserves space. Rebuild art at the exact new size whenever an image slot changes. Unmanaged nodes still use explicit boxes. Replace the whole tree with a layout edit to revise placement. Verify the shortest and longest states. For flat, explicitly boxed controls use {"kind":"fit","control":"toggle"} in edits with matching font_metrics to reclaim available row space. This respects neighbouring boxes and refuses to stretch a fixed sprite. If there is no room, change the words or recompose. Undo of an edit to an invalid input restores the source values only. The compiler always rejects an invalid pack.

## Offline frame

preview_native_interface reads compact local fonts and verifies pack hashes for visible art and widgets. Use a local cache_file such as {"revision":242,"root":"./cache"} containing the actual cache directory with main_file_cache.dat2 and index files 8 and 13. The revision is a declaration. Check provenance before use. Pass a mode and an empty hover string or the key of an active control. Inspect reference.png and fields.json at 1x. The matching underpaint and indexed mask feed inspect_interface_ink. Keep the three original preview PNGs together. They carry a fingerprint of the expected typography, state and background. Mixing preview sets raises an error. A different tagged capture returns unknown. For raw screenshots or stripped metadata, check alignment and intended styling manually. A matching tag cannot prove authenticity. Keep outputs and cache data private. Compare identical scene states only. The preview uses a neutral matte, supports one-line ASCII text and binary-alpha custom PNGs, and omits dynamic client scripting, viewport anchoring, native item rendering and packet timing. Verify those in the client. A successful preview does not demonstrate usability.

## Additional checks for icons and encounter HUDs

For an encounter health bar use #00c800 and #c80000 and verify the label remains legible across the fill boundary. Show actual fixed and resizable views with competing gameplay. Avoid mini-toolbars that compete with the primary decision. Pitfall P14 applies here. A larger, brighter alternative can attract attention while losing the cue that tells the player what to do. Ask a new observer to describe that cue before showing the brief.

Check the 36Ã—32 outline against #3E3529 in a populated 28-slot inventory. Preserve adjacent slots across revisions. Test several stack counts and confirm the exact ground model, zoom, angles and lighting match the resulting item. Read the smallest form before magnification.

For a disposable live test, confirm the character has reached the game before driving widgets. A ready browser can still be at login. Use client-compatible test accounts and keep credentials out of evidence. Record the active root, visible action ids, server transitions, save and reopen, inventory before and after, plus clean restoration.

Short symbols such as + and âˆ’ can occupy only a few pixels. For these, a matching tagged preview can confirm exact agreement or total erasure against the empty background. A shifted, partial or unregistered small symbol still requires inspection. Readability in play needs a separate check.

## Timed play and small controls

For a story with timers, read timeline in interface.json. It lists each dwell, destination, changed base faces and native action component IDs on either side. A silent hold may be intentional. This comparison cannot see occlusion, legibility, delivery or latency. Preview both sides, then sample the same live frame between two identical client action sets. Keep boundary frames separate. Test wrong input, interrupted timers and the fastest route.

Use revise_native_interface with an edit file such as `{"edits":[{"kind":"tempo","before":{"rest":250},"value":{"rest":450}}]}`. Only existing timers can change. Use undo.json to reverse. Timing edits change the save graph digest. Use a fresh disposable save path.

Draw signs in an art layer with `["plus","#ffca57",15,14,7]` (centre x, centre y, radius 4..32). Also minus, east, west, north and south. Leave space for the whole mark. Keep the op and a focus cue on the control, never on the decoration alone. Recheck adjacent disabled states at 1x.

If a first-use sprite is absent during a short cue, try `"prime_art":["flash","reply"]` on a story. This draws those local control sprites beneath an opaque full-panel art sprite on every frame. Put the opaque sprite first. Limit the list to the affected art. Verify cold opening for flashes, runtime cost and every cue in both layouts. It changes native child IDs and adds overdraw. It cannot guarantee client asset readiness. Prefer longer holds if cues still drop.

inspect_interface_ink returns a separate panel comparison on compatible inputs. Check panel.exact, changed_pixels and region even if the lettering is stable. A difference indicates unequal RGB pixels only. Check layout, hover, scaling and sample timing before diagnosing an asset fault.

Use geometry for spacing. Active one-line controls with runs of interior spaces can collapse in TSPS 242. preview_native_interface simulates this case and reports source and rendered text under spacing. Leading and trailing spaces, passive copy and multiline wrapping are outside this check. Re-test live.


A persistent story control can share its plate across states. For example, set faces to `{"*":{"plate":"quiet","sprite":31560,"text":"Back","op":"Back"}}` in a box at least 32 by 16 with space for the label. Only faces of that same control with the same style can reuse this generated sprite ID. Reserve a different ID for a new style or control and keep clear of sprite_start and the named art range. Each state still needs its own transition and gets a distinct action component. Use null for an unavailable face.

### Arrange controls around a focal object

A spatial action should point towards its effect. Try this layout inside a 320 by 252 panel with a 30-pixel heading. Each named root node omits box. Centre art is 154 by 154 and each arrow plate is 46 by 26.

```json
{"axis":"y","parts":[{"px":30},{"slot":{"axis":"compass","diameter":154,"button":[46,26],"gap":4,"slots":{"center":"lens","north":"up","south":"down","east":"right","west":"left"}}}]}
```

Every position stays fixed. When an action disappears, check which way an unfamiliar player wants to move first. Allow room for a target cue, a disabled face, focus and the longest actual label.

### Find a missed cue

Use inspect_interface_playback with pack_dir, cache_file and a trace_file like the following. Hash the exact interface.json at mount time. The manifest binds every host file, including artwork. Keep one file per continuous route per layout. Start both event histories at the same visit. Each frame is a distinct opaque 1x PNG of the whole presented panel, with t in increasing milliseconds. The example IDs illustrate the format only.

```json
{"manifest_sha256":"replace with SHA-256 of interface.json","layout":"fixed","route":["dark","lit"],
 "frames":[{"file":"001.png","t":410,
 "ev":["dark"],"end":["dark"],
 "a":{"root":548,"owner":35913769,"visible":[0,1,2,4]},
 "b":{"root":548,"owner":35913769,"visible":[0,1,2,4]}}]}
```

Read the client root, owner and sorted visible group children immediately before (a) and after (b) drawing, and the server state history before (ev) and after (end). Use layout resizable for root 161, owner 10551312. frame_dir defaults to the trace directory. Sample with the pointer away. Keep boundary frames and every repeat visit. Check missing_visits by zero-based index. observed_lag_ms measures the interval from first matching widgets to first exact pixels. Zero means they coincided in one sample. Click delivery, uninterrupted visibility, history authenticity and timing between frames need separate tests.

For the first wrong picture the tool tries omitting a single named control graphic. If none matches and at most eight managed art layers intersect changed pixels, it tests pairs. Inspect pair_matches and pair_search_skipped. A full pixel match suggests a test. Preserve earlier primed names when replacing the list. Include "plate:toggle" to preload every generated plate style on toggle. Custom artwork uses its own art name. The combined budget is 32 graphics. For example try `{"edits":[{"kind":"prime_art","before":[],"value":["flash"]}]}` via revise_native_interface. Compare both layouts from a fresh start, including the first paint. Confirm the child IDs again and use undo if the cover flashes or another view deteriorates.

### Respond to changing resources

Use a ledger when real server values can change independently of the open panel. Try the beacon above. Remove both save flags, add a static text node with key level, box [38,10,70,24] and text "-" and use this object as the top-level ledger. Each toggle consumes one simulated oil unit.

```json
{
  "fields": {
    "oil":{"type":"int","scope":"resource","min":0,"max":999,"initial":8},
    "ready":{"type":"bool","scope":"resource","initial":true}
  },
  "rules":{"toggle":{"when":[["oil",">",0],["ready","==",true]],"set":{"oil":["oil","-",1]}}},
  "labels":{"level":"Oil {oil}"},
  "changed":"dark",
  "tickets":32
}
```

Use the generated module on Node 20+ with widgetGroup.js. Call snapshot(player) on the registered instance. Trusted host code may call replace(player, version, fullResourceMap) synchronously. False means stale version or invalid values. Read again before deciding. Successful replacement resets the draft and takes an open view to changed. Closing discards pending work. By default resources survive reopening on that player object. Reconnecting or restarting creates new state. Never substitute this memory for an account, inventory, payment or shared world store.

Add `"shared":true` inside ledger only for a temporary pool used by everyone on one loaded plugin instance. All resource fields, including the version, are then common. Drafts, timers and action tickets stay private. A resource commit refreshes other open panels in changed mode and clears their drafts. A trusted replacement refreshes everyone. Show what changed and how to retry there. A new viewer reads the current pool. Shared values last until that module is reloaded. Keep external persistence and multi-server coordination in the host. Test two simultaneous previews, withdrawal, resupply and one stale confirmation. Budget tickets for peer refreshes as well as personal input.

Use draft for editable quantities, resource for authoritative values. All conditions must hold. Compare fields or typed constants with ==, !=, <, >, <= or >=. Booleans support equality and inequality. Either comparison operand may also be one integer sum or difference. For a reserve use [["stock","-","quantity"],">=",2] on both review and commit. Explain the reserve where the user chooses the quantity. Assign a constant, field or single integer sum or difference. Assignments read the same prior state. A failed guard or out-of-bounds result removes the face, including its action. Give the reason in a separate visible label. Rules apply to the named control across all modes. Use a separate confirmation control for each irreversible choice. Timeouts discard draft fields. Keep close unconditional.

Reserve 1 to 256 tickets per resource-writing action face within 2000 children. The host spends a fresh ID each time it shows that confirmation, including cancelled visits. By default at exhaustion it logs FORGE_UI_TICKET_LIMIT and hides the action until a fresh player object. This prevents replay of previously issued commit IDs on this connection. Navigation and draft buttons can repeat. A client packet carries no version. Never assume proof of intent or cross-connection protection.

Pass snapshot_file to preview_native_interface with a complete field map, including drafts. Omission uses initial values. Check zero, maximum and externally changed views. Use revise_native_interface edits with kind fields, rules or labels, key, exact before and value. Test undo. Static report actions and timelines describe possible faces. To verify actual offers use FORGE_UI_TRACE=1 in an isolated lab. Add snapshots to the playback trace, one per visit in route order, containing the logged values and actions (packed ID and key pairs). Include remaining for scarcity panels as described below. Preserve before and after reads. A projected frame checks presentation and action membership. Test the transaction independently.


At 1x use fields.json probes for each visible action. Coordinates are panel-relative. Try centre, outside, hover and context menu separately. Outside points exclude other authored actions but may hit the world or host UI. In playback affected_actions counts changed pixels inside targets in the first differing frame. A fallback tooltip, animated cue or missing layer can also change them. Inspect the image and retry after dismissal.

### Keep a reserve while transferring units

For an existing ledger, revise_native_interface accepts an edit such as
`{"kind":"reserve","source":"stock","destination":"stored","amount":"quantity","increase":"more","review":"check","commit":"move","value":2}`.
Supply the source sha256 in the edit request. Use three existing rules. Increase adds one to a positive integer draft. Review writes nothing. Commit subtracts the draft from stock and adds it to stored. The edit adds matching checks for the source reserve and destination capacity to all three. It retains existing conditions. Undo before lowering a previous reserve. Explain the limit to players in the source and try an empty source, full destination, exact boundary and externally changed amount. Check unrelated conditions separately.

### Make scarce actions finishable

Start with the ledger beacon above. For a quick direct-write test set tickets to 1 and add `"scarcity":{"reviews":{},"spent":"No passes","blocked":"On hold"}`. Open, Light, Extinguish. Dark now shows No passes as plain text. Close and reopen on the same player. The first Light ID must do nothing. Existing panels without scarcity still hide exhausted faces.

For a review step use `"scarcity":{"reviews":{"quote":"buy"},"spent":"No passes","blocked":"On hold"}`. Map each protected destination mode to its resource-writing control. Every incoming button must only navigate or edit drafts. Give quote exactly buy, back and close. Return to ordinary modes on buy and back. Keep back free or reset draft fields to valid constants. Never open, refresh or time out into quote. The compiler checks this shape. Unlisted modes get no lookahead.

The registered host tests buy against the draft that would result from entering quote. A failed confirmation test replaces the entrance with blocked. A depleted confirmation replaces it with spent, even after peer changes. An entry's own failed guard still hides it. Check that other captions describe the reason. Each direct writer also gets a spent face. Use a short reason that fits the smallest box, supply font_metrics, explain costs and give an alternative outside the action. Keep the normal face and reason mutually exclusive. Showing a writer consumes one ID even when cancelled. Each writing face has its own pool, including separate modes of one control. Closing, reopening and peer changes never replenish it.

In a ledger with integer resources oil and used, both 0..8, start at 8 and 0. Add `"balances":{"supply":[{"oil":1,"used":1},"==",8]}`. Set used to `["used","+",1]` in the same toggle assignment as the oil decrement. Try deleting that increment. The resulting invalid proposal hides toggle. Restore it before testing. Each named check compares a weighted sum of integer resources to an integer using ==, <= or >=. Up to 32 checks, nonzero integer coefficients and totals within plus or minus 999999 (zero totals allowed). Every check must hold initially, in previews, at replacement and after simultaneous assignments. With either option, diagnose(player,version,fullResourceMap) returns null or the first problem. replace still returns a boolean. FORGE_UI_TRACE=1 reports failed proposal equations to stderr. Use revise_native_interface with kind balances or scarcity, an existing key, exact before and value.

With scarcity, record visit(player) once per presentation on that player's registered plugin, including peer refreshes. It returns null without a current panel. Use the visit object as snapshot_file JSON for preview and in snapshots for playback. Its remaining map counts IDs for every writing face immediately before presentation, including the ID shown in that visit. A plain field map in preview assumes fresh pools. Use contiguous visits on one player for playback and start a fresh route after closing. snapshot(player) on its own lacks drafts and counts. Use the registered click callback for authority. Static widget helpers describe the unguarded story only.

### Keep refreshes from spending an idle player's choices

Check automatic_writes in the build response. It lists possible writers on open, recovery and their timer paths, before evaluating guards. Refresh the roster from a second player while the first does nothing. Reopening or refreshing can retire the first player's eligible buttons.

For a direct action such as release, reuse a deliberate review such as quote above. Add this map under ledger.confirm or use revise_native_interface with source sha256 and the following edit.

`{"kind":"confirm","before":null,"value":{"release":{"like":"quote","mode":"returning","entry":"Review exit","commit":"Release","op":"Release","labels":{"prompt":"Release this party?"}}}}`

Use the entire old map as before when revising. Use an untimed review with a text or generated confirmation button, Back and Close. The entry and confirmation need separate boxes in the same parent. Give the direct action one ordinary destination. Update passive caption controls in labels, using null to hide unwanted captions. Inspect inherited art and wording at 1x. The new mode and its name plus _ok must be unused. The build returns confirmations with the logical writer, original destination and physical control.

The entry keeps the original conditions and changes no fields. Only the new confirmation can apply the original assignments. Review visits still cost one ID per offer, even on Back, Close or a peer update. Several entry modes for one action now share one confirmation pool. Verify idle refreshes, replay a retired ID, spend the final ID and check the fallback and other actions. Restore with undo.json.
