# R4 report: boss anatomy, multi-attack choreography and raid VFX / telegraphs

For the Asset Teacher. Private to this machine (revision-239 cache-derived renders and measurements).
**Nothing here is an acceptance, and every rule is UNTESTED.** All of it was found after the owner's verdicts on the
builds it describes. It is a set of hypotheses with numbers, to be put in front of the owner one variable at a time.

## Deliverables

| file | what |
|---|---|
| `BOSS-ANATOMY-V2.md` | Part A: Kragox vs Vaelgor vs Vorkath / Araxxor / Galvek / Kree'arra; Kaelith v3 vs Sol / Vardorvis / Akkha / Branda. Rules A1–A9, upgrades |
| `ATTACK-CHOREOGRAPHY-V2.md` | Part B: 18 attacks frame by frame. Rules B1–B8, upgrades |
| `RAID-VFX-SPECTACLE.md` | Part C: our Nova, Cleave and Rift beside 9 real endgame effects on Fortis sand. Rules C1–C5, upgrades |
| `render/research-r4-boss-vfx-craft/board-01-boss-autopsy-kragox-vaelgor-vorkath.png` | 5 region rows × 4 bosses × (client / wire / raw paint), a Jagex reference row (Galvek head and paint bands, Kree'arra wing, Vaelgor wing rear-high), a sliver-triangle strip |
| `.../board-02-humanoid-autopsy-kaelith-sol-vardorvis.png` | 5 region rows × 5 humanoids × 3 modes, plus the weapon broad-face visibility heat-maps (8 yaws × every cycle) for Kaelith's halberd and Sol's spear and shield |
| `.../board-03-attack-choreography.png` | every attack: 6 client frames (idle, c4, wind-up, apex, impact+3, recovery), speed and silhouette curves, measures; the pairwise distinctness table |
| `.../board-04-raid-vfx-telegraphs.png` | 12 effects × 7 moments (first, charge, PEAK, fade, last) on Fortis sand with player and boss yardsticks, measures |
| scripts | `r4lib.py` (subjects, posing via bmlib, client pictures, own flat / wire / id / layer rasteriser, aligned to the client within 1–3 px), `autopsy.py`, `slivers.py`, `paintstats.py`, `weapon_orient.py`, `occlusion.py`, `choreo.py`, `tipcurve.py`, `tipspeed.py`, `vfx.py`; probes `probe.py`, `probe_align.py`, `overview.py`, `framing.py`, `bones.py`, `sided.py`, `cullcheck.py` |
| data | `data/autopsy-1.json`, `autopsy-2.json`, `paintstats.json`, `weapon-orient.json`, `occlusion.json`, `choreo.json`, `tipspeed.json`, `vfx.json`; logs in `work/*.log` |

### Commands

`P` = `{PYTHON} -I -B`, run in this folder.

```
P autopsy.py 1 ; P slivers.py
P autopsy.py 2 ; P weapon_orient.py ; P occlusion.py
P paintstats.py kragox vaelgor vorkath araxxor galvek kreearra kaelith3 sol vardorvis akkha branda
P choreo.py ; P tipspeed.py ; P tipcurve.py KEY SID [BONES]
P vfx.py render board
```

### Versions and tools

- Python 3.13.17, NumPy 2.5.5, OpenCV 5.1.0, Pillow 13.0.0.
- Client harnesses used as built, nothing compiled: `asset_npc.exe`, `asset_bone.exe`, `arena_view.exe`.
- Blender was not needed: every picture is the client's own or my aligned rasteriser.
- No network, no paid API, no GPU rental.

## The answers in one place

### Why Kragox read "Strong / native" and Vaelgor "Clearly below"

These are local, measured lines, not the whole-figure tables of `ANATOMY.md`.

1. **Slivers.**
   - 21.4% of Vaelgor's area is long thin triangles (edge / height > 6). Almost all of it is in the wings, built as
     lofted strips and spar fans.
   - Kragox: 1.9%. Real bosses: 3.0–9.9%; Akkha's cloth cards reach 14.2%.
   - Slivers shade as scratches, and they are the visible mark of "code-generated".
2. **Inverted detail budget.**
   - Vaelgor's head is its coarsest region, at 0.34× its body's visible-face density (lowest of 9 bosses).
   - Kragox's head is 2.2× its body, Araxxor's 4.3×.
   - Vaelgor's body is cut finer than Kragox's, with 2.7× the value-edge density. The result is noise everywhere and no
     focal point.
3. **No face.**
   - Vaelgor's head is a wedge of two near-identical blue-greys with one orange slash, with no brow, no tooth row and no
     jaw volume.
   - Kragox has two big saturated eyes in dark lids, brow horns and tan fangs. Galvek is coarse but carries a painted
     black jaw band with a gold tooth zig-zag.
4. **Dark without accents.**
   - Vaelgor and Kragox are equally dark, and so is Araxxor. Kragox draws its plates with second-hue seams (tan, rust,
     orange); Vaelgor's accent is 4.9% of its area, desaturated.
   - Both of Vaelgor's hue families are at saturation 0. On near-black paint, the client's lighting cannot add form
     (lit span 67 against a raw span of 77). On Vorkath's mid-value cyan it adds 96 against 79.
5. **Wings.**
   - Vorkath and Kree'arra build ONE big opaque shape, with light bone spars on a mid-value membrane (Δ ≈ 30 L).
   - Vaelgor's membrane is near-black brown (L 18–26), almost the review background, with dark spars on it (Δ ≈ 0). It
     reads as haze.

### Kaelith v3: the owner's [quoted words withheld]

- **Face:** none. A black visor wedge with a gold V. Every real humanoid boss has a face-shaped focal.
- **Body:**
  - one grey hue (`h4 s0`) on 90% of the area, as crumpled rock-like facets 2× Sol's size;
  - no muscle grouping, no plate rims, no second material;
  - Sol, by contrast, has four hued materials, 30 colours for 90% of the area, and median saturation 5 against 0.
- **Weapon:**
  - The suspected [quoted words withheld] is **not supported**: edge-on in 7–8% of attack samples, against 18–20% for Sol's
    spear head. The blade also hides no more of the body than Sol's shield.
  - What separates them is value: the halberd's area-mean L is 27, with 59% near-black (L < 12), against Sol's 46 and
    0%.
  - One local exception: the blade sits edge-on to a side camera for about 30 cycles after the Nova.
- **Orientation:** unresolved. Two candidates:
  - he stands square to the target, while every real humanoid leads with a side;
  - both attack apexes put the blade low at his right side.

  **The owner needs to say which.**
- **Textures:** the contrast is black against pale grey with no hue. The real bosses ramp 3–5 steps inside each hued
  material, darkest in seams.

### Choreography that M8 and walkdeathcheck miss

- **Vaelgor "Wing-Slam" never slams.**
  - Its fastest move is the wing going UP (+47.5% of height per cycle at the apex), after which it drifts down over 30
    cycles.
  - Every real slam, Kragox's Crusher and Vaelgor's own Roar are slow-up, fast-down (−38 to −172%/c) and held low.
  - It also slides 26% forward while sinking only 1%, and reaches sideways (52% / 95%) rather than at the target (20% /
    2%).
- **Vaelgor's two attacks share their first 10 cycles** (1 − IoU 0.14; real melee pairs 0.32–0.81). Vorkath re-uses
  one wind-up only where the projectile tells the moves apart.
- **Kaelith floats through impact.**
  - Two cycles after the apex the body still moves at 21% (Cleave) and 40% (Nova) of apex speed. Every real attack is
    at 0.00–0.03.
  - The Nova is also the slowest strike of 18 (25%/c peak) and closes on the wind-up and opens on the strike.
  - The Cleave has the best open/close of all 18 (×1.33 → ×0.45), but it is arm-only (body motion ÷ weapon 0.25 against
    Sol's 0.37–0.92), and it reads weakest from the rear (0.50).
  - My hypothesis is that the Cleave is the attack that landed and the Nova one that did not. **The owner did not say
    which, so ask.**
- **Silhouette change from every yaw is NOT the problem.** All 18 attacks change the outline by 0.43–0.84, and the
  "Yes" Kragox has the smallest change (0.47–0.51).

### Raid VFX: [quoted words withheld], [quoted words withheld]

- **The Solar Nova's warning is camouflaged on Fortis sand.**
  - It differs from the sand by only −17 luminance and 8° of hue, the lowest of 12 effects. Gold on sand is
    sand-coloured.
  - 7 of 9 real warnings have |ΔL| ≥ 25 or Δhue ≥ 60°: dark holes, pale markers, or cyan / blue-white / red marks. The
    two that do not read by height or motion instead (Duke's vent column, Yama's falling meteor).
  - Our own Rift Pool passes (−73 / 111°).
- **The Nova never cashes in.** Brightness builds only ×1.32, the release flash is ×1.02, and no pixel is white-hot
  (hottest paint `s6 l78`). Real releases flash ×1.5–3.2 with opaque cores at `s7 l86–94`.
- **The Cleave is a line on the floor.** It is 0.22× player tall and 403 px at peak, with 54% of its faces translucent.
  Real strikes are ≥ 0.5× player tall (4 of 6 are ≥ 1.3×) with opaque bright cores.
- **Alpha layering is the reverse of the brief's guess.** Real cores are OPAQUE and bright; translucency is a 13–28%
  outer shell. The exception is Leviathan's all-translucent cyan lightning.

## Top actionable upgrades (each a single-variable test for a sitting)

1. **Vaelgor wings (A1 + A5):**
   - rebuild as opaque mid-value membrane panels (charcoal-to-ember, L 30–45) with a scalloped trailing edge;
   - 3–4 fat bone-light finger spars with claws and a thumb claw;
   - target sliver share < 8%.
2. **Vaelgor head (A2 + A3):** brow ridge over a recessed saturated eye, a separate jaw with a pale tooth row, bone-coloured
   horns. Cut it as the densest region.
3. **Vaelgor Wing-Slam (B1, B3, B5):** re-key as a slow wing rise, then a crash down and forward in 2–3 frames, holding
   low 6–8 cycles with the chest 15% down. Start it differently from the Roar.
4. **Kaelith helm and paint (A3, A6, A7):**
   - a face (lit eye slots, jaw guard);
   - hued metal ramps;
   - a saturated cloth second material;
   - a dark-steel halberd (L 30–45) with a bright bevel edge and gold inlay.
5. **Kaelith attacks (B2, B6, B8):** a hard contact hold on the Nova; a hip-driven Cleave across the front; different
   wind-up heights for the two attacks.
6. **Nova telegraph (C1–C3, C5):**
   - a dark eclipse-scorch disc (`h43 s1 l10–16`) with a pale contracting ring;
   - a white-gold opaque column (≥ 1.5× player, flash ≥ 1.5×) at the release;
   - a fading scorch ring as residue.
7. **Cleave (C3, C4):** a ≥ 1× player vertical slash sheet with an opaque white-gold leading edge, and an impact
   starburst with a floor gouge. Keep the crescent the owner liked.

## What was checked

- **Alignment of my rasteriser with the client.** Bounding box within 1–3 px and IoU 0.94–0.96 on Vorkath, Kragox,
  Sol and Kaelith (`probe_align.py`).
- **Culling.** A see-through-wing hypothesis (back-face culling of single-sided membranes) was tested and rejected
  (`cullcheck.py`): the client draws 92–102% of my two-sided silhouette on every subject.
- **Every board was looked at.** Mis-aimed crops were found and re-aimed (Vaelgor and Vorkath jaws, Araxxor claw,
  Kaelith, Vardorvis and Akkha helms).
- **The choreography "wind-up" definition was corrected after inspection.** First version: max silhouette change
  before the apex, which collapsed onto the apex. Now: the tip's farthest point from its apex position.
- **A [quoted words withheld] measure was dropped as unreliable.** The longest-path vertex is sometimes the spear butt.
- **Sol's triple-attack spot 2667 was dropped from board 04.** On a tile it draws only sparks, so its real staging was
  not reproduced.
- **One overclaim in my own draft was corrected:** C1 "9 of 9 real pass" became 7 of 9.
- Nothing was written outside `studies/research-r4-boss-vfx-craft/` and `render/research-r4-boss-vfx-craft/`. The
  scan for newer files elsewhere in `the working folder` is recorded in `work/outside-check.txt`.
  - Our three bosses were packed into this folder's `work/caches/` with `inscene_boss.pack_submission`.
  - bmlib's WORK / DATA and inscene_boss's CACHES were redirected here.
  - The Sanctum cache and Kaelith v3's `cache-show` were only read.
- `work/` is 680 MB (private): the packed caches of our bosses, client tiles, and the VFX frames with their bare twins.
  All of it is regenerable and safe to delete.

## Not checked, and limits

1. **No rule is tied to a verdict yet.** Thresholds were chosen by me after seeing which side our failed builds fall on.
   The separations are partly circular. One pair per rule must be judged before any of it goes into a brief.
2. **Crop windows were placed by eye.** Different windows give different per-crop numbers. The whole-mesh lines are
   window-free: slivers, paint statistics, weapon paint, weapon orientation and occlusion.
3. **"Orientation" (the owner's word) and which Kaelith attack "landed" are unknown.** Both need the owner.
4. **Stand poses only for Part A.** Attack-time anatomy was not dissected.
5. **Classic rigs step in held frames, so [quoted words withheld] tip speeds are per displayed step.** The 3-cycle means are given
   beside them.
6. **Board 04 effects are placed as world spots on one tile**, not driven by their real encounters. Real projectiles and
   actor-attached spots may be staged differently in game, as Sol's 2667 shows. The Fortis camera is the review camera,
   not every player camera.
7. **Lighting.** My shading claims use the client's own pictures. My own rasteriser is unlit (raw paint) and used only
   for the wire / flat panels and the masks.
8. **Galvek 8095 is the wingless phase.** Its wings were not studied. Yama was loaded but not boarded.
