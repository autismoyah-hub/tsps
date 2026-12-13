# Linked classic effects

Use moving peers of the same job, era and apparent scale. Keep the chosen original reference beside each native study and show it in the reveal. A good still can hide an unplayable sequence. Compare the origin, warning, flight, contact and clearance at normal speed before scrubbing. The owner alone judges the work.

## Locate the layer that costs readability

Start with the scene below. Give it a real local actor, sequence, location and camera. Use peer IDs for research, then compile a new kit. Use a fresh output directory for every call. Example arguments for `render_native_effects` after compilation, with paths relative to the server working directory:

```json
{"cache_dir":"cache","scene_file":"scene.json","effects_file":"build/effects.json","out_dir":"study-a"}
```

Add `"inspect_roles":["impact","residue"]` at the **top level of the scene file**. List distinct event names. For a short interval include both sides of each transition and a late clean frame. An empty list preserves ordinary rendering. Each inspection adds two control runs and one run per listed event. Start with a few suspect cycles.

* Compare the original with `clean/` (no effects), `empty/` (also no player) and `without_<role>/` (one event removed) at the same cycle. Camera, actor and animation time stay fixed. `clarity.json` keeps control commands, PNG digests, measurements and suggested edits. `study.json` keeps the main digests and summary.
* Inspect the peak cycle for each region. The mask is the difference between clean and empty **at that cycle**. The upper gap is the six-pixel neighbourhood outside the player around the upper 44% of its projected height. A change exceeds 12 levels on any RGB channel. Shadows, sorting and translucency count. Inspect clipped players and small masks visually.
* `restored_px` counts changed pixels that return within tolerance of clean when that role is removed. A high number suggests which layer to edit. Counts can overlap or miss jointly obscured pixels. A large upper gap change with little upper-body change can mean a bright pillar *behind* the face. Test a shorter high hold. If only the lower area suffers, test a narrower foot or a later spread. Preserve the delivery checks below. These measurements carry no art thresholds.
* `first_delta` and `last_delta` bound **observed** differences against the corresponding omission. Sample every cycle at a suspected gap. Inspect the last attached and first free centre against the scaled actor. Check floor lift if a warning never appears. Keep identical camera, timing and lighting for each single edit. Repeat on opposing and withheld angles and a contrasting floor. If a failure recurs twice, reconstruct that part.

## Test a stationary and a departing player

The arena player stays stationary. For motion, collect a client probe from before registration through removal. Use the actual locked tile and event offsets in the scene. Verify IDs and mounted bytes separately. From the Forge import root the offline reader accepts a JSON array or an object with a `log` array:

```python
from asset_forge.effect_timing import inspect_effect_trace
report = inspect_effect_trace("times.json", "scene.json", "build/effects.json", "leave")
```

Each row needs monotonic client `cycle` and `ms`, arrays `spots` and `flight`, and controlled `track` with integer `id` and fine `x,y` (128 per tile) for movement. Preserve repeated cycles. An example row showing a queued tile graphic:

```json
{"cycle":140,"ms":804.1,"track":{"id":1,"x":1344,"y":1344},"spots":[[53003,190,null,720,null,null,10,10]],"flight":[[53001,140,189,1344,1600,0,0,true,1344,1344]]}
```

Spot fields are graphic ID, scheduled cycle, start timestamp in the same ms clock or null until started, duration, end timestamp, sound index, tile X and Y (null for attached). Flight fields are ID, scheduled start and end cycles, current XYZ, frame, moving boolean and target fine XY. Extra trailing fields are ignored. Use all five compiled roles. Keep queued instances in the sample during flight. Where several casts exist, specify the absolute `launch_cycle` and separate overlapping logs if role matching is ambiguous.

Run once with intent `still` and again with `leave`. Confirm the warning starts before the scheduled impact and movement begins while the mark is active. Compare the last inside and first outside samples, then the samples immediately before and at or after scheduled contact. Check both timestamps against the original screenshots or video. A crossing bracket spanning contact cannot establish an early exit. A later return can undo an earlier exit. Record camera and screenshot time bounds separately. A destination, camera pan or queued instance cannot establish player motion, actual visibility, damage or a human reaction. Keep the concept, matched controls, original failures and restoration receipt with private evidence.


## Reference format and scene

