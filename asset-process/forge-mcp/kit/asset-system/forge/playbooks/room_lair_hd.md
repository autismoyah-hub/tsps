# Walkable places

## Choose what a click does

Start with the view in which the work is hardest to understand. Make the receiving face distinctive, leave room to approach it and carry one material or shape from the route into that face. Check the return view before decorating. A device can vanish behind the player even when the player stays visible. Keep a bare version.

Use actions for dialogue. To require an ordered visit, give each solid module its own approach walk with touch and use a journey. To change inventory add exchange. In this example the first stop checks that the player has an empty bucket. At the spring the same requirement is checked again. Only collection replaces one item. Confirm the host item definitions before testing.

~~~json
{
  "walks": {
    "inward":{"from":[0,-3],"to":[0,0],"touch":["pump",0]},
    "across":{"from":[0,0],"to":[3,0],"touch":["spring",0]}
  },
  "actions": {
    "pump":{"walk":"inward","verb":"Prime","message":"Keep your bucket. Fill it at the spring to the east."},
    "spring":{"walk":"across","verb":"Fill","message":"Cold water fills your bucket."}
  },
  "journey": {
    "steps":["pump","spring"], "repeat":true,
    "exchange":{"take":{"id":1925,"name":"Bucket"},"give":{"id":1929,"name":"Bucket of water"}}
  },
  "mats":{"spring":{"bed":2,"cloth":"slate","trim":"ink","mark":"jade","width":104,"point":20}}
}
~~~

Merge that fragment into a walk-1 source with single-tile pump and spring at [0,1,0] and [3,1,0], connected ground and named pigments. Give each action a different module key. Choose 2 to 32 unique steps. Only the selected placement, rotation and exact cardinal stop count at ground level in the public area. Other options still give feedback. Repeat permits a new first step after completion. Checks live on the current player object and reset with a new player object or plugin reload. There is no movement, booking, animation or saved journey state.

An exchange needs two distinct host IDs and their exact names. Verify both are ordinary, unnoted, unstackable inventory items on the target revision. Never use placeholders, special items or an unverified ID. Definitions and items are separate dependencies. Nothing is reserved. Any matching plain single item without metadata is eligible, even after rearranging the pack. Collection uses its slot, including in a full pack. Dropping the input blocks progress until it is restored. The server changes real inventory. Use disposable test players.

Use mats only when the service edge needs it. Each adds one non-solid model and location at a free anchor on the walk's final tile. It turns toward the target. Match bed to a level floor at height 0 to 16. Use an even width from 80 to 124 and point from 0 (straight bands) to 24. Keep the woven border quieter than the actual device. Check for competing layers and verify the stance, both approaches and hover outline with the player present. Remove mats to undo. Bind the walk endpoints when moving the service.

Inspect effects in compose_room, stage_room and verify_room_walk. Check feedback_only, ordered and final_exchange against the brief. Pass the entire staged room_kit through to packaging. In journey_views compare opposite directions at both heights. A blocked triple counts foot, torso and head probes. Validate using actual game frames. Try the exit first, a wrong side, a second player, loss and return of the input, success and immediate replay. Check actual inventory slots and client feedback separately. A static verification never proves live effects.

## Compose a place

Start with a reference PNG beside scene.json. This tiny example tests the interchange. Replace its geometry with original modules designed against your references.

~~~json
{"format":"walk-1","reference_png":"reference.png","palette":{"clay":[6,4,45]},
 "ground":[[-3,-1,3,1]],"voids":[[-3,1,-3,1]],
 "modules":{"pier":{"solid":true,"parts":[{"name":"foot","form":"lathe","paint":"clay","rows":[[0,0,0,99,99],[0,0,104,63,63]]}]}},
 "groups":{"entry":[{"piece":"pier","at":[0,0,0]}]},
 "eyes":{"near":[0,-1100,1200],"far":[0,1100,1200]},
 "walks":{"path":{"from":[-3,0],"to":[3,0]}}}
~~~

Call compose_room with `{"source":"scene.json","out_dir":"first"}`. Expect an eight-step detour. Try `{"source":"first/scene.json","out_dir":"second","moves":{"entry":[0,1]}}`. Expect six steps and the same model bytes. Keep either source for undo. Paths are relative to the server. In kit/walk.png north is up, grey is terrain, rust marks solid footprints, gold is the route and cyan a return avoiding its interior. Red indicates contact or partial visibility. Compare routes.json to kit/build.json. A missing bypass only rules out a cardinal return avoiding this particular path.

Use inclusive ground and optional void rectangles. Group entries can repeat using count, step [east,north] and turn in quarter turns. Set module size [width,depth] and a distinct southwest anchor for every placement. Forms timber and lathe take rows [east,north,height,full width,full depth], low to high, with constant paint or one pigment per band. Cloth joins rows of paired 3D points. Reverse its winding with reverse true. Raw sections, sweeps and facets also work. Positions use 128 units per tile, model-local origin at footprint centre. Add via and avoid tile arrays to walks. Optional touch [piece,index] tests cardinal adjacency to one rotated placement. Locked names pin positions for the current edit only. Tones replace named HSL triples everywhere. Keep stop coordinates explicit after moving a service.

