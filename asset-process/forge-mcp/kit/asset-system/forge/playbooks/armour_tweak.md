# Playbook: `armour_tweak` — Player Armour Sets M+F+Ground (Forge v8.1.0-frozen — Full Fable Goal v6 Method)

For intentional trim, supply `armour_trim` as triples of ornament, joint and supporting part. For example use `{"armour_seams":[["body/band","glove+"],["body/sleeve","glove+"]],"armour_trim":[["body/band","glove+","body/sleeve"]]}` with the armour study. A band may float above its sleeve by design. Inspect the declared support, both fits and the downstream joint before proposing a change. The tool retains raw measurements even for deliberate separations.


> Trace the donor base in both fits. Compare the identity of the whole outfit, motion, loose trim, and continuity at each supported joint.

---

## Native outfit comparisons and original construction

Keep the donor-fit route below as the benchmark. For a new silhouette that requires entirely new surfaces, the following experimental route preserves measured animation labels and the item pose. It has no owner verdict. Use the same viewing and packaging steps on both methods.

1. Run the setup below. Configure local `OSRS_CACHE_239`, `OSRS_W1B_LAB_EXE` and `OSRS_RESEARCH_ITEMS_EXE`. Call `render_w1b_studio` with `armour_study=true`, `detail=true`, an empty `model_bin`, `armour_peer=[helm_id,body_id,legs_id]` and a new `out_dir`. Inspect both fits. Give same-function peers to the approved concept step. Draw original front and rear views. Record the most important opening and the angle where it is likely to vanish.
2. For the experimental route, call `build_cad_asset` with `domain_id="armour_tweak"`, `armour_spec` pointing to a local JSON file and `out_bin` naming a new directory. Use revision 239 and 1x1. The JSON contains `reference_png`, a named packed-HSL component `palette`, and `fit` keyed by `helm`, `body` and `legs`, each with private `male`, `female` and `inventory` paths relative to the JSON. Top-level `male` and `female` each map the three slots to lists of independently authored parts. Each part needs a unique `name`, a `priority` from 0 to 11 and a valid `skin`. For cloth, give matching rings of (x, depth, height) points in `sections`, one `paint` role or list of edge roles between adjacent rings and one skin label or list of vertex labels per ring. For rigid relief use the surface compiler with a single skin label. Optional `ground_palette` overrides require distinct source colours.
3. Read `build.json`. Resolve `conflicting_joints` after rounding across every worn slot. Two knees can share one point in the idle pose and move apart in the run. Closed edges cannot detect this. Verify both fits through the actual sequences with the pose procedure below. Inspect the worst stretch and contact frames at 1× against the same peer and review matching frame numbers before attributing improvement.
4. Use `render_w1b_studio` again with the output directory as `model_bin`, omit `armour_peer` and request detail. Inspect all 38 views, including head-on, both profiles and the opposite diagonal. Use `render_native_item_icon` with `exact_model=true` on each ground file. Save the returned JSON and 36×32 PNG. Check bank contrast and dropped colour independently. Change only one lighting or paint variable per comparison.
5. For `package_for_tsps`, order `model_bins` by helm, body and legs, each male, female then ground. Supply `armour_set` with `study` pointing to the resulting study.json and the three slot names each holding `name`, `item_id`, `base_item_id`, `icon_receipt`, and `icon_png`. Verify the three registrations and all nine deployed files. Retain failed audits. Equip, move, drop and recover each item in scratch TSPS. Check unobstructed views on light and dark ground, verify state and restore scratch. Only a saved owner judgment can accept the art.

### Inspect apparent separation as well as intersections

Use the optional seam study for the surfaces intended to touch. Keep a starter's bare arm, an open hood or a floating ornament when the reference calls for it. Choose the connecting layer under a decorative band. A new silhouette still needs its own front, profile and back. Hold the role and other equipment constant in each comparison.

Keep the viewer in OSRS_W1B_LAB_EXE. If it cannot return poses, set OSRS_W1B_TRACK_LABS to a trusted absolute executable path in the host environment and restart Forge. Verify the tracking receipt for both fits. An empty set of seam pairs requests a visual control only.