Use `compile_native_effects(spec_file, out_dir)` for authored geometry and absolute keys. Use `render_native_effects(cache_dir, scene_file, out_dir, effects_file)` to inspect the same files alongside an animated actor. Both destinations must be new. Keep the reference next to the work. The cache must already contain the actor and its sequence. The renderer comes from the configured arena executable.

Measure travel, arrival and floor graphics independently. Build contrasting linked blockouts, choose one against moving references and make a fresh concept. For a charge on a moving part, sample that part in actor space after applying the actor's runtime scale. Check the last attached position against the first free position. Preserve an opening around the player by varying opposing heights and reach. Inspect a full quarter turn and hold a third angle back. Repeat on contrasting floors. A broad flourish can imply more affected tiles than the actual mark.

The following Python writes a small **format fixture**. Supply a real PNG first. Replace the fixture geometry and timing with original surfaces and keys for each role. Select five free consecutive IDs in each namespace on the target host.

```python
import json
from pathlib import Path

roles = ("charge", "travel", "warning", "impact", "residue")
part = dict(name="point", vertices=[[0,0,0],[12,0,0],[0,16,0],[0,0,7]],
            faces=[[a,b,c,23719,23,0] for a,b,c in
                   [(0,1,2),(1,0,3),(0,2,3),(2,1,3)]],
            keys=[[128,128,128,0,0,0,0,0,0,0],
                  [64,128,128,0,-17,0,0,-40,5,20]])
spec = dict(name="orbit", polygon_tier="balanced", scale_tiles="1x1", creativity=9,
            model_id=1000200, sequence_id=52000, graphic_id=53000, map_id=30011,
            reference_png="reference.png",
            stages={k:dict(pieces=[part], lengths=[2,3], scale=[104,97],
                           ambient=24, contrast=30) for k in roles})
Path("spec.json").write_text(json.dumps(spec))
```

Use integer native coordinates with Y down. Faces contain three indices, packed HSL, transparency and flat flag. Each piece has its own vertex and face labels. Check closed winding. A key contains XYZ scale (128 is unity), XYZ rotation (256 is one turn), XYZ translation and alpha change in eighths of a 0–255 range. A pivot defaults to the origin. One key per duration, 2–240 frames, at most 400 client cycles and 255 transform slots per stage. Travel loops. The compiler checks the triangle ceiling, records profile inputs and cannot infer the desired design from a creativity value.

Example scene for a longer authored sequence. Substitute the real local NPC and sequence IDs, measured source and floor heights, and actual target tile. Camera yaw uses 16384 units per turn. Actor facing uses 2048. Time is in 20 ms cycles. A stationary player provides a scale reference.

```json
{
  "npc": 8, "sequence": 9, "size": 5, "anchor": [1823,3110], "facing": 0,
  "player": [1825,3106], "tile": [1825,3106],
  "viewport": [512,334], "focal": 392, "camera": [3072,1190,770,195],
  "ticks": [0,1,3,30,39,40,41,63,89,90,98,104,128,170,180],
  "events": {
    "charge": {"start":0,"height":0},
    "travel": {"start":40,"end":89,"heights":[476,12],"slope":4,"offset":0},
    "warning": {"start":30,"height":10},
    "impact": {"start":90,"height":6},
    "residue": {"start":98,"height":10}
  }
}
```

Use the generated `effects.json` as `effects_file`. Add an integer `peer` graphic ID to any event to use the native peer. Omit the manifest if all events use peers. An empty events object gives a matched empty baseline. Compare the same roles first. Preserve authored scale and use separate native scale variants for matching occupied pixels at explicitly named cycles. A sampled peak or one normalized still says little about total duration.

The fragment and `assets/` require a TSPS host that loads custom frame maps. Confirm ID availability with the real loader and measure actual content packets. The fragment registers artwork only. The host must trigger events separately. Verify the client’s units, flight deadlines, player position and clearance. Compare a stationary trial and a player leaving the marked tile. Keep default camera failures. A screenshot bracket is an interval and might cover several simulation cycles. Distinguish drawing a mark, applying gameplay and the owner's perception.

## Historical controls and delivery checks

