# RAID-VFX-SPECTACLE: why our Nova telegraph reads weak and the cleave not spectacular enough

Research track R4, Part C. Private (revision-239 cache-derived). **Every rule here is UNTESTED.**

Owner, Live Sanctum Encounter, "Usable": *"cleve is pretty cool, could maybe be more spectacular. Telegraph needs some
work."*

Board: `render/research-r4-boss-vfx-craft/board-04-raid-vfx-telegraphs.png`. Data: `data/vfx.json`. Frames (private):
`work/vfx/<effect>/f-NNNN.png` with a bare twin per cycle.

## Method

- **Renderer.** Every frame is drawn by the client (`arena_view.exe`) from the Sanctum scene's private cache. That cache
  is revision 239 plus our packed FX, opened read only.
- **Stage.** One fixed camera on Fortis Colosseum sand: yaw 16080, pitch 128, distance 1,400, 1024×668, focal 512.
  - Every effect sits on the same tile.
  - A stock player stands 3 tiles west and Kaelith v2 idles to the north, as yardsticks. The player is 72 px tall
    here.
- **Bare twin.** For every cycle a bare frame (same actors, no effect) is drawn too. The effect is what differs: pixel
  colour change > 36 summed over RGB.
- **Effects.**
  - **Ours:** Solar Nova (loc 63171), Eclipse Cleave Wave (spot 4170, as the encounter fires it, a low projectile) and
    Eclipse Rift Pool (loc 63172).
  - **Real:** Fortis sunfire lightning (2698); Yama meteor → flaming-rock impact (3270 → 3255); Yama floor portal (3274);
    Wardens P3 tile + lightning warn → strike (2228, 2198 → 2197); Duke Sucellus vent (2431 → 2432); Duke melee tile
    slam (2440); Vardorvis spike warning → spike (2510 → 2512); Leviathan 360 ground + lightning (2503 + 2504); Doom of
    Mokhaiotl burrow telegraph (3416 → 3415).
- **Dropped: Sol's triple-attack telegraph spot 2667.** Placed on a tile, it draws only as a few gold sparks, so it is
  not a ground decal in that use. How Sol's real telegraph is staged was not reproduced.
- **Model data.** Alpha and colour use come from `research-effects/data/spots.jsonl` (real) and from our
  `boss-eclipse-archon-fx/*/apex.mesh.json`.

## 1. Measured: telegraph legibility

| effect | warning lead (first visible → peak, cycles) | contrast vs sand during the warning: ΔL / Δhue | flash at peak (÷ 6 c before) | white-hot pixels (max) | height × player |
|---|---|---|---|---|---|
| **our Solar Nova 3×3** | 76 | **−17 / 8°** | **1.02** | **0%** | 1.7 |
| **our Rift Pool** | 24 | −73 / 111° | 1.02 | 0% | 0.5 |
| Doom burrow telegraph | 36 | −71 / 10° | 1.03 | 0% | 0.8 |
| Yama floor portal | 12 | −66 / 9° | 1.24 | 0% | 0.2 |
| Wardens tile + lightning | 30 | −27 / 23° (dark red tile) | **3.16** | 12% | 1.3 |
| Vardorvis spike warning → spike | 102 | +35 / 38° (pale marker) | 1.24 | 0% | 1.3 |
| Leviathan 360 | 48 | +9 / **152°** (cyan) | 1.52 | 0% | 2.4 |
| Duke melee tile | 36 | −29 / **162°** (blue-white) | 1.07 | 25% | 0.5 |
| Duke vent | 108 | −4 / 26° | 1.04 | 0% | 2.0 |

- **The Nova's warning is camouflaged.**
  - Its gold ring and darkened disc differ from the Fortis sand by only 17 luminance levels and 8° of hue. That is the
    lowest contrast of the 12 effects.
  - Every real FLAT floor mark has at least one strong axis:
    - **value**: a dark hole (Doom −71, Yama portal −66) or a pale marker (Vardorvis +35);
    - **hue**: complementary to the sand (Leviathan cyan, Duke blue-white, Wardens red-brown);
    - or both.
  - The two real warnings that fail this read another way: Duke's vent (−4 / 26°) is a 2× player-tall gas column, and
    Yama's meteor (+16 / 8°) is a falling rock with a shadow. Both read by mass and motion, not by floor contrast.
  - Our own Rift Pool does this right (−73 / 111°), which is why it reads at 1× and the Nova does not. Gold on Fortis
    sand is sand-coloured.
- **The Nova never cashes in.**
  - It escalates in structure: the inner ring contracts over 76 cycles.
  - But brightness hardly builds (rise ×1.32), and the release does not flash (×1.02).
  - It never reaches a white-hot pixel; its hottest paint is `h7 s6 l78`, a mid gold.
  - Real strikes snap brighter at release: Wardens ×3.16, sunfire ×2.14, Leviathan ×1.52.
  - Real hot cores sit at s 7, L 86–94: sunfire `s7 l86/88`, Yama `s7 l80/88`.
- **Size is not the problem.** The Nova is already 1.8× player wide, larger than every real ground telegraph here (0.6–1.0
  player wide for 1-tile marks). Making it bigger would not fix it.

## 2. Measured: spectacle of the strike (the cleave)