For rendering turn kit/build.json pieces into items with key, model path to kit/key.bin, at, size, shape, scale, ambient, contrast and recolor. Keep the five required views. Add opposite for a true half turn. The legacy reverse is oblique. Only use the matching routes.json solid and walkable_rects. A clipped region can still look walkable. Verify each exposed edge in the client.

If ground_layers finds overlapping scenery on a walk, check the tile from both directions. Deliberate overlays can work. When a lawn hides paving, put the paving module in the lawn field's `except` list, or use `holes` for a rectangle. Compare the joints, camera and unchanged route. Check the actual frames even when the five probes miss a seam.

Check edge_contacts for rails between stops. To interrupt trim at a landing, see “Lay a directional stone floor” for courses and join.

For an older package, inspect unbound_actions from verify_room_walk. Only walks with touch on that module are candidates. Choose the intended placement and declare its action before rebuilding. A message alone never moves a player or transfers an item.

## Compare nearby placements

Call compose_room with `{"source":"first/scene.json","out_dir":"ideas","explore":"entry"}`. Inspect options.json. It tries one or two tiles in each cardinal direction. Each option keeps all walks, service contacts and any existing separate returns on the grid. An existing blocked journey must become possible. A missing option can mean an intentional obstacle or an unrelated broken route. Review rejected moves before changing the ground. Use one listed moves object with ideas/scene.json and the same locks in another fresh folder. Recheck the scene in both directions, especially walls and overhangs. An option may worsen visibility. Pass its undo from the moved scene to revert the displacement.

## Design the view along the route

Study three rooms of the same use at the same player scale. Trace the threshold, the line to the destination, the turning space and the near wall when the camera reverses. Compare a dressed edge, an open bay and an isolated landmark. In a furnished hall, group objects by use (a seat at a desk, lights framing a statue). In an arena keep the running line open and give each interior obstacle a purpose. Sketch two original layouts. Keep the concept and a matched game view alongside each prop. Rebuild the weakest prop before repeating it. Test one full bay including adjacent trim, then mirror or vary the rhythm.

Call `build_cad_asset` with a fresh output directory. For example use
`{"domain_id":"room_lair_hd","scale_tiles":"room_chunk","room_spec":"hall.json","out_bin":"trial-a"}`.
Add this **optional** field to the kit file described below. No renderer or cache is needed to compute this preview.

```json
"sightlines": {
  "solid": ["post"],
  "walkable_rects": [[-8,-8,8,8]],
  "reserve_rects": [[-1,-1,1,1]],
  "steps": 3,
  "stops": [
    {"name":"turn","tile":[5,2],"eyes":{"outside":[960,0,1024],"return":[-960,0,1024]}}
  ]
}
```

Use unscaled type 10 pieces and the exact solid keys and inclusive walkable rectangles intended for packaging. Optional reserved rectangles exclude actor footprints or deliberate gaps. Use 1 to 64 uniquely named free stops relative to the kit origin. Each takes 1 to 8 named eye offsets. Names use letters, digits, underscores or hyphens up to 48 characters. For each recorded camera subtract the player tile centre at ground level from the eye in east, north, up order. Convert tile distances to integer model units by multiplying by 128 and rounding. Require positive height, some horizontal offset and components within +/-8192. Preserve the source camera, zoom and timestamp separately. Use both approach and return views at the same stop.

Read `build.json.sightlines.stops`. Each view reports `blocked` across feet, chest and head (24, 104, 184 units high, centre and 32 units to either side). The union counts a sample once even where multiple faces overlap. For a fixed stop split out the exact zero-based `at_index` under a new key with the same collision. Rework the named parts and adjoining trim. Keep each `open_local` box empty in the original piece's unrotated coordinates. These conservative min/max boxes cover ray segments inside its original bounds with one unit of margin. A lower sill, paired posts and raised lintel can preserve the rhythm. Rebuild, compare the changed bounds and inspect a withheld angle.

If the stop can move, try `alternate_path` with the same eye offsets. It gives the shortest cardinal walk to a stop clearing all supplied views within `steps` (default 3, range 0 to 6). Null means none found. Only obstructed stops or those with standing contact get this field. Intermediate steps test ground, solid footprints and the inset standing prism, not visibility. Front-facing triangles only. Thin gaps, reversed winding, textures, clipping, draw order, terrain, poses and actual camera movement can disagree. These are construction hints. Replay both directions with real clicks and inspect the full actor and landmark before keeping an edit.

## Native architectural kit and live trial

Register the encounter, player path, comparison rooms, one withheld turn and a fresh original concept. Test the floor with a real actor. Study a tall piece both in isolation and at its intended spacing before building the perimeter. An isolated prop cannot establish a room verdict.

