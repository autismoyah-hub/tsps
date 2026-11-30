# GROUND-VS-WORN-AUTOPSY: why the helms look better on the ground than worn (D1.1)

Wave 1, Track W1-B, 2026-11-28. **Every rule here is UNTESTED.** The owner's verdict on a picture is the only acceptance
(AGENTS.md rule 1). Numbers describe what the client draws. They do not grade anything.

Board: `render/research-w1b-armour-sets/board-01-ground-vs-worn-mystery.png`.
Data: `data/ground-vs-worn.json`, `data/ground-validate.json`, `data/light-analytic.json`, `data/weld-census.json`.
Script: `ground_vs_worn.py` (`validate | light | weld | render | fair | board`). Renderer: `w1b_lab.exe` (see REPORT.md).

## 0. The owner's observation, and what was actually on the page

Sitting j, Eclipse Warhelm v2: *[quoted words withheld]*

I read the scripts that drew the judged board (`builds/val-v5-warhelm-v2/boards_v2.py`) rather than assuming:

| Row on the judged board | Renderer | Camera | Light | Mesh | Background | Display |
|---|---|---|---|---|---|---|
| Hero / Front / 3/4 / Side / Rear (worn) | `asset_pose.exe` | **pitch 0** (the tool's default; no `pitch=` was passed), distance 300, focal 512 → 1.71 px/u | player light 64/850 from (−30,−50,−30) | worn model | dark brown `302b25`, red standard shirt | **3× nearest-neighbour** |
| Ground drop | `live_ground.exe` | eye (28,−278,−340) → pitch ≈ 39°, distance 440, focal 700 → 1.59 px/u | ground light 64+amb / 768+con from (−50,−10,−50) | inventory model | green tile checker `587d4a` | native pixels (no magnification) |

So the two rows differ in **six** things at once: camera pitch, light direction, background, body context, mesh (worn vs
inventory model), and display magnification. The pixel density is nearly the same (1.71 vs 1.59 px/u). The ablation
below separates these.

## 1. Method (single-variable, client renderer)

`w1b_lab.exe` is the client's own figure code (`research_pose.rs`: Model::combine with its coordinate weld, Model::light,
the actor priority painter) with four switches added: light, background, lens, and the item's inventory model as a
piece. Its ground cell reproduces `live_ground.exe` on the same three real helms. The validation used the middle slot,
the same camera, the ground light and a 1 px registration offset (`data/ground-validate.json`):

| | exact pixels | within 12 RGB | mean abs per channel |
|---|---:|---:|---:|
| Torva 26382 | 47.9 % | 73.3 % | 10.3 |
| Justiciar 22326 | 33.5 % | 66.8 % | 8.7 |
| Oathplate 30750 | 66.1 % | 84.7 % | 5.1 |

The residual is raster-edge difference: `live_ground` uses render3d's Gouraud raster and the lab uses the actor painter.
Geometry, light and camera match by eye (side-by-side check). **Limitation:** the ground column is a close reproduction,
not byte-identical.

- **Chain** S0 → S7: S0 = the judged ground cell. Each step changes one variable. S7 = the judged worn hero cell.
- **Flips** F1–F7: start from S7 and put back one ground-side variable, or add the matching set.
- **Subjects:** Warhelm v1 (Rework), Warhelm v2 (Usable / No), Meridian helm v5 (fashionscape Yes), Torva 26382,
  Oathplate 30750, Justiciar 22326.
- **Per cell:** helm mask (two background colours), helm luma mean, p5–p95 range, upper/middle-third luma, edge
  separation (luma step at the silhouette), share of helm pixels painted over by the body, and helm width / shoulder width.

## 2. Results: the effect of each single change (mean of 3 ours vs 3 real)

| Step | Helm height on screen (px) ours / real | Face-band luma ours / real | Silhouette edge step ours / real |
|---|---:|---:|---:|
| S1 mesh: inventory → worn model | +1.7 / +1.7 | −0.2 / −3.1 | +0.3 / +0.2 |
| S2 background: green → dark | 0 / 0 | 0 / 0 | **−20.0 / −25.8** |
| S3 light: ground → player | 0 / 0 | +9.2 / +1.4 | +5.6 / 0 |
| S4 yaw: front → hero 3/4 | +3.0 / −1.7 | −3.6 / −2.2 | +0.6 / −2.8 |
| **S5 pitch: 39° → 0°** | **−18.3 / −2.0** | **−22.7 / −11.8** | −9.2 / −0.3 |
| S6 body: none → red shirt | 0 / 0 | 0 / 0 | 0 / −0.6 |
| S7 lens: board's d300 f512 | +3.7 / +5.0 | −1.1 / −0.5 | −1.0 / −0.1 |
| F2 worn + pitch 39° back | **+21.3 / +3.3** | **+23.9 / +13.2** | +8.8 / +0.8 |
| F1 worn + ground light back | 0 / 0 | +3.6 / +6.1 | −3.1 / −1.6 |
| F4 worn + green back | 0 / 0 | 0 / 0 | +21.2 / +25.4 |

