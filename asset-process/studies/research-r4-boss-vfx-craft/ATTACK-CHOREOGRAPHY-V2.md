# ATTACK-CHOREOGRAPHY-V2: what M8 and walkdeathcheck cannot see in our attacks

Research track R4, Part B. Private (revision-239 cache-derived). **Every rule here is UNTESTED.** It was found after the
verdicts on the very attacks it describes.

Board: `render/research-r4-boss-vfx-craft/board-03-attack-choreography.png`. Data: `data/choreo.json`, `data/tipspeed.json`;
log `work/choreo.log`; per-attack tip curves from `tipcurve.py`.

## The owner's words

- **Kaelith v3 motion:** [quoted words withheld] *"walk, death, and one attack are better. a couple of the
  attacks could use work."*
- **Vaelgor motion:** "Mostly, still needs polish."

Both passed `walkdeathcheck` with 0 FAIL lines, M8 with 0 flags and "0.00% tip/body peak offset". The measures below are
choreography: what the silhouette says, in which order, and where the weight goes. M8 has no line for any of them.

## Method

- **Attacks:** 18 in total.
  - ours: Kaelith 21252 / 21253, Vaelgor 28282 / 28283, Kragox 28272 / 28273 (the "Yes" control);
  - real: Sol 10883 / 10885 / 10887 / 10884, Vardorvis 10340 / 10341, Vorkath 7951 / 7952 / 7960,
    Araxxor 11480 / 11487 / 11476.
- **Posing:** each attack is posed on every 20 ms cycle exactly as the client does it (bmlib, read only).
- **Silhouettes:** from my id-raster at the review lens and one scale per boss, at yaws 0 / 256 / 512 / 1024 (front,
  3/4, side, rear).
- **Pictures:** board pictures are the client's own (`asset_npc.exe`), at yaw 256.
- **Definitions:**
  - **tip:** the vertex with the longest path over the attack;
  - **apex:** the cycle of peak tip speed;
  - **wind-up:** the cycle before the apex where the tip is farthest from its apex position (the cocked pose).

## 1. Silhouette readability across angles

Apex silhouette vs idle (1 − IoU) at front / 3/4 / side / rear:

| attack | front | 3/4 | side | rear |
|---|---|---|---|---|
| Kaelith Cleave | 0.64 | 0.78 | 0.78 | **0.50** |
| Kaelith Nova | 0.69 | 0.74 | 0.84 | **0.49** |
| Vaelgor Wing-Slam | 0.70 | 0.64 | 0.68 | 0.55 |
| Vaelgor Roar | 0.73 | 0.74 | 0.71 | 0.69 |
| Kragox Crusher | 0.50 | 0.51 | 0.47 | 0.47 |
| Sol spear / bash / triple | 0.50–0.78 | 0.61–0.81 | 0.75–0.82 | 0.54–0.67 |
| Vardorvis slash / dash | 0.67–0.69 | 0.68–0.77 | 0.69–0.80 | 0.58–0.68 |
| Araxxor jab / cleave | 0.50–0.54 | 0.56–0.59 | 0.56–0.66 | 0.48–0.51 |

- **Every attack, ours included, changes the outline enough from every side.** Silhouette change is not where our
  attacks fail. Kragox, the one judged "Yes", has the SMALLEST change of all (0.47–0.51).
- Kaelith's rear reading (0.49–0.50) is the weakest of the humanoids (Sol 0.54–0.67): from behind, the swing happens
  in front of him and is hidden by his own body. This is the [quoted words withheld] pattern the owner
  also named on the Caldera Bow.
- **Blade plane.** The worry was that [quoted words withheld]. It was measured
  (`weapon_orient.py`) and is **not** what happens: Kaelith's blade is edge-on in 7–8% of attack samples, against 18–20%
  for Sol's spear head. See `BOSS-ANATOMY-V2.md` 2.3. The halberd reads poorly because it is a near-black slab, not
  because of its angle.
  - **One local exception** (board 02, bottom panel): after the Nova's apex, the blade stays edge-on to a SIDE camera
    (yaw 512) for about 30 cycles of the recovery. The Cleave is edge-on at yaws 512–768 through its wind-up (c 15–30).
    From a side camera, the weapon of both attacks reads as a stick at exactly the moments that should sell them.
  - Sol's shield is edge-on just as long in its bash wind-up, so this is not a Jagex taboo. It does mean the side view
    of our two attacks depends on the body alone, and the body barely moves (B6).

## 2. Distinctness between one boss's attacks

1 − IoU of the two silhouettes, cycle for cycle over the first 10 cycles (max), at the wind-ups, and at the apexes:

| boss | pair | first 10 c | wind-up | apex |
|---|---|---|---|---|
| Kaelith | Cleave / Nova | 0.60 | 0.42 | 0.55 |
| **Vaelgor** | **Wing-Slam / Roar** | **0.14** | 0.60 | 0.71 |
| Kragox | Crusher / Tail Volley | 0.22 | 0.55 | 0.61 |
| Sol | 6 pairs | 0.32–0.69 | 0.69–0.89 | 0.56–0.91 |
| Vardorvis | slash / dash | 0.81 | 0.77 | 0.80 |
| Vorkath | swipe / breath, swipe / fireball | 0.61–0.68 | 0.65 | 0.69–0.72 |
| Vorkath | **breath / fireball** | 0.43 | **0.00** (same wind-up) | 0.36 |
| Araxxor | 3 pairs | 0.44–0.60 | 0.43–0.60 | 0.52–0.59 |

- **Vaelgor's two attacks start the same way.** For their first 10 cycles they share one silhouette (0.14). A watcher
  cannot tell which is coming until about cycle 16. Our classic-rig builds both have this weakness: Kragox is at 0.22,
  but its Yes verdict shows it was forgiven there.
- **Jagex re-uses a wind-up when the effect differs.** Vorkath's breath and fireball share the exact same wind-up
  (0.00), and the projectile tells them apart. So [quoted words withheld] is not an absolute Jagex rule. Every real melee
  pair is ≥ 0.32 apart in the first 10 cycles, though.
- **Kaelith's wind-ups are the closest pair among the humanoids (0.42).** Both attacks cock the halberd to the same
  side and both apexes end with the blade low on his right (board 03, rows 1–2).

## 3. Weight transfer, impact snap, follow-through

| attack | dip % top | lunge % top | reach toward target / sideways (% top) | snap (speed 2 c after apex ÷ at apex) | peak tip step %/c (3-c mean) | body ÷ weapon motion at apex |
|---|---|---|---|---|---|---|
| Kaelith Cleave | 11.8 | 13.2 | 56 / 13 | **0.21** | 52 (37) | **0.25** |
| Kaelith Nova | 14.9 | 15.5 | 33 / 21 | **0.40** | **25 (20): slowest of 18** | 0.52 |
| **Vaelgor Wing-Slam** | **1.0** | **26.0** | 20 / **52** | 0.00 | 107 (36) | n/a |
| Vaelgor Roar & Sweep | 11.8 | 10.4 | 2 / **95** | 0.00 | 156 (52) | n/a |
| Kragox Crusher | 10.7 | 10.5 | 27 / 5 | 0.00 | 110 (37) | n/a |
| Kragox Tail Volley | 4.3 | −4.4 | 11 / 8 | 0.00 | 130 (43) | n/a |
| Sol spear / bash / triple | 3.8–27.5 | −15…15 | 12–22 / 21–43 | 0.00 | 49–101 (16–34) | 0.37–0.92 |
| Vardorvis slash / dash | 9.9–15.4 | 3.1–24.9 | 30–85 / 20–48 | 0.00–0.03 | 88–113 (48–57) | n/a |
| Araxxor jab / cleave | −1.6 | 6–12.7 | 26–32 / 2–4 | 0.00 | 135–228 (45–76) | n/a |
| Vorkath claw swipe | −29 (rears up) | −10.5 | 1 / 49 | 0.00 | 170 (57) | n/a |

The vertical arc of the striking tip (`tipcurve.py`, % of idle top per cycle):

| attack | anticipation (slow) | strike (fast) | reads as |
|---|---|---|---|
| Kragox Crusher | rises 55 → 63 over 28 c | **down −37.6 %/c** to 21–25, held | load, then a hard slam |
| Vorkath claw swipe | rears **up +114 %/c** | **down −70 %/c** at c78 | rear up, then crash down |
| Vaelgor Roar & Sweep | rises 63 → 118 over 50 c (+11 %/c) | **down −86 %/c** | correct slam structure |
| **Vaelgor Wing-Slam** | dips 89 → 63 (−21 %/c) | **UP +47.5 %/c** to 111, then drifts down 111 → 92 over 30 c | **a wing RAISE, never a slam** |
| Kaelith Cleave | sinks 86 → 67 | down −19.6 %/c to 23, back up +9.7 %/c | sweep low at his side |
| Kaelith Nova | rises 86 → 101 | down −16.7 %/c to 19 | slow chop; the body is still moving 40% after |

### Why Vaelgor's attacks feel less heavy than Vorkath's

1. **The "Wing-Slam" is inverted.** Its fastest movement is the wing going UP at the apex. The wing then sinks back
   slowly over 30 cycles: there is no downward strike, no contact frame and no ground impact. Every real slam here is
   slow-up, fast-down, then held low.
2. **It slides instead of loading.** The body travels 26% of its height toward the target while dropping only 1.0%. Every
   real strike that travels forward also sinks: Sol bash 27.5% dip, Vardorvis dash 15.4%, Kragox Crusher 10.7%.
   Vaelgor's lunge is a glide.
3. **It strikes sideways.** Its reach is 52% and 95% of its height to the side, but 20% and 2% toward the target. The
   wings spread out instead of coming at the player. Kragox and Araxxor reach forward (27–32%) and barely sideways (2–5%).
   Vorkath's swipe also sweeps sideways, but it rears up 29% first.