1. Call `render_native_fortis` with `model_bins=[]`, a fresh output folder, `room_study={player:[x,y], plane:0, boss:{id, tile:[west,south], size, angle}}`, views `behind, high, diag, side, reverse` and `room_modes=["play","room","empty"]`. Use actual arrays in the request. A study with no kits shows the underlying map. Keep plane, player offset, boss definition, orientation, camera and zoom fixed for a second comparison. Supply `model` in place of `id` with the actor's `scale, ambient, contrast` for an original staging subject. Confirm the player appears by comparing room and empty. Actor differences can include animated scenery. Inspect the images.
2. Use a PNG guide beside the draft. Call `build_cad_asset` for `room_lair_hd` with `room_spec` pointing to a local JSON file and `out_bin` a fresh directory. Use `scale_tiles="room_chunk"`. The file contains `reference_png` relative to the draft, a palette mapping names to [h,s,l], and a list of pieces. Each has a unique `key`, optional `size=[width,depth]`, `ambient`, stored `contrast`, and `at=[[east,north,rotation],...]`. A placement is its rotated southwest tile relative to the boss centre tile, rounded up on even sizes. Rotation 0 faces south. Keep a separate anchor for each placement. Author in [east,north,height] units, 128 per tile. Give each part a unique name, boolean flat and paint. Solid sections take one band per pair of rings. Open paving takes points and triangular facets with one colour or a list per face. Inspect the decoded model after integer rounding.
3. Add `kits` to the study. Each key maps to an array of pieces with `model` pointing to the built binary and the exact placement and lighting from build.json. Omit the surface data. Compare up to twelve variants per call. For a separate isolated study of a tall prop, set one common `object_focus_height` for every subject. Interactive object receipts still require 80.
4. Inspect the actual circuit in both directions. Stop at the rear of the boss, rotate the camera back toward the gate and look for the whole player against the far landmark. Test the same tile at the ordinary zoom and record every wheel increment in any wider views. A high arch or a finial can erase the player from the other side. Try opening that bay, then move the landmark outward and recheck both the entrance and the reverse. Check the skyline at the far camera limit. A flat panel can disappear entirely when its anchor leaves view. Keep raw failed views.
5. For an isolated map trial call `package_for_tsps` with the same profile and all built model paths in build order. Use a fresh directory, available custom model IDs, and `room_kit={study, key, loc_start, solid, vacant_region, walkable_rects}`. The study is the local native study.json. Use unscaled type 10 pieces with authored light and no recolours. Supply solid keys, then inclusive [west,south,east,north] rectangles relative to tile [32,32] in a vacant square. Other ground is blocked. Reserve the whole range of consecutive location IDs. The fragment and .pack together carry the scenery, collision and flat ground. Region files use the wide terrain format. The actor remains a separate fixture. Verify the square has no archive IDs in the target cache and no existing edits before installing. Merge definitions locally, preserve unrelated rows and restore the scratch checkout after play.
6. Capture the route from a real ground click as well as server movement. Record targeted and reached tiles, world ticks, anchor, yaw, pitch and zoom changes. Probe gate, bridge, arcades, hero piece and edge. Report missed tiles and blocked views. A map-byte check cannot establish playability. Disclose failed audits. The legacy floor test estimates ground from the lowest vertex, which may be a cliff below the court. Inspect the placed floor and repeating pieces separately. Keep procedural warnings, route evidence, independent critique and the owner's saved judgment distinct.

For colour corrections, compare `boss_outline` under play and `player_outline` under room. Require matching mask hashes before attributing an edge change to colour alone. Look at the native image and the same frame without the subject. A brighter face can raise the average while the dark wings merge with a darker floor. The two-pixel inner edge compares the actor against the exact pixels behind it. Luma below 65 and absolute differences below 12 are diagnostic bins. Check hue, internal holes, shadows and other moving actors before drawing conclusions.

For a bridge or exposed platform, give `room_kit.deck_checks` as a mapping such as `{"bridge":["ridge","sky"]}`. Read `native_study.geometry_clearance` in the manifest. It rotates the actual triangles around each placement centre and tests a 16-unit inset of each free tile at 24 to 220 units above the path. It separately checks the entire horizontal bounding box of a named deck against the named scenery above ground. These are warnings. Empty corners of irregular decks can report contact. Solid interiors, narrower margins and overhead obstructions may still go undetected. A 24-tile anchor radius highlights possible draw cutoffs. Compare both ends and the middle of the actual approach in the client. Save the camera position, aim, yaw, pitch and zoom input. Check the foreground player with the distant landmark behind, then turn around. At the tail, walk both edges and test the next blocked tile as well as the last free one.

## Original moving surfaces on the development branch

Choose a gameplay question the direction of movement could answer. Read the source revision's material properties and count actual uses. Confirm the animation axes, signs, speeds, repeat flags and affected faces. Keep cache content and measurements local. Build original geometry from a fresh concept. Use the room kit compiler for the surface, with a matching target texture already available in the client. Verify its clock on the target revision.

An explicit surface can include an optional list called `texture_planes`. Each entry has an integer `texture`, a `basis` with three local point indices and a nonempty `faces` list of local triangle indices. Define a plane with an origin and endpoints of its two texture axes. A second mapping can reverse one axis by moving the origin to the opposite edge and keeping the other axis parallel. Use separate test pieces with an identical vertex list, paint and faces. Leave the control untextured. More than one plane per face is invalid.

A full 3D example of a face pair follows. The texture ID is illustrative and the client owns its pixels.