With a tracking-capable native lab, call `render_w1b_studio` on a build with its original `build.json` and six fitted files. Replace these example part names with exact names shared by both fits. Use fresh directories for every call.

```json
{"armour_study":true,"model_bin":"build","out_dir":"joins","armour_seams":[["body/lining","glove+"],["body/sleeve","body/lining"],["legs/gaiter","boot-"]]}
```

Each pair starts at the part to edit. Use `slot/part` names or the neutral kit's `glove`, `cuff`, `hand` and `boot` suffixed by the sign of bind X. Mirror the checks on the other side. A glove target also checks whether the hand touches the named part directly or through the cuff. The kit uses 7462 and 11836. For a matched visual control use `"armour_seams":[]` on a fitted directory or with an empty model_bin and armour_peer. Omit armour_seams entirely for the separate packaging study.

1. Read `seams.json` and open the worst card for each join and any downstream peak. Each card is front and both profiles at 1x. Find the identical zero-based row in the peer and revision strips `<fit>-<sequence>-<yaw>.png` (150 pixels per row). Check the previous and following frames in both fits. Per-fit JSON retains all timings, contacts, edge flags and pixel components.
2. A positive gap measures the minimum surface distance in game units. Touching, crossing or a tiny bridge can hide a larger opening. An enclosed layer may have positive clearance. Treat the numbers as leads. Check the visible gap, other overlapping layers and silhouette before editing. An isolated hand uses only the selected source and two glove pieces.
3. Find the reported snapped triangle in the original part (x, depth, height). Test tapering that rim along the trial unit direction by roughly the gap, then resnap and rebuild. The direction inverts an approximate rigid motion of the nearest skin. Inspect joint_rms, mixed labels and offsets before using it. A poorly constrained joint can omit the direction. Compare the same frames with labels frozen, then test any label change separately. If contact returns but the hand still floats, try an inner lining. Keep failed variants and inspect for exposed lining or penetration.

An arm can appear disconnected while the mesh is closed. In the native study, inspect `visible_regions` on full-body frames. Each record covers one eight-connected group of foreground pixels. Inspect both wrists, the neck and the hem. A floating ornament may be intentional. A background-coloured facet can split a region. The count has no acceptance threshold.

For a suspicious join, check contact with the expected neighbouring piece through the entire sequence. A cuff can intersect the glove while the hand still separates farther down. Render the same gesture from the opposite side with the same accessories on a peer. Compare a change to the cuff taper alone with a change to the shoulder labels alone. Additional shoulder vertices can move a joint origin. Check for exposed lining and clipping when the arm swings back. Preserve the views in which an attempted fix failed.

## 1. End-to-End Fable Goal v6 Craft Procedure (Verbatim Method Mapped to `asset_forge.fable_craft`)

Every player armour set follows the exact Fable Goal v6 sequence from `METHOD-WEARABLES.md`, `armour-01/STUDY.md`, and `armour-01/build/rounds.md`:

### Step 0 — Setup & Environment
- Run `forge_doctor`, `get_agent_bootstrap("armour_tweak")`, and `forge_get_playbook("armour_tweak")`.
- Import the complete portable `armour-01` executable toolkit (zero hardcoded paths; auto-discovers `w1b_lab.exe`, `research_items.exe`, and `osrs-cache-239`):
  ```python
  from asset_forge.fable_craft.armour_kit import (
      BARE_HEAD_RINGS, Piece, Design, PosedClearanceSolver,
      build_fitted_helm_shell, apply_female_helm_fit,
      build_swept_tapered_horns, build_layered_pauldron_ribs,
      build_faceted_chest_medallion, audit_armour_helm_taper_and_polish,
      diagnose_plate_hits, layout_donor_inventory_model, make_neutral_steel_bin,
      relief, horn, prism, blade, blob, sheet, arcpts, claw, mir, female_warp,
      check_bare_head_standoff, check_shave_no_new_open_edges, check_neck_collar_coverage,
      audit_armour_endgame_contrast, audit_armour_chunky_silhouette, compose_armour_review_sheets,
  )
  from asset_forge.fable_craft.look_and_fix import LookAndFixSession
  from asset_forge.fable_craft.boss_kit import audit_osrs_palette_groundedness
  ```
