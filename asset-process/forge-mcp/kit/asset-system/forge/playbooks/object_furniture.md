# Playbook: `object_furniture` — Scenery, Furniture & Endgame Props (Forge v8.0.0-frozen — Full Fable Goal v6 Method)

> Study the support, relief and corner transitions. Compare both states beside a functional peer and test the first click from outside the footprint.

---

## 1. End-to-End Fable Goal v6 Craft Procedure (`METHOD-OBJECTS.md` Sections 0–10)

### Native MCP route for hinged objects

Draw the moving parts in both positions before refining the surface. Keep the support, hinge and latch in the same place. View the underside of the raised lid. A solid dome can leave a flat slab facing the player. Build the wall around a cavity and test the two states from above. Reserve one rear camera to challenge the result after the front pass. At normal size record what a viewer would do before giving a name or displaying the action menu.

1. Use `render_native_fortis` with `model_bins=[]`, a fresh `out_dir` and an `object_study` array. Each entry has a unique `key`, actual `size` in tiles before rotation, optional `rotation` in quarter turns and either a cache `peer_id` or one local `model` path. Local models allow `ambient`, stored `contrast` and `scale` (128 by default). Use the same rotated footprint throughout a study. Keep peer lighting intact. For a second floor provide `object_center=[x,y]`. Background motion, shadows and nearby props can skew difference counts. Inspect the frames.
2. Use `build_cad_asset` with `domain_id=object_furniture`, `scale_tiles`, `hinged_spec` (JSON path) and a new directory as `out_bin`. Provide `reference_png` relative to that JSON, a named `palette` of [hue 0–63, saturation 0–7, lightness 0–127], `pivot` [depth, height], opening `angle` in degrees and `parts`. One tile is 128 units. Each part has a unique `name`, a boolean `flat`, a `group` of `base`, `lid` or `inside`, and a surface. Use `sections` of equal-sized ordered rings of [right, rear, up] with `paint` per band and optional two `caps` colours. Or use a `sweep` of [right, rear, up, radius A, radius B] with a guide `axis`, `sides` and `paint`. Only the lid rotates. Contents appear in the open state. Check joins visually as separate solids can intersect.
3. Render both outputs together with controls at focal 256 with a player, default four cameras, rotation zero and scale 128. Repeat for details at 640. For the interactive pair, supply `package_for_tsps` with `model_bins` in closed.bin, open.bin order, matching scale, lighting, two free consecutive model IDs starting at `base_model_id` and `object_pair` containing `study` (play study.json path), `closed` and `open` (study keys), and `loc_ids` (two unused IDs). Check both IDs against the actual target cache and local definitions. The fragment defines two alternate objects. It still needs a server interaction.
4. In a disposable client and server, capture approach, direct click, changed model and action, and return. Check that only one state exists, inspect which tiles the player occupies, record the exact file hashes and restore the test installation. A package receipt cannot establish successful clicks, art quality or owner acceptance.

### Join a fork, open a cutout and test the moving edge

For a carved bracket, tracery or two arms growing from one foot, draw the whole face in the plane of the reference. Place a shared row of points at the fork. Let each arm take a different edge of that row, leaving the space between arms empty. A broad field and a narrow sloping facet let the renderer describe the cut. Try a darker return if the reverse competes with the focal detail. Keep sweeps for round stock.

The following small hinge fixture exercises the file format. Replace the dimensions and design using your grounded concept. Save as `study.json` beside a local `guide.png`. From that directory call `build_cad_asset` with these arguments.

~~~json
{"domain_id":"object_furniture","hinged_spec":"study.json","out_bin":"trial","scale_tiles":"3x3","polygon_tier":"balanced","rev_era":"rev239_osrs","creativity":8}
~~~

~~~json
{
  "reference_png":"guide.png", "pivot":[40,48], "angle":72,
  "palette":{"body":[35,3,32],"cut":[35,4,20],"rim":[8,4,68]},
  "parts":[
    {"name":"support","group":"base","flat":false,
     "sections":[[[-56,-40,0],[56,-40,0],[56,40,0],[-56,40,0]],
                 [[-56,-40,48],[56,-40,48],[56,40,48],[-56,40,48]]],
     "paint":["body"]},
    {"name":"pierced leaf","group":"lid","flat":true,
     "carving":{"normal":"+z","plane":48,
       "points":[[-56,-40,6],[56,-40,6],[56,40,6],[-56,40,6],
                 [-32,-16,12],[32,-16,12],[32,16,12],[-32,16,12]],
       "cells":[[[0,1,5,4],"rim","cut","body"],[[1,2,6,5],"body","cut","body"],
                [[2,3,7,6],"body","cut","body"],[[3,0,4,7],"body","cut","body"]]}}
  ]
}
~~~