```json
{
  "name":"channel", "flat":false, "paint":"water",
  "points":[[0,0,0],[40,0,0],[0,0,120],[40,0,120]],
  "facets":[[0,1,2],[1,3,2]],
  "texture_planes":[{"texture":24,"basis":[0,1,2],"faces":[0,1]}]
}
```

For the reverse test use `[2,3,0]`. Confirm the saved model decodes to the same points, faces, paint and assigned texture across both moving variants. Test a sequence of phases at fixed pose and compare vertical or horizontal displacement at the same interior patch. An animated pixel count cannot tell up from down. Verify native and deployed client motion separately. When capture latency is too high for direction, label that evidence inconclusive and retain the source times. Keep this experimental route distinct from the paused donor converter.

## Return paths and service points

Use stage_room for the full kit at a route step. Negative indices count from the end. Example dry run after the move above

~~~json
{"order":"second","centre":[5000,5000],"actor":{"id":1,"size":1},"walk":"path","stop":-1}
~~~

Adjust the centre, actor and stop for a real capture. Supply a fresh capture path. For an object interaction use a solid module with one or more placements. Give a walk named `approach` the field `"touch":["desk",0]` and end on a neighbouring tile. In scene.json add `"actions":{"desk":{"walk":"approach","verb":"Read","message":"The next ferry leaves from the east landing."}}`. Every instance of desk shares that option. Use a separate module for a single interactive desk. Inspect service_points after moving it. Proof requires the selected approach to work. Pass the returned room_kit through unchanged except for loc_start and vacant_region. Check actions_bound in verify_room_walk. Legacy orders with options added at export have no source action check. An explicit empty actions object specifies an inert room. Without a journey the region plugin handles option one with a message only. Install it with the matching region and definitions in a disposable test world, checking plugin name and id availability. Test actual reach and repeat after returning. Missing the plugin leaves an inert action.

In the source use `"fields":{"sea":{"rects":[[-8,0,8,9]],"except":["jetty"],"paint":"blue","height":-4}}` for flat terrain broken around the rotated footprint of every jetty. To leave manual cuts add holes with inclusive rectangles. Keep those surfaces clear of vertical overlap even below the deck. A frame part like `{"name":"rail","form":"frame","base":[0,0,0],"span":[220,180],"gauge":14,"paint":"oak","brace":"wood"}` makes a real opening. Omit brace for the accessible face of a shelf. If a path fails, inspect repair.minimum_occupied_tiles and placements. The suggested tiles minimize occupancy for a single leg and ignore structure. Reauthor the affected group, then test all walks, collision and reverse visibility.

## Read the exported map back

Call `verify_room_walk` with `{"order":"second","package":"export","crowd":[[0,-1]]}`. Pick a real open tile from the local path or omit crowd. The reader reconstructs type 10 placement and movement from a flat v1 region. Read crowded_via for the complete planned journey and blocked_leg for the first missing segment. A shorter crowded_shortest may bypass a required stop. Both observe excluded tiles. Test each leg and both approaches in the target client. This check does not run scripts, simulate moving actors or certify the render.

## Move a service edge

Put `"bind":{"to":"counter"}` on the approach and `"bind":{"from":"counter"}` on its return. Recompile with `moves={"counter":[1,0]}` and lock groups such as the pier. Only explicitly bound endpoints move with a group. Intermediate waypoints, excluded tiles and every unbound walk stay in world space. Recheck adjacency, route length and both cameras. Invert the move into a fresh folder for undo. Treat a blocked endpoint or lost contact as a failed relocation.

## Grade an opening

Use `{"name":"bank","form":"terrace","sides":16,"rows":[[220,180,1,2],[248,196,12,2],[300,250,5,0]],"paint":["chalk","soil"]}`. Each ring gives full width, depth, height and superellipse power, with zero for a square-cornered rectangle. Set optional centre to local x,y. Use one paint or one per band. The rings grow outward and leave an open centre. A separate water surface, floor or depth layer belongs under the opening. Check tile collision by hand at the turns. A curved edge never changes the integer tile mask by itself.

## Find local reference peers

Use an array of annotations in library.json. Each entry has `study` relative to the library, `family` as a lineage key, `job` as a local functional label, `roles` as any subset of function, craft, contrast and caution, and a brief `lesson` and `limit` from inspecting the native frames. Optional tags are text. Call `find_room_peers` with library, brief and job. An exact job match is required for function. Repeated families or shared frame hashes only count once. Craft is your prior selection. The search uses matching words for relevance. If you have no library yet, render a candidate with room mode at behind and opposite, inspect both, then annotate it. Keep camera registration failures out of the functional set.

## Turn a walkway

Use a nonblocking module five tiles wide and six deep with one part such as `{"name":"bridge","form":"boardwalk","offsets":[-1,-1,0,0,1,1],"width":3,"boards":3,"paint":["oak","ash"],"post":"navy","rail":"sky"}`. Define those palette entries first. Offsets are local east tile shifts at consecutive row centres, starting at the south. The module depth matches the number of rows. Cover the same odd width on ground at each centre. The generated rails interpolate around the step and widen at bends. Split long runs at a straight row. Check full clearance, weak angles and the water cut in the client. Ground remains a separate authored promise.