- **Every figure wears the SAME neutral gloves and boots** (Barrows gloves, Bandos boots) during study, blockouts, tournaments, and comparisons so accessories never hijack the read.
- **Female `jaw=0` invariant:** On `gender=1` (female) `w1b_lab.exe` shots, `jaw=0` is enforced automatically in `armour_kit._w1b_shot` so open-face hoods/helms never sprout a female goatee.
- Standard review sequences: **stand `808`**, **walk `819`**, **run `824`**, **slash `390`**.

### Step 1 — Study Real Endgame Sets Worn (`armour-01/STUDY.md`)
Render and inspect real rev-239 endgame sets worn on Male AND Female figures (enlarged front, 3/4, side, rear, helm close-up, plus true `1x` game size `~95 px` tall in 4 views + walk/run/slash):
- **Torva:** Dark steel inverted-triangle mass; layered pauldrons rising to points at outer shoulder, cinched waist, pointed tasset. Helm: narrow closed shell, dark T-slot with purple eye glints, 3 short fins rising `5–9 u` above crown. Pale grey edge lines draw chevrons converging on the purple chest diamond. Rear near-black and calm.
- **Sanguine Torva:** Same shell with more teeth (`404 / 1,112 / 452` tris), black with red edge lines; at `1x` reads as dark figure with red collar and belt.
- **Oathplate:** Dusky red-brown mass with small back-swept spikes; visor of converging ridges + ONE tall off-centre curling plume; black under-suit at chest sides/thighs; least divided set.
- **Justiciar:** Pale steel plate, gold edge lines, blue cloth block (collar, tabard to knee, skirt behind). Flat-topped barrel helm with gold 5-point crown and star nasal, black eye slots. Tabard gives lower-body mass from every side.
- **Masori (f):** Gold collar-wings beside head, banded gold torso, black cloth skirt on one hip, jackal mask with dark face, red eyes, gold cowl with two ear points.
- **Ancestral:** Hat IS the set (`67 u` brim, `73 u` bent cone); pale grey robe, blue sash/skirt panel, gold cuffs, calm body.
- **Virtus:** Black hood with pale horned mask (two tall prongs), upturned purple-edged mantle shoulders, floor-length black robe with red centre panel (tall dark flared cone with pale face).
- **Inquisitor's:** Plain dark great helm with notched crown, red cloth under dark plates, leather cuirass, long red skirt.
- **Bandos + Neitiznot faceguard / Serpentine helm:** Faceguard has steel skull-cap, gold nasal/brow, two pale wings swept UP and BACK (reads in 3/4 and side). Serpentine is a creature-head hood, not a pot.

#### Measured Real Endgame Budget Table (`armour-01/STUDY.md`)
| Set | Helm tris | Body tris | Legs tris | Colours (h/b/l) | Notes |
|---|---:|---:|---:|---|---|
| Torva | 214 | 636 | 308 | 10 / 18 / 11 | Priorities: helm 6 (visor 5), body 3, arms 10, legs 1 |
| Sanguine Torva | 404 | 1,112 | 452 | 9 / 13 / 9 | Darker black + red edge lines |
| Oathplate | 374 | 736 | 652 | 10 / 14 / 10 | Converging visor ridges + tall plume |
| Justiciar | 292 | 626 | 468 | 9 / 15 / 16 | Legs: skirt priority 2 over legs priority 1 |
| Masori (f) | 402 | 814 | 750 | 27 / 24 / 15 | 3 families + bare skin |
| Ancestral | 331 | 414 | 381 | 13 / 13 / 9 | Hat priorities 6, 8, 9 |
| Virtus | 176 | 336 | 232 | 13 / 12 / 8 | Tall dark robe + pale mask |
| Inquisitor's | 288 | 600 | 444 | 8 / 9 / 11 | Quietest endgame set |
| Neitiznot faceguard / Serpentine | 377 / 295 | — | — | 12 / 23 | Swept back wings / creature hood |
| Bandos | — | 838 | 148 | 18 / 7 | Asymmetric spiked left pauldron |