The earlier experiments below describe particular briefs and internal comparisons. Treat style, hue, geometry, timing and counts as hypotheses to test against current peers. Keep existing validation, review and delivery gates. A reviewer preference or a helper result cannot grant owner acceptance. Use the labelled classic compiler above to ship playable graphics. A series of loose still models is insufficient.

## 1. End-to-End Fable Goal v6 Craft Procedure (`METHOD-VFX.md` Sections 1–8)

### Step 0 — Setup, Format Truth & Bundled Executable Toolkit
- Run `forge_doctor`, `get_agent_bootstrap("vfx_spotanim")`, and `forge_get_playbook("vfx_spotanim")`.
- Import the bundled executable VFX toolkit:
  ```python
  from asset_forge.fable_craft.vfx_kit import (
      DEFAULT_VFX_RAMP, VFX_STAGES,
      build_post_peak_breakup_frames, build_five_stage_vfx_kit, verify_vfx_motion_breakup,
  )
  from asset_forge.fable_craft.look_and_fix import LookAndFixSession
  ```
- **Why static multi-model dumps CANNOT PLAY (`Section 1`):** The rev-239 client immediately removes any SpotAnim with no sequence, and TSPS sampled per-vertex animation applies to NPCs ONLY (never graphics!).
- **Exact rev-239 / TSPS Graphic Format (`Sections 2 & 3`):**
  - **One mesh per effect:** every part carries a **vertex label** (moved/scaled/turned) AND a **face label** (faded by alpha), per-face alpha, smooth-shaded by default (`45–70%` opaque core `alpha=0` + `30–55%` translucent outer shell `alpha 70–210`, `400–3,200` tris, `7–11 KB` model).
  - **One dedicated classic FrameMap** (Archive 1, TSPS custom IDs `30000–65535`) + **one classic Sequence** (IDs `50000–65534`, `2–9 KB`, scale/turn/move/alpha channels; `GfxCache.applyFrame` honours classic transforms AND alpha fades!) + SpotAnim `.def`.
  - Render directly from files via `arena_view.exe` (`fproj SRC DST H0 H1 START END SLOPE OFFSET`, `faspot p1 DEF H START`, `fspot DEF X Y H START`) — no cache pack needed for the effect itself (only pack a temporary cache if placing a custom boss NPC in the arena, and delete it afterwards).
  - **Lair floor height offset (`Section 2`):** Object-built lair floors (`lair-04`) sit `12–22 u` above ground `y = 0` — lift tile hazards/impacts with the tile-graphic height or they vanish beneath the floor!

### Step 1 — Study Real Boss Attack Effects (`Section 4.1`)
- Render and measure **`8+` real boss effects per job** (projectile, impact, ground hazard) across `8` evenly spaced moments at `1x` gameplay scale (Leviathan spiky orb + fine spark scatter, Verzik acid bomb closing ring -> burst, Yama rising flame column).

### Step 2 — Full-Set Blockout Tournament Including Standing Best (`Sections 4.2, 7, 8`)
1. Author **`6+` complete SET blockout ideas** (charge + projectile + warning + impact + spreading hazard shown together as a `12`-frame progression row at `1x` gameplay scale).
2. **Include the standing best set** as an extra entrant in the tournament (`Section 8`) so a weak winner is caught before full build!
3. **One-hue cohesion & threat hue testing (`Sections 7 & 8`):**
   - One-family sets (`4–5` wide lightness steps, `min_delta_L >= 14`) win as cohesive; 3-family sets lose `0–5` ("colours clash").
   - **Test hue meaning (danger vs loot):** Bright gold reads as "decorative / loot / harmless crown" and lost every impact & hazard pair to cyan ice on oxblood! Keep gold strictly for trim/accents and use high-contrast threat hues (venom green, ice cyan on oxblood, abyssal crimson/violet).
   - Avoid dark navy/charcoal effects that vanish against dark floors.
4. Run balanced `o1`/`o2` blind judging (4 judges/pair, `>= 3/4` with both orders = win; position bias varies by round — always both orders; keep verbatim reasons beside votes because judges occasionally flip a letter!).