## Cache identity

Study inputs and stage_room default to cache_revision 239. Set OSRS_CACHE_REVISION to the known revision. Other declared revisions fail before rendering. Set OSRS_CACHE_239_INDEX_SHA256 from a trusted local index digest to catch a substituted cache. Studies record the renderer and master-index digests. Without an external pin the revision remains an operator declaration. A matching index alone does not verify every archive or certify live compatibility.

## Shape ground outside a route

A field may add `"landscape":{"seed":28,"scale":4,"range":14,"low":"clay","high":"lime","edge":"sand"}` alongside paint. Define all named paints. Scale is 2 to 12 tiles and seed is 0 to 65535. Range is vertical relief in model units with a maximum of 128. Both extremes about height must fit within -256 to 23. Outer and cut edges keep base height. Remove overlapping old planes. Each chunk takes a separate definition, within 96 total. This changes scenery only. It never creates traversable slopes. Compare with a flat version at the turn and inspect the distance for repeated squares.

The readback compares local actions and object fields with the package manifest and reconstructed interaction script. Keep an independent hash record. Consistency inside one folder cannot establish provenance. Reference assignment can try another family for a scarce role. Narrow a library that returns search_limited before treating a missing role as a gap.

## Compare the same player

Stage the weak corner twice with the same camera, actor, player tile and scene centre. Inspect layout_support. Each control is a native occupied and empty pair on a tick immediately before or after the placed geometry. Stable pixels change with the player in both controls. The fraction counts how many of those still change with the layout present. A clear high view can have fewer changed pixels than a partially blocked close view. Compare fractions within the same shot. Missing control support yields null. Review extra pixels, disagreement, animation, existing scenery and the actual image. A visible silhouette may still have poor contrast or leave a target hidden. Keep the alternate routes and the original stop for the next comparison.

## Fit a shell without shrinking its foundation

Use a module property `"fit":{"pivot":[160,0,0],"percent":[75,100,100],"keep":["base"]}`. Percentages range from 25 to 200 in east, north, height order. The pivot uses the module coordinates. The example moves the left wall toward the right, keeping the local plane at east 160 fixed. This rescales the generated roof, posts, folded surfaces, sweeps and trim together. Use names from kit.json for expanded surfaces to keep fixed. Remove fit to undo. Keep the footprint in mind because neither the anchors nor collision shrink. Recheck floor contact and the worst view. A smaller object can leave a misleading interaction area.

## Pass another traveller

For verify_room_walk add `"passing":"path"` with the name of a saved journey. In forward the first actor follows that path. In reverse the first actor follows it backwards. The second actor starts at the far end, must keep each waypoint in reverse order, and may wait or detour. Both respect stationary crowd and exclusions. A visitor leaves on the step after arrival. The search forbids shared cells and edge swaps. These are one-tile abstract moves. No schedule within the reported limit is inconclusive. Try a shorter section, clear the reserved lane or add a genuine passing place. Test traffic in the target client separately.

## Appendix for the monumental arena workflow

Use the following legacy procedure only for that workflow. A public square, an interior or a garden needs its own materials, focal point and layout. For a walk-1 commission use the guide above and the actual job requirements.

## 1. End-to-End Fable Goal v6 Craft Procedure (`METHOD-LAIRS.md` Sections 0–11)

### Step 0 — Setup, What Not To Repeat & Bundled Executable Toolkit
- **Risks to check:** Building a whole room at once as one chunk floating in a black void; bright saturated/gridded floors brighter than the boss; walls paler than the floor; props scattered across the combat floor; boxy columns; squat `< 480 u` walls; sticker-flat flush floor discs.
- Run `forge_doctor`, `get_agent_bootstrap("room_lair_hd")`, and `forge_get_playbook("room_lair_hd")`.
- Import the complete portable `lair-01..05` toolkit (zero hardcoded paths):
  ```python
  from asset_forge.fable_craft.lair_kit import (
      TILE_U, FABLE_LAIR_VIEWS, DEFAULT_WALL_PALETTE,
      fable_lair_camera_params, fable_lair_camera_lines,
      standing_object_inward_rotation, build_flagstone_cell,
      build_beveled_flagstone_floor, build_boss_dais_and_radial_floor,
      build_gothic_wall_bay, build_colonnade_pier, build_corner_brazier,
      build_lair_sanctuary_ark, build_perimeter_walls_open_south,
      split_arena_into_chunks, measure_boss_surround_luma,
      check_camera_sightline_occlusion, check_brightness_hierarchy,
      audit_lair_surface_richness, compose_hero_prop_tournament_sheet,
  )
  from asset_forge.fable_craft.look_and_fix import LookAndFixSession
  ```