- **Target Budget Taken From Peers:** Helm **`300–420` tris**, Body **`650–1,100` tris**, Legs **`350–750` tris**; **`10–24` colours per piece**; **`~0` flat-shaded faces** (0 on most real pieces; Justiciar 8–9, Masori 10, Inquisitor 24). Real pieces have `4–146` open seam-ring edges — enforce **`0` open edges strictly on newly added plates**.

#### 16 Inferred Craft Rules (`armour-01/STUDY.md`)
**Whole figure:**
1. **One value family owns the figure, a second is one big block, and one saturated accent sits on the centre line.** Never three equal families.
2. **Outline is an inverted triangle over a base:** Shoulders widest (`75–82 u` across vs bare figure `60 u`, hard cap `<= 98 u` male) and **RISE** at their outer end; waist cinched; below waist, something gives mass (tasset, tabard, skirt, or robe).
3. **Lines converge on the accent:** Collar V, pauldron edges, belt V, and tasset edges form chevrons pointing at the small (`8–12 u`) chest emblem (diamond, star, cross).
4. **The rear is calm and dark** (same masses without the chest emblem), yet **dark sets MUST carry pale edge structure or spine/rib relief on the back** so they never collapse into a featureless black mass.
5. **Plates are layered by a painted edge line** (light edge on dark plate, gold line on pale plate), not by geometry fold alone.
6. **Legs are quiet:** Knee plate, greave edge, cloth/tabard between them. Detail lives from the waist up.
7. **Female form:** Narrower frame (`60–72 u` shoulders vs `75–82 u`), legs `7–8 u` longer, torso shorter, helm `~2 u` narrower and `~5 u` lower. Pauldrons scale in proportion via `female_warp` + per-part `flift`.

**Helms (the historically weakest piece):**
8. **The helm IS the head, not a pot round it:** `26–34 u` wide, `35–51 u` tall, sitting on the collar with zero neck gap (`check_neck_collar_coverage`). All size beyond the bare head is signature.
9. **Every desired helm has a FACE:** Dark opening of a designed shape on a lighter plate + usually two tiny saturated eye glints. A blank dome with ornament on top has no face.
10. **The signature rises from brow or temples and sweeps BACK in depth** (`5–16 u` above crown). Nothing is a flat sign facing only the camera ("collapses to a thin spike" from two sides).
11. **Three or five points, or one plume; never a ring, ball, or disc on top.**
12. **Lightest plate on the face; back of skull dark and layered (nape lames).**

**Tournament Lessons:**
13. Flat helm signs (crescent, fin, halo) collapse edge-on; horns sweeping back in depth won the helm table `4–0`.
14. Dark sets without light edge lines collapse into a near-black mass from the back.
15. Mass below the waist (tabard, skirt, robe) beat bare plate legs in every pairing.
16. Parts "attached" onto an unchanged body lose to designs that transform the silhouette.

### Step 2 — Twelve Blockouts & TWO Separate Tournaments (Sets AND Helms)
1. Author **`12` structurally distinct set blockouts** (`armour_tweak.json`: `min_blockout_candidates: 12`) on real donor bases AND **`12` helm blockouts** (tested on one common body).
2. Run **TWO separate balanced `o1`/`o2` blind tournaments** at true `1x` gameplay scale:
   - **Set tournament** on `game_*.png` (both sexes, 4 views, walk/run/slash).
   - **Helm tournament** on `helm_*.png` (close-up 4 views + game-size head-and-shoulders).
   - A coordinated outfit can hide a poor helm. Compare its profile separately. Record the set and helm choices via `forge_record_blockout_tournament(..., candidates=[12 sets], winner=..., helm_candidates=[12 helms], helm_winner=...)`!