Per helm, helm height at S4 (pitch 39°) → S5 (pitch 0°): Warhelm v1 87 → 69 px, v2 95 → 74, Meridian v5 76 → 60,
Oathplate 86 → 75, Justiciar 68 → 66, Torva 60 → 67 (Torva gets *taller* at the level view).

## 3. What causes the drop-off (findings, all UNTESTED)

**F-1 Camera pitch is the cause that separates ours from Jagex's (largest single effect, and differential).**
- The judged worn rows used pitch 0. On the client's player rig the default pitch is 128 (22.5°), per this machine's
  own presets (`research-jagex-craft` PRESETS FAITHFUL: pitch 128, distance 984). That the game's camera never goes
  below 128 is my understanding of the OSRS client. It was not measured here.
- Analytic projected height of each worn mesh vs pitch (`light-analytic.json`, `projected_height_u`):

  | Helm | 0° | 22.5° | 39° | 67.5° | gain 0→39° | crest sweep (top 12 u vs face band, + = rear) |
  |---|---:|---:|---:|---:|---:|---:|
  | Warhelm v1 | 43.0 | 49.5 | 50.2 | 43.2 | ×1.17 | +13.6 u |
  | Warhelm v2 | 47.0 | 54.9 | 55.4 | 45.7 | ×1.18 | +5.2 u |
  | Meridian v5 | 38.0 | 43.6 | 45.7 | 42.7 | ×1.20 | +6.0 u |
  | Torva | 41.0 | 36.6 | 35.5 | 31.6 | ×0.87 | +2.4 u |
  | Justiciar | 40.0 | 42.4 | 43.4 | 39.0 | ×1.09 | −1.2 u |
  | Oathplate | 48.0 | 54.4 | 56.9 | 53.2 | ×1.19 | +17.0 u (rear plume) |

- Our helms put their height into ornaments that run **backwards** (horns, blades, crest). From above they rise on
  screen and read as a tall, sculpted crown. At a level camera they fold behind the head, so the helm reads squat,
  dark-faced and capped. Torva's height is in vertical front planes and a centre fin, and Justiciar's is a vertical
  serrated wall. Both read the same at any pitch.
- Oathplate (real) also has a rear plume (×1.19), and it too loses 11 px going 39° → 0° (86 → 75). It is the real helm
  most like ours in this respect, and it is also the darkest. So rear-swept ornament is not wrong in itself. A helm
  whose identity depends on it is pitch-fragile, and a level camera understates it.

**F-2 The player light is a top light, and it dims the face of every helm (not differential).**
- Model::light, smooth vertex normals (`light-analytic.json`): fraction of each face's L that survives.

  | Helm | front faces worn / ground | up faces worn / ground | up-facing share of surface |
  |---|---|---|---:|
  | Warhelm v1 | 0.67 / 0.81 | 0.72 / 0.51 | 11.8 % |
  | Warhelm v2 | 0.63 / 0.82 | 0.59 / 0.48 | **7.6 %** |
  | Meridian v5 | 0.74 / 0.81 | 0.76 / 0.48 | 9.3 % |
  | Torva | 0.58 / 0.75 | 0.80 / 0.58 | 14.8 % |
  | Oathplate | 0.68 / 0.85 | 0.78 / 0.64 | 16.6 % |
  | Justiciar | 0.59 / 0.76 | 0.73 / 0.55 | 6.6 % |

- On the ground the face plate gets 15–19 points more of its L for every helm. Worn, the crown and other top-facing
  planes get the light. Torva and Oathplate give 15–17 % of their surface to top-facing planes, which catch the player
  light. Warhelm v2 gives 7.6 %, the least of the five dark helms. Justiciar has little top area but its pale L≈64
  paint carries it.