### Step 1 — Study Real Raid Arenas & Measure Pieces by Role (`METHOD-LAIRS.md` Section 2)
- Real raid arenas reuse **`8–15` distinct piece IDs** repeated cleanly around a `19×19` to `24×24` tile room (`>= 15×15` walkable combat floor).
- At the play camera, the **FLOOR fills `55–80%` of the frame**, and the **tall edge piece** is the only built structure visible in every frame (`125–752` tris, median `430`, `450–650 u` tall, near-grey `S ~0.9`, painted `L 23–47`, one metal band).
- **Quiet-room brightness hierarchy (`measure_boss_surround_luma` + `check_brightness_hierarchy`):**
  - Real arena medians: picture luma **edge `43` < floor `51` < boss `69.5`**, whole frame **`41–45`**.
  - **Inverted value rule for a dark boss (`Section 8.1`):** In 5 of 9 real arenas (Kephri `-30`, Nightmare `-19`, Araxxor `-14`, Sotetseg `-13`), a dark boss (`luma < 45`) sits on a **slightly lighter, calm, plain opposite-hue boss round** while keeping the outer floor field mid-dark and perimeter walls darker than the floor (`frame luma 41–45`, `contrast_delta = abs(boss - surround) >= 13`)!
  - **Object definition lighting is part of the piece (`Section 5`):** Default `ambient=20, contrast=20` can draw pillars `75%` brighter than the floor; real arena pieces use `ambient -40..30`. Measure it every time!

### Step 2 — The 9-Piece Lair Kit & Proven Build Order (`Section 3` + `Section 7.6` Correction!)
Build in Fable's **proven corrected order** (floor + boss ground FIRST, then tall edge piece, then walls/sanctuary/colonade, then assembly):
1. **Patterned Floor Field & Plain Opposite-Hue Boss Dais FIRST (`require_floor_first_check: true`):**
   - **Every fighting floor MUST be patterned across the entire outer field (`Section 7.1`):** Flat empty slabs lose immediately (`9–13` losses). Concentric coursed stonework radiating around the boss ground beat star grids and runners **`12/12`** (`Section 9.2`).
   - **Per-flagstone grout ring (`build_flagstone_cell` — `Section 8.3`):** Inside one OSRS model, faces depth-sort by centroid, so a grout slab beneath flagstones overpaints them near the camera! ALWAYS draw each flagstone with its own surrounding `gap = 5 u` grout ring (`build_flagstone_cell` / `build_beveled_flagstone_floor`).
   - **Plain, hue-complementary boss round (`Section 9.1` & `Section 10.4`):** Place the boss on a **calm, plain, opposite-hue central round** (`radius ~5.6` tiles for a `5`-tile boss) with **ZERO busy pattern inside it** (won boss-read `11:1` / `10:2` vs `0:12` for patterned floors under the boss!). Add a subtle darker inner depth band (`Section 10.4`) and **true 3D stepped gold rim (`22 u` high, `>= 16 u` relief!) + `36`-block alternating outer collar** so it never reads as a sticker-flat placeholder!
   - **Lead-in royal carpet lane + wear stains (`floor4.py`):** Gold-edged diamond-inlaid carpet from near edge to dais step + `40` dark wear stains ONLY on the outer field (never inside the boss round or on the carpet!).
   - **Never use low-saturation hue 7 (reads "olive/khaki placeholder") or loud navy-and-yellow checker borders (`Section 8.2`).** Judge the floor FIRST with the boss and a plain edge (`floor_first_check`)!
2. **Isolated Hero Edge Piece Tournament (`require_isolated_hero_prop_tournament: true`, `min_blockout_candidates: 6`):**
   - Craft **`6–8` isolated hero architectural pieces** (tall edge column/statue bay/colonnade pier/sanctuary bay, `150–800` tris, `450–650 u` tall) and judge them **singly (alone + in mock room)** via `compose_hero_prop_tournament_sheet` BEFORE full room assembly. Confirm top candidates against `3` real arena pieces in flat colour.
3. **Monumental Wall Run (`520 u` dark basalt) & Free-Standing Gilded Colonnade Piers (`pieces4.py`):**
   - Build straight bay, banner bay, reliquary cabinet bay, corner, and 3-tile entry door with 5-tier elevation: plinth `0..60 u`, body `60..420 u`, gold dado rail `420..436 u`, studded frieze `436..480 u`, cornice `480..520 u` (`>= 480 u` hard floor, `520 u` recommended; dark basalt `L=11..23`, `wall_median_L <= 28`).
   - **CRITICAL Measured Standing-Object Rotation Law (`Section 10.1` — `standing_object_inward_rotation`):**
     - `north -> 0` (front faces south into room)
     - `east -> 1` (front faces west into room)
     - `south -> 2` (front faces north into room)
     - `west -> 3` (front faces east into room)
     - `lair-01..03` swapped `1` and `3` and turned every side niche outward! Always call `standing_object_inward_rotation(wall_side)`.
   - **One standing object per tile (`Section 10.2`):** Build translucent entry veils into the door model itself or give them their own tile.
   - **Raised `28 u` perimeter border walk + free-standing gilded colonnade piers (`build_colonnade_pier`, `>= 100 u` wide):** Frame tops cut at `~500 u` over the edge band (`Section 9.4`), so diagonal-view depth comes from what stands **low and near**: raised aisle, chunky piers, low lattice screens, and lit wall niches!