3. Confirm top candidates against real endgame peers using **both flat/colour AND neutral-steel control** (`make_neutral_steel_bin` — `A15`: maps every face by lightness rank onto one neutral steel ramp `(40, 1, 22..62)` so hue/contrast bias disappears and form clutter is exposed immediately!).
4. Generate `<= 3` structural concept variants (`<= 5` attached refs: `2` blockout renders + `3` real sets — Pitfall `A11`), re-block the helm/set variants at game size, and pick by direct inspection (no judge on sibling variants).

### Step 3 — Build on Real Rev-239 Donor Base Using Exact `armour-01` Bundled Tools (Forge v8.1.0 `Ossuary r17` Polish)
- **Fitting full plate using a body reference**
  - Start from real Male AND Female worn donor models (`Design(key, name, {"helm": ..., "body": ..., "legs": ...})`) preserving exact donor `vertex_skins`, bone labels, seams, and face priorities. For new silhouettes verify the new skin weights through motion on both fits.
  - **Prefer full-plate endgame body donors (`Torva`, `Oathplate`, `Justiciar`)** paired with `Justiciar` / `Oathplate` / `Torva` legs — **avoid bare-armed `Bandos` body donor for full-plate flagship sets!**
- **Hole-free donor shaving (`Design.shave`) + Layered Curved Pauldron Ribs (v8.1.0):**
  - Smoothly project donor pauldron spikes onto an ellipsoid — **NEVER call `drop_faces` on shoulder caps** (deleting faces tears open visible holes!). Verify `check_shave_no_new_open_edges(before, after)`.
  - Use **`build_layered_pauldron_ribs(mesh, center=(30.0, 0.0, 151.0), shave_radii=(11.0, 13.5, 13.5), ramp=...)`** (exact port of `ossuary.py:416-426`) to wrap 2–3 broad tapered ribs smoothly over the shaved pauldron ellipsoid rising to sharp outer tips — **NEVER scatter primitive cone studs on shoulders or wrist cuffs!**
- **Bare-head-fitted helm + Swept Razor-Tapered Horns on `r01` (NEVER a bucket helm or blunt paddles!):**
  - Build the helm shell from **`build_fitted_helm_shell(rings=BARE_HEAD_RINGS, setback_front_d=2.8)`** — exact `armour-01` `RINGS` standing **`1–2 u`** off the bare male head (`11 u` half-width at `h=180..184`, face `-19`, back `4.5`, crown `196`), with the front centre vertex set back **`+2.8 u`** on middle rings so recessed `1.5 u` `relief(..., pits=...)` eye/visor pits are NEVER occluded by the shell (`A9`)!
  - Author crown/brow horns with **`build_swept_tapered_horns(mesh, root=(9.6, -16.5, 191.2), tip=(12.4, 23.0, 208.6), radii=(2.4, 3.0, 2.9, 2.4, 1.7, 0.05), ramp=..., n=3, flat=0.9)`** (`tip <= 0.1 u` sharp welded points sweeping cleanly back & up — **NEVER blunt, stubby truncated paddle prongs!**).
  - Apply **`apply_female_helm_fit(D.f["helm"], scale_x=0.93, scale_d=0.93, shift_d=0.9)`** after general warp (`ossuary.py:242-243`, fixing the `2.4 u` female warp looseness down to `1.0 u` median).
  - Run **`check_bare_head_standoff`** (`1.0–2.5 u` median), **`check_neck_collar_coverage`**, AND **`audit_armour_helm_taper_and_polish(helm_bin, body_bin)`** on **`r01`** AND on the final build, NEVER waiting until the last round (`A2`, `require_r01_bare_head_fit: true`)!
- **Converging Layered Cuirass Chevrons + Faceted Glowing Chest Medallion (v8.1.0):**
  - Frame the chest centerpiece with converging layered cuirass chevron plates (`gorget`, `pectoral`, `plackart` — `ossuary.py:375-391`) pointing directly into **`build_faceted_chest_medallion(mesh, center_h=148.1, outer_r=3.6, inner_r=2.3, bezel_ramp=..., gem_ramp=..., pos=-3.2)`** (ONE crisp hexagonal/diamond faceted glowing jewel centerpiece — **NEVER a flat, busy triangular chest badge!**).