4. **The two attacks share their first 10 cycles** (section 2).
5. On top of this, the dark-on-dark paint (`BOSS-ANATOMY-V2.md` section 1) hides what the wings do at 1×. The board-03
   pictures of Vaelgor are the hardest to read on the board.

### Why one Kaelith attack landed and the other did not (hypothesis: the owner did not say which)

- **Eclipse Cleave**:
  - opens on anticipation (hull ×1.33) and closes hard on the strike (×0.45), the strongest open/close of all 18
    (Sol's shield bash is ×1.37 / ×0.57);
  - fast tip (52%/c);
  - reaches 56% of its height toward the target.

  But it is an arm-only swing: at the apex the body moves only a quarter as much as the halberd (Sol 0.37–0.92). It
  sweeps low beside him, not into the target, and it is hidden from the rear.
- **Solar Nova**:
  - the slowest strike of the 18 (25%/c peak);
  - it closes on the wind-up and opens on the strike (×0.85 → ×1.21);
  - it floats through the impact: the body still moves at 40% of apex speed 2 cycles later, where every real strike
    stops dead (0.00–0.03). The Cleave is 0.21.

  This is the smooth-ease signature of the `rig_motion.py` tip cap and 8-cycle snap recorded in FINDINGS 132.

**My guess** is that the Cleave is [quoted words withheld] and the Nova is one of "a couple that could use
work". The owner should be asked.

## 4. Rules (all UNTESTED)

| # | rule | caught | real range |
|---|---|---|---|
| B1 | **Slow up, fast down, hold low.** In a slam or chop, the strike step (fastest tip movement) points DOWN or toward the target, and is ≥ 2× faster than the anticipation's fastest step. The tip then stays at or under its strike height for ≥ 4 cycles. | Vaelgor Wing-Slam (strike points up) | Kragox, Vorkath, Araxxor, Vaelgor Roar all pass |
| B2 | **Hard stop.** Body speed 2 cycles after the apex ≤ 0.05 of its apex value (an impact freeze). On a weighted rig, do not ease out of the contact frame; hold it. | Kaelith Cleave 0.21, Nova 0.40 | 0.00–0.03 (Araxxor's acid spit 0.69 is a ranged release) |
| B3 | **Travel sinks.** If the body travels ≥ 10% of its height toward the target, it also drops ≥ 0.4× that distance. | Vaelgor Wing-Slam (26 / 1.0) | Sol bash 14.7 / 27.5, Vardorvis dash 24.9 / 15.4, Kragox 10.5 / 10.7 |
| B4 | **Melee goes at the target.** Forward reach ≥ sideways reach, unless the move is a named sweep that first rears or crouches (Vorkath swipe: −29% dip). | Vaelgor 20/52, 2/95 | Kragox 27/5, Araxxor 26–32/2–4 |
| B5 | **Different from cycle 1.** Two melee attacks of one boss differ by ≥ 0.30 (1 − IoU) somewhere in their first 10 cycles. Otherwise the shared wind-up must be told apart by a different VFX (Vorkath breath / fireball). | Vaelgor 0.14, Kragox 0.22 | real melee pairs 0.32–0.81 |
| B6 | **The whole body throws a humanoid weapon swing.** At the apex, mean body-vertex motion from idle ≥ 0.35× the weapon's. | Kaelith Cleave 0.25 | Sol 0.37–0.92 |
| B7 | **Readable from behind.** Apex vs idle ≥ 0.55 at the rear yaw: swing the weapon or cape through the rear silhouette, or raise it overhead. | Kaelith 0.49–0.50 | Sol 0.54–0.67, Vardorvis 0.58–0.68 |
| B8 | **Two attacks, two wind-up sides.** For a humanoid with two melee attacks, cock them to different sides or heights (wind-up 1 − IoU ≥ 0.6). | Kaelith 0.42 | Sol 0.69–0.89 |

## 5. Actionable upgrades

**Vaelgor**
1. Re-key the Wing-Slam:
   - frames 0–20: rear up, raise both wings slowly (anticipation), chest high;
   - c 21–26: both wings and chest crash DOWN and forward toward the target in 2–3 classic frames (≥ 60%/c);
   - hold the low contact pose 6–8 cycles with the chest 15% lower than idle;
   - recover over 20 cycles.
2. Make the first 10 cycles differ:
   - Roar starts by raising the neck (it already does by c10);
   - Wing-Slam starts by spreading and lifting the wings with the head DOWN.
3. Turn the sweep inward: the wing tips sweep across the front arc (forward reach ≥ sideways) instead of out to the sides.

**Kaelith**
1. Nova:
   - add a hard contact frame: the halberd blade hits the floor in 2 cycles;
   - hold 6 cycles (body speed 0) and then rise;
   - drop the easing cap on the strike segment only.
2. Cleave: drive it from the hips. Torso coils away during the wind-up, then hips and shoulders rotate through the
   strike with the blade arcing ACROSS the front (toward the target) rather than down at his side. Target body/weapon
   ≥ 0.35.
3. Give the two attacks different wind-up heights: Cleave cocked low-back on the right, Nova raised overhead with both
   hands. The raised Nova would also fix the rear reading (B7).