Use signed normal +x or -x for side work (u,v are rear,up), +y or -y for back or front (right,up), +z or -z for horizontal work (right,rear). The signed integer plane fixes the back coordinate on that axis. Each point is [u,v,positive thickness] in integer game units. To mirror a flank, negate both plane and normal. A cell gives zero-based perimeter indices, front, exposed edge and back palette names. Use 3 to 256 points and 1 to 512 convex triangles or quads in either winding. Quads split from first to third point. Use triangles to direct a crease across an uneven face. A shared edge has no internal wall. For a contrasting rim on just one edge, split its cell. Leave holes empty. Split both sides of a join at the same indices. Name separate solids separately. The builder checks the planar layout before posing. Inspect contact between solids, distortion after rounding, backing and moving clearance yourself.

Call `render_native_fortis` with the following arguments in the same directory. Use absolute local paths when the server works elsewhere.

~~~json
{"model_bins":[],"out_dir":"play","focal":256,"show_player":true,"object_study":[{"key":"trial-closed","size":[3,3],"model":"trial/closed.bin"},{"key":"trial-open","size":[3,3],"model":"trial/open.bin"}]}
~~~

Use keys `closed` and `open` or a common prefix ending in `-closed` and `-open`. Each camera returns `state_pairs` indexed by the closed key. Closed-only and open-only pixels measure the loss and gain of area against empty frames. Changed overlap measures colour change within shared area. Rise is the upward change of the topmost affected row. Check the actual images for shadow, obstruction, matching floor colour and pose. A stationary crest can hide a moving lid. These are advisory observations, with no aesthetic threshold. Clipping, mismatched local settings or empty-frame motion inside the pair box suppress the counts. Cache peers retain their own definitions, so verify that the IDs really form a pair. Keep the play study intact for packaging. Repeat with a fresh destination and views ["reverse"] for a withheld angle.


### Step 0 — Setup & Drawing Objects (`loc` / `floc`, Never Packed Caches!)
- Run `forge_doctor`, `get_agent_bootstrap("object_furniture")`, and `forge_get_playbook("object_furniture")`.
- Use `arena_view.exe` with `loc` (real cache ID) and `floc PATH.loc` (text definition: `model=our.bin`, `size=`, `scale=`, `ambient=`, `contrast=`, `recolor=`) — **zero 70 MB cache copies**.
- Camera orbits around the stationary object with a player figure `1.5` tiles west for scale (`FORTIS_FOUR_YAWS_OSRS` / front 3/4 `256`, side `512`, rear 3/4 `1280` at pitch `150`, top-down `256` at pitch `400`; `1x` play size `focal 256` on `512×334` above enlarged `focal 640`).
- **Check real object fronts:** Some real objects face west at rotation 0 (e.g., Varlamore chests `55235`, `50938`). Never run two renders concurrently on the same shared frame file (`RUN_TAG` per parallel job).

### Step 1 — Measure the Exact Real Class First (`METHOD-OBJECTS.md` Sections 1 & 10)
- **Never generalize numbers across object classes (`Section 10.1`):** Chest numbers do NOT carry to braziers or altars. Study **`8+` modern (CoX/ToB/ToA/Varlamore/DT2, IDs `> 28,000`) real objects of the exact same function** (names lie — visually scout candidates before picking!).
- Measure footprint, height in player-heights (`~190 u`), triangles, flat-face share, shells, welded share, fold distribution (`< 10°`, `> 40°`), value groups, and definition light (`ambient`, `contrast`).
- **Class-specific measured rules (`object-01` & `object-02`):**
  1. **Play-size readability:** A `3×3` prop is `~1` player-height tall and `90–120 px` wide at `1x`. **ONE bright unmistakable shape** must carry the read (gold hoops, white-and-gold crest, lit crystal, warm waving flame). Dark props read as holes on the floor!
  2. **Silhouette device leaves the box:** Hoops, sculpted claws, framing pillars, bat wings, or crests break the box cleanly — plain boxes are forgettable.
  3. **Hard-cut architectural objects (chests, plinths, coffers, altars):** **`36–54%` flat-shaded faces**, assembled pieces (`1–105` shells), big crisp planes (`34–67%` of edges `< 10°`), budget `338–4,053` tris (prestige `950–2,500`), width `200–320 u`, height `0.8–1.5` player-heights.
  4. **Organic / fire objects (braziers, torches, shrines):** **`0%` flat-shaded faces** (9 of 11 real braziers are smooth), with **translucent fire geometry (`40–530` faces, alpha `75–96`)** rendered translucent even in blockouts so fire never reads as a solid cone.
  5. **Two value groups of very different lightness:** Prestige gold painted bright (`L 56–80`, `S 4–6`); prestige chests carry mean painted `L 57–67`.