- **Motion-aware posed plate clearance (`PosedClearanceSolver` — port of `clear.py`):**
  - Instantiate `solver = PosedClearanceSolver(D)` (poses the shaved donor figure via `w1b_lab.exe` `ECLIPSE_TRACK=1` across sampled frames of stand `808`, walk `819`, run `824`, slash `390` for both sexes, computing rigid Kabsch `(R, t)` per vertex label; falls back cleanly to static donor surface check under `OSRS_FORGE_STRICT_ISOLATION=1`).
  - Pass `clear_solver=solver` to `D.conform(...)` so every added chest/back/greave plate automatically picks the minimum-cut integer-rounded `0.5 u` lift across posed frames!
  - Whenever a plate pierces in motion, run **`diagnose_plate_hits(build_dir, tag, gender=0, seq=808)`** (port of `dbg_hits.py`) to inspect the exact pierced `(x, h, d)` triangles before moving anything (`A3`).
- **One rigid anchor label per plate (`label="nearest_rigid"`)** (`A4`) and **exact donor face priority** (`A1`: there is NO depth test inside the player figure; higher priority bleeds through the back!).
- **Sculpt knees from donor vertices (`A14`):** Rigid plates over moving hips/waist/knees cut `14–40` tris/frame regardless of lift; sculpt knee cops by pulling the donor's own knee-cap vertices (`VS in {33, 36}`) forward/upward (`0` new cuts!).
- **Donor-aligned inventory models (`layout_donor_inventory_model` — port of `invlay.py`, `A17`):** Compute the exact 24-rotation proper principal-axes similarity transform `(R, scale, offset)` from donor worn -> donor inventory mesh and apply it to each worn slot (`helm`, `body`, `legs`), stripping worn skins/priorities, then render native `36×32` icons (`outline=1`, `shadow=0x302020`, `ambient=30`, `contrast=100` for dark sets).

### Step 4 — Fault-Naming Look-and-Fix Rounds (`>= 10` Rounds) & Final Comparison
- Log **`r01..r10+`** (`MINIMUM_ROUNDS_BY_DOMAIN["armour_tweak"] = 10`) via `forge_record_round` with fresh-context blind fault judges naming **"the THREE worst visible problems of the candidate (top) against the real set (bottom)"** (rotate the real peer every round — `A10`: read a fault as real only when two different peers draw it; write judge reversals down and stop oscillating — `P9`).
- Verify every kept edit on your own before/after contact sheet (`ba_rA_rB.png`) and check female close-up (`A6`) + `PosedClearanceSolver` / `diagnose_plate_hits` every round.
- **Neutral-steel control (`make_neutral_steel_bin`) + Final Table:** Run balanced `o1`/`o2` fresh-subagent blind panels in BOTH colour AND neutral steel (`make_neutral_steel_bin`) + silhouette + helm-only (`forge_record_blind_panel`). Treat losses and splits as your primary signal (`A13`, `A15`), and honor the **Fable Blind-Panel Parity Loop** (iterate 2–4 more rounds if overall `< 50%` or colour `< 35%` until parity or `>= 16` rounds).

---

## 2. Complete Catalogue of Fable Armour Pitfalls (`A1–A42`, Sanitized)