4. **Bright Gilded Northern Sanctuary Focal Landmark (`build_lair_sanctuary_ark`):**
   - One unmistakable `2×2`-tile northern sanctuary landmark (stepped dais + gilded reliquary ark/altar/throne with ivory panels, violet/accent inlays, corner colonnettes, gabled roof, finials, painted brightest `L 56–62`) flanked by glowing wall niches/braziers — placed **OFF the boss's exact behind-view silhouette spire** (`Section 7.3`) so it anchors the room without cluttering the boss's head!
5. **Near South Edge (`<= 96 u` low parapet) & Beyond-Wall World:**
   - Pieces within `3` tiles of the near camera lean and grow (`Section 5`); keep the south camera rim **`<= 96 u`**.
   - Black wall caps (`2–10` tris) + dark under-world plane (`z <= -300`). Keep outer beyond geometry low (`< -200 u`) on the near-west camera side so outer cliffs never intrude as blocky shapes into `diag`/`side` shots (`Section 11.3`).
   - **Edge litter (`Section 11.2`):** Edge-only (`casket`, `coins`, `bones`, `fallen banner`, `toppled urn`). NEVER use flat-shaded pale mounds (they read as placeholder grey rock chunks).

### Step 3 — Four-Camera Judging From Blockout #1, Look-and-Fix (`>= 6` Rounds) & Chunking
- **Always use `fable_lair_camera_lines` (`lair-04/scripts/roomlib.py`):** Render all 4 in-room cameras (`behind`, `high`, `diag`, `side`) from the very first assembled blockout (`Section 7.4` — `diag` exposes sparse walls, edge-on barriers, and outer voids that `behind` hides!).
- **Leave near-edge barriers out of judged views (`Section 8.5`):** Near-edge barriers read as cropped edge strips in `high` and `diag`.
- **Whole-room blockout tournament + isolated hero-prop tournament + floor-first check:** Log all three via `forge_record_blockout_tournament(..., candidates=[>=6 rooms], hero_prop_candidates=[>=6 props], floor_first_check=True)`.
- **Measure boss-vs-surround luma (`measure_boss_surround_luma(on_png, off_png, ring_px=24)`):** Verify frame luma sits near real `41–45`, boss-vs-surround contrast delta is clear (`>= 13` target), and check the **boss-read control** (our room vs bare room, same boss — `Section 7.3` & `9.1`)!
- **Grey vs Colour tension (`Section 11.1`):** Raise value ONLY on the central boss ground relative to a mid-dark patterned outer floor field — never wash out the whole field pale, and carry a clear second architectural accent family (violet/crimson banners + warm gold trim `>= 3%`)!
- Log **`r01..r06+`** (`MINIMUM_ROUNDS_BY_DOMAIN["room_lair_hd"] = 6`) via `forge_record_round` (remember Windows filenames are case-insensitive — `Section 8.4` — and single-view flips between close revisions can be noise unless judge words change — `Section 11.4`).
- **Chunk & Budget:** Split into `<= 8×8`-tile (`<= 1024×1024 u`) chunks via `split_arena_into_chunks` (renderer drops models `> ~30` tiles wide — `Section 7.5`; `<= 9,500` tris/chunk, `<= 60,000 B SAFE`/chunk, `<= 750 KB` room total, `<= 40` models, `0/0/0` topology, connected walkable graph).

---

## 2. Strict Gates & v7.5–v8.0 Guards (Zero Regressions)

- **Hard Bans:** Zoomed-out tabletop-tray black void cameras, flat grey slabs, squat `< 480 u` walls, pale lavender-grey walls (`wall_median_L > 28`), washed-out mid-grey floors (`floor_median_L > 24`), sticker-flat flush floor discs (`dais_rim_height_u < 16 u`), cold monochrome rooms (`warm_accent_share < 3%`), dim repetitive rear walls without a bright gilded northern sanctuary landmark, and loose corner clutter props.
- **Required Surface Richness Audit (`audit_lair_surface_richness`):**
  - Monumental dark basalt gothic/temple perimeter walls `>= 480 u` (`520 u` recommended, `wall_median_L <= 28`), open South only (`<= 96 u`).
  - Dark beveled flagstone floor (`build_beveled_flagstone_floor`, `floor_median_L <= 24`, dark grout `p10_L <= 14`, `>= 3` tones, contrast `>= 4 L`).
  - Warm-vs-cool architectural contrast (`warm_accent_share >= 0.03` in `H=4..11, S>=4, L>=36` from corner braziers, gold rims, gilded niches, and northern sanctuary ark).
  - True 3D stepped dais relief (`dais_rim_height_u >= 16 u`).
  - `check_camera_sightline_occlusion` (`0` roof occlusion over walkable tiles) & `check_brightness_hierarchy`.
- **Mandatory Blind Judge Anti-Fooling Rubric (`Pitfall P14`):** *"Do NOT be fooled by bright pastel/neon colours or taller silhouette alone. Penalize plain single-shape hooks on sticks, flat donor recolours with pasted triangles, stiff T-pose mannequins, generic brown chests, and cartoon palettes. Reward sculpted 3D multi-part relief depth, grounded high-contrast OSRS dark-metal/crimson/bone/gold craft, and unmistakable flagship raid-drop character."*
- **Exact Fortis Native Review Card (`review-card.png`):** Approved concept + isolated hero-prop winner + native `arena_view.exe` all 4 in-room cameras (`behind`, `high`, `side`, `diag` via `fable_lair_camera_lines`) at `1x` with boss in situ directly beside real raid arenas (ToB / ToA / DT2 / Fortis), reporting honestly what is still weaker than real Jagex rooms.