### Step 3 — Build the Complete 5-Stage Sequenced Attack Kit (`Sections 2, 5, 7, 8`)
1. **Launch from the boss's actual weapon/limb strike point (`Section 7`):** Track the strike part's vertices through the boss's attack clip (times `scale / 128`) and set `fproj` start height and `OFFSET` to that exact point (e.g., `470` up, `380` forward) — NEVER from NPC centre! A **charge spot (`faspot n1`)** can follow the exact track via a move channel keyed every `2` cycles.
2. **Projectile (`fproj`):** Nose at `-z`, centred at origin, looping sequence (`loop_frames = frames`). Give real presence (**`0.8–0.9` player-width orb/ring mass** with a sharp leading spike forward and short trailing tongues — `Section 8` beat `vfx-02` `4–0` and beat the maelstrom `3–1` in motion!).
3. **Warning ring (`fspot` on target tile):** Dark, low contrast stain with a crisp contrasting rim (`~14` cycles closing) that telegraphs danger cleanly without competing with the boss in the room (`Section 8`). **Hide rising forms by alpha during warning** — never flatten them with `xz > 128` or they lie flat as an ugly floor star (`Section 8`).
4. **Impact eruption (`fspot` / `faspot` on player) — MANDATORY BUILD-UP, PAYOFF & POST-PEAK BREAKUP (`Sections 5 & 7`):**
   - **Never make a chunky shell that simply swells and shrinks!**
   - Proven winning choreography (beat all 8 real impacts `8–0` and maelstrom `4–0` in motion): closing warning ring (`14` cycles) -> fast `5`-cycle burst with overshoot (`y` scale `150 -> 128`) -> brief hold -> **dramatic multi-piece post-peak breakup & dispersion (`>= 8` fine rising/outward glowing embers, droplets, or shards fading cleanly by alpha while roots sink)**.
   - **Leave the player visible** — solid cocoons or geysers that hide the player lose (`Section 7`).
   - **Curve-swept blades (`Section 8`):** Squash swept blades across the curve's normal so they never turn paper-thin side-on!
5. **Spreading Ground Hazard (`fspot` on tile):** Whole lifetime encoded in one sequence (client removes on first wrap), irregular lobed outline, lifted clear of object-built lair floors (`+12..22 u`).
6. Run **`verify_vfx_motion_breakup(...)`** (`>= 8` breakup fragments AND longest identical consecutive post-peak outline `<= 2` cycles) BEFORE exporting!

### Step 4 — Look-and-Fix Rounds (`>= 6` Rounds), Equal-Size & Still Controls (`Sections 4, 5, 7, 8`)
- Log **`r01..r06+`** (`MINIMUM_ROUNDS_BY_DOMAIN["vfx_spotanim"] = 6`) via `forge_record_round` with fresh-context `"3 worst visible problems vs real peer"`, before/after strips, and Pitfall P9 checks.
- **Run BOTH equal-size AND still controls (`Sections 5, 7, 8`):**
  - Scale candidate effects so their largest on-screen pixel area equals the **median of real peers' largest areas** for EVERY job (projectiles, impacts, hazards) so wins aren't just oversized pools!
  - Run a **still-frame control** alongside moving strips (a strong moving impact can still read as a "jumbled spike clump" in a single still frame).

---

## 2. Strict Gates & v7.5–v8.0 Guards (Zero Regressions)

- **Hard Standard (`vfx-01` Venom Attack Live Arena Breakup):** Require 5-stage sequenced kit (`charge -> projectile -> warning -> impact post-peak breakup -> spreading ground hazard`), `verify_vfx_motion_breakup` PASS (`>= 8` fragments, consecutive identical post-peak outline `<= 2` cycles), `<= 60,000 B SAFE` packet, live in-arena native playback.
- **Mandatory Blind Judge Anti-Fooling Rubric (`Pitfall P14`):** *"Do NOT be fooled by bright pastel/neon colours or taller silhouette alone. Penalize plain single-shape hooks on sticks, flat donor recolours with pasted triangles, stiff T-pose mannequins, generic brown chests, and cartoon palettes. Reward sculpted 3D multi-part relief depth, grounded high-contrast OSRS dark-metal/crimson/bone/gold craft, and unmistakable flagship raid-drop character."*
- **Exact Output Deliverables:** Save **`review-card.png`** (`8–12` moment progression strips beside real peer + live arena boss/player context) AND animated **`encounter.webp`** / **`native-motion.webp`** (plus `1x` MP4 video) alongside the TSPS single-mesh + FrameMap + Sequence pack (`<= 60,000 B SAFE`).