- **A1 (No depth test inside figure):** A part with higher priority than the piece under it bleeds through from behind. Give every added plate the donor faces' own priority.
- **A2 (Fit helm to bare head on `r01`):** Donor bounding boxes include fins/flares (`4.6 u` off head = bucket helm). Run `check_bare_head_standoff` on `r01` (`1–2 u` off bare head `11 u` half-width, face `-19`, back `4.5`, crown `196`) + `apply_female_helm_fit` (`0.93, 0.93, +0.9`) for female.
- **A3 (Whole-unit ray-cast conforming & `diagnose_plate_hits`):** Author lying plates flat with `d = lift`, conform per sex on rounded whole-unit coordinates in `0.5 u` steps (`0.4 u` vanishes on integer snap). Use `diagnose_plate_hits` before guessing moves.
- **A4 (Rigid single label):** Per-vertex nearest labels stretch lames `5×` in run; always use `label="nearest_rigid"`.
- **A5 (Pose strain noise):** Edge strain `< 1.3` on `8 u` edges is whole-unit quantization noise.
- **A6 (Female warp shoulder lift):** General female warp can seat free shoulder parts inside the female pauldron; apply small `flift` and inspect female close-up every round.
- **A7 (Dark sets need edge lines):** Dark plate without light edge lines reads as a near-black blob, especially from behind. Preserve donor tone steps (`1.0–1.2×`) and crisp bright edge lines.
- **A8 (No pale speckle):** Many tiny bone shards read as speckle at `1x`; fewer, broader pieces win every before/after. Keep the face in base metal with pale accent on the brow/rim.
- **A9 (Real `1.5 u` recessed pits):** Eyes/slits MUST be real `relief(..., pits=...)` `1.5 u` pits with dark floor (`L=4..10`), and set the shell back `+2.8 u` behind the face plate (`build_fitted_helm_shell`).
- **A10 (Rotate comparison peer):** Fault judges compare against whatever real set sits beneath; rotate Torva, Oathplate, Justiciar, Virtus, Sanguine Torva each round.
- **A11 (`<= 5` concept reference images):** Attach at most 5 refs (`2` blockout views + `3` real sets).
- **A12 / A17 (Donor-aligned inventory models):** Worn meshes lie flat under donor icon cameras; use `layout_donor_inventory_model` (24-rotation principal-axes fit, `0.6–2.4 u` residual) and check `36×32` icons during design.
- **A13 (Judge bias on real armour):** Pairwise judges call real Torva/Oathplate "generic" and prefer spikes/contrast; treat **losses and splits** plus measured fit & fault rounds as the real evidence.
- **A14 (Joint-crossing rigid plates cannot be lifted clean):** Use `PosedClearanceSolver` (`clear.py`). Withdraw rigid hip/waist/knee plates that cut `14–40` tris/frame; keep rigid plates on head, chest, pauldrons, greaves, and sculpt knees from donor vertices.
- **A15 (Neutral steel control):** `make_neutral_steel_bin` removes hue bias and immediately reveals form clutter.
- **A16 (Upper bound on visual busyness):** Too many tiny steps/regions/lines above real peers (`7.1–8.3` steps, `3.6` lines, `49` regions) draws "busy/clutter".
- **A18 / A29 / A33 (Balanced 4-judge pairs):** Use 4 judges per pair (2 per order) to expose order bias; splits are no signal.
- **A19–A23 (Geometry discipline):** Closed-solid scratch pieces double tris (`3,810`) and self-cut (`877` vs real `74–223`). Female hands hang closer to hips — narrow hip/tasset clearances for female (`A21`). Keep lowest wrist/ankle rings `>= 1 u` above glove top (`114` M / `110` F) and boot top (`19` M / `18` F) after rounding (`A22`). Author spikes/horns as 4-sided tapered `horn(..., n=4, flat=...)` volumes, never thin flat cards (`A23`).
- **A24–A26 (Broad pale edge bands & clean relief):** Dark plate reads by broad pale edge bands, not noisy pinstripes; re-run palette check on the BUILT set (`A24`); keep explicit paint zones (`A25`); route relief outlines through hem endpoints to avoid T-junctions and keep slits `>= 1.5 u` wide (`A26`).
- **A27–A28, A34–A38 (Rigging/topology hygiene):** Place ring pairs at label boundaries if joint stretch shows (`A28`); avoid floating visor gap from side (`A34`); missing donor labels shift client transform pivots (`A35`); under a closed skirt remove inner thighs and assign skirt labels by position (`A36`); smooth skirt envelopes as enclosing ellipses (`A37`); leave `>= 1.5 u` gap or weld same-label stacked parts (`A38`).
- **A30–A32, A40–A42 (Paint measurement & real-set palette testing):** Measure real dark-set paint (`9–19` steps `4–6` apart in dominant family, pale third `2–4%` at `L ~70` or distributed gold family `15–18%`, rear painted as front, `~1/3` colour-boundary edges — `A30`, `A41`). Never judge palettes only against your own palettes — always judge against real dark sets (`A40`). Repaint frozen builds in-place without disturbing `V/F/skins/priorities` (`A42`).