| effect | max drawn area (px) | height × player | white-hot share | saturated colour body at peak | opaque share of faces |
|---|---|---|---|---|---|
| **our Eclipse Cleave Wave** | **403** | **0.22** | **0%** | 59% | 46% (54% at alpha 85 / 155 / 215) |
| Fortis sunfire beam | 5,196 | **4.9** | **72%** | 12% | 87% |
| Yama meteor → rock impact | 3,345 | 2.1 | 4% | 69% | meteor 100%, impact 72% |
| Wardens lightning strike | 1,608 | 1.3 | 12% | 25% | 87% |
| Leviathan lightning | 1,567 | 2.4 | 0% | 62% | 12% |
| Duke melee slam | 1,102 | 0.5 | 25% | 0% | 100% (white puffs) |

- **Our cleave is a line on the floor.**
  - It is a thin crescent, 0.22× player tall, 403 px at the peak, mostly translucent.
  - The owner still liked it ([quoted words withheld]): it reads as a clean shape. But it has no vertical component, no core and no
    impact.
  - Every real attack effect here is ≥ 0.5× player tall, and four of six are ≥ 1.3×. Four of six have white-hot or
    near-white opaque pixels.
- **Alpha layering is the opposite of the brief's hypothesis.**
  - The hypothesis was [quoted words withheld].
  - In the real effects, the **core is opaque** (alpha 0) and bright: sunfire 87% opaque at `s7 l86–94`, the Yama meteor
    100% opaque, the Duke slam 100% opaque white.
  - Translucency (alpha 25–200) is a minority shell of 13–28% of faces, except for Leviathan's lightning, which is an
    all-translucent saturated cyan.
  - Our cleave is the reverse: 54% translucent, and its opaque faces are mid gold.

## 3. Escalation grammar seen in the real set (UNTESTED as rules)

1. **Mark → charge → release → residue.**
   - Wardens: a dark tile appears first, then the lightning bolt strikes with a ×3.16 flash and a white core.
   - Vardorvis: a pale marker sits for ~90 cycles, then spikes rise.
   - Yama: a falling meteor with a ground shadow, then an impact starburst (`s7 l88`) with rising flame and a scorch.
   - Doom: a dark mound grows, and its rubble expands.
   - Every one changes *kind* at the release (marker → bolt, marker → spikes, rock → fire). Ours only changes brightness
     slightly.
2. **The warning is a value hole or a pale mark. The release is a vertical, bright, opaque object.**
3. **One complementary or extreme-value colour per warning, not the boss's palette.** On sand, real warnings are dark,
   pale, cyan or blue-white. None is gold.

## 4. Rules (all UNTESTED)

| # | rule | ours now | real |
|---|---|---|---|
| C1 | **Warning contrast.** During the warning, the effect differs from the floor it sits on by \|ΔL\| ≥ 25 OR Δhue ≥ 60°. Check on the arena's own floor, not on a grey background. | Nova 17 / 8° ✗; Rift 73 / 111° ✓ | 7 of 9 real warnings pass; the 2 that fail are tall or falling objects (Duke vent, Yama meteor) |
| C2 | **Release flash.** At the release, the effect's luminance change is ≥ 1.5× the average over the 6 cycles before it. Use an opaque core at HSL16 s ≥ 6, L ≥ 86 (≥ 5% of the effect's pixels near-white). | Nova ×1.02, 0% ✗ | Wardens, sunfire, Leviathan pass; warnings that end in spikes or mounds do not |
| C3 | **Vertical release.** A damage release rises ≥ 1.0× player height above the floor (beam, bolt, column, rising debris). The floor mark stays as residue. | Nova column 1.7× ✓ (thin); Cleave 0.22× ✗ | 5 of 6 attack effects ≥ 0.5×, 4 of 6 ≥ 1.3× |
| C4 | **Opaque core, translucent shell.** ≥ 60% of a strike effect's faces opaque and bright; translucency only for the outer shell / trail. | Cleave 46% opaque ✗ | sunfire 87%, Wardens 87%, Yama 72–100%, Duke 100% |
| C5 | **Change kind at the release.** The warning and the release are different objects (marker → bolt; ring → column + scorch). | Nova: same ring, slightly brighter ✗ | all real 2-part sets |

## 5. Actionable upgrades for the Sanctum encounter

**Solar Nova telegraph**
1. Paint the warning disc as a **dark eclipse scorch** (charcoal-violet `h43 s1 l10–16`, already in our palette, as the
   Rift Pool uses), not darkened gold. Keep the contracting inner ring, but make it pale (`s2 l100+`) or a complementary
   blue-white. Target: warning |ΔL| ≥ 40 against Fortis sand.
2. At the release, fire a **white-gold opaque column**:
   - `s7 l88–100` core, ≥ 1.5× player tall, 2–4 cycles;
   - a translucent gold shell (alpha 100–175) around it;
   - a flash ≥ 1.5× (C2).
3. Leave a fading **scorch ring** on the sand for 20–40 cycles (the residue).

**Eclipse Cleave**
1. Add a **vertical slash sheet** riding the crescent: a tall arc ≥ 1.0× player, with an opaque white-gold leading edge
   (`s7 l90+`) and a saturated amber body. Fade to alpha 150–215 only on the trailing edge.
2. Add an **impact burst** where the wave meets the target tile: 6–10 opaque chips and a starburst, Yama-impact style,
   ≥ 0.5× player tall, plus a dark gouge left on the floor.
3. Keep the crescent's clean silhouette: it is the part the owner liked.

**Test plan.** At the next sitting, show the current Nova beside a Nova changed ONLY by C1 (dark scorch disc). Then show
C2 + C3 separately. That will tell whether contrast or spectacle carries [quoted words withheld].