- The same light (64, 768, −50,−10,−50) is used for chatheads (`research_pose.rs` head mode), so dialogue heads are lit
  like ground drops, not like worn helms.

**F-3 The board's dark cell hides dark helms (presentation, not differential).** Edge separation falls by 20–26 luma
for every helm. Warhelm v2's silhouette step goes from 62 on green to **2** on `302b25`, so it merges with the
background. Torva drops from 54 to 11. In the game a worn helm is seen against the world's grass and stone, not
against a brown card.

**F-4 The red shirt does not change the helm's pixels, but it sets the scale cue.**
- Helm pixels painted over by the body: 0–7 % (priority painter).
- Helm width / shoulder width on the bare shirt at the hero view: Warhelm v1 0.56, v2 0.52, Meridian v5 0.52 vs
  **Torva 0.43, Justiciar 0.44**, Oathplate 0.53.
- On the matching set it falls to 0.38–0.51. Warhelm v1 and v2 on Torva's body come to 0.49 and 0.46 (Torva's own
  helm: 0.38).
- Our helms are 2–4 u wider (32–34 u vs Torva 30, Justiciar 28), so on a narrow shirt they read about 20–30 % larger
  relative to the shoulders. This is the "oversized / mascot" cue the brief asked about. It disappears on the ground
  because nothing gives the scale.

**F-5 Jagex helms are welded to the neck; Warhelm v2 floats.** `Model::combine` (src/model_merge.rs) merges vertices with
equal integer coordinates across all parts of the figure.
- Torva, Justiciar, Oathplate and Meridian v5 each build the torso kit's four neck-ring vertices (±7, 164, −8) and
  (±7, 165, 4), label 2, into their own faces. The matching platebodies carry the same four vertices, so the client
  merges the helm's bottom ring into the neck and smooths normals across the seam.
- Warhelm v1 has the four. **Warhelm v2 has none** (its brief asked for an open neck), so its rim normals end at an
  open edge.
- The visual effect at the board's distance is small: the S6 body step changes helm pixels by ≤ 7 %.

**F-6 In the game itself neither is [quoted words withheld].** At the default zoom (pitch 256, focal 256) the dropped helm and the
worn helm are the same 6–11 px tall (board 01 bottom strip). The ground row of the judged board is a close-camera
presentation, roughly 6× the default zoom's density.

**F-7 The mesh swap (inventory vs worn) is not a cause.** S1 moves the helm by < 3 luma and +1.7 px for real and ours alike.

## 4. How real Jagex helms avoid the drop (UNTESTED rules for the next helm)

1. **Make the identity read at pitch 0–22.5° as well as from above.** Put the height into vertical front or wall planes
   (Torva fin and frame, Justiciar serrated wall). Keep rear-swept ornament secondary, so the helm survives a level
   look. Check: projected height at 0° vs 39° stays within ×0.85–1.10 for the body of the helm. Real: Torva ×0.87,
   Justiciar ×1.09. Ours: ×1.17–1.20.
2. **Give the top light something to catch:** about 14–17 % of the surface as top-facing planes (crown lid, brow ledge,
   fin tops) on a dark helm (Torva 14.8 %, Oathplate 16.6 %). Or carry the face with pale paint, as Justiciar does.
3. **Seat the helm on the neck:** include the torso kit's neck-ring vertices (±7,164,−8) and (±7,165,4), label 2, so
   the client welds helm to body.
4. **Keep the helm ≤ 30 u wide** at the hero view, a width / shoulder ratio of about 0.43–0.45 on the shirt, as
   Torva and Justiciar are. Wide horns belong above the shoulder line, not beside it.
5. **Judge worn helms at the game's pitches** (128 and 256), against a world-coloured background as well as the dark
   card, and on the matching set. Board 01's lower-right panel draws all six this way.
   - Pitch 0 can stay as one extra view, but it should not be the only worn hero.
   - This is a presentation change, so the owner should be told about it, not have it slipped in: it makes our
     rear-swept helms look better without changing the model.

## 5. What I did not establish

- Whether the owner's preference follows the measured causes. That needs a sitting, e.g. Warhelm v2 worn at pitch
  0 / 128 / 256 on dark and on grass, judged blind.
- The exact OSRS camera pitch range was not measured on this machine.
- The lab's ground cells are within a few luma of `live_ground` but not byte-identical (§1).
- Female helms were not run through the chain. Board 04 covers their fit.