---

## 3. Strict Gates & v7.5–v8.1 Palette / Silhouette Guards (Zero Regressions)

- **`Ossuary r17` Restraint & Anti-Canary-Yellow / Primary-Toy Guard (`audit_armour_endgame_contrast`, `no_garish_saturated_yellow_or_primary_slabs`):**
  - Anchor primary armour in dark gunmetal / charcoal-slate / obsidian plate (`L=16..28`, `p10_L <= 24`, BOTH `body` & `legs` `median_L <= 34`, contrast span `p90 - p10 >= 36`) paired with muted ivory/bone (`S=1..3`) or burnished antique gold trim (`H=7..9, S=4..5, L=36..52`, `< 18%`).
  - **BAN oversized canary-yellow/bright-orange pauldrons or helms** (`H in 7..13, S >= 5, L >= 46` covering `> 12%` of `body` or `helm`).
  - **BAN garish primary-red skirts** (`H in 0..2, S >= 6, L >= 42` covering `> 22%` of `legs`). Keep tabards/skirts rich & deep (`L=18..34`, `tabard_L <= 38`, `legs p75_L <= 40`, bright `> L48 < 18%`, `ΔL >= 18` vs primary plate).
  - **Tight athletic shoulder span:** `body shoulder X-span <= 98 u` male (`Ossuary r17` is `96 u`).
  - **BAN flat pastel / periwinkle / chalky bleached recolours:** Verify `audit_osrs_palette_groundedness(C)` (`rear <= 50%` / `front <= 35%` below `L* 14`, `max_crush_share_below_L18 <= 0.45`).
- **Chunky Heroic Silhouette Discipline (`audit_armour_chunky_silhouette`):**
  - Outward/swept heroic horns (`>= 4–5 u` base width; zero needle-thin `< 2.5 u` spikes; `sliver_share <= 0.08`; never clumsy inward-looping handle horns).
  - Deep recessed visor pit (`1.5 u` deep, `helm min_L <= 12`, never stubby beak-like faces).
  - ONE clear chest focal centerpiece (never busy chest zigzag stripes) + sculpted rear spine/backplate motif.
  - Clean `36×32` icons: helm facing front-3/4; compact vertical legs silhouette (never wide A-frame).
- **Mandatory Blind Judge Anti-Fooling Rubric (`Pitfall P14`):** Every blind judge prompt MUST embed: *"Do NOT be fooled by bright pastel/neon colours or taller silhouette alone. Penalize plain single-shape hooks on sticks, flat donor recolours with pasted triangles, stiff T-pose mannequins, generic brown chests, and cartoon palettes. Reward sculpted 3D multi-part relief depth, grounded high-contrast OSRS dark-metal/crimson/bone/gold craft, and unmistakable flagship raid-drop character."*
- **Exact `card_r17.png`-style Review Card (`review-card.png` via `compose_armour_review_sheets`):** Row 1 Male enlarged (`300×400` 4 views + `3400`-lens helm close-up); Row 2 Female enlarged (`300×400` 4 views + helm close-up); Row 3 true `1x` game size (`120×150` Male 4 views, Female 4 views, walk `819` / run `824` / attack `390`), plus `game`, `helm`, `motion`, and `36×32` icons (`1x` & `4x` on `#38332c`) beside Torva / Masori (f) / Justiciar / Oathplate. Package `tsps-pack/` (`male` + `female` + `ground` `.bin` per slot, `<= 60,000 B SAFE`, `SHA256SUMS.txt`).