## Optional local surface edits (0.10 development)

In a copy of walk-1 source, add one surface_edit per named explicit part. Run compose_room to a fresh directory. Use {"diagonal":true} for a thin, convex, level untextured quad with one pigment and faces 012,023. It refuses ties or a worse snapped result. For long strips use {"bands":4} on every adjacent band, integer corners, across edges 03 and 12. Check seams at both ends. For rectangular pavers use {"inset":11} in model units with four base corners from minimum x,y toward positive x then y, four corresponding inner top corners, top triangles 456,467 then rim triangles i,j,j+4 and i,j+4,i+4 around the perimeter. Inspect return contrast. Match the rim closer to the top if it draws a grid. Avoid fitted or textured surfaces.

For boardwalk set fasteners to the spacing in boards (1 by default, 0 omits, up to boards per tile). Check that the rhythm survives at distance. Set flat false for continuous planes. Retain crisp facets where they explain construction. A dark back may call for a small increase to module ambient. Check the lit side for lost colour and compare neighboring pieces. Stage both directions including the player, package, read per-piece audits, recheck collision and actions. Undo by reopening the original into a new directory. Names of generated boardwalk parts after skipped plugs may change. Do not combine sparse plugs with fit.keep.

For staggered paving set match_edges on the whole module to "inside". Every stone needs surface_edit inset, a common base elevation, integer rectangular base and a single pigment around the rim. This splits each long outer triangle at the neighbouring stone's corner. If identical modules abut without turning, use "repeat" for matching opposite boundaries too. It assumes a centered full rectangle in 128-unit tiles. Avoid fitting, overlap, multiple intervening corners or mixing layers. Inspect oblique views for exposed background and changed shading. Compare a fixed view before and after, including the player. Do not paper over gaps with a second plane.

Check edge_contacts on compose_room and inspect routes.json crossings. The strip between two playable tile centres can hide a rail even when both individual standing probes are clear. Inspect the named part and edge at travel height. These are geometry contacts, not collision or proof of a blocked client route. Test every exceptional route separately. On a boardwalk choose rails "both" (default), "none", "left" (negative local x) or "right" before rotation. At a jetty junction, leave the joining side open. Preserve external markers and recheck from the water side. Rail selection also removes the associated piles and under-rail. Do not combine custom rails with fit.keep.

## Lay a directional stone floor

Replace parts and match_edges together on a non-solid module. Example for size [2,1] using your own declared stone, chalk and clay pigments

    "courses":{"along":"x","bed":2,"rise":1,"inset":10,"rows":[
      {"name":"lip","width":40,"count":4,"tones":["clay"],"rim":"stone"},
      {"name":"lane","width":88,"count":4,"tones":["stone","chalk"],"rim":"stone"}]}

Rows progress from minimum y for x courses or minimum x for y courses. Widths sum to 128 per tile across the run. Count divides the length into stones. Names use unique ASCII letters (up to 20) with stone indices appended automatically. Tones cycle. Use similar counts on adjacent rows including first and last to keep at most one extra corner per joint. Every tile group repeats both borders. Check for unwanted interior bars. Keep the bedding below any cloth and the top clear of terrain. No fit, mixed parts or collision edits. Reopen the parent source to undo. Build to a new path, check oblique seams, action stop and return with the player, then recheck the package audits. A dark line crossing the path can read as a barrier.

For flush diamond inlays add "inlay":{"tone":"chalk","every":2,"offset":1} to one row. This replaces the caps of stones 1, 3 and so on, counting from zero. The interval cannot exceed the row count. Offset must be smaller than the interval. Use nearly square caps after inset (at least 16 units, aspect at most 2). Each mark costs eight extra triangles. Start sparse. Check the direction it suggests from both ends and retain a plain copy for comparison.

### Leave the route open

On the same module as courses, add `"join":{"edge":"lip","to":"deck","like":"lane"}` to carry lane colours through the lip where a placed, non-solid deck meets it. At [0,0,0] in the example, a one-tile deck at [0,-1,0] changes lip0 and lip1. The join follows both placements through moves and rotation. Check first_join and routes.json joins for the actual tiles and stones. A diagonal, gap or overlapping footprint cannot make a joint. This uses footprints and pigment names. Verify physical height, colour contrast and actual passage separately.

Use a first or last row without inlays and at least one stone per tile. By default the midpoint selects each whole stone, which can slightly overhang the opening. Add "fit":"exact" inside join to space the stones across each run of free contacts and trim to its actual ends. Check local_spans and the physical join from the opposite approach. Exact fit follows walkable footprints and solid placements. It does not measure surface height. Top colours use the same index in the donor cycle. Each distinct pattern may need another model and location ID. Keep numbered walk targets on an unsplit module. Remove join to undo. Compare both approaches, the untouched repeats and the next turn at player scale. A plain threshold can lose the landmark that identified the destination.