### Step 2 — Blockout Tournament & Real-Peer Confirmation (`Sections 2 & 3`)
1. Author **`6–9` structurally distinct blockouts** (`150–500` tris each; flat-shaded for hard objects; translucent fire on braziers) at true game scale. Fix kit bugs (floating eyes, flat card wings) before judging; decide any odd-count bye rule before Round 1 (`Section 10.8`).
2. Run a 3-round blind pairwise Swiss tournament (`Tourney`, 4 fresh judges per single-view pair = 2 per order; limit live subagent concurrency cleanly).
3. **Confirm top `2` against `3` real objects of the same function** in `5`-colour flat mode at equal height.
4. Ask what the object does before describing it. If ornament obscures its function, rework the main volume first. For a coffer keep the opening, lid and hinges readable between the flanking motifs.

### Step 3 — Palette Against Real Peers on BOTH Target Floor AND Neutral Grey Floor (`Sections 4, 8, 9, 10`)
- Test **`6` palettes** on the frozen re-blocked design directly against **`2+` real peers in full colour** on BOTH the **target room floor** AND a **neutral grey cutout floor (`OBJ_FLOOR=grey`)** (`Section 10.2`: green fire went `3–1` on sand and `1–3` on grey; bone horns blended into sand!).
- **Fire MUST read as fire (`Section 10.7`):** Warm orange/red with wavy tongues holds up; violet, green, cyan, or flat yellow rigid cones read as crystal shards!
- **For reward chests:** Consider an **open/looted hero state with heaped gold** (`Section 9.3`: the two real chests that held `object-01` level were the open ones!).

### Step 4 — Concept Confirmation & Crisp Closed Blender CAD Build (`Sections 5 & 6`)
- Generate `3` structural concept variants (`<= 5` attached refs: `2` blockout views + `3` real peers, solid `#6a6f76` ground, matte angular vertex-colour style). For hard objects, concepts mainly confirm proportions and finish — keep the tested stance.
- **Spend triangles on authentic real-object finish BEFORE extra devices (`Section 8` & `9.4`):** Planks, studs, chamfers, keyholes, proud frames, stepped trim lines (`object-01` had `51%` edges `> 40°` vs real `24–45%` because its pieces were too boxy).
- **Organic ornaments on objects (talons, claws, flames):** Place loft rings by **ARC LENGTH** along cubic curves (raw Bezier parameter bunches rings at bends), use keeled unequal sections, and mark joints with a short dark neck + width step.
- Bake kept parameter overrides cleanly into `P` and verify deterministic builds (`0` open edges, `0` non-manifold edges, `0` degenerates, `<= 4,500` tris, `<= 60,000 B SAFE`).

### Step 5 — Look-and-Fix Rounds (`>= 8` Rounds) & Honest Final Table (`Sections 6–10`)
- Log **`r01..r08+`** (`MINIMUM_ROUNDS_BY_DOMAIN["object_furniture"] = 8`) via `forge_record_round` with rotated real peers (ToB, Gauntlet, Varlamore), `"3 worst visible problems"`, before/after sheets (`ba.png`), and Pitfall P9 reversal checks (stop when judges oscillate on value/band width; after first complete build fix defects only).
- **Honest equal-size reporting (`Section 8`, `9.2`, `10.3`, `10.4`):** Equal height is NOT equal area — wide low designs still draw several times larger than slim ones. Report width alongside height, judge at equal size as well as real size, and discount pure contrast/novelty sweeps ("dark-and-gold vs ordinary") in favour of losses/splits.

---

## 2. Strict Gates & v7.5–v8.0 Guards (Zero Regressions)

- **Hard Ban (`object-01` Claw-Gripped Raid Centerpiece Standard):** **STRICTLY BAN plain generic brown wooden chests** or boxy unframed crates! Require: (1) **stepped stone/obsidian plinth**, (2) **dramatic framing pillars / sculpted claws / arches** breaking the silhouette, (3) **ornate centerpiece** with planks, bevels, bands, studs, and keyhole, (4) **high-contrast focal gem / device** readable at `1x`.
- **Flat-Face Gate Alignment:** `domains/object_furniture.json` allows `flat_face_range: [0.36, 0.54]` for architectural/hard-cut props (`0%` for smooth organic/fire props).
- **Pre-build Tournament & Process Discipline:** `forge_record_blockout_tournament` (`>= 6` distinct blockouts BEFORE `r01`) + `r01..r08+` via `forge_record_round` + `forge_record_blind_panel` (**Pitfall P14** anti-fooling rubric: *"Do NOT be fooled by bright pastel/neon colours or taller silhouette alone. Penalize plain single-shape hooks on sticks, flat donor recolours with pasted triangles, stiff T-pose mannequins, generic brown chests, and cartoon palettes. Reward sculpted 3D multi-part relief depth, grounded high-contrast OSRS dark-metal/crimson/bone/gold craft, and unmistakable flagship raid-drop character."*).
- **Exact Fortis Native Review Card (`review-card.png`):** Concept + native `arena_view.exe` 4 views (`FORTIS_FOUR_YAWS_OSRS`) at `1x` play size (with player scale figure) AND enlarged beside real same-function peers + `36×32` icon (`outline=1`, `shadow=0x302020`). Package `tsps-pack/` (`<= 60,000 B SAFE`, `SHA256SUMS.txt`).
